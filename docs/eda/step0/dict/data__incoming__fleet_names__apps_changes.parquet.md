# data__incoming__fleet_names__apps_changes.parquet

- **Source id:** `data__incoming__fleet_names__apps_changes.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 204.4 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `apps_changes`)
- **Rows:** 15,446,537  | **Columns:** 3
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.9 s)

## What one row is

one row per host + date (day) (all 15,446,537 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 15,446,537 | 355,726 | 15,090,811 | no |
| host + date (day) | 15,446,537 | 15,446,537 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | str | 2026-07-28 00:00:00 | 2026-10-21 00:00:00 | 15,446,537 | 0 | 13 | 13 | 573,963 / 1,235,790 / 1,381,473 | none |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__apps_changes.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 355,726 |  | <id: 355,726 distinct> |
| `date` | VARCHAR | 0.00% | 86 |  | 2026-10-15 ; 2026-10-01 ; 2026-09-20 ; 2026-08-21 ; 2026-09-07 |
| `changed_names` | VARCHAR | 0.00% | 1,384,946 |  | <text: length min 2 / median 48 / max 16855> |

Full table: `dict/data__incoming__fleet_names__apps_changes.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
