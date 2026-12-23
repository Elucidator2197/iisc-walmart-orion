# data__raw__orion__storage_predictions.jsonl_gz

- **Source id:** `data__raw__orion__storage_predictions.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 13 (total 93.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/storage_predictions`
- **Rows:** 3,868,387  | **Columns:** 38
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 197.0 s)

## What one row is

one row per computer_name + day (day) + computer_id (all 3,868,387 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 3,868,387 | 108,266 | 3,760,121 | no |
| computer_name + day (day) | 3,868,387 | 3,789,422 | 78,965 | no |
| host | 3,868,387 | 108,266 | 3,760,121 | no |
| host + day (day) | 3,868,387 | 3,789,422 | 78,965 | no |
| computer_name + day (day) + flag_disk_capacity_event | 3,868,387 | 3,793,707 | 74,680 | no |
| computer_name + day (day) + reason_disk_cap_event | 3,868,387 | 3,793,707 | 74,680 | no |
| computer_name + day (day) + reason_n_codes | 3,868,387 | 3,808,300 | 60,087 | no |
| computer_name + day (day) + diskcap_event_count_7d | 3,868,387 | 3,800,639 | 67,748 | no |
| computer_name + day (day) + disklat_event_count_7d | 3,868,387 | 3,814,535 | 53,852 | no |
| computer_name + day (day) + computer_id | 3,868,387 | 3,868,387 | 0 | yes |
| computer_name + day (day) + smart_severity | 3,868,387 | 3,816,316 | 52,071 | no |
| computer_name + day (day) + is_newly_flagged | 3,868,387 | 3,792,802 | 75,585 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 45,100 keys appear more than once, 78,965 surplus rows; 0 of those keys have identical copies (same values), 45,100 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-07-30 00:00:00 | 2026-10-23 00:00:00 | 3,868,387 | 0 | 13 | 13 | 169,940 / 297,141 / 353,808 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__storage_predictions.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_predictions | 3,868,387 | 13 | 2026-07-30 00:00:00 | 2026-10-23 00:00:00 | 108,266 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 108,266 |  | <id: 108,266 distinct> |
| `host` | VARCHAR | 0.00% | 108,266 |  | <id: 108,266 distinct> |
| `serial` | VARCHAR | 0.00% | 110,312 |  | <id: 110,312 distinct> |
| `computer_id` | VARCHAR | 0.00% | 113,003 |  | <id: 113,003 distinct> |
| `day` | DATE | 0.00% | 86 | 2026-07-30 .. 2026-10-23 | 2026-08-15 00:00:00 ; 2026-09-15 00:00:00 ; 2026-08-17 00:00:00 ; 2026-07-31 00:00:00 ; 2026-09-27 00:00:00 |
| `storage_risk_level` | VARCHAR | 0.00% | 1 |  | HIGH (3,868,387) |
| `overall_severity` | VARCHAR | 0.00% | 3 |  | WATCH (2,358,977) ; CRITICAL (816,678) ; HIGH (692,732) |
| `disk_severity` | VARCHAR | 51.74% | 3 |  | WATCH (954,379) ; CRITICAL (461,100) ; HIGH (451,346) |
| `smart_severity` | VARCHAR | 83.88% | 2 |  | CRITICAL (362,464) ; HIGH (261,162) |
| `days_in_current_state` | BIGINT | 0.00% | 86 | 1 .. 86 | 17 ; 47 ; 19 ; 1 ; 60 |
| `disk_free_gb` | DOUBLE | 0.00% | 7,218 | 0 .. 4096 | 172 ; 7 ; 61 ; 371 ; 6 |
| `disk_delta_7d` | DOUBLE | 2.77% | 12,562 | -1653 .. 1650 | 4 ; -4 ; -8 ; 21 ; 0 |
| `smart_days_in_window` | BIGINT | 7.95% | 16 | 0 .. 15 | 13 ; 0 ; 14 ; 15 ; 11 |
| `diskcap_event_count_7d` | BIGINT | 0.00% | 1,542 | 0 .. 7722 | 0 ; 15 ; 38 ; 62 ; 18 |
| `disklat_event_count_7d` | BIGINT | 0.00% | 2,923 | 0 .. 4831 | 0 ; 27 ; 16 ; 8 ; 38 |
| `slow_boot_count_7d` | BIGINT | 0.00% | 162 | 0 .. 1338 | 0 ; 1 ; 5 ; 2 ; 16 |
| `days_since_first_flagged` | BIGINT | 0.00% | 86 | 0 .. 85 | 16 ; 46 ; 18 ; 0 ; 59 |
| `days_since_smart_first_seen` | BIGINT | 83.88% | 15 | 0 .. 14 | 14 ; 5 ; 1 ; 8 ; 0 |
| `days_since_disk_last_seen` | BIGINT | 0.00% | 15 | 0 .. 14 | 0 ; 13 ; 6 ; 2 ; 3 |
| `source_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `load_lag_days` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `is_newly_flagged` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_low` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_smart_failure` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `flag_disk_capacity_event` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_latency` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_slow_boot` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `flag_disk_decline` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `disk_low_worsening` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `cross_stability_signal` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `data_is_stale` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `reason_slow_boot` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_disk_low` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_disk_cap_event` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_smart_failure` | BIGINT | 0.00% | 2 | 0 .. 1 | 1 ; 0 |
| `reason_cross_stability` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_disk_latency` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `reason_n_codes` | BIGINT | 0.00% | 6 | 1 .. 6 | 1 ; 2 ; 3 ; 4 ; 5 |

Full table: `dict/data__raw__orion__storage_predictions.jsonl_gz.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `storage_risk_level`: constant column (one distinct value, 0.0% null)
- `source_lag_days`: constant column (one distinct value, 0.0% null)
- `load_lag_days`: constant column (one distinct value, 0.0% null)
- `data_is_stale`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
- `source_lag_days` and `load_lag_days` are identical in every row
- `source_lag_days` and `data_is_stale` are identical in every row
- `flag_disk_low` and `reason_disk_low` are identical in every row
- `flag_smart_failure` and `reason_smart_failure` are identical in every row
- `flag_disk_capacity_event` and `reason_disk_cap_event` are identical in every row
- `flag_disk_latency` and `reason_disk_latency` are identical in every row
- `flag_slow_boot` and `reason_slow_boot` are identical in every row
- `cross_stability_signal` and `reason_cross_stability` are identical in every row
