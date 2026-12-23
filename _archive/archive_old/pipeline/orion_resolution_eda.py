#!/usr/bin/env python3
"""EDA over the SNOW resolution vs Orion validation results.

Joins the verdict detail with incident metadata (priority, category, close code,
assignment group, timing) and profiles what was validated, contradicted, or missed.
"""

import csv
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median

CANDIDATES = "data/snow_incidents_orion_candidates.json"
DETAIL_CSV = "outputs/correlation/orion_resolution_match_detail.csv"
REPORT = "outputs/correlation/orion_resolution_eda_report.txt"
CONTRADICTED_CSV = "outputs/correlation/orion_resolution_contradicted.csv"


def has_text(value):
    return bool(value and str(value).strip() and str(value).strip().lower() not in ("none", "nan"))


def parse_dt(value):
    try:
        return datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S")
    except (ValueError, TypeError):
        return None


def dist(counter, total, limit=12):
    if not counter:
        return ["    No data."]
    return [
        f"    {str(key or 'Unknown'):<42} {count:>6,} ({count / total:>5.1%})"
        for key, count in counter.most_common(limit)
    ]


def main():
    with open(CANDIDATES, encoding="utf-8") as source:
        incidents = {inc.get("number"): inc for inc in json.load(source)["incidents"]}

    with open(DETAIL_CSV, encoding="utf-8") as source:
        detail = list(csv.DictReader(source))

    total = len(detail)
    verdicts = Counter(row["verdict"] for row in detail)
    themes = Counter(row["theme"] for row in detail)
    matched = [row for row in detail if row["verdict"] in ("supported", "contradicted", "inconclusive")]

    # Enriched slices
    verdict_by_priority = defaultdict(Counter)
    verdict_by_category = defaultdict(Counter)
    verdict_by_group = defaultdict(Counter)
    close_code_verdict = defaultdict(Counter)
    resolution_hours = defaultdict(list)
    contradicted = []

    for row in detail:
        incident = incidents.get(row["number"], {})
        priority = incident.get("priority") or "Unknown"
        category = incident.get("category") or "Unknown"
        group = incident.get("assignment_group") or "Unknown"
        close_code = incident.get("close_code") or "Unknown"

        verdict_by_priority[priority][row["verdict"]] += 1
        verdict_by_category[category][row["verdict"]] += 1
        if row["verdict"] in ("supported", "contradicted", "inconclusive"):
            verdict_by_group[group][row["verdict"]] += 1
        close_code_verdict[close_code][row["verdict"]] += 1

        opened = parse_dt(incident.get("opened_at"))
        closed = parse_dt(incident.get("closed_at")) or parse_dt(incident.get("resolved_at"))
        if opened and closed and closed >= opened:
            resolution_hours[row["verdict"]].append((closed - opened).total_seconds() / 3600)

        if row["verdict"] == "contradicted":
            contradicted.append({**row,
                                  "priority": priority,
                                  "assignment_group": group,
                                  "close_code": close_code,
                                  "opened_at": incident.get("opened_at", "")})

    lines = []
    add = lines.append
    add("=" * 88)
    add("RESOLUTION-vs-ORION VALIDATION - EXPLORATORY DATA ANALYSIS")
    add("=" * 88)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Resolved incidents evaluated: {total:,}")
    add(f"Joined to an Orion device:    {len(matched):,} ({len(matched) / total:.1%})")

    add("\n1. VERDICT DISTRIBUTION")
    lines.extend(dist(verdicts, total))

    add("\n2. THEME DISTRIBUTION (all evaluated)")
    lines.extend(dist(themes, total))

    add("\n3. VERDICT RATE WITHIN ORION-MATCHED INCIDENTS")
    match_verdicts = Counter(row["verdict"] for row in matched)
    lines.extend(dist(match_verdicts, len(matched)))

    add("\n4. VERDICT BY PRIORITY")
    add(f"  {'Priority':<18} {'Total':>7} {'Support':>8} {'Contra':>7} {'Inconcl':>8} {'NoDevice':>9}")
    for priority in sorted(verdict_by_priority):
        row = verdict_by_priority[priority]
        subtotal = sum(row.values())
        add(f"  {priority:<18} {subtotal:>7,} {row['supported']:>8,} {row['contradicted']:>7,} {row['inconclusive']:>8,} {row['no_orion_device']:>9,}")

    add("\n5. VERDICT BY CATEGORY (top 10 by volume)")
    add(f"  {'Category':<24} {'Total':>7} {'Support':>8} {'Contra':>7} {'Inconcl':>8} {'NoDevice':>9}")
    for category, _ in Counter({cat: sum(cnt.values()) for cat, cnt in verdict_by_category.items()}).most_common(10):
        row = verdict_by_category[category]
        subtotal = sum(row.values())
        add(f"  {category:<24} {subtotal:>7,} {row['supported']:>8,} {row['contradicted']:>7,} {row['inconclusive']:>8,} {row['no_orion_device']:>9,}")

    add("\n6. ORION JOIN RATE BY ASSIGNMENT GROUP (top 12 by matched volume)")
    add(f"  {'Assignment Group':<44} {'Matched':>8} {'Support':>8} {'Contra':>7}")
    for group, _ in Counter({grp: sum(cnt.values()) for grp, cnt in verdict_by_group.items()}).most_common(12):
        row = verdict_by_group[group]
        subtotal = sum(row.values())
        add(f"  {group[:44]:<44} {subtotal:>8,} {row['supported']:>8,} {row['contradicted']:>7,}")

    add("\n7. CLOSE-CODE vs VERDICT (top codes)")
    add(f"  {'Close Code':<34} {'Total':>7} {'Support':>8} {'Contra':>7} {'NoDevice':>9}")
    for code, _ in Counter({code: sum(cnt.values()) for code, cnt in close_code_verdict.items()}).most_common(10):
        row = close_code_verdict[code]
        subtotal = sum(row.values())
        add(f"  {str(code)[:34]:<34} {subtotal:>7,} {row['supported']:>8,} {row['contradicted']:>7,} {row['no_orion_device']:>9,}")

    add("\n8. RESOLUTION TIME (hours) BY VERDICT")
    add(f"  {'Verdict':<20} {'Count':>7} {'Median h':>10} {'Max h':>10}")
    for verdict in ("supported", "contradicted", "inconclusive", "no_orion_device"):
        values = resolution_hours.get(verdict, [])
        if values:
            add(f"  {verdict:<20} {len(values):>7,} {median(values):>10.1f} {max(values):>10.1f}")

    add("\n9. CONTRADICTED INCIDENTS (audit list)")
    if contradicted:
        add(f"  {len(contradicted)} incidents closed with telemetry that conflicts with the stated fix:")
        for row in contradicted:
            add(f"    {row['number']:<14} {row['theme']:<10} {row['evidence']:<38} {row['short_description'][:40]}")
    else:
        add("  None.")

    add("\n10. INTERPRETATION")
    add("  Join rate is the main constraint: most resolved incidents lack an Orion device match.")
    add("  Within matched incidents, network/app-crash/reboot resolutions validate well; hardware/account do not (expected).")
    add("  Contradicted incidents are the highest-value output for resolution-quality auditing.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")

    if contradicted:
        with open(CONTRADICTED_CSV, "w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=list(contradicted[0]))
            writer.writeheader()
            writer.writerows(contradicted)

    print(f"Wrote {REPORT}")
    if contradicted:
        print(f"Wrote {CONTRADICTED_CSV} ({len(contradicted)} rows)")
    print(f"Evaluated {total:,}; Orion-matched {len(matched):,}")


if __name__ == "__main__":
    main()
