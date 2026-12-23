"""Step 11: profile telemetry and every store d3_* table (items 0b, 1 to 6). Full data for coverage, 1-in-20 PC sample for the rest.
One table at a time; parts go to SCR/parts/<table>/, samples to SCR/samples/<table>.parquet.
Run in the background: .venv/bin/python3 docs/eda/orion/scripts/11_store_tables.py  (log: docs/eda/orion/run.log)"""
import sys, os, glob, time, traceback
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import engine
import pandas as pd

os.makedirs(SCR + "samples", exist_ok=True); os.makedirs(SCR + "daily", exist_ok=True)
BASE = "data/store/fleet/"
TABLES = [("telemetry", BASE + "telemetry/*.parquet", "CAST(date AS DATE)", "date")]
for d in sorted(os.listdir(BASE + "extra")):
    if d.startswith("d3_"):
        wk = d.startswith("d3_users_all")
        TABLES.append((d, BASE + f"extra/{d}/*.parquet",
                       "(DATE '2025-12-29' + (CAST(substr(wk,7,2) AS INT) - 1) * 7)" if wk else "CAST(day AS DATE)", "wk" if wk else "day"))
ONLY = [a for a in sys.argv[1:]]

con = connect()
con.execute(f"CREATE TABLE rg AS SELECT * FROM read_parquet('{SCR}registry_groups.parquet')")
NREG = con.execute("SELECT count(*) FROM rg").fetchone()[0]
for name, glb, dayexpr, daycol in TABLES:
    if ONLY and name not in ONLY:
        continue
    if not os.environ.get("FORCE") and os.path.exists(f"{SCR}parts/{name}/within_between.csv" if name == "telemetry" else f"{SCR}parts/{name}/correlations_top30.csv"):
        log(f"skip {name} (done)"); continue
    t0 = time.time(); g = check_disk(name)
    log(f"[{name}] start; free disk {g:.1f} GB")
    try:
        src = safe_parquet(glb) if name in ("d3_remediation__remediation_actions", "d3_device_extra__device_extra_daily", "d3_predictions__slowness_predictions", "d3_predictions__stability_predictions", "d3_predictions__storage_predictions") else f"read_parquet('{glb}', union_by_name=true)"
        con.execute(f"""CREATE OR REPLACE TABLE daily AS SELECT pc_key AS pcid, {dayexpr} AS day, count(*) AS n, (pc_key IN (SELECT pc_key FROM rg)) AS in_reg
                        FROM {src} GROUP BY 1, 2, 4""")
        engine.coverage(con, name, NREG, "pc_key")
        con.execute(f"COPY daily TO '{SCR}daily/{name}.parquet' (FORMAT parquet, COMPRESSION zstd)")
        if name != "telemetry" and daycol == "day":     # does the table's `date` column differ from `day`?
            d = con.execute(f"SELECT count(*), count(*) FILTER (WHERE CAST(date AS DATE) <> CAST(day AS DATE)) FROM {src}").fetchone()
            engine.part(name, "date_vs_day", pd.DataFrame([dict(rows=d[0], rows_date_differs_from_day=d[1])]))
        excl = "pc_key, date" if name == "telemetry" else ("pc_key" if daycol == "wk" else "pc_key, day")
        con.execute(f"""CREATE OR REPLACE TABLE s AS SELECT pc_key AS pcid, {dayexpr} AS day, * EXCLUDE ({excl}) FROM {src}
                        WHERE pc_key IN (SELECT pc_key FROM rg WHERE in_sample)""")
        nrows = con.execute("SELECT count(*) FROM s").fetchone()[0]
        con.execute(f"COPY s TO '{SCR}samples/{name}.parquet' (FORMAT parquet, COMPRESSION zstd)")
        log(f"[{name}] coverage done, sample rows {nrows}")
        num, oth, types = engine.numeric_view(con, name)
        cs, wk = engine.column_stats(con, name, num, oth, types)
        engine.drift(name, wk)
        engine.groups(con, name, num, "pc_key")
        engine.correlations(con, name, num, cs)
        if name == "telemetry":
            engine.within_between(con, name, num)
        log(f"[{name}] done in {time.time() - t0:.0f}s; numeric columns {len(num)}, other {len(oth)}")
    except Exception as e:
        log(f"[{name}] FAILED: {e!r}"); log(traceback.format_exc()[-600:])
log("11_store_tables finished")
