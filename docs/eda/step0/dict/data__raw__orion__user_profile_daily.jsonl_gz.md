# data__raw__orion__user_profile_daily.jsonl_gz

- **Source id:** `data__raw__orion__user_profile_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 2 (total 78.2 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/user_profile_daily`
- **Rows:** 2,948,629  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 55.5 s)

## What one row is

one row per computer_name + day (day) (all 2,948,629 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,948,629 | 301,021 | 2,647,608 | no |
| computer_name + day (day) | 2,948,629 | 2,948,629 | 0 | yes |
| host | 2,948,629 | 301,021 | 2,647,608 | no |
| host + day (day) | 2,948,629 | 2,948,629 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,629 | 0 | 2 | 2 | 1,469,499 / 1,479,130 / 1,479,130 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__user_profile_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_intune_profile | 2,948,629 | 2 | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 301,021 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `host` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `day` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-18 00:00:00 ; 2026-10-20 00:00:00 ; 2026-10-16 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 302,207 |  | <id: 302,207 distinct> |
| `profiles` | BIGINT | 0.00% | 433 | 1 .. 500 | 21 ; 3 ; 1 ; 4 ; 2 |
| `cache_size_bytes_max` | DOUBLE | 6.74% | 1,738,879 | 0 .. 2.965e+11 | 3.166e+09 ; 1.55e+09 ; 9.8e+08 ; 5.746e+09 ; 1.332e+09 |
| `cache_size_bytes_mean` | DOUBLE | 6.74% | 2,336,394 | 0 .. 1.786e+11 | 9.414e+08 ; 1.037e+09 ; 9.8e+08 ; 1.517e+09 ; 1.332e+09 |
| `cache_size_bytes_sum` | DOUBLE | 6.74% | 2,332,720 | 0 .. 3.571e+11 | 1.977e+10 ; 3.11e+09 ; 9.8e+08 ; 6.069e+09 ; 1.332e+09 |
| `staleness_days_max` | DOUBLE | 6.74% | 1,150 | 0 .. 2573 | 122 ; 96 ; 0 ; 163 ; 28 |
| `staleness_days_mean` | DOUBLE | 6.74% | 128,111 | 0 .. 1551 | 42.29 ; 32.33 ; 0 ; 49.25 ; 27.5 |

Full table: `dict/data__raw__orion__user_profile_daily.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name` and `host` are identical in every row
