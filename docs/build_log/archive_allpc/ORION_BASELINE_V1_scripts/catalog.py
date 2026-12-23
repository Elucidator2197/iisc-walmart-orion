"""ORION_BASELINE_V1 catalogue: the daily tables and the readings read from them (unit, kind, area, plain name for first-time readers).

One entry per table: globs of week files (only weeks up to W37 are ever opened), the readings (column, plain name, one-line meaning, unit, kind, area, shown_in_main_table), and the fleet measures of part 4.
kind: level (continuous), count (non-negative whole numbers per day), score (0-100 Orion score), status (small whole number code).
Labels and meanings of the model inputs come from docs/build_log/ISSUE_B2_INPUTS_PLAIN.csv (base_reading_label, base_reading_meaning) unless a plain override is given here.
"""
from __future__ import annotations

import glob
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LAST_WEEK_FILE = 37                      # week files W38 and later are never opened
BASE_FIRST = "2026-05-25"                # baseline PC-days: Mon 25 May (W22) ...
BASE_LAST = "2026-09-13"                 # ... to Sun 13 Sep (end of W37); nothing after Fri 18 Sep is read at all
PRE_FIRST = "2026-05-23"                 # first pre-week day (Saturday 30 May - 7)
TEL_FIRST = "2026-04-17"                 # first day of the 43-day window of the first Saturday (eligibility)

AREAS = ["CPU", "Memory", "Disk", "Battery", "Network", "Crashes and errors", "Boot and logon", "Scores", "Uptime and reboots", "Other"]


def files(globs, hi=LAST_WEEK_FILE):
    out = []
    for g in globs:
        for f in sorted(glob.glob(str(ROOT / g))):
            b = os.path.basename(f)
            w = int(b[6:8]) if b.startswith("2026-W") and b[6:8].isdigit() else None
            if w is not None and w <= hi:
                out.append(f)
    return out


# (col, plain name, meaning, unit, kind, area, main)    unit text is the display unit
T = {}

T["telemetry"] = dict(
    globs=["data/store/fleet/telemetry/2026-W*.parquet"], source="telemetry (built from the raw Orion tables device_performance_daily_summary, device_daily_detail, device_performance_event_daily_summary, application_crash_daily_log)",
    cols=[
        ("perf_score", "Orion performance score", "Orion's overall health score of the PC for the day; 100 is best", "score 0-100", "score", "Scores", True),
        ("cpu_util", "CPU use", "average share of the processor in use during the day", "%", "level", "CPU", True),
        ("cpu_kernel", "CPU kernel time", "average share of the processor spent inside the operating system itself", "%", "level", "CPU", True),
        ("mem_util", "Memory use", "average share of the installed memory in use during the day", "%", "level", "Memory", True),
        ("disk_pct", "Disk used", "share of the main disk that is full", "%", "level", "Disk", True),
        ("disk_free", "Free disk space", "free space left on the main disk", "GB", "level", "Disk", True),
        ("uptime", "Uptime", "days since the last restart (under 1 day is read as 0.5)", "days", "level", "Uptime and reboots", True),
        ("event_total", "Orion events, all kinds", "problems Orion matched on the PC that day, all categories added up", "count per day", "count", "Crashes and errors", True),
        ("event_netlat", "Slow-network events (daily summary)", "Orion 'slow network response' matches that day", "count per day", "count", "Network", True),
        ("event_appcrash", "Application-crash events (daily summary)", "Orion 'application crash' matches that day", "count per day", "count", "Crashes and errors", True),
        ("event_mem", "Memory events (daily summary)", "Orion 'memory' problem matches that day", "count per day", "count", "Memory", True),
        ("event_netoutage", "Network-outage events (daily summary)", "Orion 'network outage' matches that day", "count per day", "count", "Network", True),
        ("crash_count", "Application crashes", "program crashes logged that day, all programs added up", "count per day", "count", "Crashes and errors", True),
    ],
    derived=[("disk_free_pct", "Free disk space (share)", "share of the main disk that is still free (100 minus disk used)", "%", "level", "Disk", True, "100 - disk_pct")],
)

T["events"] = dict(
    globs=["data/store/fleet/extra/d3_events__events_daily/2026-W*.parquet"], source="d3_events (count of rows of event_details_daily_log per category, per PC and day)",
    cols=[
        ("ev_process_network_latency", "Slow-network events", "Orion event records 'process network latency' that day", "count per day", "count", "Network", True),
        ("ev_app_crash", "Application-crash events", "Orion event records 'application crash' that day", "count per day", "count", "Crashes and errors", True),
        ("ev_memory", "Memory events", "Orion event records 'memory' that day", "count per day", "count", "Memory", True),
        ("ev_wifi_signal", "Wi-Fi signal events", "Orion event records 'Wi-Fi signal' (weak signal) that day", "count per day", "count", "Network", True),
        ("ev_network_outage", "Network-outage events", "Orion event records 'network outage' that day", "count per day", "count", "Network", True),
        ("ev_cpu", "CPU events", "Orion event records 'CPU' (processor overload) that day", "count per day", "count", "CPU", True),
        ("ev_disk_capacity", "Disk-capacity events", "Orion event records 'disk capacity' (disk nearly full) that day", "count per day", "count", "Disk", True),
        ("ev_disk_latency", "Disk-latency events", "Orion event records 'disk latency' (slow disk) that day", "count per day", "count", "Disk", True),
        ("ev_boot_time", "Slow-boot events", "Orion event records 'boot time' that day", "count per day", "count", "Boot and logon", True),
        ("ev_logon_time", "Slow-logon events", "Orion event records 'logon time' that day", "count per day", "count", "Boot and logon", True),
        ("ev_system_crash", "System-crash events", "Orion event records 'system crash' (blue screen) that day", "count per day", "count", "Crashes and errors", True),
        ("ev_rows", "Orion event records, all", "all Orion event records of the PC that day", "count per day", "count", "Crashes and errors", True),
        ("ev_no_results", "Event records with no category", "records holding the '[no results]' marker", "count per day", "count", "Other", False),
        ("ev_other_text", "Event records, other category", "records whose category is none of the named ones", "count per day", "count", "Other", False),
    ],
)

_SE = "Windows event log (System and Storage logs); Windows and VM only"
T["system_events"] = dict(
    globs=["data/store/fleet/extra/d3_system_events__system_events_daily/2026-W*.parquet"], source="d3_system_events (count of rows of system_events_daily_log per level and event number)",
    cols=[
        ("all_critical", "Windows log: Critical entries", "Windows event-log entries of level Critical that day", "count per day", "count", "Crashes and errors", True),
        ("all_error", "Windows log: Error entries", "Windows event-log entries of level Error that day", "count per day", "count", "Crashes and errors", True),
        ("all_warning", "Windows log: Warning entries", "Windows event-log entries of level Warning that day", "count per day", "count", "Crashes and errors", True),
        ("all_information", "Windows log: Information entries", "Windows event-log entries of level Information that day", "count per day", "count", "Other", False),
        ("system_error", "Windows System log: Error entries", "Error entries in the System log that day", "count per day", "count", "Crashes and errors", True),
        ("system_warning", "Windows System log: Warning entries", "Warning entries in the System log that day", "count per day", "count", "Crashes and errors", False),
        ("storage_error", "Windows Storage log: Error entries", "Error entries in the Storage log (disk and storage driver) that day", "count per day", "count", "Disk", True),
        ("sys_rows", "Windows System log: all entries", "number of entries in the System log that day", "count per day", "count", "Other", False),
        ("evid_41", "Unexpected restart (event 41)", "Kernel-Power critical entry: the PC restarted without a clean shutdown", "count per day", "count", "Uptime and reboots", True),
        ("evid_19", "Windows Update installed (event 19)", "WindowsUpdateClient: an update was installed", "count per day", "count", "Other", True),
        ("evid_20", "Windows Update failed (event 20)", "WindowsUpdateClient error: an update failed to install", "count per day", "count", "Crashes and errors", True),
        ("evid_1010", "Device driver loaded (event 1010)", "Kernel-PnP information: a device driver was loaded", "count per day", "count", "Other", True),
        ("evid_219", "Driver failed to load (event 219)", "Kernel-PnP warning: a driver could not be loaded for a device", "count per day", "count", "Crashes and errors", True),
        ("evid_17", "Hardware error corrected (event 17)", "WHEA-Logger warning: the hardware reported a corrected error", "count per day", "count", "Crashes and errors", True),
        ("evid_37", "Processor speed limited (event 37)", "Kernel-Processor-Power warning: processor running slower than its rated speed", "count per day", "count", "CPU", True),
        ("evid_7026", "Boot driver failed (event 7026)", "Service Control Manager: a boot-start driver did not load", "count per day", "count", "Boot and logon", True),
        ("evid_20003", "Device driver service added (event 20003)", "UserPnp: a driver service was added", "count per day", "count", "Other", True),
        ("evid_0", "Sensor error (event 0)", "'Sensor' source error entry", "count per day", "count", "Crashes and errors", True),
        ("evid_13", "ACPI error (event 13)", "ACPI error entry (power / hardware management)", "count per day", "count", "Crashes and errors", True),
        ("evid_10111", "User-mode driver crashed (event 10111)", "DriverFrameworks-UserMode critical: a user-mode driver stopped", "count per day", "count", "Crashes and errors", True),
        ("evid_10110", "User-mode driver started (event 10110)", "DriverFrameworks-UserMode: a user-mode driver host process was started", "count per day", "count", "Other", True),
        ("evid_4101", "Display driver recovered (event 4101)", "Display warning: the video driver stopped responding and recovered", "count per day", "count", "Crashes and errors", True),
        ("evid_507", "Storage diagnostic error 507", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_500", "Storage diagnostic error 500", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_501", "Storage diagnostic error 501", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_502", "Storage diagnostic error 502", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_503", "Storage diagnostic error 503", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_504", "Storage diagnostic error 504", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_505", "Storage diagnostic error 505", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_506", "Storage diagnostic error 506", "StorDiag error entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_510", "Storage diagnostic entry 510", "StorDiag entry (disk / storage diagnostics)", "count per day", "count", "Disk", True),
        ("evid_86", "Event 86", "Windows event number 86 (source not checked in this project)", "count per day", "count", "Other", True),
        ("evid_18", "Event 18", "Windows event number 18 (source not checked in this project)", "count per day", "count", "Other", True),
    ],
)

T["battery"] = dict(
    globs=["data/features/addon_tables/backfill_vpn1__battery_daily/2026-W*.parquet", "data/features/addon_tables/orion_raw__battery_daily/2026-W*.parquet"], source="battery_daily_detail (one row per battery per day, reduced to one value per PC-day)", dedupe=True,
    cols=[
        ("bat_health_pct", "Battery health", "the battery's full-charge capacity as a share of its design capacity; 100 is like new", "%", "level", "Battery", True),
        ("bat_cycles", "Battery charge cycles", "how many times the battery has been fully charged and drained", "cycles", "level", "Battery", True),
    ],
)

T["hygiene"] = dict(
    globs=["data/features/addon_tables/backfill_vpn1__hygiene_daily/2026-W*.parquet", "data/features/addon_tables/orion_raw__hygiene_daily/2026-W*.parquet"], source="hygiene_checks_daily_summary (disk health checks; Windows and VM only)", dedupe=True,
    cols=[
        ("hyg_disk_errors", "Disk errors", "largest total-disk-error count over the day's disk health checks", "count", "count", "Disk", True),
        ("hyg_smart_errors", "Disk SMART errors", "largest SMART (disk self-test) error count over the day's checks", "count", "count", "Disk", True),
        ("hyg_bad_block_pct", "Disk bad blocks", "largest share of unreadable disk blocks over the day's checks", "%", "level", "Disk", True),
        ("hyg_noncompliant", "Non-compliant disk checks", "number of the day's disk hygiene checks with status Non-Compliant", "count per day", "count", "Disk", True),
    ],
)

T["wifi"] = dict(
    globs=["data/features/backfill_vpn2_tables/wireless_rows_daily/2026-W*.parquet"], source="wireless_network_daily_detail (Wi-Fi network records; only PCs that use Wi-Fi have rows)",
    cols=[
        ("wl_rows", "Wi-Fi records", "number of Wi-Fi network records of the PC that day", "count per day", "count", "Network", True),
        ("wl_ssids", "Wi-Fi networks seen", "number of different Wi-Fi network names seen that day", "count per day", "count", "Network", True),
        ("wl_signal_max", "Wi-Fi signal, strongest", "strongest Wi-Fi signal reading of the day; whole numbers 1 to 5, higher is stronger (inferred)", "signal level 1-5 (inferred)", "level", "Network", True),
        ("wl_signal_min", "Wi-Fi signal, weakest", "weakest Wi-Fi signal reading of the day; whole numbers 1 to 5 (inferred)", "signal level 1-5 (inferred)", "level", "Network", True),
        ("wl_signal_mean", "Wi-Fi signal, average", "average Wi-Fi signal reading of the day; 1 to 5 (inferred)", "signal level 1-5 (inferred)", "level", "Network", True),
        ("wl_signal_n", "Wi-Fi signal readings", "number of Wi-Fi records with a signal value that day", "count per day", "count", "Network", False),
    ],
)

_MAN = ["microsoft", "intel", "realtek", "cisco", "broadcom", "vmware", "mellanox", "asix", "nutanix", "fortinet", "displaylink", "mediatek", "qualcomm", "wwan", "dell", "hp", "marvell", "other", "missing"]
T["netadapter"] = dict(
    globs=["data/store/fleet/extra/d3_netadapter__netadapter_daily/2026-W*.parquet"], source="d3_netadapter (count of rows of network_adapter_daily_detail per PC and day, by adapter maker)",
    cols=[("adapters", "Network adapters", "number of network adapters (physical and virtual) the PC lists that day", "count", "count", "Network", True)]
    + [(f"man_{m}", f"Adapters made by {m}", f"number of the day's network adapters whose maker is {m}", "count", "count", "Network", False) for m in _MAN],
)

T["dhcp"] = dict(
    globs=["data/features/backfill_vpn2_tables/dhcp_daily/2026-W*.parquet"], source="dhcp_interface_daily_detail (Windows and VM only)",
    cols=[
        ("dh_interfaces", "Network interfaces with DHCP", "number of network interfaces with a DHCP record that day", "count", "count", "Network", True),
        ("dh_wifi", "Wi-Fi interfaces with DHCP", "number of those interfaces that are wireless", "count", "count", "Network", True),
        ("dh_ethernet", "Wired interfaces with DHCP", "number of those interfaces that are wired Ethernet", "count", "count", "Network", True),
    ],
)

T["crash"] = dict(
    globs=["data/features/backfill_vpn2_tables/crash_daily/2026-W*.parquet"], source="application_crash_daily_log (one row per crashing program per day, reduced to one value per PC-day)",
    cols=[
        ("cr_rows", "Crash-log records", "rows in the application crash log of the PC that day", "count per day", "count", "Crashes and errors", False),
        ("cr_total", "Application crashes (crash log)", "crashes of all programs added up (crash log)", "count per day", "count", "Crashes and errors", True),
        ("cr_max", "Crashes of the worst program", "crash count of the program that crashed most that day", "count per day", "count", "Crashes and errors", True),
        ("cr_processes", "Programs that crashed", "number of different programs that crashed that day", "count per day", "count", "Crashes and errors", True),
    ],
)

T["topproc"] = dict(
    globs=["data/features/backfill_vpn2_tables/top_process_metric_daily_detail/2026-W*.parquet"], source="top_process_metric_daily_detail (the busiest processes of the day by CPU kernel time)",
    cols=[
        ("n_processes", "Busy processes listed", "number of different processes in the day's top list", "count", "count", "CPU", False),
        ("metric_max", "Busiest process (kernel CPU)", "CPU kernel time of the busiest process of the day", "% of CPU", "level", "CPU", True),
        ("metric_mean", "Average busy process (kernel CPU)", "average CPU kernel time of the listed processes", "% of CPU", "level", "CPU", True),
        ("metric_sum", "All busy processes (kernel CPU)", "CPU kernel time of the listed processes added up", "% of CPU", "level", "CPU", True),
    ] + [(f"metric_top{i}", f"Fleet's no. {i} process (kernel CPU)", f"CPU kernel time of the process that is no. {i} over the whole fleet, 0 if not listed", "% of CPU", "level", "CPU", False) for i in range(1, 11)],
)

T["appperf"] = dict(
    globs=["data/store/fleet/extra/d3_app_perf__app_perf_daily/2026-W*.parquet"], source="d3_app_perf (aggregate of application_performance_daily_summary per PC and day)",
    cols=[
        ("app_crashes_rows", "Programs with a crash reading", "number of programs with a crash-count reading that day", "count", "count", "Crashes and errors", False),
        ("app_crashes_max", "Crashes of the worst program (app table)", "crash count of the program that crashed most that day", "count per day", "count", "Crashes and errors", True),
        ("app_crashes_mean", "Crashes per program (app table)", "mean crash count over programs with a reading", "count per day", "level", "Crashes and errors", False),
        ("app_crashes_sum", "Application crashes (app table)", "crashes of all programs added up (application performance table)", "count per day", "count", "Crashes and errors", True),
        ("app_cpu_rows", "Programs with a CPU reading", "number of programs with an average-CPU reading that day", "count", "count", "CPU", False),
        ("app_cpu_max", "CPU of the hungriest program", "highest average CPU of one program that day", "% of CPU", "level", "CPU", True),
        ("app_cpu_mean", "CPU per program", "mean of the programs' average CPU", "% of CPU", "level", "CPU", False),
        ("app_mem_rows", "Programs with a memory reading", "number of programs with an average-memory reading that day", "count", "count", "Memory", False),
        ("app_mem_max", "Memory of the hungriest program", "highest average memory of one program that day (unit not documented)", "memory units (not documented)", "level", "Memory", True),
        ("app_mem_mean", "Memory per program", "mean of the programs' average memory (unit not documented)", "memory units (not documented)", "level", "Memory", False),
        ("app_other_rows", "Programs with other readings", "number of programs with another reading type", "count", "count", "Other", False),
    ],
)

T["drverr"] = dict(
    globs=["data/features/backfill_vpn2_tables/driver_errors_daily/2026-W*.parquet"], source="device_driver_errors_daily_detail (Windows and VM only)",
    cols=[
        ("de_rows", "Driver records", "number of driver records of the PC that day", "count per day", "count", "Other", False),
        ("de_error_rows", "Drivers with an error", "drivers with a Device Manager error code above 0", "count per day", "count", "Crashes and errors", True),
        ("de_drivers", "Drivers listed", "number of different drivers listed that day", "count", "count", "Other", False),
        ("de_code_10", "Driver error 10", "device cannot start", "count per day", "count", "Crashes and errors", True),
        ("de_code_14", "Driver error 14", "device needs a restart to work", "count per day", "count", "Crashes and errors", True),
        ("de_code_22", "Driver error 22", "device is disabled", "count per day", "count", "Crashes and errors", True),
        ("de_code_24", "Driver error 24", "device is not present or not working", "count per day", "count", "Crashes and errors", True),
        ("de_code_28", "Driver error 28", "drivers for the device are not installed", "count per day", "count", "Crashes and errors", True),
        ("de_code_43", "Driver error 43", "Windows stopped the device because it reported problems", "count per day", "count", "Crashes and errors", True),
        ("de_code_other", "Driver error, other code", "records with another error code above 0", "count per day", "count", "Crashes and errors", True),
    ],
)

T["gpu"] = dict(
    globs=["data/store/fleet/extra/d3_gpu_disk__gpu_daily/2026-W*.parquet"], source="d3_gpu_disk gpu_daily (graphics card utilisation; Windows and VM only)",
    cols=[
        ("gpu_rows", "GPU records", "number of graphics-card records of the PC that day", "count", "count", "Other", False),
        ("gpus", "Graphics cards", "number of different graphics cards that day", "count", "count", "Other", False),
        ("avg_utilization_max", "GPU load, average (busiest card)", "highest, over the day's cards, of the card's average utilisation", "%", "level", "CPU", True),
        ("avg_utilization_mean", "GPU load, average (mean of cards)", "mean over the day's cards of the average utilisation", "%", "level", "CPU", False),
        ("min_utilization_max", "GPU load, minimum (busiest card)", "highest over the cards of the card's minimum utilisation", "%", "level", "CPU", False),
        ("max_utilization_max", "GPU load, peak (busiest card)", "highest over the cards of the card's peak utilisation", "%", "level", "CPU", True),
        ("max_utilization_mean", "GPU load, peak (mean of cards)", "mean over the cards of the peak utilisation", "%", "level", "CPU", False),
        ("sample_count_sum", "GPU samples, total", "number of utilisation samples of all cards added up", "count", "count", "Other", False),
    ],
)

T["perfevent"] = dict(
    globs=["data/features/backfill_vpn2_tables/perf_event_daily/2026-W*.parquet"], source="device_performance_event_daily_summary (Orion event match counts per category)", nan_days=["2026-06-07"],
    cols=[
        ("pe_rows", "Event categories reported", "number of event categories with a record that day", "count", "count", "Other", False),
        ("pe_netlat", "Slow-network matches", "largest match count in the category 'slow network response' (text bands read as their middle)", "count per day", "count", "Network", False),
        ("pe_appcrash", "Application-crash matches", "largest match count in the category 'application crash'", "count per day", "count", "Crashes and errors", False),
        ("pe_netoutage", "Network-outage matches", "largest match count in the category 'network outage'", "count per day", "count", "Network", False),
        ("pe_wifisignal", "Wi-Fi signal matches", "largest match count in the category 'Wi-Fi signal'", "count per day", "count", "Network", False),
        ("pe_mem", "Memory matches", "largest match count in the category 'memory'", "count per day", "count", "Memory", False),
        ("pe_cpu", "CPU matches", "largest match count in the category 'CPU'", "count per day", "count", "CPU", False),
        ("pe_boottime", "Boot-time matches", "largest match count in the category 'boot time'", "count per day", "count", "Boot and logon", False),
        ("pe_diskcap", "Disk-capacity matches", "largest match count in the category 'disk capacity'", "count per day", "count", "Disk", False),
        ("pe_logontime", "Logon-time matches", "largest match count in the category 'logon time'", "count per day", "count", "Boot and logon", False),
        ("pe_disklat", "Disk-latency matches", "largest match count in the category 'disk latency'", "count per day", "count", "Disk", False),
        ("pe_syscrash", "System-crash matches", "largest match count in the category 'system crash'", "count per day", "count", "Crashes and errors", False),
    ],
)

_CAT = [("boot_time", "boot time", "Boot and logon"), ("cpu", "CPU", "CPU"), ("app_crash", "application crash", "Crashes and errors"), ("disk_capacity", "disk capacity", "Disk"),
        ("disk_latency", "disk latency", "Disk"), ("logon_time", "logon time", "Boot and logon"), ("memory", "memory", "Memory"), ("network_outage", "network outage", "Network"),
        ("wifi_signal", "Wi-Fi signal", "Network"), ("system_crash", "system crash", "Crashes and errors"), ("process_network_latency", "process network latency", "Network")]
_pc_cols = []
for k, nm, ar in _CAT:
    _pc_cols.append((f"cat_{k}_score", f"Orion {nm} score", f"Orion's 0-100 score for the '{nm}' category of the PC that day; 100 is best", "score 0-100", "score", "Scores", True))
    _pc_cols.append((f"cat_{k}_status", f"Orion {nm} status", f"Orion's status code for the '{nm}' category (small whole number; coding not documented)", "status code", "status", "Scores", False))
    _pc_cols.append((f"cat_{k}_weight", f"Orion {nm} weight", f"how much the '{nm}' category counts in Orion's overall score", "weight", "level", "Scores", False))
T["perf_category"] = dict(
    globs=["data/store/fleet/extra/d3_perf_category__perf_category_daily/2026-W*.parquet"], source="d3_perf_category (device_performance_category_daily_detail: Orion's per-category scores)",
    cols=_pc_cols,
)


T["device_extra"] = dict(
    globs=["data/store/fleet/extra/d3_device_extra__device_extra_daily/2026-W*.parquet"], source="device_daily_detail (the device description table, numeric columns only; one snapshot row per PC per day)",
    cols=[
        ("primary_disk_total_space_gb", "Main disk size", "total size of the primary disk", "GB", "level", "Disk", True),
        ("primary_disk_free_space_gb", "Free disk space (device table)", "free space on the primary disk, from the device table", "GB", "level", "Disk", True),
        ("os_available_ram_gb", "Installed memory (usable)", "memory the operating system can use", "GB", "level", "Memory", True),
        ("last_reboot_days_ago", "Days since last reboot (device table)", "days between the day and the last reboot time recorded in the device table", "days", "level", "Uptime and reboots", True),
        ("last_online_days_ago", "Days since last online (device table)", "days between the day and the last time the PC was seen online", "days", "level", "Uptime and reboots", False),
    ],
    derived=[("disk_free_share", "Free disk space (share of main disk)", "free space as a share of the main disk, from the device table (free / total)", "%", "level", "Disk", True,
              "CASE WHEN primary_disk_total_space_gb > 0 THEN 100.0 * primary_disk_free_space_gb / primary_disk_total_space_gb END")],
)

# Part 4: fleet measures: (id, plain name, table, column or expression, how it is taken over the week, test, denominators note)
#   week statistic: 'median' (median of the week's days), 'mostdays' (share of days meeting the test above half), 'any' (at least one day), 'last' (last day of the week)
FLEET = [
    ("free_disk_5", "Free disk under 5%", "device_extra", "disk_free_share", "median", "< 5"),
    ("free_disk_10", "Free disk under 10%", "device_extra", "disk_free_share", "median", "< 10"),
    ("mem_90", "Memory use above 90% on most days", "telemetry", "mem_util", "mostdays", "> 90"),
    ("unclean", "At least one unexpected restart (event 41)", "system_events", "evid_41", "any", ">= 1"),
    ("appcrash", "At least one application crash", "telemetry", "crash_count", "any", ">= 1"),
    ("drverr", "At least one driver with an error", "drverr", "de_error_rows", "any", ">= 1"),
    ("battery80", "Battery health under 80%", "battery", "bat_health_pct", "median", "< 80"),
    ("uptime14", "Uptime over 14 days (last day of the week)", "telemetry", "uptime", "last", "> 14"),
    ("score_perf50", "Orion performance score under 50", "telemetry", "perf_score", "median", "< 50"),
    ("score_boot50", "Orion boot score under 50", "perf_category", "cat_boot_time_score", "median", "< 50"),
    ("score_logon50", "Orion logon score under 50", "perf_category", "cat_logon_time_score", "median", "< 50"),
    ("score_crash50", "Orion application-crash score under 50", "perf_category", "cat_app_crash_score", "median", "< 50"),
]

ISSUES11 = ["Slow / unresponsive", "Driver reinstall", "Component failure", "Windows OS issue", "Crash / blue screen / restart", "Disk space / storage",
            "Freezing / hanging", "Wi-Fi", "Boot / power", "Battery / charger", "Network connectivity"]
LEFT_OUT = ["PC whole-unit / hardware replacement", "Monitor / display / screen", "PC offline", "Memory (RAM)"]

ORDER = ["telemetry", "events", "system_events", "perf_category", "battery", "hygiene", "wifi", "netadapter", "dhcp", "crash", "topproc", "appperf", "drverr", "gpu", "perfevent", "device_extra"]
