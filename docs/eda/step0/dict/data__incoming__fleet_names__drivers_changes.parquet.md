# data__incoming__fleet_names__drivers_changes.parquet

- **Source id:** `data__incoming__fleet_names__drivers_changes.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 17.0 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `drivers_changes`)
- **Rows:** 1,545,384  | **Columns:** 3
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.4 s)

## What one row is

one row per host + date (day) (all 1,545,384 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 1,545,384 | 238,862 | 1,306,522 | no |
| host + date (day) | 1,545,384 | 1,545,384 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | str | 2026-07-28 00:00:00 | 2026-10-21 00:00:00 | 1,545,384 | 0 | 13 | 13 | 32,133 / 119,416 / 174,143 | none |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__drivers_changes.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 238,862 |  | <id: 238,862 distinct> |
| `date` | VARCHAR | 0.00% | 86 |  | 2026-09-03 ; 2026-09-18 ; 2026-09-28 ; 2026-09-01 ; 2026-10-08 |
| `changed_names` | VARCHAR | 0.00% | 37,168 |  | <text: length min 4 / median 41 / max 3133> |

Full table: `dict/data__incoming__fleet_names__drivers_changes.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
