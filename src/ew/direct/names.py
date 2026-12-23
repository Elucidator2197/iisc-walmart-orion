"""Plain-language meaning of an input column (for the lists of top inputs). Names are the frame's column names; no PC, user or ticket identifier is involved."""

from __future__ import annotations

import re
from typing import Dict

from ew.frame_v3b import settings as ST

SUMMARY = {"mean": "average over the 43 days", "min": "lowest value", "max": "highest value", "std": "day-to-day spread", "first": "first value in the window", "last": "latest value",
           "delta": "change from first to last value", "slope": "trend per day", "cusum": "cumulative shift from the window mean", "trend": "trend per day", "ndays": "number of days with a reading"}
CORE = {"perf_score": "performance score", "cpu_util": "CPU use", "cpu_kernel": "CPU use by the system (kernel)", "mem_util": "memory use", "disk_pct": "disk space used", "disk_free": "free disk space",
        "uptime": "time since the last restart", "event_total": "all performance events", "event_netlat": "network-latency events", "event_appcrash": "application-crash events", "event_mem": "memory events",
        "event_netoutage": "network-outage events", "crash_count": "crash count"}
TABLE = {"battery": "battery", "hygiene": "disk-health checks", "perf_summary": "performance summary", "wifi": "Wi-Fi", "netadapter": "network adapters", "dhcp": "DHCP", "crash": "application crashes",
         "topproc": "top processes", "appperf": "application performance", "drverr": "driver errors", "gpu": "graphics (GPU)", "perfevent": "performance events"}
COLUMN = {"bat_health_pct": "battery health (% of design capacity)", "bat_cycles": "battery charge cycles", "hyg_disk_errors": "disk errors in the hygiene check", "hyg_smart_errors": "SMART disk errors",
          "hyg_bad_block_pct": "bad-block share of the disk", "hyg_noncompliant": "non-compliant hygiene checks", "adapters": "number of network adapters", "dh_interfaces": "DHCP interfaces",
          "dh_wifi": "wireless DHCP interfaces", "dh_ethernet": "wired DHCP interfaces", "cr_rows": "crash records", "cr_total": "application crashes", "cr_max": "most crashes of one application", "cr_processes": "crashing applications",
          "n_rows": "top-process records", "n_processes": "processes listed", "metric_max": "highest top-process load", "metric_mean": "average top-process load", "metric_sum": "total top-process load",
          "de_rows": "driver-error records", "de_error_rows": "driver records with an error", "de_drivers": "drivers listed", "app_crashes_rows": "applications that crashed", "app_crashes_max": "most crashes of one application",
          "app_crashes_mean": "average crashes per application", "app_crashes_sum": "application crashes in all", "app_cpu_rows": "applications measured for CPU", "app_cpu_max": "highest application CPU use",
          "app_cpu_mean": "average application CPU use", "app_mem_rows": "applications measured for memory", "app_mem_max": "highest application memory use", "app_mem_mean": "average application memory use",
          "gpu_rows": "GPU records", "gpus": "number of GPUs", "gpu_names": "number of GPU types", "avg_utilization_max": "highest average GPU use", "avg_utilization_mean": "average GPU use",
          "min_utilization_max": "highest minimum GPU use", "min_utilization_mean": "average minimum GPU use", "max_utilization_max": "highest peak GPU use", "max_utilization_mean": "average peak GPU use",
          "sample_count_sum": "GPU samples in all", "sample_count_max": "most GPU samples", "periods": "GPU measuring periods", "pe_rows": "performance-event records", "pe_netlat": "network-latency events",
          "pe_appcrash": "application-crash events", "pe_netoutage": "network-outage events", "pe_wifisignal": "weak Wi-Fi-signal events", "pe_mem": "memory events", "pe_cpu": "CPU events", "pe_boottime": "slow-boot events",
          "pe_diskcap": "disk-capacity events", "pe_logontime": "slow-logon events", "pe_disklat": "disk-latency events", "pe_syscrash": "system-crash events", "hc_apps_days": "days with an application change",
          "hc_apps_names": "applications changed", "hc_apps_maxday": "most application changes on one day", "hc_drivers_days": "days with a driver change", "hc_drivers_names": "drivers changed",
          "hc_drivers_maxday": "most driver changes on one day", "wl_rows": "Wi-Fi records", "wl_ssids": "Wi-Fi networks seen", "wl_signal_max": "best Wi-Fi signal", "wl_signal_min": "worst Wi-Fi signal", "wl_signal_mean": "average Wi-Fi signal"}
EVENT = {"ev_process_network_latency": "process network-latency events", "ev_app_crash": "application-crash events", "ev_memory": "memory events", "ev_wifi_signal": "Wi-Fi-signal events", "ev_network_outage": "network-outage events",
         "ev_cpu": "CPU events", "ev_disk_capacity": "disk-capacity events", "ev_disk_latency": "disk-latency events", "ev_boot_time": "slow-boot events", "ev_logon_time": "slow-logon events", "ev_system_crash": "system-crash events",
         "ev_no_results": "event reports with no result", "ev_other_text": "event reports of other kinds", "ev_rows": "event records", "all_critical": "critical system log entries", "all_error": "error system log entries",
         "all_warning": "warning system log entries", "all_information": "information system log entries", "all_other_level": "other-level system log entries", "system_error": "System-log errors",
         "system_information": "System-log information entries", "sys_rows": "System-log records", "logs": "log types present"}


def _issues() -> Dict[int, str]:
    return {i: n for i, n in enumerate(ST.targets())}


def _split_summary(s: str):
    m = re.match(r"^(.*)_(mean|min|max|std|first|last|delta|slope|cusum|trend|ndays)$", s)
    return (m.group(1), m.group(2)) if m else (s, "")


def describe(col: str) -> str:
    """One line of plain words for an input column."""
    iss = _issues()
    if col.startswith("core__"):
        b, s = _split_summary(col[6:])
        return f"{CORE.get(b, b.replace('_', ' '))}: {SUMMARY.get(s, s)}"
    if col.startswith("ev__"):
        b, s = _split_summary(col[4:])
        return f"{EVENT.get(b, b.replace('_', ' '))} (D3 events): {SUMMARY.get(s, s)}"
    if col.startswith("se__"):
        b, s = _split_summary(col[4:])
        m = re.match(r"^evid_(\d+)$", b)
        what = f"Windows system event {m.group(1)}" if m else EVENT.get(b, b.replace("_", " "))
        return f"{what} (system events): {SUMMARY.get(s, s)}"
    if col.startswith("nw_"):
        t, rest = col[3:].split("__", 1)
        b, s = _split_summary(rest)
        what = COLUMN.get(b)
        if what is None:
            m = re.match(r"^man_(.*)$", b)
            what = f"network adapters made by {m.group(1).replace('_', ' ')}" if m else (f"driver error code {b[8:]}" if b.startswith("de_code_") else b.replace("_", " "))
        return f"{TABLE.get(t, t)}: {what}, {SUMMARY.get(s, s)}"
    if col.startswith("pf_model__"):
        return f"hardware model is {col[10:]}"
    if col.startswith("pf_chassis__"):
        return f"PC type (chassis) is {col[12:]}"
    if col.startswith("pf_mfr__"):
        return f"manufacturer is {col[8:] or 'not given'}"
    if col.startswith("pf_role__"):
        return f"device role is {col[9:]}"
    if col.startswith("pf_os__"):
        return f"operating system is {col[7:].replace('win', 'Windows ').replace('_', ' ')}"
    if col == "pf_first_seen_days":
        return "days since the PC was first seen"
    if col == "pf_ram_gb":
        return "memory (RAM) size in GB"
    if col == "pf_store_pc":
        return "store PC (1) or not (0)"
    if col == "pf_has_battery_reading":
        return "the PC reports a battery (1) or not (0)"
    m = re.match(r"^hx_n(\d+)d__(\d)$", col)
    if m:
        return f"{iss[int(m.group(2))]} tickets of this PC in the previous {m.group(1)} days"
    m = re.match(r"^hx_days_since__(\d|any)$", col)
    if m:
        return "days since the PC's last ticket of any kind" if m.group(1) == "any" else f"days since the PC's last {iss[int(m.group(1))]} ticket"
    m = re.match(r"^hx_open__(\d)$", col)
    if m:
        return f"the PC has a {iss[int(m.group(1))]} ticket open"
    m = re.match(r"^hx_last_issue__(\d)$", col)
    if m:
        return f"the PC's latest ticket was {iss[int(m.group(1))]}"
    m = re.match(r"^pr_(apps|drivers)__r(\d+)$", col)
    if m:
        return f"the {'application' if m.group(1) == 'apps' else 'driver'} ranked {m.group(2)} in how common it is on PCs is installed"
    return col.replace("_", " ")
