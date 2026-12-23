#!/usr/bin/env python3
"""
SNOW Incident ↔ Orion Deep Analysis Report Generator.

Reads the saved incident + Orion analysis from snow_orion_analysis_results.json
(produced by snow_orion_bulk_analysis.py), enriches with additional Orion tables
(hygiene, processes, drivers, WiFi, network, overall health), and produces a
structured multi-section report plus a CSV summary.

Usage:
    # First run the bulk analysis to produce the base data:
    python snow_orion_bulk_analysis.py --resume --max-incidents 200

    # Then run this for the deep report:
    python snow_orion_deep_report.py [--max N] [--skip-enrich]
"""

import csv
import json
import re
import sys
import argparse
from collections import Counter, defaultdict
from datetime import datetime, timedelta

from google.cloud import bigquery

import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orion_config import QUERY_PROJECT, SOURCE_DATASET

INPUT_FILE = "data/snow_orion_analysis_results.json"
REPORT_FILE = "outputs/snow/snow_orion_deep_report.txt"
CSV_FILE = "outputs/snow/snow_orion_summary.csv"
ENRICHED_JSON = "outputs/snow/snow_orion_deep_results.json"

LOOKBACK_DAYS = 7
LOOKAHEAD_DAYS = 3


def parse_args():
    p = argparse.ArgumentParser(description="Generate deep structured report from SNOW+Orion data.")
    p.add_argument("--max", type=int, default=0, help="Max incidents to enrich (0=all diagnosed)")
    p.add_argument("--skip-enrich", action="store_true", help="Skip BigQuery enrichment, use existing data")
    return p.parse_args()


# ─── Additional Orion Queries ──────────────────────────────────────────────────

def _make_params(computer_name, start_date, end_date):
    return bigquery.QueryJobConfig(query_parameters=[
        bigquery.ScalarQueryParameter("device_name", "STRING", computer_name),
        bigquery.ScalarQueryParameter("start_date", "STRING", start_date),
        bigquery.ScalarQueryParameter("end_date", "STRING", end_date),
    ])


def _date_window(opened_at_str):
    try:
        opened = datetime.strptime(opened_at_str[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, IndexError, TypeError):
        return None, None
    return (
        (opened - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d"),
        (opened + timedelta(days=LOOKAHEAD_DAYS)).strftime("%Y-%m-%d"),
    )


def query_overall_health(client, computer_name, start, end):
    """device_performance_daily_summary — single overall health score per day."""
    q = f"""
    SELECT load_date, overall_score, health_status
    FROM `{SOURCE_DATASET}.device_performance_daily_summary`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


def query_hygiene(client, computer_name, start, end):
    """hygiene_checks_daily_summary — patching/compliance status."""
    q = f"""
    SELECT load_date, check_name, check_result, check_detail
    FROM `{SOURCE_DATASET}.hygiene_checks_daily_summary`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date, check_name
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


def query_top_processes(client, computer_name, start, end):
    """top_process_metric_daily_detail — which processes consume CPU/RAM."""
    q = f"""
    SELECT load_date, process_name, avg_cpu_percent, avg_memory_mb, instance_count
    FROM `{SOURCE_DATASET}.top_process_metric_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date, avg_cpu_percent DESC
    LIMIT 30
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


def query_driver_errors(client, computer_name, start, end):
    """device_driver_errors_daily_detail — hardware driver failures."""
    q = f"""
    SELECT load_date, driver_name, error_count, error_message
    FROM `{SOURCE_DATASET}.device_driver_errors_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    LIMIT 20
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


def query_wifi(client, computer_name, start, end):
    """wireless_network_daily_detail — WiFi signal, SSID."""
    q = f"""
    SELECT load_date, ssid, signal_strength, channel, frequency, auth_type
    FROM `{SOURCE_DATASET}.wireless_network_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    LIMIT 15
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


def query_network_adapters(client, computer_name, start, end):
    """network_adapter_daily_detail — NIC status."""
    q = f"""
    SELECT load_date, adapter_name, adapter_status, link_speed, mac_address, ipv4_address
    FROM `{SOURCE_DATASET}.network_adapter_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    LIMIT 20
    """
    try:
        rows = list(client.query(q, job_config=_make_params(computer_name, start, end)).result())
        return [dict(r) for r in rows]
    except Exception:
        return []


# ─── Enrichment ────────────────────────────────────────────────────────────────

def enrich_results(results, client, max_count):
    """Add extra Orion data to results that already have a diagnosis."""
    enrichable = [r for r in results if r.get("orion", {}).get("diagnosis")]
    if max_count:
        enrichable = enrichable[:max_count]

    print(f"  Enriching {len(enrichable)} incidents with additional Orion data...")

    for i, r in enumerate(enrichable):
        if i > 0 and i % 10 == 0:
            print(f"    Progress: {i}/{len(enrichable)}")

        best = r["orion"]["matches"][0]
        computer_name = best["computer_name"]
        inc = r["incident"]
        opened_at = inc.get("opened_at") or inc.get("sys_created_on", "")
        start, end = _date_window(opened_at)
        if not start:
            continue

        extra = r["orion"].setdefault("extra", {})
        extra["overall_health"] = query_overall_health(client, computer_name, start, end)
        extra["hygiene"] = query_hygiene(client, computer_name, start, end)
        extra["top_processes"] = query_top_processes(client, computer_name, start, end)
        extra["driver_errors"] = query_driver_errors(client, computer_name, start, end)
        extra["wifi"] = query_wifi(client, computer_name, start, end)
        extra["network_adapters"] = query_network_adapters(client, computer_name, start, end)

    return results


# ─── Root Cause Logic ──────────────────────────────────────────────────────────

def determine_root_causes(r):
    """Analyze all available Orion data to determine root causes."""
    diag = r.get("orion", {}).get("diagnosis") or {}
    extra = r.get("orion", {}).get("extra") or {}
    detail = diag.get("device_detail", [])
    perf = diag.get("perf_issues", [])
    crashes = diag.get("crashes", [])
    events = diag.get("events", [])

    causes = []

    # Device state
    if detail:
        d = detail[0]
        disk = str(d.get("disk_used_percent", ""))
        nums = re.findall(r'\d+', disk)
        if nums and int(nums[0]) >= 90:
            causes.append(("CRITICAL", f"Disk {disk} — near capacity"))

        uptime = str(d.get("device_uptime_days", ""))
        nums2 = re.findall(r'\d+', uptime)
        if nums2 and int(nums2[0]) > 30:
            causes.append(("HIGH", f"Uptime {uptime} days — needs reboot"))

        reboot = str(d.get("reboot_required", ""))
        if reboot and reboot.lower() not in ("", "no", "false", "none"):
            causes.append(("HIGH", "Reboot pending — updates waiting"))

    # Performance scores
    score_cats = defaultdict(list)
    for p in perf:
        key = p.get("performance_key", "")
        status = p.get("health_status", "")
        score_cats[key].append(status)

    for key, statuses in score_cats.items():
        very_poor = sum(1 for s in statuses if s == "Very Poor")
        poor = sum(1 for s in statuses if s == "Poor")
        if very_poor > 3:
            causes.append(("CRITICAL", f"{key}: Very Poor for {very_poor} days"))
        elif very_poor > 0:
            causes.append(("HIGH", f"{key}: Very Poor for {very_poor} days"))
        elif poor > 3:
            causes.append(("MEDIUM", f"{key}: Poor for {poor} days"))

    # Crashes
    if crashes:
        total_crashes = sum(int(c.get("crash_count", 0) or 0) for c in crashes if str(c.get("crash_count","")).isdigit())
        apps = set(c.get("application_name", "") for c in crashes[:5] if c.get("application_name"))
        if total_crashes > 10:
            causes.append(("HIGH", f"{total_crashes} crashes: {', '.join(list(apps)[:3])}"))
        elif crashes:
            causes.append(("MEDIUM", f"App crashes: {', '.join(list(apps)[:3])}"))

    # Overall health
    health = extra.get("overall_health", [])
    if health:
        poor_days = [h for h in health if str(h.get("health_status", "")).lower() in ("poor", "very poor")]
        if len(poor_days) > 3:
            scores = [h.get("overall_score") for h in poor_days if h.get("overall_score")]
            avg = sum(float(s) for s in scores) / len(scores) if scores else 0
            causes.append(("CRITICAL", f"Overall health Poor/Very Poor for {len(poor_days)} days (avg score: {avg:.0f})"))

    # Driver errors
    drivers = extra.get("driver_errors", [])
    if drivers:
        driver_names = set(d.get("driver_name", "") for d in drivers)
        causes.append(("MEDIUM", f"Driver errors: {', '.join(list(driver_names)[:3])}"))

    # WiFi
    wifi = extra.get("wifi", [])
    if wifi:
        for w in wifi:
            sig = w.get("signal_strength")
            if sig and str(sig).lstrip("-").isdigit() and int(str(sig)) < -70:
                causes.append(("HIGH", f"Weak WiFi signal ({sig} dBm) on {w.get('ssid','')}"))
                break

    # Hygiene
    hygiene = extra.get("hygiene", [])
    failed = [h for h in hygiene if str(h.get("check_result", "")).lower() in ("fail", "failed", "non-compliant")]
    if failed:
        checks = set(h.get("check_name", "") for h in failed)
        causes.append(("MEDIUM", f"Failed hygiene checks: {', '.join(list(checks)[:3])}"))

    # Top processes (CPU hog)
    procs = extra.get("top_processes", [])
    cpu_hogs = [p for p in procs if p.get("avg_cpu_percent") and float(p.get("avg_cpu_percent", 0) or 0) > 50]
    if cpu_hogs:
        names = set(p.get("process_name", "") for p in cpu_hogs[:3])
        causes.append(("HIGH", f"CPU-heavy processes: {', '.join(names)}"))

    # Sort by severity
    severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
    causes.sort(key=lambda x: severity_order.get(x[0], 9))
    return causes


# ─── Keyword Correlation ──────────────────────────────────────────────────────

INCIDENT_KEYWORDS = {
    "offline": ["netoutage", "netlat"],
    "slow": ["cpu", "mem", "diskcap", "boottime", "logontime"],
    "crash": ["appcrash"],
    "freeze": ["cpu", "mem"],
    "blue screen": ["appcrash", "bsod"],
    "bsod": ["appcrash", "bsod"],
    "disk": ["diskcap"],
    "disk full": ["diskcap"],
    "memory": ["mem"],
    "network": ["netlat", "netoutage", "wifisignal"],
    "wifi": ["wifisignal", "netlat"],
    "boot": ["boottime", "logontime"],
    "login": ["logontime"],
    "rdp": ["netlat", "netoutage"],
    "printer": [],
    "monitor": [],
    "keyboard": [],
    "mouse": [],
}


def correlate_keywords(incident, events):
    """Match incident description keywords against Orion events."""
    desc = f"{incident.get('short_description', '')} {incident.get('description', '')}".lower()
    event_cats = set(str(e.get("event_category", "")).lower() for e in events)

    matches = []
    for keyword, expected_events in INCIDENT_KEYWORDS.items():
        if keyword in desc:
            matched_events = [e for e in expected_events if e in event_cats]
            if matched_events:
                matches.append(("CONFIRMED", keyword, matched_events))
            elif expected_events:
                matches.append(("UNCONFIRMED", keyword, expected_events))
            else:
                matches.append(("HARDWARE", keyword, []))

    return matches


# ─── Report Writer ─────────────────────────────────────────────────────────────

def write_report(data, results):
    """Generate the full structured report."""
    diagnosed = [r for r in results if r.get("orion", {}).get("diagnosis")]

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        _write_executive_summary(f, data, results, diagnosed)
        _write_pattern_analysis(f, diagnosed)
        _write_incident_details(f, diagnosed)
        _write_recommendations(f, diagnosed)

    print(f"  Report: {REPORT_FILE} ({sum(1 for _ in open(REPORT_FILE))} lines)")


def _write_executive_summary(f, data, results, diagnosed):
    f.write("╔" + "═" * 88 + "╗\n")
    f.write("║  SNOW ↔ Orion Deep Root Cause Analysis Report" + " " * 42 + "║\n")
    f.write(f"║  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}" + " " * 56 + "║\n")
    f.write("╚" + "═" * 88 + "╝\n\n")

    total = len(results) + len(data.get("other_incidents", []))
    matched = sum(1 for r in results if r.get("orion", {}).get("found"))

    f.write("┌─────────────────────────────────────────────────────────────────┐\n")
    f.write("│  1. EXECUTIVE SUMMARY                                         │\n")
    f.write("└─────────────────────────────────────────────────────────────────┘\n\n")

    f.write(f"  Incidents analyzed:        {len(results)}\n")
    f.write(f"  Matched to Orion device:   {matched}\n")
    f.write(f"  Full diagnosis available:  {len(diagnosed)}\n\n")

    # Root cause distribution
    all_causes = []
    for r in diagnosed:
        causes = determine_root_causes(r)
        all_causes.extend(causes)

    if all_causes:
        severity_counts = Counter(c[0] for c in all_causes)
        f.write("  Root Cause Severity Distribution:\n")
        for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW"]:
            cnt = severity_counts.get(sev, 0)
            bar = "█" * (cnt // 2) if cnt else ""
            f.write(f"    {sev:10s}: {cnt:4d}  {bar}\n")

        f.write("\n  Top Root Cause Categories:\n")
        cat_counts = Counter()
        for _, desc in all_causes:
            cat = desc.split(":")[0].split("—")[0].split("(")[0].strip()
            cat_counts[cat] += 1
        for cat, cnt in cat_counts.most_common(10):
            f.write(f"    {cat}: {cnt}\n")

    f.write("\n")


def _write_pattern_analysis(f, diagnosed):
    f.write("┌─────────────────────────────────────────────────────────────────┐\n")
    f.write("│  2. PATTERN ANALYSIS                                          │\n")
    f.write("└─────────────────────────────────────────────────────────────────┘\n\n")

    # By device model
    models = Counter()
    for r in diagnosed:
        detail = r.get("orion", {}).get("diagnosis", {}).get("device_detail", [])
        if detail:
            models[detail[0].get("model", "Unknown")] += 1
    f.write("  Top Failing Device Models:\n")
    for model, cnt in models.most_common(10):
        f.write(f"    {cnt:4d}  {model}\n")
    f.write("\n")

    # By store
    stores = Counter()
    for r in diagnosed:
        dept = r.get("incident", {}).get("u_department_id", "")
        city = r.get("incident", {}).get("u_department_city", "")
        if dept:
            stores[f"{dept} ({city})"] += 1
    f.write("  Top Affected Stores:\n")
    for store, cnt in stores.most_common(10):
        f.write(f"    {cnt:4d}  {store}\n")
    f.write("\n")

    # By incident category
    categories = Counter()
    for r in diagnosed:
        cat = r.get("incident", {}).get("category", "Unknown")
        categories[cat] += 1
    f.write("  Incident Categories:\n")
    for cat, cnt in categories.most_common(10):
        f.write(f"    {cnt:4d}  {cat}\n")
    f.write("\n")

    # By OS
    os_counts = Counter()
    for r in diagnosed:
        detail = r.get("orion", {}).get("diagnosis", {}).get("device_detail", [])
        if detail:
            os_counts[detail[0].get("operating_system", "Unknown")] += 1
    f.write("  Operating Systems:\n")
    for os_name, cnt in os_counts.most_common(10):
        f.write(f"    {cnt:4d}  {os_name}\n")
    f.write("\n\n")


def _write_incident_details(f, diagnosed):
    f.write("┌─────────────────────────────────────────────────────────────────┐\n")
    f.write("│  3. PER-INCIDENT DEEP DIVE                                    │\n")
    f.write("└─────────────────────────────────────────────────────────────────┘\n")

    for idx, r in enumerate(diagnosed, 1):
        inc = r["incident"]
        orion = r["orion"]
        best = orion["matches"][0]
        diag = orion.get("diagnosis", {}) or {}
        extra = orion.get("extra", {}) or {}
        detail = diag.get("device_detail", [])
        perf = diag.get("perf_issues", [])
        events = diag.get("events", [])
        crashes = diag.get("crashes", [])

        f.write(f"\n{'━' * 90}\n")
        f.write(f"  [{idx}/{len(diagnosed)}] {inc.get('number','')} — {best.get('computer_name','')}\n")
        f.write(f"{'━' * 90}\n\n")

        # 3a. Incident Info
        f.write("  ┌── INCIDENT ────────────────────────────────────────────────\n")
        f.write(f"  │ Why: {inc.get('short_description','')[:150]}\n")
        desc = inc.get("description", "")
        if desc:
            f.write(f"  │ Detail: {desc[:300]}\n")
        f.write(f"  │ Category: {inc.get('category','')} / {inc.get('subcategory','')}\n")
        f.write(f"  │ Store: {inc.get('u_department_id','')} ({inc.get('u_department_city','')}, {inc.get('u_department_state','')})\n")
        f.write(f"  │ Opened: {inc.get('opened_at', inc.get('sys_created_on',''))} | State: {inc.get('state','')}\n")
        close = inc.get("close_notes", "")
        if close:
            f.write(f"  │ Resolution: {close[:200]}\n")
        f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3b. Device Hardware
        f.write("  ┌── DEVICE ──────────────────────────────────────────────────\n")
        if detail:
            d = detail[0]
            f.write(f"  │ Name: {d.get('computer_name','')}\n")
            f.write(f"  │ OS: {d.get('operating_system','')} {d.get('os_version','')}\n")
            f.write(f"  │ Model: {d.get('model','')} | Serial: {d.get('serial_number','')}\n")
            f.write(f"  │ CPU: {d.get('cpu','')}\n")
            f.write(f"  │ RAM: {d.get('ram_gb','')}GB\n")
            f.write(f"  │ Disk: {d.get('disk_used_percent','')} used ({d.get('disk_free_space_gb','')} free / {d.get('disk_total_space_gb','')} total)\n")
            f.write(f"  │ Uptime: {d.get('device_uptime_days','')} days | Reboot req: {str(d.get('reboot_required',''))[:60]}\n")
            f.write(f"  │ Last online: {d.get('device_last_online_ts','')}\n")
        f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3c. Overall Health Timeline
        health = extra.get("overall_health", [])
        if health:
            f.write("  ┌── HEALTH TIMELINE ──────────────────────────────────────\n")
            for h in health:
                score = h.get("overall_score", "?")
                status = h.get("health_status", "")
                marker = "🔴" if status in ("Very Poor", "Poor") else "🟡" if status == "Fair" else "🟢"
                f.write(f"  │ {str(h.get('load_date',''))[:10]}: {marker} Score={score} ({status})\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3d. Performance Issues
        if perf:
            f.write("  ┌── PERFORMANCE SCORES (Poor/Very Poor) ──────────────────\n")
            by_date = defaultdict(list)
            for p in perf:
                dt = str(p.get("load_date", ""))[:10]
                by_date[dt].append(f"{p['performance_key']}={p.get('performance_value')}({p['health_status']})")
            for dt, items in sorted(by_date.items())[-5:]:
                f.write(f"  │ {dt}: {', '.join(items)}\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3e. Top Processes
        procs = extra.get("top_processes", [])
        if procs:
            f.write("  ┌── TOP PROCESSES (CPU/Memory) ───────────────────────────\n")
            seen = set()
            for p in procs[:10]:
                name = p.get("process_name", "")
                if name in seen:
                    continue
                seen.add(name)
                f.write(f"  │ {name}: CPU={p.get('avg_cpu_percent','')}% RAM={p.get('avg_memory_mb','')}MB\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3f. WiFi
        wifi = extra.get("wifi", [])
        if wifi:
            f.write("  ┌── WIFI ─────────────────────────────────────────────────\n")
            for w in wifi[:5]:
                sig = w.get("signal_strength", "")
                f.write(f"  │ {str(w.get('load_date',''))[:10]}: SSID={w.get('ssid','')} Signal={sig}dBm Ch={w.get('channel','')}\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3g. Network Adapters
        nics = extra.get("network_adapters", [])
        if nics:
            f.write("  ┌── NETWORK ADAPTERS ─────────────────────────────────────\n")
            seen_nics = set()
            for n in nics:
                name = n.get("adapter_name", "")
                if name in seen_nics:
                    continue
                seen_nics.add(name)
                f.write(f"  │ {name}: {n.get('adapter_status','')} Speed={n.get('link_speed','')} IP={n.get('ipv4_address','')}\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3h. Driver Errors
        drivers = extra.get("driver_errors", [])
        if drivers:
            f.write("  ┌── DRIVER ERRORS ────────────────────────────────────────\n")
            for dr in drivers[:5]:
                f.write(f"  │ {str(dr.get('load_date',''))[:10]}: {dr.get('driver_name','')} (x{dr.get('error_count','')}) {str(dr.get('error_message',''))[:80]}\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3i. Events & Crashes
        if events:
            f.write("  ┌── EVENTS ───────────────────────────────────────────────\n")
            for ev in events[:10]:
                f.write(f"  │ {str(ev.get('load_date',''))[:10]}: {ev.get('event_category','')} (x{ev.get('event_match_count','')})\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        if crashes:
            f.write("  ┌── APP CRASHES ──────────────────────────────────────────\n")
            for cr in crashes[:5]:
                f.write(f"  │ {str(cr.get('load_date',''))[:10]}: {cr.get('application_name','')} (x{cr.get('crash_count','')})\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3j. Hygiene
        hygiene = extra.get("hygiene", [])
        if hygiene:
            f.write("  ┌── HYGIENE / COMPLIANCE ─────────────────────────────────\n")
            seen_checks = set()
            for h in hygiene:
                name = h.get("check_name", "")
                if name in seen_checks:
                    continue
                seen_checks.add(name)
                result = h.get("check_result", "")
                marker = "✅" if result.lower() in ("pass", "compliant") else "❌"
                f.write(f"  │ {marker} {name}: {result}\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3k. Keyword Correlation
        kw_matches = correlate_keywords(inc, events)
        if kw_matches:
            f.write("  ┌── KEYWORD ↔ EVENT CORRELATION ──────────────────────────\n")
            for status, keyword, matched in kw_matches:
                icon = "✅" if status == "CONFIRMED" else "⚠️" if status == "UNCONFIRMED" else "🔧"
                f.write(f"  │ {icon} \"{keyword}\" in description → {status}")
                if matched:
                    f.write(f" (Orion events: {', '.join(matched)})")
                f.write("\n")
            f.write("  └────────────────────────────────────────────────────────────\n\n")

        # 3l. Root Cause Summary
        causes = determine_root_causes(r)
        f.write("  ┌── 🔍 ROOT CAUSE SUMMARY ────────────────────────────────────\n")
        if causes:
            for sev, desc in causes:
                icon = {"CRITICAL": "🔴", "HIGH": "🟠", "MEDIUM": "🟡"}.get(sev, "⚪")
                f.write(f"  │ {icon} [{sev}] {desc}\n")
        else:
            f.write("  │ No hardware/performance root cause identified in Orion\n")
            f.write("  │ Issue likely software/config/user-level\n")
        f.write("  └────────────────────────────────────────────────────────────\n\n")


def _write_recommendations(f, diagnosed):
    f.write("┌─────────────────────────────────────────────────────────────────┐\n")
    f.write("│  4. RECOMMENDATIONS                                           │\n")
    f.write("└─────────────────────────────────────────────────────────────────┘\n\n")

    needs_reboot = []
    critical_disk = []
    poor_wifi = []
    needs_patching = []
    cpu_overload = []

    for r in diagnosed:
        diag = r.get("orion", {}).get("diagnosis", {}) or {}
        extra = r.get("orion", {}).get("extra", {}) or {}
        detail = diag.get("device_detail", [])
        inc = r["incident"]
        device = r.get("orion", {}).get("matches", [{}])[0].get("computer_name", "")

        if detail:
            d = detail[0]
            reboot = str(d.get("reboot_required", ""))
            if reboot and reboot.lower() not in ("", "no", "false", "none"):
                needs_reboot.append((device, inc.get("u_department_id", "")))

            disk = str(d.get("disk_used_percent", ""))
            nums = re.findall(r'\d+', disk)
            if nums and int(nums[0]) >= 85:
                critical_disk.append((device, disk, inc.get("u_department_id", "")))

        wifi = extra.get("wifi", [])
        for w in wifi:
            sig = w.get("signal_strength")
            if sig and str(sig).lstrip("-").isdigit() and int(str(sig)) < -70:
                poor_wifi.append((device, sig, w.get("ssid", ""), inc.get("u_department_id", "")))
                break

        perf = diag.get("perf_issues", [])
        for p in perf:
            if "CPU" in p.get("performance_key", "") and p.get("health_status") == "Very Poor":
                cpu_overload.append((device, inc.get("u_department_id", "")))
                break

        hygiene = extra.get("hygiene", [])
        failed = [h for h in hygiene if str(h.get("check_result", "")).lower() in ("fail", "failed", "non-compliant")]
        if failed:
            needs_patching.append((device, len(failed), inc.get("u_department_id", "")))

    if needs_reboot:
        f.write(f"  🔄 DEVICES NEEDING REBOOT ({len(needs_reboot)}):\n")
        for device, store in needs_reboot[:15]:
            f.write(f"    {device} (store {store})\n")
        f.write("\n")

    if critical_disk:
        f.write(f"  💾 CRITICAL DISK USAGE ({len(critical_disk)}):\n")
        for device, usage, store in critical_disk[:15]:
            f.write(f"    {device}: {usage} (store {store})\n")
        f.write("\n")

    if poor_wifi:
        f.write(f"  📶 POOR WIFI SIGNAL ({len(poor_wifi)}):\n")
        for device, sig, ssid, store in poor_wifi[:15]:
            f.write(f"    {device}: {sig}dBm on {ssid} (store {store})\n")
        f.write("\n")

    if cpu_overload:
        f.write(f"  🔥 CPU OVERLOAD ({len(cpu_overload)}):\n")
        for device, store in cpu_overload[:15]:
            f.write(f"    {device} (store {store})\n")
        f.write("\n")

    if needs_patching:
        f.write(f"  🩹 NEEDS PATCHING ({len(needs_patching)}):\n")
        for device, count, store in needs_patching[:15]:
            f.write(f"    {device}: {count} failed checks (store {store})\n")
        f.write("\n")


# ─── CSV Summary ───────────────────────────────────────────────────────────────

def write_csv(results):
    """One row per incident with all key metrics for Excel analysis."""
    diagnosed = [r for r in results if r.get("orion", {}).get("diagnosis")]

    rows = []
    for r in diagnosed:
        inc = r["incident"]
        diag = r.get("orion", {}).get("diagnosis", {}) or {}
        extra = r.get("orion", {}).get("extra", {}) or {}
        detail = diag.get("device_detail", [])
        d = detail[0] if detail else {}
        causes = determine_root_causes(r)
        health = extra.get("overall_health", [])

        avg_health = ""
        if health:
            scores = [float(h["overall_score"]) for h in health if h.get("overall_score")]
            avg_health = f"{sum(scores)/len(scores):.0f}" if scores else ""

        rows.append({
            "incident_number": inc.get("number", ""),
            "state": inc.get("state", ""),
            "category": inc.get("category", ""),
            "ci_class": inc.get("u_ci_class_name", ""),
            "short_description": inc.get("short_description", "")[:200],
            "store": inc.get("u_department_id", ""),
            "city": inc.get("u_department_city", ""),
            "opened_at": inc.get("opened_at", ""),
            "computer_name": d.get("computer_name", ""),
            "os": d.get("operating_system", ""),
            "model": d.get("model", ""),
            "serial": d.get("serial_number", ""),
            "ram_gb": d.get("ram_gb", ""),
            "cpu": d.get("cpu", ""),
            "disk_used_pct": d.get("disk_used_percent", ""),
            "uptime_days": d.get("device_uptime_days", ""),
            "reboot_required": "Yes" if str(d.get("reboot_required", "")).lower() not in ("", "no", "false", "none") else "No",
            "avg_health_score": avg_health,
            "perf_issues_count": len(diag.get("perf_issues", [])),
            "crash_count": len(diag.get("crashes", [])),
            "event_count": len(diag.get("events", [])),
            "driver_error_count": len(extra.get("driver_errors", [])),
            "root_cause_count": len(causes),
            "top_severity": causes[0][0] if causes else "",
            "root_causes": " | ".join(f"[{s}] {d}" for s, d in causes[:3]),
        })

    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        if rows:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    print(f"  CSV: {CSV_FILE} ({len(rows)} rows)")


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()

    print("=" * 90)
    print("  SNOW ↔ Orion Deep Report Generator")
    print("=" * 90)

    # Load base results
    print(f"\n[1/4] Loading base results from {INPUT_FILE}...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    results = data.get("results", [])
    diagnosed = [r for r in results if r.get("orion", {}).get("diagnosis")]
    print(f"  Total results: {len(results)} | With diagnosis: {len(diagnosed)}")

    # Enrich with additional Orion data
    if not args.skip_enrich and diagnosed:
        print(f"\n[2/4] Enriching with additional Orion data (6 extra tables)...")
        client = bigquery.Client(project=QUERY_PROJECT)
        results = enrich_results(results, client, args.max)

        # Save enriched data
        with open(ENRICHED_JSON, "w", encoding="utf-8") as f:
            json.dump({"summary": data.get("summary", {}), "results": results,
                       "other_incidents": data.get("other_incidents", [])}, f, indent=2, default=str)
        print(f"  Saved: {ENRICHED_JSON}")
    else:
        print(f"\n[2/4] Skipping enrichment")

    # Generate report
    print(f"\n[3/4] Generating structured report...")
    write_report(data, results)

    # Generate CSV
    print(f"\n[4/4] Generating CSV summary...")
    write_csv(results)

    print("\nDone.")


if __name__ == "__main__":
    main()
