"""23-T independent recount: four rows of Table 3.5 in pure DuckDB SQL (no numpy statistic, no arrays), same definition. Compares with results_<tag>.json of n1_normals.py.

Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/NORMALS_23T_scripts/n2_recount.py run1
"""
import glob
import json
import os
import shutil
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path("<project>")
os.chdir(ROOT)
TAG = sys.argv[1] if len(sys.argv) > 1 else "run1"
OUT = ROOT / "reports" / "normals_23t"
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
el = pd.read_parquet("results/frame_v3b/frame/gap1/eligible_all.parquet", columns=["pc_key", "wk", "ref_day"])
uni = np.unique(el["pc_key"].to_numpy())
sample = uni[np.random.default_rng(0).choice(len(uni), 50000, replace=False)]
el = el[el["wk"].between(29, 35)]
con = duckdb.connect()
con.execute("SET threads=4; SET memory_limit='6GB'")
con.register("el_df", el.assign(S=pd.to_datetime(el["ref_day"]).dt.date)[["pc_key", "S"]])
con.register("smp_df", pd.DataFrame({"pc_key": sample}))
con.execute("CREATE TEMP TABLE scored AS SELECT pc_key, S FROM el_df")                       # all scored PC-Saturdays
con.execute("CREATE TEMP TABLE smp AS SELECT * FROM smp_df")
P = pd.read_parquet("results/issue_b_refresh/population/P.parquet", columns=["pc", "opened", "any_target"] + [f"t{i}" for i in range(8)])
P = P[P["any_target"]].assign(d=lambda x: pd.to_datetime(x["opened"]).dt.date).rename(columns={"pc": "pc_key"})
con.register("tk_df", P[["pc_key", "d"] + [f"t{i}" for i in range(8)]])
# per scored PC-Saturday: ticket in S+1..S+7 (any of the 8 / each issue)
con.execute("CREATE TEMP TABLE lab AS SELECT s.pc_key, s.S, " + ", ".join(f"coalesce(bool_or(k.t{i}), false) AS t{i}" for i in range(8)) +
            ", count(k.d) > 0 AS any8 FROM scored s LEFT JOIN tk_df k ON k.pc_key = s.pc_key AND k.d BETWEEN s.S + 1 AND s.S + 7 GROUP BY s.pc_key, s.S")


def files(glob_pat):
    pats = glob_pat if isinstance(glob_pat, list) else [glob_pat]
    return [f for g in pats for f in sorted(glob.glob(g)) if 28 <= int(os.path.basename(f)[6:8]) <= 35]


NUM = lambda c: f"NULLIF(NULLIF(try_cast({c} AS DOUBLE), -99999), 99999)"
ROWS = {  # label: (glob, date column, value SQL, issue index)
    "CPU use": ("data/store/fleet/telemetry/2026-W*.parquet", "date", NUM("cpu_util"), 0),
    "Free disk share": ("data/store/fleet/telemetry/2026-W*.parquet", "date", "100.0 - " + NUM("disk_pct"), 4),
    "Driver error rows per day": ("data/features/backfill_vpn2_tables/driver_errors_daily/2026-W*.parquet", "day", NUM("de_error_rows"), 5),
    "Battery health": (["data/features/addon_tables/backfill_vpn1__battery_daily/2026-W*.parquet", "data/features/addon_tables/orion_raw__battery_daily/2026-W*.parquet"], "day", f"CASE WHEN {NUM('bat_health_pct')} > 120 THEN NULL ELSE {NUM('bat_health_pct')} END", 7)}
HIGH = {"CPU use": True, "Free disk share": False, "Driver error rows per day": True, "Battery health": False}
res = json.load(open(OUT / f"results_{TAG}.json"))["table"]
res = {r["reading"]: r for r in res}
out = []
for label, (g, dc, v, iss) in ROWS.items():
    fl = files(g)
    con.execute(f"CREATE OR REPLACE TEMP TABLE dv AS SELECT pc_key, CAST({dc} AS DATE) AS d, max({v}) AS v FROM read_parquet({fl}, union_by_name=true) WHERE CAST({dc} AS DATE) BETWEEN DATE '2026-07-11' AND DATE '2026-08-28' GROUP BY 1, 2")
    con.execute("CREATE OR REPLACE TEMP TABLE st AS SELECT l.*, a.m, a.n FROM lab l JOIN (SELECT s.pc_key, s.S, avg(dv.v) AS m, count(dv.v) AS n FROM scored s JOIN dv ON dv.pc_key = s.pc_key AND dv.d BETWEEN s.S - 7 AND s.S - 1 GROUP BY 1, 2) a "
                "ON a.pc_key = l.pc_key AND a.S = l.S WHERE a.n >= 4")
    pc = 0.95 if HIGH[label] else 0.05
    r1 = con.execute(f"SELECT count(*), quantile_cont(m, 0.5), quantile_cont(m, 0.25), quantile_cont(m, 0.75), quantile_cont(m, {pc}), quantile_cont(m, 0.5) FILTER (WHERE NOT any8) FROM st WHERE pc_key IN (SELECT pc_key FROM smp)").fetchone()
    n_nt = con.execute("SELECT count(*) FROM st WHERE NOT any8 AND pc_key IN (SELECT pc_key FROM smp)").fetchone()[0]
    r2 = con.execute(f"SELECT count(*), quantile_cont(m, 0.5) FROM st WHERE t{iss}").fetchone()
    a = res[label]
    pairs = [("n_sample", r1[0], a["n_sample"]), ("normal", r1[1], a["normal"]), ("p25", r1[2], a["p25"]), ("p75", r1[3], a["p75"]), ("unusual", r1[4], a["unusual"]),
             ("no_ticket_median", r1[5], a["no_ticket_median"]), ("n_no_ticket", n_nt, a["n_no_ticket"]), ("n_before", r2[0], a["n_before"]), ("before_median", r2[1], a["before_median"])]
    for k, x, y in pairs:
        out.append(dict(reading=label, field=k, sql=float(x), numpy=float(y), abs_diff=abs(float(x) - float(y))))
D = pd.DataFrame(out)
D.to_csv(OUT / f"recount_sql_vs_{TAG}.csv", index=False)
print(D.to_string())
print("max abs diff", D["abs_diff"].max())
