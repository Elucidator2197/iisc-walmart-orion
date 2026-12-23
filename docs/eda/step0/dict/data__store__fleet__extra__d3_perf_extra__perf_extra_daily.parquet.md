# data__store__fleet__extra__d3_perf_extra__perf_extra_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_perf_extra__perf_extra_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 368.7 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_perf_extra__perf_extra_daily`
- **Rows:** 88,644,491  | **Columns:** 13
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 17.3 s)

## What one row is

one row per pc_key + date (day) (all 88,644,491 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 88,644,491 | 449,097 | 88,195,394 | no |
| pc_key + date (day) | 88,644,491 | 88,644,491 | 0 | yes |
| pc_key + day (day) | 88,644,491 | 88,644,491 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,644,491 | 0 | 39 | 39 | 331,155 / 2,336,516 / 2,385,609 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,644,491 | 0 | 39 | 39 | 331,155 / 2,336,516 / 2,385,609 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_perf_extra__perf_extra_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 88,644,491 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,097 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 449,097 |  | <id: 449,097 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-11 00:00:00 ; 2026-06-13 00:00:00 ; 2026-04-23 00:00:00 ; 2026-06-16 00:00:00 ; 2026-03-27 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-11 00:00:00 ; 2026-06-13 00:00:00 ; 2026-04-23 00:00:00 ; 2026-06-16 00:00:00 ; 2026-03-27 00:00:00 |
| `memory_pressure_sample_count` | JSON | 92.34% | 306 |  | <nested> |
| `memory_pressure_min` | JSON | 92.34% | 1,091 |  | <nested> |
| `memory_pressure_max` | JSON | 92.34% | 37,851 |  | <nested> |
| `memory_pressure_lookback_hours` | JSON | 92.34% | 1 |  | <nested> |
| `max_cpu_queue_length` | JSON | 76.45% | 2,477 |  | <nested> |
| `max_cpu_kernel_utilization` | JSON | 73.47% | 101 |  | <nested> |
| `avg_cpu_interrupt` | JSON | 76.45% | 34 |  | <nested> |
| `max_cpu_interrupt` | JSON | 76.45% | 101 |  | <nested> |
| `avg_cpu_dpc` | JSON | 76.37% | 36 |  | <nested> |
| `max_cpu_utilization` | JSON | 73.47% | 201 |  | <nested> |

Full table: `dict/data__store__fleet__extra__d3_perf_extra__perf_extra_daily.parquet.columns.csv`.

## Anything odd

- `memory_pressure_lookback_hours`: constant column (one distinct value, 92.3% null)
- `date` and `day` are identical in every row

## Schema variation between files

Columns whose arrow type differs between files: `memory_pressure_sample_count`: string in 11 files, double in 28 files; `memory_pressure_min`: string in 11 files, double in 28 files; `memory_pressure_max`: string in 11 files, double in 28 files; `memory_pressure_lookback_hours`: string in 11 files, double in 28 files; `max_cpu_queue_length`: string in 28 files, double in 11 files; `max_cpu_kernel_utilization`: string in 28 files, double in 11 files; `avg_cpu_interrupt`: string in 28 files, double in 11 files; `max_cpu_interrupt`: string in 28 files, double in 11 files; `avg_cpu_dpc`: string in 28 files, double in 11 files; `max_cpu_utilization`: string in 28 files, double in 11 files
