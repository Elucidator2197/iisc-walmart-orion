#!/usr/bin/env python3
"""Pull corresponding Orion data (ALL 17 tables) for each week's incident devices.

Consumes the weekly SNOW files written by pull_monthly_snow.py and, for each ISO week,
pulls that week's devices' Orion rows from every table over a PRE-INCIDENT window
(30 days before through a few days after), so we can build degradation-trend features.

Crash-safe / weeks fashion
--------------------------
Output is organised per week and per table, written as JSONL as rows stream in. A
".done" marker is written when a table finishes, so a re-run RESUMES and skips
completed tables. Nothing already written is lost.

Output (data/monthly_pull/):
  orion_week_YYYY-Www/<table>.jsonl   - one Orion row per line
  orion_week_YYYY-Www/<table>.done    - marker that this table finished

Usage:  python experiments/pull_monthly_orion.py [--week 2026-W37] [--lookback 30]
"""

import argparse
import glob
import json
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from google.cloud import bigquery
from orion_config import QUERY_PROJECT, SOURCE_DATASET

OUTDIR = "data/monthly_pull"
LOOKAHEAD = 3
CHUNK = 1500  # device names per query, to keep IN-lists reasonable

# Column selection per table (compact, so even huge tables stay cheap).
# Ordered so the high-value / cheaper tables are pulled FIRST and the three giant
# tables (installed_application 13B, event_details 3.7B, system_events 8.4B) LAST,
# so the valuable data lands even if the run is stopped early.
COLS = {
    "device_daily_detail": "computer_name, load_date, operating_system, os_version, device_uptime_days, disk_used_percent, disk_free_space_gb, disk_total_space_gb, ram_gb, cpu, model, serial_number, reboot_required, domain",
    "device_performance_daily_summary": "computer_name, load_date, performance_overall_score, avg_cpu_utilization, avg_memory_utilization, memory_pressure_avg",
    "device_performance_category_daily_detail": "computer_name, load_date, performance_key, performance_value, health_status",
    "device_performance_event_daily_summary": "computer_name, load_date, event_category, event_match_count",
    "application_crash_daily_log": "computer_name, load_date, process_name, application_version, crash_count",
    "device_driver_errors_daily_detail": "computer_name, load_date, driver_error_name, config_manager_error_code",
    "device_drivers_daily_detail": "computer_name, load_date, driver_name, driver_version, driver_date",
    "battery_daily_detail": "computer_name, load_date, battery_model, battery_cycle_count, capacity_remaining, battery_condition",
    "network_adapter_daily_detail": "computer_name, load_date, adapter_name, adapter_type, mac_address, adapter_speed, network_connection_id",
    "wireless_network_daily_detail": "computer_name, load_date, ssid, ip_address, signal_strength",
    "dhcp_interface_daily_detail": "computer_name, load_date, interface_alias, ip_address, dhcp_lease_expiration_ts, dhcp_server",
    "application_performance_daily_summary": "computer_name, load_date, application_name, metric_name, metric_value",
    "hygiene_checks_daily_summary": "computer_name, load_date, check_type, status, status_message",
    "top_process_metric_daily_detail": "computer_name, load_date, metric_category, process_name, metric",
    # --- giant tables last ---
    "event_details_daily_log": "computer_name, load_date, event_category, event_evidence, start_time_utc, end_time_utc",
    "system_events_daily_log": "computer_name, load_date, time_created, log_name, level, source, event_id",
    "installed_application_daily_detail": "computer_name, load_date, application_name, application_version, application_vendor",
}


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--week", default="", help="Only this ISO week (e.g. 2026-W37); default = all weeks found.")
    p.add_argument("--lookback", type=int, default=30, help="Days of history BEFORE each incident (default 30).")
    return p.parse_args()


def read_week(path):
    """Return (short_hostnames set, min_date, max_date) from a week's SNOW JSONL."""
    hosts, dates = set(), []
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                inc = json.loads(line)
            except json.JSONDecodeError:
                continue
            host = str(inc.get("cmdb_ci") or "").strip().lower()
            if host:
                hosts.add(host.split(".")[0])  # short hostname
            stamp = inc.get("opened_at") or inc.get("sys_created_on") or ""
            try:
                dates.append(datetime.strptime(str(stamp)[:10], "%Y-%m-%d"))
            except (ValueError, TypeError):
                pass
    if not dates:
        return hosts, None, None
    return hosts, min(dates), max(dates)


def chunks(items, size):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def pull_table(client, table, hosts, start, end, out_path):
    """Stream ALL columns of one table's rows for the given hosts/window into JSONL."""
    written = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for chunk in chunks(hosts, CHUNK):
            sql = f"""
                SELECT *
                FROM `{SOURCE_DATASET}.{table}`
                WHERE load_date BETWEEN @start AND @end
                  AND LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) IN UNNEST(@hosts)
            """
            cfg = bigquery.QueryJobConfig(query_parameters=[
                bigquery.ScalarQueryParameter("start", "STRING", start),
                bigquery.ScalarQueryParameter("end", "STRING", end),
                bigquery.ArrayQueryParameter("hosts", "STRING", chunk),
            ])
            try:
                for row in client.query(sql, job_config=cfg).result():
                    out.write(json.dumps(dict(row), default=str) + "\n")
                    written += 1
                out.flush()
            except Exception as exc:  # keep going; one bad table should not lose the rest
                out.write(json.dumps({"_error": str(exc)[:200]}) + "\n")
                out.flush()
    return written


def process_week(client, week, snow_path, lookback):
    hosts, min_date, max_date = read_week(snow_path)
    if not hosts or min_date is None:
        print(f"  {week}: no device hostnames, skipping.")
        return
    start = (min_date - timedelta(days=lookback)).strftime("%Y-%m-%d")
    end = (max_date + timedelta(days=LOOKAHEAD)).strftime("%Y-%m-%d")
    week_dir = os.path.join(OUTDIR, f"orion_week_{week}")
    os.makedirs(week_dir, exist_ok=True)
    hosts = sorted(hosts)
    print(f"  {week}: {len(hosts):,} devices, window {start}..{end}")

    for table in COLS:
        done_marker = os.path.join(week_dir, f"{table}.done")
        if os.path.exists(done_marker):
            continue  # already pulled -> resume skips it
        out_path = os.path.join(week_dir, f"{table}.jsonl")
        written = pull_table(client, table, hosts, start, end, out_path)
        with open(done_marker, "w", encoding="utf-8") as marker:
            marker.write(f"{written} rows\n")
        print(f"    {table:<45} {written:,} rows -> {out_path}")


def main():
    args = parse_args()
    pattern = (os.path.join(OUTDIR, f"snow_incidents_week_{args.week}.jsonl") if args.week
               else os.path.join(OUTDIR, "snow_incidents_week_*.jsonl"))
    week_files = sorted(glob.glob(pattern))
    if not week_files:
        print(f"No SNOW week files found for pattern {pattern}. Run pull_monthly_snow.py first.")
        return

    client = bigquery.Client(project=QUERY_PROJECT)
    print(f"Pulling Orion data for {len(week_files)} week file(s)...")
    for path in week_files:
        week = os.path.basename(path).replace("snow_incidents_week_", "").replace(".jsonl", "")
        process_week(client, week, path, args.lookback)
    print("Done.")


if __name__ == "__main__":
    main()
