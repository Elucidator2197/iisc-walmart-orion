# data__store__fleet__extra__d3_predictions__stability_predictions.parquet

- **Source id:** `data__store__fleet__extra__d3_predictions__stability_predictions.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 7 (total 59.5 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_predictions__stability_predictions`
- **Rows:** 1,194,036  | **Columns:** 65
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.8 s)

## What one row is

one row per computer_id + date (day) (all 1,194,036 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 1,177,977 | 83,534 | 1,094,443 | no |
| pc_key + date (day) | 1,177,977 | 1,177,455 | 522 | no |
| pc_key + day (day) | 1,177,977 | 1,177,455 | 522 | no |
| computer_id | 1,194,036 | 85,421 | 1,108,615 | no |
| computer_id + date (day) | 1,194,036 | 1,194,036 | 0 | yes |
| computer_id + day (day) | 1,194,036 | 1,194,036 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 1,194,036 | 0 | 7 | 7 | 131,786 / 173,000 / 204,362 | none |
| `day` | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 1,194,036 | 0 | 7 | 7 | 131,786 / 173,000 / 204,362 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_predictions__stability_predictions.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 1,194,036 | 7 | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 83,534 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 1.34% | 83,534 |  | <id: 83,534 distinct> |
| `date` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-10-06 00:00:00 ; 2026-10-20 00:00:00 ; 2026-09-20 00:00:00 ; 2026-09-24 00:00:00 ; 2026-09-14 00:00:00 |
| `serial` | VARCHAR | 1.35% | 83,678 |  | <id: 83,678 distinct> |
| `computer_id` | VARCHAR | 0.00% | 85,421 |  | <id: 85,421 distinct> |
| `day` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-10-06 00:00:00 ; 2026-10-20 00:00:00 ; 2026-09-20 00:00:00 ; 2026-09-24 00:00:00 ; 2026-09-14 00:00:00 |
| `model` | VARCHAR | 0.00% | 1 |  | stability (1,194,036) |
| `risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (1,194,036) |
| `risk_score` | DOUBLE | 0.00% | 369 | 0.05 .. 0.3333 | 0.0949 ; 0.1694 ; 0.0528 ; 0.0815 ; 0.0644 |
| `days_in_current_state` | BIGINT | 0.00% | 45 | 1 .. 45 | 28 ; 41 ; 1 ; 3 ; 6 |
| `total_scored` | BIGINT | 0.00% | 45 | 336546 .. 357174 | 353451 ; 336953 ; 341129 ; 355190 ; 341489 |
| `flag_rate` | DOUBLE | 0.00% | 43 | 0.0645 .. 0.0895 | 0.0682 ; 0.0818 ; 0.0845 ; 0.0778 ; 0.0788 |
| `days_since_first_flagged` | BIGINT | 0.00% | 45 | 0 .. 44 | 27 ; 40 ; 0 ; 2 ; 5 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_score` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `reason_shutdown` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_crash` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_n_codes` | BIGINT | 0.00% | 3 | 1 .. 3 | 2 ; 1 ; 3 |
| `ctx_raw_acpi_event_count_7d` | DOUBLE | 1.38% | 140 | 0 .. 1990 | 0 ; 1 ; 5 ; 3 ; 2 |
| `ctx_raw_acpi_event_count_ewma` | DOUBLE | 0.44% | 3,992 | 0 .. 212.3 | 0 ; 0.0291 ; 0.0129 ; 0.0819 ; 0.8432 |
| `ctx_raw_avg_cpu_pct_7d_avg` | DOUBLE | 1.38% | 1,269 | 0 .. 112 | 5.571 ; 10 ; 9 ; 24.86 ; 15 |
| `ctx_raw_avg_cpu_pct_ewma` | DOUBLE | 0.44% | 345,475 | 0 .. 112 | 4.799 ; 10 ; 27.83 ; 25.38 ; 13.89 |
| `ctx_raw_avg_cpu_pct_zscore` | DOUBLE | 2.45% | 53,485 | -3.474 .. 3.474 | 1.357 ; -0.5736 ; 1.762 ; 0.1132 ; 0.2048 |
| `ctx_raw_avg_kernel_pct_7d_avg` | DOUBLE | 1.43% | 718 | 0 .. 73.43 | 2.714 ; 6 ; 4.429 ; 12.43 ; 8.429 |
| `ctx_raw_avg_kernel_pct_ewma` | DOUBLE | 0.47% | 217,586 | 0 .. 89 | 2.4 ; 6 ; 5.075 ; 13.13 ; 7.67 |
| `ctx_raw_avg_kernel_pct_zscore` | DOUBLE | 2.68% | 44,503 | -3.474 .. 3.474 | 0.671 ; -0.7121 ; 0.9298 ; 0.3126 ; 0.3192 |
| `ctx_raw_avg_memory_pct_7d_avg` | DOUBLE | 1.48% | 1,473 | 6.714 .. 98.43 | 49.14 ; 17 ; 74.86 ; 57.14 ; 81.29 |
| `ctx_raw_avg_memory_pct_ewma` | DOUBLE | 0.49% | 469,436 | 6.51 .. 98 | 46.65 ; 17 ; 76.03 ; 59.05 ; 78.93 |
| `ctx_raw_avg_memory_pct_zscore` | DOUBLE | 3.37% | 55,312 | -3.474 .. 3.474 | 1.277 ; -1.845 ; 0.5698 ; 0.0927 ; -0.4116 |
| `ctx_raw_battery_health_pct` | DOUBLE | 57.25% | 991 | 0 .. 981.4 | 74.2 ; 100 ; 99.9 ; 63.3 ; 99.4 |
| `ctx_raw_cpu_throttle_count_7d` | DOUBLE | 1.38% | 255 | 0 .. 1728 | 0 ; 5 ; 84 ; 4 ; 96 |
| `ctx_raw_cpu_throttle_count_ewma` | DOUBLE | 0.44% | 47,159 | 0 .. 298.1 | 0 ; 0.7121 ; 12.39 ; 0.3016 ; 0.5653 |
| `ctx_raw_display_tdr_count_7d` | DOUBLE | 1.38% | 41 | 0 .. 264 | 0 ; 2 ; 1 ; 3 ; 10 |
| `ctx_raw_display_tdr_count_ewma` | DOUBLE | 0.44% | 916 | 0 .. 261 | 0 ; 0.2331 ; 0.165 ; 0.0387 ; 0.1637 |
| `ctx_raw_driver_crash_count_7d` | DOUBLE | 1.38% | 71 | 0 .. 166 | 0 ; 1 ; 3 ; 2 ; 7 |
| `ctx_raw_driver_crash_count_ewma` | DOUBLE | 0.44% | 2,197 | 0 .. 22.42 | 0 ; 0.0205 ; 0.13 ; 0.0734 ; 0.315 |
| `ctx_raw_kernel_power_error_count_7d` | DOUBLE | 1.38% | 8 | 0 .. 7 | 0 |
| `ctx_raw_kernel_power_error_count_ewma` | DOUBLE | 0.44% | 27 | 0 .. 0.9504 | 0 ; 0.0625 |
| `ctx_raw_service_crash_count_7d` | DOUBLE | 1.38% | 1 | 0 .. 0 | 0 |
| `ctx_raw_service_crash_count_ewma` | DOUBLE | 0.44% | 1 | 0 .. 0 | 0 |
| `ctx_raw_slow_boot_count_7d` | DOUBLE | 1.38% | 60 | 0 .. 77 | 0 ; 2 ; 7 ; 1 ; 4 |
| `ctx_raw_slow_boot_count_ewma` | DOUBLE | 0.44% | 12,098 | 0 .. 23 | 0 ; 0.3275 ; 0.0129 ; 0.0162 ; 0.9008 |
| `ctx_raw_smart_disk_failure` | DOUBLE | 0.44% | 2 | 0 .. 1 | 0 ; 1 |
| `ctx_raw_storage_diag_count_7d` | DOUBLE | 1.38% | 56,159 | 0 .. 119039 | 0 ; 8 ; 48 ; 66789 ; 74388 |
| `ctx_raw_storage_diag_count_ewma` | DOUBLE | 0.44% | 298,463 | 0 .. 22040 | 0 ; 2 ; 7.582 ; 9093 ; 1.064e+04 |
| `ctx_raw_stordiag_degraded_count_7d` | DOUBLE | 1.38% | 2,522 | 0 .. 41041 | 0 ; 24 ; 81 ; 2 ; 3 |
| `ctx_raw_stordiag_degraded_count_ewma` | DOUBLE | 0.44% | 34,451 | 0 .. 10848 | 0 ; 3.791 ; 13.76 ; 0.1334 ; 0.18 |
| `ctx_raw_stordiag_other_count_7d` | DOUBLE | 1.38% | 2,738 | 0 .. 41041 | 0 ; 24 ; 81 ; 2 ; 3 |
| `ctx_raw_stordiag_other_count_ewma` | DOUBLE | 0.44% | 39,213 | 0 .. 11192 | 0 ; 3.791 ; 13.76 ; 0.1334 ; 0.18 |
| `ctx_raw_stordiag_predictive_count_7d` | DOUBLE | 1.38% | 1,840 | 0 .. 23727 | 0 ; 228 ; 236 ; 51 ; 91 |
| `ctx_raw_stordiag_predictive_count_ewma` | DOUBLE | 0.44% | 82,823 | 0 .. 5712 | 0 ; 34.74 ; 36.47 ; 10.19 ; 8.693 |
| `ctx_raw_system_crash_count_7d` | DOUBLE | 1.38% | 191 | 0 .. 446 | 0 ; 1 ; 7 ; 3 ; 2 |
| `ctx_raw_system_crash_count_ewma` | DOUBLE | 0.44% | 11,427 | 0 .. 81.53 | 0 ; 0.0516 ; 0.875 ; 0.3969 ; 0.0819 |
| `ctx_raw_unexpected_shutdown_count_7d` | DOUBLE | 1.38% | 223 | 0 .. 952 | 1 ; 4 ; 0 ; 7 ; 3 |
| `ctx_raw_unexpected_shutdown_count_ewma` | DOUBLE | 0.44% | 17,364 | 0 .. 125.2 | 0.0819 ; 1 ; 0 ; 0.0516 ; 0.0205 |
| `ctx_raw_whea_error_count_7d` | DOUBLE | 1.38% | 4 | 0 .. 3 | 0 |
| `ctx_raw_whea_error_count_ewma` | DOUBLE | 0.44% | 25 | 0 .. 0.3744 | 0 ; 0.0102 |
| `ctx_raw_whea_warning_17_count_7d` | DOUBLE | 1.38% | 3,410 | 0 .. 107483 | 2 ; 8 ; 0 ; 5 ; 45 |
| `ctx_raw_whea_warning_17_count_ewma` | DOUBLE | 0.44% | 60,508 | 0 .. 1.534e+04 | 0.4098 ; 2 ; 0 ; 0.5879 ; 5.774 |
| `ctx_raw_whea_warning_19_count_7d` | DOUBLE | 1.38% | 637 | 0 .. 65815 | 0 ; 5 ; 1 ; 8 ; 11916 |
| `ctx_raw_whea_warning_19_count_ewma` | DOUBLE | 0.44% | 7,189 | 0 .. 9102 | 0 ; 0.992 ; 0.2986 ; 0.7765 ; 1407 |
| `ctx_raw_whea_warning_count_7d` | DOUBLE | 1.38% | 3,725 | 0 .. 107483 | 2 ; 8 ; 0 ; 5 ; 45 |
| `ctx_raw_whea_warning_count_ewma` | DOUBLE | 0.44% | 62,583 | 0 .. 1.534e+04 | 0.4098 ; 2 ; 0 ; 0.992 ; 0.5879 |

Full table: `dict/data__store__fleet__extra__d3_predictions__stability_predictions.parquet.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `model`: constant column (one distinct value, 0.0% null)
- `risk_level`: constant column (one distinct value, 0.0% null)
- `source_lag_days`: constant column (one distinct value, 0.0% null)
- `load_lag_days`: constant column (one distinct value, 0.0% null)
- `data_is_stale`: constant column (one distinct value, 0.0% null)
- `reason_score`: constant column (one distinct value, 0.0% null)
- `ctx_raw_avg_cpu_pct_7d_avg`: max 112 is above 100 in a percentage-named column
- `ctx_raw_avg_cpu_pct_ewma`: max 112 is above 100 in a percentage-named column
- `ctx_raw_avg_cpu_pct_zscore`: 530,952 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_avg_kernel_pct_zscore`: 519,349 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_avg_memory_pct_zscore`: 425,220 negative values (min -3.474) in a column whose name suggests it cannot be negative
- `ctx_raw_battery_health_pct`: max 981.4 is above 100 in a percentage-named column
- `ctx_raw_service_crash_count_7d`: constant column (one distinct value, 1.4% null)
- `ctx_raw_service_crash_count_ewma`: constant column (one distinct value, 0.4% null)
- `date` and `day` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_service_crash_count_7d` are identical in the sample but differ in 26 rows
- `ctx_raw_kernel_power_error_count_7d` and `ctx_raw_whea_error_count_7d` are identical in the sample but differ in 41 rows

## Schema variation between files

All files have the same column names and types.
