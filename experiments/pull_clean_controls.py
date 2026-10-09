#!/usr/bin/env python3
"""Pull a CLEAN CONTROL GROUP of devices from Orion BigQuery (student-friendly).

Why we need this
----------------
Every device we have so far already had a SNOW incident. To fairly test an anomaly
detector we also need "healthy" devices that had NO incident, so we can check whether
our anomaly scores are actually higher for the incident devices than for the healthy
ones. This script samples such clean devices and saves their event data.

What it does
------------
1. Collect the hostnames of devices that DID have incidents (to exclude them).
2. Randomly sample N clean device names from the Orion event table in the same date
   window as the incident devices.
3. Download those devices' performance-event rows.
4. Save them in the same shape as the incident data so Signal B can reuse them.

Usage:  python experiments/pull_clean_controls.py [--n-devices 5000]
"""

import argparse
import json
import os
import sys
from collections import defaultdict
from datetime import datetime

# Allow importing orion_config from the project root when run as experiments/<file>.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google.cloud import bigquery
from orion_config import QUERY_PROJECT, SOURCE_DATASET

CANDIDATES = "data/snow_incidents_orion_candidates.json"
MATCHES = "data/orion_match_results.json"
OUTPUT = "data/orion_clean_controls.json"

EVENT_TABLE = "device_performance_event_daily_summary"
WINDOW_START = "2026-05-25"   # same range as the incident devices' event data
WINDOW_END = "2026-08-28"


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-devices", type=int, default=5000, help="How many clean devices to sample.")
    return parser.parse_args()


def incident_hostnames():
    """Every hostname we must EXCLUDE because it already had an incident."""
    exclude = set()
    with open(CANDIDATES, encoding="utf-8") as source:
        for incident in json.load(source)["incidents"]:
            name = str(incident.get("cmdb_ci") or "").strip().lower()
            if name:
                exclude.add(name)
    with open(MATCHES, encoding="utf-8") as source:
        for device in json.load(source)["devices"]:
            for key in ("hostname", "resolved_name"):
                name = str(device.get(key) or "").strip().lower()
                if name:
                    exclude.add(name)
    return exclude


def main():
    args = parse_args()
    print("=" * 80)
    print("  Pull clean control group from Orion BigQuery")
    print("=" * 80)

    exclude = incident_hostnames()
    print(f"[STEP 1] Devices to exclude (had incidents): {len(exclude):,}")

    client = bigquery.Client(project=QUERY_PROJECT)

    # STEP 2 - sample clean device names. Ordering by a hash of the name gives a
    # reproducible pseudo-random sample; LIMIT bounds how much we pull.
    sample_sql = f"""
        SELECT DISTINCT computer_name
        FROM `{SOURCE_DATASET}.{EVENT_TABLE}`
        WHERE load_date BETWEEN @start AND @end
          AND computer_name IS NOT NULL
          AND LOWER(computer_name) NOT IN UNNEST(@exclude)
        ORDER BY FARM_FINGERPRINT(CONCAT(computer_name, 'control-seed'))
        LIMIT @n
    """
    sample_cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("exclude", "STRING", sorted(exclude)),
        bigquery.ScalarQueryParameter("n", "INT64", args.n_devices),
    ])
    names = [row["computer_name"] for row in client.query(sample_sql, job_config=sample_cfg).result()]
    print(f"[STEP 2] Sampled {len(names):,} clean device names in {WINDOW_START}..{WINDOW_END}.")

    # STEP 3 - pull the event rows for those devices.
    rows_sql = f"""
        SELECT computer_name, load_date, event_category, event_match_count
        FROM `{SOURCE_DATASET}.{EVENT_TABLE}`
        WHERE load_date BETWEEN @start AND @end
          AND computer_name IN UNNEST(@names)
        ORDER BY computer_name, load_date DESC
    """
    rows_cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("names", "STRING", names),
    ])
    by_device = defaultdict(list)
    total_rows = 0
    for row in client.query(rows_sql, job_config=rows_cfg).result():
        by_device[row["computer_name"]].append({
            "computer_name": row["computer_name"],
            "load_date": str(row["load_date"]),
            "event_category": row["event_category"],
            "event_match_count": row["event_match_count"],
        })
        total_rows += 1
    print(f"[STEP 3] Downloaded {total_rows:,} event rows for {len(by_device):,} devices.")

    # STEP 4 - save in the same shape Signal B already understands.
    controls = [{"hostname": name, "found_in_orion": True, "incident_count": 0,
                 "tables": {EVENT_TABLE: rows}}
                for name, rows in by_device.items()]
    payload = {
        "generated": datetime.now().isoformat(timespec="seconds"),
        "window": [WINDOW_START, WINDOW_END],
        "n_devices": len(controls),
        "n_event_rows": total_rows,
        "devices": controls,
    }
    with open(OUTPUT, "w", encoding="utf-8") as output:
        json.dump(payload, output, default=str)
    print(f"[STEP 4] Saved {len(controls):,} clean control devices to {OUTPUT}.")


if __name__ == "__main__":
    main()
