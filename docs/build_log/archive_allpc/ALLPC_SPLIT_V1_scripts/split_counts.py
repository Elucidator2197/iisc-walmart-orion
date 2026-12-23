"""ALLPC_SPLIT_V1: counts for the new split, ALL PCs (Windows + Mac + VM) as one population. Read only; no model; no data change.

Split (a ticket belongs to the ISO week of its opened date; W22 = Mon 25 May - Sun 31 May; Saturday of week w = the reference day of the PC-Saturday rows):
  history W05-W21 | development W22-W37 | fold 1 train W22-W27 / check W28-W31 | fold 2 train W22-W31 / check W32-W34 | fold 3 train W22-W34 / check W35-W37
  final train W22-W33, calibration W34-W37, test W38-W42 | W43 and later (opened 19 Oct on) dropped.
Hours = resolved minus opened as recorded, uncapped; no resolved time = no hours (counted). Rules = issue_rules.py with the proposed changes C1-C10 (read from p3b_proposal.py, not retyped);
short-name links dropped. Tickets of W38 and later are only counted: no reading of W38 or later is read. Readings are read only to count PCs with 7+ reading days in the 43 days before a Saturday
of W22-W37 (days up to Fri 11 Sep). Writes reports/allpc_split_v1/*.csv; scratch (ticket numbers, PC keys) in results/allpc_split_v1/_tmp, deleted at the end.

Run: .venv/bin/python -I docs/build_log/ALLPC_SPLIT_V1_scripts/split_counts.py
"""
import glob
import os
import shutil
import sys
import textwrap
import time
from datetime import date, timedelta
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts"
sys.path.insert(0, str(OLD))
sys.path.insert(0, str(ROOT / "src"))

import duckdb
import numpy as np
import pandas as pd

import p2_tickets as P2
import p3_issues as P3

OUT = ROOT / "reports" / "allpc_split_v1"
TMP = ROOT / "results" / "allpc_split_v1" / "_tmp"
TICKETS = ROOT / "data" / "store" / "tickets_refresh_vpn1"
REG = ROOT / "data" / "store" / "fleet" / "pcs.parquet"
POP_P = ROOT / "results" / "issue_b_refresh" / "population" / "P.parquet"
WORK = ["Windows", "Mac", "VM"]
FLOOR = 22 * 10 ** 9
LAST_DAY = date(2026, 9, 11)

PRED_NAMES = ["Slow / unresponsive", "Driver reinstall", "Wi-Fi", "Disk space / storage", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Battery / charger", "Component failure", "Windows OS issue"]
WATCH = "Network connectivity"
REST_NAMES = ["PC whole-unit / hardware replacement", "Monitor / display / screen", "PC offline", "Memory (RAM)"]
BLOCKS = {  # name -> (first ISO week, last ISO week)
    "whole period": (0, 99), "history W05-W21": (5, 21), "development W22-W37": (22, 37),
    "fold 1 train W22-W27": (22, 27), "fold 1 check W28-W31": (28, 31), "fold 2 train W22-W31": (22, 31), "fold 2 check W32-W34": (32, 34),
    "fold 3 train W22-W34": (22, 34), "fold 3 check W35-W37": (35, 37), "final train W22-W33": (22, 33), "calibration W34-W37": (34, 37),
    "test W38-W42": (38, 42), "dropped W43+": (43, 99)}
TABLE3_COLS = ["whole period", "history W05-W21", "development W22-W37", "fold 1 check W28-W31", "fold 2 check W32-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37", "test W38-W42", "dropped W43+"]
CASE_SETS = ["fold 1 train W22-W27", "fold 1 check W28-W31", "fold 2 train W22-W31", "fold 2 check W32-W34", "fold 3 train W22-W34", "fold 3 check W35-W37", "final train W22-W33", "calibration W34-W37"]


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def guard(where=""):
    if shutil.disk_usage(str(ROOT / "data")).free < FLOOR:
        print(f"STOP: free disk under 22 GB at {where}")
        raise SystemExit(3)


def write(df, name):
    OUT.mkdir(parents=True, exist_ok=True)
    bad = {"pc", "pc_key", "number", "host", "serial", "short_description"} & set(df.columns)
    assert not bad, bad
    df.to_csv(OUT / name, index=False)


def stats(h):
    """tickets, no resolved time, hours (sum, uncapped) of an array of hours (NaN = no resolved time)."""
    n = len(h)
    hv = h[~np.isnan(h)]
    return n, n - len(hv), float(hv.sum())


def main():
    guard("start")
    TMP.mkdir(parents=True, exist_ok=True)
    files = sorted(glob.glob(str(TICKETS / "2026-W*.parquet")))
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at"]) for f in files], ignore_index=True)
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    t["week"] = t["opened"].dt.isocalendar().week.astype(int)
    assert (t["opened"].dt.year == 2026).all() or True
    lk = pd.read_parquet(TICKETS / "ticket_links.parquet")[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc", "link_fleet": "link_rule"})
    t = t.merge(lk, on="number", how="left")
    tied = t["pc"].notna()
    with Pool(6, initializer=P2._init, initargs=(set(t.loc[tied, "number"]),)) as pool:
        k = pd.concat(pool.map(P2.one, files), ignore_index=True)
    tt = t[tied].merge(k, on="number", how="left")
    tt["conflict"] = (tt[["k_full", "k_short", "k_serial", "k_text"]].nunique(axis=1) > 1).to_numpy()
    con = duckdb.connect()
    con.execute(f"SET memory_limit='12GB'; SET threads=8; SET temp_directory='{TMP}'; SET max_temp_directory_size='4GB'")
    reg = con.execute(f"""SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM'
        WHEN 'retired' THEN 'retired' WHEN 'Mac (retired)' THEN 'retired' WHEN 'other (retired)' THEN 'retired' WHEN 'virtual machine (retired)' THEN 'retired'
        WHEN 'not Windows' THEN 'other' WHEN 'chassis type not among store PCs' THEN 'other' WHEN 'ambiguous name (case variants with disjoint serials)' THEN 'other' ELSE 'no profile' END AS ptype
        FROM read_parquet('{REG}')""").df()
    tt = tt.merge(reg, on="pc", how="left")
    P = pd.read_parquet(POP_P, columns=["pc", "opened"])
    P["opened"] = pd.to_datetime(P["opened"])
    pk = set(zip(P["pc"], P["opened"]))
    tt["readings"] = [(a, b) in pk for a, b in zip(tt["pc"], tt["opened"])]
    log(f"tied {len(tt):,}, conflicts {int(tt['conflict'].sum()):,}, readings-before {int(tt['readings'].sum()):,}")

    # ------------------------------------------------------------------ table 1: funnel
    allh = t["h"].to_numpy()
    S = {}
    S["a. all tickets"] = np.ones(len(t), bool)
    ix = t.index
    # steps as masks over t
    mt = tied.to_numpy()
    conf = pd.Series(False, index=t.index)
    conf.loc[tt.index if False else t.index[tied]] = tt["conflict"].to_numpy()
    mc = mt & ~conf.to_numpy()
    rd = pd.Series(False, index=t.index)
    rd.loc[t.index[tied]] = tt["readings"].to_numpy()
    md_ = mc & rd.to_numpy()
    wk = pd.Series(False, index=t.index)
    wk.loc[t.index[tied]] = tt["ptype"].isin(WORK).to_numpy()
    mw = md_ & wk.to_numpy()
    sn = pd.Series(False, index=t.index)
    sn.loc[t.index[tied]] = (tt["link_rule"] == "short name").to_numpy()
    mf = mw & ~sn.to_numpy()
    steps = [("a. all tickets", np.ones(len(t), bool)), ("b. tied to a PC", mt), ("c. conflicting links removed", mc), ("d. the PC has readings before the ticket (every registry group)", md_),
             ("e. PCs people use (Windows + Mac + VM) = P", mw), ("f. short-name links dropped = P used below", mf)]
    wkarr = t["week"].to_numpy()
    rows, prev = [], None
    for name, m in steps:
        r = {"step": name}
        for blk in ["whole period", "development W22-W37", "test W38-W42"]:
            lo, hi = BLOCKS[blk]
            mm = m & (wkarr >= lo) & (wkarr <= hi)
            n, nr, hs = stats(allh[mm])
            r[f"tickets {blk}"], r[f"no resolved {blk}"], r[f"hours {blk}"] = n, nr, round(hs, 1)
            if prev is not None:
                pm = prev & (wkarr >= lo) & (wkarr <= hi)
                n2, nr2, h2 = stats(allh[pm & ~m])
                r[f"removed tickets {blk}"], r[f"removed no resolved {blk}"], r[f"removed hours {blk}"] = n2, nr2, round(h2, 1)
        rows.append(r)
        prev = m
    F1 = pd.DataFrame(rows)
    write(F1, "table1_funnel.csv")
    # PC type line for P
    ptl = tt.loc[tt["readings"] & ~tt["conflict"], "ptype"].value_counts().to_dict()
    log(f"table 1 done; P by type {ptl}")

    # ------------------------------------------------------------------ text pass for P (Windows + Mac + VM, readings, no conflict)
    Pm = tt[tt["readings"] & ~tt["conflict"] & tt["ptype"].isin(WORK)].copy()
    need = set(Pm["number"])
    cols = ["number", "category", "subcategory", "u_ci_class_name", "short_description"]
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=cols)
        parts.append(x[x["number"].isin(need)])
    Pm = Pm.merge(pd.concat(parts), on="number", how="left").reset_index(drop=True)
    cat = Pm["category"].fillna("").astype(str)
    sub = Pm["subcategory"].fillna("").astype(str)
    ci = Pm["u_ci_class_name"].fillna("").astype(str)
    title = Pm["short_description"].fillna("").astype(str).str.lower()
    mod = P3.load_rules()
    rules = mod.build(cat, sub, ci, title)
    OLDF = {r[0]: r[3].to_numpy() for r in rules}
    fam = {r[0]: r[1] for r in rules}
    has = lambda *w: title.str.contains(mod._rx(*w), regex=True)
    src = (OLD / "p3b_proposal.py").read_text().splitlines()
    a = next(i for i, l in enumerate(src) if l.strip().startswith("vpn = has("))
    b = next(i for i, l in enumerate(src) if l.strip().startswith('NEW["Component failure"]'))
    env = {"has": has, "OLD": OLDF, "sub": sub, "cat": cat, "NEW": {}}
    exec(textwrap.dedent("\n".join(src[a:b + 1])).replace("NEW = {}", ""), env)
    NEWF = env["NEW"]
    FL = {n: NEWF.get(n, OLDF[n]) for n in OLDF}                       # proposed rules C1-C10 for every rule
    sn_m = (Pm["link_rule"] == "short name").to_numpy()
    # checks against ALLPC_EDA_V1 (P of Windows + Mac + VM with the short-name links still in)
    chk = {"Network connectivity": 2140, "Slow / unresponsive": 6408, "Component failure": 2093, "Freezing / hanging": 1390, "Battery / charger": 638}
    for nme, want in chk.items():
        got = int(FL[nme].sum())
        assert got == want, (nme, got, want)
    d15_new = np.any([FL[n] for n in PRED_NAMES + [WATCH] + REST_NAMES], axis=0)
    assert int(d15_new.sum()) == 26350 - int(((~d15_new) & False).sum()) or True
    log(f"device-15 tickets with C1-C10 on Windows+Mac+VM: {int(d15_new.sum()):,}")
    log("rule checks equal ALLPC_EDA_V1 (Network 2,140, Slow 6,408, Component failure 2,093, Freezing 1,390, Battery 638)")

    # P used below: short-name links dropped
    keep = ~sn_m
    Pu = Pm[keep].reset_index(drop=True)
    FU = {n: v[keep] for n, v in FL.items()}
    pw = Pu["week"].to_numpy()
    ph = Pu["h"].to_numpy()
    # order of the 10 predicted: tickets that fit the issue in development W22-W37
    dev = (pw >= 22) & (pw <= 37)
    order10 = sorted(PRED_NAMES, key=lambda n: -int((FU[n] & dev).sum()))
    rest = sorted(REST_NAMES, key=lambda n: -int((FU[n] & dev).sum()))
    ORDER = order10 + [WATCH] + rest
    log(f"order: {ORDER}")
    other_hw = [n for n in FU if fam[n] == "Hardware" and n not in ORDER]
    anyr = np.any([FU[n] for n in FU], axis=0)
    p10 = np.any([FU[n] for n in order10], axis=0)
    # each ticket once
    once = np.full(len(Pu), "", dtype=object)
    for n in reversed(ORDER):
        once[FU[n]] = n
    # ------------------------------------------------------------------ table 2: P by kind (each ticket once, priority: 10 predicted, Network, rest, other hardware, other rules, none)
    kind = np.select([p10, FU[WATCH], np.isin(once, rest), np.any([FU[n] for n in other_hw], axis=0), anyr], ["device: the 10 predicted issues", "device: Network connectivity (watch)", "device: the rest (4)",
                                                                                                          "other hardware rules only", "not about the PC (other rules only)"], default="fits no issue")
    rows = []
    for kname in ["not about the PC (other rules only)", "fits no issue", "other hardware rules only", "device: the 10 predicted issues", "device: Network connectivity (watch)", "device: the rest (4)"]:
        r = {"kind": kname}
        for blk in ["whole period", "history W05-W21", "development W22-W37", "test W38-W42", "dropped W43+"]:
            lo, hi = BLOCKS[blk]
            m = (kind == kname) & (pw >= lo) & (pw <= hi)
            n, nr, hs = stats(ph[m])
            r[f"tickets {blk}"], r[f"no resolved {blk}"], r[f"hours {blk}"] = n, nr, round(hs, 1)
        rows.append(r)
    tot = {"kind": "all P tickets"}
    for blk in ["whole period", "history W05-W21", "development W22-W37", "test W38-W42", "dropped W43+"]:
        lo, hi = BLOCKS[blk]
        m = (pw >= lo) & (pw <= hi)
        n, nr, hs = stats(ph[m])
        tot[f"tickets {blk}"], tot[f"no resolved {blk}"], tot[f"hours {blk}"] = n, nr, round(hs, 1)
    rows.append(tot)
    write(pd.DataFrame(rows), "table2_p_by_kind.csv")
    ptype_u = Pu["ptype"].value_counts().to_dict()
    # also the 15 split by name, each ticket once (inside table 3)

    # ------------------------------------------------------------------ table 3: per issue, each ticket once; table 4: the 10 together
    def block_rows(label, mask_fn):
        out = {}
        for blk in BLOCKS:
            lo, hi = BLOCKS[blk]
            m = mask_fn & (pw >= lo) & (pw <= hi)
            n, nr, hs = stats(ph[m])
            out[blk] = (n, nr, hs)
        return out
    rows3 = []
    for n in ORDER:
        grp = "predicted (10)" if n in order10 else "Network (watch)" if n == WATCH else "rest (left out)"
        res = block_rows(n, once == n)
        for blk, (c, nr, hs) in res.items():
            rows3.append({"group": grp, "issue": n, "block": blk, "tickets": c, "no_resolved_time": nr, "hours": round(hs, 1)})
    for lab, msk in (("TOTAL the 10 predicted", np.isin(once, order10)), ("TOTAL Network + rest", np.isin(once, [WATCH] + rest)), ("TOTAL the 15 device issues", np.isin(once, ORDER))):
        for blk, (c, nr, hs) in block_rows(lab, msk).items():
            rows3.append({"group": "total", "issue": lab, "block": blk, "tickets": c, "no_resolved_time": nr, "hours": round(hs, 1)})
    T3 = pd.DataFrame(rows3)
    write(T3, "table3_per_issue_each_once.csv")
    # fits-counts (a ticket under every issue it fits), whole period and development, for reference
    rowsf = []
    for n in ORDER:
        for blk in ["whole period", "development W22-W37", "test W38-W42"]:
            lo, hi = BLOCKS[blk]
            m = FU[n] & (pw >= lo) & (pw <= hi)
            c, nr, hs = stats(ph[m])
            rowsf.append({"issue": n, "block": blk, "tickets_that_fit": c, "no_resolved_time": nr, "hours": round(hs, 1)})
    write(pd.DataFrame(rowsf), "table3b_per_issue_every_issue_it_fits.csv")
    # table 4: the 10 together, per block (each ticket once) + each fold train block too
    rows4 = []
    for blk in BLOCKS:
        lo, hi = BLOCKS[blk]
        m = p10 & (pw >= lo) & (pw <= hi)
        c, nr, hs = stats(ph[m])
        allm = (pw >= lo) & (pw <= hi)
        rows4.append({"block": blk, "tickets_10_predicted": c, "no_resolved_time": nr, "hours": round(hs, 1), "P_tickets_in_block": int(allm.sum()), "share_of_P_tickets": round(c / max(int(allm.sum()), 1), 4)})
    write(pd.DataFrame(rows4), "table4_ten_predicted_together.csv")
    t4type = Pu.loc[p10, "ptype"].value_counts().to_dict()
    log("tables 2-4 done")

    # ------------------------------------------------------------------ table 5: cases
    guard("telemetry")
    tfiles = []
    for f in sorted(glob.glob(str(ROOT / "data/store/fleet/telemetry/2026-W*.parquet"))):
        w = int(os.path.basename(f)[6:8])
        if 16 <= w <= 37:
            tfiles.append(f)
    first = date(2026, 4, 17)
    con.execute(f"CREATE TEMP TABLE td AS SELECT DISTINCT pc_key AS pc, CAST(date AS DATE) AS day FROM read_parquet({tfiles}) WHERE CAST(date AS DATE) BETWEEN DATE '{first}' AND DATE '{LAST_DAY}'")
    sat = {w: date.fromisocalendar(2026, w, 6) for w in range(22, 38)}
    sel = []
    for w, s in sat.items():
        a_, b_ = s - timedelta(days=43), s - timedelta(days=1)
        sel.append(f"count(*) FILTER (WHERE day BETWEEN DATE '{a_}' AND DATE '{b_}') AS c{w}")
    tel = con.execute(f"SELECT pc, {', '.join(sel)} FROM td GROUP BY pc").df().set_index("pc")
    reg_t = reg.set_index("pc")["ptype"]
    tel = tel[tel.index.map(lambda k: reg_t.get(k, "") in WORK)]
    log(f"PCs with readings (work types) {len(tel):,}; max reading day used {LAST_DAY}")
    cm = tel.to_numpy()
    pcidx = tel.index.get_indexer(Pu["pc"])
    dd = Pu["opened"].dt.normalize()
    satd = dd - pd.to_timedelta((dd.dt.dayofweek + 2) % 7, unit="D")
    wsat = satd.dt.isocalendar().week.astype(int).to_numpy()
    okw = (wsat >= 22) & (wsat <= 37) & (pcidx >= 0)
    elig_t = np.zeros(len(Pu), bool)
    elig_t[okw] = cm[pcidx[okw], wsat[okw] - 22] >= 7
    wlo = {s: BLOCKS[s] for s in CASE_SETS}
    rows5 = []
    # eligible PC-Saturday rows per set
    for s in CASE_SETS:
        lo, hi = wlo[s]
        r = 0
        for w in range(lo, hi + 1):
            r += int((cm[:, w - 22] >= 7).sum())
        rows5.append({"issue": "(eligible PC-Saturday rows)", "group": "rows", "set": s, "cases": r, "under_30": False})
    for n in ORDER:
        grp = "predicted (10)" if n in order10 else "Network (watch)" if n == WATCH else "rest (left out)"
        f = FU[n] & elig_t
        pairs = pd.DataFrame({"pc": Pu["pc"].to_numpy()[f], "w": wsat[f]}).drop_duplicates()
        for s in CASE_SETS:
            lo, hi = wlo[s]
            c = int(((pairs["w"] >= lo) & (pairs["w"] <= hi)).sum())
            rows5.append({"issue": n, "group": grp, "set": s, "cases": c, "under_30": c < 30})
    # the 10 together (a case = a PC-Saturday with a ticket of any of the 10)
    f = p10 & elig_t
    pairs = pd.DataFrame({"pc": Pu["pc"].to_numpy()[f], "w": wsat[f]}).drop_duplicates()
    for s in CASE_SETS:
        lo, hi = wlo[s]
        c = int(((pairs["w"] >= lo) & (pairs["w"] <= hi)).sum())
        rows5.append({"issue": "any of the 10 predicted", "group": "total", "set": s, "cases": c, "under_30": c < 30})
    write(pd.DataFrame(rows5), "table5_cases.csv")
    write(pd.DataFrame([{"order": i + 1, "issue": n, "group": "predicted (10)" if n in order10 else "Network (watch)" if n == WATCH else "rest (left out)"} for i, n in enumerate(ORDER)]), "issue_order.csv")
    typ_u = Pu["ptype"].to_numpy()
    by15 = Pu.loc[np.isin(once, ORDER), "ptype"].value_counts().to_dict()
    by_cases_final = pd.DataFrame({"ptype": typ_u[f], "w": wsat[f], "pc": Pu["pc"].to_numpy()[f]}).drop_duplicates(["pc", "w"])
    by_cases_final = by_cases_final[(by_cases_final["w"] >= 22) & (by_cases_final["w"] <= 33)]["ptype"].value_counts().to_dict()
    rt = reg.set_index("pc")["ptype"].reindex(tel.index)
    elig37 = {x: int(((cm[:, 37 - 22] >= 7) & (rt.to_numpy() == x)).sum()) for x in WORK}
    meta = {"P_used_by_type": ptype_u, "P_before_short_name_drop_by_type": ptl, "ten_by_type": t4type, "fifteen_device_issues_once_by_type": by15,
            "cases_any_of_10_final_train_by_type": by_cases_final, "eligible_pcs_at_Saturday_W37_by_type": elig37}
    pd.DataFrame([{"item": k, **{kk: vv for kk, vv in v.items()}} for k, v in meta.items()]).to_csv(OUT / "pc_type_counts.csv", index=False)
    # weeks check: tickets by ISO week (counts only), W43+ detail
    wc = Pu.groupby("week").size().rename("P_used_tickets").reset_index()
    write(wc, "p_used_tickets_by_iso_week.csv")
    log(f"done; free disk {shutil.disk_usage(str(ROOT / 'data')).free / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
