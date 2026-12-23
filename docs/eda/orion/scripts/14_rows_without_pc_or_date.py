"""Step 14: for every raw table of step 12, how many raw rows have no usable PC or no usable date (so they cannot enter the weekly coverage).
Writes 1_raw_rows_without_pc_or_date.csv.  Run in the background: .venv/bin/python3 docs/eda/orion/scripts/14_rows_without_pc_or_date.py"""
import sys, glob, os
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import pandas as pd

D = "data/raw/orion/"
RAW = ["core_readings_daily", "device_user_weekly", "application_crash_daily_log", "battery_daily_detail", "device_driver_errors_daily_detail", "device_performance_category_daily_detail",
       "dhcp_interface_daily_detail", "wireless_network_daily_detail", "device_drivers_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary",
       "hygiene_checks_daily_summary", "network_adapter_daily_detail", "device_daily_detail", "installed_application_daily_detail", "top_process_metric_daily_detail",
       "application_performance_daily_summary", "system_events_daily_log", "event_details_daily_log"]
con = connect(); out = []
for name in RAW:
    check_disk(name)
    files = sorted(glob.glob(f"{D}{name}/*/*.jsonl.gz"))
    dd = pd.read_csv(f"docs/eda/step0/dict/data__raw__orion__{name}.jsonl_gz.columns.csv"); types = {r.column: str(r.type).split("(")[0] for r in dd.itertuples()}
    cols = {c: ("DATE" if types[c] == "DATE" else "VARCHAR") for c in ("computer_name", "host", "load_date", "day", "wk") if c in types}
    pc = "coalesce(computer_name, host)" if ("computer_name" in cols and "host" in cols) else ("computer_name" if "computer_name" in cols else "host")
    dt = "coalesce(load_date, day)" if ("load_date" in cols and "day" in cols) else ("load_date" if "load_date" in cols else "wk")
    fl = "[" + ", ".join("'" + f + "'" for f in files) + "]"
    spec = ", ".join(f"'{k}': '{v}'" for k, v in cols.items())
    r = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE {pc} IS NULL OR trim({pc}) = ''), count(*) FILTER (WHERE {dt} IS NULL)
                        FROM read_json({fl}, columns={{{spec}}}, format='newline_delimited', ignore_errors=true, maximum_object_size=268435456, compression='gzip')""").fetchone()
    out.append(dict(table=name, rows=r[0], rows_without_pc=r[1], rows_without_date=r[2], pc_field=pc, date_field=dt))
    log(f"[14] {name}: {r}")
pd.DataFrame(out).to_csv(OUT + "1_raw_rows_without_pc_or_date.csv", index=False)
log("14_rows_without_pc_or_date done")
