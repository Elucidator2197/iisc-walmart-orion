# data__raw__orion__device_driver_errors_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__device_driver_errors_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 517.8 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/device_driver_errors_daily_detail`
- **Rows (full data):** 33,509,407  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 137.7 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) -> 33,509,407 rows, 26,041,660 distinct, 7,467,747 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name + load_date (day) | 33,509,407 | 26,041,660 | 7,467,747 | no |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 33,509,407 | 0 | 14 | 14 | 927 / 2,699,296 / 2,719,180 | none |
| `dataproc_processed_ts` | str | 2026-07-27 13:03:11.790845 | 2026-09-13 13:21:35.771072 | 94,127 | 0 | 7 | 7 | 5,530 / 15,571 / 17,189 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:11:25 | 94,127 | 0 | 7 | 7 | 5,530 / 15,571 / 17,189 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_driver_errors_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 31,329,707 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 344,634 |
| option_a | 1,079,552 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 13,107 |
| backfill_extra | 449,370 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 12,388 |
| oct_extend | 406,418 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 24,504 |
| new_pcs | 119,025 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,150 |
| sep_incident_pull | 94,127 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 2,040 |
| text_pcs | 31,208 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 344,634 |  | <id: 344,634 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-27 00:00:00 ; 2026-10-07 00:00:00 ; 2026-08-19 00:00:00 ; 2026-09-12 00:00:00 ; 2026-08-20 00:00:00 |
| `driver_error_name` | VARCHAR | 3.70% | n/a |  | <text: length min 0 / median 12 / max 585> |
| `driver_id` | VARCHAR | 0.05% | n/a |  | <string, None distinct; length 0/13/174> |
| `config_manager_error_code` | VARCHAR | 8.77% | 39 |  | <id: 39 distinct> |
| `computer_id` | VARCHAR | 99.72% | 2,150 |  | <id: 2,150 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.72% | 49 |  | 2026-08-31 13:08:55.708905+00:00 ; 2026-08-26 13:07:54.050754+00:00 ; 2026-08-28 13:06:29.247399+00:00 ; 2026-09-05 13:11:47.901767+00:00 ; 2026-09-12 13:17:34.944524+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.72% | 49 |  | 2026-08-31 12:00:30+00:00 ; 2026-08-26 12:00:39+00:00 ; 2026-08-28 12:00:31+00:00 ; 2026-09-05 12:00:58+00:00 ; 2026-09-12 12:11:25+00:00 |

Full table: `dict/data__raw__orion__device_driver_errors_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `driver_error_name`: 2.3% blank strings (not null)
- `driver_id`: 0.0% blank strings (not null)
- `config_manager_error_code`: 7.4% blank strings (not null)
- 76,554 of 33,509,407 rows have a primary-date week different from the week in their file path
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.
