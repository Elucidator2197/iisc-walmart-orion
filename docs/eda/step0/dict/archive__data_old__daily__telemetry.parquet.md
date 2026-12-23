# archive__data_old__daily__telemetry.parquet

- **Source id:** `archive__data_old__daily__telemetry.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 30.3 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/telemetry`
- **Rows:** 2,792,664  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.5 s)

## What one row is

one row per host + date (day) (all 2,792,664 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 2,792,664 | 37,228 | 2,755,436 | no |
| host + date (day) | 2,792,664 | 2,792,664 | 0 | yes |
| pc_key | 2,792,664 | 37,228 | 2,755,436 | no |
| pc_key + date (day) | 2,792,664 | 2,792,664 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,792,664 | 0 | 14 | 14 | 1,143 / 220,652 / 236,841 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__telemetry.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,792,664 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 37,228 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |
| `date` | TIMESTAMP_NS | 0.00% | 89 | 2026-07-25 00:00:00 .. 2026-10-21 00:00:00 | 2026-09-15 00:00:00 ; 2026-09-05 00:00:00 ; 2026-08-15 00:00:00 ; 2026-09-03 00:00:00 ; 2026-10-07 00:00:00 |
| `perf_score` | FLOAT | 3.87% | 67 | 2 .. 100 | 100 ; 98 ; 82 ; 85 ; 95 |
| `cpu_util` | FLOAT | 3.76% | 115 | 0 .. 158 | 5 ; 4 ; 19 ; 10 ; 22 |
| `cpu_kernel` | FLOAT | 3.74% | 87 | 0 .. 100 | 3 ; 2 ; 12 ; 6 ; 11 |
| `cpu_queue` | FLOAT | 37.47% | 387 | 0 .. 1311 | 0 ; 1 ; 6 ; 2 ; 5 |
| `mem_util` | FLOAT | 4.04% | 96 | 2 .. 100 | 54 ; 55 ; 67 ; 58 ; 62 |
| `mem_pressure` | FLOAT | 79.84% | 3,336 | 0 .. 12837 | 46 ; 0 ; 164 ; 87 ; 334 |
| `disk_pct` | FLOAT | 0.04% | 101 | 0 .. 100 | 31 ; 35 ; 36 ; 96 ; 27 |
| `disk_free` | FLOAT | 0.05% | 3,021 | 1 .. 9988 | 162 ; 154 ; 150 ; 8 ; 344 |
| `uptime` | FLOAT | 0.04% | 464 | 0.5 .. 6954 | 2 ; 4 ; 11 ; 0.5 ; 12 |
| `event_total` | FLOAT | 0.00% | 1,496 | 0 .. 1350 | 0 ; 2.5 ; 5 ; 77 ; 74.5 |
| `event_netlat` | FLOAT | 0.00% | 11 | 0 .. 500 | 0 ; 2.5 ; 74.5 ; 7 ; 500 |
| `event_appcrash` | FLOAT | 0.00% | 11 | 0 .. 500 | 0 ; 2.5 ; 74.5 ; 22 ; 39.5 |
| `event_mem` | FLOAT | 0.00% | 10 | 0 .. 399.5 | 0 ; 12 ; 22 ; 2.5 ; 39.5 |
| `event_netoutage` | FLOAT | 0.00% | 9 | 0 .. 249.5 | 0 ; 2.5 ; 22 ; 7 ; 12 |
| `crash_count` | FLOAT | 0.00% | 1,718 | 0 .. 34078 | 0 ; 2 ; 3 ; 54 ; 28 |
| `pulls` | VARCHAR | 0.00% | 20 |  | backfill_extra+fresh_controls (644,001) ; backfill_extra+option_a (504,130) ; backfill_extra+option_a_topup (425,872) ; backfill_extra+option_a+sep_controls (420,674) ; backfill_extra+oct_extend (347,621) |
| `pc_key` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |

Full table: `dict/archive__data_old__daily__telemetry.parquet.columns.csv`.

## Anything odd

- `cpu_util`: max 158 is above 100 in a percentage-named column

## Schema variation between files

All files have the same column names and types.
