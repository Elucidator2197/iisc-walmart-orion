# Surprises

Each item has the number behind it; all numbers are computed by scripts in `scripts/` (this section: `e1b_headline.py`). Orion tables: row counts, dates and weekly counts are full-data; columns, distinct counts and duplicate tests come from a 1-in-20 PC sample (multiply sample duplicate counts by about 20). Tickets: full data.

## Headline

1. **Raw `core_readings_daily` has no rows for 12 weeks (2026-W31 to 2026-W42)**, while `fleet/telemetry` has 28,233,128 rows in those same weeks. Totals: raw 97,213,297 rows vs telemetry 126,382,143 rows (telemetry has 29,168,846 more).
2. **21 Orion tables exist twice with exactly the same row count**, once as raw JSON and once as store parquet (`data/raw/orion/<t>` and `data/store/fleet/extra/d3_*__<t>`): app_perf_by_app_daily, app_perf_daily, device_extra_daily, device_user_all_weekly, disk_latency_daily, driver_class_daily, events_daily, gpu_daily, intune_cert_daily, netadapter_daily, perf_category_daily, perf_extra_daily, remediation_actions, slowness_predictions, slowness_tanium_targets, stability_predictions, stability_tanium_targets, storage_predictions, system_events_daily, tanium_targets, user_profile_daily. The parquet copies are the smaller, faster ones.
3. **`data/store/tickets/_by_folder` is a full duplicate of `data/store/tickets/<week>.parquet`**: 3,954,917 of 3,954,917 ticket numbers are in both, 3,954,917 have the same sys_updated_on and 3,954,917 are identical on all 105 common columns. It adds only the columns `_week`, `_rank`, `_order` (1.6 GB on disk).
4. **Raw ServiceNow pull repeats tickets**: 4,481,277 rows but 3,954,917 distinct ticket numbers; 388,247 numbers appear more than once (526,360 surplus rows). 234,423 of them are identical copies, 136,473 are different versions of the ticket (different sys_updated_on). The store copy has exactly one row per ticket.
5. **The incoming and archived ticket files add no new tickets** (every ticket number is already in the stored tickets): `incoming_ext` 28,995 tickets, 0 not in store; `incoming_refresh` 46,931 tickets, 0 not in store; `incoming_completeness` 16,728 tickets, 0 not in store; `archive_tickets` 2,109,256 tickets, 0 not in store.
6. **46 byte-identical extra file copies** in the data folders, 402 MB (`DUPLICATE_FILES.csv`).
7. **Only 3.5% of the 3,954,917 tickets are linked to a PC** in `ticket_links` (pc_key empty for 96.5%); 78,093 distinct PCs are linked. In the ticket table itself, `linked` is true for 35,046 tickets (0.9%) and the host columns are empty for 56.9%.
8. **Tickets start on 2026-01-31 (first ISO week 2026-W05 has only 11,030 rows)**; from 2026-W06 about 103,121 per week. Most detailed Orion tables start much later: 2025-W37: 1 tables, 2026-W05: 8 tables, 2026-W06: 1 tables, 2026-W13: 1 tables, 2026-W16: 1 tables, 2026-W18: 2 tables, 2026-W29: 1 tables, 2026-W30: 14 tables (first week with rows).
9. **Impossible ticket dates**: `u_mitigation_time` runs from 2025-05-04 to 3036-08-05; `u_function_last_worked` starts 2024-06-01 (tickets only start 2026-01-31). The ServiceNow duration columns `business_duration`, `calendar_duration`, `u_service_restored_time` in the phase1 CSV are parsed as dates in 1970-1971 (807, 807 and 70 values): they are durations, not dates.
10. **Rows sit in a file of a different week than their own date** in 17 sources, e.g. `application_performance_daily_summ`: 4,021,047 of 270,497,801 rows; `device_drivers_daily_detail.jsonl_`: 2,930,727 of 3,618,264 rows; `device_performance_category_daily_`: 1,000,129 of 30,488,009 rows.
11. **CPU utilisation above 100%** in the readings: `cpu_util`: max 158 is above 100 in a percentage-named column.
12. **Two PC registries of different size**: `fleet/pcs` 439,223 PCs vs `fleet/pcs_base` 385,644 PCs (difference 53,579); `fleet_details.csv.gz` has 385,644 (identical to pcs_base, 1:1 on host).
13. **Columns whose type changes between weekly files** (text in some weeks, JSON in others): `device_extra_daily.parquet`, `remediation_actions.parquet`, `slowness_predictions.parquet`.
14. **181 columns are completely empty and 232 are constant** across the data sources (lists in section 3 below); for example `host` is 100% empty in `system_events_daily_log` and `installed_application_daily_detail`.

## Details (automatic lists)

Every number below comes from a script in `scripts/` (stats per source in `_work/stats/`, tables in this folder). Orion tables were profiled on a 1-in-20 PC sample (row counts, dates and weeks are full-data); tickets are full data.

## 1. Date coverage

- Raw Orion tables (38) start in these ISO weeks: 2025-W37 (1 tables), 2026-W05 (8 tables), 2026-W06 (1 tables), 2026-W13 (1 tables), 2026-W16 (1 tables), 2026-W18 (1 tables), 2026-W29 (1 tables), 2026-W30 (14 tables), 2026-W31 (2 tables), 2026-W32 (1 tables), 2026-W33 (1 tables), 2026-W37 (4 tables), 2026-W42 (2 tables).
- Ticket sources first..last ISO week: `incidents.jsonl_gz` 2026-W05..2026-W43; `W.parquet` 2026-W05..2026-W43; `W.parquet` 2026-W05..2026-W43.
- `data__raw__phase1__SNOW_Data_1.csv` has 68 ISO weeks with no rows inside its own range: 2024-W17, 2024-W18, 2024-W19, 2024-W20, 2024-W21, 2024-W22, 2024-W23, 2024-W24, 2024-W25, 2024-W26, 2024-W27, 2024-W28 ....
- `data__incoming__PULL_MANIFEST_D3.csv` has 21 ISO weeks with no rows inside its own range: 2026-W22, 2026-W23, 2026-W24, 2026-W25, 2026-W26, 2026-W27, 2026-W28, 2026-W29, 2026-W30, 2026-W31, 2026-W32, 2026-W33 ....
- `data__raw__orion__core_readings_daily.jsonl_gz` has 12 ISO weeks with no rows inside its own range: 2026-W31, 2026-W32, 2026-W33, 2026-W34, 2026-W35, 2026-W36, 2026-W37, 2026-W38, 2026-W39, 2026-W40, 2026-W41, 2026-W42.
- `data__incoming__fleet_names__drivers_snapshots.parquet` has 6 ISO weeks with no rows inside its own range: 2026-W32, 2026-W33, 2026-W34, 2026-W36, 2026-W37, 2026-W38.
- `data__store__fleet__extra__d3_remediation__remediation_actions.parquet` has 2 ISO weeks with no rows inside its own range: 2026-W31, 2026-W32.
- `data__raw__orion__remediation_actions.jsonl_gz` has 2 ISO weeks with no rows inside its own range: 2026-W31, 2026-W32.

## 2. Same table in two places: row counts

- `app_perf_daily`: raw 88,635,794 rows vs store copy 88,635,794 rows (identical).
- `app_perf_by_app_daily`: raw 88,635,794 rows vs store copy 88,635,794 rows (identical).
- `device_extra_daily`: raw 88,635,583 rows vs store copy 88,635,583 rows (identical).
- `driver_class_daily`: raw 16,411,709 rows vs store copy 16,411,709 rows (identical).
- `events_daily`: raw 87,321,504 rows vs store copy 87,321,504 rows (identical).
- `disk_latency_daily`: raw 24,433,010 rows vs store copy 24,433,010 rows (identical).
- `gpu_daily`: raw 57,004,251 rows vs store copy 57,004,251 rows (identical).
- `intune_cert_daily`: raw 2,948,633 rows vs store copy 2,948,633 rows (identical).
- `user_profile_daily`: raw 2,948,629 rows vs store copy 2,948,629 rows (identical).
- `netadapter_daily`: raw 88,643,667 rows vs store copy 88,643,667 rows (identical).
- `perf_category_daily`: raw 46,148,006 rows vs store copy 46,148,006 rows (identical).
- `perf_extra_daily`: raw 88,644,491 rows vs store copy 88,644,491 rows (identical).
- `slowness_predictions`: raw 2,386,344 rows vs store copy 2,386,344 rows (identical).
- `stability_predictions`: raw 1,194,036 rows vs store copy 1,194,036 rows (identical).
- `storage_predictions`: raw 3,868,387 rows vs store copy 3,868,387 rows (identical).
- `remediation_actions`: raw 32,460 rows vs store copy 32,460 rows (identical).
- `system_events_daily`: raw 64,159,579 rows vs store copy 64,159,579 rows (identical).
- `slowness_tanium_targets`: raw 391,078 rows vs store copy 391,078 rows (identical).
- `stability_tanium_targets`: raw 271,029 rows vs store copy 271,029 rows (identical).
- `tanium_targets`: raw 142,873 rows vs store copy 142,873 rows (identical).
- `device_user_all_weekly`: raw 19,642,113 rows vs store copy 19,642,113 rows (identical).
- `core_readings_daily`: raw 97,213,297 rows vs `fleet/telemetry` 126,382,143 rows.

## 3. Odd values found by the automatic checks (counts)

- **constant column**: 232 columns/cases in 48 sources.
- **all-empty column**: 181 columns/cases in 14 sources.
- **duplicate column**: 146 columns/cases in 65 sources.
  - `archive__artifacts.parquet`: `cat_boot` and `cat_logon` are identical in every row
  - `archive__artifacts.parquet`: `cat_boot` and `cat_system_crash` are identical in every row
  - `archive__data_old__daily__extra__application_performance_dai`: `day` and `load_date` are identical in every row
  - `archive__data_old__daily__extra__battery_daily_detail.parque`: `day` and `load_date` are identical in every row
  - `archive__data_old__daily__extra__device_daily_detail.parquet`: `day` and `load_date` are identical in every row
  - `archive__data_old__daily__extra__device_driver_errors_daily_`: `day` and `load_date` are identical in every row
- **negative in non-negative column**: 54 columns/cases in 6 sources.
  - `raw__orion__slowness_predictions.jsonl_gz`: `ctx_raw_avg_cpu_pct_zscore`: 1,082,668 negative values (min -3.474) in a column whose name suggests it cannot be negative
  - `raw__orion__slowness_predictions.jsonl_gz`: `ctx_raw_avg_kernel_pct_zscore`: 1,054,954 negative values (min -3.474) in a column whose name suggests it cannot be negative
  - `raw__orion__slowness_predictions.jsonl_gz`: `ctx_raw_avg_memory_pct_zscore`: 918,521 negative values (min -3.474) in a column whose name suggests it cannot be negative
  - `raw__orion__stability_predictions.jsonl_gz`: `ctx_raw_avg_cpu_pct_zscore`: 530,952 negative values (min -3.474) in a column whose name suggests it cannot be negative
  - `raw__orion__stability_predictions.jsonl_gz`: `ctx_raw_avg_kernel_pct_zscore`: 519,349 negative values (min -3.474) in a column whose name suggests it cannot be negative
  - `raw__orion__stability_predictions.jsonl_gz`: `ctx_raw_avg_memory_pct_zscore`: 425,220 negative values (min -3.474) in a column whose name suggests it cannot be negative
- **percentage above 100**: 50 columns/cases in 16 sources.
  - `archive__artifacts.parquet`: `bat_health_pct`: max 108.5 is above 100 in a percentage-named column
  - `archive__artifacts.parquet_v2`: `cpu_util`: max 138 is above 100 in a percentage-named column
  - `archive__data_old__daily__telemetry.parquet`: `cpu_util`: max 158 is above 100 in a percentage-named column
  - `archive__data_old__fleet__telemetry.parquet`: `cpu_util`: max 158 is above 100 in a percentage-named column
  - `incoming__retired_pcs__readings.jsonl_gz`: `cpu_util`: max 138 is above 100 in a percentage-named column
  - `raw__orion__core_readings_daily.jsonl_gz`: `cpu_util`: max 158 is above 100 in a percentage-named column
- **numbers stored as text**: 39 columns/cases in 16 sources.
  - `archive__data_old__daily__extra__application_performance_dai`: `metric_value`: stored as text but 99.9% of sampled values are numbers
  - `archive__data_old__daily__extra__battery_daily_detail.parque`: `battery_cycle_count`: stored as text but 100.0% of sampled values are numbers
  - `archive__data_old__daily__extra__battery_daily_detail.parque`: `designed_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
  - `archive__data_old__daily__extra__battery_daily_detail.parque`: `current_full_charge_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
  - `archive__data_old__daily__extra__device_daily_detail.parquet`: `ram_gb`: stored as text but 100.0% of sampled values are numbers
  - `archive__data_old__daily__extra__device_daily_detail.parquet`: `primary_disk_total_space_gb`: stored as text but 99.9% of sampled values are numbers
- **row in a file of another week**: 17 columns/cases in 17 sources.
  - `archive__data_old__tickets.parquet`: 48 of 2,109,256 rows have a primary-date week different from the week in their file path
  - `raw__orion__application_crash_daily_log.jsonl_gz`: 546,375 of 36,214,023 rows have a primary-date week different from the week in their file path
  - `raw__orion__application_performance_daily_summary.jsonl_gz`: 4,021,047 of 270,497,801 rows have a primary-date week different from the week in their file path
  - `raw__orion__battery_daily_detail.jsonl_gz`: 106,159 of 31,847,977 rows have a primary-date week different from the week in their file path
  - `raw__orion__device_daily_detail.jsonl_gz`: 496,364 of 35,486,450 rows have a primary-date week different from the week in their file path
  - `raw__orion__device_driver_errors_daily_detail.jsonl_gz`: 76,554 of 33,509,407 rows have a primary-date week different from the week in their file path
- **dates before 2000**: 8 columns/cases in 1 sources.
  - `raw__phase1__SNOW_Data_1.csv`: `business_duration`: 807 values before 2000-01-01
  - `raw__phase1__SNOW_Data_1.csv`: `calendar_duration`: 807 values before 2000-01-01
  - `raw__phase1__SNOW_Data_1.csv`: `u_major_incident_completion_time`: 1 values before 2000-01-01
  - `raw__phase1__SNOW_Data_1.csv`: `u_service_restored_time`: 70 values before 2000-01-01
  - `raw__phase1__SNOW_Data_1.csv`: `u_time_to_alert`: 9 values before 2000-01-01
  - `raw__phase1__SNOW_Data_1.csv`: `u_time_to_confirm`: 1 values before 2000-01-01
- **dates in the future**: 1 columns/cases in 1 sources.
  - `archive__artifacts.parquet_v10`: `ts`: 1,030 values after today (2026-10-27)

## 4. Things that could not be read or computed

- `data__store__fleet__extra__d3_device_extra__device_extra_daily.parquet`: file read with the fallback reader (mixed-type columns cast to text per file); first error was: ConversionException: Conversion Error: Error while reading file "<project>/data/store/fleet/extra/d3_device_extra__device_extra_daily/2026-W06.parquet": failed to cast col
- `data__store__fleet__extra__d3_predictions__slowness_predictions.parquet`: file read with the fallback reader (mixed-type columns cast to text per file); first error was: columns typed differently in different weekly files (text in some, JSON in others); read with the fallback from the start
- `data__store__fleet__extra__d3_remediation__remediation_actions.parquet`: file read with the fallback reader (mixed-type columns cast to text per file); first error was: columns typed differently in different weekly files (text in some, JSON in others); read with the fallback from the start
