# data__incoming__retired_pcs__retired_pcs.csv_gz

- **Source id:** `data__incoming__retired_pcs__retired_pcs.csv_gz`  | **zone:** incoming  | **format:** csv (.csv.gz)
- **Files:** 1 (total 0.4 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/retired_pcs` (stem `retired_pcs`)
- **Rows:** 46,421  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.0 s)

## What one row is

one row per `host` (distinct = rows = 46,421, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 46,421 | 46,421 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-02-01 00:00:00 | 2026-07-25 00:00:00 | 46,421 | 0 | 26 | 26 | 76 / 553 / 31,373 | none |
| `last_day` | date | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 46,421 | 0 | 26 | 26 | 150 / 1,736 / 2,805 | none |

Rows per ISO week for every date column: `dict/data__incoming__retired_pcs__retired_pcs.csv_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 46,421 |  | <id: 46,421 distinct> |
| `chassis_type` | VARCHAR | 0.00% | 9 |  | Notebook (25,242) ; Desktop (15,826) ; Convertible (3,015) ; Mini PC (830) ; Mini Tower (486) |
| `first_day` | DATE | 0.00% | 174 | 2026-02-01 .. 2026-07-25 | 2026-03-06 00:00:00 ; 2026-02-01 00:00:00 ; 2026-03-11 00:00:00 ; 2026-05-03 00:00:00 ; 2026-05-27 00:00:00 |
| `last_day` | DATE | 0.00% | 176 | 2026-02-01 .. 2026-07-26 | 2026-05-08 00:00:00 ; 2026-02-20 00:00:00 ; 2026-03-17 00:00:00 ; 2026-02-23 00:00:00 ; 2026-04-10 00:00:00 |

Full table: `dict/data__incoming__retired_pcs__retired_pcs.csv_gz.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
