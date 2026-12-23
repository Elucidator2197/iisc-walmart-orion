# data__raw__orion__slowness_predictions.jsonl_gz

- **Source id:** `data__raw__orion__slowness_predictions.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 7 (total 194.9 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/slowness_predictions`
- **Rows:** 2,386,344  | **Columns:** 65
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 379.4 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + computer_id -> 2,293,714 rows, 2,293,714 distinct, 0 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,293,714 | 135,243 | 2,158,471 | no |
| computer_name + day (day) | 2,293,714 | 2,291,104 | 2,610 | no |
| host | 2,293,714 | 135,243 | 2,158,471 | no |
| host + day (day) | 2,293,714 | 2,291,104 | 2,610 | no |
| computer_name + day (day) + reason_n_codes | 2,293,714 | 2,291,120 | 2,594 | no |
| computer_name + day (day) + computer_id | 2,293,714 | 2,293,714 | 0 | yes |
| computer_name + day (day) + is_newly_flagged | 2,293,714 | 2,291,476 | 2,238 | no |
| computer_name + day (day) + reason_cpu | 2,293,714 | 2,291,106 | 2,608 | no |
| computer_name + day (day) + reason_mem | 2,293,714 | 2,291,113 | 2,601 | no |
| computer_name + day (day) + days_in_current_state | 2,293,714 | 2,292,752 | 962 | no |
| computer_name + day (day) + total_scored | 2,293,714 | 2,291,104 | 2,610 | no |
| computer_name + day (day) + days_since_first_flagged | 2,293,714 | 2,292,752 | 962 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 839 keys appear more than once, 2,610 surplus rows; 0 of those keys have identical copies (same values), 839 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 2,386,344 | 0 | 7 | 7 | 252,737 / 351,478 / 401,501 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__slowness_predictions.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_predictions | 2,386,344 | 7 | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 135,243 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 3.88% | 135,243 |  | <id: 135,243 distinct> |
| `host` | VARCHAR | 3.88% | 135,243 |  | <id: 135,243 distinct> |
| `serial` | VARCHAR | 3.89% | 134,872 |  | <id: 134,872 distinct> |
| `computer_id` | VARCHAR | 0.00% | 143,791 |  | <id: 143,791 distinct> |
| `day` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-09-15 00:00:00 ; 2026-09-17 00:00:00 ; 2026-10-12 00:00:00 ; 2026-10-22 00:00:00 ; 2026-09-26 00:00:00 |
| `model` | VARCHAR | 0.00% | 1 |  | slowness (2,386,344) |
| `risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (2,386,344) |
| `risk_score` | DOUBLE | 0.00% | 8,001 | 0.2 .. 1 | 0.9952 ; 0.2781 ; 0.5446 ; 0.2417 ; 0.7336 |
| `days_in_current_state` | BIGINT | 0.00% | 45 | 1 .. 45 | 7 ; 9 ; 13 ; 1 ; 6 |
| `total_scored` | BIGINT | 0.00% | 45 | 336546 .. 357174 | 341380 ; 341627 ; 337807 ; 337572 ; 356026 |
| `flag_rate` | DOUBLE | 0.00% | 43 | 0.1387 .. 0.1743 | 0.1437 ; 0.143 ; 0.1677 ; 0.1683 ; 0.1464 |
| `days_since_first_flagged` | BIGINT | 0.00% | 45 | 0 .. 44 | 6 ; 8 ; 12 ; 0 ; 5 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_score` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `reason_cpu` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_mem` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_n_codes` | BIGINT | 0.00% | 4 | 1 .. 4 | 3 ; 4 ; 2 ; 1 |
| `ctx_raw_acpi_event_count_7d` | DOUBLE | 0.35% | 208 | 0 .. 20634 | 0 ; 1 ; 4 ; 2 ; 7 |
| `ctx_raw_acpi_event_count_ewma` | DOUBLE | 0.30% | 2,528 | 0 .. 3121 | 0 ; 0.0409 ; 0.0325 ; 0.0129 ; 0.0334 |
| `ctx_raw_avg_cpu_pct_7d_avg` | DOUBLE | 0.35% | 1,541 | 2 .. 159 | 46.71 ; 27 ; 36 ; 27.43 ; 54 |
| `ctx_raw_avg_cpu_pct_ewma` | DOUBLE | 0.30% | 453,540 | 2.113 .. 125 | 39.83 ; 27 ; 36 ; 26.15 ; 39.22 |
| `ctx_raw_avg_cpu_pct_zscore` | DOUBLE | 1.63% | 60,557 | -3.474 .. 3.474 | -1.304 ; 0 ; 0.5177 ; 0.9636 ; 0.228 |
| `ctx_raw_avg_kernel_pct_7d_avg` | DOUBLE | 0.51% | 1,095 | 0 .. 89 | 6.429 ; 15 ; 19 ; 15.86 ; 25 |
| `ctx_raw_avg_kernel_pct_ewma` | DOUBLE | 0.38% | 292,742 | 0 .. 95 | 5.662 ; 15 ; 19 ; 15.22 ; 18.56 |
| `ctx_raw_avg_kernel_pct_zscore` | DOUBLE | 2.13% | 56,949 | -3.474 .. 3.474 | -0.8493 ; 0 ; 0.2829 ; 0.9636 ; 0.4869 |
| `ctx_raw_avg_memory_pct_7d_avg` | DOUBLE | 0.52% | 1,363 | 9 .. 99 | 59.57 ; 52 ; 59 ; 57.43 ; 68 |
| `ctx_raw_avg_memory_pct_ewma` | DOUBLE | 0.38% | 505,268 | 10.83 .. 100 | 58.39 ; 52 ; 59 ; 58.78 ; 66.86 |
| `ctx_raw_avg_memory_pct_zscore` | DOUBLE | 2.38% | 58,914 | -3.474 .. 3.474 | -0.2055 ; 0 ; -0.4245 ; 0.9636 ; 0.7946 |
| `ctx_raw_battery_health_pct` | DOUBLE | 16.59% | 1,092 | 0 .. 137.1 | 79 ; 99.7 ; 98.1 ; 70.5 ; 73.6 |
| `ctx_raw_cpu_throttle_count_7d` | DOUBLE | 0.35% | 180 | 0 .. 696 | 0 ; 7 ; 5 ; 2 ; 9 |
| `ctx_raw_cpu_throttle_count_ewma` | DOUBLE | 0.30% | 27,617 | 0 .. 121.2 | 0 ; 1 ; 0.873 ; 0.1539 ; 1.357 |
| `ctx_raw_display_tdr_count_7d` | DOUBLE | 0.35% | 36 | 0 .. 61 | 0 ; 1 ; 2 |
| `ctx_raw_display_tdr_count_ewma` | DOUBLE | 0.30% | 243 | 0 .. 25.97 | 0 ; 0.0394 ; 0.1031 ; 0.0162 ; 0.0819 |
| `ctx_raw_driver_crash_count_7d` | DOUBLE | 0.35% | 58 | 0 .. 180 | 0 ; 1 ; 5 ; 7 ; 2 |
| `ctx_raw_driver_crash_count_ewma` | DOUBLE | 0.30% | 3,618 | 0 .. 22.7 | 0 ; 0.1317 ; 0.0205 ; 0.095 ; 0.0409 |
| `ctx_raw_kernel_power_error_count_7d` | DOUBLE | 0.35% | 4 | 0 .. 4 | 0 |
| `ctx_raw_kernel_power_error_count_ewma` | DOUBLE | 0.30% | 20 | 0 .. 0.6031 | 0 |
| `ctx_raw_service_crash_count_7d` | DOUBLE | 0.35% | 1 | 0 .. 0 | 0 |
| `ctx_raw_service_crash_count_ewma` | DOUBLE | 0.30% | 1 | 0 .. 0 | 0 |
| `ctx_raw_slow_boot_count_7d` | DOUBLE | 0.35% | 54 | 0 .. 149 | 0 ; 4 ; 1 ; 3 ; 2 |
| `ctx_raw_slow_boot_count_ewma` | DOUBLE | 0.30% | 15,118 | 0 .. 21.06 | 0 ; 1 ; 0.1508 ; 0.0992 ; 0.249 |
| `ctx_raw_smart_disk_failure` | DOUBLE | 0.30% | 2 | 0 .. 1 | 0 ; 1 |
| `ctx_raw_storage_diag_count_7d` | DOUBLE | 0.35% | 9,997 | 0 .. 81703 | 0 ; 30 ; 78 ; 6 ; 19544 |
| `ctx_raw_storage_diag_count_ewma` | DOUBLE | 0.30% | 42,893 | 0 .. 1.224e+04 | 0 ; 5.603 ; 1.687 ; 13.71 ; 9.799 |
| `ctx_raw_stordiag_degraded_count_7d` | DOUBLE | 0.35% | 525 | 0 .. 9869 | 0 ; 15 ; 2 ; 1 ; 4 |
| `ctx_raw_stordiag_degraded_count_ewma` | DOUBLE | 0.30% | 6,807 | 0 .. 1305 | 0 ; 2.802 ; 0.2988 ; 0.0409 ; 0.1766 |
| `ctx_raw_stordiag_other_count_7d` | DOUBLE | 0.35% | 674 | 0 .. 61530 | 0 ; 15 ; 4 ; 12 ; 11 |
| `ctx_raw_stordiag_other_count_ewma` | DOUBLE | 0.30% | 7,543 | 0 .. 7759 | 0 ; 2.802 ; 0.0162 ; 0.0701 ; 0.6353 |
| `ctx_raw_stordiag_predictive_count_7d` | DOUBLE | 0.35% | 929 | 0 .. 10323 | 0 ; 4 ; 6 ; 1 ; 117 |
| `ctx_raw_stordiag_predictive_count_ewma` | DOUBLE | 0.30% | 12,730 | 0 .. 1568 | 0 ; 0.5 ; 0.6852 ; 0.7573 ; 0.1513 |
| `ctx_raw_system_crash_count_7d` | DOUBLE | 0.35% | 45 | 0 .. 98 | 0 ; 1 ; 5 ; 2 ; 3 |
| `ctx_raw_system_crash_count_ewma` | DOUBLE | 0.30% | 4,793 | 0 .. 11.76 | 0 ; 0.0496 ; 0.0325 ; 0.0863 ; 0.065 |
| `ctx_raw_unexpected_shutdown_count_7d` | DOUBLE | 0.35% | 96 | 0 .. 163 | 0 ; 4 ; 1 ; 2 ; 3 |
| `ctx_raw_unexpected_shutdown_count_ewma` | DOUBLE | 0.30% | 14,313 | 0 .. 21.11 | 0 ; 0.0162 ; 0.3425 ; 0.0516 ; 0.0572 |
| `ctx_raw_whea_error_count_7d` | DOUBLE | 0.35% | 2 | 0 .. 1 | 0 |
| `ctx_raw_whea_error_count_ewma` | DOUBLE | 0.30% | 11 | 0 .. 0.2063 | 0 |
| `ctx_raw_whea_warning_17_count_7d` | DOUBLE | 0.35% | 1,061 | 0 .. 76536 | 0 ; 2 ; 1 ; 39 ; 2642 |
| `ctx_raw_whea_warning_17_count_ewma` | DOUBLE | 0.30% | 14,546 | 0 .. 1.004e+04 | 0 ; 0.1441 ; 0.2586 ; 0.1339 ; 0.0258 |
| `ctx_raw_whea_warning_19_count_7d` | DOUBLE | 0.35% | 103 | 0 .. 47271 | 0 ; 2 ; 1 ; 89 ; 3 |
| `ctx_raw_whea_warning_19_count_ewma` | DOUBLE | 0.30% | 974 | 0 .. 6778 | 0 ; 0.37 ; 0.13 ; 0.0325 ; 0.0162 |
| `ctx_raw_whea_warning_count_7d` | DOUBLE | 0.35% | 1,089 | 0 .. 76536 | 0 ; 2 ; 1 ; 39 ; 2642 |
| `ctx_raw_whea_warning_count_ewma` | DOUBLE | 0.30% | 14,916 | 0 .. 1.004e+04 | 0 ; 0.1441 ; 0.2586 ; 0.1339 ; 0.0258 |

Full table: `dict/data__raw__orion__slowness_predictions.jsonl_gz.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `model`: constant column (one distinct value, 0.0% null)
- `risk_level`: constant column (one distinct value, 0.0% null)
- `source_lag_days`: constant column (one distinct value, 0.0% null)
- `load_lag_days`: constant column (one distinct value, 0.0% null)
- `data_is_stale`: constant column (one distinct value, 0.0% null)
- `reason_score`: constant column (one distinct value, 0.0% null)
- `ctx_raw_avg_cpu_pct_7d_avg`: max 159 is above 100 in a percentage-named column
- `ctx_raw_avg_cpu_pct_ewma`: max 125 is above 100 in a percentage-named column
- `ctx_raw_avg_cpu_pct_zscore`: 1,082,668 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_avg_kernel_pct_zscore`: 1,054,954 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_avg_memory_pct_zscore`: 918,521 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_battery_health_pct`: max 137.1 is above 100 in a percentage-named column
- `ctx_raw_service_crash_count_7d`: constant column (one distinct value, 0.3% null)
- `ctx_raw_service_crash_count_ewma`: constant column (one distinct value, 0.3% null)
- `computer_name` and `host` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_service_crash_count_7d` are identical in the sample but differ in 18 rows
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_whea_error_count_7d` are identical in the sample but differ in 20 rows
- `ctx_raw_kernel_power_error_count_ewma` and `ctx_raw_service_crash_count_ewma` are identical in the sample but differ in 35 rows
- `ctx_raw_kernel_power_error_count_ewma` and `ctx_raw_whea_error_count_ewma` are identical in the sample but differ in 45 rows
