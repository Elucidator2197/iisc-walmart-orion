"""B9: is an Orion field already in the local data? By table and column NAME only (from b4_local_inventory.csv: the names found in the local folders; no value is read here).
A field is 'local' when its exact column name is held in a local folder that carries the same Orion table (RAW = data/raw/orion, FEAT = data/features, STORE = data/store/fleet and data/incoming),
or when the local data holds it in a derived form (a column of a local daily table that is made from it: the derived name is listed). The week range is the range of the week-named files of the folders where it is found.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Tuple

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INV = ROOT / "results" / "mac_signals_v1" / "_tmp" / "b4_local_inventory.csv"

R = "data/raw/orion/"
F = "data/features/"
ST = "data/store/fleet/"
X = ST + "extra/"

# Orion table -> local folders (root/folder) that hold some of its columns, by name
TABLE_FOLDERS: Dict[str, List[str]] = {
    "device_daily_detail": [R + "device_daily_detail", F + "backfill_vpn2_raw/device_daily_detail", F + "backfill_vpn2_tables/device_daily", R + "device_extra_daily", X + "d3_device_extra__device_extra_daily",
                            ST + "pcs.parquet", ST + "pcs_base.parquet", ST + "profile_history.parquet", ST + "telemetry", R + "core_readings_daily"],
    "battery_daily_detail": [R + "battery_daily_detail", F + "backfill_vpn1_raw/battery_daily_detail", F + "addon_tables/backfill_vpn1__battery_daily", F + "addon_tables/orion_raw__battery_daily", F + "fix_extra/part_0000.parquet"],
    "device_performance_daily_summary": [R + "device_performance_daily_summary", F + "backfill_vpn1_raw/device_performance_daily_summary", F + "backfill_vpn1_tables/device_performance_daily",
                                         F + "backfill_vpn2_raw/device_performance_daily_summary", F + "backfill_vpn2_tables/device_performance_daily", R + "perf_extra_daily", X + "d3_perf_extra__perf_extra_daily",
                                         R + "core_readings_daily", ST + "telemetry"],
    "application_crash_daily_log": [R + "application_crash_daily_log", F + "backfill_vpn2_tables/crash_daily", R + "core_readings_daily", ST + "telemetry"],
    "device_disk_latency_daily_detail": [R + "disk_latency_daily", X + "d3_gpu_disk__disk_latency_daily"],
    "device_performance_category_daily_detail": [R + "device_performance_category_daily_detail", R + "perf_category_daily", X + "d3_perf_category__perf_category_daily", F + "addons/frame_R1_dev__category_scores.parquet",
                                                 F + "fix_extra/part_0000.parquet"],
    "device_performance_event_daily_summary": [R + "device_performance_event_daily_summary", F + "backfill_vpn2_tables/perf_event_daily", R + "events_daily", X + "d3_events__events_daily"],
    "top_process_metric_daily_detail": [R + "top_process_metric_daily_detail", F + "backfill_vpn2_tables/top_process_metric_daily_detail"],
    "network_adapter_daily_detail": [R + "network_adapter_daily_detail", R + "netadapter_daily", F + "backfill_vpn2_tables/netadapter_daily", X + "d3_netadapter__netadapter_daily"],
    "event_details_daily_log": [R + "event_details_daily_log", R + "events_daily", F + "backfill_vpn2_tables/event_details_daily_log", X + "d3_events__events_daily"],
    "application_performance_daily_summary": [R + "application_performance_daily_summary", R + "app_perf_daily", R + "app_perf_by_app_daily", F + "backfill_vpn2_tables/application_performance_daily_summary",
                                              X + "d3_app_perf__app_perf_daily", X + "d3_app_perf_by_app__app_perf_by_app_daily"],
    "installed_application_daily_detail": [R + "installed_application_daily_detail", "data/incoming/fleet_names", F + "backfill_vpn2_tables/apps_snapshots.parquet"],
    "system_events_daily_log": [R + "system_events_daily_log", R + "system_events_daily", X + "d3_system_events__system_events_daily", F + "backfill_vpn2_tables/system_events_daily"],
    "hygiene_checks_daily_summary": [R + "hygiene_checks_daily_summary", F + "backfill_vpn1_raw/hygiene_checks_daily_summary", F + "addon_tables/backfill_vpn1__hygiene_daily", F + "addon_tables/orion_raw__hygiene_daily"],
    "wireless_network_daily_detail": [R + "wireless_network_daily_detail", F + "backfill_vpn2_tables/wireless_daily", F + "backfill_vpn2_tables/wireless_rows_daily"],
    "dhcp_interface_daily_detail": [R + "dhcp_interface_daily_detail", F + "backfill_vpn2_tables/dhcp_daily"],
    "gpu_utilization_daily_detail": [R + "gpu_daily", X + "d3_gpu_disk__gpu_daily", F + "backfill_vpn2_tables/gpu_daily_tail"],
    "device_drivers_daily_detail": [R + "device_drivers_daily_detail", R + "driver_class_daily", X + "d3_drivers__driver_class_daily", "data/incoming/fleet_names"],
    "device_driver_errors_daily_detail": [R + "device_driver_errors_daily_detail", F + "backfill_vpn2_tables/driver_errors_daily"],
    "intune_mdm_certificate_status_daily_detail": [R + "intune_cert_daily", X + "d3_intune_profile__intune_cert_daily"],
    "user_profile_daily_detail": [R + "user_profile_daily", X + "d3_intune_profile__user_profile_daily"],
    "slowness_predictions_daily": [R + "slowness_predictions", X + "d3_predictions__slowness_predictions"],
    "slowness_tanium_targets_daily": [R + "slowness_tanium_targets", X + "d3_targets__slowness_tanium_targets"],
    "stability_predictions_daily": [R + "stability_predictions", X + "d3_predictions__stability_predictions"],
    "stability_tanium_targets_daily": [R + "stability_tanium_targets", X + "d3_targets__stability_tanium_targets"],
    "remediation_action_log": [R + "remediation_actions", X + "d3_remediation__remediation_actions"],
    "storage_predictions_daily": [R + "storage_predictions", X + "d3_predictions__storage_predictions", F + "addons/frame_R1_smoke__orion_storage_predictions.parquet"],
    "tanium_targets_daily": [R + "tanium_targets", X + "d3_targets__tanium_targets"],
}

# Orion column -> the local column(s) that are made from it (derived form), by name
DERIVED: Dict[Tuple[str, str], List[str]] = {
    ("device_daily_detail", "device_last_reboot_ts"): ["last_reboot_days_ago"],
    ("device_daily_detail", "device_last_online_ts"): ["last_online_days_ago"],
    ("device_daily_detail", "os_install_date"): ["os_install_days_ago"],
    ("device_daily_detail", "device_first_seen_ts"): ["first_seen_days_ago"],
    ("device_daily_detail", "bios_release_date"): ["bios_release_days_ago"],
    ("device_daily_detail", "last_managed_reboot_triggered_ts"): ["managed_reboot_days_ago"],
    ("battery_daily_detail", "battery_cycle_count"): ["bat_cycles"],
    ("battery_daily_detail", "capacity_remaining"): ["bat_health_pct"],
    ("device_disk_latency_daily_detail", "latency_ms"): ["lat_read_latency_avg_max", "lat_write_latency_avg_max"],
    ("device_disk_latency_daily_detail", "metric_type"): ["lat_read_latency_*", "lat_write_latency_*"],
    ("device_disk_latency_daily_detail", "disk"): ["disks"],
    ("device_performance_category_daily_detail", "performance_key"): ["cat_*_score", "cat_*_status", "cat_*_weight"],
    ("device_performance_category_daily_detail", "performance_value"): ["cat_*_score"],
    ("device_performance_category_daily_detail", "health_status"): ["cat_*_status"],
    ("device_performance_event_daily_summary", "event_category"): ["pe_*", "ev_*"],
    ("device_performance_event_daily_summary", "event_match_count"): ["pe_*", "ev_*"],
    ("event_details_daily_log", "event_category"): ["ev_*", "n_categories"],
    ("application_crash_daily_log", "crash_count"): ["cr_total", "cr_max", "crash_count"],
    ("application_crash_daily_log", "process_name"): ["cr_processes"],
    ("top_process_metric_daily_detail", "metric"): ["metric_max", "metric_mean", "metric_top1"],
    ("top_process_metric_daily_detail", "metric_category"): ["n_categories"],
    ("top_process_metric_daily_detail", "process_name"): ["n_processes"],
    ("network_adapter_daily_detail", "adapter_manufacturer"): ["man_*"],
    ("network_adapter_daily_detail", "adapter_speed"): ["na_speed_max", "na_speed_unknown"],
    ("network_adapter_daily_detail", "adapter_name"): ["adapters"],
    ("application_performance_daily_summary", "metric_value"): ["app_crashes_*", "app_cpu_*", "app_mem_*", "cpu_max", "mem_max"],
    ("application_performance_daily_summary", "metric_name"): ["app_crashes_*", "app_cpu_*", "app_mem_*"],
    ("application_performance_daily_summary", "application_name"): ["app_*_crash", "app_*_cpu", "app_*_mem", "n_apps"],
    ("installed_application_daily_detail", "application_name"): ["name"],
    ("installed_application_daily_detail", "application_version"): ["version"],
    ("intune_mdm_certificate_status_daily_detail", "days_remaining"): ["days_remaining_min", "days_remaining_max", "days_remaining_mean"],
    ("intune_mdm_certificate_status_daily_detail", "status"): ["status_valid", "status_expired", "status_missing"],
    ("intune_mdm_certificate_status_daily_detail", "has_private_key"): ["has_private_key_true", "has_private_key_false"],
    ("intune_mdm_certificate_status_daily_detail", "store_location"): ["store_location_localmachine"],
    ("intune_mdm_certificate_status_daily_detail", "store_name"): ["store_name_my"],
    ("user_profile_daily_detail", "cache_size_bytes"): ["cache_size_bytes_max", "cache_size_bytes_mean", "cache_size_bytes_sum"],
    ("user_profile_daily_detail", "staleness_days"): ["staleness_days_max", "staleness_days_mean"],
    ("hygiene_checks_daily_summary", "check_type"): ["hyg_*"],
    ("hygiene_checks_daily_summary", "status"): ["hyg_*"],
    ("device_performance_daily_summary", "avg_memory_utilization"): ["mem_util"],
    ("device_performance_daily_summary", "avg_cpu_utilization"): ["cpu_util"],
    ("device_performance_daily_summary", "memory_pressure_avg"): ["mem_pressure"],
}


def load_inventory() -> Dict[str, Dict[str, object]]:
    inv = {}
    for r in csv.DictReader(open(INV, encoding="utf-8")):
        key = f"{r['root']}/{r['folder']}"
        inv[key] = {"cols": set(r["columns"].split(";")) if r["columns"] else set(), "first": r["first_week"], "last": r["last_week"], "files": r["n_files"]}
    return inv


_INV = None


def status(table: str, column: str) -> Dict[str, object]:
    """Local status of (table, column) by name."""
    global _INV
    if _INV is None:
        _INV = load_inventory()
    exact, weeks = [], []
    for fk in TABLE_FOLDERS.get(table, []):
        e = _INV.get(fk)
        if e and column in e["cols"]:
            exact.append(fk)
            if e["first"]:
                weeks += [e["first"], e["last"]]
    derived = []
    for pat in DERIVED.get((table, column), []):
        for fk in TABLE_FOLDERS.get(table, []):
            e = _INV.get(fk)
            if not e:
                continue
            hit = [c for c in e["cols"] if (c == pat) or ("*" in pat and _glob(pat, c))]
            if hit:
                derived.append(f"{pat} in {fk.split('/', 2)[-1]}")
                if e["first"]:
                    weeks += [e["first"], e["last"]]
                break
    anywhere = [k for k, e in _INV.items() if column in e["cols"] and k not in exact]
    raw = [k for k in exact if k.startswith("data/raw/") or k.startswith("data/features/backfill") or k.startswith("data/features/addon")]
    return {
        "local_by_name": bool(exact),
        "local_where": "; ".join(k.replace("data/raw/orion/", "raw:").replace("data/features/", "features:").replace("data/store/fleet/", "store:").replace("data/incoming/", "incoming:") for k in exact[:6]),
        "local_derived_as": "; ".join(derived[:4]),
        "local_weeks": f"{min(weeks)}..{max(weeks)}" if weeks else "",
        "same_name_in_other_local_table": len(anywhere) > 0 and not exact,
        "in_raw_or_features": any(k.startswith("data/raw/") or k.startswith("data/features/") for k in exact),
    }


def _glob(pat: str, s: str) -> bool:
    import fnmatch
    return fnmatch.fnmatch(s, pat)
