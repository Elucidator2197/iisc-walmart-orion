# data__store__fleet__extra__d3_predictions__slowness_predictions.parquet

- **Source id:** `data__store__fleet__extra__d3_predictions__slowness_predictions.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 7 (total 88.2 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_predictions__slowness_predictions`
- **Rows (full data):** 2,386,344  | **Columns:** 65
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 6.6 s)

## What one row is

no tested key is unique. Closest: pc_key + date (day) + computer_id -> 1,946,568 rows, 1,946,568 distinct, 0 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 1,946,568 | 132,767 | 1,813,801 | no |
| pc_key + date (day) | 1,946,568 | 1,944,424 | 2,144 | no |
| pc_key + day (day) | 1,946,568 | 1,944,424 | 2,144 | no |
| serial | 2,293,714 | 209,998 | 2,083,716 | no |
| serial + date (day) | 2,293,714 | 2,289,778 | 3,936 | no |
| serial + day (day) | 2,293,714 | 2,289,778 | 3,936 | no |
| pc_key + date (day) + reason_n_codes | 1,946,568 | 1,944,439 | 2,129 | no |
| pc_key + date (day) + computer_id | 1,946,568 | 1,946,568 | 0 | yes |
| pc_key + date (day) + is_newly_flagged | 1,946,568 | 1,944,734 | 1,834 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on pc_key + date (day): 665 keys appear more than once, 2,144 surplus rows; 0 of those keys have identical copies (same values), 665 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 2,386,344 | 0 | 7 | 7 | 252,737 / 351,478 / 401,501 | none |
| `day` | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 2,386,344 | 0 | 7 | 7 | 252,737 / 351,478 / 401,501 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_predictions__slowness_predictions.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,386,344 | 7 | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 132,767 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 18.43% | 132,767 |  | <id: 132,767 distinct> |
| `date` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-10-12 00:00:00 ; 2026-09-13 00:00:00 ; 2026-10-19 00:00:00 ; 2026-09-27 00:00:00 ; 2026-10-17 00:00:00 |
| `serial` | VARCHAR | 3.89% | 209,998 |  | <id: 209,998 distinct> |
| `computer_id` | VARCHAR | 0.00% | 143,791 |  | <id: 143,791 distinct> |
| `day` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-10-12 00:00:00 ; 2026-09-13 00:00:00 ; 2026-10-19 00:00:00 ; 2026-09-27 00:00:00 ; 2026-10-17 00:00:00 |
| `model` | VARCHAR | 0.00% | 1 |  | slowness (2,386,344) |
| `risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (2,386,344) |
| `risk_score` | DOUBLE | 0.00% | 8,001 | 0.2 .. 1 | 0.6623 ; 1 ; 0.9188 ; 0.7224 ; 0.3799 |
| `days_in_current_state` | BIGINT | 0.00% | 45 | 1 .. 45 | 4 ; 5 ; 41 ; 3 ; 1 |
| `total_scored` | BIGINT | 0.00% | 45 | 336546 .. 357174 | 337807 ; 342669 ; 336546 ; 354774 ; 337155 |
| `flag_rate` | DOUBLE | 0.00% | 43 | 0.1387 .. 0.1743 | 0.1677 ; 0.1452 ; 0.1708 ; 0.1473 ; 0.1713 |
| `days_since_first_flagged` | BIGINT | 0.00% | 45 | 0 .. 44 | 3 ; 4 ; 40 ; 2 ; 0 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_score` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `reason_cpu` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_mem` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_n_codes` | BIGINT | 0.00% | 4 | 1 .. 4 | 3 ; 4 ; 2 ; 1 |
| `ctx_raw_acpi_event_count_7d` | DOUBLE | 0.35% | 208 | 0 .. 20634 | 0 ; 1 ; 3 ; 7 ; 2 |
| `ctx_raw_acpi_event_count_ewma` | DOUBLE | 0.30% | 2,528 | 0 .. 3121 | 0 ; 0.1031 ; 0.0102 ; 0.2063 ; 0.0819 |
| `ctx_raw_avg_cpu_pct_7d_avg` | DOUBLE | 0.35% | 1,541 | 2 .. 159 | 33.14 ; 86 ; 41.86 ; 39.6 ; 25.71 |
| `ctx_raw_avg_cpu_pct_ewma` | DOUBLE | 0.30% | 453,540 | 2.113 .. 125 | 33.23 ; 86 ; 42.65 ; 33.89 ; 27.49 |
| `ctx_raw_avg_cpu_pct_zscore` | DOUBLE | 1.63% | 60,557 | -3.474 .. 3.474 | -0.6225 ; 0 ; -1.06 ; 0.0383 ; 0.4033 |
| `ctx_raw_avg_kernel_pct_7d_avg` | DOUBLE | 0.51% | 1,095 | 0 .. 89 | 18.29 ; 47 ; 23 ; 17 ; 14 |
| `ctx_raw_avg_kernel_pct_ewma` | DOUBLE | 0.38% | 292,742 | 0 .. 95 | 18.39 ; 47 ; 23.36 ; 14.16 ; 15.15 |
| `ctx_raw_avg_kernel_pct_zscore` | DOUBLE | 2.13% | 56,949 | -3.474 .. 3.474 | -0.7335 ; 0 ; -1.079 ; 0.4082 ; 0.4635 |
| `ctx_raw_avg_memory_pct_7d_avg` | DOUBLE | 0.52% | 1,363 | 9 .. 99 | 78.14 ; 85 ; 67.57 ; 72.2 ; 72.14 |
| `ctx_raw_avg_memory_pct_ewma` | DOUBLE | 0.38% | 505,268 | 10.83 .. 100 | 79.01 ; 85 ; 66.06 ; 69.22 ; 75.44 |
| `ctx_raw_avg_memory_pct_zscore` | DOUBLE | 2.38% | 58,914 | -3.474 .. 3.474 | -1.79 ; 0 ; -1.228 ; 0.2019 ; 0.8288 |
| `ctx_raw_battery_health_pct` | DOUBLE | 16.59% | 1,092 | 0 .. 137.1 | 72.4 ; 63.1 ; 73.5 ; 85.8 ; 53.2 |
| `ctx_raw_cpu_throttle_count_7d` | DOUBLE | 0.35% | 180 | 0 .. 696 | 0 ; 3 ; 12 ; 6 ; 7 |
| `ctx_raw_cpu_throttle_count_ewma` | DOUBLE | 0.30% | 27,617 | 0 .. 121.2 | 0 ; 0.4727 ; 1.558 ; 0.4392 ; 0.9484 |
| `ctx_raw_display_tdr_count_7d` | DOUBLE | 0.35% | 36 | 0 .. 61 | 0 ; 9 ; 17 ; 2 ; 1 |
| `ctx_raw_display_tdr_count_ewma` | DOUBLE | 0.30% | 243 | 0 .. 25.97 | 0 ; 1.209 ; 1.978 ; 0.2937 ; 0.0258 |
| `ctx_raw_driver_crash_count_7d` | DOUBLE | 0.35% | 58 | 0 .. 180 | 0 ; 7 ; 1 ; 3 ; 5 |
| `ctx_raw_driver_crash_count_ewma` | DOUBLE | 0.30% | 3,618 | 0 .. 22.7 | 0 ; 0.3234 ; 1 ; 0.065 ; 0.0394 |
| `ctx_raw_kernel_power_error_count_7d` | DOUBLE | 0.35% | 4 | 0 .. 4 | 0 |
| `ctx_raw_kernel_power_error_count_ewma` | DOUBLE | 0.30% | 20 | 0 .. 0.6031 | 0 ; 0.0205 |
| `ctx_raw_service_crash_count_7d` | DOUBLE | 0.35% | 1 | 0 .. 0 | 0 |
| `ctx_raw_service_crash_count_ewma` | DOUBLE | 0.30% | 1 | 0 .. 0 | 0 |
| `ctx_raw_slow_boot_count_7d` | DOUBLE | 0.35% | 54 | 0 .. 149 | 2 ; 0 ; 5 ; 1 ; 14 |
| `ctx_raw_slow_boot_count_ewma` | DOUBLE | 0.30% | 15,118 | 0 .. 21.06 | 0.3885 ; 0 ; 0.7457 ; 0.1824 ; 0.065 |
| `ctx_raw_smart_disk_failure` | DOUBLE | 0.30% | 2 | 0 .. 1 | 0 ; 1 |
| `ctx_raw_storage_diag_count_7d` | DOUBLE | 0.35% | 9,997 | 0 .. 81703 | 0 ; 21099 ; 5 ; 8 ; 813 |
| `ctx_raw_storage_diag_count_ewma` | DOUBLE | 0.30% | 42,893 | 0 .. 1.224e+04 | 0 ; 2594 ; 3.572 ; 504 ; 0.7669 |
| `ctx_raw_stordiag_degraded_count_7d` | DOUBLE | 0.35% | 525 | 0 .. 9869 | 0 ; 4 ; 17 ; 7 ; 2 |
| `ctx_raw_stordiag_degraded_count_ewma` | DOUBLE | 0.30% | 6,807 | 0 .. 1305 | 0 ; 18.62 ; 0.0325 ; 0.655 ; 1.586 |
| `ctx_raw_stordiag_other_count_7d` | DOUBLE | 0.35% | 674 | 0 .. 61530 | 0 ; 4 ; 24 ; 21 ; 1 |
| `ctx_raw_stordiag_other_count_ewma` | DOUBLE | 0.30% | 7,543 | 0 .. 7759 | 0 ; 18.62 ; 0.1748 ; 0.655 ; 2.575 |
| `ctx_raw_stordiag_predictive_count_7d` | DOUBLE | 0.35% | 929 | 0 .. 10323 | 0 ; 5 ; 24 ; 113 ; 7 |
| `ctx_raw_stordiag_predictive_count_ewma` | DOUBLE | 0.30% | 12,730 | 0 .. 1568 | 0 ; 0.7669 ; 1.56 ; 11.36 ; 0.9898 |
| `ctx_raw_system_crash_count_7d` | DOUBLE | 0.35% | 45 | 0 .. 98 | 0 ; 1 ; 3 ; 4 ; 2 |
| `ctx_raw_system_crash_count_ewma` | DOUBLE | 0.30% | 4,793 | 0 .. 11.76 | 0 ; 0.2063 ; 0.5228 ; 0.0102 ; 0.0787 |
| `ctx_raw_unexpected_shutdown_count_7d` | DOUBLE | 0.35% | 96 | 0 .. 163 | 0 ; 1 ; 14 ; 6 ; 2 |
| `ctx_raw_unexpected_shutdown_count_ewma` | DOUBLE | 0.30% | 14,313 | 0 .. 21.11 | 0 ; 0.0102 ; 0.1981 ; 0.0516 ; 0.2063 |
| `ctx_raw_whea_error_count_7d` | DOUBLE | 0.35% | 2 | 0 .. 1 | 0 |
| `ctx_raw_whea_error_count_ewma` | DOUBLE | 0.30% | 11 | 0 .. 0.2063 | 0 |
| `ctx_raw_whea_warning_17_count_7d` | DOUBLE | 0.35% | 1,061 | 0 .. 76536 | 0 ; 1 ; 57 ; 2 ; 5 |
| `ctx_raw_whea_warning_17_count_ewma` | DOUBLE | 0.30% | 14,546 | 0 .. 1.004e+04 | 0 ; 0.3571 ; 0.0872 ; 0.2269 ; 7.541 |
| `ctx_raw_whea_warning_19_count_7d` | DOUBLE | 0.35% | 103 | 0 .. 47271 | 0 ; 1 ; 3 ; 8 ; 4 |
| `ctx_raw_whea_warning_19_count_ewma` | DOUBLE | 0.30% | 974 | 0 .. 6778 | 0 ; 0.0205 ; 0.2063 ; 0.25 ; 0.0129 |
| `ctx_raw_whea_warning_count_7d` | DOUBLE | 0.35% | 1,089 | 0 .. 76536 | 0 ; 1 ; 57 ; 2 ; 5 |
| `ctx_raw_whea_warning_count_ewma` | DOUBLE | 0.30% | 14,916 | 0 .. 1.004e+04 | 0 ; 0.3571 ; 0.0872 ; 0.2269 ; 0.0205 |

Full table: `dict/data__store__fleet__extra__d3_predictions__slowness_predictions.parquet.columns.csv`.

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
- `date` and `day` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_service_crash_count_7d` are identical in the sample but differ in 18 rows
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_whea_error_count_7d` are identical in the sample but differ in 20 rows
- `ctx_raw_service_crash_count_ewma` and `ctx_raw_whea_error_count_ewma` are identical in the sample but differ in 10 rows
- NOTE: file read with the fallback reader (mixed-type columns cast to text per file); first error was: columns typed differently in different weekly files (text in some, JSON in others); read with the fallback from the start

## Schema variation between files

All files have the same column names and types.
