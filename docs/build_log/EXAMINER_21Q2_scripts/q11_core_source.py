"""21-Q2 item 11: the core telemetry store by week: which pull each row comes from, and median / 90th percentile of the main readings, weeks 6-9 (W27-W30) against weeks 10-13 (W31-W34). Stored daily tables of W22-W36 only (nothing later).
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q2_scripts/q11_core_source.py"""
import sys
import duckdb
import numpy as np
import pandas as pd
from ew.core import paths

OUT = "reports/examiner_21q2"
t = paths.get_fleet_store() / "telemetry"
R = ["perf_score", "cpu_util", "cpu_kernel", "cpu_queue", "mem_util", "mem_pressure", "disk_pct", "disk_free", "uptime", "event_total", "event_netlat", "event_appcrash", "event_mem", "event_netoutage", "crash_count"]
con = duckdb.connect()
con.execute("SET threads=1; SET memory_limit='6GB'")
rows, srcs = [], []
for w in range(22, 37):
    f = t / f"2026-W{w:02d}.parquet"
    wk = w - 21
    n = con.execute(f"SELECT count(*), count(DISTINCT pc_key) FROM read_parquet('{f}')").fetchone()
    s = con.execute(f"SELECT pulls, count(*) AS n FROM read_parquet('{f}') GROUP BY 1 ORDER BY 2 DESC").df()
    s["week_number"], s["iso_week"], s["rows"] = wk, w, n[0]
    srcs.append(s)
    q = ", ".join(f"quantile_cont({r}, 0.5) AS {r}_p50, quantile_cont({r}, 0.9) AS {r}_p90, count({r}) AS {r}_n" for r in R)
    d = con.execute(f"SELECT {q} FROM read_parquet('{f}')").df().iloc[0].to_dict()
    d.update(week_number=wk, iso_week=w, pc_days=n[0], pcs=n[1])
    rows.append(d)
    print("W", w, flush=True)
W = pd.DataFrame(rows)
W.to_csv(f"{OUT}/q11_core_by_week.csv", index=False)
pd.concat(srcs).to_csv(f"{OUT}/q11_pull_source_by_week.csv", index=False)
# weeks 6-9 against 10-13: pooled daily values, same quantiles
def pool(ws):
    fs = [str(t / f"2026-W{w + 21:02d}.parquet") for w in ws]
    q = ", ".join(f"quantile_cont({r}, 0.5) AS {r}_p50, quantile_cont({r}, 0.9) AS {r}_p90, avg(CASE WHEN {r} IS NULL THEN 1.0 ELSE 0.0 END) AS {r}_miss" for r in R)
    return con.execute(f"SELECT {q}, count(*) AS n FROM read_parquet({fs})").df().iloc[0]
a, b = pool([6, 7, 8, 9]), pool([10, 11, 12, 13])
# the same PCs in both periods (PCs with rows in both), to take the fleet mix out
fa = [str(t / f"2026-W{w + 21:02d}.parquet") for w in [6, 7, 8, 9]]
fb = [str(t / f"2026-W{w + 21:02d}.parquet") for w in [10, 11, 12, 13]]
con.execute(f"CREATE TEMP TABLE both_pcs AS SELECT pc_key FROM (SELECT DISTINCT pc_key FROM read_parquet({fa})) a JOIN (SELECT DISTINCT pc_key FROM read_parquet({fb})) b USING (pc_key)")
def pool_m(fs):
    q = ", ".join(f"quantile_cont({r}, 0.5) AS {r}_p50, quantile_cont({r}, 0.9) AS {r}_p90" for r in R)
    return con.execute(f"SELECT {q}, count(*) AS n FROM read_parquet({fs}) WHERE pc_key IN (SELECT pc_key FROM both_pcs)").df().iloc[0]
am, bm = pool_m(fa), pool_m(fb)
rows = []
for r in R:
    rows.append({"reading": r, "weeks6_9_p50": a[f"{r}_p50"], "weeks10_13_p50": b[f"{r}_p50"], "weeks6_9_p90": a[f"{r}_p90"], "weeks10_13_p90": b[f"{r}_p90"],
                 "p50_change_pct": 100 * (b[f"{r}_p50"] - a[f"{r}_p50"]) / a[f"{r}_p50"] if a[f"{r}_p50"] else np.nan, "p90_change_pct": 100 * (b[f"{r}_p90"] - a[f"{r}_p90"]) / a[f"{r}_p90"] if a[f"{r}_p90"] else np.nan,
                 "missing_share_weeks6_9": a[f"{r}_miss"], "missing_share_weeks10_13": b[f"{r}_miss"],
                 "same_pcs_p50_6_9": am[f"{r}_p50"], "same_pcs_p50_10_13": bm[f"{r}_p50"], "same_pcs_p90_6_9": am[f"{r}_p90"], "same_pcs_p90_10_13": bm[f"{r}_p90"]})
pd.DataFrame(rows).to_csv(f"{OUT}/q11_core_weeks6_9_vs_10_13.csv", index=False)
pd.DataFrame([{"pc_days_weeks6_9": a["n"], "pc_days_weeks10_13": b["n"], "pc_days_same_pcs_6_9": am["n"], "pc_days_same_pcs_10_13": bm["n"]}]).to_csv(f"{OUT}/q11_counts.csv", index=False)
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).round(3).to_string())
