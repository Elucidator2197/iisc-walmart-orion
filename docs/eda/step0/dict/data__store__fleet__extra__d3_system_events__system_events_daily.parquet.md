# data__store__fleet__extra__d3_system_events__system_events_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_system_events__system_events_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 31 (total 694.4 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_system_events__system_events_daily`
- **Rows (full data):** 64,159,579  | **Columns:** 49
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 79.5 s)

## What one row is

one row per pc_key + date (day) (all 64,159,579 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key + date (day) | 64,159,579 | 64,159,579 | 0 | yes |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-03-23 00:00:00 | 2026-10-23 00:00:00 | 64,159,579 | 0 | 31 | 31 | 1,469,651 / 2,085,523 / 2,131,251 | none |
| `day` | date | 2026-03-23 00:00:00 | 2026-10-23 00:00:00 | 64,159,579 | 0 | 31 | 31 | 1,469,651 / 2,085,523 / 2,131,251 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_system_events__system_events_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 64,159,579 | 31 | 2026-03-23 00:00:00 | 2026-10-23 00:00:00 | 387,954 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 387,954 |  | <id: 387,954 distinct> |
| `date` | DATE | 0.00% | 215 | 2026-03-23 .. 2026-10-23 | 2026-09-15 00:00:00 ; 2026-09-19 00:00:00 ; 2026-09-05 00:00:00 ; 2026-08-23 00:00:00 ; 2026-06-06 00:00:00 |
| `day` | DATE | 0.00% | 215 | 2026-03-23 .. 2026-10-23 | 2026-09-15 00:00:00 ; 2026-09-19 00:00:00 ; 2026-09-05 00:00:00 ; 2026-08-23 00:00:00 ; 2026-06-06 00:00:00 |
| `all_critical` | BIGINT | 0.00% | n/a | 0 .. 370 | 1 ; 0 ; 2 ; 3 ; 6 |
| `all_error` | BIGINT | 0.00% | n/a | 0 .. 24382 | 0 ; 1 ; 16 ; 28 ; 2 |
| `all_warning` | BIGINT | 0.00% | n/a | 0 .. 37898 | 13 ; 0 ; 1 ; 2 ; 24 |
| `all_information` | BIGINT | 0.00% | n/a | 0 .. 21285 | 28 ; 4 ; 66 ; 87 ; 3 |
| `all_verbose` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `all_other_level` | BIGINT | 0.00% | n/a | 0 .. 1815 | 10 ; 13 ; 11 ; 12 ; 14 |
| `system_critical` | BIGINT | 0.00% | n/a | 0 .. 370 | 1 ; 0 ; 2 ; 3 ; 6 |
| `system_error` | BIGINT | 0.00% | n/a | 0 .. 16475 | 0 ; 1 ; 16 ; 28 ; 2 |
| `system_warning` | BIGINT | 0.00% | n/a | 0 .. 37898 | 13 ; 0 ; 1 ; 2 ; 24 |
| `system_information` | BIGINT | 0.00% | n/a | 0 .. 9519 | 10 ; 4 ; 1 ; 3 ; 11 |
| `system_verbose` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `storage_critical` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `storage_error` | BIGINT | 0.00% | n/a | 0 .. 24382 | 0 ; 2 ; 1 ; 9849 ; 9545 |
| `storage_warning` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `storage_information` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `storage_verbose` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |
| `sys_rows` | BIGINT | 0.00% | n/a | 1 .. 48747 | 52 ; 18 ; 77 ; 100 ; 32 |
| `logs` | BIGINT | 0.00% | n/a | 0 .. 5 | 3 ; 2 ; 4 ; 1 ; 0 |
| `evid_507` | BIGINT | 0.00% | n/a | 0 .. 23374 | 0 ; 2 ; 9849 ; 9545 ; 12 |
| `evid_1010` | BIGINT | 0.00% | n/a | 0 .. 21282 | 18 ; 0 ; 62 ; 86 ; 26 |
| `evid_19` | BIGINT | 0.00% | n/a | 0 .. 13943 | 10 ; 4 ; 3 ; 1 ; 9 |
| `evid_17` | BIGINT | 0.00% | n/a | 0 .. 16584 | 0 ; 91 ; 2 ; 3 ; 8 |
| `evid_20` | BIGINT | 0.00% | n/a | 0 .. 16475 | 0 ; 1 ; 16 ; 28 ; 2 |
| `evid_219` | BIGINT | 0.00% | n/a | 0 .. 37898 | 13 ; 0 ; 1 ; 3 ; 2 |
| `evid_37` | BIGINT | 0.00% | n/a | 0 .. 4464 | 0 ; 1 ; 2 ; 24 ; 12 |
| `evid_500` | BIGINT | 0.00% | n/a | 0 .. 11858 | 0 ; 1 ; 2 ; 43 ; 19 |
| `evid_505` | BIGINT | 0.00% | n/a | 0 .. 11900 | 0 ; 2 ; 47 ; 789 ; 29 |
| `evid_502` | BIGINT | 0.00% | n/a | 0 .. 11906 | 0 ; 2 ; 33 ; 1 ; 790 |
| `evid_7026` | BIGINT | 0.00% | n/a | 0 .. 841 | 0 ; 1 ; 9 ; 3 ; 2 |
| `evid_20003` | BIGINT | 0.00% | n/a | 0 .. 9516 | 0 ; 2 ; 3 ; 4 ; 28 |
| `evid_0` | BIGINT | 0.00% | n/a | 0 .. 16 | 0 ; 1 ; 13 ; 15 ; 14 |
| `evid_41` | BIGINT | 0.00% | n/a | 0 .. 370 | 1 ; 0 ; 2 ; 3 ; 6 |
| `evid_504` | BIGINT | 0.00% | n/a | 0 .. 5700 | 0 |
| `evid_503` | BIGINT | 0.00% | n/a | 0 .. 8974 | 0 ; 26 ; 4 ; 9 ; 5 |
| `evid_13` | BIGINT | 0.00% | n/a | 0 .. 12561 | 0 ; 1 ; 3 ; 2 ; 5 |
| `evid_506` | BIGINT | 0.00% | n/a | 0 .. 4571 | 0 ; 25 ; 4 ; 9 ; 5 |
| `evid_10111` | BIGINT | 0.00% | n/a | 0 .. 113 | 0 ; 1 ; 2 ; 5 ; 3 |
| `evid_501` | BIGINT | 0.00% | n/a | 0 .. 2286 | 0 ; 4 ; 2 ; 3 |
| `evid_4101` | BIGINT | 0.00% | n/a | 0 .. 2861 | 0 ; 1 ; 2 |
| `evid_510` | BIGINT | 0.00% | n/a | 0 .. 1819 | 0 ; 1 ; 2 ; 36 |
| `evid_10110` | BIGINT | 0.00% | n/a | 0 .. 35 | 0 ; 1 |
| `evid_86` | BIGINT | 0.00% | n/a | 0 .. 31 | 0 ; 2 |
| `evid_18` | BIGINT | 0.00% | n/a | 0 .. 2 | 0 |
| `evid_none` | BIGINT | 0.00% | n/a | 0 .. 186 | 10 ; 13 ; 11 ; 12 ; 14 |
| `evid_no_results` | BIGINT | 0.00% | n/a | 0 .. 1815 | 0 ; 14 |
| `evid_other` | BIGINT | 0.00% | n/a | 0 .. 0 | 0 |

Full table: `dict/data__store__fleet__extra__d3_system_events__system_events_daily.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.

## Schema variation between files

All files have the same column names and types.
