# data__raw__orion__gpu_daily.jsonl_gz

- **Source id:** `data__raw__orion__gpu_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 28 (total 1,078.8 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/gpu_daily`
- **Rows (full data):** 57,004,251  | **Columns:** 17
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 2,857,705 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 30.3 s)

## What one row is

one row per computer_name + day (day) (all 2,857,705 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,857,705 | 19,099 | 2,838,606 | no |
| computer_name + day (day) | 2,857,705 | 2,857,705 | 0 | yes |
| host | 2,857,705 | 19,099 | 2,838,606 | no |
| host + day (day) | 2,857,705 | 2,857,705 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-04-16 00:00:00 | 2026-10-23 00:00:00 | 57,004,251 | None | 28 | 28 | 1,190,610 / 2,085,998 / 2,130,696 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__gpu_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_gpu_disk | 57,004,251 | 28 | 2026-04-16 00:00:00 | 2026-10-23 00:00:00 | 381,241 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,099 |  | <id: 19,099 distinct> |
| `host` | VARCHAR | 0.00% | 19,099 |  | <id: 19,099 distinct> |
| `day` | DATE | 0.00% | 191 | 2026-04-16 .. 2026-10-23 | 2026-08-05 00:00:00 ; 2026-05-15 00:00:00 ; 2026-05-04 00:00:00 ; 2026-08-31 00:00:00 ; 2026-06-01 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 20,991 |  | <id: 20,991 distinct> |
| `gpu_rows` | BIGINT | 0.00% | 16 | 1 .. 16 | 1 ; 3 ; 2 ; 5 ; 4 |
| `gpus` | BIGINT | 0.00% | 6 | 0 .. 5 | 1 ; 3 ; 2 ; 5 ; 0 |
| `gpu_names` | BIGINT | 0.00% | 5 | 0 .. 4 | 1 ; 3 ; 2 ; 0 ; 4 |
| `gpu_name` | VARCHAR | 1.90% | 87 |  | <id: 87 distinct> |
| `avg_utilization_max` | DOUBLE | 7.87% | 8,384 | 0 .. 1.827e+13 | 6 ; 1.32 ; 0 ; 2.56 ; 0.38 |
| `avg_utilization_mean` | DOUBLE | 7.87% | 12,426 | 0 .. 1.827e+13 | 6 ; 1.32 ; 0 ; 2.56 ; 0.38 |
| `min_utilization_max` | DOUBLE | 7.87% | 4,746 | 0 .. 4.546e+04 | 0 ; 0.04 ; 0.96 ; 0.16 ; 0.13 |
| `min_utilization_mean` | DOUBLE | 7.87% | 6,277 | 0 .. 4.546e+04 | 0 ; 0.04 ; 0.96 ; 0.16 ; 0.13 |
| `max_utilization_max` | DOUBLE | 7.87% | 13,849 | 0 .. 1.834e+14 | 12 ; 10.31 ; 0 ; 4.16 ; 16.78 |
| `max_utilization_mean` | DOUBLE | 7.87% | 22,253 | 0 .. 1.834e+14 | 12 ; 10.31 ; 0 ; 4.16 ; 16.78 |
| `sample_count_sum` | DOUBLE | 7.87% | 212 | 1 .. 534 | 20 ; 45 ; 48 ; 1 ; 2 |
| `sample_count_max` | DOUBLE | 7.87% | 108 | 1 .. 436 | 20 ; 45 ; 48 ; 1 ; 2 |
| `periods` | BIGINT | 0.00% | 8 | 0 .. 7 | 1 ; 2 ; 0 ; 3 |

Full table: `dict/data__raw__orion__gpu_daily.jsonl_gz.columns.csv`.

## Anything odd

- `avg_utilization_max`: max 1.827e+13 is above 100 in a percentage-named column
- `avg_utilization_mean`: max 1.827e+13 is above 100 in a percentage-named column
- `min_utilization_max`: max 4.546e+04 is above 100 in a percentage-named column
- `min_utilization_mean`: max 4.546e+04 is above 100 in a percentage-named column
- `max_utilization_max`: max 1.834e+14 is above 100 in a percentage-named column
- `max_utilization_mean`: max 1.834e+14 is above 100 in a percentage-named column
- `computer_name` and `host` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
