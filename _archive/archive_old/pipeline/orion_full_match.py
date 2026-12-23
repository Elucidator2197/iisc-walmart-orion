#!/usr/bin/env python3
"""
Match all 14K Orion-joinable SNOW incidents against ALL 17 Orion BigQuery tables.
Queries once per unique hostname (8.8K), saves incrementally.

Usage:
    python orion_full_match.py [--max-devices N]
"""

import json
import argparse
import os
from datetime import datetime, timedelta
from collections import Counter

from google.cloud import bigquery

import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orion_config import QUERY_PROJECT, SOURCE_DATASET

INPUT = "data/snow_incidents_orion_candidates.json"
OUTPUT = "data/orion_match_results.json"
LOOKBACK = 7
LOOKAHEAD = 3


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--max-devices", type=int, default=0, help="Limit unique devices (0=all)")
    return p.parse_args()


def date_window(opened_at):
    try:
        dt = datetime.strptime(opened_at[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None, None
    return (dt - timedelta(days=LOOKBACK)).strftime("%Y-%m-%d"), (dt + timedelta(days=LOOKAHEAD)).strftime("%Y-%m-%d")


def resolve_hostname(client, hostname, serial_number):
    """Try to find device in Orion by hostname, FQDN variant, or serial number."""
    # Try exact hostname match first
    q = f"""
    SELECT computer_name, serial_number, COUNT(*) as days
    FROM `{SOURCE_DATASET}.device_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@hostname)
       OR LOWER(computer_name) = LOWER(CONCAT(@hostname, '.US.Wal-Mart.com'))
       OR LOWER(computer_name) LIKE LOWER(CONCAT(@hostname, '.%'))
    GROUP BY computer_name, serial_number
    ORDER BY days DESC
    LIMIT 3
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("hostname", "STRING", hostname),
    ])
    try:
        rows = list(client.query(q, job_config=cfg).result())
        if rows:
            return dict(rows[0])["computer_name"], "hostname"
    except Exception:
        pass

    # Fallback: try serial number
    if serial_number and len(serial_number) >= 3:
        q2 = f"""
        SELECT computer_name, serial_number, COUNT(*) as days
        FROM `{SOURCE_DATASET}.device_daily_detail`
        WHERE UPPER(serial_number) = UPPER(@serial)
        GROUP BY computer_name, serial_number
        ORDER BY days DESC
        LIMIT 3
        """
        cfg2 = bigquery.QueryJobConfig(query_parameters=[
            bigquery.ScalarQueryParameter("serial", "STRING", serial_number),
        ])
        try:
            rows = list(client.query(q2, job_config=cfg2).result())
            if rows:
                return dict(rows[0])["computer_name"], "serial_number"
        except Exception:
            pass

    return None, None


def query_table(client, table, computer_name, start, end, limit=20):
    """Query one Orion table for a device in a time window. Uses specific columns per table."""
    col_map = {
        "device_daily_detail": "computer_name, load_date, operating_system, os_version, device_uptime_days, disk_used_percent, disk_free_space_gb, disk_total_space_gb, ram_gb, cpu, model, serial_number, reboot_required, device_last_reboot_ts, device_last_online_ts, domain",
        "battery_daily_detail": "computer_name, load_date, battery_health, battery_charge_percent, battery_cycle_count",
        "network_adapter_daily_detail": "computer_name, load_date, adapter_name, adapter_status, link_speed, mac_address, ipv4_address",
        "dhcp_interface_daily_detail": "computer_name, load_date, interface_name, dhcp_server, lease_expires",
        "wireless_network_daily_detail": "computer_name, load_date, ssid, signal_strength, channel, frequency, auth_type",
        "installed_application_daily_detail": "computer_name, load_date, application_name, application_version, publisher",
        "device_performance_daily_summary": "computer_name, load_date, overall_score, health_status",
        "device_performance_category_daily_detail": "computer_name, load_date, performance_key, performance_value, health_status",
        "device_performance_event_daily_summary": "computer_name, load_date, event_category, event_match_count",
        "application_crash_daily_log": "computer_name, load_date, application_name, crash_count",
        "application_performance_daily_summary": "computer_name, load_date, application_name, health_score",
        "hygiene_checks_daily_summary": "computer_name, load_date, check_name, check_result, check_detail",
        "device_driver_errors_daily_detail": "computer_name, load_date, driver_name, error_count, error_message",
        "device_drivers_daily_detail": "computer_name, load_date, driver_name, driver_version, driver_date",
        "event_details_daily_log": "computer_name, load_date, event_id, event_source, event_level, event_message",
        "top_process_metric_daily_detail": "computer_name, load_date, process_name, avg_cpu_percent, avg_memory_mb, instance_count",
        "system_events_daily_log": "computer_name, load_date, event_id, event_source, event_level",
    }
    cols = col_map.get(table, "computer_name, load_date")
    q = f"""
    SELECT {cols}
    FROM `{SOURCE_DATASET}.{table}`
    WHERE LOWER(computer_name) = LOWER(@device)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date DESC
    LIMIT {limit}
    """
    cfg = bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("device", "STRING", computer_name),
        bigquery.ScalarQueryParameter("start_date", "STRING", start),
        bigquery.ScalarQueryParameter("end_date", "STRING", end),
    ])
    try:
        rows = list(client.query(q, job_config=cfg).result())
        return [dict(r) for r in rows]
    except Exception as e:
        return {"error": str(e)[:200]}


# All 17 Orion tables — using specific columns so even large tables are fast
TABLE_LIMITS = {
    "device_daily_detail": 10,
    "battery_daily_detail": 10,
    "network_adapter_daily_detail": 15,
    "dhcp_interface_daily_detail": 10,
    "wireless_network_daily_detail": 10,
    "installed_application_daily_detail": 20,
    "device_performance_daily_summary": 10,
    "device_performance_category_daily_detail": 50,
    "device_performance_event_daily_summary": 20,
    "application_crash_daily_log": 15,
    "application_performance_daily_summary": 15,
    "hygiene_checks_daily_summary": 20,
    "device_driver_errors_daily_detail": 15,
    "device_drivers_daily_detail": 20,
    "event_details_daily_log": 20,
    "top_process_metric_daily_detail": 20,
    "system_events_daily_log": 20,
}

TABLES = list(TABLE_LIMITS.keys())


def main():
    args = parse_args()

    print("=" * 80)
    print("  Orion Full Match — All 17 Tables × 8.8K Unique Devices")
    print("=" * 80)

    # Load incidents
    with open(INPUT) as f:
        data = json.load(f)
    incidents = data["incidents"]
    print(f"\n  Incidents: {len(incidents):,}")

    # Group by unique hostname, pick earliest incident date, collect serial numbers
    device_map = {}
    for inc in incidents:
        hostname = inc.get("cmdb_ci", "").strip()
        opened = inc.get("opened_at") or inc.get("sys_created_on", "")
        serial = inc.get("u_serial_number", "").strip()
        if not hostname or not opened:
            continue
        key = hostname.lower()
        if key not in device_map:
            device_map[key] = {"hostname": hostname, "serial": serial, "opened_at": opened, "incident_count": 0}
        device_map[key]["incident_count"] += 1
        if serial and not device_map[key]["serial"]:
            device_map[key]["serial"] = serial
        if opened < device_map[key]["opened_at"]:
            device_map[key]["opened_at"] = opened

    devices = list(device_map.values())
    print(f"  Unique devices: {len(devices):,}")

    if args.max_devices:
        devices = devices[:args.max_devices]
        print(f"  Limited to: {args.max_devices}")

    # Load existing results if resuming
    results = {}
    if os.path.exists(OUTPUT):
        try:
            with open(OUTPUT) as f:
                saved = json.load(f)
            results = {r["hostname"].lower(): r for r in saved.get("devices", [])}
            print(f"  Resuming: {len(results):,} devices already done")
        except Exception:
            pass

    # Query Orion
    client = bigquery.Client(project=QUERY_PROJECT)
    total = len(devices)
    new_count = 0
    print(f"  Starting queries ({len(TABLES)} tables per device)...", flush=True)

    for i, dev in enumerate(devices):
        hostname = dev["hostname"]

        # Skip if already done
        if hostname.lower() in results:
            continue

        if new_count > 0 and new_count % 20 == 0:
            print(f"  Progress: {new_count} new devices queried ({i}/{total} checked)", flush=True)
            # Save incrementally
            _save(results)

        start, end = date_window(dev["opened_at"])
        if not start:
            continue

        # Resolve: try hostname → FQDN → serial number
        resolved_name, match_method = resolve_hostname(client, hostname, dev.get("serial", ""))

        device_result = {
            "hostname": hostname,
            "serial": dev.get("serial", ""),
            "resolved_name": resolved_name,
            "match_method": match_method,
            "incident_count": dev["incident_count"],
            "opened_at": dev["opened_at"],
            "window": f"{start} to {end}",
            "tables": {},
            "found_in_orion": resolved_name is not None,
        }

        # Only query tables if device was found
        if resolved_name:
            for table in TABLES:
                limit = TABLE_LIMITS[table]
                rows = query_table(client, table, resolved_name, start, end, limit)
                if isinstance(rows, list) and rows:
                    device_result["tables"][table] = rows
                elif isinstance(rows, dict) and "error" in rows:
                    device_result["tables"][table] = rows

        results[hostname.lower()] = device_result
        new_count += 1

    # Final save
    _save(results)

    found = sum(1 for r in results.values() if r.get("found_in_orion"))
    print(f"\n  Done: {len(results):,} devices queried")
    print(f"  Found in Orion: {found:,} ({found/len(results)*100:.0f}%)")
    print(f"  Not in Orion: {len(results) - found:,}")

    # Match method breakdown
    methods = Counter(r.get("match_method", "none") for r in results.values() if r.get("found_in_orion"))
    print(f"\n  Match method breakdown:")
    for method, cnt in methods.most_common():
        print(f"    {method}: {cnt:,}")

    # Summary of table hit rates
    print(f"\n  Table hit rates:")
    for table in TABLES:
        hits = sum(1 for r in results.values()
                   if isinstance(r.get("tables", {}).get(table), list) and r["tables"][table])
        print(f"    {table:<45s}: {hits:>5,} devices ({hits/len(results)*100:>5.1f}%)")

    print(f"\n  Saved to: {OUTPUT}")


def _save(results):
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump({
            "total_devices": len(results),
            "found_in_orion": sum(1 for r in results.values() if r.get("found_in_orion")),
            "devices": list(results.values()),
        }, f, default=str)


if __name__ == "__main__":
    main()
