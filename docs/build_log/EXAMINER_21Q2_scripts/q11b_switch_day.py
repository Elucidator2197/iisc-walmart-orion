"""21-Q2 item 11, follow-up: the day on which the core readings change, and the values the event and crash readings take before and after. Stored daily tables W28-W32 only."""
import duckdb, pandas as pd
from ew.core import paths
t = paths.get_fleet_store() / "telemetry"
con = duckdb.connect(); con.execute("SET threads=1; SET memory_limit='4GB'")
fs = [str(t / f"2026-W{w}.parquet") for w in (28, 29, 30, 31, 32)]
q = ("SELECT CAST(date AS DATE) AS day, count(*) AS rows, quantile_cont(perf_score,0.5) AS perf_p50, quantile_cont(event_total,0.5) AS evt_p50, quantile_cont(event_total,0.9) AS evt_p90, "
     "quantile_cont(event_appcrash,0.9) AS appcrash_p90, avg(CASE WHEN event_appcrash>0 THEN 1.0 ELSE 0 END) AS appcrash_share_pos, quantile_cont(crash_count,0.9) AS crash_p90, avg(CASE WHEN crash_count>0 THEN 1.0 ELSE 0 END) AS crash_share_pos, "
     "quantile_cont(mem_pressure,0.5) AS mp_p50, avg(CASE WHEN cpu_queue IS NULL THEN 1.0 ELSE 0 END) AS cpuq_missing FROM read_parquet(" + str(fs) + ") GROUP BY 1 ORDER BY 1")
d = con.execute(q).df(); d.to_csv("reports/examiner_21q2/q11b_daily_around_the_switch.csv", index=False); print(d.round(3).to_string())
for nm, w in (("W29 (week 8)", 29), ("W32 (week 11)", 32)):
    for c in ("event_appcrash", "crash_count", "event_total"):
        v = con.execute(f"SELECT {c} AS v, count(*) AS n FROM read_parquet('{t}/2026-W{w}.parquet') WHERE {c} IS NOT NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 6").df()
        tot = con.execute(f"SELECT count({c}), count(DISTINCT {c}), avg(CASE WHEN {c}>0 THEN 1.0 ELSE 0 END), max({c}) FROM read_parquet('{t}/2026-W{w}.parquet')").fetchone()
        print(nm, c, "non-missing", tot[0], "distinct values", tot[1], "share >0", round(tot[2], 4), "max", tot[3], "top values", dict(zip(v.v.round(2), v.n)))
