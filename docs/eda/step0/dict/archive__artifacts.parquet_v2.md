# archive__artifacts.parquet_v2

- **Source id:** `archive__artifacts.parquet_v2`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 12.8 MB on disk); first/last modified 2026-10-10 / 2026-10-10
- **Location:** `_archive/artifacts`
- **Rows:** 1,564,336  | **Columns:** 17
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.4 s)

## What one row is

one row per host + date (day) (all 1,564,336 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 1,564,336 | 23,108 | 1,541,228 | no |
| host + date (day) | 1,564,336 | 1,564,336 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 1,564,336 | 0 | 11 | 11 | 105,408 / 146,152 / 148,168 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v2.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 23,108 |  | <id: 23,108 distinct> |
| `date` | TIMESTAMP_NS | 0.00% | 75 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-08-14 00:00:00 ; 2026-09-17 00:00:00 ; 2026-08-23 00:00:00 ; 2026-10-09 00:00:00 ; 2026-08-02 00:00:00 |
| `perf_score` | FLOAT | 3.84% | 66 | 2 .. 100 | 89 ; 80 ; 88 ; 96 ; 83 |
| `cpu_util` | FLOAT | 3.69% | 110 | 0 .. 138 | 10 ; 15 ; 25 ; 6 ; 5 |
| `cpu_kernel` | FLOAT | 3.66% | 84 | 0 .. 86 | 5 ; 6 ; 12 ; 3 ; 10 |
| `cpu_queue` | FLOAT | 42.85% | 304 | 0 .. 798 | 0 ; 1 ; 6 ; 10 ; 2 |
| `mem_util` | FLOAT | 3.93% | 96 | 2 .. 100 | 66 ; 70 ; 60 ; 65 ; 50 |
| `mem_pressure` | FLOAT | 76.13% | 2,787 | 0 .. 12837 | 174 ; 0 ; 25 ; 78 ; 47 |
| `disk_pct` | FLOAT | 0.05% | 100 | 1 .. 100 | 58 ; 7 ; 2 ; 26 ; 46 |
| `disk_free` | FLOAT | 0.06% | 2,483 | 1 .. 9988 | 100 ; 259 ; 868 ; 704 ; 128 |
| `uptime` | FLOAT | 0.05% | 258 | 0.5 .. 6954 | 1 ; 21 ; 3 ; 5 ; 9 |
| `event_total` | FLOAT | 0.00% | 1,389 | 0 .. 1350 | 24.5 ; 82 ; 14 ; 2.5 ; 271.5 |
| `event_netlat` | FLOAT | 0.00% | 11 | 0 .. 500 | 22 ; 74.5 ; 7 ; 2.5 ; 149.5 |
| `event_appcrash` | FLOAT | 0.00% | 11 | 0 .. 500 | 0 ; 249.5 ; 2.5 ; 22 ; 7 |
| `event_mem` | FLOAT | 0.00% | 10 | 0 .. 399.5 | 0 ; 12 ; 2.5 ; 149.5 ; 74.5 |
| `event_netoutage` | FLOAT | 0.00% | 9 | 0 .. 249.5 | 2.5 ; 0 ; 7 ; 39.5 ; 22 |
| `crash_count` | FLOAT | 0.00% | 1,432 | 0 .. 34078 | 0 ; 241 ; 1 ; 2 ; 26 |

Full table: `dict/archive__artifacts.parquet_v2.columns.csv`.

## Anything odd

- `cpu_util`: max 138 is above 100 in a percentage-named column

## Schema variation between files

All files have the same column names and types.
