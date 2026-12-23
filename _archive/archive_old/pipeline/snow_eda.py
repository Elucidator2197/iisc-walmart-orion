#!/usr/bin/env python3
"""
Comprehensive EDA on 212K SNOW incidents (7 days, open + closed).
Reads snow_incidents_raw.json and produces snow_eda_report.txt with stats,
distributions, patterns, and correlations.
"""

import json
import os
from collections import Counter, defaultdict
from datetime import datetime

INPUT = "data/snow_incidents_raw.json"
OUTPUT = "outputs/snow/snow_eda_report.txt"


def load_data():
    with open(INPUT, "r", encoding="utf-8") as f:
        d = json.load(f)
    return d["incidents"]


def write_section(f, title):
    f.write(f"\n{'═' * 90}\n  {title}\n{'═' * 90}\n\n")


def main():
    print("Loading data...")
    incidents = load_data()
    print(f"Loaded {len(incidents):,} incidents")

    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("╔" + "═" * 88 + "╗\n")
        f.write("║  SNOW Incident Data — Comprehensive EDA" + " " * 48 + "║\n")
        f.write(f"║  Source: {len(incidents):,} incidents (7 days, open + closed)" + " " * 35 + "║\n")
        f.write(f"║  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}" + " " * 56 + "║\n")
        f.write("╚" + "═" * 88 + "╝\n")

        # ─── 1. OVERVIEW ──────────────────────────────────────────────────────
        write_section(f, "1. OVERVIEW")

        states = Counter(i.get("state", "") for i in incidents)
        f.write("  Incident States:\n")
        for state, cnt in states.most_common():
            pct = cnt / len(incidents) * 100
            bar = "█" * int(pct / 2)
            f.write(f"    {state:20s}: {cnt:>8,} ({pct:5.1f}%) {bar}\n")

        f.write(f"\n  Total: {len(incidents):,}\n")

        # Active vs inactive
        active = sum(1 for i in incidents if i.get("state", "") not in ("Closed", "Canceled", "Resolved"))
        closed = len(incidents) - active
        f.write(f"  Active (open/assigned/etc): {active:,}\n")
        f.write(f"  Closed/Resolved/Canceled: {closed:,}\n")

        # ─── 2. CI CLASS DISTRIBUTION ─────────────────────────────────────────
        write_section(f, "2. CI CLASS DISTRIBUTION")

        classes = Counter(i.get("u_ci_class_name", "") or "(empty)" for i in incidents)
        f.write(f"  Unique CI classes: {len(classes)}\n\n")
        f.write(f"  {'CI Class':<45s} {'Count':>8s} {'%':>6s}\n")
        f.write(f"  {'─' * 45} {'─' * 8} {'─' * 6}\n")
        for cls, cnt in classes.most_common(30):
            pct = cnt / len(incidents) * 100
            f.write(f"  {cls:<45s} {cnt:>8,} {pct:>5.1f}%\n")

        # ─── 3. CATEGORY DISTRIBUTION ─────────────────────────────────────────
        write_section(f, "3. INCIDENT CATEGORY DISTRIBUTION")

        categories = Counter(i.get("category", "") or "(empty)" for i in incidents)
        f.write(f"  {'Category':<40s} {'Count':>8s} {'%':>6s}\n")
        f.write(f"  {'─' * 40} {'─' * 8} {'─' * 6}\n")
        for cat, cnt in categories.most_common(20):
            pct = cnt / len(incidents) * 100
            f.write(f"  {cat:<40s} {cnt:>8,} {pct:>5.1f}%\n")

        # Subcategories
        f.write("\n  Top Subcategories:\n")
        subcats = Counter(f"{i.get('category','')}/{i.get('subcategory','')}" for i in incidents)
        for sub, cnt in subcats.most_common(20):
            f.write(f"    {sub:<55s} {cnt:>7,}\n")

        # ─── 4. PRIORITY & IMPACT ────────────────────────────────────────────
        write_section(f, "4. PRIORITY & IMPACT DISTRIBUTION")

        priorities = Counter(i.get("priority", "") or "(empty)" for i in incidents)
        f.write("  Priority:\n")
        for p, cnt in sorted(priorities.items()):
            pct = cnt / len(incidents) * 100
            bar = "█" * int(pct / 2)
            f.write(f"    {p:<20s}: {cnt:>8,} ({pct:5.1f}%) {bar}\n")

        f.write("\n  Impact:\n")
        impacts = Counter(i.get("impact", "") or "(empty)" for i in incidents)
        for imp, cnt in sorted(impacts.items()):
            pct = cnt / len(incidents) * 100
            f.write(f"    {imp:<20s}: {cnt:>8,} ({pct:5.1f}%)\n")

        f.write("\n  Urgency:\n")
        urgency = Counter(i.get("urgency", "") or "(empty)" for i in incidents)
        for u, cnt in sorted(urgency.items()):
            pct = cnt / len(incidents) * 100
            f.write(f"    {u:<20s}: {cnt:>8,} ({pct:5.1f}%)\n")

        # ─── 5. TEMPORAL PATTERNS ────────────────────────────────────────────
        write_section(f, "5. TEMPORAL PATTERNS")

        # By day
        by_day = Counter()
        by_hour = Counter()
        for i in incidents:
            opened = i.get("opened_at") or i.get("sys_created_on", "")
            if opened and len(opened) >= 10:
                by_day[opened[:10]] += 1
            if opened and len(opened) >= 13:
                try:
                    by_hour[int(opened[11:13])] += 1
                except ValueError:
                    pass

        f.write("  Incidents by Day:\n")
        for day, cnt in sorted(by_day.items()):
            bar = "█" * (cnt // 500)
            f.write(f"    {day}: {cnt:>6,} {bar}\n")

        f.write("\n  Incidents by Hour (UTC):\n")
        for hr in range(24):
            cnt = by_hour.get(hr, 0)
            bar = "█" * (cnt // 200)
            f.write(f"    {hr:02d}:00  {cnt:>6,} {bar}\n")

        # ─── 6. STORE/DEPARTMENT ANALYSIS ─────────────────────────────────────
        write_section(f, "6. STORE/DEPARTMENT ANALYSIS")

        depts = Counter(i.get("u_department_id", "") or "(empty)" for i in incidents)
        f.write(f"  Unique stores/departments: {len(depts):,}\n\n")
        f.write("  Top 30 Stores by Incident Count:\n")
        f.write(f"    {'Store':<15s} {'City':<20s} {'State':<6s} {'Count':>7s}\n")
        f.write(f"    {'─' * 15} {'─' * 20} {'─' * 6} {'─' * 7}\n")

        # Build store → city/state map
        store_info = {}
        for i in incidents:
            dept = i.get("u_department_id", "")
            if dept and dept not in store_info:
                store_info[dept] = (i.get("u_department_city", ""), i.get("u_department_state", ""))

        for dept, cnt in depts.most_common(30):
            city, state = store_info.get(dept, ("", ""))
            f.write(f"    {dept:<15s} {city:<20s} {state:<6s} {cnt:>7,}\n")

        # By state
        f.write("\n  Top States:\n")
        states_geo = Counter(i.get("u_department_state", "") or "(empty)" for i in incidents)
        for st, cnt in states_geo.most_common(15):
            f.write(f"    {st:<6s}: {cnt:>8,}\n")

        # ─── 7. ASSIGNMENT GROUP ANALYSIS ─────────────────────────────────────
        write_section(f, "7. ASSIGNMENT GROUP ANALYSIS")

        groups = Counter(i.get("assignment_group", "") or "(empty)" for i in incidents)
        f.write(f"  Unique assignment groups: {len(groups):,}\n\n")
        f.write("  Top 20 Assignment Groups:\n")
        for grp, cnt in groups.most_common(20):
            f.write(f"    {cnt:>7,}  {grp[:70]}\n")

        # ─── 8. CMDB CI ANALYSIS ─────────────────────────────────────────────
        write_section(f, "8. CMDB CI (Configuration Item) ANALYSIS")

        has_ci = sum(1 for i in incidents if i.get("cmdb_ci", "").strip())
        no_ci = len(incidents) - has_ci
        f.write(f"  With cmdb_ci filled: {has_ci:,} ({has_ci/len(incidents)*100:.1f}%)\n")
        f.write(f"  Without cmdb_ci:     {no_ci:,} ({no_ci/len(incidents)*100:.1f}%)\n\n")

        # Top CIs
        cis = Counter(i.get("cmdb_ci", "") for i in incidents if i.get("cmdb_ci", "").strip())
        f.write("  Top 20 Configuration Items (most incidents):\n")
        for ci, cnt in cis.most_common(20):
            ci_class = ""
            for i in incidents:
                if i.get("cmdb_ci") == ci:
                    ci_class = i.get("u_ci_class_name", "")
                    break
            f.write(f"    {cnt:>5,}  {ci:<40s} ({ci_class})\n")

        # CI class with filled cmdb_ci
        f.write("\n  CI Classes with cmdb_ci filled:\n")
        ci_by_class = defaultdict(int)
        ci_total_by_class = defaultdict(int)
        for i in incidents:
            cls = i.get("u_ci_class_name", "") or "(empty)"
            ci_total_by_class[cls] += 1
            if i.get("cmdb_ci", "").strip():
                ci_by_class[cls] += 1
        for cls in sorted(ci_by_class, key=ci_by_class.get, reverse=True)[:15]:
            total = ci_total_by_class[cls]
            filled = ci_by_class[cls]
            f.write(f"    {cls:<40s} {filled:>6,}/{total:>6,} ({filled/total*100:.0f}%)\n")

        # ─── 9. RESOLUTION ANALYSIS ──────────────────────────────────────────
        write_section(f, "9. RESOLUTION ANALYSIS")

        close_codes = Counter(i.get("close_code", "") or "(none)" for i in incidents if i.get("close_code"))
        f.write("  Close Codes:\n")
        for code, cnt in close_codes.most_common(15):
            f.write(f"    {code:<40s} {cnt:>7,}\n")

        # Resolution time (for closed incidents with opened_at and closed_at)
        resolution_hours = []
        for i in incidents:
            opened = i.get("opened_at") or i.get("sys_created_on", "")
            closed = i.get("closed_at", "")
            if opened and closed and len(opened) >= 19 and len(closed) >= 19:
                try:
                    t_open = datetime.strptime(opened[:19], "%Y-%m-%d %H:%M:%S")
                    t_close = datetime.strptime(closed[:19], "%Y-%m-%d %H:%M:%S")
                    hours = (t_close - t_open).total_seconds() / 3600
                    if 0 < hours < 720:  # < 30 days
                        resolution_hours.append(hours)
                except ValueError:
                    pass

        if resolution_hours:
            resolution_hours.sort()
            n = len(resolution_hours)
            f.write(f"\n  Resolution Time (closed incidents): n={n:,}\n")
            f.write(f"    Median: {resolution_hours[n//2]:.1f} hours\n")
            f.write(f"    P25:    {resolution_hours[n//4]:.1f} hours\n")
            f.write(f"    P75:    {resolution_hours[3*n//4]:.1f} hours\n")
            f.write(f"    P90:    {resolution_hours[int(n*0.9)]:.1f} hours\n")
            f.write(f"    Mean:   {sum(resolution_hours)/n:.1f} hours\n")

            # Distribution
            f.write("\n  Resolution Time Distribution:\n")
            buckets = [(0, 1, "<1h"), (1, 4, "1-4h"), (4, 8, "4-8h"), (8, 24, "8-24h"),
                       (24, 48, "1-2 days"), (48, 72, "2-3 days"), (72, 168, "3-7 days"), (168, 720, ">7 days")]
            for lo, hi, label in buckets:
                cnt = sum(1 for h in resolution_hours if lo <= h < hi)
                pct = cnt / n * 100
                bar = "█" * int(pct / 2)
                f.write(f"    {label:<12s}: {cnt:>6,} ({pct:5.1f}%) {bar}\n")

        # ─── 10. AFFECTED APPLICATION ────────────────────────────────────────
        write_section(f, "10. AFFECTED APPLICATION")

        apps = Counter(i.get("affected_application", "") or "(empty)" for i in incidents)
        f.write("  Top 20 Affected Applications:\n")
        for app, cnt in apps.most_common(20):
            f.write(f"    {cnt:>7,}  {app[:60]}\n")

        # ─── 11. CONTACT TYPE ────────────────────────────────────────────────
        write_section(f, "11. CONTACT TYPE (How incidents are raised)")

        contact = Counter(i.get("contact_type", "") or "(empty)" for i in incidents)
        for ct, cnt in contact.most_common():
            pct = cnt / len(incidents) * 100
            f.write(f"    {ct:<25s}: {cnt:>8,} ({pct:5.1f}%)\n")

        # ─── 12. SERIAL NUMBER ANALYSIS ──────────────────────────────────────
        write_section(f, "12. SERIAL NUMBER & DEVICE DATA")

        has_serial = sum(1 for i in incidents if i.get("u_serial_number", "").strip())
        f.write(f"  With serial number: {has_serial:,} ({has_serial/len(incidents)*100:.1f}%)\n")
        f.write(f"  Without:            {len(incidents)-has_serial:,}\n\n")

        # Repeat offenders (same device, multiple incidents)
        device_incidents = defaultdict(list)
        for i in incidents:
            ci = i.get("cmdb_ci", "").strip()
            if ci:
                device_incidents[ci].append(i.get("number", ""))

        repeat_offenders = {ci: incs for ci, incs in device_incidents.items() if len(incs) > 1}
        f.write(f"  Repeat offender devices (>1 incident in 7 days): {len(repeat_offenders):,}\n\n")
        f.write("  Top 20 Devices by Incident Count:\n")
        for ci, incs in sorted(repeat_offenders.items(), key=lambda x: -len(x[1]))[:20]:
            f.write(f"    {len(incs):>3} incidents: {ci}\n")

        # ─── 13. KEYWORD ANALYSIS ────────────────────────────────────────────
        write_section(f, "13. INCIDENT DESCRIPTION KEYWORD ANALYSIS")

        keywords = ["offline", "slow", "crash", "freeze", "blue screen", "bsod",
                    "disk full", "disk", "memory", "network", "wifi", "boot",
                    "login", "password", "rdp", "printer", "monitor", "reboot",
                    "replace", "hardware", "software", "timeout", "error",
                    "connection", "vpn", "access", "locked"]

        keyword_counts = {}
        for kw in keywords:
            cnt = sum(1 for i in incidents
                     if kw in (i.get("short_description", "") + " " + i.get("description", "")).lower())
            keyword_counts[kw] = cnt

        f.write(f"  {'Keyword':<20s} {'Count':>8s} {'%':>6s}\n")
        f.write(f"  {'─' * 20} {'─' * 8} {'─' * 6}\n")
        for kw, cnt in sorted(keyword_counts.items(), key=lambda x: -x[1]):
            if cnt > 0:
                pct = cnt / len(incidents) * 100
                f.write(f"  {kw:<20s} {cnt:>8,} {pct:>5.1f}%\n")

        # ─── 14. CORRELATION: CI CLASS × CATEGORY ────────────────────────────
        write_section(f, "14. CROSS-TABULATION: CI CLASS × CATEGORY")

        top_classes = [c for c, _ in classes.most_common(8) if c != "(empty)"]
        top_cats = [c for c, _ in categories.most_common(8) if c != "(empty)"]

        # Header
        f.write(f"  {'':30s}")
        for cat in top_cats:
            f.write(f" {cat[:8]:>8s}")
        f.write("\n")
        f.write(f"  {'─' * 30}")
        for _ in top_cats:
            f.write(f" {'─' * 8}")
        f.write("\n")

        cross = defaultdict(Counter)
        for i in incidents:
            cls = i.get("u_ci_class_name", "") or "(empty)"
            cat = i.get("category", "") or "(empty)"
            cross[cls][cat] += 1

        for cls in top_classes:
            f.write(f"  {cls[:30]:<30s}")
            for cat in top_cats:
                cnt = cross[cls].get(cat, 0)
                f.write(f" {cnt:>8,}" if cnt else f" {'·':>8s}")
            f.write("\n")

        # ─── 15. SUMMARY STATS ───────────────────────────────────────────────
        write_section(f, "15. SUMMARY & KEY FINDINGS")

        f.write(f"  Total incidents (7 days): {len(incidents):,}\n")
        f.write(f"  Daily average: ~{len(incidents)//7:,}\n")
        f.write(f"  Unique stores: {len(depts):,}\n")
        f.write(f"  Unique CI classes: {len(classes)}\n")
        f.write(f"  Unique assignment groups: {len(groups):,}\n")
        f.write(f"  Repeat offender devices: {len(repeat_offenders):,}\n")
        if resolution_hours:
            f.write(f"  Median resolution time: {resolution_hours[len(resolution_hours)//2]:.1f} hours\n")
        f.write(f"\n  Key Findings:\n")
        f.write(f"    • {classes.most_common(1)[0][0]} is the dominant CI class ({classes.most_common(1)[0][1]:,} = {classes.most_common(1)[0][1]/len(incidents)*100:.0f}%)\n")
        f.write(f"    • {categories.most_common(1)[0][0]} is the top category ({categories.most_common(1)[0][1]:,})\n")
        f.write(f"    • {has_ci/len(incidents)*100:.0f}% of incidents have a CI name filled\n")
        f.write(f"    • {len(repeat_offenders):,} devices had multiple incidents in 7 days\n")
        top_repeat = sorted(repeat_offenders.items(), key=lambda x: -len(x[1]))
        if top_repeat:
            f.write(f"    • Worst device: {top_repeat[0][0]} with {len(top_repeat[0][1])} incidents\n")

        # ─── 16. INCIDENT CLASSIFICATION (HW vs SW vs AMBIGUOUS) ─────────────
        write_section(f, "16. INCIDENT CLASSIFICATION (Hardware vs Software vs Ambiguous)")

        HW_KW = {'offline', 'reboot', 'replace', 'hardware', 'nic', 'cable',
                 'swap', 'dead', 'broken', 'power', 'overheating', 'fan',
                 'disk full', 'blue screen', 'bsod', 'freeze', 'boot',
                 'unresponsive', 'not powering', 'whole unit', 'rma'}
        SW_KW = {'password', 'access', 'login', 'permission', 'account',
                 'license', 'update', 'install', 'configure', 'setting',
                 'enrollment', 'sspr', 'vpn', 'certificate', 'profile'}
        HW_RES_KW = {'reboot', 'replaced', 'swap', 'hardware', 'nic', 'cable',
                     'rma', 'whole unit', 'power cycle', 'reimag', 'rebuild'}
        SW_RES_KW = {'reset password', 'cleared cache', 'updated', 'configured',
                     'reinstall', 'permission', 'access grant', 'enrollment',
                     'guided user', 'resolved by caller'}
        HW_CLASSES = {'Computer', 'Server', 'Linux Server', 'ESX Server', 'Self-Checkout',
                      'POS Register', 'Printer', 'IP Switch', 'Wireless Access Point',
                      'VMware Virtual Machine Instance', 'Network Gear', 'UPS'}
        SW_CLASSES = {'Business Application', 'Software', 'Service',
                      'Application Environment (Discovered)'}

        classifications = Counter()
        ambiguous_examples = []
        ambiguous_signals = Counter()
        hw_kw_overall = Counter()
        sw_kw_overall = Counter()

        for inc in incidents:
            cat = inc.get("category", "")
            subcat = inc.get("subcategory", "") or ""
            ci_class = inc.get("u_ci_class_name", "")
            desc = (inc.get("short_description", "") + " " + inc.get("description", "")).lower()
            close = (inc.get("close_notes", "") or "").lower()
            assignment = (inc.get("assignment_group", "") or "").lower()

            hw_score, sw_score = 0, 0
            reasons = []

            if cat in ("Hardware", "End user equipment", "Cabling", "Network", "Server"):
                hw_score += 3; reasons.append(f"category={cat}")
            elif cat in ("Application", "Access", "VDI", "Data / Reporting", "Printing"):
                sw_score += 3; reasons.append(f"category={cat}")
            elif cat == "Monitoring":
                hw_score += 1; reasons.append("category=Monitoring")

            if ci_class in HW_CLASSES: hw_score += 2
            elif ci_class in SW_CLASSES: sw_score += 2

            hw_kw_found = [k for k in HW_KW if k in desc]
            sw_kw_found = [k for k in SW_KW if k in desc]
            hw_score += len(hw_kw_found)
            sw_score += len(sw_kw_found)
            for k in hw_kw_found: hw_kw_overall[k] += 1
            for k in sw_kw_found: sw_kw_overall[k] += 1
            if hw_kw_found: reasons.append(f"desc_hw:{hw_kw_found[:3]}")
            if sw_kw_found: reasons.append(f"desc_sw:{sw_kw_found[:3]}")

            hw_res = [k for k in HW_RES_KW if k in close]
            sw_res = [k for k in SW_RES_KW if k in close]
            hw_score += len(hw_res) * 2; sw_score += len(sw_res) * 2
            if hw_res: reasons.append(f"resolved_hw:{hw_res[:2]}")
            if sw_res: reasons.append(f"resolved_sw:{sw_res[:2]}")

            if any(t in assignment for t in ["hardware", "infrastructure", "ncr", "network"]):
                hw_score += 1
            if any(t in assignment for t in ["application", "identity", "access", "sailpoint"]):
                sw_score += 1

            if subcat in ("Maintenance", "Alert"): hw_score += 1
            elif subcat in ("Password / Account issue", "Error/Failure", "Data", "Access"): sw_score += 1

            if hw_score > sw_score + 2:
                label = "HARDWARE"
            elif sw_score > hw_score + 2:
                label = "SOFTWARE"
            elif hw_score > 0 and sw_score > 0:
                label = "AMBIGUOUS_SW_MAYBE_HW"
            elif hw_score > sw_score:
                label = "HARDWARE"
            else:
                label = "SOFTWARE"

            classifications[label] += 1
            if label == "AMBIGUOUS_SW_MAYBE_HW":
                for r in reasons: ambiguous_signals[r.split(":")[0]] += 1
                if len(ambiguous_examples) < 10:
                    ambiguous_examples.append((inc, hw_score, sw_score, reasons))

        f.write("  Classification Method:\n")
        f.write("    Scores each incident using 6 signals from SNOW data:\n")
        f.write("    1. category/subcategory  2. CI class  3. description keywords\n")
        f.write("    4. resolution keywords   5. assignment group  6. subcategory type\n\n")

        for label, cnt in classifications.most_common():
            pct = cnt / len(incidents) * 100
            bar = "█" * int(pct / 2)
            f.write(f"    {label:<25s}: {cnt:>8,} ({pct:5.1f}%) {bar}\n")

        f.write(f"\n  Hardware Keywords Found in Descriptions:\n")
        for kw, cnt in hw_kw_overall.most_common(15):
            f.write(f"    {kw:<20s}: {cnt:>7,}\n")

        f.write(f"\n  Software Keywords Found in Descriptions:\n")
        for kw, cnt in sw_kw_overall.most_common(15):
            f.write(f"    {kw:<20s}: {cnt:>7,}\n")

        f.write(f"\n  Top Signals in Ambiguous Incidents:\n")
        for sig, cnt in ambiguous_signals.most_common(10):
            f.write(f"    {sig:<30s}: {cnt:>7,}\n")

        f.write(f"\n  Sample AMBIGUOUS Incidents (software filed, hardware signals):\n")
        for inc, hw_s, sw_s, reasons in ambiguous_examples:
            f.write(f"    {inc.get('number','')} | HW={hw_s} SW={sw_s}\n")
            f.write(f"      {inc.get('short_description','')[:120]}\n")
            f.write(f"      Signals: {', '.join(reasons[:4])}\n\n")

        # ─── 17. RESOLUTION PATHWAY ANALYSIS ─────────────────────────────────
        write_section(f, "17. RESOLUTION PATHWAY ANALYSIS")

        f.write("  How are incidents actually resolved? (from close_notes keywords)\n\n")

        resolution_actions = {
            "rebooted/power cycled": ["reboot", "power cycle", "restart", "power off"],
            "replaced hardware": ["replaced", "swap", "whole unit", "rma", "new unit"],
            "recabled/reseated": ["cable", "reseat", "reconnect", "cabling"],
            "reimaged": ["reimag", "reimage", "rebuild"],
            "password reset": ["reset password", "password reset", "password was reset"],
            "access granted": ["access grant", "permission", "enrollment", "added to group"],
            "config change": ["configured", "setting", "updated config", "changed setting"],
            "software fix": ["reinstall", "cleared cache", "updated", "patched", "uninstall"],
            "user self-resolved": ["resolved by caller", "closed by caller", "user confirmed"],
            "auto-closed": ["automatically closed", "auto close", "7 days"],
            "no action needed": ["works as designed", "no issue found", "false alarm", "duplicate"],
        }

        res_counts = Counter()
        for inc in incidents:
            close = (inc.get("close_notes", "") or "").lower()
            if not close:
                res_counts["(no resolution notes)"] += 1
                continue
            matched = False
            for action, keywords in resolution_actions.items():
                if any(kw in close for kw in keywords):
                    res_counts[action] += 1
                    matched = True
                    break
            if not matched:
                res_counts["other"] += 1

        for action, cnt in res_counts.most_common():
            pct = cnt / len(incidents) * 100
            f.write(f"    {action:<30s}: {cnt:>8,} ({pct:5.1f}%)\n")

        # ─── 18. MISCLASSIFICATION SIGNALS ───────────────────────────────────
        write_section(f, "18. MISCLASSIFICATION DETECTION")

        f.write("  Incidents where the category doesn't match how it was resolved:\n\n")

        cat_sw_resolved_hw = 0
        cat_hw_resolved_sw = 0
        misclass_examples_sw_hw = []
        misclass_examples_hw_sw = []

        for inc in incidents:
            cat = inc.get("category", "")
            close = (inc.get("close_notes", "") or "").lower()
            if not close:
                continue

            is_sw_cat = cat in ("Application", "Access", "VDI", "Data / Reporting")
            is_hw_cat = cat in ("Hardware", "End user equipment", "Network", "Server")
            resolved_hw = any(kw in close for kw in ["replaced", "reboot", "swap", "hardware", "power cycle", "cable", "reimag"])
            resolved_sw = any(kw in close for kw in ["reset password", "configured", "reinstall", "access grant", "enrollment", "cleared cache"])

            if is_sw_cat and resolved_hw:
                cat_sw_resolved_hw += 1
                if len(misclass_examples_sw_hw) < 5:
                    misclass_examples_sw_hw.append(inc)
            elif is_hw_cat and resolved_sw:
                cat_hw_resolved_sw += 1
                if len(misclass_examples_hw_sw) < 5:
                    misclass_examples_hw_sw.append(inc)

        f.write(f"  Filed as SOFTWARE but resolved with HARDWARE fix: {cat_sw_resolved_hw:,}\n")
        f.write(f"  Filed as HARDWARE but resolved with SOFTWARE fix: {cat_hw_resolved_sw:,}\n\n")

        if misclass_examples_sw_hw:
            f.write("  Examples — Filed as Software, Resolved by Hardware:\n")
            for inc in misclass_examples_sw_hw:
                f.write(f"    {inc['number']} | category={inc.get('category','')}\n")
                f.write(f"      Desc: {inc.get('short_description','')[:100]}\n")
                f.write(f"      Fix:  {(inc.get('close_notes','') or '')[:100]}\n\n")

        if misclass_examples_hw_sw:
            f.write("  Examples — Filed as Hardware, Resolved by Software:\n")
            for inc in misclass_examples_hw_sw:
                f.write(f"    {inc['number']} | category={inc.get('category','')}\n")
                f.write(f"      Desc: {inc.get('short_description','')[:100]}\n")
                f.write(f"      Fix:  {(inc.get('close_notes','') or '')[:100]}\n\n")

    print(f"EDA complete: {OUTPUT} ({os.path.getsize(OUTPUT)//1024}KB)")


if __name__ == "__main__":
    main()
