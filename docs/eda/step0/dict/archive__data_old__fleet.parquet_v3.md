# archive__data_old__fleet.parquet_v3

- **Source id:** `archive__data_old__fleet.parquet_v3`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 16.9 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `_archive/data_old/fleet`
- **Rows (full data):** 420,305  | **Columns:** 17
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.6 s)

## What one row is

one row per `pc_key` (distinct = rows = 420,305, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 420,305 | 420,305 | 0 | yes |
| host | 420,305 | 420,305 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | str | 2026-02-01 00:00:00 | 2026-09-27 00:00:00 | 420,305 | 0 | 35 | 35 | 76 / 728 / 344,925 | none |
| `last_day` | str | 2026-02-01 00:00:00 | 2026-09-27 00:00:00 | 420,305 | 0 | 35 | 35 | 150 / 1,834 / 336,363 | none |

Rows per ISO week for every date column: `dict/archive__data_old__fleet.parquet_v3.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 420,305 |  | <id: 420,305 distinct> |
| `host` | VARCHAR | 0.00% | 420,305 |  | <id: 420,305 distinct> |
| `case_variants` | BIGINT | 0.00% | 2 | 1 .. 2 | 1 ; 2 |
| `ambiguous` | BOOLEAN | 0.00% | 2 |  | true=10 ; false=420,295 |
| `serials` | VARCHAR[] | 0.00% | 369,807 |  | <id: 369,807 distinct> |
| `first_day` | VARCHAR | 0.00% | 237 |  | 2026-07-27 ; 2026-09-09 ; 2026-02-01 ; 2026-08-18 ; 2026-08-05 |
| `last_day` | VARCHAR | 0.00% | 239 |  | 2026-09-27 ; 2026-03-06 ; 2026-08-30 ; 2026-08-31 ; 2026-09-12 |
| `is_virtual` | VARCHAR | 11.05% | 11 |  | No (344,329) ;  (46,463) ; Yes (29,380) ; TSE-Error: Sensor evaluation timed out (55) ; [no results] (41) |
| `model` | VARCHAR | 10.74% | 583 |  | <string, 583 distinct; length 0/13/135> |
| `manufacturer` | VARCHAR | 10.74% | 28 |  | Dell Inc. (210,491) ; HP (65,496) ;  (45,130) ; Apple (39,983) ; LENOVO (28,457) |
| `chassis_type` | VARCHAR | 0.01% | 88 |  | Virtual ; Desktop ; Mac15,7 ; Notebook ; Mac14,10 |
| `operating_system` | VARCHAR | 11.04% | 26 |  | Windows 11 Enterprise (291,973) ;  (46,421) ; macOS (39,914) ; Windows 10 Enterprise (29,004) ; Windows 11 企业版 (8,594) |
| `names_for_short_host` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `exclusion` | VARCHAR | 0.00% | 7 |  | in (303,299) ; retired (46,421) ; Mac (39,996) ; virtual machine (29,380) ; chassis type not among store PCs (1,086) |
| `in_population` | BOOLEAN | 0.00% | 2 |  | true=349,720 ; false=70,585 |
| `country` | VARCHAR | 94.81% | 14 |  |  (353,382) ; US (19,398) ; IN (1,901) ; CL (263) ; MX (69) |
| `device_role_type` | VARCHAR | 24.04% | 8 |  | Standard (225,465) ; Kiosk (91,538) ;  (55,926) ; Vendor (2,077) ; Kiosk1809 (139) |

Full table: `dict/archive__data_old__fleet.parquet_v3.columns.csv`.

## Anything odd

- `is_virtual`: 11.1% blank strings (not null)
- `model`: 10.7% blank strings (not null)
- `manufacturer`: 10.7% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `operating_system`: 11.0% blank strings (not null)
- `names_for_short_host`: constant column (one distinct value, 0.0% null)
- `country`: 84.1% blank strings (not null)
- `device_role_type`: 13.3% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
