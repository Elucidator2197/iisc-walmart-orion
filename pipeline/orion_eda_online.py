#!/usr/bin/env python3
"""
Orion EDA via BigQuery (no downloads needed).
Runs analytical queries directly against the Orion views and produces
a comprehensive report with statistics, distributions, and insights.
"""

import sys
from datetime import datetime

from google.cloud import bigquery

import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orion_config import QUERY_PROJECT, SOURCE_DATASET, TABLES, START_DATE, END_DATE_EXCLUSIVE

CLIENT = bigquery.Client(project=QUERY_PROJECT)
DS = SOURCE_DATASET

# Use full date range for comprehensive EDA
EDA_START = "2026-01-01"
EDA_END = "2026-08-01"


def q(sql):
    """Run a query and return list of dicts."""
    return [dict(row) for row in CLIENT.query(sql).result()]


def section(title):
    print(f"\n{'=' * 90}")
    print(f"  {title}")
    print(f"{'=' * 90}\n")


def subsection(title):
    print(f"\n  {'─' * 70}")
    print(f"  {title}")
    print(f"  {'─' * 70}")


def main():
    print("╔" + "═" * 88 + "╗")
    print("║" + "  ORION DATA — EXPLORATORY DATA ANALYSIS (Query-Based)".center(88) + "║")
    print("║" + f"  Dataset: {DS}".center(88) + "║")
    print("║" + f"  EDA Window: {EDA_START} to {EDA_END}".center(88) + "║")
    print("║" + f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}".center(88) + "║")
    print("╚" + "═" * 88 + "╝")

    # ─── 1. TABLE OVERVIEW ───
    section("1. TABLE ROW COUNTS & DATE COVERAGE")
    print(f"  {'Table':<50} {'Rows':>12} {'Min Date':>12} {'Max Date':>12}")
    print(f"  {'─'*50} {'─'*12} {'─'*12} {'─'*12}")

    table_stats = {}
    for table in TABLES:
        try:
            rows = q(f"""
                SELECT COUNT(*) as cnt,
                       MIN(load_date) as min_dt,
                       MAX(load_date) as max_dt
                FROM `{DS}.{table}`
                WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
            """)
            r = rows[0]
            cnt = r['cnt']
            table_stats[table] = cnt
            print(f"  {table:<50} {cnt:>12,} {str(r['min_dt']):>12} {str(r['max_dt']):>12}")
        except Exception as e:
            print(f"  {table:<50} {'ERROR':>12} {str(e)[:40]}")
            table_stats[table] = 0

    total = sum(table_stats.values())
    print(f"\n  {'TOTAL':.<50} {total:>12,}")

    # ─── 2. DEVICE FLEET OVERVIEW ───
    section("2. DEVICE FLEET OVERVIEW")

    rows = q(f"""
        SELECT
            COUNT(DISTINCT computer_name) as total_devices,
            COUNT(DISTINCT CASE WHEN chassis_type = 'Desktop' THEN computer_name END) as desktops,
            COUNT(DISTINCT CASE WHEN chassis_type = 'Laptop' THEN computer_name END) as laptops,
            COUNT(DISTINCT CASE WHEN chassis_type NOT IN ('Desktop', 'Laptop') THEN computer_name END) as other
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
    """)
    r = rows[0]
    print(f"  Total unique devices: {r['total_devices']:,}")
    print(f"  Desktops: {r['desktops']:,} | Laptops: {r['laptops']:,} | Other: {r['other']:,}")

    subsection("Chassis Type Distribution")
    rows = q(f"""
        SELECT chassis_type, COUNT(DISTINCT computer_name) as cnt
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY chassis_type
        ORDER BY cnt DESC
        LIMIT 15
    """)
    for r in rows:
        bar = "█" * min(int(r['cnt'] / max(rows[0]['cnt'], 1) * 40), 40)
        print(f"    {r['chassis_type'] or 'NULL':<25} {r['cnt']:>8,}  {bar}")

    subsection("Operating System Distribution")
    rows = q(f"""
        SELECT operating_system, COUNT(DISTINCT computer_name) as cnt
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY operating_system
        ORDER BY cnt DESC
        LIMIT 10
    """)
    for r in rows:
        bar = "█" * min(int(r['cnt'] / max(rows[0]['cnt'], 1) * 40), 40)
        print(f"    {(r['operating_system'] or 'NULL'):<35} {r['cnt']:>8,}  {bar}")

    subsection("OS Version Distribution")
    rows = q(f"""
        SELECT operating_system, os_version, COUNT(DISTINCT computer_name) as cnt
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY operating_system, os_version
        ORDER BY cnt DESC
        LIMIT 15
    """)
    for r in rows:
        print(f"    {(r['operating_system'] or '?'):<20} {(r['os_version'] or '?'):<20} {r['cnt']:>8,}")

    subsection("Top Manufacturers")
    rows = q(f"""
        SELECT manufacturer, COUNT(DISTINCT computer_name) as cnt
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY manufacturer
        ORDER BY cnt DESC
        LIMIT 10
    """)
    for r in rows:
        bar = "█" * min(int(r['cnt'] / max(rows[0]['cnt'], 1) * 40), 40)
        print(f"    {(r['manufacturer'] or 'NULL'):<30} {r['cnt']:>8,}  {bar}")

    subsection("Top Models")
    rows = q(f"""
        SELECT model, COUNT(DISTINCT computer_name) as cnt
        FROM `{DS}.device_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY model
        ORDER BY cnt DESC
        LIMIT 15
    """)
    for r in rows:
        print(f"    {(r['model'] or 'NULL'):<40} {r['cnt']:>8,}")

    # ─── 3. DISK HEALTH ───
    section("3. DISK USAGE ANALYSIS")

    rows = q(f"""
        SELECT
            SAFE_CAST(disk_used_percent AS FLOAT64) as pct,
            computer_name
        FROM `{DS}.device_daily_detail`
        WHERE load_date = '{EDA_START}'
          AND disk_used_percent IS NOT NULL
          AND SAFE_CAST(disk_used_percent AS FLOAT64) IS NOT NULL
    """)
    if rows:
        pcts = [r['pct'] for r in rows if r['pct'] is not None]
        if pcts:
            import statistics
            print(f"  Devices reporting disk usage: {len(pcts):,}")
            print(f"  Mean: {statistics.mean(pcts):.1f}% | Median: {statistics.median(pcts):.1f}%")
            print(f"  Min: {min(pcts):.1f}% | Max: {max(pcts):.1f}%")
            print(f"  Std Dev: {statistics.stdev(pcts):.1f}%")

    subsection("Disk Usage Buckets")
    rows = q(f"""
        WITH parsed AS (
            SELECT computer_name,
                   SAFE_CAST(REGEXP_EXTRACT(disk_used_percent, r'([0-9.]+)') AS FLOAT64) as pct
            FROM `{DS}.device_daily_detail`
            WHERE load_date = '{EDA_START}'
        )
        SELECT
            CASE
                WHEN pct < 50 THEN '0-49%'
                WHEN pct < 70 THEN '50-69%'
                WHEN pct < 80 THEN '70-79%'
                WHEN pct < 90 THEN '80-89%'
                WHEN pct >= 90 THEN '90-100% ⚠️'
                ELSE 'Unknown'
            END as bucket,
            COUNT(*) as cnt
        FROM parsed
        WHERE pct IS NOT NULL
        GROUP BY bucket
        ORDER BY bucket
    """)
    for r in rows:
        bar = "█" * min(int(r['cnt'] / max(rows[0]['cnt'], 1) * 40), 40)
        print(f"    {r['bucket']:<20} {r['cnt']:>8,}  {bar}")

    subsection("Top 20 Devices by Disk Usage (Critical)")
    rows = q(f"""
        SELECT computer_name,
               disk_used_percent,
               disk_free_space_gb,
               disk_total_space_gb
        FROM `{DS}.device_daily_detail`
        WHERE load_date = '{EDA_START}'
        ORDER BY SAFE_CAST(REGEXP_EXTRACT(disk_used_percent, r'([0-9.]+)') AS FLOAT64) DESC
        LIMIT 20
    """)
    print(f"    {'Computer':<25} {'Used%':<15} {'Free GB':<15} {'Total GB':<15}")
    for r in rows:
        print(f"    {(r['computer_name'] or '?'):<25} {(r['disk_used_percent'] or '?'):<15} {(r['disk_free_space_gb'] or '?'):<15} {(r['disk_total_space_gb'] or '?'):<15}")

    # ─── 4. PERFORMANCE HEALTH ───
    section("4. PERFORMANCE HEALTH ANALYSIS")

    subsection("Overall Performance Score Distribution")
    rows = q(f"""
        SELECT health_status, COUNT(*) as cnt
        FROM `{DS}.device_performance_category_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
          AND performance_key = 'Performance Score'
        GROUP BY health_status
        ORDER BY cnt DESC
    """)
    total_perf = sum(r['cnt'] for r in rows)
    for r in rows:
        pct = r['cnt'] / total_perf * 100 if total_perf else 0
        bar = "█" * int(pct / 2.5)
        print(f"    {(r['health_status'] or 'NULL'):<15} {r['cnt']:>10,} ({pct:5.1f}%)  {bar}")

    subsection("Performance Score Breakdown by Category (Poor + Very Poor)")
    rows = q(f"""
        SELECT performance_key,
               COUNTIF(health_status IN ('Poor', 'Very Poor')) as bad_cnt,
               COUNT(*) as total,
               ROUND(COUNTIF(health_status IN ('Poor', 'Very Poor')) * 100.0 / COUNT(*), 1) as bad_pct
        FROM `{DS}.device_performance_category_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
          AND performance_key LIKE '%Score%'
        GROUP BY performance_key
        ORDER BY bad_pct DESC
    """)
    print(f"    {'Metric':<40} {'Bad/Total':>15} {'% Poor':>8}")
    for r in rows:
        flag = " ⚠️" if r['bad_pct'] and r['bad_pct'] > 20 else ""
        print(f"    {r['performance_key']:<40} {r['bad_cnt']:>6,}/{r['total']:<8,} {r['bad_pct']:>6.1f}%{flag}")

    subsection("Devices with Worst Performance Scores")
    rows = q(f"""
        SELECT computer_name,
               ROUND(AVG(SAFE_CAST(performance_value AS FLOAT64)), 1) as avg_score,
               COUNT(DISTINCT load_date) as days_reported
        FROM `{DS}.device_performance_category_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
          AND performance_key = 'Performance Score'
        GROUP BY computer_name
        ORDER BY avg_score ASC
        LIMIT 20
    """)
    print(f"    {'Computer':<30} {'Avg Score':>10} {'Days':>6}")
    for r in rows:
        flag = " 🔴" if r['avg_score'] and r['avg_score'] < 50 else ""
        print(f"    {r['computer_name']:<30} {r['avg_score']:>10.1f} {r['days_reported']:>6}{flag}")

    # ─── 5. PERFORMANCE EVENTS ───
    section("5. PERFORMANCE EVENTS")

    subsection("Event Category Distribution")
    rows = q(f"""
        SELECT event_category, COUNT(*) as cnt,
               COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.device_performance_event_daily_summary`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY event_category
        ORDER BY cnt DESC
        LIMIT 15
    """)
    print(f"    {'Event Category':<50} {'Count':>8} {'Devices':>8}")
    for r in rows:
        print(f"    {(r['event_category'] or '?'):<50} {r['cnt']:>8,} {r['devices']:>8,}")

    # ─── 6. APPLICATION CRASHES ───
    section("6. APPLICATION CRASHES")

    subsection("Top Crashing Applications")
    rows = q(f"""
        SELECT process_name,
               SUM(SAFE_CAST(crash_count AS INT64)) as total_crashes,
               COUNT(DISTINCT computer_name) as affected_devices
        FROM `{DS}.application_crash_daily_log`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY process_name
        ORDER BY total_crashes DESC
        LIMIT 20
    """)
    print(f"    {'Application':<45} {'Crashes':>10} {'Devices':>10}")
    for r in rows:
        print(f"    {(r['process_name'] or '?'):<45} {r['total_crashes']:>10,} {r['affected_devices']:>10,}")

    subsection("Crash Trend (Daily)")
    rows = q(f"""
        SELECT load_date,
               SUM(SAFE_CAST(crash_count AS INT64)) as crashes,
               COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.application_crash_daily_log`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY load_date
        ORDER BY load_date
    """)
    if rows:
        max_c = max(r['crashes'] for r in rows)
        for r in rows:
            bar = "█" * int(r['crashes'] / max(max_c, 1) * 40)
            print(f"    {r['load_date']} | {r['crashes']:>6,} crashes | {r['devices']:>5,} devices | {bar}")

    # ─── 7. NETWORK HEALTH ───
    section("7. NETWORK & CONNECTIVITY")

    subsection("Network Adapter Types")
    rows = q(f"""
        SELECT adapter_type, COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.network_adapter_daily_detail`
        WHERE load_date = '{EDA_START}'
          AND adapter_type IS NOT NULL
        GROUP BY adapter_type
        ORDER BY devices DESC
        LIMIT 10
    """)
    for r in rows:
        print(f"    {(r['adapter_type'] or '?'):<40} {r['devices']:>8,} devices")

    subsection("Wireless Signal Strength Distribution")
    rows = q(f"""
        SELECT signal_strength, COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.wireless_network_daily_detail`
        WHERE load_date = '{EDA_START}'
          AND signal_strength IS NOT NULL
        GROUP BY signal_strength
        ORDER BY devices DESC
        LIMIT 10
    """)
    for r in rows:
        print(f"    Signal: {(r['signal_strength'] or '?'):<20} {r['devices']:>8,} devices")

    # ─── 8. BATTERY HEALTH ───
    section("8. BATTERY HEALTH (Laptops)")

    rows = q(f"""
        SELECT COUNT(DISTINCT computer_name) as devices_with_battery
        FROM `{DS}.battery_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
    """)
    if rows and rows[0]['devices_with_battery']:
        print(f"  Devices with battery data: {rows[0]['devices_with_battery']:,}")

    # Check battery schema first
    try:
        schema_rows = q(f"SELECT * FROM `{DS}.battery_daily_detail` WHERE load_date = '{EDA_START}' LIMIT 1")
        if schema_rows:
            cols = list(schema_rows[0].keys())
            print(f"  Battery columns: {', '.join(cols)}")
    except Exception:
        pass

    # ─── 9. HYGIENE CHECKS ───
    section("9. HYGIENE CHECKS")

    rows = q(f"""
        SELECT check_type, status,
               COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.hygiene_checks_daily_summary`
        WHERE load_date = '{EDA_START}'
        GROUP BY check_type, status
        ORDER BY devices DESC
        LIMIT 20
    """)
    if rows:
        print(f"    {'Check Type':<35} {'Status':<15} {'Devices':>8}")
        for r in rows:
            print(f"    {(r['check_type'] or '?'):<35} {(r['status'] or '?'):<15} {r['devices']:>8,}")

    # ─── 10. UPTIME & REBOOT ANALYSIS ───
    section("10. DEVICE UPTIME & REBOOT STATUS")

    subsection("Uptime Distribution")
    rows = q(f"""
        WITH parsed AS (
            SELECT computer_name,
                   SAFE_CAST(REGEXP_EXTRACT(device_uptime_days, r'(\d+)') AS INT64) as uptime
            FROM `{DS}.device_daily_detail`
            WHERE load_date = '{EDA_START}'
              AND device_uptime_days IS NOT NULL
        )
        SELECT
            CASE
                WHEN uptime IS NULL OR uptime = 0 THEN '< 1 day'
                WHEN uptime < 7 THEN '1-6 days'
                WHEN uptime < 14 THEN '7-13 days'
                WHEN uptime < 30 THEN '14-29 days'
                WHEN uptime < 60 THEN '30-59 days ⚠️'
                WHEN uptime >= 60 THEN '60+ days 🔴'
                ELSE 'Unknown'
            END as bucket,
            COUNT(*) as cnt
        FROM parsed
        GROUP BY bucket
        ORDER BY bucket
    """)
    for r in rows:
        print(f"    {r['bucket']:<25} {r['cnt']:>8,}")

    subsection("Reboot Required Status")
    rows = q(f"""
        SELECT
            CASE
                WHEN reboot_required IS NULL OR reboot_required = '' THEN 'No'
                WHEN reboot_required LIKE 'No%' THEN 'No'
                ELSE 'Yes ⚠️'
            END as needs_reboot,
            COUNT(DISTINCT computer_name) as devices
        FROM `{DS}.device_daily_detail`
        WHERE load_date = '{EDA_START}'
        GROUP BY needs_reboot
    """)
    for r in rows:
        print(f"    Reboot required: {r['needs_reboot']:<10} {r['devices']:>8,} devices")

    subsection("Top 15 Longest Uptime Devices (no reboot)")
    rows = q(f"""
        SELECT computer_name,
               SAFE_CAST(REGEXP_EXTRACT(device_uptime_days, r'(\d+)') AS INT64) as uptime_days,
               operating_system, model
        FROM `{DS}.device_daily_detail`
        WHERE load_date = '{EDA_START}'
          AND device_uptime_days IS NOT NULL
        ORDER BY SAFE_CAST(REGEXP_EXTRACT(device_uptime_days, r'(\d+)') AS INT64) DESC
        LIMIT 15
    """)
    print(f"    {'Computer':<25} {'Uptime (days)':>13} {'OS':<20} {'Model'}")
    for r in rows:
        uptime = r['uptime_days'] if r['uptime_days'] is not None else 0
        print(f"    {(r['computer_name'] or '?'):<25} {uptime:>13} {(r['operating_system'] or '?'):<20} {(r['model'] or '?')}")

    # ─── 11. DRIVER ERRORS ───
    section("11. DRIVER ERRORS")

    rows = q(f"""
        SELECT driver_error_name, COUNT(*) as error_count,
               COUNT(DISTINCT computer_name) as affected_devices
        FROM `{DS}.device_driver_errors_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY driver_error_name
        ORDER BY error_count DESC
        LIMIT 15
    """)
    if rows:
        print(f"    {'Driver':<45} {'Errors':>8} {'Devices':>8}")
        for r in rows:
            print(f"    {(r['driver_error_name'] or '?'):<45} {r['error_count']:>8,} {r['affected_devices']:>8,}")
    else:
        print("    No driver error data found for this period.")

    # ─── 12. TOP PROCESSES ───
    section("12. TOP RESOURCE-CONSUMING PROCESSES")

    rows = q(f"""
        SELECT process_name,
               COUNT(DISTINCT computer_name) as devices,
               COUNT(*) as records
        FROM `{DS}.top_process_metric_daily_detail`
        WHERE load_date >= '{EDA_START}' AND load_date < '{EDA_END}'
        GROUP BY process_name
        ORDER BY devices DESC
        LIMIT 20
    """)
    if rows:
        print(f"    {'Process':<45} {'Devices':>8} {'Records':>10}")
        for r in rows:
            print(f"    {(r['process_name'] or '?'):<45} {r['devices']:>8,} {r['records']:>10,}")

    # ─── SUMMARY ───
    section("SUMMARY & KEY FINDINGS")
    print("""
  This EDA was performed directly against BigQuery (no download needed).
  Key areas to investigate further:
  
  • Devices with disk usage > 90% are at risk of failures
  • Devices with uptime > 30 days without reboot may have pending patches
  • Network latency issues affect application performance
  • Application crashes correlate with incidents
  • Battery health below 50% indicates hardware replacement needed
  
  Use the SNOW correlation script (correlate_snow_orion_summary.py) to
  cross-reference specific incidents with these findings.
""")

    print("╔" + "═" * 88 + "╗")
    print("║" + "  END OF EDA REPORT".center(88) + "║")
    print("╚" + "═" * 88 + "╝")


if __name__ == "__main__":
    main()
