# data__store__fleet__extra__d3_app_perf__app_perf_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_app_perf__app_perf_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 616.5 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_app_perf__app_perf_daily`
- **Rows (full data):** 88,635,794  | **Columns:** 14
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 33.9 s)

## What one row is

one row per pc_key + date (day) (all 88,635,794 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key + date (day) | 88,635,794 | 88,635,794 | 0 | yes |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | 0 | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | 0 | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_app_perf__app_perf_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 88,635,794 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,036 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 449,036 |  | <id: 449,036 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-29 00:00:00 ; 2026-06-05 00:00:00 ; 2026-05-27 00:00:00 ; 2026-08-12 00:00:00 ; 2026-05-25 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-29 00:00:00 ; 2026-06-05 00:00:00 ; 2026-05-27 00:00:00 ; 2026-08-12 00:00:00 ; 2026-05-25 00:00:00 |
| `app_crashes_rows` | BIGINT | 0.00% | n/a | 0 .. 6580 | 28 ; 25 ; 2 ; 19 ; 24 |
| `app_crashes_max` | DOUBLE | 4.78% | n/a | 0 .. 6658 | 0 ; 1 ; 2 ; 4 ; 10 |
| `app_crashes_mean` | DOUBLE | 4.78% | n/a | 0 .. 1288 | 0 ; 0.0357 ; 0.04 ; 0.0417 ; 0.0526 |
| `app_cpu_rows` | BIGINT | 0.00% | n/a | 0 .. 1994 | 12 ; 10 ; 3 ; 11 ; 2 |
| `app_cpu_max` | DOUBLE | 7.86% | n/a | 0 .. 100 | 3 ; 2 ; 1 ; 0 ; 8 |
| `app_cpu_mean` | DOUBLE | 7.86% | n/a | 0 .. 100 | 0.75 ; 0.4 ; 0.3333 ; 0.1818 ; 0.5 |
| `app_mem_rows` | BIGINT | 0.00% | n/a | 0 .. 2152 | 12 ; 11 ; 4 ; 2 ; 8 |
| `app_mem_max` | DOUBLE | 7.71% | n/a | 0 .. 326 | 14 ; 11 ; 7 ; 24 ; 3 |
| `app_mem_mean` | DOUBLE | 7.71% | n/a | 0 .. 114 | 3.5 ; 1.727 ; 2.75 ; 2.818 ; 2 |
| `app_crashes_sum` | DOUBLE | 4.78% | n/a | 0 .. 6658 | 0 ; 1 ; 2 ; 4 ; 10 |
| `app_other_rows` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |

Full table: `dict/data__store__fleet__extra__d3_app_perf__app_perf_daily.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.

## Schema variation between files

All files have the same column names and types.
