# data__incoming__fleet_names__drivers_snapshots.parquet

- **Source id:** `data__incoming__fleet_names__drivers_snapshots.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 451.5 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `drivers_snapshots`)
- **Rows:** 30,907,876  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 8.4 s)

## What one row is

one row per host + snap_date (day) + name (all 30,907,876 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 30,907,876 | 327,336 | 30,580,540 | no |
| host + snap_date (day) | 30,907,876 | 896,737 | 30,011,139 | no |
| name | 30,907,876 | 1,394 | 30,906,482 | no |
| name + snap_date (day) | 30,907,876 | 4,147 | 30,903,729 | no |
| version | 30,907,876 | 2,315 | 30,905,561 | no |
| version + snap_date (day) | 30,907,876 | 6,803 | 30,901,073 | no |
| host + snap_date (day) + name | 30,907,876 | 30,907,876 | 0 | yes |
| host + snap_date (day) + version | 30,907,876 | 21,362,306 | 9,545,570 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + snap_date (day): 799,724 keys appear more than once, 30,011,139 surplus rows; 0 of those keys have identical copies (same values), 799,724 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `snap_date` (primary) | str | 2026-07-27 00:00:00 | 2026-09-21 00:00:00 | 30,907,876 | 0 | 9 | 3 | 10,225,342 / 10,315,793 / 10,366,741 | 2026-W32, 2026-W33, 2026-W34, 2026-W36, 2026-W37, 2026-W38 |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__drivers_snapshots.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 327,336 |  | <id: 327,336 distinct> |
| `snap_date` | VARCHAR | 0.00% | 3 |  | 2026-08-24 (10,366,741) ; 2026-09-21 (10,315,793) ; 2026-07-27 (10,225,342) |
| `name` | VARCHAR | 0.00% | 1,394 |  | <id: 1,394 distinct> |
| `version` | VARCHAR | 0.28% | 2,315 |  | <id: 2,315 distinct> |

Full table: `dict/data__incoming__fleet_names__drivers_snapshots.parquet.columns.csv`.

## Anything odd

- `version`: 0.3% blank strings (not null)
- date column `snap_date`: 6 ISO weeks between first and last have no rows

## Schema variation between files

All files have the same column names and types.
