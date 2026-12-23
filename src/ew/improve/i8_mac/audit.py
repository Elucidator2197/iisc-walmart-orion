"""SCOPE AUDIT of step 22c (report only): every filter between the ticket store / the registry and the frame / the lists, where it is in the code, when it was added, whether the owner decided it, and the validation
tickets and hours it removes.

Validation tickets = the tickets of the 8 issues (each ticket once) opened in the validation windows [8 Aug, 12 Sep 2026) (Saturdays W32-W36). The funnel is sequential: each line removes tickets from what the lines
before left. Counts, hours and filter names only: no PC name, serial, user name, ticket number or ticket text is read into a table or written (text is used in memory for the issue rules and the link-conflict test).
Hours = resolved minus opened, no cap; a ticket with no resolved time is a ticket with no hours.
"""

from __future__ import annotations

import glob
import json
import time
from typing import Any, Dict, List

import duckdb
import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.core.privacy import key as pc_key
from ew.improve.i8_mac import settings as S
from ew.issue_b import population as POP

FIRST, LAST = pd.Timestamp("2026-08-08"), pd.Timestamp("2026-09-12")          # opened in [FIRST, LAST): the windows of Saturdays W32-W36
SAT = lambda d: d - pd.to_timedelta((d.dt.weekday + 2) % 7, unit="D")          # the Saturday on or before the day


def _read_window_tickets(log):
    store = paths.get_ticket_store()
    files = [f for f in sorted(glob.glob(str(store / "2026-W*.parquet"))) if 30 <= int(f.split("2026-W")[1][:2]) <= 38]
    cols = ["number", "opened_at", "resolved_at", "short_description", "category", "subcategory", "u_ci_class_name"]
    t = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t = t[(t["opened"] >= FIRST) & (t["opened"] < LAST)].drop(columns=["opened_at", "resolved_at"]).reset_index(drop=True)
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    log(f"tickets opened in the validation windows: {len(t):,}")
    return t, store, files


def _issue_flags(t: pd.DataFrame, T8: List[str]) -> np.ndarray:
    rules = POP.load_rules(config.load_contest_config("issue_b")["tickets"]["rules_file"])
    R = rules.build(t["category"].fillna("").astype(str), t["subcategory"].fillna("").astype(str), t["u_ci_class_name"].fillna("").astype(str), t["short_description"].fillna("").astype(str).str.lower())
    F = pd.DataFrame({r[0]: r[3].to_numpy() for r in R})
    return F[T8].any(axis=1).to_numpy()


def _conflicts(t: pd.DataFrame, tied_numbers: set, files: List[str]) -> Dict[str, bool]:
    POP._init_link()
    need = ["number", "cmdb_ci", "u_serial_number", "short_description", "description"]
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=need)
        parts.append(x[x["number"].isin(tied_numbers)])
    tt = pd.concat(parts, ignore_index=True)
    out = []
    for ci, sn, sd, de in zip(tt["cmdb_ci"].fillna(""), tt["u_serial_number"].fillna(""), tt["short_description"].fillna(""), tt["description"].fillna("")):
        hits = set()
        ci_l = str(ci).strip().lower()
        if ci_l:
            full = pc_key(ci_l, "pc")
            if full in POP._LT.keys_ok:
                hits.add(full)
            short = POP._LT.short_to.get(ci_l.split(".")[0], [])
            if len(short) == 1:
                hits.add(short[0])
        s = str(sn).strip().lower()
        if s and s not in POP._JUNK:
            ser = POP._LT.serial_to.get(s, [])
            if len(ser) == 1:
                hits.add(ser[0])
        named = {POP._LT.name2pc[w] for w in POP._TOKEN.findall(f"{sd} {de}".lower()) if w in POP._LT.name2pc}
        if len(named) == 1:
            hits |= named
        out.append(len(hits) > 1)
    return dict(zip(tt["number"], out))


def _reading_days(pcs: np.ndarray, sats: np.ndarray) -> np.ndarray:
    """Distinct telemetry days in the 43-day window ending the day before the Saturday, for each (PC, Saturday)."""
    con = duckdb.connect()
    files = sorted(glob.glob(str(paths.get_fleet_store() / "telemetry" / "2026-W*.parquet")))
    files = [f for f in files if 16 <= int(f.split("2026-W")[1][:2]) <= 36]
    con.register("need_df", pd.DataFrame({"pc_key": pd.unique(pcs)}))
    con.execute("CREATE TEMP TABLE need AS SELECT * FROM need_df")
    con.execute(f"CREATE TEMP TABLE td AS SELECT DISTINCT t.pc_key, CAST(t.date AS DATE) AS day FROM read_parquet({files}) t JOIN need USING (pc_key) WHERE CAST(t.date AS DATE) <= DATE '2026-09-06'")
    out = np.zeros(len(pcs), int)
    for s in pd.unique(sats):
        a, b = pd.Timestamp(s) - pd.Timedelta(days=43), pd.Timestamp(s) - pd.Timedelta(days=1)
        d = con.execute(f"SELECT pc_key, count(*) AS n FROM td WHERE day BETWEEN DATE '{a.date()}' AND DATE '{b.date()}' GROUP BY 1").df().set_index("pc_key")["n"]
        m = sats == s
        out[m] = pd.Series(pcs[m]).map(d).fillna(0).astype(int).to_numpy()
    return out


def run(log=S.log) -> Dict[str, Any]:
    od = S.report_dir()
    if (od / "scope_audit.csv").exists():
        return {"done": True}
    t0 = time.time()
    cfgt = config.load_contest_config("issue_b")["tickets"]
    T8 = list(cfgt["target_issues"])
    t, store, files = _read_window_tickets(log)
    t["any8"] = _issue_flags(t, T8)
    log(f"tickets that fit one of the 8 issues by the rules: {int(t['any8'].sum()):,}")
    lk = pd.read_parquet(store / "ticket_links.parquet")[["number", "pc_key_fleet"]].rename(columns={"pc_key_fleet": "pc"})
    t = t.merge(lk, on="number", how="left")
    t["tied"] = t["pc"].notna()
    conf = _conflicts(t, set(t.loc[t["tied"] & t["any8"], "number"]), files)
    t["conflict"] = t["number"].map(conf).eq(True)
    Pf = pd.read_parquet(paths.get_root() / "results" / "issue_b_refresh" / "population" / "P.parquet")
    tk = pd.Series([pc_key(n, "tk") for n in t["number"]], index=t.index)
    t["inP"] = tk.isin(set(Pf["tk"])).to_numpy()
    e = t[t["any8"]].copy()
    log(f"8-issue tickets: {len(e):,}; tied {int(e['tied'].sum()):,}; conflicts {int((e['tied'] & e['conflict']).sum())}; in P {int(e['inP'].sum()):,}")
    # P tickets of the 8 issues: the registry class and the reading days at the Saturday
    P8 = e[e["inP"]].copy()
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "exclusion", "in_population"]).drop_duplicates("pc_key").set_index("pc_key")
    P8["excl"] = P8["pc"].map(reg["exclusion"]).fillna("not in the registry")
    P8["sat"] = SAT(P8["opened"].dt.normalize())
    P8["days"] = _reading_days(P8["pc"].to_numpy(), P8["sat"].to_numpy())
    # the Windows frame: scorable tickets and the open-issue rule
    from ew.improve_v1 import core as C
    b = C.base()
    ctx = b.ctx
    scorable = ctx.has_row
    offered = (ctx.flags & ~ctx.open_m[np.where(ctx.has_row, ctx.row_of, 0)]).any(1) & scorable
    H = lambda x: float(np.nansum(x["h"]))
    n0, h0 = len(e), H(e)
    steps: List[Dict[str, Any]] = []
    left = {"t": n0, "h": h0}

    def add(order, name, where, added, status, n, h, note=""):
        left["t"] -= n
        left["h"] -= h
        steps.append({"order": order, "filter": name, "where_in_code": where, "added_when": added, "status": status, "validation_tickets_removed": int(n), "validation_hours_removed": round(h, 1),
                      "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": note})

    u = e[~e["tied"]]
    add(1, "ticket not tied to a PC (links: full name, short name, serial, name in the text)", "src/ew/issue_b/population.py (tied = t['pc'].notna(), link rules of the store: data/store/tickets_refresh_vpn1/ticket_links.parquet)",
        "ISSUE_B.md (28 Oct 2026); rules from the ticket store build (AG-era)", "inherited, not decided", len(u), H(u), "includes tickets that are not about a PC at all; the caller's PC (LINK_V2) was measured and not adopted")
    c = e[e["tied"] & e["conflict"]]
    add(2, "conflicting links (two link rules point at different PCs)", "src/ew/issue_b/population.py:36-59 (_conflicts_of_week), :96 (noconf)", "ISSUE_B.md (28 Oct 2026)", "inherited, not decided", len(c), H(c))
    r = e[e["tied"] & ~e["conflict"] & ~e["inP"]]
    add(3, "the PC has no Orion reading on a day before the ticket opened (population P)", "src/ew/issue_b/population.py:70-98 (first_reading_day, ok = noconf & first < opened)", "ISSUE_B.md (28 Oct 2026); refreshed 28 Oct (issue_b_refresh)", "inherited, not decided", len(r), H(r))
    assert len(e) - len(u) - len(c) - len(r) == len(P8), (len(e), len(u), len(c), len(r), len(P8))
    reg_rows = []
    for name, keys, where, status in [
        ("registry: ambiguous name (case variants with disjoint serials)", ["ambiguous name (case variants with disjoint serials)"], "src/ew/data/build_store.py:215-222", "inherited, not decided"),
        ("registry: virtual machine (active)", ["virtual machine"], "src/ew/data/build_store.py:215-222", "inherited, not decided (PLAN.md: 'VMs stay out')"),
        ("registry: virtual machine (retired)", ["virtual machine (retired)"], "src/ew/data/build_store.py:244-251", "inherited, not decided"),
        ("registry: Mac, active (operating system or maker names Apple/Mac)", ["Mac"], "src/ew/data/build_store.py:215-222; frame population src/ew/frame_v3b/rows.py:28-30 (in_population)", "inherited, not decided (PLAN.md 4.6: 'Macs get their own run', DECISIONS.md decision 6 'recommended answer used'; that run never ran at scale)"),
        ("registry: Mac, retired", ["Mac (retired)"], "src/ew/data/build_store.py:244-251", "inherited, not decided"),
        ("registry: not Windows (and not a Mac)", ["not Windows"], "src/ew/data/build_store.py:215-222", "inherited, not decided"),
        ("registry: chassis type not among the store PCs", ["chassis type not among store PCs"], "src/ew/data/build_store.py:215-222; list in configs/data.yaml", "inherited, not decided"),
        ("registry: other (retired)", ["other (retired)"], "src/ew/data/build_store.py:244-251", "inherited, not decided"),
        ("registry: no profile (seen only before 1 Feb or only in history pulls)", ["no profile (seen only before 1 Feb or only in history pulls)"], "src/ew/data/build_store.py:244-251", "inherited, not decided"),
        ("registry: PC not in the registry", ["not in the registry"], "ew.core (store)", "inherited, not decided")]:
        x = P8[P8["excl"].isin(keys)]
        add(4, name, where, "registry as documented 26 Oct 2026 (DATA_EXPLAINED.md); groups planned in PLAN.md section 4.6", status, len(x), H(x))
        reg_rows.append({"group": name, "tickets": len(x), "hours": round(H(x), 1)})
    W8 = P8[P8["excl"].isin(["in", "retired"])]
    W8a, W8r = W8[W8["excl"] == "in"], W8[W8["excl"] == "retired"]
    log(f"Windows (active {len(W8a)}, retired {len(W8r)}) {len(W8)}; scorable by the frame {int(scorable.sum())}")
    x = W8[W8["days"] < 7]
    add(5, "fewer than 7 days with readings in the 43-day window (Windows PCs; 1 to 6 days, and none)", "src/ew/frame_v3b/rows.py:59 (HAVING count(*) >= min_days); configs/contests/frame_v3b.yaml:29", "PLAN.md (planned 7 days, retested in Tier 2); ISSUE_B.md 28 Oct 2026", "inherited, not decided",
        len(x), H(x), f"{int(((x['days'] >= 1) & (x['days'] < 7)).sum())} tickets on PCs with 1 to 6 days, {int((x['days'] == 0).sum())} with none")
    assert len(W8) - len(x) == int(scorable.sum()), (len(W8), len(x), int(scorable.sum()))
    nofer = scorable & ~offered
    add(6, "the issue is already open on the PC at the alert Saturday (never offered, so it cannot be named)", "src/ew/frame_v3b/static.py:214 (open_matrix), scoring.py:93 (mask_open)", "ISSUE_B_MEASURE_V3.md (28 Oct 2026, FOLLOW-UP)", "inherited, not decided",
        int(nofer.sum()), float(np.nansum(np.where(nofer, b.ctx.H, 0.0))), "a removed ticket stays in the count of scorable tickets; it cannot be a hit")
    # filters that remove rows, not tickets, or nothing in the validation weeks
    el = pd.read_parquet(paths.get_results_dir("frame_v3b") / "frame" / "gap1" / "eligible_all.parquet", columns=["wk", "any_excluded", "case"])
    el = el[el["wk"].between(32, 36)]
    only_ex = int((el["any_excluded"] & ~el["case"]).sum())
    steps_info = [
        {"order": 7, "filter": "a PC with only a ticket of the 7 left-out device issues in the label window is dropped (neither case nor healthy)", "where_in_code": "src/ew/frame_v3b/rows.py:40-90 (any_excluded), src/ew/frame_v3b/run.py:86",
         "added_when": "DECISIONS.md 28A (28 Oct 2026): the 7 hardware issues are excluded", "status": "owner decision (28A)", "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1),
         "note": f"removes {only_ex:,} Windows PC-Saturdays of W32-W36, no 8-issue ticket"},
        {"order": 8, "filter": "the 8 predicted issues only (tickets that fit none of the 8 are not labels)", "where_in_code": "configs/contests/frame_v3b.yaml:18 (target_issues)", "added_when": "DECISIONS.md 28A (28 Oct 2026)", "status": "owner decision (28A)",
         "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": "the funnel above is already limited to the 8 issues; tickets of the other issues are not counted"},
        {"order": 9, "filter": "label window [S, S+7) and Saturday alert day; blocks train W22-W31, validation W32-W36", "where_in_code": "configs/contests/frame_v3b.yaml:28; frame_v3b/rows.py", "added_when": "DECISIONS.md 28B, 28C (28 Oct 2026); 7-day window since ISSUE_B2 (29 Oct)",
         "status": "owner decision (28B, 28C)", "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": "a ticket belongs to the Saturday window it opens in"},
        {"order": 10, "filter": "readings after 6 Sep 2026 (W36) are never read; tickets opened from 12 Sep are test", "where_in_code": "src/ew/frame_v3b/settings.py:LAST_READ_DAY", "added_when": "project rule (test W37-W41 and live W42-W43 never read)", "status": "owner decision (project rule)",
         "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": ""},
        {"order": 11, "filter": "bulk-closed Freezing tickets (15, one assignment group)", "where_in_code": "configs/contests/frame_v3b.yaml:21; frame_v3b/tickets.py:bulk_closed", "added_when": "ISSUE_B_MEASURE_V3.md / ISSUE_B2 (28-29 Oct)", "status": "inherited, not decided",
         "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": "not removed in the main measure; reported as a second scope"},
        {"order": 12, "filter": "healthy rows are a sample (20 per case in training, 50 in validation); weights restore the fleet", "where_in_code": "src/ew/frame_v3b/rows.py:sample_rows; configs/contests/frame_v3b.yaml:34", "added_when": "ISSUE_B_SPLIT.md (28 Oct 2026)",
         "status": "inherited, not decided", "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": "removes healthy PC-Saturdays, no ticket"},
        {"order": 13, "filter": "input columns dropped by the input rules (constant, over 90% empty, missing in a week, exact copy)", "where_in_code": "src/ew/frame_v3b/build.py:input_rules", "added_when": "ISSUE_B.md / FRAME_V3.md (28-29 Oct)", "status": "inherited, not decided",
         "validation_tickets_removed": 0, "validation_hours_removed": 0.0, "tickets_left": int(left["t"]), "hours_left": round(left["h"], 1), "note": "removes inputs, no ticket or PC"},
    ]
    df = pd.DataFrame(steps + steps_info)
    df.to_csv(od / "scope_audit.csv", index=False)
    pd.DataFrame(reg_rows).to_csv(od / "scope_audit_registry_groups.csv", index=False)
    summ = {"validation_8_issue_tickets": n0, "validation_8_issue_hours": round(h0, 1), "scorable_windows": int(scorable.sum()), "windows_active_in_P": len(W8a), "windows_retired_in_P": len(W8r),
            "p_tickets": len(P8), "seconds": time.time() - t0}
    (od / "scope_audit.json").write_text(json.dumps(summ, indent=1))
    log(f"scope audit done in {time.time() - t0:.0f} s: {n0} validation 8-issue tickets, {int(scorable.sum())} scorable")
    return summ
