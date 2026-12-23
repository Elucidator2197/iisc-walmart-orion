# data__store__fleet__extra__d3_gpu_disk__gpu_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_gpu_disk__gpu_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 28 (total 669.4 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_gpu_disk__gpu_daily`
- **Rows:** 57,004,251  | **Columns:** 16
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 33.2 s)

## What one row is

one row per pc_key + date (day) (all 57,004,251 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 57,004,251 | 381,241 | 56,623,010 | no |
| pc_key + date (day) | 57,004,251 | 57,004,251 | 0 | yes |
| pc_key + day (day) | 57,004,251 | 57,004,251 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-04-16 00:00:00 | 2026-10-23 00:00:00 | 57,004,251 | 0 | 28 | 28 | 1,190,610 / 2,085,998 / 2,130,696 | none |
| `day` | date | 2026-04-16 00:00:00 | 2026-10-23 00:00:00 | 57,004,251 | 0 | 28 | 28 | 1,190,610 / 2,085,998 / 2,130,696 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_gpu_disk__gpu_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 57,004,251 | 28 | 2026-04-16 00:00:00 | 2026-10-23 00:00:00 | 381,241 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 381,241 |  | <id: 381,241 distinct> |
| `date` | DATE | 0.00% | 191 | 2026-04-16 .. 2026-10-23 | 2026-06-25 00:00:00 ; 2026-07-31 00:00:00 ; 2026-06-08 00:00:00 ; 2026-08-23 00:00:00 ; 2026-05-18 00:00:00 |
| `day` | DATE | 0.00% | 191 | 2026-04-16 .. 2026-10-23 | 2026-06-25 00:00:00 ; 2026-07-31 00:00:00 ; 2026-06-08 00:00:00 ; 2026-08-23 00:00:00 ; 2026-05-18 00:00:00 |
| `gpu_rows` | BIGINT | 0.00% | 16 | 1 .. 16 | 1 ; 2 ; 3 ; 6 ; 4 |
| `gpus` | BIGINT | 0.00% | 11 | 0 .. 10 | 1 ; 2 ; 3 ; 4 ; 0 |
| `gpu_names` | BIGINT | 0.00% | 6 | 0 .. 5 | 1 ; 2 ; 3 ; 4 ; 0 |
| `gpu_name` | VARCHAR | 1.85% | 175 |  | <id: 175 distinct> |
| `avg_utilization_max` | DOUBLE | 7.89% | 21,367 | 0 .. 1.828e+14 | 2.76 ; 0.2 ; 0.21 ; 1.33 ; 0.01 |
| `avg_utilization_mean` | DOUBLE | 7.89% | 33,506 | 0 .. 1.828e+14 | 2.76 ; 0.2 ; 0.21 ; 1.33 ; 0.01 |
| `min_utilization_max` | DOUBLE | 7.89% | 10,336 | 0 .. 1.828e+14 | 0 ; 0.02 ; 0.05 ; 0.03 ; 0.04 |
| `min_utilization_mean` | DOUBLE | 7.89% | 16,859 | 0 .. 1.828e+14 | 0 ; 0.02 ; 0.05 ; 0.03 ; 0.025 |
| `max_utilization_max` | DOUBLE | 7.89% | 36,650 | 0 .. 3.561e+14 | 27.81 ; 2.37 ; 5.06 ; 37.33 ; 0.13 |
| `max_utilization_mean` | DOUBLE | 7.89% | 58,727 | 0 .. 3.561e+14 | 27.81 ; 2.37 ; 5.06 ; 37.33 ; 0.13 |
| `sample_count_sum` | DOUBLE | 7.89% | 313 | 1 .. 1941 | 46 ; 48 ; 47 ; 1 ; 49 |
| `sample_count_max` | DOUBLE | 7.89% | 195 | 1 .. 1941 | 46 ; 48 ; 47 ; 1 ; 49 |
| `periods` | BIGINT | 0.00% | 10 | 0 .. 9 | 1 ; 2 ; 3 ; 0 ; 7 |

Full table: `dict/data__store__fleet__extra__d3_gpu_disk__gpu_daily.parquet.columns.csv`.

## Anything odd

- `avg_utilization_max`: max 1.828e+14 is above 100 in a percentage-named column
- `avg_utilization_mean`: max 1.828e+14 is above 100 in a percentage-named column
- `min_utilization_max`: max 1.828e+14 is above 100 in a percentage-named column
- `min_utilization_mean`: max 1.828e+14 is above 100 in a percentage-named column
- `max_utilization_max`: max 3.561e+14 is above 100 in a percentage-named column
- `max_utilization_mean`: max 3.561e+14 is above 100 in a percentage-named column
- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
