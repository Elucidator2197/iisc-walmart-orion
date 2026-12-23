"""Exact ticket counts of the 8 issues per block and per week (population P, week = ISO week the ticket opened).
Blocks: train W22-W31, validation W32-W36, test W37-W41, live W42-W43. Resolution = resolved - opened, in days; negative or outside
2026-01-01..2026-10-25 values are dropped (counted as 'no usable resolution'). Flag: fewer than 30 tickets in a block.
Reads P.parquet written by 02_funnel_and_population.py (scratch). Run: python3 -I docs/eda/issues/scripts/04_block_counts.py <P.parquet>"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import issue_rules
OUT = "docs/eda/issues/"
ISS = ["Slow / unresponsive", "Freezing / hanging", "Crash / blue screen / restart", "Boot / power", "Disk space / storage", "Driver reinstall", "Wi-Fi", "Battery / charger"]
BLOCKS = {"train W22-W31": (22, 31), "validation W32-W36": (32, 36), "test W37-W41": (37, 41), "live W42-W43": (42, 43)}
P = pd.read_parquet(sys.argv[1]).reset_index(drop=True)
cat = P["category"].fillna("").astype(str); sub = P["subcategory"].fillna("").astype(str); ci = P["u_ci_class_name"].fillna("").astype(str)
t = P["short_description"].fillna("").astype(str).str.lower()
R = {r[0]: r[3].to_numpy() for r in issue_rules.build(cat, sub, ci, t)}
M = pd.DataFrame({i: R[i] for i in ISS})
P["wk"] = pd.to_datetime(P["opened"]).dt.isocalendar().week.astype(int)
P["days"] = (pd.to_datetime(P["resolved"]) - pd.to_datetime(P["opened"])).dt.total_seconds() / 86400
bad = (P["days"] < 0) | (pd.to_datetime(P["opened"]) < "2026-01-01") | (pd.to_datetime(P["resolved"]) >= "2026-10-26")
P.loc[bad, "days"] = np.nan
P["no_resolved_time"] = P["resolved"].isna()
n_issues = M.sum(axis=1)

def row(mask, label, scope):
    s = P[mask]
    return dict(scope=scope, issue=label, tickets=int(mask.sum()), distinct_pcs=s["pc"].nunique(), tickets_without_resolved_time=int(s["no_resolved_time"].sum()),
                tickets_with_usable_resolution=int(s["days"].notna().sum()), median_res_days=s["days"].median(), p90_res_days=s["days"].quantile(.9), total_res_hours=24 * s["days"].sum())

def table(ranges):
    out = []
    for name, (a, b) in ranges.items():
        inb = P["wk"].between(a, b).to_numpy()
        for i in ISS:
            r = row(M[i].to_numpy() & inb, i, name); r["flag_under_30"] = r["tickets"] < 30; out.append(r)
        r = row((n_issues >= 1).to_numpy() & inb, "TOTAL of the 8 (each ticket once)", name); r["tickets_fitting_2_or_more"] = int(((n_issues >= 2).to_numpy() & inb).sum()); r["flag_under_30"] = r["tickets"] < 30; out.append(r)
    return pd.DataFrame(out)
B = table(BLOCKS); B.to_csv(OUT + "T4_issue_counts_by_block.csv", index=False)
W = table({f"W{w:02d}": (w, w) for w in range(22, 44)}).rename(columns={"scope": "week"}); W.to_csv(OUT + "T4b_issue_counts_by_week.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
print(B.drop(columns=["tickets_with_usable_resolution"]).round(2).to_string())
