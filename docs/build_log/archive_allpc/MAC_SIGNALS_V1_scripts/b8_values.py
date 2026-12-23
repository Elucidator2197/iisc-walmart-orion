"""B8: the values of the label columns (event categories, performance keys, metric names ...) for Macs, a text search of the event evidence for the Mac topics of the brief, and the make-up of the
Mac fleet (macOS version, chip) on one day. Counts only: a result row is a label with a number of Macs and rows; free text never leaves BigQuery (the evidence is only tested against patterns).
  .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b8_values.py plan|run [NAME ...]
Results (aggregates) -> results/mac_signals_v1/_tmp/bq/b8_<name>.csv."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import b5_sql as S  # noqa: E402
import b6_coverage as B  # noqa: E402
import bqx  # noqa: E402

ds = bqx.settings()["dataset"]
bqx.register_names(ds)
SAMPLE, LATE = B.SAMPLE, B.LATE
ONE_DAY = "2026-10-21"


def kv(table, col, days):
    sql = f"""WITH {S.mac_hosts_cte(ds)},
t AS (SELECT {S.HOST} AS host, {S.DAY} AS day, CAST(`{col}` AS STRING) AS v FROM `{ds}.{table}` WHERE computer_name IS NOT NULL AND {days}),
j AS (SELECT t.host AS host, t.day AS day, t.v AS v FROM t JOIN dev ON t.host = dev.host)
SELECT v, day, COUNT(DISTINCT host) AS macs, COUNT(*) AS rows_n FROM j GROUP BY GROUPING SETS ((v, day), (v))"""
    return sql, ["v", "day", "macs", "rows_n"]


PATTERNS = {
    "panic": r"panic|kernel_task|kernel task",
    "watchdog": r"watchdog",
    "thermal": r"thermal|throttl|temperature",
    "shutdown": r"shutdown|shut down|unexpected|power loss|power failure|abnormal",
    "restart": r"restart|reboot",
    "hang": r"hang|spin|not responding|unresponsive|beachball",
    "sleep_wake": r"sleep|wake",
    "update": r"softwareupdate|software update|update|patch",
    "filevault_mdm": r"filevault|mdm|profile|jamf|intune",
    "apfs_disk": r"apfs|smart|disk|volume|i/o error",
    "memory": r"jetsam|swap|memory pressure|out of memory",
    "login": r"login|logon|loginwindow|sign.?in",
    "boot": r"boot|startup",
    "crash": r"crash|exception|segfault|sigabrt|sigsegv",
}


# The first search joined 'panic' with 'kernel_task' (the macOS process that throttles the CPU) and 'update' with every process whose name holds the word: it matched mostly process names.
# The second search (evidence_split) separates them, so that a literal 'panic' and a process name can be told apart. Same tables and days, counts only.
SPLIT_PATTERNS = {
    "panic_word": r"panic",
    "kernel_task_name": r"kernel_task|kernel task",
    "mdm_agent_name": r"mdmclient|jamf|intune|managedclient|profiles",
    "softwareupdate_name": r"softwareupdate|softwareupdated|swcd",
    "autoupdate_or_updater_name": r"autoupdate|updater",
    "hang_word": r"hang|not responding|unresponsive|beachball",
    "spin_word": r"spin",
    "reboot_word": r"reboot|restart",
}


# The first search lumped 'disk' with APFS / SMART (every Disk category matches 'disk'), 'profile' with FileVault and 'boot' with 'startup': the third search tests each word alone.
SPLIT2_PATTERNS = {
    "apfs_word": r"apfs",
    "smart_word": r"smart",
    "volume_word": r"volume",
    "io_error_word": r"i/o error|io error",
    "filevault_word": r"filevault|fdesetup",
    "login_word": r"loginwindow|login|logon",
    "boot_word": r"boot|startup",
    "sleep_wake_word": r"sleep|wake",
    "jetsam_swap_word": r"jetsam|swap",
    "memory_pressure_word": r"memory pressure|memorypressure",
    "thermal_word": r"thermal|throttl|temperature|overheat",
    "shutdown_word": r"shutdown|shut down|power loss|abnormal",
}


def evidence(patterns=None):
    patterns = patterns or PATTERNS
    cols, exp = [], ["event_category", "macs", "rows_n"]
    for k, pat in patterns.items():
        cols.append(f"COUNT(DISTINCT IF(REGEXP_CONTAINS(ev, r'{pat}'), host, NULL)) AS macs_{k}, COUNTIF(REGEXP_CONTAINS(ev, r'{pat}')) AS rows_{k}")
        exp += [f"macs_{k}", f"rows_{k}"]
    sql = f"""WITH {S.mac_hosts_cte(ds)},
t AS (SELECT {S.HOST} AS host, CAST(event_category AS STRING) AS event_category, LOWER(CAST(event_evidence AS STRING)) AS ev
      FROM `{ds}.event_details_daily_log` WHERE computer_name IS NOT NULL AND {S.day_list(SAMPLE)}),
j AS (SELECT t.host AS host, t.event_category AS event_category, t.ev AS ev FROM t JOIN dev ON t.host = dev.host)
SELECT event_category, COUNT(DISTINCT host) AS macs, COUNT(*) AS rows_n, {", ".join(cols)} FROM j GROUP BY event_category"""
    return sql, exp


def composition():
    one = f"load_date >= '{ONE_DAY}' AND load_date < '2026-10-22'"
    sql = f"""WITH m AS (
  SELECT {S.HOST} AS host, CAST(os_version AS STRING) AS os_version, CAST(operating_system_build_number AS STRING) AS build, CAST(cpu AS STRING) AS cpu,
         CAST(cpu_architecture AS STRING) AS arch, CAST(cpu_system_type AS STRING) AS sys_type, CAST(hardware_model AS STRING) AS hw_model, CAST(action_lock_status AS STRING) AS lock_status,
         CAST(reboot_required AS STRING) AS reboot_req, CAST(custom_tags AS STRING) AS tags
  FROM `{ds}.device_daily_detail` WHERE computer_name IS NOT NULL AND {one} AND {S.MAC_ROW}
)
SELECT os_version, build, cpu, arch, sys_type, hw_model, lock_status, reboot_req, tags,
       GROUPING(os_version) AS g_os, GROUPING(build) AS g_build, GROUPING(cpu) AS g_cpu, GROUPING(arch) AS g_arch, GROUPING(sys_type) AS g_sys, GROUPING(hw_model) AS g_hw,
       GROUPING(lock_status) AS g_lock, GROUPING(reboot_req) AS g_reboot, GROUPING(tags) AS g_tags, COUNT(DISTINCT host) AS macs
FROM m GROUP BY GROUPING SETS ((os_version), (build), (cpu), (arch), (sys_type), (hw_model), (lock_status), (reboot_req), (tags), ())
HAVING macs >= 50"""
    exp = ["os_version", "build", "cpu", "arch", "sys_type", "hw_model", "lock_status", "reboot_req", "tags", "g_os", "g_build", "g_cpu", "g_arch", "g_sys", "g_hw", "g_lock", "g_reboot", "g_tags", "macs"]
    return sql, exp


def battery_values():
    one = f"load_date >= '{ONE_DAY}' AND load_date < '2026-10-22'"
    sql = f"""WITH m AS (
  SELECT {S.HOST} AS host, CAST(battery_condition AS STRING) AS cond
  FROM `{ds}.battery_daily_detail` WHERE computer_name IS NOT NULL AND {one}
),
mac AS (SELECT {S.HOST} AS host FROM `{ds}.device_daily_detail` WHERE computer_name IS NOT NULL AND {one} AND {S.MAC_ROW} GROUP BY host)
SELECT m.cond AS cond, COUNT(DISTINCT m.host) AS macs FROM m JOIN mac ON m.host = mac.host GROUP BY cond"""
    return sql, ["cond", "macs"]


def perf_value_stats():
    """How much the Mac readings of the performance categories vary: per key, number of readings, distinct values, quantiles and the share of the most common value (numbers only)."""
    sql = f"""WITH {S.mac_hosts_cte(ds)},
t AS (SELECT {S.HOST} AS host, CAST(performance_key AS STRING) AS k, SAFE_CAST(performance_value AS FLOAT64) AS v
      FROM `{ds}.device_performance_category_daily_detail` WHERE computer_name IS NOT NULL AND {S.day_list(SAMPLE)}),
j AS (SELECT t.host AS host, t.k AS k, t.v AS v FROM t JOIN dev ON t.host = dev.host)
SELECT k, COUNT(*) AS rows_n, COUNTIF(v IS NOT NULL) AS numeric_rows, APPROX_COUNT_DISTINCT(v) AS distinct_values, MIN(v) AS vmin, MAX(v) AS vmax,
       APPROX_QUANTILES(v, 10)[SAFE_OFFSET(1)] AS p10, APPROX_QUANTILES(v, 10)[SAFE_OFFSET(5)] AS p50, APPROX_QUANTILES(v, 10)[SAFE_OFFSET(9)] AS p90,
       APPROX_TOP_COUNT(CAST(v AS STRING), 1)[SAFE_OFFSET(0)].value AS top_value, APPROX_TOP_COUNT(CAST(v AS STRING), 1)[SAFE_OFFSET(0)].count AS top_count
FROM j GROUP BY k"""
    return sql, ["k", "rows_n", "numeric_rows", "distinct_values", "vmin", "vmax", "p10", "p50", "p90", "top_value", "top_count"]


JOBS = {
    "perf_value_stats": perf_value_stats(),
    "kv_perf_key": kv("device_performance_category_daily_detail", "performance_key", S.day_list(SAMPLE)),
    "kv_perf_status": kv("device_performance_category_daily_detail", "health_status", S.day_list(SAMPLE)),
    "kv_perf_event": kv("device_performance_event_daily_summary", "event_category", S.day_list(SAMPLE)),
    "kv_event_details": kv("event_details_daily_log", "event_category", S.day_list(SAMPLE)),
    "kv_app_metric": kv("application_performance_daily_summary", "metric_name", S.day_list(SAMPLE)),
    "kv_top_process": kv("top_process_metric_daily_detail", "metric_category", S.day_list(SAMPLE)),
    "kv_adapter_type": kv("network_adapter_daily_detail", "adapter_type", S.day_list(SAMPLE)),
    "kv_disk_metric": kv("device_disk_latency_daily_detail", "metric_type", S.day_list(LATE)),
    "evidence_regex": evidence(),
    "evidence_split": evidence(SPLIT_PATTERNS),
    "evidence_split2": evidence(SPLIT2_PATTERNS),
    "composition": composition(),
    "battery_values": battery_values(),
}

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "plan"
    names = sys.argv[2:] or list(JOBS)
    if mode == "plan":
        tot = 0
        for n in names:
            sql, exp = JOBS[n]
            try:
                tot += bqx.dry(sql, f"b8_{n}")
            except Exception as e:      # noqa: BLE001
                print(f"  PLAN FAILED {n}: {bqx.scrub(e)[:500]}")
        print(f"plan total {tot / 1e9:,.1f} GB = ${bqx.cost_usd(tot):.2f}; spent so far ${bqx.totals()['usd']:.3f}")
    else:
        for n in names:
            sql, exp = JOBS[n]
            try:
                bqx.run(sql, f"b8_{n}", exp)
            except bqx.NeedApproval as e:
                print("  STOP, approval needed:", e)
                break
            except Exception as e:      # noqa: BLE001
                print(f"  {n}: {type(e).__name__}: {bqx.scrub(e)[:700]}")
        print("totals so far:", bqx.totals())
