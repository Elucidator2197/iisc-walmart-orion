# What Orion holds for Macs, in BigQuery (counts only)

Prepared 1 Nov 2026 for the project owner; to be copied by hand to `docs/build_log/`. Company data only, read only: SELECT queries with GROUP BY and COUNT / AVG / APPROX_COUNT_DISTINCT, run on the VPN. Nothing was created, exported or copied in BigQuery; no device name, serial number, user name, IP or MAC address, ticket number or ticket text was selected or is written here. Dates: 2026-04-17 to 2026-09-06 only. The BigQuery project and dataset names are left out of this file on purpose (the project's own build log leaves them out); the dataset is the one named in the BigQuery settings of the earlier pulls (backfill_vpn1 and backfill_vpn2 used it), 28 views. The scripts and the aggregate result files (counts only) behind every number are in `_mac_check/` in the workspace; they are not part of this file.

## Summary

- **In short.** Of the 22 tables that have rows in the range, 12 hold daily Mac readings (median 43 of 43 days in a 43-day window), 3 are lists of flagged devices that include some Macs, and 7 hold Windows PCs only. No table is Mac-only, and the back-fill queries did not filter on the operating system, so the local data was not pulled for Windows PCs only (check 4).
- **Macs are in the source.** 43,736 Macs (and 29 short host names that carry both a macOS and a Windows OS name) against 362,928 Windows PCs have a row in the device table in the date range: Macs are 10.8% of the devices. They are marked by `device_daily_detail.operating_system` = `macOS`, `manufacturer` = `Apple` and a `model` such as `Mac16,7`.
- **Mac coverage matches the registry** (Macs with 7 or more days are at least 80% of the registry's Macs in every window where Windows PCs have rows): 12 of 22 tables: `application_crash_daily_log`, `application_performance_daily_summary`, `battery_daily_detail`, `device_daily_detail`, `device_disk_latency_daily_detail`, `device_performance_category_daily_detail`, `device_performance_daily_summary`, `device_performance_event_daily_summary`, `event_details_daily_log`, `installed_application_daily_detail`, `network_adapter_daily_detail`, `top_process_metric_daily_detail`. In these tables Macs report almost every day: median 43 of 43 days, and about 97% of the registry's Macs have 7 or more days (E / L).
- **Partial:** `remediation_action_log`, `storage_predictions_daily`, `tanium_targets_daily` (lists of flagged devices or very recent actions, not daily readings of the fleet).
- **No Mac rows in the date range** (Windows PCs have them): `device_driver_errors_daily_detail`, `device_drivers_daily_detail`, `dhcp_interface_daily_detail`, `gpu_utilization_daily_detail`, `hygiene_checks_daily_summary`, `system_events_daily_log`, `wireless_network_daily_detail`. Checked on all 143 days of the range: window E (43 days), the 55 days between the windows, window L (43 days) and the last 2 days, with 0 Mac devices in each period (check 2d). The six tables that start after the range (`intune_mdm_certificate_status_daily_detail`, `slowness_predictions_daily`, `slowness_tanium_targets_daily`, `stability_predictions_daily`, `stability_tanium_targets_daily`, `user_profile_daily_detail`) have 0 rows over the range for every device class.
- **Back-fill pull SQL:** no operating-system, platform, manufacturer or model filter in any query of backfill_vpn1 or backfill_vpn2; the rows are filtered on dates and `computer_name IS NOT NULL` only. The one Windows-specific clause is the log-name filter of the system-events pull (check 4).
- **Scanned:** 889.6 GB billed over 73 queries (each dry-run first; the largest was 154.3 GB, under the 200 GB cap): about **$5.06** at on-demand $6.25 per TiB ($5.56 at the project's $6.25 per 10^12 bytes).

### Overview by kind of reading

| Kind of reading | Table | Macs (7+ days as share of registry, E / L) | What the Mac rows hold |
| :--- | :--- | :--- | :--- |
| CPU, memory, disk size and free space, uptime | `device_daily_detail` | yes (96.9% / 97.2%) | CPU, RAM, disk total / free / used, uptime and reboot columns are 99.9% or more usable for Macs. Empty for Macs: `domain`, `bios_version`, `os_release_id`, provisioning columns, TPM and Windows 11 columns, RAM slot columns, `country`, `device_role_type`; `hardware_model` is filled for Macs only from the late window |
| CPU and memory use (daily summary) | `device_performance_daily_summary` | yes (96.9% / 97.2%) | average CPU, kernel CPU, memory use and overall score are 96% to 98% usable (Windows 96%); queue length, interrupt and DPC columns are empty for Macs; `memory_pressure_*` (5 columns) is filled for Macs only (98%); the two `max_cpu_*` utilisation columns are filled only in the late window (Macs and Windows alike) |
| Disk health (SMART, hygiene checks) | `hygiene_checks_daily_summary` | no Mac rows (all 143 days) | Windows PCs only (check 2d) |
| Disk latency | `device_disk_latency_daily_detail` | yes (– / 95.0%) | table starts 2026-08-12; 96.9% usable for Macs |
| Battery | `battery_daily_detail` | yes (96.9% / 97.2%) | all 11 columns 99.6% or more usable for Macs; capacity and cycle columns are 34% usable for Windows; `battery_condition` is filled for Macs only |
| Network: adapters | `network_adapter_daily_detail` | yes (96.9% / 97.2%) | 10 of 11 columns filled; `adapter_speed` is 1% usable for Macs (91% to 93% for Windows); 2.2 rows per Mac-day (Windows 4.0) |
| Network: DHCP | `dhcp_interface_daily_detail` | no Mac rows (all 143 days) | Windows PCs only (check 2d) |
| Network: Wi-Fi | `wireless_network_daily_detail` | no Mac rows (all 143 days) | Windows PCs only (check 2d) |
| GPU | `gpu_utilization_daily_detail` | no Mac rows (all 143 days) | Windows PCs only (check 2d) |
| Application crashes | `application_crash_daily_log` | yes (96.9% / 97.2%) | Macs have a row on a median of 43 of 43 days, but only 27% of the late-window rows carry a process name and a count (Windows 31%; early window Mac 29%, Windows 49%); the rest are placeholders |
| Application performance | `application_performance_daily_summary` | yes (96.9% / 97.2%) | 99.7% usable (Windows 99.9%); 36.3 rows per Mac-day (Windows 34.5) |
| Events: Orion event details | `event_details_daily_log` | yes (96.9% / 97.2%) | `event_category` 91% and `event_evidence` 89% usable (Windows 84% to 90% and 82% to 89%); 82 rows per Mac-day (Windows 62) |
| Events: performance events | `device_performance_event_daily_summary` | yes (96.9% / 97.2%) | `event_category` 98.5% to 98.8% usable (Windows 87% to 89%); 3.3 rows per Mac-day (Windows 1.7) |
| Events: OS event log | `system_events_daily_log` | no Mac rows (all 143 days) | Windows PCs only (check 2d); the `log_name` values are Windows channels only (check 4) |
| Drivers and driver errors | `device_drivers_daily_detail`, `device_driver_errors_daily_detail` | no Mac rows (all 143 days), in each | Windows PCs only in either (check 2d) |
| Installed software | `installed_application_daily_detail` | yes (98.0% / 105.1%) | `application_name` and `application_vendor` 100% usable, `application_version` 93.5%; 198 rows per Mac-day (Windows 153); the table also lists about 107,000 hosts a day that the device table does not know (not Macs, see the notes under check 2) |
| Performance categories | `device_performance_category_daily_detail` | yes (96.9% / 97.2%) | `performance_key` and `performance_value` 99.9% usable, `health_status` 95.7%, for Macs in both windows; Windows PCs have 15 median days in window E and no rows in window L |
| Top processes | `top_process_metric_daily_detail` | yes (96.9% / 97.2%) | 99.1% usable; 4.8 rows per Mac-day (Windows 4.9) |
| Mac-specific table or column | - | - | none: no table is Mac-only (every table with Mac rows has Windows rows); Mac-only columns are `battery_condition`, `memory_pressure_*` and, from the late window, `hardware_model` |

## Scope and definitions

- **Tables.** The same Orion dataset and tables the back-fill pulls used (configs: `QUERY_PROJECT`, `SOURCE_DATASET`). It holds 28 views, all with `computer_name` and `load_date`; the three Tanium-named ones are `tanium_targets_daily`, `slowness_tanium_targets_daily` and `stability_tanium_targets_daily` (target lists), and every readings table carries `tanium_collected_ts`. No other dataset was opened. The column list is identical to the one saved on 28 Oct (380 columns).
- **Device class** (Mac, Windows) comes from the device table, joined to every other table on the short host name (`LOWER(SPLIT(computer_name, '.')[OFFSET(0)])`, the pulls' own expression): a host is **Mac** if its OS name starts with `macOS` (or `Mac OS`, `Darwin`) on any day of 2026-04-17..09-06 and it never has a Windows name, **Windows** if its OS name starts with `Windows` and never a Mac name, **both** (29 hosts) if it has both, **other** if neither, **no device row** if the table has the host but the device table does not. Only the class leaves BigQuery.
- **43-day windows** (the project's input window, 43 days ending the day before a Saturday S): **E** = 2026-04-17..2026-05-29 (first training Saturday, 2026-05-30), **L** = 2026-07-24..2026-09-04 (last validation Saturday, 2026-09-05). The 86 days of E and L are what the coverage queries of check 2 scanned. For the seven tables that had no Mac rows in E and L, the 55 days between the windows (2026-05-30..2026-07-23) and the last 2 days of the range (2026-09-05..2026-09-06) were scanned as well (check 2d), so that all 143 days are covered for them; for the other tables the days between the windows and the last two days were not read, to keep the scan down (Macs have rows in those tables in at least one of the two windows).
- **Days per device** = distinct load days with at least one row in the window; median and share are over devices with at least one row in the window. **Share of registry** = Macs (or Windows PCs) with 7 or more days in the table, divided by those with at least one day in the device table in the same window. **Rows per device-day** = mean over devices of the device's own mean rows per day it has rows.
- **Fill rates** use two sample periods per table: a whole week in each window (2026-05-18..2026-05-24 and 2026-08-31..2026-09-06), or three weekdays per window (2026-05-19..2026-05-21 and 2026-09-01..2026-09-03) for the four widest tables (`installed_application_daily_detail`, `system_events_daily_log`, `event_details_daily_log`, `device_drivers_daily_detail`). A value is **usable** when it is not NULL and not a missing marker. This source writes `No Results`, `Sensor Error`, `Not Collected`, `N/A` and `TSE-Error: ...` as values, so a column can be 100% non-NULL and 0% usable; the markers are the project's list (`configs/data.yaml`, `-99999`) plus those five. A column counts as **filled** at 50% usable or more.

## Check 1. Which column marks the operating system, and how Macs are identified

### 1a. Where the platform is marked

| Table | OS / platform column | Other columns that tell the platform |
| :--- | :--- | :--- |
| `device_daily_detail` (the device registry of this dataset) | `operating_system` | `os_version`, `os_release_id`, `operating_system_build_number`, `os_install_date`, `os_available_ram_gb`, `manufacturer`, `model`, `hardware_model`, `chassis_type`, `is_virtual`, `cpu_architecture`, `cpu_system_type`; Windows-only by name: `win11_*` (4 columns), `tpm_*` (6 columns), `secure_boot_certificate_status` |
| `remediation_action_log` | `os` | `model_version` is the remediation model's version, not hardware |
| `slowness_predictions_daily`, `stability_predictions_daily` | none | `model` (by its name the hardware model; the tables start 9 Sep, after the range, so it could not be checked) |
| the other 24 tables | none | only `computer_name`, with `computer_id`, `serial_number` or `target_id` in some; the platform comes from the join to `device_daily_detail` |

### 1b. How Macs are identified (device table, 2026-04-17..2026-09-06, devices counted once each)

| Signal | Value among Macs | Devices |
| :--- | :--- | ---: |
| `operating_system` | `macOS` | 43,422 |
| `operating_system` | `macOS)` (a malformed variant; `os_version` is `Not Collected` for these) | 3,104 |
| `manufacturer` | `Apple` | 43,755 |
| `cpu_architecture` | `arm64` / `x86_64` | 43,182 / 592 |

`model` and `chassis_type` both hold the Apple model identifier for a Mac (`chassis_type` is not a form factor here). The three signals (OS name `macOS…`, manufacturer `Apple`, model/chassis `Mac…`) agree for 43,712 of 43,736 Macs; the other 24 have one or two of them (the rest is a sensor marker such as `No Results` on the days seen). Using the OS name alone gives the same Mac set as the three-signal rule of `scripts/pull/d4_mac_check.py` (every device with an Apple manufacturer or a Mac chassis also has a `macOS` OS name), which is why the later queries read one column. Not Mac and not Windows: 23 devices.

Most common Mac `model` values (devices; values with fewer than 5 devices are not returned): `Mac16,7` 12,426, `Mac15,7` 9,486, `MacBookPro18,1` 5,739, `Mac16,12` 3,520, `Mac17,8` 2,443, `Mac15,13` 2,344, `Mac14,10` 2,198, `Mac14,2` 1,591, `Mac17,3` 909, `Mac16,13` 420, `MacBookAir10,1` 414, `Mac16,5` 374.

`os_version` among Macs (devices): `26.4.1` 27,939, `26.6.2` 24,191, `26.5.1` 22,267, `26.5.2` 21,145, `26.5` 18,451, `26.6.1` 9,751, `26.6` 7,228, `26.4` 6,520, `15.7.3` 4,760, `15.6.1` 4,093.

OS names seen in the device table (devices that carried the name on at least one day): `Windows 11 Enterprise` 317,420, `macOS` 43,422, `Windows 10 Enterprise` 39,212, `Sensor Error` 12,751, `Windows 11 企业版` 8,935, `Windows 11 Enterprise multi-session` 3,951, `macOS)` 3,104, `Windows 11 Pro` 616, `Windows 11 Entreprise` 560, `No Results` 548; the rest are Windows editions in other languages and sensor markers.

**Mac-only tables or columns:** none by name. The only table or column name that contains `mac` is `network_adapter_daily_detail.mac_address`, the network hardware address (a count of how often it is filled is in check 3; no value was read).

## Check 2. Coverage per table: devices, days per device, rows per day

`E / L` = window E / window L. A dash means no device of that class has a row in that window (for a table that starts later, see the first-day note under the table). The seven tables with a dash for Macs in both windows were also read for the 55 days between the windows and for the last two days of the range: 2d.

### 2a. Macs

| Table | Macs with rows (E / L) | Median days (E / L) | Share with 7+ days (E / L) | 7+ days as share of registry (E / L) | Rows per device-day |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `application_crash_daily_log` | 38,742 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 1.10 |
| `application_performance_daily_summary` | 38,740 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 36.26 |
| `battery_daily_detail` | 38,728 / 39,462 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 1.01 |
| `device_daily_detail` | 38,737 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 1.01 |
| `device_disk_latency_daily_detail` | – / 38,485 | – / 24 | – / 97.5% | – / 95.0% | 5.00 |
| `device_driver_errors_daily_detail` | – / – | – / – | – / – | – / – | – |
| `device_drivers_daily_detail` | – / – | – / – | – / – | – / – | – |
| `device_performance_category_daily_detail` | 38,742 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 23.19 |
| `device_performance_daily_summary` | 38,742 / 39,462 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 1.01 |
| `device_performance_event_daily_summary` | 38,742 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 3.29 |
| `dhcp_interface_daily_detail` | – / – | – / – | – / – | – / – | – |
| `event_details_daily_log` | 38,743 / 39,462 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 82.20 |
| `gpu_utilization_daily_detail` | – / – | – / – | – / – | – / – | – |
| `hygiene_checks_daily_summary` | – / – | – / – | – / – | – / – | – |
| `installed_application_daily_detail` | 38,463 / 41,933 | 43 / 43 | 98.7% / 98.9% | 98.0% / 105.1% | 197.97 |
| `network_adapter_daily_detail` | 38,742 / 39,463 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 2.22 |
| `remediation_action_log` | – / 262 | – / 1 | – / 0.0% | – / 0.0% | 1.00 |
| `storage_predictions_daily` | – / 3,277 | – / 28 | – / 91.0% | – / 7.6% | 1.01 |
| `system_events_daily_log` | – / – | – / – | – / – | – / – | – |
| `tanium_targets_daily` | – / 609 | – / 5 | – / 44.7% | – / 0.7% | 1.00 |
| `top_process_metric_daily_detail` | 38,740 / 39,462 | 43 / 43 | 96.9% / 97.2% | 96.9% / 97.2% | 4.82 |
| `wireless_network_daily_detail` | – / – | – / – | – / – | – / – | – |
| `intune_mdm_certificate_status_daily_detail` | 0 / 0 | – | – | – | – |
| `slowness_predictions_daily` | 0 / 0 | – | – | – | – |
| `slowness_tanium_targets_daily` | 0 / 0 | – | – | – | – |
| `stability_predictions_daily` | 0 / 0 | – | – | – | – |
| `stability_tanium_targets_daily` | 0 / 0 | – | – | – | – |
| `user_profile_daily_detail` | 0 / 0 | – | – | – | – |

### 2b. Windows PCs, for comparison

| Table | Windows PCs with rows (E / L) | Median days (E / L) | Share with 7+ days (E / L) | 7+ days as share of registry (E / L) | Rows per device-day |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `application_crash_daily_log` | 317,347 / 325,297 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.13 |
| `application_performance_daily_summary` | 317,365 / 325,304 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 34.53 |
| `battery_daily_detail` | 317,366 / 325,293 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.01 |
| `device_daily_detail` | 317,338 / 325,295 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.01 |
| `device_disk_latency_daily_detail` | – / 316,387 | – / 24 | – / 97.6% | – / 95.0% | 4.41 |
| `device_driver_errors_daily_detail` | 317,344 / 325,305 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.26 |
| `device_drivers_daily_detail` | 317,352 / 325,288 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 44.43 |
| `device_performance_category_daily_detail` | 306,090 / – | 15 / – | 97.9% / – | 94.4% / – | 23.10 |
| `device_performance_daily_summary` | 317,366 / 325,299 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.01 |
| `device_performance_event_daily_summary` | 317,264 / 325,262 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.71 |
| `dhcp_interface_daily_detail` | 317,346 / 325,294 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.10 |
| `event_details_daily_log` | 317,367 / 325,302 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 61.70 |
| `gpu_utilization_daily_detail` | 317,362 / 325,303 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.06 |
| `hygiene_checks_daily_summary` | 317,334 / 325,297 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 3.02 |
| `installed_application_daily_detail` | 315,717 / 348,369 | 43 / 43 | 99.1% / 99.0% | 98.6% / 106.1% | 152.86 |
| `network_adapter_daily_detail` | 317,366 / 325,302 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 4.02 |
| `remediation_action_log` | – / 508 | – / 1 | – / 0.0% | – / 0.0% | 1.00 |
| `storage_predictions_daily` | – / 72,930 | – / 19 | – / 74.0% | – / 16.6% | 1.01 |
| `system_events_daily_log` | 317,382 / 325,331 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 214.65 |
| `tanium_targets_daily` | – / 3,105 | – / 30 | – / 84.6% | – / 0.8% | 1.00 |
| `top_process_metric_daily_detail` | 317,359 / 325,299 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 4.87 |
| `wireless_network_daily_detail` | 317,366 / 325,301 | 43 / 43 | 98.4% / 97.9% | 98.4% / 97.9% | 1.01 |
| `intune_mdm_certificate_status_daily_detail` | 0 / 0 | – | – | – | – |
| `slowness_predictions_daily` | 0 / 0 | – | – | – | – |
| `slowness_tanium_targets_daily` | 0 / 0 | – | – | – | – |
| `stability_predictions_daily` | 0 / 0 | – | – | – | – |
| `stability_tanium_targets_daily` | 0 / 0 | – | – | – | – |
| `user_profile_daily_detail` | 0 / 0 | – | – | – | – |

Registry (`device_daily_detail`) devices with at least one day: Macs 38,737 / 39,463, Windows PCs 317,338 / 325,295 (E / L).

Notes. A share above 100% means the table reports devices that the device table does not report in that window (installed software: Macs and Windows PCs alike). Tables that start inside the range show a dash for the window before their first day: `device_disk_latency_daily_detail` from 2026-08-12, `remediation_action_log` from 2026-08-06, `tanium_targets_daily` from 2026-08-03, `storage_predictions_daily` from 2026-07-30 (first days from the 28 Oct source check). `device_performance_category_daily_detail`: Windows PCs have a median of 15 days in window E and no rows in window L (the Windows gap that the B1 check of 28 Oct asked about is at the source); Macs have rows on every day in the same table (B1 and here). The last three tables are lists of flagged devices, not daily readings of the whole fleet. Devices that a table has but the device table never has in the range (class 'no device row') number between 0 and 79 in every other table (windows E and L together). The exception is `installed_application_daily_detail`: 141,062 (window E) and 122,674 (window L) hosts have no device-table row, so their class is unknown and the Mac and Windows figures for that table leave them out. One day was checked (2026-09-02): of its 107,409 such hosts only 656 (0.6%) report an application from an Apple vendor, against 100% of the 39,803 classified Macs and 1.0% of the 344,014 classified Windows PCs: those hosts are not Macs, so the Mac count of that table is not understated.

### 2c. Rows per day on the fill-rate sample days

Mean over the sample days of each window (7 days, or 3 weekdays for the four widest tables); devices per day are approximate (APPROX_COUNT_DISTINCT, about 1%).

| Table | Mac rows/day (early / late) | Mac devices/day (early / late) | Windows rows/day (early / late) | Windows devices/day (early / late) |
| :--- | ---: | ---: | ---: | ---: |
| `application_crash_daily_log` | 39,205 / 39,777 | 35,966 / 36,712 | 347,038 / 330,941 | 298,726 / 301,898 |
| `application_performance_daily_summary` | 1,368,017 / 1,626,854 | 35,971 / 36,710 | 10,516,272 / 12,323,775 | 298,700 / 301,890 |
| `battery_daily_detail` | 36,488 / 37,220 | 35,938 / 36,712 | 298,750 / 302,558 | 298,723 / 301,892 |
| `device_daily_detail` | 36,514 / 37,220 | 35,960 / 36,711 | 298,706 / 302,552 | 298,669 / 301,868 |
| `device_disk_latency_daily_detail` | – / 185,749 | – / 36,717 | – / 1,317,422 | – / 301,913 |
| `device_driver_errors_daily_detail` | – / – | – / – | 391,736 / 362,328 | 298,703 / 301,893 |
| `device_drivers_daily_detail` | – / – | – / – | 13,596,897 / 14,104,637 | 299,114 / 301,576 |
| `device_performance_category_daily_detail` | 861,970 / 865,559 | 35,971 / 36,709 | – / – | – / – |
| `device_performance_daily_summary` | 36,521 / 37,220 | 35,966 / 36,711 | 298,756 / 302,552 | 298,729 / 301,868 |
| `device_performance_event_daily_summary` | 120,217 / 122,479 | 35,967 / 36,712 | 524,516 / 514,928 | 298,661 / 301,896 |
| `dhcp_interface_daily_detail` | – / – | – / – | 326,004 / 330,888 | 298,729 / 301,898 |
| `event_details_daily_log` | 3,359,361 / 3,243,828 | 35,972 / 36,745 | 26,347,218 / 16,751,427 | 299,124 / 302,054 |
| `gpu_utilization_daily_detail` | – / – | – / – | 315,427 / 317,928 | 298,706 / 301,902 |
| `hygiene_checks_daily_summary` | – / – | – / – | 896,074 / 907,673 | 298,650 / 301,897 |
| `installed_application_daily_detail` | 7,374,277 / 8,094,872 | 37,198 / 40,224 | 46,993,814 / 54,145,380 | 310,743 / 345,245 |
| `network_adapter_daily_detail` | 79,556 / 81,422 | 35,966 / 36,711 | 1,180,137 / 1,228,050 | 298,723 / 301,896 |
| `remediation_action_log` | – / 24 | – / 24 | – / 75 | – / 75 |
| `storage_predictions_daily` | – / 2,230 | – / 2,190 | – / 38,889 | – / 37,697 |
| `system_events_daily_log` | – / – | – / – | 54,479,525 / 50,880,027 | 299,143 / 302,114 |
| `tanium_targets_daily` | – / 121 | – / 121 | – / 1,851 | – / 1,851 |
| `top_process_metric_daily_detail` | 178,467 / 179,655 | 35,970 / 36,714 | 1,447,268 / 1,468,002 | 298,734 / 301,905 |
| `wireless_network_daily_detail` | – / – | – / – | 298,752 / 302,557 | 298,722 / 301,896 |

### 2d. Tables with no Mac rows in E and L: the rest of the range

Devices with at least one row in each period, by device class (the same coverage query as 2a and 2b). E = 2026-04-17..2026-05-29 (43 days), between = 2026-05-30..2026-07-23 (55 days), L = 2026-07-24..2026-09-04 (43 days), last 2 days = 2026-09-05..2026-09-06: together all 143 days of the range.

| Table | Macs with rows (E / between / L / last 2 days) | Windows PCs with rows (E / between / L / last 2 days) | Other classes between the windows (both / other / no device row) |
| :--- | ---: | ---: | ---: |
| `device_driver_errors_daily_detail` | 0 / 0 / 0 / 0 | 317,344 / 329,551 / 325,305 / 300,891 | 28 / 13 / 12 |
| `device_drivers_daily_detail` | 0 / 0 / 0 / 0 | 317,352 / 329,553 / 325,288 / 300,675 | 28 / 13 / 11 |
| `dhcp_interface_daily_detail` | 0 / 0 / 0 / 0 | 317,346 / 329,580 / 325,294 / 300,891 | 28 / 13 / 30 |
| `gpu_utilization_daily_detail` | 0 / 0 / 0 / 0 | 317,362 / 329,564 / 325,303 / 300,916 | 28 / 13 / 37 |
| `hygiene_checks_daily_summary` | 0 / 0 / 0 / 0 | 317,334 / 329,517 / 325,297 / 300,891 | 28 / 13 / 9 |
| `system_events_daily_log` | 0 / 0 / 0 / 0 | 317,382 / 329,603 / 325,331 / 300,920 | 28 / 13 / 39 |
| `wireless_network_daily_detail` | 0 / 0 / 0 / 0 | 317,366 / 329,584 / 325,301 / 300,891 | 28 / 13 / 16 |

Macs with rows in any period of any of these tables: 0. Windows PCs with rows per period and table: between 300,675 and 329,603. 'both' = host names that carry a macOS and a Windows OS name in the device table (counted in neither class); 'other' = neither name; 'no device row' = hosts the table has but the device table never lists in the range, so their class is unknown: at most 75 such hosts in any of these tables and periods.

## Check 3. Columns filled for Macs and for Windows

Usable share per column (not NULL and not a missing marker), Mac against Windows, on the sample days of each window (early / late). The full per-column list is in appendix C.

### 3a. Filled columns per table (50% usable or more)

| Table | Columns | Filled for Macs (early / late) | Filled for Windows (early / late) | Filled for Windows but not for Macs (window with both classes, late first) |
| :--- | ---: | ---: | ---: | :--- |
| `application_crash_daily_log` | 8 | 5 of 8 / 5 of 8 | 5 of 8 / 5 of 8 | none |
| `application_performance_daily_summary` | 8 | 8 of 8 / 8 of 8 | 8 of 8 / 8 of 8 | none |
| `battery_daily_detail` | 11 | 11 of 11 / 11 of 11 | 6 of 11 / 6 of 11 | none |
| `device_daily_detail` | 66 | 43 of 66 / 44 of 66 | 52 of 66 / 52 of 66 | `domain`, `bios_version`, `os_release_id`, `provisioning_method`, `device_role_type`, `provisioning_role`, `ram_slots_unused`, `ram_max_capacity_gb`, `ram_slots_used` |
| `device_disk_latency_daily_detail` | 8 | – / 8 of 8 | – / 8 of 8 | none |
| `device_driver_errors_daily_detail` | 8 | no Mac rows on the sample days | 8 of 8 / 7 of 8 | – |
| `device_drivers_daily_detail` | 12 | no Mac rows on the sample days | 12 of 12 / 12 of 12 | – |
| `device_performance_category_daily_detail` | 8 | 8 of 8 / 8 of 8 | – / – | none |
| `device_performance_daily_summary` | 21 | 14 of 21 / 16 of 21 | 9 of 21 / 16 of 21 | `max_cpu_queue_length`, `avg_cpu_queue_length`, `avg_cpu_interrupt`, `max_cpu_interrupt`, `avg_cpu_dpc` |
| `device_performance_event_daily_summary` | 7 | 7 of 7 / 7 of 7 | 7 of 7 / 7 of 7 | none |
| `dhcp_interface_daily_detail` | 9 | no Mac rows on the sample days | 9 of 9 / 9 of 9 | – |
| `event_details_daily_log` | 9 | 9 of 9 / 9 of 9 | 9 of 9 / 9 of 9 | none |
| `gpu_utilization_daily_detail` | 13 | no Mac rows on the sample days | 13 of 13 / 13 of 13 | – |
| `hygiene_checks_daily_summary` | 9 | no Mac rows on the sample days | 9 of 9 / 9 of 9 | – |
| `installed_application_daily_detail` | 8 | 8 of 8 / 8 of 8 | 8 of 8 / 8 of 8 | none |
| `network_adapter_daily_detail` | 11 | 10 of 11 / 10 of 11 | 10 of 11 / 10 of 11 | `adapter_speed` |
| `remediation_action_log` | 27 | – / 26 of 27 | – / 26 of 27 | none |
| `storage_predictions_daily` | 32 | – / 27 of 32 | – / 29 of 32 | `domain`, `smart_days_in_window` |
| `system_events_daily_log` | 11 | no Mac rows on the sample days | 11 of 11 / 11 of 11 | – |
| `tanium_targets_daily` | 6 | – / 6 of 6 | – / 6 of 6 | none |
| `top_process_metric_daily_detail` | 8 | 8 of 8 / 8 of 8 | 8 of 8 / 8 of 8 | none |
| `wireless_network_daily_detail` | 8 | no Mac rows on the sample days | 6 of 8 / 6 of 8 | – |

### 3b. Columns filled for Macs but not for Windows (Mac 50% or more, Windows under 5%)

| Table | Columns |
| :--- | :--- |
| `battery_daily_detail` | `battery_condition` |
| `device_daily_detail` | `hardware_model` |
| `device_performance_daily_summary` | `memory_pressure_sample_count`, `memory_pressure_avg`, `memory_pressure_min`, `memory_pressure_max`, `memory_pressure_lookback_hours` |

### 3c. Columns that hold only missing markers for Macs (50% or more non-NULL but under 5% usable)

| Table | Columns |
| :--- | :--- |
| `device_daily_detail` | `domain`, `bios_version`, `os_release_id`, `provisioning_method`, `win11_tpm_compatible`, `win11_secure_boot_compatible`, `country`, `device_role_type`, `provisioning_role`, `win11_processor_compatible` (+12 more) |
| `device_performance_daily_summary` | `max_cpu_queue_length`, `avg_cpu_queue_length`, `avg_cpu_interrupt`, `max_cpu_interrupt`, `avg_cpu_dpc` |
| `network_adapter_daily_detail` | `adapter_speed` |
| `remediation_action_log` | `error` |
| `storage_predictions_daily` | `domain` |

**Mac-only tables:** none. Every table that has Mac rows also has Windows rows on the same days.

## Check 4. Did the back-fill pull queries have a Windows filter?

No operating-system, platform, manufacturer or model condition appears in any back-fill query. The filter clauses, quoted from the code that built them (the SQL text is built there; only the filter clause is quoted):

| Pull | Where | Filter clause |
| :--- | :--- | :--- |
| backfill_vpn1, job C (battery, hygiene checks, performance summary) | `src/ew/vpn/backfill.py:41` | `WHERE load_date BETWEEN @from_day AND @to_day AND computer_name IS NOT NULL` |
| backfill_vpn1 job D, backfill_vpn2 jobs D2 and D-extension (installed software, drivers) | `src/ew/vpn/backfill.py:177-180` | `WHERE <load_date BETWEEN 'from' AND 'to'> AND computer_name IS NOT NULL AND TRIM(computer_name) != '' AND <name column> IS NOT NULL AND TRIM(<name column>) != ''` |
| backfill_vpn2 job E, raw and aggregate tables | `src/ew/vpn/wholefleet.py:33, 47, 65, 73, 185` | `WHERE computer_name IS NOT NULL AND load_date >= @lo AND load_date < @hi AND SUBSTR(CAST(load_date AS STRING), 1, 10) IN UNNEST(@days)` |
| backfill_vpn2 job E, system events | `src/ew/vpn/wholefleet.py:34, 190-193` | `... AND level IN ('Critical', 'Error', 'Warning') AND (log_name IN ('System', 'Application') OR log_name LIKE '%Storage%' OR log_name LIKE '%Kernel%') AND ((log_name = 'System' AND level IN ('Critical', 'Error', 'Warning')) OR (log_name = 'Microsoft-Windows-Storage-ClassPnP/Operational' AND level = 'Error'))` |
| the October pulls the local copies come from (`fleet_uniform`) | `_archive/scripts/pull/fleet_uniform.py:116-118` | `WHERE load_date BETWEEN @start AND @end AND computer_name IS NOT NULL` (+ ` AND <hash bucket of the short host name> < k` only for the uniform-subset pulls; k = all PCs for the whole-fleet pull) |

What this means for Macs:

- Only the system-events clause is Windows-specific, because it names Windows event-log channels. It cannot have removed Mac rows: the source holds no row for any Mac in `system_events_daily_log` on any of the 143 days of the range (check 2d); on the six sample days of the log-name query its `log_name` values are the Windows channels (`System`, `Microsoft-Windows-Kernel-PnP/Device Management`, `Microsoft-Windows-Storage-ClassPnP/Operational`) and the placeholder `Not Collected`. The local whole-fleet system-events table (`d3_system_events`, `docs/build_log/L0.md`) has rows for 7 Macs by the local operating-system field, over 2026-03-23..2026-10-23, a longer period than this check may read. In the range the source has 28 host names with both a macOS and a Windows OS name and system-event rows between the windows (2d): the 7 may be among them, or have rows only on days outside the range. This was not checked, because host names are not exported.
- Every other table was pulled for all devices, so a Mac that the source reports is in the local copy of that table if the pull covered its day. Local registry check, counts only: `data/store/fleet/pcs.parquet` holds 47,591 rows with `operating_system` starting `macOS` against 390,486 starting `Windows` (439,223 in all); `pcs_base.parquet` 41,062 against 344,420 (385,644 in all). The local data therefore was not pulled for Windows PCs only; where Macs are missing locally it is because the source has no Mac rows for that table or because a later build step selected Windows PCs.

## Bytes scanned and cost

| Queries | Run | Dry-run GB | Billed GB |
| :--- | ---: | ---: | ---: |
| metadata (INFORMATION_SCHEMA) | 4 | 0.04 | 0.04 |
| Mac identification (check 1) | 3 | 10.4 | 10.4 |
| row counts of tables that start after the range | 6 | 0.72 | 0.72 |
| coverage per table, windows E and L (check 2) | 22 | 466.7 | 466.8 |
| system-event log names (check 4 support) | 1 | 26.3 | 26.3 |
| column fill rates per table (check 3) | 22 | 295.5 | 249.3 |
| installed-software hosts without a device row (check 2 support) | 1 | 4.90 | 4.90 |
| coverage, the 55 days between the windows, 7 tables (check 2d) | 7 | 113.2 | 113.2 |
| coverage, the last 2 days of the range, 7 tables (check 2d) | 7 | 18.1 | 18.1 |
| **Total** | **73** | **935.8** | **889.6** |

Every query was dry-run first and its bytes printed (196 dry runs in all, free); the largest single query was 154.3 GB (the 200 GB cap was never reached) and every run had `maximum_bytes_billed` set to its dry-run bytes times 1.1 plus 10 MB. **Total billed: 889.6 GB = 0.809 TiB, about $5.06** at the on-demand price of $6.25 per TiB used in `configs/vpn_pull.yaml` ($5.56 if the project's log convention of 10^12 bytes per TB is used). Metadata queries are billed at the 10 MB minimum. Billed bytes can be below the dry-run estimate when BigQuery prunes blocks at run time (the 66-column device-table fill query: 53.7 GB estimated, 7.5 GB billed). If the account is on a flat-rate or edition reservation the on-demand figure is only a reference.

## Appendix A. Caveats

- The device class is read from the device table over the whole range; a device with no device-table row at all is 'no device row' and counted in neither class. 29 short host names carry both a macOS and a Windows OS name in the range and are in neither the Mac nor the Windows figures (they have Windows event-log rows, so they look like reused host names or dual-use machines).
- Coverage (check 2) scanned windows E and L (86 of the 143 days) for every table. The 55 days between them and the last 2 days were scanned only for the seven tables with no Mac rows in E and L (2d), so for the other 15 tables the figures describe E and L, not the whole range. Fill rates rest on 14 days (or 6 for the four widest tables) per table. These choices keep every scan under the cap. Fill rates are per row, not per device; a table with several rows per device-day (installed software, drivers, events) weights devices by their number of rows.
- Coverage compares dates, not values: a row with only `No Results` / `Not Collected` counts as a row in check 2, and shows as unusable in check 3.
- The three signals of a Mac (OS name, manufacturer, model) agree for 99.95% of Macs; the OS name alone was used for the class.
- Tables that start after the range, and the three that start inside it, are described in the notes under check 2.

## Appendix B. Queries (templates)

Every query is a SELECT. `<dataset>` stands for the Orion dataset; dates are those of the windows above. The device-class CTE `dev` is repeated in each coverage and fill query.

**Coverage (check 2), one per table**

```sql
WITH dev AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, COUNT(IF((LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%'), 1, NULL)) > 0 AS is_mac, COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'windows%', 1, NULL)) > 0 AS is_win
        FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host)
),
pd AS (
  SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, COUNT(*) AS n_rows
  FROM `<dataset>.<table>` WHERE computer_name IS NOT NULL AND ((load_date >= '2026-04-17' AND load_date < '2026-05-30') OR (load_date >= '2026-07-24' AND load_date < '2026-09-05')) GROUP BY host, d),
ph AS (
  SELECT pd.host AS host, IFNULL(dev.os, 'no device row') AS os,
         COUNT(IF(d BETWEEN '2026-04-17' AND '2026-05-29', 1, NULL)) AS days_e, COUNT(IF(d BETWEEN '2026-07-24' AND '2026-09-04', 1, NULL)) AS days_l, COUNT(*) AS days_a,
         AVG(IF(d BETWEEN '2026-04-17' AND '2026-05-29', n_rows, NULL)) AS rows_e, AVG(IF(d BETWEEN '2026-07-24' AND '2026-09-04', n_rows, NULL)) AS rows_l, AVG(n_rows) AS rows_a
  FROM pd LEFT JOIN dev ON pd.host = dev.host GROUP BY host, os)
SELECT os, w.win AS win, w.k AS days, COUNT(*) AS devices, AVG(w.r) AS mean_rows_per_device_day
FROM ph, UNNEST([STRUCT('E' AS win, days_e AS k, rows_e AS r), STRUCT('L', days_l, rows_l), STRUCT('A', days_a, rows_a)]) AS w
GROUP BY os, win, days ORDER BY os, win, days
```

The seven tables with no Mac rows in E and L were also run with this query over 2026-05-30..2026-07-23 and over 2026-09-05..2026-09-06 in place of the two windows (2d); the `A` rows of the result are the devices with at least one row in that period.

**Column fill rates (check 3), one per table; two COUNT expressions per column (`c1`, `c2`, ... stand for the table's columns)**

```sql
WITH dev AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, COUNT(IF((LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%'), 1, NULL)) > 0 AS is_mac, COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'windows%', 1, NULL)) > 0 AS is_win
        FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host)
),
t AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS x_host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS x_day, c1, c2 FROM `<dataset>.<table>` WHERE ((load_date >= '2026-05-18' AND load_date < '2026-05-25') OR (load_date >= '2026-08-31' AND load_date < '2026-09-07')))
SELECT IFNULL(dev.os, 'no device row') AS os_class, t.x_day AS x_day, COUNT(*) AS n_rows, APPROX_COUNT_DISTINCT(t.x_host) AS devices_approx,
       COUNT(t.c1) AS nn_0, COUNT(IF(LOWER(TRIM(CAST(t.c1 AS STRING))) NOT IN ('', '[no results]', 'no results', 'n/a', 'na', 'nan', 'no data', 'none', 'null', '-99999', '-99999.0', 'not collected', 'sensor error', 'not available') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c1 AS STRING))), 'not available') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c1 AS STRING))), 'tse-error') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c1 AS STRING))), 'sensor error'), 1, NULL)) AS ok_0, COUNT(t.c2) AS nn_1, COUNT(IF(LOWER(TRIM(CAST(t.c2 AS STRING))) NOT IN ('', '[no results]', 'no results', 'n/a', 'na', 'nan', 'no data', 'none', 'null', '-99999', '-99999.0', 'not collected', 'sensor error', 'not available') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c2 AS STRING))), 'not available') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c2 AS STRING))), 'tse-error') AND NOT STARTS_WITH(LOWER(TRIM(CAST(t.c2 AS STRING))), 'sensor error'), 1, NULL)) AS ok_1
FROM t LEFT JOIN dev ON t.x_host = dev.host GROUP BY os_class, x_day ORDER BY os_class, x_day
```

**Mac identification, OS names (check 1)**

```sql
WITH hd AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, SUBSTR(CAST(load_date AS STRING), 1, 10) AS d, operating_system AS os_name FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host, d, os_name),
hp AS (SELECT host, os_name, COUNT(*) AS days FROM hd GROUP BY host, os_name)
SELECT os_name, COUNT(*) AS devices, AVG(days) AS avg_days_with_this_name FROM hp GROUP BY os_name ORDER BY devices DESC LIMIT 100
```

**Mac identification, agreement of the signals (check 1)**

```sql
WITH h AS (
  SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host,
         COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%', 1, NULL)) > 0 AS mac_os_name,
         COUNT(IF(LOWER(IFNULL(manufacturer, '')) = 'apple', 1, NULL)) > 0 AS apple_manufacturer,
         COUNT(IF(REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)'), 1, NULL)) > 0 AS mac_chassis,
         COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'windows%', 1, NULL)) > 0 AS windows_os_name
  FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host)
SELECT mac_os_name, apple_manufacturer, mac_chassis, windows_os_name, COUNT(*) AS devices FROM h GROUP BY mac_os_name, apple_manufacturer, mac_chassis, windows_os_name ORDER BY devices DESC
```

**Mac attributes (check 1)**

```sql
WITH r AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, model, manufacturer, chassis_type, operating_system AS os_name, os_version, cpu_architecture
           FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' AND (LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%' OR LOWER(IFNULL(manufacturer, '')) = 'apple' OR REGEXP_CONTAINS(IFNULL(chassis_type, ''), r'^(Mac|MacBook)'))),
x AS (SELECT host, a.attr AS attr, a.val AS val
      FROM r, UNNEST([STRUCT('model' AS attr, model AS val), STRUCT('manufacturer', manufacturer), STRUCT('chassis_type', chassis_type),
                      STRUCT('os_name', os_name), STRUCT('os_version', os_version), STRUCT('cpu_architecture', cpu_architecture)]) AS a
      GROUP BY host, attr, val),
c AS (SELECT attr, val, COUNT(*) AS devices FROM x GROUP BY attr, val HAVING COUNT(*) >= 5)
SELECT attr, val, devices FROM c QUALIFY ROW_NUMBER() OVER (PARTITION BY attr ORDER BY devices DESC) <= 40 ORDER BY attr, devices DESC
```

**System-event log names by device class (check 4)**

```sql
WITH dev AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, COUNT(IF((LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%'), 1, NULL)) > 0 AS is_mac, COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'windows%', 1, NULL)) > 0 AS is_win
        FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host)
),
t AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS x_host, log_name, level FROM `<dataset>.system_events_daily_log` WHERE ((load_date >= '2026-05-19' AND load_date < '2026-05-22') OR (load_date >= '2026-09-01' AND load_date < '2026-09-04'))),
g AS (SELECT IFNULL(dev.os, 'no device row') AS os_class, t.log_name AS log_name, t.level AS level, COUNT(*) AS n_rows, APPROX_COUNT_DISTINCT(t.x_host) AS devices_approx
      FROM t LEFT JOIN dev ON t.x_host = dev.host GROUP BY os_class, log_name, level)
SELECT os_class, log_name, level, n_rows, devices_approx FROM g
QUALIFY ROW_NUMBER() OVER (PARTITION BY os_class ORDER BY n_rows DESC) <= 60 ORDER BY os_class, n_rows DESC
```

**Installed-software hosts without a device row, one day (check 2 note)**

```sql
WITH dev AS (
  SELECT host, IF(is_mac AND NOT is_win, 'mac', IF(is_win AND NOT is_mac, 'windows', IF(is_mac AND is_win, 'both', 'other'))) AS os
  FROM (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS host, COUNT(IF((LOWER(IFNULL(operating_system, '')) LIKE 'macos%' OR LOWER(IFNULL(operating_system, '')) LIKE 'mac os%' OR LOWER(IFNULL(operating_system, '')) LIKE 'darwin%'), 1, NULL)) > 0 AS is_mac, COUNT(IF(LOWER(IFNULL(operating_system, '')) LIKE 'windows%', 1, NULL)) > 0 AS is_win
        FROM `<dataset>.device_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-04-17' AND load_date < '2026-09-07' GROUP BY host)
),
a AS (SELECT LOWER(SPLIT(computer_name, '.')[OFFSET(0)]) AS x_host, COUNT(IF(LOWER(IFNULL(application_vendor, '')) LIKE 'apple%', 1, NULL)) > 0 AS has_apple_vendor_app
      FROM `<dataset>.installed_application_daily_detail` WHERE computer_name IS NOT NULL AND load_date >= '2026-09-02' AND load_date < '2026-09-03' GROUP BY x_host)
SELECT IFNULL(dev.os, 'no device row') AS os_class, COUNT(*) AS hosts, COUNT(IF(a.has_apple_vendor_app, 1, NULL)) AS hosts_with_apple_vendor_app
FROM a LEFT JOIN dev ON a.x_host = dev.host GROUP BY os_class ORDER BY os_class
```

**Row count of the six tables that start after the range:** `SELECT COUNT(*) AS n_rows FROM <dataset>.<table> WHERE load_date >= '2026-04-17' AND load_date < '2026-09-07'`.

**Metadata:** `SELECT table_name, table_type FROM <dataset>.INFORMATION_SCHEMA.TABLES`; `... table_name, column_name, ordinal_position, data_type FROM <dataset>.INFORMATION_SCHEMA.COLUMNS`; `... FROM <dataset>.INFORMATION_SCHEMA.TABLE_OPTIONS` and `COLUMN_FIELD_PATHS` for descriptions (none are set).

## Appendix C. Usable share per column, Mac against Windows

Columns in table order. 'Mac / Win usable' are early / late sample windows; 'Mac non-NULL' is the late window (the gap between it and usable is the share of missing markers).

### `application_crash_daily_log`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `process_name` | string | 29.0% / 26.8% | 100.0% | 49.4% / 31.0% |
| `application_version` | string | 29.0% / 26.8% | 100.0% | 49.4% / 30.9% |
| `crash_count` | string | 29.0% / 26.8% | 100.0% | 49.4% / 30.9% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `application_performance_daily_summary`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `application_name` | string | 99.7% / 99.7% | 100.0% | 99.9% / 99.9% |
| `metric_name` | string | 99.7% / 99.7% | 100.0% | 99.9% / 99.9% |
| `metric_value` | string | 99.7% / 99.7% | 100.0% | 99.9% / 99.9% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `battery_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `battery_model` | string | 100.0% / 99.9% | 100.0% | 99.9% / 99.9% |
| `designed_capacity_mwh` | string | 99.8% / 99.6% | 100.0% | 33.6% / 33.9% |
| `current_full_charge_capacity_mwh` | string | 99.8% / 99.6% | 100.0% | 33.6% / 33.9% |
| `capacity_remaining` | string | 99.8% / 99.6% | 100.0% | 33.6% / 33.9% |
| `battery_cycle_count` | string | 99.8% / 99.6% | 100.0% | 33.6% / 33.9% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `battery_condition` | string | 99.9% / 99.8% | 100.0% | 0.0% / 0.0% |

### `device_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `device_ipv4_address` | string | 98.8% / 98.9% | 100.0% | 99.7% / 99.7% |
| `operating_system` | string | 100.0% / 100.0% | 100.0% | 99.9% / 100.0% |
| `os_version` | string | 95.6% / 99.5% | 100.0% | 100.0% / 100.0% |
| `chassis_type` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `is_virtual` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `serial_number` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `model` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `manufacturer` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `cpu` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `ram_gb` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `network_dns_server` | string | 98.5% / 98.5% | 100.0% | 99.7% / 99.7% |
| `network_gateway` | string | 99.9% / 99.9% | 100.0% | 99.7% / 99.7% |
| `device_last_online_ts` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `device_last_reboot_ts` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `reboot_required` | string | 100.0% / 100.0% | 100.0% | 99.9% / 98.2% |
| `device_uptime_days` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `disk_total_space_gb` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `disk_free_space_gb` | string | 100.0% / 99.9% | 100.0% | 100.0% / 100.0% |
| `disk_used_percent` | string | 100.0% / 99.9% | 100.0% | 100.0% / 100.0% |
| `last_logged_in_user` | string | 99.9% / 99.9% | 100.0% | 99.9% / 99.9% |
| `domain` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `os_install_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `bios_version` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `ad_primary_user` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `cpu_architecture` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `custom_tags` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `os_release_id` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `provisioning_method` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `operating_system_build_number` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `device_first_seen_ts` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `win11_tpm_compatible` | string | 0.0% / 0.0% | 100.0% | 11.6% / 9.3% |
| `primary_disk_total_space_gb` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `win11_secure_boot_compatible` | string | 0.0% / 0.0% | 100.0% | 11.6% / 9.3% |
| `country` | string | 0.0% / 0.0% | 100.0% | 4.6% / 6.0% |
| `fqdn` | string | 99.9% / 99.9% | 100.0% | 99.9% / 100.0% |
| `os_available_ram_gb` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `device_role_type` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `provisioning_role` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `primary_disk_free_space_gb` | string | 100.0% / 99.9% | 100.0% | 100.0% / 100.0% |
| `win11_processor_compatible` | string | 0.0% / 0.0% | 100.0% | 11.6% / 9.3% |
| `bios_release_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `win11_memory_compatible` | string | 0.0% / 0.0% | 100.0% | 11.6% / 9.3% |
| `last_managed_reboot_triggered_ts` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `cpu_total_cores` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `ram_slots_unused` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `cpu_speed` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `cpu_logical_processors` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `ram_max_capacity_gb` | string | 0.0% / 0.0% | 100.0% | 96.4% / 94.0% |
| `ram_slots_used` | string | 0.0% / 0.0% | 100.0% | 100.0% / 100.0% |
| `cpu_system_type` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `action_lock_status` | string | 100.0% / 99.9% | 100.0% | 100.0% / 100.0% |
| `cpu_physical_processors` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `hardware_model` | string | 0.0% / 100.0% | 100.0% | 0.0% / 0.0% |
| `managed_by` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_ready` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_activated` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `secure_boot_certificate_status` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_enabled` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_owned` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_version` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |
| `tpm_present` | string | 0.0% / 0.0% | 100.0% | 0.0% / 0.0% |

### `device_disk_latency_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | – / 100.0% | 100.0% | – / 100.0% |
| `computer_id` | string | – / 100.0% | 100.0% | – / 100.0% |
| `disk` | string | – / 96.9% | 100.0% | – / 96.4% |
| `metric_type` | string | – / 100.0% | 100.0% | – / 100.0% |
| `latency_ms` | string | – / 96.9% | 100.0% | – / 96.3% |
| `load_date` | string | – / 100.0% | 100.0% | – / 100.0% |
| `dataproc_processed_ts` | timestamp | – / 100.0% | 100.0% | – / 100.0% |
| `tanium_collected_ts` | timestamp | – / 100.0% | 100.0% | – / 100.0% |

### `device_driver_errors_daily_detail`

No Mac rows on the sample days.

### `device_drivers_daily_detail`

No Mac rows on the sample days.

### `device_performance_category_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | – / – |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | – / – |
| `performance_key` | string | 99.9% / 99.9% | 100.0% | – / – |
| `performance_value` | string | 99.9% / 99.9% | 100.0% | – / – |
| `health_status` | string | 95.8% / 95.7% | 100.0% | – / – |
| `load_date` | string | 100.0% / 100.0% | 100.0% | – / – |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | – / – |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | – / – |

### `device_performance_daily_summary`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `performance_overall_score` | string | 98.2% / 96.6% | 100.0% | 95.9% / 96.0% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `avg_memory_utilization` | string | 98.4% / 96.6% | 100.0% | 95.7% / 95.9% |
| `avg_cpu_kernel_utilization` | string | 97.6% / 96.1% | 100.0% | 96.1% / 96.3% |
| `avg_cpu_utilization` | string | 97.7% / 96.0% | 100.0% | 96.1% / 96.3% |
| `memory_pressure_sample_count` | string | 98.0% / 98.0% | 100.0% | 0.0% / 0.0% |
| `memory_pressure_avg` | string | 98.0% / 98.0% | 100.0% | 0.0% / 0.0% |
| `memory_pressure_min` | string | 98.0% / 98.0% | 100.0% | 0.0% / 0.0% |
| `memory_pressure_max` | string | 98.0% / 98.0% | 100.0% | 0.0% / 0.0% |
| `memory_pressure_lookback_hours` | string | 98.0% / 98.0% | 100.0% | 0.0% / 0.0% |
| `max_cpu_queue_length` | string | 0.0% / 0.0% | 100.0% | 0.0% / 96.0% |
| `max_cpu_kernel_utilization` | string | 0.0% / 96.2% | 100.0% | 0.0% / 96.3% |
| `avg_cpu_queue_length` | string | 0.0% / 0.0% | 100.0% | 0.0% / 95.6% |
| `avg_cpu_interrupt` | string | 0.0% / 0.0% | 100.0% | 0.0% / 96.3% |
| `max_cpu_interrupt` | string | 0.0% / 0.0% | 100.0% | 0.0% / 96.3% |
| `avg_cpu_dpc` | string | 0.0% / 0.0% | 100.0% | 0.0% / 96.3% |
| `max_cpu_utilization` | string | 0.0% / 96.1% | 100.0% | 0.0% / 96.3% |

### `device_performance_event_daily_summary`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `event_category` | string | 98.8% / 98.5% | 100.0% | 88.6% / 86.9% |
| `event_match_count` | string | 98.8% / 98.5% | 100.0% | 88.6% / 86.8% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `dhcp_interface_daily_detail`

No Mac rows on the sample days.

### `event_details_daily_log`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `event_category` | string | 91.7% / 91.2% | 100.0% | 89.8% / 83.7% |
| `event_evidence` | string | 89.6% / 89.1% | 100.0% | 88.8% / 81.9% |
| `start_time_utc` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `end_time_utc` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `gpu_utilization_daily_detail`

No Mac rows on the sample days.

### `hygiene_checks_daily_summary`

No Mac rows on the sample days.

### `installed_application_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `application_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `application_version` | string | 93.6% / 93.5% | 100.0% | 99.2% / 99.2% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `application_vendor` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `network_adapter_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `adapter_name` | string | 99.9% / 99.9% | 100.0% | 98.8% / 98.6% |
| `adapter_manufacturer` | string | 99.9% / 99.9% | 100.0% | 98.8% / 98.6% |
| `adapter_type` | string | 92.2% / 91.8% | 100.0% | 98.8% / 98.6% |
| `mac_address` | string | 99.9% / 99.9% | 100.0% | 98.8% / 98.5% |
| `adapter_speed` | string | 1.0% / 0.9% | 100.0% | 93.0% / 91.4% |
| `network_connection_id` | string | 92.2% / 91.8% | 100.0% | 32.9% / 37.7% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `remediation_action_log`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `load_date` | date | – / 100.0% | 100.0% | – / 100.0% |
| `run_date` | date | – / 100.0% | 100.0% | – / 100.0% |
| `action` | string | – / 100.0% | 100.0% | – / 100.0% |
| `action_version` | string | – / 100.0% | 100.0% | – / 100.0% |
| `model_version` | string | – / 100.0% | 100.0% | – / 100.0% |
| `computer_id` | string | – / 100.0% | 100.0% | – / 100.0% |
| `computer_name` | string | – / 100.0% | 100.0% | – / 100.0% |
| `serial_number` | string | – / 100.0% | 100.0% | – / 100.0% |
| `os` | string | – / 100.0% | 100.0% | – / 100.0% |
| `target_key` | string | – / 100.0% | 100.0% | – / 100.0% |
| `remediation_tag` | string | – / 100.0% | 100.0% | – / 100.0% |
| `dispatched_ts` | timestamp | – / 100.0% | 100.0% | – / 100.0% |
| `completed_ts` | timestamp | – / 100.0% | 100.0% | – / 100.0% |
| `status` | string | – / 100.0% | 100.0% | – / 100.0% |
| `retry_count` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_total_gb_before` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_free_gb_before` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_total_gb_after` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_free_gb_after` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `freed_mb` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `precondition_detail` | string | – / 100.0% | 100.0% | – / 100.0% |
| `error` | string | – / 0.0% | 100.0% | – / 0.0% |
| `user_context` | string | – / 100.0% | 100.0% | – / 100.0% |
| `user_profile_resolved` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `cleanup_error_count` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `target_results` | string | – / 100.0% | 100.0% | – / 100.0% |
| `raw_result` | string | – / 100.0% | 100.0% | – / 100.0% |

### `storage_predictions_daily`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_id` | string | – / 100.0% | 100.0% | – / 100.0% |
| `computer_name` | string | – / 100.0% | 100.0% | – / 100.0% |
| `serial_number` | string | – / 100.0% | 100.0% | – / 99.9% |
| `domain` | string | – / 0.0% | 100.0% | – / 99.9% |
| `prediction_date` | date | – / 100.0% | 100.0% | – / 100.0% |
| `storage_risk_level` | string | – / 100.0% | 100.0% | – / 100.0% |
| `overall_severity` | string | – / 100.0% | 100.0% | – / 100.0% |
| `storage_reasons` | string | – / 100.0% | 100.0% | – / 100.0% |
| `first_flagged_date` | date | – / 100.0% | 100.0% | – / 100.0% |
| `days_in_current_state` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `is_newly_flagged` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_disk_low` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_smart_failure` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_disk_capacity_event` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_disk_latency` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_slow_boot` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `flag_disk_decline` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `disk_low_worsening` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `cross_stability_signal` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `disk_severity` | string | – / 16.0% | 16.0% | – / 40.7% |
| `smart_severity` | string | – / 0.0% | 0.0% | – / 19.6% |
| `disk_free_gb` | float64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_delta_7d` | float64 | – / 98.9% | 98.9% | – / 97.4% |
| `smart_days_in_window` | int64 | – / 0.0% | 0.0% | – / 96.9% |
| `smart_first_seen_in_window` | date | – / 0.0% | 0.0% | – / 19.6% |
| `diskcap_event_count_7d` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `disklat_event_count_7d` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `slow_boot_count_7d` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `disk_last_seen` | date | – / 100.0% | 100.0% | – / 100.0% |
| `source_data_date` | date | – / 100.0% | 100.0% | – / 100.0% |
| `data_is_stale` | bool | – / 100.0% | 100.0% | – / 100.0% |
| `load_date` | date | – / 100.0% | 100.0% | – / 100.0% |

### `system_events_daily_log`

No Mac rows on the sample days.

### `tanium_targets_daily`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `target_id` | string | – / 100.0% | 100.0% | – / 100.0% |
| `serial_number` | string | – / 100.0% | 100.0% | – / 100.0% |
| `computer_name` | string | – / 100.0% | 100.0% | – / 100.0% |
| `tag_1` | string | – / 100.0% | 100.0% | – / 100.0% |
| `tag_count` | int64 | – / 100.0% | 100.0% | – / 100.0% |
| `load_date` | date | – / 100.0% | 100.0% | – / 100.0% |

### `top_process_metric_daily_detail`

| Column | Type | Mac usable (early / late) | Mac non-NULL (late) | Windows usable (early / late) |
| :--- | :--- | ---: | ---: | ---: |
| `computer_name` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `computer_id` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `metric_category` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `process_name` | string | 99.4% / 99.1% | 100.0% | 99.2% / 99.2% |
| `metric` | string | 99.4% / 99.1% | 100.0% | 99.2% / 99.2% |
| `load_date` | string | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `dataproc_processed_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |
| `tanium_collected_ts` | timestamp | 100.0% / 100.0% | 100.0% | 100.0% / 100.0% |

### `wireless_network_daily_detail`

No Mac rows on the sample days.
