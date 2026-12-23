# data__incoming__fleet_names__apps_snapshots.parquet

- **Source id:** `data__incoming__fleet_names__apps_snapshots.parquet`  | **zone:** incoming  | **format:** parquet (.parquet)
- **Files:** 1 (total 2,332.3 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/fleet_names` (stem `apps_snapshots`)
- **Rows (full data):** 146,612,119  | **Columns:** 4
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 7,356,825 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 19.6 s)

## What one row is

one row per host + snap_date (day) + name (all 7,356,825 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 7,356,825 | 18,047 | 7,338,778 | no |
| host + snap_date (day) | 7,356,825 | 52,123 | 7,304,702 | no |
| name | 7,356,825 | 4,808 | 7,352,017 | no |
| name + snap_date (day) | 7,356,825 | 14,198 | 7,342,627 | no |
| version | 7,356,825 | 8,548 | 7,348,277 | no |
| version + snap_date (day) | 7,356,825 | 22,955 | 7,333,870 | no |
| host + snap_date (day) + name | 7,356,825 | 7,356,825 | 0 | yes |
| host + snap_date (day) + version | 7,356,825 | 5,321,264 | 2,035,561 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + snap_date (day): 52,123 keys appear more than once, 7,304,702 surplus rows; 0 of those keys have identical copies (same values), 52,123 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `snap_date` | | | | | | | | | error: OutOfMemoryException: Out of Memory Error: failed to offload data block of size 128.0 KiB (2.3 GiB/2.3 GiB used). This limit was set by the 'max_temp_directory_size' setting. By default, this setting utilizes the available disk space on the drive where the 'temp_directory' is located. You can adjust this setting, by using (for example) PRAGMA max_temp_directory_size='10GiB'  Possible solutions: * Reducing the number of |

Rows per ISO week for every date column: `dict/data__incoming__fleet_names__apps_snapshots.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 18,047 |  | <id: 18,047 distinct> |
| `snap_date` | VARCHAR | 0.00% | 3 |  | 2026-09-21 (2,509,358) ; 2026-08-24 (2,454,076) ; 2026-07-27 (2,393,391) |
| `name` | VARCHAR | 0.00% | 4,808 |  | <id: 4,808 distinct> |
| `version` | VARCHAR | 1.54% | 8,548 |  | <id: 8,548 distinct> |

Full table: `dict/data__incoming__fleet_names__apps_snapshots.parquet.columns.csv`.

## Anything odd

- `version`: 1.5% blank strings (not null)
- date column `snap_date`: could not be summarised: OutOfMemoryException: Out of Memory Error: failed to offload data block of size 128.0 KiB (2.3 GiB/2.3 GiB used).
This limit was set by the 'max_temp_directory_size' setting.
By default, this setting utilizes the available disk space on the drive where the 'temp_directory' is located.
You can adjust this setting, by using (for example) PRAGMA max_temp_directory_size='10GiB'

Possible solutions:
* Reducing the number of
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

All files have the same column names and types.
