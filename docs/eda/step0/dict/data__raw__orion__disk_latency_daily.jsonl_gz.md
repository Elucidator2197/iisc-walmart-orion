# data__raw__orion__disk_latency_daily.jsonl_gz

- **Source id:** `data__raw__orion__disk_latency_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 11 (total 199.8 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/disk_latency_daily`
- **Rows:** 24,433,010  | **Columns:** 14
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 302.9 s)

## What one row is

one row per computer_name + day (day) (all 24,433,010 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 24,433,010 | 379,040 | 24,053,970 | no |
| computer_name + day (day) | 24,433,010 | 24,433,010 | 0 | yes |
| host | 24,433,010 | 379,040 | 24,053,970 | no |
| host + day (day) | 24,433,010 | 24,433,010 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-08-12 00:00:00 | 2026-10-23 00:00:00 | 24,433,010 | 0 | 11 | 11 | 1,652,465 / 2,326,235 / 2,376,069 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__disk_latency_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_gpu_disk | 24,433,010 | 11 | 2026-08-12 00:00:00 | 2026-10-23 00:00:00 | 379,040 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 379,040 |  | <id: 379,040 distinct> |
| `host` | VARCHAR | 0.00% | 379,040 |  | <id: 379,040 distinct> |
| `day` | DATE | 0.00% | 73 | 2026-08-12 .. 2026-10-23 | 2026-10-14 00:00:00 ; 2026-10-15 00:00:00 ; 2026-09-17 00:00:00 ; 2026-08-26 00:00:00 ; 2026-10-22 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 413,315 |  | <id: 413,315 distinct> |
| `latency_rows` | BIGINT | 0.00% | 359 | 1 .. 1313 | 4 ; 16 ; 6 ; 32 ; 8 |
| `disks` | BIGINT | 0.00% | 54 | 0 .. 53 | 1 ; 2 ; 8 ; 7 ; 3 |
| `lat_read_latency_avg_max` | DOUBLE | 4.05% | 557 | 0 .. 8.26e+07 | 0 ; 10 ; 20 ; 60 ; 420 |
| `lat_read_latency_avg_mean` | DOUBLE | 4.05% | 1,294 | 0 .. 8.26e+07 | 0 ; 10 ; 5 ; 20 ; 2.5 |
| `lat_read_latency_max_max` | DOUBLE | 4.04% | 673 | 0 .. 2.622e+08 | 0 ; 10 ; 30 ; 20 ; 190 |
| `lat_read_latency_max_mean` | DOUBLE | 4.04% | 2,736 | 0 .. 2.622e+08 | 0 ; 10 ; 5 ; 30 ; 1.429 |
| `lat_write_latency_max_max` | DOUBLE | 4.04% | 740 | 0 .. 3.023e+06 | 0 ; 10 ; 60 ; 50 ; 40 |
| `lat_write_latency_max_mean` | DOUBLE | 4.04% | 5,116 | 0 .. 3.023e+06 | 0 ; 7.5 ; 30 ; 5 ; 50 |
| `lat_write_latency_avg_max` | DOUBLE | 4.05% | 172 | 0 .. 315830 | 0 ; 10 ; 30 ; 20 ; 120 |
| `lat_write_latency_avg_mean` | DOUBLE | 4.05% | 2,040 | 0 .. 315830 | 0 ; 6.25 ; 15 ; 5 ; 10 |

Full table: `dict/data__raw__orion__disk_latency_daily.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name` and `host` are identical in every row
