#!/usr/bin/env python3
"""Re-pull incident devices' event data the SAME way as the clean controls.

Why
---
In the original match step we capped each incident device to 20 event rows, but the
clean controls have their full event history. That makes "event count" unfair. Here
we re-pull the incident devices' events over the same window with no cap, so both
groups are measured identically and Signal B can compare them fairly.
"""

import json
import os
import sys
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google.cloud import bigquery
from orion_config import QUERY_PROJECT, SOURCE_DATASET

MATCHES = "data/orion_match_results.json"
OUTPUT = "data/orion_incident_events.json"

EVENT_TABLE = "device_performance_event_daily_summary"
WINDOW_START = "2026-05-25"
WINDOW_END = "2026-08-28"


def main():
    with open(MATCHES, encoding="utf-8") as source:
        devices = json.load(source)["devices"]

    # Map the Orion computer_name we resolved -> our original SNOW hostname.
    resolved_to_hostname = {}
    for device in devices:
        if device.get("found_in_orion") and device.get("resolved_name"):
            resolved_to_hostname[device["resolved_name"]] = device["hostname"]
    names = list(resolved_to_hostname)
    print(f"[STEP 1] Incident devices to re-pull: {len(names):,}")

    client = bigquery.Client(project=QUERY_PROJECT)
    sql = f"""
        SELECT computer_name, load_date, event_category, event_match_count
        FROM `{SOURCE_DATASET}.{EVENT_TABLE}`
        WHERE load_date BETWEEN @start AND @end
          AND computer_name IN UNNEST(@names)
        ORDER BY computer_name, load_date DESC
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("names", "STRING", names),
    ])

    by_device = defaultdict(list)
    total_rows = 0
    for row in client.query(sql, job_config=cfg).result():
        by_device[row["computer_name"]].append({
            "computer_name": row["computer_name"],
            "load_date": str(row["load_date"]),
            "event_category": row["event_category"],
            "event_match_count": row["event_match_count"],
        })
        total_rows += 1
    print(f"[STEP 2] Downloaded {total_rows:,} event rows for {len(by_device):,} incident devices.")

    incident = [{"hostname": resolved_to_hostname[name], "found_in_orion": True,
                 "incident_count": 1, "tables": {EVENT_TABLE: rows}}
                for name, rows in by_device.items()]
    payload = {"generated": datetime.now().isoformat(timespec="seconds"),
               "window": [WINDOW_START, WINDOW_END], "n_devices": len(incident),
               "n_event_rows": total_rows, "devices": incident}
    with open(OUTPUT, "w", encoding="utf-8") as output:
        json.dump(payload, output, default=str)
    print(f"[STEP 3] Saved {len(incident):,} incident devices (full events) to {OUTPUT}.")


if __name__ == "__main__":
    main()
