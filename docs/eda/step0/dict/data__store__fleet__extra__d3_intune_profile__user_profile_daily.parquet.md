# data__store__fleet__extra__d3_intune_profile__user_profile_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_intune_profile__user_profile_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 2 (total 53.8 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_intune_profile__user_profile_daily`
- **Rows:** 2,948,629  | **Columns:** 9
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.3 s)

## What one row is

one row per pc_key + date (day) (all 2,948,629 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 2,948,629 | 301,021 | 2,647,608 | no |
| pc_key + date (day) | 2,948,629 | 2,948,629 | 0 | yes |
| pc_key + day (day) | 2,948,629 | 2,948,629 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,629 | 0 | 2 | 2 | 1,469,499 / 1,479,130 / 1,479,130 | none |
| `day` | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,629 | 0 | 2 | 2 | 1,469,499 / 1,479,130 / 1,479,130 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_intune_profile__user_profile_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,948,629 | 2 | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 301,021 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `date` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-22 00:00:00 ; 2026-10-20 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-18 00:00:00 ; 2026-10-19 00:00:00 |
| `day` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-22 00:00:00 ; 2026-10-20 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-18 00:00:00 ; 2026-10-19 00:00:00 |
| `profiles` | BIGINT | 0.00% | 433 | 1 .. 500 | 1 ; 16 ; 5 ; 7 ; 9 |
| `cache_size_bytes_max` | DOUBLE | 6.74% | 1,738,879 | 0 .. 2.965e+11 | 1.087e+09 ; 1.656e+09 ; 9.599e+08 ; 3.233e+08 ; 1.334e+09 |
| `cache_size_bytes_mean` | DOUBLE | 6.74% | 2,336,394 | 0 .. 1.786e+11 | 1.087e+09 ; 1.75e+08 ; 9.599e+08 ; 9.917e+07 ; 5.128e+08 |
| `cache_size_bytes_sum` | DOUBLE | 6.74% | 2,332,720 | 0 .. 3.571e+11 | 1.087e+09 ; 2.8e+09 ; 9.599e+08 ; 4.959e+08 ; 3.59e+09 |
| `staleness_days_max` | DOUBLE | 6.74% | 1,150 | 0 .. 2573 | 0 ; 162 ; 18 ; 104 ; 172 |
| `staleness_days_mean` | DOUBLE | 6.74% | 128,111 | 0 .. 1551 | 0 ; 64 ; 7.2 ; 39 ; 70.44 |

Full table: `dict/data__store__fleet__extra__d3_intune_profile__user_profile_daily.parquet.columns.csv`.

## Anything odd

- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
