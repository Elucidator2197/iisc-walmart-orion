"""Recount (a): in the step-10i re-pull of top_process_metric_daily_detail, count PC-days whose metric_max is exactly 99999.0, empty, or >= 99,999 (counts only)."""
import duckdb, glob
G = "data/raw/orion/backfill_vpn2/top_process_metric_daily_detail/*.csv.gz"
con = duckdb.connect()
con.execute("PRAGMA threads=4")
con.execute(f"create view t as select try_cast(metric_max as double) m, metric_max s, day from read_csv('{G}', header=true, all_varchar=true, union_by_name=true, sample_size=-1)")
q = lambda sql: con.execute(sql).fetchall()[0]
print("files", len(glob.glob(G)))
print("rows, exactly 99999.0, empty/NULL, unparseable-nonempty, >=99999, >=99999 and !=99999.0, >1e12, negative:",
      q("""select count(*), count(*) filter (m = 99999.0), count(*) filter (s is null or trim(s) = ''),
                 count(*) filter (m is null and s is not null and trim(s) <> ''), count(*) filter (m >= 99999),
                 count(*) filter (m >= 99999 and m <> 99999.0), count(*) filter (m > 1e12), count(*) filter (m < 0) from t"""))
print("days with exactly 99999.0:", q("select count(distinct day) from t where m = 99999.0")[0])
print("sentinel text -99999:", q("select count(*) from t where s in ('-99999','-99999.0')")[0])
