#!/usr/bin/env python3
"""Prompt D4-local step 2 (core readings, class B): for every raw source of the 15 core readings, per day, the PC-days
in the raw files and how many of them the fleet store (data/fleet/telemetry) holds. The raw PC is matched to the store
by the store's own key (anonymise.key of the lower-cased, trimmed full computer name), so the comparison is exact.
Sources: core_readings_daily (fleet_history, fleet_history_2, retired_pcs, retired_mac_other, older_readings,
newest_readings) and fleet_uniform's four core tables (device_daily_detail, device_performance_daily_summary,
device_performance_event_daily_summary, application_crash_daily_log: a PC-day in any of them, as the store builds it).
Writes runs/2026-10-25_D4local/core_b_days.csv.
"""

import glob
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import anonymise as A  # noqa: E402

RUN = ROOT / "runs" / "2026-10-25_D4local"
CORE4 = ["device_daily_detail", "device_performance_daily_summary", "device_performance_event_daily_summary", "application_crash_daily_log"]


def main():
    con = duckdb.connect(config={"threads": 8, "memory_limit": "8GB", "max_temp_directory_size": "6GB"})
    con.execute(f"SET temp_directory='{ROOT / 'data/fleet/_tmp'}'")
    srcs = {}
    for f in glob.glob(str(ROOT / "data/raw/orion/core_readings_daily/*/*.jsonl.gz")):
        srcs.setdefault(Path(f).name.split(".")[0], []).append(f)
    uni = [f for t in CORE4 for f in glob.glob(str(ROOT / f"data/raw/orion/{t}/*/fleet_uniform.jsonl.gz"))]
    srcs["fleet_uniform (4 core tables)"] = uni
    rd = lambda fl: (f"SELECT lower(trim(computer_name)) AS n, substr(load_date, 1, 10) AS d FROM read_json({fl}, format='newline_delimited', "  # noqa: E731
                     "columns={'computer_name': 'VARCHAR', 'load_date': 'VARCHAR'}, ignore_errors=true) "
                     "WHERE computer_name IS NOT NULL AND trim(computer_name) != '' AND length(substr(load_date, 1, 10)) = 10")
    names = pd.concat([con.execute(f"SELECT DISTINCT n FROM ({rd(sorted(fl))})").df() for fl in srcs.values()]).drop_duplicates("n")
    names["k"] = [A.key(x, "pc") for x in names["n"]]
    con.register("NK", names)
    st = sorted(glob.glob(str(ROOT / "data/fleet/telemetry/*.parquet")))
    con.execute(f"CREATE TABLE S AS SELECT DISTINCT pc_key, CAST(date AS DATE) AS d FROM read_parquet({st})")
    out = []
    for src, fl in sorted(srcs.items()):
        d = con.execute(f"""WITH r AS (SELECT DISTINCT NK.k, CAST(x.d AS DATE) AS d FROM ({rd(sorted(fl))}) x JOIN NK USING (n))
                           SELECT r.d AS day, count(*) AS raw_pc_days, count(S.pc_key) AS in_store
                           FROM r LEFT JOIN S ON S.pc_key = r.k AND S.d = r.d GROUP BY 1 ORDER BY 1""").df()
        d.insert(0, "source", src)
        d["missing_from_store"] = d["raw_pc_days"] - d["in_store"]
        out.append(d)
        print(src, len(d), "days, raw", int(d.raw_pc_days.sum()), "missing", int(d.missing_from_store.sum()), flush=True)
    sd = con.execute("SELECT d AS day, count(*) AS store_pc_days FROM S GROUP BY 1").df()
    o = pd.concat(out, ignore_index=True).merge(sd, on="day", how="left")
    o["day"] = pd.to_datetime(o["day"]).dt.strftime("%Y-%m-%d")
    o.to_csv(RUN / "core_b_days.csv", index=False)


if __name__ == "__main__":
    main()
