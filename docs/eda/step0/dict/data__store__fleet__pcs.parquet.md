# data__store__fleet__pcs.parquet

- **Source id:** `data__store__fleet__pcs.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 1 (total 17.9 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet` (stem `pcs`)
- **Rows (full data):** 439,223  | **Columns:** 17
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.8 s)

## What one row is

one row per `pc_key` (distinct = rows = 439,223, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 439,223 | 439,223 | 0 | yes |
| host | 439,223 | 439,223 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | str | 2025-09-08 00:00:00 | 2026-10-23 00:00:00 | 439,223 | 0 | 59 | 59 | 75 / 516 / 344,943 | none |
| `last_day` | str | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 439,223 | 0 | 39 | 39 | 166 / 2,195 / 333,997 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__pcs.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 439,223 |  | <id: 439,223 distinct> |
| `host` | VARCHAR | 0.00% | 439,223 |  | <id: 439,223 distinct> |
| `case_variants` | BIGINT | 0.00% | 2 | 1 .. 2 | 1 ; 2 |
| `ambiguous` | BOOLEAN | 0.00% | 2 |  | true=9 ; false=439,214 |
| `serials` | VARCHAR[] | 0.00% | 379,724 |  | <id: 379,724 distinct> |
| `first_day` | VARCHAR | 0.00% | 409 |  | 2026-07-27 ; 2026-08-03 ; 2025-09-08 ; 2026-02-03 ; 2026-08-10 |
| `last_day` | VARCHAR | 0.00% | 265 |  | 2026-10-21 ; 2026-07-23 ; 2026-04-04 ; 2026-09-11 ; 2026-06-11 |
| `is_virtual` | VARCHAR | 0.22% | 24 |  | No (407,829) ; Yes (29,749) ; TSE-Error: Sensor evaluation timed out (348) ; TSE-Error: Failed to send to sensor c... (94) ; [no results] (80) |
| `model` | VARCHAR | 12.22% | 585 |  | <string, 585 distinct; length 0/13/89> |
| `manufacturer` | VARCHAR | 12.21% | 27 |  | Dell Inc. (216,387) ; HP (67,122) ; Apple (41,048) ; LENOVO (29,869) ; VMware, Inc. (19,565) |
| `chassis_type` | VARCHAR | 0.22% | 108 |  | Desktop ; Mac17,8 ; Notebook ; Mac15,7 ; Virtual |
| `operating_system` | VARCHAR | 0.21% | 32 |  | Windows 11 Enterprise ; macOS ; Windows 10 Enterprise ; Windows 11 企业版 ; Windows 11 Enterprise multi-session |
| `names_for_short_host` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `exclusion` | VARCHAR | 0.00% | 11 |  | in (313,613) ; retired (45,120) ; Mac (41,062) ; virtual machine (29,747) ; Mac (retired) (6,530) |
| `in_population` | BOOLEAN | 0.00% | 2 |  | true=358,733 ; false=80,490 |
| `country` | VARCHAR | 85.31% | 15 |  | Not Available in Tanium (41,074) ; US (20,723) ; IN (2,087) ; CL (270) ; [no results] (95) |
| `device_role_type` | VARCHAR | 12.20% | 11 |  | Standard (231,566) ; Kiosk (94,513) ; Not Available in Tanium (41,064) ; Empty string found (14,619) ; Vendor (2,077) |

Full table: `dict/data__store__fleet__pcs.parquet.columns.csv`.

## Anything odd

- `is_virtual`: 0.0% blank strings (not null)
- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `names_for_short_host`: constant column (one distinct value, 0.0% null)

## Schema variation between files

All files have the same column names and types.
