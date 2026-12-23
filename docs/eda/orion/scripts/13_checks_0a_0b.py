"""Step 13: evidence for checks 0a and 0b from the telemetry file column `pulls`, the three PULL_MANIFEST.csv files and the raw file tree.
Writes: 0a_telemetry_rows_by_pull_and_week.csv, 0a_raw_core_readings_files.csv, 0a_manifest_core_readings.csv, 0b_manifest_by_table_and_pull.csv
No PC names are read (only the `pulls` label, dates and the pull manifests).
Run: .venv/bin/python3 docs/eda/orion/scripts/13_checks_0a_0b.py"""
import sys, os, glob
sys.path.insert(0, "docs/eda/orion/scripts")
from common import *
import pandas as pd

log("13_checks_0a_0b start")
con = connect()
# telemetry rows per week (row's own date) by pull label, and distinct PCs per pull label
d = con.execute(f"""SELECT {week_of('CAST(date AS DATE)')} AS week, pulls AS pull_label, count(*) AS rows, count(DISTINCT pc_key) AS distinct_pcs
                    FROM read_parquet('data/store/fleet/telemetry/*.parquet') GROUP BY 1, 2 ORDER BY 1, 2""").df()
d.to_csv(OUT + "0a_telemetry_rows_by_pull_and_week.csv", index=False)
# pull manifests
m = pd.concat([pd.read_csv(f).assign(manifest=f.split("/")[-2]) for f in sorted(glob.glob("data/raw/orion/_pulls/*/PULL_MANIFEST.csv"))])
m = m[m["source"] == "orion"].copy()
m["notes_short"] = m["notes"].fillna("").str[:110]
core = m[m["table"] == "core_readings_daily"].groupby(["pull", "group"]).agg(files=("file", "size"), rows=("rows", "sum"), pcs_max=("pcs", "max"), first_day=("first_day", "min"), last_day=("last_day", "max")).reset_index()
core.to_csv(OUT + "0a_manifest_core_readings.csv", index=False)
b = m.groupby(["table", "pull", "group"]).agg(files=("file", "size"), rows=("rows", "sum"), pcs_max=("pcs", "max"), first_day=("first_day", "min"), last_day=("last_day", "max"),
                                              what=("notes_short", lambda s: s.value_counts().index[0] if len(s) else "")).reset_index()
b.to_csv(OUT + "0b_manifest_by_table_and_pull.csv", index=False)
# raw core_readings_daily file tree: folder week, file name stem (pull label), size, first/last load_date of the folder
rows = []
for f in sorted(glob.glob("data/raw/orion/core_readings_daily/*/*")):
    rows.append(dict(folder_week=f.split("/")[-2], file_stem=os.path.basename(f).split(".")[0], suffix=".".join(os.path.basename(f).split(".")[1:]), size_mb=round(os.path.getsize(f) / 1e6, 2)))
pd.DataFrame(rows).to_csv(OUT + "0a_raw_core_readings_files.csv", index=False)
log("13_checks_0a_0b done")
