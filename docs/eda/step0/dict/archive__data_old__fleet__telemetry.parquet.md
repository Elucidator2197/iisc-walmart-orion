# archive__data_old__fleet__telemetry.parquet

- **Source id:** `archive__data_old__fleet__telemetry.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 39 (total 871.5 MB on disk); first/last modified 2026-10-23 / 2026-10-24
- **Location:** `_archive/data_old/fleet/telemetry`
- **Rows (full data):** 85,254,662  | **Columns:** 19
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,266,377 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 13.5 s)

## What one row is

one row per pc_key + date (day) (all 4,266,377 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 4,266,377 | 21,551 | 4,244,826 | no |
| pc_key + date (day) | 4,266,377 | 4,266,377 | 0 | yes |
| host | 4,266,377 | 21,551 | 4,244,826 | no |
| host + date (day) | 4,266,377 | 4,266,377 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-21 00:00:00 | 85,254,662 | None | 39 | 39 | 316,976 / 2,283,915 / 2,385,733 | none |

Rows per ISO week for every date column: `dict/archive__data_old__fleet__telemetry.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 85,254,662 | 39 | 2026-02-01 00:00:00 | 2026-10-21 00:00:00 | 430,816 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 21,551 |  | <id: 21,551 distinct> |
| `host` | VARCHAR | 0.00% | 21,551 |  | <id: 21,551 distinct> |
| `date` | TIMESTAMP_NS | 0.00% | 263 | 2026-02-01 00:00:00 .. 2026-10-21 00:00:00 | 2026-02-25 00:00:00 ; 2026-08-21 00:00:00 ; 2026-05-05 00:00:00 ; 2026-03-10 00:00:00 ; 2026-02-06 00:00:00 |
| `perf_score` | FLOAT | 3.91% | 72 | 0 .. 100 | 100 ; 96 ; 98 ; 90 ; 85 |
| `cpu_util` | FLOAT | 5.27% | 114 | 0 .. 158 | 23 ; 3 ; 2 ; 47 ; 11 |
| `cpu_kernel` | FLOAT | 5.29% | 87 | 0 .. 100 | 9 ; 1 ; 28 ; 4 ; 5 |
| `cpu_queue` | FLOAT | 76.20% | 284 | 0 .. 735 | 0 ; 1 ; 6 ; 3 ; 2 |
| `mem_util` | FLOAT | 5.58% | 94 | 2 .. 99 | 72 ; 53 ; 51 ; 49 ; 48 |
| `mem_pressure` | FLOAT | 92.59% | 2,580 | 0 .. 11940 | 90 ; 321 ; 195 ; 47 ; 9 |
| `disk_pct` | FLOAT | 0.06% | 100 | 1 .. 100 | 11 ; 38 ; 14 ; 24 ; 43 |
| `disk_free` | FLOAT | 0.05% | 2,538 | 1 .. 9995 | 105 ; 145 ; 406 ; 359 ; 408 |
| `uptime` | FLOAT | 0.05% | 690 | 0.5 .. 3819 | 2 ; 5 ; 4 ; 3 ; 9 |
| `event_total` | FLOAT | 0.00% | 1,248 | 0 .. 1168 | 77 ; 2.5 ; 7 ; 9.5 ; 7.5 |
| `event_netlat` | FLOAT | 0.00% | 11 | 0 .. 500 | 74.5 ; 2.5 ; 7 ; 12 ; 249.5 |
| `event_appcrash` | FLOAT | 0.00% | 11 | 0 .. 500 | 0 ; 2.5 ; 39.5 ; 249.5 ; 7 |
| `event_mem` | FLOAT | 0.00% | 10 | 0 .. 399.5 | 0 ; 2.5 ; 39.5 ; 149.5 ; 7 |
| `event_netoutage` | FLOAT | 0.00% | 8 | 0 .. 149.5 | 0 ; 2.5 ; 7 ; 12 ; 22 |
| `crash_count` | FLOAT | 0.00% | 1,982 | 0 .. 22159 | 0 ; 1 ; 2 ; 31 ; 241 |
| `pulls` | VARCHAR | 0.00% | 3 |  | fleet_uniform (2,844,743) ; fleet_history_2 (1,259,602) ; retired_pcs (162,032) |

Full table: `dict/archive__data_old__fleet__telemetry.parquet.columns.csv`.

## Anything odd

- `cpu_util`: max 158 is above 100 in a percentage-named column
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

Columns whose arrow type differs between files: `date`: timestamp[ns] in 26 files, timestamp[us] in 13 files
