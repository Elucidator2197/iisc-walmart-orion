#!/usr/bin/env python3
"""Create a local EDA report from the completed SNOW-to-Orion match results."""

import csv
import json
import math
import re
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median

INPUT = "data/orion_match_results.json"
REPORT = "outputs/correlation/orion_matched_eda_report.txt"
DEVICE_SUMMARY = "outputs/correlation/orion_matched_device_summary.csv"


def numeric(value):
    """Return a numeric value when Orion supplied one, otherwise None."""
    if value is None:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def latest_row(rows):
    return max(rows, key=lambda row: str(row.get("load_date", ""))) if rows else {}


def rows_for(tables, table):
    rows = tables.get(table, [])
    return rows if isinstance(rows, list) else []


def distribution(counter, limit=12):
    if not counter:
        return ["    No data available."]
    total = sum(counter.values())
    return [
        f"    {str(value or 'Unknown'):<45} {count:>6,} ({count / total:>5.1%})"
        for value, count in counter.most_common(limit)
    ]


def percentage(numerator, denominator):
    return numerator / denominator if denominator else 0


def main():
    with open(INPUT, encoding="utf-8") as source:
        data = json.load(source)

    devices = data["devices"]
    found = [device for device in devices if device.get("found_in_orion")]
    found_incidents = sum(device["incident_count"] for device in found)
    candidate_incidents = sum(device["incident_count"] for device in devices)
    table_hits = Counter()
    table_rows = Counter()
    match_methods = Counter(device.get("match_method") or "not found" for device in devices)
    os_versions = Counter()
    models = Counter()
    domains = Counter()
    cpus = Counter()
    reboot_required = Counter()
    disk_values = []
    ram_values = []
    uptime_values = []
    performance_health = Counter()
    performance_key_health = defaultdict(Counter)
    performance_values = defaultdict(list)
    event_categories = Counter()
    event_counts = Counter()
    driver_errors = Counter()
    device_rows = []

    for device in found:
        tables = device.get("tables", {})
        for table, rows in tables.items():
            if isinstance(rows, list) and rows:
                table_hits[table] += 1
                table_rows[table] += len(rows)

        detail = latest_row(rows_for(tables, "device_daily_detail"))
        if detail:
            os_versions[f"{detail.get('operating_system') or 'Unknown'} | {detail.get('os_version') or 'Unknown'}"] += 1
            models[detail.get("model") or "Unknown"] += 1
            domains[detail.get("domain") or "Unknown"] += 1
            cpus[detail.get("cpu") or "Unknown"] += 1
            reboot_required[str(detail.get("reboot_required") or "Unknown")] += 1
            for field, destination in (("disk_used_percent", disk_values), ("ram_gb", ram_values), ("device_uptime_days", uptime_values)):
                value = numeric(detail.get(field))
                if value is not None:
                    destination.append(value)

        for row in rows_for(tables, "device_performance_category_daily_detail"):
            key = row.get("performance_key") or "Unknown"
            health = row.get("health_status") or "Unknown"
            performance_health[health] += 1
            performance_key_health[key][health] += 1
            value = numeric(row.get("performance_value"))
            if value is not None:
                performance_values[key].append(value)

        for row in rows_for(tables, "device_performance_event_daily_summary"):
            category = row.get("event_category") or "Unknown"
            event_categories[category] += 1
            event_counts[category] += numeric(row.get("event_match_count")) or 0

        for row in rows_for(tables, "device_driver_errors_daily_detail"):
            driver_errors[row.get("driver_name") or "Unknown"] += numeric(row.get("error_count")) or 0

        device_rows.append({
            "hostname": device["hostname"],
            "resolved_name": device.get("resolved_name", ""),
            "match_method": device.get("match_method", ""),
            "incident_count": device["incident_count"],
            "opened_at": device["opened_at"],
            "operating_system": detail.get("operating_system", ""),
            "os_version": detail.get("os_version", ""),
            "model": detail.get("model", ""),
            "disk_used_percent": detail.get("disk_used_percent", ""),
            "ram_gb": detail.get("ram_gb", ""),
            "reboot_required": detail.get("reboot_required", ""),
            "tables_with_data": sum(1 for rows in tables.values() if isinstance(rows, list) and rows),
        })

    lines = []
    add = lines.append
    add("=" * 88)
    add("ORION MATCHED DEVICES - EXPLORATORY DATA ANALYSIS")
    add("=" * 88)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add("Scope: Orion evidence retrieved in each incident's -7 to +3 day window.")
    add("Important: each table was queried with a per-device row limit; row totals are samples, not fleet totals.")

    add("\n1. MATCH COVERAGE")
    add(f"  Candidate incidents with joinable hostname: {candidate_incidents:,}")
    add(f"  Unique candidate devices:                  {len(devices):,}")
    add(f"  Devices found in Orion:                    {len(found):,} ({percentage(len(found), len(devices)):.1%})")
    add(f"  Candidate incidents represented by matches: {found_incidents:,} ({percentage(found_incidents, candidate_incidents):.1%})")
    add(f"  Candidate incidents without Orion match:   {candidate_incidents - found_incidents:,}")
    add("  Resolution methods:")
    lines.extend(distribution(match_methods))

    add("\n2. INCIDENT CONCENTRATION ON MATCHED DEVICES")
    incident_counts = [device["incident_count"] for device in found]
    add(f"  Median incidents per matched device: {median(incident_counts):.0f}")
    add(f"  Devices with multiple incidents:      {sum(count > 1 for count in incident_counts):,} ({percentage(sum(count > 1 for count in incident_counts), len(found)):.1%})")
    add("  Highest-incident matched devices:")
    for device in sorted(found, key=lambda value: value["incident_count"], reverse=True)[:15]:
        add(f"    {device['hostname']:<45} {device['incident_count']:>5,} incidents")

    add("\n3. ORION TABLE EVIDENCE COVERAGE")
    add(f"  {'Table':<48} {'Devices':>8} {'Coverage':>10} {'Rows sampled':>14}")
    for table in sorted({table for device in found for table in device.get('tables', {})}):
        add(f"  {table:<48} {table_hits[table]:>8,} {percentage(table_hits[table], len(found)):>9.1%} {table_rows[table]:>14,}")

    add("\n4. HARDWARE AND PLATFORM PROFILE (LATEST AVAILABLE DEVICE ROW)")
    add("  Operating system / version:")
    lines.extend(distribution(os_versions))
    add("  Device model:")
    lines.extend(distribution(models))
    add("  Domain:")
    lines.extend(distribution(domains))
    add("  Reboot required:")
    lines.extend(distribution(reboot_required))
    for label, values in (("Disk used percent", disk_values), ("RAM GB", ram_values), ("Uptime days", uptime_values)):
        if values:
            add(f"  {label}: n={len(values):,}, median={median(values):.1f}, min={min(values):.1f}, max={max(values):.1f}")
    if disk_values:
        add(f"  Devices at >=90% disk usage: {sum(value >= 90 for value in disk_values):,} ({percentage(sum(value >= 90 for value in disk_values), len(disk_values)):.1%})")

    add("\n5. PERFORMANCE AND EVENT SIGNALS")
    add("  Performance health status (sampled category rows):")
    lines.extend(distribution(performance_health))
    add("  Performance metrics with lowest median numeric value:")
    metric_medians = sorted(((key, median(values), len(values)) for key, values in performance_values.items()), key=lambda item: item[1])
    for key, value, count in metric_medians[:12]:
        add(f"    {key:<45} median={value:>8.2f}  n={count:,}")
    add("  Most frequent performance-event categories:")
    for category, count in event_categories.most_common(12):
        add(f"    {category:<45} rows={count:>6,}  event matches={event_counts[category]:>10,.0f}")
    if driver_errors:
        add("  Driver errors by driver (sampled rows):")
        for driver, count in driver_errors.most_common(12):
            add(f"    {driver:<45} errors={count:>10,.0f}")

    add("\n6. INTERPRETATION")
    add("  This report describes the Orion-confirmed subset, not all SNOW incidents or all Orion devices.")
    add("  A missing table row means no row was returned in the incident window; it is not proof that the device lacks that telemetry.")
    add("  Use the CSV for incident/device prioritization and inspect raw table rows before declaring a causal incident diagnosis.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")

    fields = list(device_rows[0]) if device_rows else []
    with open(DEVICE_SUMMARY, "w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(sorted(device_rows, key=lambda row: row["incident_count"], reverse=True))

    print(f"Wrote {REPORT}")
    print(f"Wrote {DEVICE_SUMMARY}")
    print(f"Matched devices: {len(found):,}; represented incidents: {found_incidents:,}")


if __name__ == "__main__":
    main()