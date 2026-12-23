# data__raw__orion___pulls__D__fleet_details__fleet_details.csv_gz

- **Source id:** `data__raw__orion___pulls__D__fleet_details__fleet_details.csv_gz`  | **zone:** raw_orion  | **format:** csv (.csv.gz)
- **Files:** 1 (total 2.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/_pulls/<D>/fleet_details` (stem `fleet_details`)
- **Rows:** 385,644  | **Columns:** 9
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.7 s)

## What one row is

one row per `host` (distinct = rows = 385,644, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 385,644 | 385,644 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 385,644 | 0 | 13 | 13 | 1,275 / 3,685 / 344,925 | none |
| `last_day` | date | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 385,644 | 0 | 13 | 13 | 3,067 / 4,143 / 332,996 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__fleet_details__fleet_details.csv_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 385,644 |  | <id: 385,644 distinct> |
| `country` | VARCHAR | 83.27% | 15 |  | Not Available in Tanium (41,074) ; US (20,723) ; IN (2,087) ; CL (270) ; [no results] (95) |
| `device_role_type` | VARCHAR | 0.00% | 11 |  | Standard (231,566) ; Kiosk (94,513) ; Not Available in Tanium (41,064) ; Empty string found (14,619) ; Vendor (2,077) |
| `manufacturer` | VARCHAR | 0.00% | 44 |  | LENOVO ; Dell Inc. ; VMware, Inc. ; HP ; Microsoft Corporation |
| `model` | VARCHAR | 0.01% | 609 |  | <string, 609 distinct; length 1/13/147> |
| `chassis_type` | VARCHAR | 0.00% | 110 |  | Notebook ; Desktop ; Convertible ; Virtual ; MacBookPro18,1 |
| `operating_system` | VARCHAR | 0.00% | 23 |  | Windows 11 Enterprise (301,754) ; macOS (40,720) ; Windows 10 Enterprise (29,036) ; Windows 11 企业版 (9,220) ; Windows 11 Enterprise multi-session (2,682) |
| `first_day` | DATE | 0.00% | 87 | 2026-07-27 .. 2026-10-21 | 2026-07-27 00:00:00 ; 2026-10-06 00:00:00 ; 2026-09-30 00:00:00 ; 2026-09-10 00:00:00 ; 2026-09-16 00:00:00 |
| `last_day` | DATE | 0.00% | 87 | 2026-07-27 .. 2026-10-21 | 2026-10-21 00:00:00 ; 2026-10-18 00:00:00 ; 2026-10-17 00:00:00 ; 2026-09-26 00:00:00 ; 2026-09-19 00:00:00 |

Full table: `dict/data__raw__orion___pulls__D__fleet_details__fleet_details.csv_gz.columns.csv`.

## Anything odd

- `model`: 0.0% blank strings (not null)
