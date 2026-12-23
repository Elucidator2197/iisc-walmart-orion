# data__store__fleet__profile_history.parquet

- **Source id:** `data__store__fleet__profile_history.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 1 (total 6.6 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet` (stem `profile_history`)
- **Rows:** 402,226  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.1 s)

## What one row is

no tested key is unique. Closest: host + day (day) + model -> 402,226 rows, 402,192 distinct, 34 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 402,226 | 385,645 | 16,581 | no |
| host + day (day) | 402,226 | 400,915 | 1,311 | no |
| host + day (day) + chassis_type | 402,226 | 402,022 | 204 | no |
| host + day (day) + operating_system | 402,226 | 401,408 | 818 | no |
| host + day (day) + manufacturer | 402,226 | 401,735 | 491 | no |
| host + day (day) + model | 402,226 | 402,192 | 34 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + day (day): 1,243 keys appear more than once, 1,311 surplus rows; 0 of those keys have identical copies (same values), 1,243 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 402,226 | 0 | 13 | 13 | 1,552 / 4,680 / 348,842 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__profile_history.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `model` | VARCHAR | 0.04% | 631 |  | <string, 631 distinct; length 0/14/173> |
| `manufacturer` | VARCHAR | 0.04% | 51 |  | Dell Inc. ; Apple ; HP ; VMware, Inc. ; Microsoft Corporation |
| `chassis_type` | VARCHAR | 0.03% | 114 |  | Notebook ; MacBookPro18,1 ; Desktop ; Virtual ; All-in-One |
| `operating_system` | VARCHAR | 0.00% | 42 |  | Windows 11 Enterprise ; macOS ; Windows 10 Enterprise ; Windows 11 Enterprise multi-session ; TSE-Error: Sensor evaluation timed out |
| `day` | TIMESTAMP_NS | 0.00% | 87 | 2026-07-27 00:00:00 .. 2026-10-21 00:00:00 | 2026-07-27 00:00:00 ; 2026-09-30 00:00:00 ; 2026-08-01 00:00:00 ; 2026-08-06 00:00:00 ; 2026-10-06 00:00:00 |
| `host` | VARCHAR | 0.00% | 385,645 |  | <id: 385,645 distinct> |

Full table: `dict/data__store__fleet__profile_history.parquet.columns.csv`.

## Anything odd

- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
