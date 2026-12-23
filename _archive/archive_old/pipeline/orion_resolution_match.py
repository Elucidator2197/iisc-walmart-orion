#!/usr/bin/env python3
"""Validate SNOW incident resolutions against Orion telemetry.

Joins each resolved candidate incident to its Orion-matched device, classifies the
stated resolution into a theme, then checks whether Orion signals in the incident
window support, contradict, or are inconclusive about that resolution.
"""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime

CANDIDATES = "data/snow_incidents_orion_candidates.json"
MATCHES = "data/orion_match_results.json"
REPORT = "outputs/correlation/orion_resolution_match_report.txt"
DETAIL_CSV = "outputs/correlation/orion_resolution_match_detail.csv"

# Resolution themes -> keywords found in close_notes / close_code / category / short_description.
THEME_KEYWORDS = {
    "reboot": ["reboot", "restart", "power cycle", "rebooted"],
    "disk": ["disk", "storage", "c: drive", "cleared space", "disk space", "cleanup", "free space"],
    "network": ["network", "vpn", "wifi", "wi-fi", "connectivity", "latency", "outage", "ethernet", "lan"],
    "app_crash": ["crash", "application", "app hang", "not responding", "reinstall app", "software"],
    "driver": ["driver", "printer driver", "gpu driver", "device driver"],
    "hardware": ["hardware", "replace", "replacement", "battery", "screen", "display", "keyboard", "motherboard"],
    "reimage": ["reimage", "re-image", "os reload", "rebuild", "wipe"],
    "account": ["password", "account", "unlock", "login", "credential", "mfa"],
}

# Orion signal availability per theme -> which table + condition confirms telemetry.
def has_text(value):
    return bool(value and str(value).strip() and str(value).strip().lower() not in ("none", "nan"))


def numeric(value):
    if value is None:
        return None
    match = re.search(r"-?\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def latest_row(rows):
    return max(rows, key=lambda row: str(row.get("load_date", ""))) if rows else {}


def rows_for(tables, table):
    rows = tables.get(table, [])
    return rows if isinstance(rows, list) else []


def classify_theme(incident):
    corpus = " ".join(
        str(incident.get(field) or "")
        for field in ("close_notes", "close_code", "category", "subcategory", "short_description", "u_resolution_type")
    ).lower()
    themes = [theme for theme, words in THEME_KEYWORDS.items() if any(word in corpus for word in words)]
    return themes


def event_categories(tables):
    counts = Counter()
    for row in rows_for(tables, "device_performance_event_daily_summary"):
        category = str(row.get("event_category") or "").lower()
        counts[category] += numeric(row.get("event_match_count")) or 0
    return counts


def evaluate(theme, tables):
    """Return (verdict, evidence) for one theme against a device's Orion tables."""
    detail = latest_row(rows_for(tables, "device_daily_detail"))
    events = event_categories(tables)

    if theme == "reboot":
        uptime = numeric(detail.get("device_uptime_days"))
        reboot_required = str(detail.get("reboot_required") or "")
        if uptime is not None and uptime <= 3:
            return "supported", f"uptime={uptime:.0f}d (recent reboot)"
        if reboot_required.lower().startswith("yes"):
            return "contradicted", "reboot still pending after resolution"
        if uptime is not None:
            return "inconclusive", f"uptime={uptime:.0f}d"
        return "inconclusive", "no uptime data"

    if theme == "disk":
        disk = numeric(detail.get("disk_used_percent"))
        if disk is None:
            return "inconclusive", "no disk data"
        if disk >= 90:
            return "contradicted", f"disk still {disk:.0f}% used"
        return "supported", f"disk {disk:.0f}% used (healthy)"

    if theme == "network":
        latency = events.get("netlat", 0) + events.get("netoutage", 0) + events.get("wifisignal", 0)
        if latency > 0:
            return "supported", f"network events present ({latency:.0f} matches)"
        return "inconclusive", "no network events in window"

    if theme == "app_crash":
        crashes = events.get("appcrash", 0)
        if crashes > 0:
            return "supported", f"appcrash events present ({crashes:.0f} matches)"
        return "inconclusive", "no appcrash events in window"

    if theme == "driver":
        driver_rows = rows_for(tables, "device_drivers_daily_detail")
        error_rows = rows_for(tables, "device_driver_errors_daily_detail")
        if error_rows:
            return "supported", f"{len(error_rows)} driver-error rows"
        if driver_rows:
            return "inconclusive", f"{len(driver_rows)} driver rows, no logged errors"
        return "inconclusive", "no driver data"

    if theme in ("hardware", "reimage"):
        if detail:
            return "inconclusive", "device present; hardware/reimage not verifiable from telemetry"
        return "inconclusive", "no device data"

    if theme == "account":
        return "inconclusive", "account resolution not observable in device telemetry"

    return "inconclusive", "no rule for theme"


def main():
    with open(CANDIDATES, encoding="utf-8") as source:
        incidents = json.load(source)["incidents"]
    with open(MATCHES, encoding="utf-8") as source:
        devices = json.load(source)["devices"]

    device_by_host = {
        device["hostname"].lower(): device
        for device in devices
        if device.get("found_in_orion")
    }

    verdict_totals = Counter()
    theme_totals = Counter()
    theme_verdict = defaultdict(Counter)
    detail_rows = []

    resolved = [inc for inc in incidents if has_text(inc.get("close_notes")) or has_text(inc.get("close_code"))]

    for incident in resolved:
        hostname = str(incident.get("cmdb_ci") or "").strip().lower()
        device = device_by_host.get(hostname)
        themes = classify_theme(incident)

        if not device:
            verdict_totals["no_orion_device"] += 1
            base_verdict, evidence, theme_label = "no_orion_device", "device not matched in Orion", ";".join(themes) or "unclassified"
        elif not themes:
            verdict_totals["unclassified"] += 1
            base_verdict, evidence, theme_label = "unclassified", "resolution text not mapped to a theme", "unclassified"
        else:
            tables = device.get("tables", {})
            per_theme = [(theme, *evaluate(theme, tables)) for theme in themes]
            priority = {"supported": 0, "contradicted": 1, "inconclusive": 2}
            theme, base_verdict, evidence = min(per_theme, key=lambda item: priority[item[1]])
            theme_label = theme
            verdict_totals[base_verdict] += 1
            theme_totals[theme] += 1
            theme_verdict[theme][base_verdict] += 1

        detail_rows.append({
            "number": incident.get("number", ""),
            "cmdb_ci": incident.get("cmdb_ci", ""),
            "state": incident.get("state", ""),
            "close_code": incident.get("close_code", ""),
            "category": incident.get("category", ""),
            "theme": theme_label,
            "verdict": base_verdict,
            "evidence": evidence,
            "short_description": (incident.get("short_description", "") or "")[:120],
        })

    total = len(resolved)
    lines = []
    add = lines.append
    add("=" * 88)
    add("SNOW RESOLUTION vs ORION TELEMETRY - VALIDATION")
    add("=" * 88)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Resolved candidate incidents evaluated: {total:,}")
    add("Verdict definitions: supported = Orion signal aligns; contradicted = telemetry conflicts;")
    add("inconclusive = matched but no relevant signal; no_orion_device = incident device not in Orion; unclassified = resolution text not themed.")

    add("\n1. OVERALL VERDICTS")
    for verdict, count in verdict_totals.most_common():
        add(f"  {verdict:<20} {count:>6,} ({count / total:>6.1%})")

    matched = sum(count for verdict, count in verdict_totals.items() if verdict in ("supported", "contradicted", "inconclusive"))
    add(f"\n  Incidents joined to an Orion device: {matched:,} ({matched / total:.1%})")

    add("\n2. VERDICTS BY RESOLUTION THEME (Orion-matched only)")
    add(f"  {'Theme':<14} {'Total':>7} {'Supported':>10} {'Contradicted':>13} {'Inconclusive':>13}")
    for theme, count in theme_totals.most_common():
        breakdown = theme_verdict[theme]
        add(f"  {theme:<14} {count:>7,} {breakdown['supported']:>10,} {breakdown['contradicted']:>13,} {breakdown['inconclusive']:>13,}")

    add("\n3. INTERPRETATION")
    add("  'supported' means Orion had a signal consistent with the stated fix, not proof of causation.")
    add("  'contradicted' flags resolutions worth auditing (e.g. disk cleanup closed while disk still >=90%).")
    add("  Hardware / reimage / account resolutions are inherently inconclusive from device telemetry alone.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")

    with open(DETAIL_CSV, "w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(detail_rows[0]))
        writer.writeheader()
        writer.writerows(detail_rows)

    print(f"Wrote {REPORT}")
    print(f"Wrote {DETAIL_CSV}")
    print(f"Evaluated {total:,} resolved incidents; Orion-joined {matched:,}")


if __name__ == "__main__":
    main()
