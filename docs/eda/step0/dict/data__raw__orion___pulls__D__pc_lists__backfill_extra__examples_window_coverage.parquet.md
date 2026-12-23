# data__raw__orion___pulls__D__pc_lists__backfill_extra__examples_window_coverage.parquet

- **Source id:** `data__raw__orion___pulls__D__pc_lists__backfill_extra__examples_window_coverage.parquet`  | **zone:** raw_orion  | **format:** parquet (.parquet)
- **Files:** 1 (total 0.6 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists/backfill_extra` (stem `examples_window_coverage`)
- **Rows:** 46,465  | **Columns:** 9
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per host + week (day) (all 46,465 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 46,465 | 31,243 | 15,222 | no |
| host + week (day) | 46,465 | 46,465 | 0 | yes |
| host + end_date (day) | 46,465 | 46,465 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W35 | 2026-W41 | 46,465 | 0 | 7 | 7 | 2,205 / 3,497 / 16,616 | none |
| `end_date` | date | 2026-08-23 00:00:00 | 2026-10-07 00:00:00 | 46,465 | 0 | 8 | 8 | 796 / 3,617 / 16,676 | none |
| `ref_date` | date | 2026-08-26 00:00:00 | 2026-10-10 00:00:00 | 46,465 | 0 | 7 | 7 | 2,205 / 3,497 / 16,616 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__examples_window_coverage.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 31,243 |  | <id: 31,243 distinct> |
| `ref_date` | TIMESTAMP_NS | 0.00% | 46 | 2026-08-26 00:00:00 .. 2026-10-10 00:00:00 | 2026-10-02 00:00:00 ; 2026-10-01 00:00:00 ; 2026-10-06 00:00:00 ; 2026-09-28 00:00:00 ; 2026-10-05 00:00:00 |
| `week` | VARCHAR | 0.00% | 7 |  | 2026-W40 (16,616) ; 2026-W41 (14,593) ; 2026-W39 (3,504) ; 2026-W36 (3,497) ; 2026-W38 (3,121) |
| `role` | VARCHAR | 0.00% | 3 |  | test (21,714) ; train (15,256) ; fresh_test (9,495) |
| `end_date` | TIMESTAMP_NS | 0.00% | 46 | 2026-08-23 00:00:00 .. 2026-10-07 00:00:00 | 2026-09-29 00:00:00 ; 2026-09-28 00:00:00 ; 2026-10-03 00:00:00 ; 2026-09-25 00:00:00 ; 2026-10-02 00:00:00 |
| `need_days` | BIGINT | 0.00% | 29 | 0 .. 28 | 28 ; 2 ; 24 ; 3 ; 27 |
| `covered_days` | BIGINT | 0.00% | 29 | 0 .. 28 | 0 ; 28 ; 24 ; 3 ; 27 |
| `missing_days` | BIGINT | 0.00% | 29 | 0 .. 28 | 28 ; 0 ; 2 ; 24 ; 16 |
| `gap` | VARCHAR | 0.00% | 3 |  | complete (25,960) ; no extra rows at all (20,504) ; partly covered (1) |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__examples_window_coverage.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
