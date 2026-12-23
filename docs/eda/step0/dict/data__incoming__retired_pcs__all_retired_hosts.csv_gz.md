# data__incoming__retired_pcs__all_retired_hosts.csv_gz

- **Source id:** `data__incoming__retired_pcs__all_retired_hosts.csv_gz`  | **zone:** incoming  | **format:** csv (.csv.gz)
- **Files:** 1 (total 0.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/retired_pcs` (stem `all_retired_hosts`)
- **Rows:** 65,030  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.2 s)

## What one row is

one row per `host` (distinct = rows = 65,030, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 65,030 | 65,030 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-02-01 00:00:00 | 2026-07-25 00:00:00 | 64,989 | 0 | 26 | 26 | 90 / 727 / 45,566 | none |
| `last_day` | date | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 64,989 | 0 | 26 | 26 | 224 / 2,477 / 3,848 | none |

Rows per ISO week for every date column: `dict/data__incoming__retired_pcs__all_retired_hosts.csv_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 65,030 |  | <id: 65,030 distinct> |
| `chassis_type` | VARCHAR | 0.06% | 91 |  | Tower ; Virtual ; Desktop ; Notebook ; Mini Tower |
| `is_virtual` | VARCHAR | 0.06% | 20 |  | No (53,694) ; Yes (10,786) ; TSE-Error: Sensor evaluation timed out (294) ; TSE-Error: Failed to send to sensor c... (92) ; [no results] (50) |
| `operating_system` | VARCHAR | 0.06% | 25 |  | Windows 11 Enterprise (50,597) ; macOS (6,112) ; Windows 10 Enterprise (5,139) ; Windows 11 Enterprise multi-session (1,641) ; macOS) (642) |
| `first_day` | DATE | 0.06% | 175 | 2026-02-01 .. 2026-07-25 | 2026-02-01 00:00:00 ; 2026-02-07 00:00:00 ; 2026-03-28 00:00:00 ; 2026-02-05 00:00:00 ; 2026-03-07 00:00:00 |
| `last_day` | DATE | 0.06% | 176 | 2026-02-01 .. 2026-07-26 | 2026-02-11 00:00:00 ; 2026-04-09 00:00:00 ; 2026-03-21 00:00:00 ; 2026-03-25 00:00:00 ; 2026-03-28 00:00:00 |

Full table: `dict/data__incoming__retired_pcs__all_retired_hosts.csv_gz.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
