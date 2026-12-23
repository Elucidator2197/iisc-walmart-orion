# archive__data_old__daily.parquet

- **Source id:** `archive__data_old__daily.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 1.1 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily`
- **Rows:** 37,228  | **Columns:** 14
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per `pc_key` (distinct = rows = 37,228, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 37,228 | 37,228 | 0 | yes |
| host | 37,228 | 37,228 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 37,228 | 0 | 14 | 14 | 20 / 528 / 29,894 | none |
| `last_day` | str | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 37,228 | 0 | 13 | 13 | 104 / 383 / 33,002 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |
| `host` | VARCHAR | 0.00% | 37,228 |  | <id: 37,228 distinct> |
| `case_variants` | BIGINT | 0.00% | 2 | 1 .. 2 | 1 ; 2 |
| `ambiguous` | BOOLEAN | 0.00% | 2 |  | true=3 ; false=37,225 |
| `serials` | VARCHAR[] | 0.00% | 36,855 |  | <text: length min 0 / median 1 / max 784> |
| `first_day` | VARCHAR | 0.00% | 89 |  | 2026-09-12 ; 2026-07-27 ; 2026-09-19 ; 2026-09-14 ; 2026-08-27 |
| `last_day` | VARCHAR | 0.00% | 87 |  | 2026-10-12 ; 2026-10-21 ; 2026-08-13 ; 2026-09-11 ; 2026-10-15 |
| `is_virtual` | VARCHAR | 0.01% | 8 |  | No (35,229) ; Yes (1,978) ; TSE-Error: Sensor evaluation timed out (8) ;  (5) ; [no results] (3) |
| `model` | VARCHAR | 0.02% | 285 |  | HP EliteDesk 800 G5 DM ; ThinkPad P1 Gen 7 ; Mac16,7 ; HP Pro SFF 400 G9 Desktop PC ; HP EliteBook 840 G8 Notebook PC |
| `manufacturer` | VARCHAR | 0.02% | 16 |  | Dell Inc. (18,832) ; Apple (7,607) ; HP (4,375) ; LENOVO (4,355) ; Microsoft Corporation (1,072) |
| `chassis_type` | VARCHAR | 0.02% | 60 |  | Mini Tower ; Notebook ; Mac16,7 ; Desktop ; Virtual |
| `operating_system` | VARCHAR | 0.00% | 19 |  | Windows 11 Enterprise (26,644) ; macOS (7,602) ; Windows 10 Enterprise (2,259) ; Windows 11 企业版 (423) ; Windows 11 Enterprise multi-session (157) |
| `pool` | VARCHAR | 0.00% | 2 |  | main (27,228) ; fresh (10,000) |
| `names_for_short_host` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/archive__data_old__daily.parquet.columns.csv`.

## Anything odd

- `is_virtual`: 0.0% blank strings (not null)
- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `names_for_short_host`: constant column (one distinct value, 0.0% null)

## Schema variation between files

All files have the same column names and types.
