# data__raw__orion__perf_extra_daily.jsonl_gz

- **Source id:** `data__raw__orion__perf_extra_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 864.1 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/perf_extra_daily`
- **Rows (full data):** 88,644,491  | **Columns:** 14
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,435,945 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 42.9 s)

## What one row is

one row per computer_name + day (day) (all 4,435,945 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,435,945 | 22,446 | 4,413,499 | no |
| computer_name + day (day) | 4,435,945 | 4,435,945 | 0 | yes |
| host | 4,435,945 | 22,446 | 4,413,499 | no |
| host + day (day) | 4,435,945 | 4,435,945 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,644,491 | None | 39 | 39 | 331,155 / 2,336,516 / 2,385,609 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__perf_extra_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_perf_extra | 88,644,491 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,097 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `host` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-04-04 00:00:00 ; 2026-08-07 00:00:00 ; 2026-07-02 00:00:00 ; 2026-04-16 00:00:00 ; 2026-08-02 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 28,437 |  | <id: 28,437 distinct> |
| `memory_pressure_sample_count` | DOUBLE | 92.45% | 288 | 1 .. 288 | 258 ; 135 ; 30 ; 231 ; 67 |
| `memory_pressure_min` | DOUBLE | 92.45% | 106 | 0 .. 10389 | 0 ; 306 ; 208 |
| `memory_pressure_max` | DOUBLE | 92.45% | 21,007 | 0 .. 127480 | 6871 ; 10893 ; 4207 ; 13090 ; 5564 |
| `memory_pressure_lookback_hours` | DOUBLE | 92.45% | 1 | 24 .. 24 | 24 |
| `max_cpu_queue_length` | DOUBLE | 76.37% | 1,286 | 0 .. 6137 | 87 ; 11 ; 8 ; 97 ; 36 |
| `max_cpu_kernel_utilization` | DOUBLE | 73.41% | 101 | 0 .. 100 | 63 ; 46 ; 22 ; 5 ; 42 |
| `avg_cpu_interrupt` | DOUBLE | 76.39% | 22 | 0 .. 22 | 0 ; 1 ; 3 ; 2 ; 4 |
| `max_cpu_interrupt` | DOUBLE | 76.38% | 101 | 0 .. 100 | 1 ; 0 ; 2 ; 5 ; 4 |
| `avg_cpu_dpc` | DOUBLE | 76.30% | 14 | 0 .. 17 | 0 ; 1 ; 4 ; 2 |
| `max_cpu_utilization` | DOUBLE | 73.41% | 201 | 0 .. 200 | 100 ; 43 ; 96 ; 26 ; 72 |

Full table: `dict/data__raw__orion__perf_extra_daily.jsonl_gz.columns.csv`.

## Anything odd

- `memory_pressure_lookback_hours`: constant column (one distinct value, 92.5% null)
- `max_cpu_utilization`: max 200 is above 100 in a percentage-named column
- `computer_name` and `host` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
