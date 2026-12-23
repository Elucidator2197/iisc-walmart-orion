#!/usr/bin/env python3
"""Pull clean-control devices' DAILY telemetry for the temporal prediction test.

Negatives = devices with NO incident in the month. We only need the 4 daily tables
that the temporal feature extractor uses, over the same window, so this is cheap.

Output: data/monthly_pull/controls/<table>.jsonl  (crash-safe, one row per line)
"""

import json
import os
import sys
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from google.cloud import bigquery
from orion_config import QUERY_PROJECT, SOURCE_DATASET

MONTHLY = "data/monthly_pull"
OUTDIR = os.path.join(MONTHLY, "controls")
WINDOW_START = "2026-07-27"
WINDOW_END = "2026-09-13"
N_DEVICES = 10000
TABLES = ["device_performance_daily_summary", "device_performance_event_daily_summary",
          "application_crash_daily_log", "device_daily_detail"]


def incident_hosts():
    hosts = set()
    import glob
    for path in glob.glob(os.path.join(MONTHLY, "snow_incidents_week_*.jsonl")):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    h = str(json.loads(line).get("cmdb_ci") or "").strip().lower().split(".")[0]
                except json.JSONDecodeError:
                    continue
                if h:
                    hosts.add(h)
    return hosts


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    exclude = incident_hosts()
    print(f"[STEP 1] excluding {len(exclude):,} incident devices")

    client = bigquery.Client(project=QUERY_PROJECT)
    # Sample clean device names from the perf table (has the health score we need).
    sample_sql = f"""
        SELECT DISTINCT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host
        FROM `{SOURCE_DATASET}.device_performance_daily_summary`
        WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL
          AND LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) NOT IN UNNEST(@exclude)
        ORDER BY FARM_FINGERPRINT(CONCAT(host, 'ctrl'))
        LIMIT @n
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("exclude", "STRING", sorted(exclude)),
        bigquery.ScalarQueryParameter("n", "INT64", N_DEVICES),
    ])
    hosts = [r["host"] for r in client.query(sample_sql, job_config=cfg).result()]
    print(f"[STEP 2] sampled {len(hosts):,} clean control devices")

    for table in TABLES:
        out_path = os.path.join(OUTDIR, f"{table}.jsonl")
        written = 0
        with open(out_path, "w", encoding="utf-8") as out:
            for i in range(0, len(hosts), 1500):
                chunk = hosts[i:i + 1500]
                sql = f"""
                    SELECT * FROM `{SOURCE_DATASET}.{table}`
                    WHERE load_date BETWEEN @start AND @end
                      AND LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) IN UNNEST(@hosts)
                """
                jcfg = bigquery.QueryJobConfig(query_parameters=[
                    bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
                    bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
                    bigquery.ArrayQueryParameter("hosts", "STRING", chunk),
                ])
                for row in client.query(sql, job_config=jcfg).result():
                    out.write(json.dumps(dict(row), default=str) + "\n")
                    written += 1
                out.flush()
        print(f"    {table:<45} {written:,} rows -> {out_path}")


if __name__ == "__main__":
    main()
