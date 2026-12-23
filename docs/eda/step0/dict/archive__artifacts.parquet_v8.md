# archive__artifacts.parquet_v8

- **Source id:** `archive__artifacts.parquet_v8`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 0.8 MB on disk); first/last modified 2026-10-10 / 2026-10-10
- **Location:** `_archive/artifacts`
- **Rows:** 23,108  | **Columns:** 16
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.7 s)

## What one row is

one row per `host` (distinct = rows = 23,108, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 23,108 | 23,108 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_seen` (primary) | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 23,108 | 0 | 11 | 11 | 82 / 290 / 20,668 | none |
| `last_detail_date` | str | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 23,108 | 0 | 11 | 11 | 109 / 171 / 21,229 | none |
| `last_seen` | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 23,108 | 0 | 11 | 11 | 109 / 171 / 21,229 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v8.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 23,108 |  | <id: 23,108 distinct> |
| `pool` | VARCHAR | 0.00% | 2 |  | incident_pull (13,108) ; control_pull (10,000) |
| `model` | VARCHAR | 0.01% | 235 |  | Latitude 7440 ; Azure Virtual Machine ; ThinkPad L14 Gen 5 ; ThinkPad P1 Gen 8 ; Mac17,3 |
| `manufacturer` | VARCHAR | 0.02% | 15 |  | Dell Inc. (11,044) ; Apple (5,554) ; LENOVO (3,057) ; HP (2,076) ; Microsoft Corporation (709) |
| `chassis_type` | VARCHAR | 0.01% | 55 |  | Notebook ; Virtual ; Mac17,3 ; Mac15,7 ; Desktop |
| `operating_system` | VARCHAR | 0.00% | 18 |  | Windows 11 Enterprise (15,933) ; macOS (5,550) ; Windows 10 Enterprise (1,258) ; Windows 11 企业版 (203) ; Windows 11 Enterprise multi-session (89) |
| `os_version` | VARCHAR | 0.21% | 35 |  | 10.0 ; 26.7.1 ; 15.7.2 ; 27.0 ; 26.6.2 |
| `is_virtual` | VARCHAR | 0.02% | 7 |  | No (21,764) ; Yes (1,332) ;  (4) ; TSE-Error: Error (3) ; [no results] (3) |
| `country` | VARCHAR | 61.78% | 10 |  |  (14,277) ; Not Available in Tanium (5,554) ; US (2,887) ; IN (357) ; PR (13) |
| `serial_number` | VARCHAR | 0.00% | 22,743 |  | <id: 22,743 distinct> |
| `ram_gb` | DOUBLE | 0.03% | 17 | 4 .. 128 | 32 ; 16 ; 24 ; 36 ; 8 |
| `reboot_required` | VARCHAR | 0.20% | 31 |  | <text: length min 0 / median 133 / max 262> |
| `last_detail_date` | VARCHAR | 0.00% | 75 |  | 2026-10-09 ; 2026-10-03 ; 2026-10-07 ; 2026-10-01 ; 2026-09-30 |
| `first_seen` | TIMESTAMP_NS | 0.00% | 74 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-07-27 00:00:00 ; 2026-08-25 00:00:00 ; 2026-07-28 00:00:00 ; 2026-08-26 00:00:00 ; 2026-09-28 00:00:00 |
| `last_seen` | TIMESTAMP_NS | 0.00% | 75 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-10-09 00:00:00 ; 2026-10-03 00:00:00 ; 2026-10-07 00:00:00 ; 2026-10-01 00:00:00 ; 2026-09-30 00:00:00 |
| `days_reported` | BIGINT | 0.00% | 75 | 1 .. 75 | 75 ; 46 ; 45 ; 12 ; 17 |

Full table: `dict/archive__artifacts.parquet_v8.columns.csv`.

## Anything odd

- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `os_version`: 0.2% blank strings (not null)
- `is_virtual`: 0.0% blank strings (not null)
- `country`: 61.8% blank strings (not null)
- `serial_number`: 0.0% blank strings (not null)
- `reboot_required`: 0.2% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
