# archive__data_old__fleet.parquet_v2

- **Source id:** `archive__data_old__fleet.parquet_v2`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 13.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `_archive/data_old/fleet`
- **Rows:** 2,109,523  | **Columns:** 3
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.1 s)

## What one row is

no tested key is unique. Closest: number -> 2,109,523 rows, 2,109,256 distinct, 267 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key_fleet | 352,069 | 87,424 | 264,645 | no |
| number | 2,109,523 | 2,109,256 | 267 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 2,109,256 |  | <id: 2,109,256 distinct> |
| `pc_key_fleet` | VARCHAR | 83.31% | 87,424 |  | <id: 87,424 distinct> |
| `link_fleet` | VARCHAR | 0.00% | 8 |  | none (1,756,631) ; caller (273,183) ; full name (30,502) ; serial (24,048) ; text name (21,312) |

Full table: `dict/archive__data_old__fleet.parquet_v2.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
