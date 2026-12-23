# archive__data_old__daily__extra__device_driver_errors_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__device_driver_errors_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 13.4 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/device_driver_errors_daily_detail`
- **Rows:** 2,049,463  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.8 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + driver_id -> 2,049,463 rows, 2,049,280 distinct, 183 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,049,463 | 29,416 | 2,020,047 | no |
| computer_name + load_date (day) | 2,049,463 | 1,701,698 | 347,765 | no |
| computer_name + day (day) | 2,049,463 | 1,701,698 | 347,765 | no |
| host | 2,049,463 | 29,415 | 2,020,048 | no |
| host + load_date (day) | 2,049,463 | 1,701,673 | 347,790 | no |
| host + day (day) | 2,049,463 | 1,701,673 | 347,790 | no |
| driver_id | 2,049,294 | 5,353 | 2,043,941 | no |
| driver_id + load_date (day) | 2,049,294 | 103,628 | 1,945,666 | no |
| driver_id + day (day) | 2,049,294 | 103,628 | 1,945,666 | no |
| computer_name + load_date (day) + config_manager_error_code | 2,049,463 | 1,863,788 | 185,675 | no |
| computer_name + load_date (day) + driver_id | 2,049,463 | 2,049,280 | 183 | no |
| computer_name + load_date (day) + pc_key | 2,049,463 | 1,701,698 | 347,765 | no |
| computer_name + load_date (day) + n_raw | 2,049,463 | 1,703,753 | 345,710 | no |
| computer_name + load_date (day) + pulls | 2,049,463 | 1,703,835 | 345,628 | no |
| computer_name + load_date (day) + day | 2,049,463 | 1,701,698 | 347,765 | no |
| computer_name + load_date (day) + host | 2,049,463 | 1,701,698 | 347,765 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 285,327 keys appear more than once, 347,765 surplus rows; 0 of those keys have identical copies (same values), 285,327 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,049,463 | 0 | 14 | 14 | 922 / 166,168 / 220,273 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,049,463 | 0 | 14 | 14 | 922 / 166,168 / 220,273 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__device_driver_errors_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,049,463 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 29,416 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 29,415 |  | <id: 29,415 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-10-17 ; 2026-09-26 ; 2026-08-18 ; 2026-08-13 ; 2026-09-07 |
| `computer_name` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-10-17 ; 2026-09-26 ; 2026-08-18 ; 2026-08-13 ; 2026-09-07 |
| `driver_error_name` | VARCHAR | 24.22% | 886 |  | <text: length min 0 / median 13 / max 326> |
| `driver_id` | VARCHAR | 0.07% | 5,353 |  | <id: 5,353 distinct> |
| `config_manager_error_code` | VARCHAR | 28.10% | 28 |  | <id: 28 distinct> |
| `n_raw` | BIGINT | 0.00% | 7 | 1 .. 7 | 1 ; 2 ; 3 ; 5 ; 6 |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (956,027) ; backfill_extra (449,006) ; oct_extend (377,166) ; new_pcs (118,502) ; option_a+sep_incident_pull (90,211) |
| `pc_key` | VARCHAR | 0.00% | 29,415 |  | <id: 29,415 distinct> |

Full table: `dict/archive__data_old__daily__extra__device_driver_errors_daily_detail.parquet.columns.csv`.

## Anything odd

- `driver_error_name`: 2.3% blank strings (not null)
- `driver_id`: 0.1% blank strings (not null)
- `config_manager_error_code`: 6.2% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
