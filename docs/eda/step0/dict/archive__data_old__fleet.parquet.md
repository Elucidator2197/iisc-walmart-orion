# archive__data_old__fleet.parquet

- **Source id:** `archive__data_old__fleet.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 6.4 MB on disk); first/last modified 2026-10-23 / 2026-10-23
- **Location:** `_archive/data_old/fleet`
- **Rows:** 388,628  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.0 s)

## What one row is

no tested key is unique. Closest: host + day (day) + model -> 388,628 rows, 388,594 distinct, 34 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 388,628 | 373,885 | 14,743 | no |
| host + day (day) | 388,628 | 387,319 | 1,309 | no |
| host + day (day) + chassis_type | 388,628 | 388,425 | 203 | no |
| host + day (day) + operating_system | 388,628 | 387,811 | 817 | no |
| host + day (day) + manufacturer | 388,628 | 388,137 | 491 | no |
| host + day (day) + model | 388,628 | 388,594 | 34 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + day (day): 1,241 keys appear more than once, 1,309 surplus rows; 0 of those keys have identical copies (same values), 1,241 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-07-27 00:00:00 | 2026-09-27 00:00:00 | 388,628 | 0 | 9 | 9 | 4,263 / 4,933 / 348,842 | none |

Rows per ISO week for every date column: `dict/archive__data_old__fleet.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `model` | VARCHAR | 0.02% | 607 |  | <string, 607 distinct; length 0/13/173> |
| `manufacturer` | VARCHAR | 0.02% | 44 |  | Apple ; Dell Inc. ; HP ; LENOVO ; Microsoft Corporation |
| `chassis_type` | VARCHAR | 0.01% | 106 |  | Mac15,7 ; Desktop ; Notebook ; All-in-One ; Mac14,10 |
| `operating_system` | VARCHAR | 0.00% | 40 |  | macOS ; Windows 11 Enterprise ; Windows 10 Enterprise ; Windows 11 Enterprise multi-session ; TSE-Error: Sensor evaluation timed out |
| `day` | TIMESTAMP_NS | 0.00% | 63 | 2026-07-27 00:00:00 .. 2026-09-27 00:00:00 | 2026-09-07 00:00:00 ; 2026-07-27 00:00:00 ; 2026-08-08 00:00:00 ; 2026-09-10 00:00:00 ; 2026-07-28 00:00:00 |
| `host` | VARCHAR | 0.00% | 373,885 |  | <id: 373,885 distinct> |

Full table: `dict/archive__data_old__fleet.parquet.columns.csv`.

## Anything odd

- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
