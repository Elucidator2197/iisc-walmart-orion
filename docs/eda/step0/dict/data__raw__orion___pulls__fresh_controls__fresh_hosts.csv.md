# data__raw__orion___pulls__fresh_controls__fresh_hosts.csv

- **Source id:** `data__raw__orion___pulls__fresh_controls__fresh_hosts.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.2 MB on disk); first/last modified 2026-10-12 / 2026-10-12
- **Location:** `data/raw/orion/_pulls/fresh_controls` (stem `fresh_hosts`)
- **Rows:** 10,000  | **Columns:** 1
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per `host` (distinct = rows = 10,000, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 10,000 | 10,000 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 10,000 |  | <id: 10,000 distinct> |

Full table: `dict/data__raw__orion___pulls__fresh_controls__fresh_hosts.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
