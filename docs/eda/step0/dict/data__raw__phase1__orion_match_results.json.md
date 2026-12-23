# data__raw__phase1__orion_match_results.json

- **Source id:** `data__raw__phase1__orion_match_results.json`  | **zone:** raw_phase1  | **format:** JSON
- **Files:** 1 (total 43.39 MB); modified 2026-09-01 .. 2026-09-01
- **Location:** `data/raw/phase1`
- **Computed by:** `scripts/b2_profile_other.py` (Python json walk; key names, types and counts only; run 2026-10-27)

## What one document / row is

Top-level types over files: object: 1

## Files

| file | size MB | top-level type | items at top | arrays of objects (path: items) |
|---|---:|---|---:|---|
| orion_match_results.json | 43.395 | object | 3 | `devices[].tables.device_daily_detail`: 10; `devices[].tables.device_performance_category_daily_detail`: 50; `devices[].tables.device_performance_event_daily_summary`: 20; `devices[].tables.device_daily_detail`: 10; `devices[].tables.device_performance_category_daily_detail`: 50; `devices[].tables.device_performance_event_daily_summary`: 20 |

## Key paths (union over files)

`[]` = array element. Types are counts of occurrences. Values are not shown.

| key path | occurrences | types | array length min..max | id-like name |
|---|---:|---|---|---|
| `<root>` | 1 | object:1 |  |  |
| `devices` | 1 | list:1 | 8815..8815 |  |
| `devices[]` | 300 | object:300 |  |  |
| `devices[].found_in_orion` | 300 | bool:300 |  |  |
| `devices[].hostname` | 300 | str:300 |  | yes |
| `devices[].incident_count` | 300 | int:300 |  | yes |
| `devices[].match_method` | 300 | str:77, null:223 |  |  |
| `devices[].opened_at` | 300 | str:300 |  |  |
| `devices[].resolved_name` | 300 | str:77, null:223 |  |  |
| `devices[].serial` | 300 | str:300 |  | yes |
| `devices[].tables` | 300 | object:300 |  |  |
| `devices[].tables.application_crash_daily_log` | 77 | object:77 |  |  |
| `devices[].tables.application_crash_daily_log.error` | 77 | str:77 |  |  |
| `devices[].tables.application_performance_daily_summary` | 77 | object:77 |  |  |
| `devices[].tables.application_performance_daily_summary.error` | 77 | str:77 |  |  |
| `devices[].tables.battery_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.battery_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.device_daily_detail` | 73 | list:73 | 3..10 | yes |
| `devices[].tables.device_daily_detail[]` | 712 | object:712 |  | yes |
| `devices[].tables.device_daily_detail[].computer_name` | 712 | str:712 |  | yes |
| `devices[].tables.device_daily_detail[].cpu` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].device_last_online_ts` | 712 | str:712 |  | yes |
| `devices[].tables.device_daily_detail[].device_last_reboot_ts` | 712 | str:712 |  | yes |
| `devices[].tables.device_daily_detail[].device_uptime_days` | 712 | str:712 |  | yes |
| `devices[].tables.device_daily_detail[].disk_free_space_gb` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].disk_total_space_gb` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].disk_used_percent` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].domain` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].load_date` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].model` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].operating_system` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].os_version` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].ram_gb` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].reboot_required` | 712 | str:712 |  |  |
| `devices[].tables.device_daily_detail[].serial_number` | 712 | str:712 |  | yes |
| `devices[].tables.device_driver_errors_daily_detail` | 77 | object:77 |  | yes |
| `devices[].tables.device_driver_errors_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.device_drivers_daily_detail` | 52 | list:52 | 20..20 | yes |
| `devices[].tables.device_drivers_daily_detail[]` | 1,040 | object:1,040 |  | yes |
| `devices[].tables.device_drivers_daily_detail[].computer_name` | 1,040 | str:1,040 |  | yes |
| `devices[].tables.device_drivers_daily_detail[].driver_date` | 1,040 | str:1,040 |  |  |
| `devices[].tables.device_drivers_daily_detail[].driver_name` | 1,040 | str:1,040 |  |  |
| `devices[].tables.device_drivers_daily_detail[].driver_version` | 1,040 | str:1,040 |  |  |
| `devices[].tables.device_drivers_daily_detail[].load_date` | 1,040 | str:1,040 |  |  |
| `devices[].tables.device_performance_category_daily_detail` | 21 | list:21 | 50..50 | yes |
| `devices[].tables.device_performance_category_daily_detail[]` | 1,050 | object:1,050 |  | yes |
| `devices[].tables.device_performance_category_daily_detail[].computer_name` | 1,050 | str:1,050 |  | yes |
| `devices[].tables.device_performance_category_daily_detail[].health_status` | 1,050 | str:1,050 |  |  |
| `devices[].tables.device_performance_category_daily_detail[].load_date` | 1,050 | str:1,050 |  |  |
| `devices[].tables.device_performance_category_daily_detail[].performance_key` | 1,050 | str:1,050 |  |  |
| `devices[].tables.device_performance_category_daily_detail[].performance_value` | 1,050 | str:1,050 |  |  |
| `devices[].tables.device_performance_daily_summary` | 77 | object:77 |  | yes |
| `devices[].tables.device_performance_daily_summary.error` | 77 | str:77 |  |  |
| `devices[].tables.device_performance_event_daily_summary` | 73 | list:73 | 3..20 | yes |
| `devices[].tables.device_performance_event_daily_summary[]` | 1,207 | object:1,207 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].computer_name` | 1,207 | str:1,207 |  | yes |
| `devices[].tables.device_performance_event_daily_summary[].event_category` | 1,207 | str:1,207 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].event_match_count` | 1,207 | str:1,207 |  |  |
| `devices[].tables.device_performance_event_daily_summary[].load_date` | 1,207 | str:1,207 |  |  |
| `devices[].tables.dhcp_interface_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.dhcp_interface_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.event_details_daily_log` | 77 | object:77 |  |  |
| `devices[].tables.event_details_daily_log.error` | 77 | str:77 |  |  |
| `devices[].tables.hygiene_checks_daily_summary` | 77 | object:77 |  |  |
| `devices[].tables.hygiene_checks_daily_summary.error` | 77 | str:77 |  |  |
| `devices[].tables.installed_application_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.installed_application_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.network_adapter_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.network_adapter_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.system_events_daily_log` | 77 | object:77 |  |  |
| `devices[].tables.system_events_daily_log.error` | 77 | str:77 |  |  |
| `devices[].tables.top_process_metric_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.top_process_metric_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].tables.wireless_network_daily_detail` | 77 | object:77 |  |  |
| `devices[].tables.wireless_network_daily_detail.error` | 77 | str:77 |  |  |
| `devices[].window` | 300 | str:300 |  |  |
| `found_in_orion` | 1 | int:1 |  |  |
| `total_devices` | 1 | int:1 |  |  |

## Anything odd

- nothing flagged by the automatic checks
- NOTE: table profile of array `devices` failed: ReadError: IOException: IO Error: Could not read from file "<project>/data/raw/phase1/orion_match_results.json": Invalid argument  LINE 1: ....json' AS __file FROM (SELECT unnest("devices") AS r FROM read_json('<project>/data...                 
