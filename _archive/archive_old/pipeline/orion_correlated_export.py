#!/usr/bin/env python3
"""Export Orion-correlated incidents in proper formats and run an EDA on that subset.

For every resolved candidate incident that joins to an Orion device, this produces a
flat per-incident CSV, a structured nested JSON, and an EDA report describing only the
correlated population (incident metadata + Orion device evidence + resolution verdict).
"""

import csv
import json
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median

import orion_resolution_match as rm

CANDIDATES = "data/snow_incidents_orion_candidates.json"
MATCHES = "data/orion_match_results.json"

CSV_OUT = "outputs/correlation/orion_correlated_incidents.csv"
JSON_OUT = "outputs/correlation/orion_correlated_incidents.json"
REPORT = "outputs/correlation/orion_correlated_eda_report.txt"

INCIDENT_FIELDS = [
    "number", "opened_at", "closed_at", "state", "priority", "category",
    "subcategory", "assignment_group", "assigned_to", "close_code",
    "cmdb_ci", "u_serial_number", "short_description",
]


def dist(counter, total, limit=12):
    if not counter:
        return ["    No data."]
    return [
        f"    {str(key or 'Unknown'):<44} {count:>6,} ({count / total:>5.1%})"
        for key, count in counter.most_common(limit)
    ]


def build_correlated():
    with open(CANDIDATES, encoding="utf-8") as source:
        incidents = json.load(source)["incidents"]
    with open(MATCHES, encoding="utf-8") as source:
        devices = json.load(source)["devices"]

    device_by_host = {
        device["hostname"].lower(): device
        for device in devices
        if device.get("found_in_orion")
    }

    correlated = []
    for incident in incidents:
        if not (rm.has_text(incident.get("close_notes")) or rm.has_text(incident.get("close_code"))):
            continue
        hostname = str(incident.get("cmdb_ci") or "").strip().lower()
        device = device_by_host.get(hostname)
        if not device:
            continue

        tables = device.get("tables", {})
        detail = rm.latest_row(rm.rows_for(tables, "device_daily_detail"))
        events = rm.event_categories(tables)

        themes = rm.classify_theme(incident)
        if themes:
            priority = {"supported": 0, "contradicted": 1, "inconclusive": 2}
            per_theme = [(theme, *rm.evaluate(theme, tables)) for theme in themes]
            theme, verdict, evidence = min(per_theme, key=lambda item: priority[item[1]])
        else:
            theme, verdict, evidence = "unclassified", "unclassified", "resolution text not themed"

        health = Counter(
            row.get("health_status")
            for row in rm.rows_for(tables, "device_performance_category_daily_detail")
        )
        dominant_health = health.most_common(1)[0][0] if health else ""

        correlated.append({
            "incident": {field: incident.get(field, "") for field in INCIDENT_FIELDS},
            "orion": {
                "resolved_name": device.get("resolved_name", ""),
                "match_method": device.get("match_method", ""),
                "tables_with_data": sum(1 for rows in tables.values() if isinstance(rows, list) and rows),
                "operating_system": detail.get("operating_system", ""),
                "os_version": detail.get("os_version", ""),
                "model": detail.get("model", ""),
                "domain": detail.get("domain", ""),
                "disk_used_percent": detail.get("disk_used_percent", ""),
                "ram_gb": detail.get("ram_gb", ""),
                "uptime_days": detail.get("device_uptime_days", ""),
                "reboot_required": detail.get("reboot_required", ""),
                "dominant_perf_health": dominant_health,
                "netlat_events": int(events.get("netlat", 0)),
                "appcrash_events": int(events.get("appcrash", 0)),
                "mem_events": int(events.get("mem", 0)),
                "netoutage_events": int(events.get("netoutage", 0)),
            },
            "resolution_check": {"theme": theme, "verdict": verdict, "evidence": evidence},
        })
    return correlated


def write_files(correlated):
    with open(JSON_OUT, "w", encoding="utf-8") as output:
        json.dump({"correlated_incidents": len(correlated), "incidents": correlated}, output, indent=2, default=str)

    flat_fields = (
        [f"incident_{field}" for field in INCIDENT_FIELDS]
        + [f"orion_{key}" for key in correlated[0]["orion"]]
        + ["theme", "verdict", "evidence"]
    )
    with open(CSV_OUT, "w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=flat_fields)
        writer.writeheader()
        for record in correlated:
            row = {f"incident_{key}": value for key, value in record["incident"].items()}
            row.update({f"orion_{key}": value for key, value in record["orion"].items()})
            row.update({
                "theme": record["resolution_check"]["theme"],
                "verdict": record["resolution_check"]["verdict"],
                "evidence": record["resolution_check"]["evidence"],
            })
            writer.writerow(row)


def write_report(correlated):
    total = len(correlated)
    verdicts = Counter(record["resolution_check"]["verdict"] for record in correlated)
    themes = Counter(record["resolution_check"]["theme"] for record in correlated)
    categories = Counter(record["incident"]["category"] or "Unknown" for record in correlated)
    priorities = Counter(record["incident"]["priority"] or "Unknown" for record in correlated)
    close_codes = Counter(record["incident"]["close_code"] or "Unknown" for record in correlated)
    os_versions = Counter(f"{r['orion']['operating_system'] or 'Unknown'} | {r['orion']['os_version'] or 'Unknown'}" for r in correlated)
    models = Counter(record["orion"]["model"] or "Unknown" for record in correlated)
    domains = Counter(record["orion"]["domain"] or "Unknown" for record in correlated)
    methods = Counter(record["orion"]["match_method"] or "Unknown" for record in correlated)
    health = Counter(record["orion"]["dominant_perf_health"] or "Unknown" for record in correlated)

    disk_vals = [rm.numeric(r["orion"]["disk_used_percent"]) for r in correlated]
    disk_vals = [value for value in disk_vals if value is not None]
    ram_vals = [rm.numeric(r["orion"]["ram_gb"]) for r in correlated]
    ram_vals = [value for value in ram_vals if value is not None]
    uptime_vals = [rm.numeric(r["orion"]["uptime_days"]) for r in correlated]
    uptime_vals = [value for value in uptime_vals if value is not None]
    tables_vals = [record["orion"]["tables_with_data"] for record in correlated]

    signal_counts = {
        "netlat": sum(r["orion"]["netlat_events"] for r in correlated),
        "appcrash": sum(r["orion"]["appcrash_events"] for r in correlated),
        "mem": sum(r["orion"]["mem_events"] for r in correlated),
        "netoutage": sum(r["orion"]["netoutage_events"] for r in correlated),
    }

    lines = []
    add = lines.append
    add("=" * 88)
    add("ORION-CORRELATED INCIDENTS - EXPLORATORY DATA ANALYSIS")
    add("=" * 88)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Correlated incidents (resolved AND matched to an Orion device): {total:,}")
    add("Scope: only incidents that both have a resolution and join to Orion telemetry.")

    add("\n1. RESOLUTION VERDICTS")
    lines.extend(dist(verdicts, total))

    add("\n2. RESOLUTION THEMES")
    lines.extend(dist(themes, total))

    add("\n3. INCIDENT PRIORITY")
    lines.extend(dist(priorities, total))

    add("\n4. INCIDENT CATEGORY")
    lines.extend(dist(categories, total))

    add("\n5. CLOSE CODE")
    lines.extend(dist(close_codes, total))

    add("\n6. ORION RESOLUTION METHOD")
    lines.extend(dist(methods, total))

    add("\n7. DEVICE OS / VERSION")
    lines.extend(dist(os_versions, total))

    add("\n8. DEVICE MODEL")
    lines.extend(dist(models, total))

    add("\n9. DEVICE DOMAIN")
    lines.extend(dist(domains, total))

    add("\n10. DOMINANT PERFORMANCE HEALTH (per correlated device)")
    lines.extend(dist(health, total))

    add("\n11. NUMERIC DEVICE SIGNALS")
    for label, values in (("Disk used %", disk_vals), ("RAM GB", ram_vals), ("Uptime days", uptime_vals), ("Tables with data", tables_vals)):
        if values:
            add(f"  {label:<20} n={len(values):>5,}  median={median(values):>7.1f}  min={min(values):>6.1f}  max={max(values):>7.1f}")
    if disk_vals:
        critical = sum(value >= 90 for value in disk_vals)
        add(f"  Devices at >=90% disk: {critical:,} ({critical / len(disk_vals):.1%})")

    add("\n12. AGGREGATE ORION EVENT SIGNALS (sampled)")
    for name, count in sorted(signal_counts.items(), key=lambda item: item[1], reverse=True):
        add(f"  {name:<12} {count:>12,} event matches")

    add("\n13. NOTES")
    add("  This EDA covers only the correlated subset; it is not representative of all SNOW incidents.")
    add("  Per-incident detail is in orion_correlated_incidents.csv and orion_correlated_incidents.json.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


def main():
    correlated = build_correlated()
    if not correlated:
        print("No correlated incidents found.")
        return
    write_files(correlated)
    write_report(correlated)
    print(f"Correlated incidents: {len(correlated):,}")
    print(f"Wrote {CSV_OUT}")
    print(f"Wrote {JSON_OUT}")
    print(f"Wrote {REPORT}")


if __name__ == "__main__":
    main()
