# data__store__fleet__telemetry__W.parquet

- **Source id:** `data__store__fleet__telemetry__W.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 59 (total 1,233.8 MB on disk); first/last modified 2026-10-23 / 2026-10-25
- **Location:** `data/store/fleet/telemetry` (stem `<W>`)
- **Rows (full data):** 126,382,143  | **Columns:** 19
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 6,340,287 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 16.7 s)

## What one row is

one row per pc_key + date (day) (all 6,340,287 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 6,340,287 | 21,978 | 6,318,309 | no |
| pc_key + date (day) | 6,340,287 | 6,340,287 | 0 | yes |
| host | 6,340,287 | 21,978 | 6,318,309 | no |
| host + date (day) | 6,340,287 | 6,340,287 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2025-09-08 00:00:00 | 2026-10-23 00:00:00 | 126,382,143 | None | 59 | 59 | 1,653,895 / 2,292,129 / 2,385,733 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__telemetry__W.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 126,382,143 | 59 | 2025-09-08 00:00:00 | 2026-10-23 00:00:00 | 439,223 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 21,978 |  | <id: 21,978 distinct> |
| `host` | VARCHAR | 0.00% | 21,978 |  | <id: 21,978 distinct> |
| `date` | TIMESTAMP | 0.00% | 411 | 2025-09-08 00:00:00 .. 2026-10-23 00:00:00 | 2026-05-07 00:00:00 ; 2026-06-07 00:00:00 ; 2026-01-13 00:00:00 ; 2026-05-03 00:00:00 ; 2026-02-17 00:00:00 |
| `perf_score` | FLOAT | 3.33% | 74 | 0 .. 100 | 92 ; 100 ; 87 ; 97 ; 95 |
| `cpu_util` | FLOAT | 34.37% | 115 | 0 .. 158 | 6 ; 4 ; 1 ; 11 ; 3 |
| `cpu_kernel` | FLOAT | 34.38% | 87 | 0 .. 100 | 3 ; 2 ; 0 ; 6 ; 16 |
| `cpu_queue` | FLOAT | 83.54% | 286 | 0 .. 735 | 1 ; 0 ; 19 ; 2 ; 3 |
| `mem_util` | FLOAT | 34.57% | 94 | 2 .. 99 | 23 ; 60 ; 64 ; 46 ; 51 |
| `mem_pressure` | FLOAT | 94.72% | 2,634 | 0 .. 11940 | 841 ; 521 ; 0 ; 183 ; 2 |
| `disk_pct` | FLOAT | 0.05% | 100 | 1 .. 100 | 24 ; 38 ; 35 ; 36 ; 42 |
| `disk_free` | FLOAT | 0.05% | 2,623 | 1 .. 9995 | 359 ; 145 ; 154 ; 150 ; 74 |
| `uptime` | FLOAT | 0.05% | 709 | 0.5 .. 3819 | 0.5 ; 7 ; 5 ; 28 ; 1 |
| `event_total` | FLOAT | 0.00% | 1,265 | 0 .. 1168 | 14 ; 0 ; 2.5 ; 7 ; 22 |
| `event_netlat` | FLOAT | 0.00% | 11 | 0 .. 500 | 7 ; 0 ; 22 ; 2.5 ; 74.5 |
| `event_appcrash` | FLOAT | 0.00% | 11 | 0 .. 500 | 0 ; 2.5 ; 7 ; 249.5 ; 39.5 |
| `event_mem` | FLOAT | 0.00% | 10 | 0 .. 399.5 | 0 ; 149.5 ; 2.5 ; 39.5 ; 74.5 |
| `event_netoutage` | FLOAT | 0.00% | 8 | 0 .. 149.5 | 0 ; 2.5 ; 7 ; 12 ; 22 |
| `crash_count` | FLOAT | 0.00% | 2,476 | 0 .. 39467 | 0 ; 2 ; 6 ; 1 ; 3 |
| `pulls` | VARCHAR | 0.00% | 13 |  | older_readings (1,946,925) ; fleet_uniform (1,463,814) ; fleet_history (1,379,185) ; fleet_history_2 (1,320,442) ; retired_pcs (162,105) |

Full table: `dict/data__store__fleet__telemetry__W.parquet.columns.csv`.

## Anything odd

- `cpu_util`: max 158 is above 100 in a percentage-named column
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

All files have the same column names and types.
