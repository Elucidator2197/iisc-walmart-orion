# archive__data_old__daily__extra__device_performance_category_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__device_performance_category_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 13.0 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/device_performance_category_daily_detail`
- **Rows:** 27,711,724  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 7.7 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + performance_key -> 27,711,724 rows, 27,658,312 distinct, 53,412 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 27,711,724 | 37,783 | 27,673,941 | no |
| computer_name + load_date (day) | 27,711,724 | 1,193,993 | 26,517,731 | no |
| computer_name + day (day) | 27,711,724 | 1,193,993 | 26,517,731 | no |
| host | 27,711,724 | 35,373 | 27,676,351 | no |
| host + load_date (day) | 27,711,724 | 1,191,336 | 26,520,388 | no |
| host + day (day) | 27,711,724 | 1,191,336 | 26,520,388 | no |
| computer_name + load_date (day) + performance_key | 27,711,724 | 27,658,312 | 53,412 | no |
| computer_name + load_date (day) + pc_key | 27,711,724 | 1,193,993 | 26,517,731 | no |
| computer_name + load_date (day) + health_status | 27,711,724 | 4,349,337 | 23,362,387 | no |
| computer_name + load_date (day) + pulls | 27,711,724 | 1,221,983 | 26,489,741 | no |
| computer_name + load_date (day) + performance_value | 27,711,724 | 7,415,107 | 20,296,617 | no |
| computer_name + load_date (day) + day | 27,711,724 | 1,193,993 | 26,517,731 | no |
| computer_name + load_date (day) + n_raw | 27,711,724 | 1,205,979 | 26,505,745 | no |
| computer_name + load_date (day) + host | 27,711,724 | 1,193,993 | 26,517,731 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 1,150,657 keys appear more than once, 26,517,731 surplus rows; 0 of those keys have identical copies (same values), 1,150,657 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 27,711,724 | 0 | 14 | 14 | 9,082 / 1,029,321 / 5,427,477 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 27,711,724 | 0 | 14 | 14 | 9,082 / 1,029,321 / 5,427,477 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__device_performance_category_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 27,711,724 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 37,783 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 35,373 |  | <id: 35,373 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-10-15 ; 2026-09-25 ; 2026-10-10 ; 2026-08-31 ; 2026-10-19 |
| `computer_name` | VARCHAR | 0.00% | 37,783 |  | <id: 37,783 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-10-15 ; 2026-09-25 ; 2026-10-10 ; 2026-08-31 ; 2026-10-19 |
| `performance_key` | VARCHAR | 0.00% | 76 |  | <string, 76 distinct; length 1/17/266> |
| `performance_value` | VARCHAR | 20.65% | 86 |  | 100 ; 90 ; 10 ; 86 ; 5 |
| `health_status` | VARCHAR | 4.31% | 6 |  | Very Poor (14,324,938) ; Good (11,047,452) ;  (1,193,923) ; Poor (963,932) ; Fair (180,462) |
| `n_raw` | BIGINT | 0.00% | 231 | 1 .. 384 | 1 ; 2 ; 3 ; 4 ; 227 |
| `pulls` | VARCHAR | 0.00% | 8 |  | oct_extend (9,187,638) ; option_a (8,883,486) ; backfill_extra (5,689,527) ; new_pcs (2,500,614) ; option_a+sep_incident_pull (626,247) |
| `pc_key` | VARCHAR | 0.00% | 35,373 |  | <id: 35,373 distinct> |

Full table: `dict/archive__data_old__daily__extra__device_performance_category_daily_detail.parquet.columns.csv`.

## Anything odd

- `performance_value`: stored as text but 100.0% of sampled values are numbers
- `performance_value`: 0.1% blank strings (not null)
- `health_status`: 4.3% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
