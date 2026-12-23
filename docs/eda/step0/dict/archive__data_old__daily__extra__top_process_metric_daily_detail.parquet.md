# archive__data_old__daily__extra__top_process_metric_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__top_process_metric_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 28.7 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/top_process_metric_daily_detail`
- **Rows:** 10,558,813  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 4.1 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + metric -> 10,558,813 rows, 10,124,655 distinct, 434,158 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 10,558,813 | 39,425 | 10,519,388 | no |
| computer_name + load_date (day) | 10,558,813 | 2,162,351 | 8,396,462 | no |
| computer_name + day (day) | 10,558,813 | 2,162,351 | 8,396,462 | no |
| host | 10,558,813 | 37,014 | 10,521,799 | no |
| host + load_date (day) | 10,558,813 | 2,159,670 | 8,399,143 | no |
| host + day (day) | 10,558,813 | 2,159,670 | 8,399,143 | no |
| computer_name + load_date (day) + pc_key | 10,558,813 | 2,162,351 | 8,396,462 | no |
| computer_name + load_date (day) + pulls | 10,558,813 | 2,188,477 | 8,370,336 | no |
| computer_name + load_date (day) + n_raw | 10,558,813 | 2,253,535 | 8,305,278 | no |
| computer_name + load_date (day) + day | 10,558,813 | 2,162,351 | 8,396,462 | no |
| computer_name + load_date (day) + metric | 10,558,813 | 10,124,655 | 434,158 | no |
| computer_name + load_date (day) + host | 10,558,813 | 2,162,351 | 8,396,462 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 2,077,768 keys appear more than once, 8,396,462 surplus rows; 0 of those keys have identical copies (same values), 2,077,768 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 10,558,813 | 0 | 14 | 14 | 5,575 / 854,454 / 1,146,582 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 10,558,813 | 0 | 14 | 14 | 5,575 / 854,454 / 1,146,582 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__top_process_metric_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 10,558,813 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 39,425 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,014 |  | <id: 37,014 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-10-17 ; 2026-10-12 ; 2026-08-19 ; 2026-10-06 ; 2026-08-26 |
| `computer_name` | VARCHAR | 0.00% | 39,425 |  | <id: 39,425 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-10-17 ; 2026-10-12 ; 2026-08-19 ; 2026-10-06 ; 2026-08-26 |
| `metric_category` | VARCHAR | 0.00% | 1 |  | Avg CPU Kernel (10,558,813) |
| `process_name` | VARCHAR | 21.62% | 2,239 |  | <text: length min 1 / median 12 / max 326> |
| `metric` | VARCHAR | 0.57% | 2,996 |  | 2.5 ; 1.1 ; 6.6 ; 1.9 ; 10.9 |
| `n_raw` | BIGINT | 0.00% | 14 | 1 .. 22 | 1 ; 2 ; 3 ; 4 ; 5 |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (4,829,976) ; backfill_extra (2,282,036) ; oct_extend (1,941,739) ; new_pcs (700,451) ; option_a+sep_incident_pull (532,473) |
| `pc_key` | VARCHAR | 0.00% | 37,014 |  | <id: 37,014 distinct> |

Full table: `dict/archive__data_old__daily__extra__top_process_metric_daily_detail.parquet.columns.csv`.

## Anything odd

- `metric_category`: constant column (one distinct value, 0.0% null)
- `metric`: stored as text but 99.7% of sampled values are numbers
- `metric`: 0.6% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
