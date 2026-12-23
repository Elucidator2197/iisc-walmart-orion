# data__raw__orion__stability_predictions.jsonl_gz

- **Source id:** `data__raw__orion__stability_predictions.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 7 (total 107.9 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/stability_predictions`
- **Rows:** 1,194,036  | **Columns:** 65
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 191.8 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + computer_id -> 1,177,977 rows, 1,177,977 distinct, 0 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 1,177,977 | 83,534 | 1,094,443 | no |
| computer_name + day (day) | 1,177,977 | 1,177,455 | 522 | no |
| host | 1,177,977 | 83,534 | 1,094,443 | no |
| host + day (day) | 1,177,977 | 1,177,455 | 522 | no |
| computer_name + day (day) + reason_n_codes | 1,177,977 | 1,177,602 | 375 | no |
| computer_name + day (day) + computer_id | 1,177,977 | 1,177,977 | 0 | yes |
| computer_name + day (day) + is_newly_flagged | 1,177,977 | 1,177,566 | 411 | no |
| computer_name + day (day) + reason_shutdown | 1,177,977 | 1,177,585 | 392 | no |
| computer_name + day (day) + reason_crash | 1,177,977 | 1,177,475 | 502 | no |
| computer_name + day (day) + days_in_current_state | 1,177,977 | 1,177,857 | 120 | no |
| computer_name + day (day) + total_scored | 1,177,977 | 1,177,455 | 522 | no |
| computer_name + day (day) + days_since_first_flagged | 1,177,977 | 1,177,857 | 120 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 508 keys appear more than once, 522 surplus rows; 0 of those keys have identical copies (same values), 508 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 1,194,036 | 0 | 7 | 7 | 131,786 / 173,000 / 204,362 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__stability_predictions.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_predictions | 1,194,036 | 7 | 2026-09-09 00:00:00 | 2026-10-23 00:00:00 | 83,534 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 1.34% | 83,534 |  | <id: 83,534 distinct> |
| `host` | VARCHAR | 1.34% | 83,534 |  | <id: 83,534 distinct> |
| `serial` | VARCHAR | 1.35% | 83,678 |  | <id: 83,678 distinct> |
| `computer_id` | VARCHAR | 0.00% | 85,421 |  | <id: 85,421 distinct> |
| `day` | DATE | 0.00% | 45 | 2026-09-09 .. 2026-10-23 | 2026-10-06 00:00:00 ; 2026-09-17 00:00:00 ; 2026-09-10 00:00:00 ; 2026-10-12 00:00:00 ; 2026-10-23 00:00:00 |
| `model` | VARCHAR | 0.00% | 1 |  | stability (1,194,036) |
| `risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (1,194,036) |
| `risk_score` | DOUBLE | 0.00% | 369 | 0.05 .. 0.3333 | 0.0758 ; 0.1757 ; 0.0528 ; 0.0774 ; 0.0644 |
| `days_in_current_state` | BIGINT | 0.00% | 45 | 1 .. 45 | 28 ; 9 ; 1 ; 25 ; 2 |
| `total_scored` | BIGINT | 0.00% | 45 | 336546 .. 357174 | 353451 ; 341627 ; 344546 ; 337807 ; 337290 |
| `flag_rate` | DOUBLE | 0.00% | 43 | 0.0645 .. 0.0895 | 0.0682 ; 0.0892 ; 0.0753 ; 0.0747 ; 0.0805 |
| `days_since_first_flagged` | BIGINT | 0.00% | 45 | 0 .. 44 | 27 ; 8 ; 0 ; 24 ; 1 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_score` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `reason_shutdown` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_crash` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_n_codes` | BIGINT | 0.00% | 3 | 1 .. 3 | 1 ; 2 ; 3 |
| `ctx_raw_acpi_event_count_7d` | DOUBLE | 1.38% | 140 | 0 .. 1990 | 0 ; 1 ; 2 ; 6 ; 3 |
| `ctx_raw_acpi_event_count_ewma` | DOUBLE | 0.44% | 3,992 | 0 .. 212.3 | 0.0205 ; 0 ; 0.0258 ; 0.0925 ; 0.0923 |
| `ctx_raw_avg_cpu_pct_7d_avg` | DOUBLE | 1.38% | 1,269 | 0 .. 112 | 16.57 ; 19.14 ; 19.71 ; 3.571 ; 69.71 |
| `ctx_raw_avg_cpu_pct_ewma` | DOUBLE | 0.44% | 345,475 | 0 .. 112 | 16.16 ; 20.45 ; 20.61 ; 3.467 ; 57.15 |
| `ctx_raw_avg_cpu_pct_zscore` | DOUBLE | 2.45% | 53,485 | -3.474 .. 3.474 | 0.2564 ; -0.4583 ; 1.062 ; 2.97 ; -0.5323 |
| `ctx_raw_avg_kernel_pct_7d_avg` | DOUBLE | 1.43% | 718 | 0 .. 73.43 | 9.857 ; 10.43 ; 11.57 ; 2 ; 31 |
| `ctx_raw_avg_kernel_pct_ewma` | DOUBLE | 0.47% | 217,586 | 0 .. 89 | 9.72 ; 10.54 ; 12.18 ; 1.929 ; 25.91 |
| `ctx_raw_avg_kernel_pct_zscore` | DOUBLE | 2.68% | 44,503 | -3.474 .. 3.474 | 0.5166 ; -0.5542 ; 1.75 ; 0.3934 ; -0.6207 |
| `ctx_raw_avg_memory_pct_7d_avg` | DOUBLE | 1.48% | 1,473 | 6.714 .. 98.43 | 60 ; 76.71 ; 87.43 ; 48.29 ; 63.57 |
| `ctx_raw_avg_memory_pct_ewma` | DOUBLE | 0.49% | 469,436 | 6.51 .. 98 | 62.11 ; 73.56 ; 88.48 ; 48.75 ; 62.82 |
| `ctx_raw_avg_memory_pct_zscore` | DOUBLE | 3.37% | 55,312 | -3.474 .. 3.474 | 1.044 ; -0.7061 ; 0.5815 ; 0.5279 ; 0.9381 |
| `ctx_raw_battery_health_pct` | DOUBLE | 57.25% | 991 | 0 .. 981.4 | 98.8 ; 69.4 ; 80.4 ; 87 ; 97.8 |
| `ctx_raw_cpu_throttle_count_7d` | DOUBLE | 1.38% | 255 | 0 .. 1728 | 0 ; 32 ; 11 ; 5 ; 84 |
| `ctx_raw_cpu_throttle_count_ewma` | DOUBLE | 0.44% | 47,159 | 0 .. 298.1 | 0 ; 4.409 ; 1.305 ; 0.6807 ; 12 |
| `ctx_raw_display_tdr_count_7d` | DOUBLE | 1.38% | 41 | 0 .. 264 | 0 ; 3 ; 1 ; 117 ; 2 |
| `ctx_raw_display_tdr_count_ewma` | DOUBLE | 0.44% | 916 | 0 .. 261 | 0 ; 0.3196 ; 0.13 ; 0.0325 ; 0.2063 |
| `ctx_raw_driver_crash_count_7d` | DOUBLE | 1.38% | 71 | 0 .. 166 | 0 ; 1 ; 2 ; 4 ; 8 |
| `ctx_raw_driver_crash_count_ewma` | DOUBLE | 0.44% | 2,197 | 0 .. 22.42 | 0 ; 0.1429 ; 0.065 ; 0.0394 ; 0.0367 |
| `ctx_raw_kernel_power_error_count_7d` | DOUBLE | 1.38% | 8 | 0 .. 7 | 0 ; 2 |
| `ctx_raw_kernel_power_error_count_ewma` | DOUBLE | 0.44% | 27 | 0 .. 0.9504 | 0 ; 0.1575 |
| `ctx_raw_service_crash_count_7d` | DOUBLE | 1.38% | 1 | 0 .. 0 | 0 |
| `ctx_raw_service_crash_count_ewma` | DOUBLE | 0.44% | 1 | 0 .. 0 | 0 |
| `ctx_raw_slow_boot_count_7d` | DOUBLE | 1.38% | 60 | 0 .. 77 | 2 ; 0 ; 4 ; 1 ; 7 |
| `ctx_raw_slow_boot_count_ewma` | DOUBLE | 0.44% | 12,098 | 0 .. 23 | 0.2153 ; 0 ; 0.0162 ; 0.3346 ; 0.0394 |
| `ctx_raw_smart_disk_failure` | DOUBLE | 0.44% | 2 | 0 .. 1 | 0 ; 1 |
| `ctx_raw_storage_diag_count_7d` | DOUBLE | 1.38% | 56,159 | 0 .. 119039 | 0 ; 6574 ; 68671 ; 32953 ; 3608 |
| `ctx_raw_storage_diag_count_ewma` | DOUBLE | 0.44% | 298,463 | 0 .. 22040 | 0 ; 1607 ; 926.5 ; 9813 ; 1.736 |
| `ctx_raw_stordiag_degraded_count_7d` | DOUBLE | 1.38% | 2,522 | 0 .. 41041 | 0 ; 1804 ; 55 ; 42 ; 40 |
| `ctx_raw_stordiag_degraded_count_ewma` | DOUBLE | 0.44% | 34,451 | 0 .. 10848 | 0 ; 269.8 ; 7.348 ; 0.0394 ; 6 |
| `ctx_raw_stordiag_other_count_7d` | DOUBLE | 1.38% | 2,738 | 0 .. 41041 | 0 ; 1804 ; 55 ; 182 ; 40 |
| `ctx_raw_stordiag_other_count_ewma` | DOUBLE | 0.44% | 39,213 | 0 .. 11192 | 0 ; 269.8 ; 7.348 ; 26 ; 5.059 |
| `ctx_raw_stordiag_predictive_count_7d` | DOUBLE | 1.38% | 1,840 | 0 .. 23727 | 0 ; 23 ; 20 ; 19 ; 22 |
| `ctx_raw_stordiag_predictive_count_ewma` | DOUBLE | 0.44% | 82,823 | 0 .. 5712 | 0 ; 2.849 ; 0.0496 ; 2.703 ; 26 |
| `ctx_raw_system_crash_count_7d` | DOUBLE | 1.38% | 191 | 0 .. 446 | 0 ; 5 ; 1 ; 2 ; 3 |
| `ctx_raw_system_crash_count_ewma` | DOUBLE | 0.44% | 11,427 | 0 .. 81.53 | 0 ; 0.3453 ; 0.0812 ; 0.0959 ; 0.0819 |
| `ctx_raw_unexpected_shutdown_count_7d` | DOUBLE | 1.38% | 223 | 0 .. 952 | 0 ; 5 ; 1 ; 2 ; 3 |
| `ctx_raw_unexpected_shutdown_count_ewma` | DOUBLE | 0.44% | 17,364 | 0 .. 125.2 | 0 ; 0.8083 ; 0.0409 ; 0.1637 ; 0.3862 |
| `ctx_raw_whea_error_count_7d` | DOUBLE | 1.38% | 4 | 0 .. 3 | 0 |
| `ctx_raw_whea_error_count_ewma` | DOUBLE | 0.44% | 25 | 0 .. 0.3744 | 0 |
| `ctx_raw_whea_warning_17_count_7d` | DOUBLE | 1.38% | 3,410 | 0 .. 107483 | 3 ; 0 ; 4 ; 1 ; 44 |
| `ctx_raw_whea_warning_17_count_ewma` | DOUBLE | 0.44% | 60,508 | 0 .. 1.534e+04 | 0.3291 ; 0 ; 0.7982 ; 0.2216 ; 6.622 |
| `ctx_raw_whea_warning_19_count_7d` | DOUBLE | 1.38% | 637 | 0 .. 65815 | 0 ; 76 ; 1 ; 2 ; 3 |
| `ctx_raw_whea_warning_19_count_ewma` | DOUBLE | 0.44% | 7,189 | 0 .. 9102 | 0 ; 13.77 ; 0.1637 ; 0.4126 ; 0.1984 |
| `ctx_raw_whea_warning_count_7d` | DOUBLE | 1.38% | 3,725 | 0 .. 107483 | 3 ; 0 ; 4 ; 1 ; 44 |
| `ctx_raw_whea_warning_count_ewma` | DOUBLE | 0.44% | 62,583 | 0 .. 1.534e+04 | 0.3291 ; 0 ; 0.7982 ; 0.2216 ; 6.622 |

Full table: `dict/data__raw__orion__stability_predictions.jsonl_gz.columns.csv`.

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
- `computer_name` and `host` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `ctx_raw_service_crash_count_7d` and `ctx_raw_whea_error_count_7d` are identical in the sample but differ in 15 rows
- `ctx_raw_service_crash_count_ewma` and `ctx_raw_whea_error_count_ewma` are identical in the sample but differ in 29 rows
