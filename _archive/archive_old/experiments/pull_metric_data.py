#!/usr/bin/env python3
"""Pull Orion health-score METRIC data for Signal C (incident + clean control devices).

For each device we fetch two things over the same window used elsewhere:
  1. The daily overall "Performance Score" series  -> lets us apply Z-Score + CUSUM.
  2. Per-category score aggregates (avg, min, poor-day rate) -> richer features.

We pull the same for incident devices and clean control devices so Signal C can be
validated with real labels (incident vs healthy).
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
CONTROLS_IN = "data/orion_clean_controls.json"
OUT_INCIDENT = "data/orion_metric_incident.json"
OUT_CONTROL = "data/orion_metric_controls.json"

TABLE = "device_performance_category_daily_detail"
WINDOW_START = "2026-05-25"
WINDOW_END = "2026-08-28"

# The health "Score" metrics we use as features (higher score = healthier).
SCORE_KEYS = [
    "Performance Score", "CPU Score", "Disk Capacity Score", "Memory Score",
    "WiFi Signal Score", "Network Outage Score", "App Crash Score",
    "Boot Time Score", "System Crash Score", "Process Network Latency Score",
]


def daily_series(client, names):
    sql = f"""
        SELECT computer_name, load_date,
               SAFE_CAST(performance_value AS FLOAT64) AS score, health_status
        FROM `{SOURCE_DATASET}.{TABLE}`
        WHERE load_date BETWEEN @start AND @end
          AND performance_key = 'Performance Score'
          AND computer_name IN UNNEST(@names)
        ORDER BY computer_name, load_date
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("names", "STRING", names),
    ])
    series = defaultdict(list)
    for row in client.query(sql, job_config=cfg).result():
        series[row["computer_name"]].append(
            {"load_date": str(row["load_date"]), "score": row["score"], "health_status": row["health_status"]})
    return series


def key_aggregates(client, names):
    sql = f"""
        SELECT computer_name, performance_key,
               AVG(SAFE_CAST(performance_value AS FLOAT64)) AS avg_value,
               MIN(SAFE_CAST(performance_value AS FLOAT64)) AS min_value,
               COUNTIF(health_status IN ('Poor', 'Very Poor')) AS bad_days,
               COUNT(*) AS n_days
        FROM `{SOURCE_DATASET}.{TABLE}`
        WHERE load_date BETWEEN @start AND @end
          AND performance_key IN UNNEST(@keys)
          AND computer_name IN UNNEST(@names)
        GROUP BY computer_name, performance_key
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("start", "STRING", WINDOW_START),
        bigquery.ScalarQueryParameter("end", "STRING", WINDOW_END),
        bigquery.ArrayQueryParameter("keys", "STRING", SCORE_KEYS),
        bigquery.ArrayQueryParameter("names", "STRING", names),
    ])
    aggregates = defaultdict(dict)
    for row in client.query(sql, job_config=cfg).result():
        aggregates[row["computer_name"]][row["performance_key"]] = {
            "avg_value": row["avg_value"], "min_value": row["min_value"],
            "bad_days": row["bad_days"], "n_days": row["n_days"]}
    return aggregates


def pull_group(client, name_to_host, label):
    names = list(name_to_host)
    print(f"  Pulling metrics for {len(names):,} {label} devices...")
    series = daily_series(client, names)
    aggregates = key_aggregates(client, names)
    devices = []
    for name in names:
        if name in series or name in aggregates:
            devices.append({"hostname": name_to_host[name], "label": label,
                            "daily_scores": series.get(name, []),
                            "key_aggregates": aggregates.get(name, {})})
    print(f"  -> {len(devices):,} {label} devices had metric data.")
    return devices


def main():
    with open(MATCHES, encoding="utf-8") as source:
        incident_names = {d["resolved_name"]: d["hostname"]
                          for d in json.load(source)["devices"]
                          if d.get("found_in_orion") and d.get("resolved_name")}
    with open(CONTROLS_IN, encoding="utf-8") as source:
        control_names = {d["hostname"]: d["hostname"] for d in json.load(source)["devices"]}

    client = bigquery.Client(project=QUERY_PROJECT)
    print("[STEP 1] Incident devices")
    incident = pull_group(client, incident_names, "incident")
    print("[STEP 2] Clean control devices")
    control = pull_group(client, control_names, "control")

    for path, devices in ((OUT_INCIDENT, incident), (OUT_CONTROL, control)):
        with open(path, "w", encoding="utf-8") as output:
            json.dump({"generated": datetime.now().isoformat(timespec="seconds"),
                       "window": [WINDOW_START, WINDOW_END], "score_keys": SCORE_KEYS,
                       "n_devices": len(devices), "devices": devices}, output, default=str)
        print(f"[SAVE] {len(devices):,} devices -> {path}")


if __name__ == "__main__":
    main()
