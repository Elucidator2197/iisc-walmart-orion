# data__raw__orion___pulls__D__pc_lists__backfill_extra__example_pcs.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__backfill_extra__example_pcs.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 1.0 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists/backfill_extra` (stem `example_pcs`)
- **Rows:** 31,243  | **Columns:** 2
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per `pc_key` (distinct = rows = 31,243, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 31,243 | 31,243 | 0 | yes |
| host | 31,243 | 31,243 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 31,243 |  | <id: 31,243 distinct> |
| `host` | VARCHAR | 0.00% | 31,243 |  | <id: 31,243 distinct> |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__example_pcs.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
