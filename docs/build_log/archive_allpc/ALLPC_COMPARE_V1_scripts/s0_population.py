"""allpc_compare_v1, PART 0/1 step 1: the tickets of the ALL-PC system (owner decisions of 2 Nov 2026, configs/issues_allpc.yaml).

Links: full name, serial and name in the text (the short-name rule is dropped: a ticket is tied by the first kept rule that fires; conflict = two kept rules point to different PCs). Population: registry groups
'in' (Windows), 'Mac', 'virtual machine' (active); dropped: no PC, conflicting links, no reading before the ticket (first telemetry day before the opened day; days up to Fri 18 Sep only), other PCs (retired, unknown),
the bulk-closed Freezing tickets. Rules: docs/eda/issues/scripts/issue_rules_allpc.py (C1-C10 applied). Writes the scratch table results/allpc_compare_v1/data/tickets_p.parquet (PC keys, times, flags; no ticket
number, no text) and reports/allpc_compare_v1/s0_*.csv (aggregates).

Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/s0_population.py
"""
import glob
import importlib.util
import os
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts"))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import duckdb
import numpy as np
import pandas as pd
import yaml

import p2_tickets as P2
from ew.issue_b import population as POP

import common2 as K

OPEN_STATES = {"Assigned", "Pending", "Work in Progress"}


def load_rules():
    spec = importlib.util.spec_from_file_location("issue_rules_allpc", ROOT / "docs" / "eda" / "issues" / "scripts" / "issue_rules_allpc.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    K.guard("s0")
    cfg = yaml.safe_load((ROOT / "configs" / "issues_allpc.yaml").read_text())
    files = sorted(glob.glob(str(K.TICKETS / "2026-W*.parquet")))
    t = pd.concat([pd.read_parquet(f, columns=["number", "opened_at", "resolved_at", "state", "assignment_group"]) for f in files], ignore_index=True)
    assert t["number"].is_unique
    t["opened"] = pd.to_datetime(t["opened_at"], errors="coerce")
    t["resolved"] = pd.to_datetime(t["resolved_at"], errors="coerce")
    t["h"] = (t["resolved"] - t["opened"]).dt.total_seconds() / 3600
    lk = pd.read_parquet(K.TICKETS / "ticket_links.parquet")[["number", "pc_key_fleet", "link_fleet"]].rename(columns={"pc_key_fleet": "pc_stored", "link_fleet": "stored_rule"})
    t = t.merge(lk, on="number", how="left")
    cand = t["pc_stored"].notna()
    K.log(f"{len(t):,} tickets; with a stored link {int(cand.sum()):,}")
    with Pool(6, initializer=P2._init, initargs=(set(t.loc[cand, "number"]),)) as pool:
        k = pd.concat(pool.map(P2.one, files), ignore_index=True)
    t = t.merge(k, on="number", how="left")                         # k_full, k_short, k_serial, k_text (NaN when the rule gives no unique PC)
    kept = t[["k_full", "k_serial", "k_text"]]
    t["pc"] = kept.bfill(axis=1).iloc[:, 0]
    t["n_kept"] = kept.notna().sum(axis=1)
    t["conflict"] = kept.nunique(axis=1) > 1
    t["tied"] = t["pc"].notna()
    # the strict reading of SPLIT_V1 (stored short-name links dropped, conflicts among all four rules), for the reconciliation
    allk = t[["k_full", "k_short", "k_serial", "k_text"]]
    t["conflict_all4"] = allk.nunique(axis=1) > 1
    K.log(f"tied by the kept rules {int(t['tied'].sum()):,}; conflicts among kept rules {int((t['tied'] & t['conflict']).sum()):,}")
    # PC type and first reading day
    con = duckdb.connect()
    con.execute(f"SET memory_limit='10GB'; SET threads=8; SET temp_directory='{K.TMP}'")
    reg = con.execute(f"""SELECT pc_key AS pc, CASE exclusion WHEN 'in' THEN 'Windows' WHEN 'Mac' THEN 'Mac' WHEN 'virtual machine' THEN 'VM'
        WHEN 'retired' THEN 'retired' WHEN 'Mac (retired)' THEN 'retired' WHEN 'other (retired)' THEN 'retired' WHEN 'virtual machine (retired)' THEN 'retired' ELSE 'other' END AS ptype
        FROM read_parquet('{K.REG}')""").df()
    t = t.merge(reg, on="pc", how="left")
    tf = [f for f in sorted(glob.glob(str(K.ROOT / "data/store/fleet/telemetry/*.parquet"))) if not (os.path.basename(f).startswith("2026-W") and int(os.path.basename(f)[6:8]) > 38)]
    first = con.execute(f"SELECT pc_key AS pc, min(CAST(date AS DATE)) AS first_day FROM read_parquet({tf}) WHERE CAST(date AS DATE) <= DATE '2026-09-18' GROUP BY 1").df()
    t = t.merge(first, on="pc", how="left")
    # agreement of the kept link rules with each other (tied tickets; per PC type of the tied PC): not truth, the only cross-check the data has besides the caller map of LINK_V2
    la = []
    names = {"k_full": "full name", "k_serial": "serial", "k_text": "text name"}
    for grp_name, gm in (("ALL PCs", t["ptype"].isin(K.WORK)), ("Windows", t["ptype"] == "Windows"), ("Mac", t["ptype"] == "Mac"), ("VM", t["ptype"] == "VM")):
        d = t[t["tied"] & gm]
        for c1, n1 in names.items():
            fires = d[c1].notna()
            others = [c for c in names if c != c1]
            n_other = d[others].notna().sum(axis=1)
            agree = (d[others].eq(d[c1], axis=0)).sum(axis=1)
            dis = (d[others].notna() & d[others].ne(d[c1], axis=0)).sum(axis=1)
            la.append({"ptype": grp_name, "rule": n1, "tickets_where_the_rule_fires": int(fires.sum()), "alone": int((fires & (n_other == 0)).sum()), "with_another_rule_that_agrees": int((fires & (agree > 0) & (dis == 0)).sum()),
                       "with_another_rule_that_disagrees": int((fires & (dis > 0)).sum()), "agreement_rate_when_another_rule_fires": round(float((fires & (agree > 0) & (dis == 0)).sum() / max(int((fires & (n_other > 0)).sum()), 1)), 4),
                       "pcs": int(d.loc[fires, c1].nunique()), "max_tickets_on_one_pc": int(d.loc[fires, c1].value_counts().iloc[0]) if fires.any() else 0})
    K.write_csv(pd.DataFrame(la), "s0_link_agreement.csv")
    t["readings_before"] = t["tied"] & t["first_day"].notna() & (pd.to_datetime(t["first_day"]) < t["opened"].dt.normalize())
    K.log("first reading days read (days up to 18 Sep only)")

    # ------------------------------------------------------------------ text pass for the tickets that reach the population (tied, no conflict, readings before, W/M/V)
    reach = t["tied"] & ~t["conflict"] & t["readings_before"] & t["ptype"].isin(K.WORK)
    need = set(t.loc[reach, "number"])
    parts = []
    for f in files:
        x = pd.read_parquet(f, columns=["number", "category", "subcategory", "u_ci_class_name", "short_description"])
        parts.append(x[x["number"].isin(need)])
    X = pd.concat(parts, ignore_index=True)
    sub = t[reach].merge(X, on="number", how="left").reset_index(drop=True)
    cat = sub["category"].fillna("").astype(str)
    sb = sub["subcategory"].fillna("").astype(str)
    ci = sub["u_ci_class_name"].fillna("").astype(str)
    title = sub["short_description"].fillna("").astype(str).str.lower()
    mod = load_rules()
    rules = mod.build(cat, sb, ci, title)
    F = {r[0]: r[3].to_numpy() for r in rules}
    fam = {r[0]: r[1] for r in rules}
    rule_text = {r[0]: r[2] for r in rules}
    ISS = list(cfg["issues"])
    LEFT = list(cfg["left_out_device_issues"])
    other_hw = [n for n in F if fam[n] == "Hardware" and n not in ISS + LEFT]
    out = sub[["pc", "ptype", "opened", "resolved", "h", "state", "assignment_group", "stored_rule", "k_full", "k_serial", "k_text", "n_kept"]].copy()
    out["open_forever"] = out["resolved"].isna() & out["state"].isin(OPEN_STATES)
    for i, n in enumerate(ISS):
        out[f"t{i}"] = F[n]
    for i, n in enumerate(LEFT):
        out[f"x{i}"] = F[n]
    out["any_target"] = out[[f"t{i}" for i in range(len(ISS))]].any(axis=1)
    out["any_left"] = out[[f"x{i}" for i in range(len(LEFT))]].any(axis=1)
    out["any_other_hw"] = np.any([F[n] for n in other_hw], axis=0)
    out["any_rule"] = np.any([v for v in F.values()], axis=0)
    # bulk-closed Freezing tickets
    bc = cfg["population"]["bulk_closed_out"]
    fi = ISS.index(bc["issue"])
    out["bulk_closed"] = ((out["assignment_group"] == bc["assignment_group"]) & out[f"t{fi}"] & (out["opened"] >= pd.Timestamp(bc["opened_from"])) & (out["opened"] < pd.Timestamp(bc["opened_to"]) + pd.Timedelta(days=1))
                          & (out["resolved"] >= pd.Timestamp(bc["resolved_from"])) & (out["resolved"] < pd.Timestamp(bc["resolved_to"]) + pd.Timedelta(days=1)))
    K.log(f"bulk-closed Freezing tickets found: {int(out['bulk_closed'].sum())} (expected {bc['expected_tickets']})")
    out["sat"] = out["opened"].dt.normalize() - pd.to_timedelta((out["opened"].dt.normalize().dt.dayofweek + 2) % 7, unit="D")
    out["alert_week"] = out["sat"].dt.isocalendar().week.astype(int)
    out["iso_week"] = out["opened"].dt.isocalendar().week.astype(int)
    out["short_stored"] = out["stored_rule"] == "short name"
    K.DATA.mkdir(parents=True, exist_ok=True)
    out.drop(columns=["state", "assignment_group"]).to_parquet(K.DATA / "tickets_p.parquet", index=False)
    meta = pd.DataFrame({"rule": list(F), "family": [fam[n] for n in F], "text": [rule_text[n] for n in F]})
    meta.to_csv(K.TMP / "rules_meta.csv", index=False)

    # ------------------------------------------------------------------ the funnel masks over all tickets (written as aggregates by s1_counts.py from this small table)
    fun = t[["opened", "resolved", "h", "tied", "conflict", "conflict_all4", "readings_before", "ptype", "stored_rule", "pc", "number"]].copy()
    fun["reach"] = reach
    fun["bulk_closed"] = False
    fun.loc[fun["number"].isin(set(sub.loc[out["bulk_closed"].to_numpy(), "number"])), "bulk_closed"] = True
    fun["iso_week"] = fun["opened"].dt.isocalendar().week.astype(int)
    fun["sat_week"] = (fun["opened"].dt.normalize() - pd.to_timedelta((fun["opened"].dt.normalize().dt.dayofweek + 2) % 7, unit="D")).dt.isocalendar().week.astype(int)
    fun.drop(columns=["number", "pc"]).to_parquet(K.DATA / "funnel_tickets.parquet", index=False)
    K.log(f"population tickets {len(out):,}; free disk {K.free_gb():.1f} GB")


if __name__ == "__main__":
    main()
