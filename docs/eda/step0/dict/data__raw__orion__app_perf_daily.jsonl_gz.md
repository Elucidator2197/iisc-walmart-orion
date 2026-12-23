# data__raw__orion__app_perf_daily.jsonl_gz

- **Source id:** `data__raw__orion__app_perf_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 1,251.7 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/app_perf_daily`
- **Rows (full data):** 88,635,794  | **Columns:** 16
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,435,470 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 46.7 s)

## What one row is

one row per computer_name + day (day) (all 4,435,470 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,435,470 | 22,446 | 4,413,024 | no |
| computer_name + day (day) | 4,435,470 | 4,435,470 | 0 | yes |
| host | 4,435,470 | 22,446 | 4,413,024 | no |
| host + day (day) | 4,435,470 | 4,435,470 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | None | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__app_perf_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_app_perf | 88,635,794 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,036 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `host` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-21 00:00:00 ; 2026-05-03 00:00:00 ; 2026-04-27 00:00:00 ; 2026-08-02 00:00:00 ; 2026-06-19 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 22,429 |  | <id: 22,429 distinct> |
| `serial` | VARCHAR | 0.00% | 21,744 |  | <id: 21,744 distinct> |
| `app_crashes_rows` | BIGINT | 0.00% | 57 | 0 .. 325 | 28 ; 24 ; 0 ; 25 ; 19 |
| `app_crashes_max` | DOUBLE | 4.76% | 203 | 0 .. 3523 | 0 ; 1 ; 4 ; 2 ; 5 |
| `app_crashes_mean` | DOUBLE | 4.76% | 386 | 0 .. 775.5 | 0 ; 0.04 ; 0.32 ; 0.0357 ; 1 |
| `app_cpu_rows` | BIGINT | 0.00% | 57 | 0 .. 60 | 6 ; 4 ; 0 ; 7 ; 9 |
| `app_cpu_max` | DOUBLE | 7.82% | 92 | 0 .. 100 | 1 ; 0 ; 2 ; 3 ; 5 |
| `app_cpu_mean` | DOUBLE | 7.82% | 942 | 0 .. 36 | 0.3333 ; 0 ; 0.2857 ; 0.5556 ; 0.5 |
| `app_mem_rows` | BIGINT | 0.00% | 66 | 0 .. 69 | 6 ; 4 ; 0 ; 7 ; 10 |
| `app_mem_max` | DOUBLE | 7.69% | 153 | 0 .. 250 | 7 ; 4 ; 17 ; 20 ; 15 |
| `app_mem_mean` | DOUBLE | 7.69% | 2,019 | 0 .. 70 | 2.667 ; 2 ; 4.571 ; 3.1 ; 3.5 |
| `app_crashes_sum` | DOUBLE | 4.76% | 201 | 0 .. 3523 | 0 ; 1 ; 8 ; 2 ; 5 |
| `app_other_rows` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |

Full table: `dict/data__raw__orion__app_perf_daily.jsonl_gz.columns.csv`.

## Anything odd

- `app_other_rows`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
