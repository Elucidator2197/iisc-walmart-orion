# data__store__fleet__extra__d3_predictions__storage_predictions.parquet

- **Source id:** `data__store__fleet__extra__d3_predictions__storage_predictions.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 13 (total 59.2 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_predictions__storage_predictions`
- **Rows:** 3,868,387  | **Columns:** 38
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.4 s)

## What one row is

one row per computer_id + date (day) (all 3,868,387 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 3,868,387 | 108,266 | 3,760,121 | no |
| pc_key + date (day) | 3,868,387 | 3,789,422 | 78,965 | no |
| pc_key + day (day) | 3,868,387 | 3,789,422 | 78,965 | no |
| computer_id | 3,868,387 | 113,003 | 3,755,384 | no |
| computer_id + date (day) | 3,868,387 | 3,868,387 | 0 | yes |
| computer_id + day (day) | 3,868,387 | 3,868,387 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-07-30 00:00:00 | 2026-10-23 00:00:00 | 3,868,387 | 0 | 13 | 13 | 169,940 / 297,141 / 353,808 | none |
| `day` | date | 2026-07-30 00:00:00 | 2026-10-23 00:00:00 | 3,868,387 | 0 | 13 | 13 | 169,940 / 297,141 / 353,808 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_predictions__storage_predictions.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 3,868,387 | 13 | 2026-07-30 00:00:00 | 2026-10-23 00:00:00 | 108,266 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 108,266 |  | <id: 108,266 distinct> |
| `date` | DATE | 0.00% | 86 | 2026-07-30 .. 2026-10-23 | 2026-10-04 00:00:00 ; 2026-09-11 00:00:00 ; 2026-08-10 00:00:00 ; 2026-09-27 00:00:00 ; 2026-07-30 00:00:00 |
| `serial` | VARCHAR | 0.00% | 110,312 |  | <id: 110,312 distinct> |
| `computer_id` | VARCHAR | 0.00% | 113,003 |  | <id: 113,003 distinct> |
| `day` | DATE | 0.00% | 86 | 2026-07-30 .. 2026-10-23 | 2026-10-04 00:00:00 ; 2026-09-11 00:00:00 ; 2026-08-10 00:00:00 ; 2026-09-27 00:00:00 ; 2026-07-30 00:00:00 |
| `storage_risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (3,868,387) |
| `overall_severity` | VARCHAR | 0.00% | 3 |  | WATCH (2,358,977) ; CRITICAL (816,678) ; HIGH (692,732) |
| `disk_severity` | VARCHAR | 51.74% | 3 |  | WATCH (954,379) ; CRITICAL (461,100) ; HIGH (451,346) |
| `smart_severity` | VARCHAR | 83.88% | 2 |  | CRITICAL (362,464) ; HIGH (261,162) |
| `days_in_current_state` | BIGINT | 0.00% | 86 | 1 .. 86 | 13 ; 42 ; 4 ; 60 ; 1 |
| `disk_free_gb` | DOUBLE | 0.00% | 7,218 | 0 .. 4096 | 37 ; 74 ; 38 ; 4 ; 9 |
| `disk_delta_7d` | DOUBLE | 2.77% | 12,562 | -1653 .. 1650 | 5 ; 31 ; -35 ; 2 ; 0 |
| `smart_days_in_window` | BIGINT | 7.95% | 16 | 0 .. 15 | 0 ; 10 ; 11 ; 12 ; 15 |
| `diskcap_event_count_7d` | BIGINT | 0.00% | 1,542 | 0 .. 7722 | 0 ; 9 ; 109 ; 8 ; 6 |
| `disklat_event_count_7d` | BIGINT | 0.00% | 2,923 | 0 .. 4831 | 0 ; 4 ; 16 ; 1056 ; 3 |
| `slow_boot_count_7d` | BIGINT | 0.00% | 162 | 0 .. 1338 | 1 ; 0 ; 6 ; 8 ; 5 |
| `days_since_first_flagged` | BIGINT | 0.00% | 86 | 0 .. 85 | 12 ; 41 ; 3 ; 59 ; 0 |
| `days_since_smart_first_seen` | BIGINT | 83.88% | 15 | 0 .. 14 | 12 ; 11 ; 14 ; 7 ; 6 |
| `days_since_disk_last_seen` | BIGINT | 0.00% | 15 | 0 .. 14 | 0 ; 6 ; 8 ; 3 ; 4 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_low` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `flag_smart_failure` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_capacity_event` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_latency` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_slow_boot` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_decline` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `disk_low_worsening` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `cross_stability_signal` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_slow_boot` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_disk_low` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_disk_cap_event` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_smart_failure` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_cross_stability` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_disk_latency` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_n_codes` | BIGINT | 0.00% | 6 | 1 .. 6 | 1 ; 3 ; 2 ; 4 ; 5 |

Full table: `dict/data__store__fleet__extra__d3_predictions__storage_predictions.parquet.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `storage_risk_level`: constant column (one distinct value, 0.0% null)
- `source_lag_days`: constant column (one distinct value, 0.0% null)
- `load_lag_days`: constant column (one distinct value, 0.0% null)
- `data_is_stale`: constant column (one distinct value, 0.0% null)
- `date` and `day` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `flag_disk_low` and `reason_disk_low` are identical in every row
- `flag_smart_failure` and `reason_smart_failure` are identical in every row
- `flag_disk_capacity_event` and `reason_disk_cap_event` are identical in every row
- `flag_disk_latency` and `reason_disk_latency` are identical in every row
- `flag_slow_boot` and `reason_slow_boot` are identical in every row
- `cross_stability_signal` and `reason_cross_stability` are identical in every row

## Schema variation between files

All files have the same column names and types.
