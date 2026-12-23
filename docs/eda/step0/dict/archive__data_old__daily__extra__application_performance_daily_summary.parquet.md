# archive__data_old__daily__extra__application_performance_daily_summary.parquet

- **Source id:** `archive__data_old__daily__extra__application_performance_daily_summary.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 118.6 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/application_performance_daily_summary`
- **Rows:** 89,923,818  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 24.1 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + application_name -> 89,923,818 rows, 55,780,681 distinct, 34,143,137 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 89,923,818 | 39,423 | 89,884,395 | no |
| computer_name + load_date (day) | 89,923,818 | 2,162,273 | 87,761,545 | no |
| computer_name + day (day) | 89,923,818 | 2,162,273 | 87,761,545 | no |
| host | 89,923,818 | 37,013 | 89,886,805 | no |
| host + load_date (day) | 89,923,818 | 2,159,590 | 87,764,228 | no |
| host + day (day) | 89,923,818 | 2,159,590 | 87,764,228 | no |
| computer_name + load_date (day) + metric_name | 89,923,818 | 6,205,125 | 83,718,693 | no |
| computer_name + load_date (day) + application_name | 89,923,818 | 55,780,681 | 34,143,137 | no |
| computer_name + load_date (day) + pc_key | 89,923,818 | 2,162,273 | 87,761,545 | no |
| computer_name + load_date (day) + pulls | 89,923,818 | 2,189,735 | 87,734,083 | no |
| computer_name + load_date (day) + day | 89,923,818 | 2,162,273 | 87,761,545 | no |
| computer_name + load_date (day) + metric_value | 89,923,818 | 10,763,205 | 79,160,613 | no |
| computer_name + load_date (day) + n_raw | 89,923,818 | 2,187,292 | 87,736,526 | no |
| computer_name + load_date (day) + host | 89,923,818 | 2,162,273 | 87,761,545 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 2,041,224 keys appear more than once, 87,761,545 surplus rows; 0 of those keys have identical copies (same values), 2,041,224 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 89,923,818 | 0 | 14 | 14 | 43,451 / 7,519,419 / 10,064,379 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 89,923,818 | 0 | 14 | 14 | 43,451 / 7,519,419 / 10,064,379 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__application_performance_daily_summary.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 89,923,818 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 39,423 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-08-13 ; 2026-09-06 ; 2026-09-17 ; 2026-10-03 ; 2026-10-16 |
| `computer_name` | VARCHAR | 0.00% | 39,423 |  | <id: 39,423 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-08-13 ; 2026-09-06 ; 2026-09-17 ; 2026-10-03 ; 2026-10-16 |
| `application_name` | VARCHAR | 0.00% | 88 |  | <id: 88 distinct> |
| `metric_name` | VARCHAR | 0.06% | 5 |  | Daily Application Crashes (55,653,871) ; Average Daily Memory (17,580,062) ; Average Daily CPU (16,565,653) ; [no results] (65,984) ;  (57,337) |
| `metric_value` | VARCHAR | 0.06% | 170 |  | 0 ; 1 ; 23 ; 4 ; 2 |
| `n_raw` | BIGINT | 0.00% | 230 | 1 .. 346 | 1 ; 2 ; 63 ; 44 ; 10 |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (39,661,962) ; backfill_extra (20,858,286) ; oct_extend (16,933,359) ; new_pcs (6,277,811) ; option_a+sep_incident_pull (3,951,783) |
| `pc_key` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |

Full table: `dict/archive__data_old__daily__extra__application_performance_daily_summary.parquet.columns.csv`.

## Anything odd

- `metric_name`: 0.1% blank strings (not null)
- `metric_value`: stored as text but 99.9% of sampled values are numbers
- `metric_value`: 0.1% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
