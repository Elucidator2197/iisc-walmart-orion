#!/usr/bin/env python3
"""
Bulk fetch SNOW incidents via the List API, then correlate with Orion BigQuery
to produce a detailed root-cause analysis report.

Uses the /incident/list endpoint with pagination to fetch all matching incidents
in a single pass, then checks each device against Orion telemetry.

Usage:
    python snow_orion_bulk_analysis.py --user svcxcall_automation --months 6
    python snow_orion_bulk_analysis.py --user d0c0f9r.s04743 --months 12
    python snow_orion_bulk_analysis.py --user svcxcall_automation --months 6 --skip-orion
"""

import json
import re
import sys
import argparse
from datetime import datetime, timedelta
from urllib.parse import urlencode

import requests
import urllib3
from google.cloud import bigquery

import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orion_config import QUERY_PROJECT, SOURCE_DATASET

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

OUTPUT_JSON = "data/snow_orion_analysis_results.json"
OUTPUT_REPORT = "outputs/snow/snow_orion_analysis_report.txt"

# ─── SNOW API Config ───────────────────────────────────────────────────────────

SNOW_LIST_URL = "https://sm.prod.us.walmart.net/api/wms/incident/list"
import os as _os
# Credentials are loaded from $ORION_SNOW_HEADERS (JSON) or the git-ignored .secrets/snow_headers.json.
_SECRET = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), ".secrets", "snow_headers.json")
SNOW_HEADERS = json.loads(_os.environ.get("ORION_SNOW_HEADERS") or open(_SECRET, encoding="utf-8").read())

DEVICE_CLASSES = {
    "Computer", "Self-Checkout", "POS Register", "Thin Client",
    "Handheld / PDA", "Tablet", "Server", "Linux Server",
    "ESX Server", "VMware Virtual Machine Instance",
}

LOOKBACK_DAYS = 7
LOOKAHEAD_DAYS = 3
PAGE_SIZE = 250


def parse_args():
    p = argparse.ArgumentParser(description="Bulk SNOW → Orion root cause analysis.")
    p.add_argument("--user", default="",
                   help="SNOW user_name to filter by (omit for ALL incidents)")
    p.add_argument("--user-field", default="caller_id.user_name",
                   choices=["caller_id.user_name", "u_customer.user_name", "u_on_behalf_of.user_name"],
                   help="Which SNOW field to filter by (default: caller_id.user_name)")
    p.add_argument("--days", type=int, default=7, help="How many days back to search (default: 7)")
    p.add_argument("--states", default="all",
                   choices=["all", "open", "closed"],
                   help="Incident states to include (default: all)")
    p.add_argument("--skip-orion", action="store_true", help="Skip Orion lookup, only fetch SNOW data")
    p.add_argument("--max-incidents", type=int, default=0, help="Max incidents to process (0=all)")
    p.add_argument("--max-pages", type=int, default=20, help="Max pages to fetch from SNOW (default: 20 = 5000 incidents)")
    p.add_argument("--resume", action="store_true",
                   help="Resume from snow_incidents_raw.json instead of re-fetching")
    return p.parse_args()


# ─── SNOW List API ─────────────────────────────────────────────────────────────

def fetch_all_incidents(user_field, user_name, days, states, max_pages=20):
    """Fetch matching incidents using pagination, saving after each page."""
    # Build filter
    parts = []
    if user_name:
        parts.append(f"{user_field}={user_name}")

    if states == "open":
        parts.append("active=true")
    elif states == "closed":
        parts.append("active=false")
    # "all" — no state filter, get everything

    parts.append("ORDERBYDESCsys_created_on")
    base_filter = "^".join(parts)

    # date_filter uses days
    date_filter = f"Last {days} days"

    all_incidents = []
    offset = 0
    total = None
    save_file = "data/snow_incidents_raw.json"

    scope = f"{user_field}={user_name}" if user_name else "ALL incidents"
    print(f"  Scope: {scope}")
    print(f"  Date: last {days} days | States: {states}")
    print(f"  Saving incrementally to: {save_file}")
    print(f"  Fetching page 1...", end="", flush=True)

    while True:
        params = {
            "filter": base_filter,
            "date_filter": date_filter,
            "offset": str(offset),
            "limit": str(PAGE_SIZE),
        }
        resp = requests.get(SNOW_LIST_URL, params=params, headers=SNOW_HEADERS,
                           timeout=60, verify=False)
        if resp.status_code != 200:
            print(f"\n  ERROR: HTTP {resp.status_code}: {resp.text[:200]}")
            break

        data = resp.json()
        if "error" in data:
            print(f"\n  ERROR: {data['error']}")
            break

        result = data.get("result", {})
        incidents = result.get("incidents", [])
        all_incidents.extend(incidents)

        nxt = result.get("next", [{}])[0]
        if total is None:
            total = int(nxt.get("totalRowCount", 0))
            print(f" total: {total}")

        # Save after every page so data is never lost
        with open(save_file, "w", encoding="utf-8") as f:
            json.dump({"total_available": total, "fetched": len(all_incidents),
                       "incidents": all_incidents}, f, default=str)

        offset += PAGE_SIZE
        if offset >= total:
            break
        if (offset // PAGE_SIZE) >= max_pages:
            print(f"\n  Reached max pages ({max_pages}). Stopping at {len(all_incidents)} incidents.")
            break
        page = offset // PAGE_SIZE + 1
        print(f"  Fetching page {page} (offset {offset})...", end="", flush=True)
        print(f" got {len(incidents)}")

    print(f"  Total fetched: {len(all_incidents)} incidents")
    print(f"  Saved to: {save_file}")
    return all_incidents


# ─── Device Name Extraction ────────────────────────────────────────────────────

def extract_hostnames_from_text(text):
    """Extract potential hostnames from incident description text."""
    if not text:
        return []
    fqdns = re.findall(r'[a-zA-Z0-9][-a-zA-Z0-9]*\.(?:s\d+\.)?(?:us\.)?wal-mart\.com', text, re.IGNORECASE)
    device_names = re.findall(r'\b((?:DVRPC|RXPC|MPC|RXCO|LEUS|WEUS|DC\d{4}|KEPMPE|SMPT)\w+)\b', text, re.IGNORECASE)
    vm_names = re.findall(r'\b(us\d{4,5}-[a-z0-9]+-[a-z0-9]+)\b', text, re.IGNORECASE)
    all_found = []
    for h in fqdns:
        hostname = h.split(".")[0]
        if len(hostname) >= 4:
            all_found.append(hostname)
    all_found.extend(device_names)
    all_found.extend(vm_names)
    return list(set(all_found))


def get_device_name(incident):
    """Determine the best device name to look up in Orion."""
    cmdb_ci = incident.get("cmdb_ci", "").strip()
    ci_class = incident.get("u_ci_class_name", "")

    if cmdb_ci and ci_class in DEVICE_CLASSES:
        if not ("." in cmdb_ci and cmdb_ci.split(".")[0].isdigit()):
            return cmdb_ci, "cmdb_ci"

    # Try parsing from description
    desc = f"{incident.get('description', '')} {incident.get('short_description', '')}"
    hostnames = extract_hostnames_from_text(desc)
    if hostnames:
        return hostnames[0], "description_parse"

    return None, None


def extract_store_number(dept_id):
    """Extract numeric store number from u_department_id like '4743.US'."""
    if not dept_id:
        return None
    match = re.match(r'(\d+)\.', dept_id)
    return match.group(1) if match else None


# ─── Orion Lookups ─────────────────────────────────────────────────────────────

def orion_lookup_hostname(client, hostname):
    """Find device by hostname in Orion."""
    query = f"""
    SELECT computer_name, MIN(load_date) as first_seen, MAX(load_date) as last_seen,
           COUNT(*) as day_count, ANY_VALUE(serial_number) as serial_number,
           ANY_VALUE(model) as model, ANY_VALUE(operating_system) as os
    FROM `{SOURCE_DATASET}.device_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@hostname)
       OR LOWER(computer_name) = LOWER(CONCAT(@hostname, '.US.Wal-Mart.com'))
    GROUP BY computer_name
    LIMIT 3
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("hostname", "STRING", hostname)]
    )
    rows = list(client.query(query, job_config=job_config).result())
    return [dict(r) for r in rows] if rows else []


def orion_lookup_serial(client, serial_number):
    """Find device by serial number in Orion."""
    if not serial_number or len(serial_number) < 3:
        return []
    query = f"""
    SELECT computer_name, MIN(load_date) as first_seen, MAX(load_date) as last_seen,
           COUNT(*) as day_count, ANY_VALUE(serial_number) as serial_number,
           ANY_VALUE(model) as model, ANY_VALUE(operating_system) as os
    FROM `{SOURCE_DATASET}.device_daily_detail`
    WHERE serial_number = @serial
    GROUP BY computer_name
    LIMIT 5
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("serial", "STRING", serial_number)]
    )
    rows = list(client.query(query, job_config=job_config).result())
    return [dict(r) for r in rows] if rows else []


def orion_lookup_store(client, store_number):
    """Find all Orion devices at a store."""
    if not store_number:
        return []
    padded = store_number.zfill(4)
    pattern = f"(?i)({padded}|s0?{store_number})"
    query = f"""
    SELECT computer_name, MIN(load_date) as first_seen, MAX(load_date) as last_seen,
           COUNT(*) as day_count, ANY_VALUE(model) as model
    FROM `{SOURCE_DATASET}.device_daily_detail`
    WHERE REGEXP_CONTAINS(computer_name, @store_pattern)
    GROUP BY computer_name
    ORDER BY day_count DESC
    LIMIT 20
    """
    job_config = bigquery.QueryJobConfig(
        query_parameters=[bigquery.ScalarQueryParameter("store_pattern", "STRING", pattern)]
    )
    rows = list(client.query(query, job_config=job_config).result())
    return [dict(r) for r in rows] if rows else []


def orion_full_diagnosis(client, computer_name, opened_at_str):
    """Get comprehensive device health around the incident time."""
    try:
        opened = datetime.strptime(opened_at_str[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, IndexError, TypeError):
        return None

    start_date = (opened - timedelta(days=LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    end_date = (opened + timedelta(days=LOOKAHEAD_DAYS)).strftime("%Y-%m-%d")

    params = [
        bigquery.ScalarQueryParameter("device_name", "STRING", computer_name),
        bigquery.ScalarQueryParameter("start_date", "STRING", start_date),
        bigquery.ScalarQueryParameter("end_date", "STRING", end_date),
    ]
    job_config = bigquery.QueryJobConfig(query_parameters=params)
    diagnosis = {"window": f"{start_date} to {end_date}"}

    # Device detail
    q1 = f"""
    SELECT computer_name, load_date, operating_system, os_version,
           device_uptime_days, disk_used_percent, disk_free_space_gb,
           disk_total_space_gb, ram_gb, cpu, model, serial_number,
           reboot_required, device_last_reboot_ts, device_last_online_ts
    FROM `{SOURCE_DATASET}.device_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date DESC
    LIMIT 10
    """
    try:
        rows = list(client.query(q1, job_config=job_config).result())
        diagnosis["device_detail"] = [dict(r) for r in rows]
    except Exception as e:
        diagnosis["device_detail_error"] = str(e)[:100]

    # Performance scores
    q2 = f"""
    SELECT load_date, performance_key, performance_value, health_status
    FROM `{SOURCE_DATASET}.device_performance_category_daily_detail`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
      AND performance_key LIKE '%Score%'
    ORDER BY load_date, performance_key
    """
    try:
        rows = list(client.query(q2, job_config=job_config).result())
        all_perf = [dict(r) for r in rows]
        diagnosis["perf_issues"] = [p for p in all_perf if p.get("health_status") in ("Poor", "Very Poor")]
    except Exception:
        diagnosis["perf_issues"] = []

    # Events
    q3 = f"""
    SELECT load_date, event_category, event_match_count
    FROM `{SOURCE_DATASET}.device_performance_event_daily_summary`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    """
    try:
        rows = list(client.query(q3, job_config=job_config).result())
        diagnosis["events"] = [dict(r) for r in rows]
    except Exception:
        diagnosis["events"] = []

    # Crashes
    q4 = f"""
    SELECT load_date, application_name, crash_count
    FROM `{SOURCE_DATASET}.application_crash_daily_log`
    WHERE LOWER(computer_name) = LOWER(@device_name)
      AND load_date BETWEEN @start_date AND @end_date
    ORDER BY load_date
    LIMIT 20
    """
    try:
        rows = list(client.query(q4, job_config=job_config).result())
        diagnosis["crashes"] = [dict(r) for r in rows]
    except Exception:
        diagnosis["crashes"] = []

    return diagnosis


# ─── Main ──────────────────────────────────────────────────────────────────────

def main():
    args = parse_args()

    print("=" * 90)
    print("  SNOW Incident Bulk Fetch → Orion Root Cause Analysis")
    print("=" * 90)

    # Step 1: Fetch incidents from SNOW list API
    # Step 1: Get incidents
    if args.resume:
        print(f"\n[1/3] Resuming from data/snow_incidents_raw.json...")
        with open("data/snow_incidents_raw.json", "r", encoding="utf-8") as f:
            saved = json.load(f)
        incidents = saved["incidents"]
        print(f"  Loaded {len(incidents)} incidents (of {saved.get('total_available', '?')} available)")
    else:
        print(f"\n[1/3] Fetching incidents from SNOW...")
        incidents = fetch_all_incidents(args.user_field, args.user, args.days, args.states, args.max_pages)

    if not incidents:
        print("  No incidents found. Try different --user or --days.")
        return

    if args.max_incidents:
        incidents = incidents[:args.max_incidents]
        print(f"  Limited to {args.max_incidents} incidents")

    # Categorize
    device_incidents = []
    other_incidents = []
    for inc in incidents:
        ci_class = inc.get("u_ci_class_name", "")
        cmdb_ci = inc.get("cmdb_ci", "")
        if ci_class in DEVICE_CLASSES or cmdb_ci:
            device_incidents.append(inc)
        else:
            other_incidents.append(inc)

    print(f"\n  Device-class incidents: {len(device_incidents)}")
    print(f"  Other incidents (apps/non-device): {len(other_incidents)}")

    # Step 2: Orion correlation
    results = []
    if not args.skip_orion and device_incidents:
        print(f"\n[2/3] Correlating {len(device_incidents)} device incidents with Orion...")
        client = bigquery.Client(project=QUERY_PROJECT)

        for i, inc in enumerate(device_incidents):
            if i > 0 and i % 10 == 0:
                print(f"  Progress: {i}/{len(device_incidents)}")

            number = inc.get("number", "")
            cmdb_ci = inc.get("cmdb_ci", "").strip()
            serial = inc.get("u_serial_number", "").strip()
            dept = inc.get("u_department_id", "").strip()
            opened_at = inc.get("opened_at") or inc.get("sys_created_on", "")

            device_name, strategy = get_device_name(inc)
            orion = {"found": False, "strategy": None}

            # Strategy 1: Direct hostname
            if device_name and strategy == "cmdb_ci":
                matches = orion_lookup_hostname(client, device_name)
                if matches:
                    orion = {"found": True, "strategy": "hostname", "matches": matches}

            # Strategy 2: Serial number
            if not orion["found"] and serial:
                matches = orion_lookup_serial(client, serial)
                if matches:
                    orion = {"found": True, "strategy": "serial_number", "matches": matches}

            # Strategy 3: Hostname from description
            if not orion["found"] and device_name and strategy == "description_parse":
                matches = orion_lookup_hostname(client, device_name)
                if matches:
                    orion = {"found": True, "strategy": "description_parse", "matches": matches}

            # Strategy 4: Store number
            if not orion["found"] and dept:
                store = extract_store_number(dept)
                if store:
                    matches = orion_lookup_store(client, store)
                    if matches:
                        orion = {"found": True, "strategy": "store_number",
                                "device_count": len(matches), "matches": matches[:5]}

            # Full diagnosis for direct matches
            if orion["found"] and orion["strategy"] != "store_number" and orion.get("matches"):
                best = orion["matches"][0]
                diagnosis = orion_full_diagnosis(client, best["computer_name"], opened_at)
                orion["diagnosis"] = diagnosis

            results.append({
                "incident": inc,
                "device_name": device_name,
                "strategy": strategy,
                "orion": orion,
            })
    elif args.skip_orion:
        print(f"\n[2/3] Skipping Orion (--skip-orion)")
        for inc in device_incidents:
            device_name, strategy = get_device_name(inc)
            results.append({"incident": inc, "device_name": device_name,
                           "strategy": strategy, "orion": {"found": False}})
    else:
        print(f"\n[2/3] No device incidents to correlate.")

    # Step 3: Generate report
    print(f"\n[3/3] Generating report...")

    # Save JSON
    output_data = {
        "query": {"user": args.user or "ALL", "user_field": args.user_field,
                  "days": args.days, "states": args.states},
        "summary": {
            "total_fetched": len(incidents),
            "device_incidents": len(device_incidents),
            "other_incidents": len(other_incidents),
            "orion_matched": sum(1 for r in results if r["orion"]["found"]),
        },
        "results": results,
        "other_incidents": other_incidents,
    }
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, default=str)

    # Generate readable report
    write_report(output_data, results, other_incidents)

    print(f"\n  JSON: {OUTPUT_JSON}")
    print(f"  Report: {OUTPUT_REPORT}")
    print("  Done.")


def write_report(output_data, results, other_incidents):
    """Generate the detailed analysis report."""
    with open(OUTPUT_REPORT, "w", encoding="utf-8") as f:
        q = output_data["query"]
        s = output_data["summary"]

        f.write("=" * 90 + "\n")
        f.write("  SNOW → Orion Root Cause Analysis Report\n")
        f.write(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"  Query: {q.get('user_field','')+'='+q['user'] if q['user'] != 'ALL' else 'ALL incidents'}"
                f", last {q['days']} days, states={q['states']}\n")
        f.write("=" * 90 + "\n\n")

        f.write(f"  Total incidents fetched: {s['total_fetched']}\n")
        f.write(f"  Device-class incidents: {s['device_incidents']}\n")
        f.write(f"  Other (apps/non-device): {s['other_incidents']}\n")
        f.write(f"  Matched to Orion: {s['orion_matched']}\n\n")

        # ── Detailed analysis for each device incident ──
        matched = [r for r in results if r["orion"]["found"] and r["orion"]["strategy"] != "store_number"]
        if matched:
            f.write("━" * 90 + "\n")
            f.write(f"  DETAILED ROOT CAUSE ANALYSIS ({len(matched)} incidents with Orion data)\n")
            f.write("━" * 90 + "\n")

            for r in matched:
                _write_incident_analysis(f, r)

        # ── Store-level matches ──
        store_matched = [r for r in results if r["orion"].get("strategy") == "store_number"]
        if store_matched:
            f.write("\n" + "━" * 90 + "\n")
            f.write(f"  STORE-LEVEL MATCHES ({len(store_matched)} incidents)\n")
            f.write("━" * 90 + "\n\n")
            for r in store_matched:
                inc = r["incident"]
                f.write(f"  {inc['number']} | Store: {inc.get('u_department_id','')} "
                        f"| {inc.get('u_ci_class_name','')}\n")
                f.write(f"    WHY: {inc.get('short_description','')[:120]}\n")
                f.write(f"    Orion devices at store: {r['orion'].get('device_count', 0)}\n")
                for m in r["orion"].get("matches", [])[:3]:
                    f.write(f"      {m['computer_name']} ({m.get('model','')})\n")
                f.write("\n")

        # ── No match ──
        no_match = [r for r in results if not r["orion"]["found"]]
        if no_match:
            f.write("\n" + "━" * 90 + "\n")
            f.write(f"  NO ORION MATCH ({len(no_match)} device incidents)\n")
            f.write("━" * 90 + "\n\n")
            for r in no_match[:20]:
                inc = r["incident"]
                f.write(f"  {inc['number']} | {inc.get('u_ci_class_name','')} "
                        f"| cmdb_ci={inc.get('cmdb_ci','')}\n")
                f.write(f"    {inc.get('short_description','')[:120]}\n\n")

        # ── Other (non-device) incidents summary ──
        if other_incidents:
            f.write("\n" + "━" * 90 + "\n")
            f.write(f"  NON-DEVICE INCIDENTS ({len(other_incidents)} total, showing first 20)\n")
            f.write("━" * 90 + "\n\n")
            for inc in other_incidents[:20]:
                f.write(f"  {inc['number']} | {inc.get('u_ci_class_name','')} "
                        f"| {inc.get('category','')}\n")
                f.write(f"    {inc.get('short_description','')[:120]}\n\n")


def _write_incident_analysis(f, r):
    """Write full root-cause analysis for one incident."""
    inc = r["incident"]
    orion = r["orion"]
    matches = orion.get("matches", [])
    best = matches[0] if matches else {}
    diagnosis = orion.get("diagnosis", {}) or {}

    f.write(f"\n{'─' * 90}\n")
    f.write(f"  INCIDENT: {inc['number']}\n")
    f.write(f"  DEVICE:   {best.get('computer_name', r.get('device_name', '?'))}")
    if orion["strategy"] != "hostname":
        f.write(f"  (via {orion['strategy']})")
    f.write(f"\n{'─' * 90}\n\n")

    # WHY was the incident raised?
    f.write("  📋 WHY INCIDENT WAS RAISED:\n")
    f.write(f"     {inc.get('short_description', '')[:200]}\n")
    desc = inc.get("description", "")
    if desc and desc != inc.get("short_description", ""):
        f.write(f"     Detail: {desc[:400]}\n")
    f.write(f"     Category: {inc.get('category', '')} / {inc.get('subcategory', '')}\n")
    f.write(f"     Store: {inc.get('u_department_id', '')} ({inc.get('u_department_city', '')}, "
            f"{inc.get('u_department_state', '')})\n")
    f.write(f"     Opened: {inc.get('opened_at', inc.get('sys_created_on', ''))}"
            f" | State: {inc.get('state', '')}\n")
    close = inc.get("close_notes", "")
    if close:
        f.write(f"     Resolution: {close[:250]}\n")
    f.write("\n")

    # DEVICE STATE from Orion
    f.write("  🖥️  DEVICE STATE (from Orion telemetry):\n")
    detail = diagnosis.get("device_detail", [])
    if detail:
        latest = detail[0]
        f.write(f"     Computer: {latest.get('computer_name')}\n")
        f.write(f"     OS: {latest.get('operating_system')} {latest.get('os_version', '')}\n")
        f.write(f"     Model: {latest.get('model')} | Serial: {latest.get('serial_number')}\n")
        f.write(f"     RAM: {latest.get('ram_gb')}GB | CPU: {latest.get('cpu')}\n")
        f.write(f"     Disk: {latest.get('disk_used_percent')} used"
                f" ({latest.get('disk_free_space_gb')} free / {latest.get('disk_total_space_gb')} total)\n")
        f.write(f"     Uptime: {latest.get('device_uptime_days')} days\n")
        f.write(f"     Reboot required: {latest.get('reboot_required')}\n")
        f.write(f"     Last reboot: {latest.get('device_last_reboot_ts')}\n")
        f.write(f"     Last online: {latest.get('device_last_online_ts')}\n")
    else:
        f.write(f"     Orion: {best.get('computer_name','')} | "
                f"first_seen={best.get('first_seen')} last_seen={best.get('last_seen')}\n")
        f.write(f"     Model: {best.get('model')} | OS: {best.get('os')}\n")
    f.write("\n")

    # PERFORMANCE ISSUES
    perf_issues = diagnosis.get("perf_issues", [])
    if perf_issues:
        f.write("  ⚠️  PERFORMANCE PROBLEMS (Poor/Very Poor):\n")
        by_date = {}
        for p in perf_issues:
            d = str(p.get("load_date", ""))[:10]
            if d not in by_date:
                by_date[d] = []
            by_date[d].append(f"{p['performance_key']}={p.get('performance_value')}({p['health_status']})")
        for date, items in sorted(by_date.items()):
            f.write(f"     {date}: {', '.join(items)}\n")
        f.write("\n")

    # EVENTS
    events = diagnosis.get("events", [])
    if events:
        f.write("  🔔 PERFORMANCE EVENTS:\n")
        for ev in events[:15]:
            f.write(f"     {str(ev.get('load_date',''))[:10]}: "
                    f"{ev.get('event_category')} (count: {ev.get('event_match_count')})\n")
        f.write("\n")

    # CRASHES
    crashes = diagnosis.get("crashes", [])
    if crashes:
        f.write("  💥 APPLICATION CRASHES:\n")
        for cr in crashes[:10]:
            f.write(f"     {str(cr.get('load_date',''))[:10]}: "
                    f"{cr.get('application_name')} (x{cr.get('crash_count')})\n")
        f.write("\n")

    # ROOT CAUSE
    f.write("  🔍 ROOT CAUSE ANALYSIS:\n")
    causes = _determine_root_causes(detail, perf_issues, crashes)
    if causes:
        for c in causes:
            f.write(f"     → {c}\n")
    else:
        f.write("     → No obvious hardware/performance issue in Orion\n")
        f.write("       (May be software/config/network level)\n")
    f.write("\n")


def _determine_root_causes(detail, perf_issues, crashes):
    """Correlate Orion data to identify probable root causes."""
    causes = []
    if detail:
        latest = detail[0]
        disk_pct = str(latest.get("disk_used_percent", ""))
        # Check for high disk usage (90%+)
        if any(c.isdigit() for c in disk_pct):
            nums = re.findall(r'\d+', disk_pct)
            if nums and int(nums[0]) >= 90:
                causes.append(f"DISK NEARLY FULL ({disk_pct}) — app failures likely")

        uptime = latest.get("device_uptime_days")
        if uptime:
            nums = re.findall(r'\d+', str(uptime))
            if nums and int(nums[0]) > 30:
                causes.append(f"EXCESSIVE UPTIME ({uptime} days) — patches not applied")

        reboot = str(latest.get("reboot_required", ""))
        if reboot and reboot.lower() not in ("", "no", "false", "none"):
            causes.append("REBOOT PENDING — system stability degraded")

        last_online = latest.get("device_last_online_ts")
        opened = detail[0].get("load_date")
        if last_online and opened:
            # If device was offline before the incident
            causes.append(f"Last seen online: {last_online}")

    if perf_issues:
        categories = set()
        for p in perf_issues:
            key = p.get("performance_key", "")
            if "Disk" in key:
                categories.add("DISK CAPACITY DEGRADED")
            elif "Boot" in key:
                categories.add("SLOW BOOT TIME")
            elif "Crash" in key:
                categories.add("APPLICATION INSTABILITY (crash score poor)")
            elif "Memory" in key or "RAM" in key:
                categories.add("MEMORY PRESSURE")
            elif "CPU" in key:
                categories.add("CPU OVERLOAD")
            elif "Network" in key:
                categories.add("NETWORK PERFORMANCE ISSUES")
        causes.extend(sorted(categories))

    if crashes:
        apps = set(cr.get("application_name", "") for cr in crashes[:5] if cr.get("application_name"))
        if apps:
            causes.append(f"CRASHING APPLICATIONS: {', '.join(list(apps)[:3])}")

    return causes


if __name__ == "__main__":
    main()
