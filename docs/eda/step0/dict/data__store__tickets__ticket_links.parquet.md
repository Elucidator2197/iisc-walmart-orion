# data__store__tickets__ticket_links.parquet

- **Source id:** `data__store__tickets__ticket_links.parquet`  | **zone:** store_tickets  | **format:** parquet (.parquet)
- **Files:** 1 (total 21.9 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/tickets` (stem `ticket_links`)
- **Rows:** 3,954,917  | **Columns:** 3
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.5 s)

## What one row is

one row per `number` (distinct = rows = 3,954,917, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 3,954,917 | 3,954,917 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 3,954,917 |  | <id: 3,954,917 distinct> |
| `pc_key_fleet` | VARCHAR | 96.46% | 78,093 |  | <id: 78,093 distinct> |
| `link_fleet` | VARCHAR | 0.00% | 7 |  | none (3,813,403) ; full name (57,925) ; text name (40,418) ; serial (35,986) ; short name (5,658) |

Full table: `dict/data__store__tickets__ticket_links.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
