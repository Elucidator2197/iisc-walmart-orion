"""Step 12: profile the raw Orion detail tables that have NO store copy (items 0a, 0b, 1 to 7), plus raw core_readings_daily for check 0a.
Two scans of the raw gz files per table (DuckDB read_json, only the PC and date fields for pass A):
  A (full data)  -> `daily`  (pc, day, rows)  -> coverage
  B (1-in-20 PC sample, same hash rule as step 0) -> `s` (all fields; long text fields cut to their first character) -> column statistics
The day of a row is its own `load_date` (device_user_weekly: the week in `wk`). The PC is the short computer_name, lower case; it is only
matched to the registry, never written out. Raw tables that also exist in the store (d3_*) are not read: the store copy is used (step 11).
Run in the background: .venv/bin/python3 docs/eda/orion/scripts/12_raw_tables.py [table ...]   (log: docs/eda/orion/run.log)"""
import sys, os, glob, time, traceback
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import engine
import pandas as pd

D = "data/raw/orion/"
RAW_ONLY = ["core_readings_daily", "device_user_weekly", "application_crash_daily_log", "battery_daily_detail", "device_driver_errors_daily_detail", "device_performance_category_daily_detail",
            "dhcp_interface_daily_detail", "wireless_network_daily_detail", "device_drivers_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary",
            "hygiene_checks_daily_summary", "network_adapter_daily_detail", "device_daily_detail", "installed_application_daily_detail", "top_process_metric_daily_detail",
            "application_performance_daily_summary", "system_events_daily_log", "event_details_daily_log"]
LONG_TEXT = {"message", "event_evidence", "status_message", "additional_data", "custom_tags", "last_logged_in_user", "ad_primary_user", "process_name", "application_name", "driver_name", "hardware_id", "driver_id"}
ONLY = sys.argv[1:]
S = salt().replace("'", "''")

os.makedirs(SCR + "samples", exist_ok=True); os.makedirs(SCR + "daily", exist_ok=True)
con = connect()
con.execute(f"CREATE TABLE rg AS SELECT * FROM read_parquet('{SCR}registry_groups.parquet')")
NREG = con.execute("SELECT count(*) FROM rg").fetchone()[0]
con.execute("CREATE TABLE reghosts AS SELECT DISTINCT lower(trim(split_part(host,'.',1))) AS h FROM rg")
for name in RAW_ONLY:
    if ONLY and name not in ONLY:
        continue
    if not os.environ.get("FORCE") and os.path.exists(f"{SCR}parts/{name}/correlations_top30.csv"):
        log(f"skip {name} (done)"); continue
    t0 = time.time(); g = check_disk(name)
    files = sorted(glob.glob(f"{D}{name}/*/*.jsonl.gz"))
    dd = pd.read_csv(f"docs/eda/step0/dict/data__raw__orion__{name}.jsonl_gz.columns.csv")
    types = {r.column: str(r.type).split("(")[0] for r in dd.itertuples()}
    log(f"[{name}] start; {len(files)} files; free disk {g:.1f} GB")
    try:
        pccol = "computer_name" if "computer_name" in types else "host"
        daycol = "load_date" if "load_date" in types else "wk"
        cols = {pccol: "VARCHAR", daycol: "DATE" if daycol == "load_date" else "VARCHAR"}
        pcexpr, extra_drop = pccol, []
        if pccol == "computer_name" and "host" in types:     # some files of these tables carry the PC only in `host` (and the date only in `day`)
            cols["host"] = "VARCHAR"; pcexpr = "coalesce(computer_name, host)"; extra_drop.append("host")
        dayexpr = "load_date" if daycol == "load_date" else "(DATE '2025-12-29' + (CAST(substr(wk,7,2) AS INT) - 1) * 7)"
        if daycol == "load_date" and "day" in types:
            cols["day"] = "DATE"; dayexpr = "coalesce(load_date, day)"; extra_drop.append("day")
        fl = "[" + ", ".join("'" + f + "'" for f in files) + "]"
        opt = "format='newline_delimited', ignore_errors=true, maximum_object_size=268435456, compression='gzip'"
        narrow = ", ".join(f"'{k}': '{v}'" for k, v in cols.items())
        # pass A: PC-days, full data
        con.execute(f"""CREATE OR REPLACE TABLE daily0 AS SELECT lower(trim(split_part({pcexpr},'.',1))) AS pcid, {dayexpr} AS day, count(*) AS n
                        FROM read_json({fl}, columns={{{narrow}}}, {opt}) WHERE {pcexpr} IS NOT NULL GROUP BY 1, 2""")
        con.execute("CREATE OR REPLACE TABLE daily AS SELECT d.*, (d.pcid IN (SELECT h FROM reghosts)) AS in_reg FROM daily0 d WHERE day IS NOT NULL")
        con.execute("DROP TABLE daily0")
        engine.coverage(con, name, NREG, "host")
        con.execute(f"COPY daily TO '{SCR}daily/{name}.parquet' (FORMAT parquet, COMPRESSION zstd)")
        log(f"[{name}] pass A (coverage) done in {time.time() - t0:.0f}s")
        # pass B: 1-in-20 PC sample, all fields (long text cut to 1 character)
        allcols = {c: ("VARCHAR" if t not in ("DATE", "BIGINT", "DOUBLE", "INTEGER", "BOOLEAN") else t) for c, t in types.items()}
        full = ", ".join(f"'{k}': '{v}'" for k, v in allcols.items())
        proj = [f"left({qi(c)}, 1) AS {qi(c)}" if c in LONG_TEXT else qi(c) for c in allcols if c not in (pccol, daycol, "computer_id", *extra_drop)]
        con.execute(f"""CREATE OR REPLACE TABLE s AS SELECT pcid, {dayexpr} AS day{(', ' + ', '.join(proj)) if proj else ''} FROM
                        (SELECT *, lower(trim(split_part({pcexpr},'.',1))) AS pcid FROM read_json({fl}, columns={{{full}}}, {opt}) WHERE {pcexpr} IS NOT NULL)
                        WHERE hash('{S}' || pcid) % {SAMPLE_MOD} = 0""")
        nrows = con.execute("SELECT count(*) FROM s").fetchone()[0]
        con.execute(f"COPY s TO '{SCR}samples/{name}.parquet' (FORMAT parquet, COMPRESSION zstd)")
        log(f"[{name}] pass B (sample) done, {nrows} sample rows, {time.time() - t0:.0f}s")
        num, oth, tmap = engine.numeric_view(con, name)
        cs, wk = engine.column_stats(con, name, num, oth, tmap)
        engine.drift(name, wk)
        engine.groups(con, name, num, "host")
        engine.correlations(con, name, num, cs)
        if name == "core_readings_daily":
            engine.within_between(con, name, num)
        log(f"[{name}] done in {time.time() - t0:.0f}s; numeric columns {len(num)}, other {len(oth)}")
    except Exception as e:
        log(f"[{name}] FAILED: {e!r}"); log(traceback.format_exc()[-800:])
log("12_raw_tables finished")
