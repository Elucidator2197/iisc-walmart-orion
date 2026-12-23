# data__store__fleet__extra__d3_gpu_disk__disk_latency_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_gpu_disk__disk_latency_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 11 (total 92.1 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_gpu_disk__disk_latency_daily`
- **Rows:** 24,433,010  | **Columns:** 13
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 5.1 s)

## What one row is

one row per pc_key + date (day) (all 24,433,010 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 24,433,010 | 379,040 | 24,053,970 | no |
| pc_key + date (day) | 24,433,010 | 24,433,010 | 0 | yes |
| pc_key + day (day) | 24,433,010 | 24,433,010 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-08-12 00:00:00 | 2026-10-23 00:00:00 | 24,433,010 | 0 | 11 | 11 | 1,652,465 / 2,326,235 / 2,376,069 | none |
| `day` | date | 2026-08-12 00:00:00 | 2026-10-23 00:00:00 | 24,433,010 | 0 | 11 | 11 | 1,652,465 / 2,326,235 / 2,376,069 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_gpu_disk__disk_latency_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 24,433,010 | 11 | 2026-08-12 00:00:00 | 2026-10-23 00:00:00 | 379,040 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 379,040 |  | <id: 379,040 distinct> |
| `date` | DATE | 0.00% | 73 | 2026-08-12 .. 2026-10-23 | 2026-10-18 00:00:00 ; 2026-10-14 00:00:00 ; 2026-09-20 00:00:00 ; 2026-08-29 00:00:00 ; 2026-10-23 00:00:00 |
| `day` | DATE | 0.00% | 73 | 2026-08-12 .. 2026-10-23 | 2026-10-18 00:00:00 ; 2026-10-14 00:00:00 ; 2026-09-20 00:00:00 ; 2026-08-29 00:00:00 ; 2026-10-23 00:00:00 |
| `latency_rows` | BIGINT | 0.00% | 359 | 1 .. 1313 | 4 ; 104 ; 6 ; 8 ; 10 |
| `disks` | BIGINT | 0.00% | 54 | 0 .. 53 | 1 ; 9 ; 2 ; 3 ; 4 |
| `lat_read_latency_avg_max` | DOUBLE | 4.05% | 557 | 0 .. 8.26e+07 | 0 ; 10 ; 20 ; 40 ; 30 |
| `lat_read_latency_avg_mean` | DOUBLE | 4.05% | 1,294 | 0 .. 8.26e+07 | 0 ; 0.3846 ; 5 ; 10 ; 20 |
| `lat_read_latency_max_max` | DOUBLE | 4.04% | 673 | 0 .. 2.622e+08 | 0 ; 10 ; 20 ; 190 ; 30 |
| `lat_read_latency_max_mean` | DOUBLE | 4.04% | 2,736 | 0 .. 2.622e+08 | 0 ; 10 ; 5 ; 95 ; 20 |
| `lat_write_latency_max_max` | DOUBLE | 4.04% | 740 | 0 .. 3.023e+06 | 0 ; 300 ; 50 ; 10 ; 40 |
| `lat_write_latency_max_mean` | DOUBLE | 4.04% | 5,116 | 0 .. 3.023e+06 | 0 ; 37.69 ; 30 ; 10 ; 20 |
| `lat_write_latency_avg_max` | DOUBLE | 4.05% | 172 | 0 .. 315830 | 0 ; 10 ; 20 ; 70 ; 30 |
| `lat_write_latency_avg_mean` | DOUBLE | 4.05% | 2,040 | 0 .. 315830 | 0 ; 5.769 ; 5 ; 10 ; 22.11 |

Full table: `dict/data__store__fleet__extra__d3_gpu_disk__disk_latency_daily.parquet.columns.csv`.

## Anything odd

- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
