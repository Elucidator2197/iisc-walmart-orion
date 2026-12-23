# data__raw__orion___pulls__D__pc_lists__store_pcs.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__store_pcs.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 1.3 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists` (stem `store_pcs`)
- **Rows:** 33,108  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.8 s)

## What one row is

one row per `host` (distinct = rows = 33,108, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 33,108 | 33,108 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `end_day` (primary) | date | 2026-10-21 00:00:00 | 2026-10-21 00:00:00 | 33,108 | 0 | 1 | 1 | 33,108 / 33,108 / 33,108 | none |
| `start_day` | date | 2026-10-08 00:00:00 | 2026-10-08 00:00:00 | 33,108 | 0 | 1 | 1 | 33,108 / 33,108 / 33,108 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__store_pcs.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 33,108 |  | <id: 33,108 distinct> |
| `group` | VARCHAR | 0.00% | 1 |  | A (33,108) |
| `start_day` | DATE | 0.00% | 1 | 2026-10-08 .. 2026-10-08 | 2026-10-08 00:00:00 |
| `end_day` | DATE | 0.00% | 1 | 2026-10-21 .. 2026-10-21 | 2026-10-21 00:00:00 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__store_pcs.csv.columns.csv`.

## Anything odd

- `group`: constant column (one distinct value, 0.0% null)
- `start_day`: constant column (one distinct value, 0.0% null)
- `end_day`: constant column (one distinct value, 0.0% null)
