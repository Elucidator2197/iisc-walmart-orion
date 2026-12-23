# archive__demo__data__monthly_pull__controls.jsonl_v2

- **Source id:** `archive__demo__data__monthly_pull__controls.jsonl_v2`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 3.7 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/controls`
- **Rows:** 8,287  | **Columns:** 15
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.2 s)

## What one row is

one row per computer_name + load_date (day) (all 8,287 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,287 | 150 | 8,137 | no |
| computer_name + load_date (day) | 8,287 | 8,287 | 0 | yes |
| serial_number | 8,287 | 150 | 8,137 | no |
| serial_number + load_date (day) | 8,287 | 8,287 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 8,287 | 0 | 9 | 9 | 562 / 965 / 977 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__controls.jsonl_v2.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-09-06 06:00:00 ; 2026-09-17 06:00:00 ; 2026-09-03 06:00:00 ; 2026-09-04 06:00:00 ; 2026-08-13 06:00:00 |
| `disk_used_percent` | VARCHAR | 0.00% | 51 |  | <string, 51 distinct; length 6/6/6> |
| `disk_free_space_gb` | VARCHAR | 0.00% | 128 |  | <string, 128 distinct; length 5/6/6> |
| `device_uptime_days` | BIGINT | 0.00% | 41 | 0 .. 40 | <id: 41 distinct> |
| `model` | VARCHAR | 0.00% | 6 |  | Precision 3660 (1,635) ; ThinkCentre M70q (1,596) ; Latitude 5440 (1,574) ; OptiPlex 7010 (1,489) ; Surface Laptop 5 (1,174) |
| `manufacturer` | VARCHAR | 0.00% | 4 |  | Dell Inc. (4,698) ; Lenovo (1,596) ; Microsoft Corporation (1,174) ; HP (819) |
| `chassis_type` | VARCHAR | 0.00% | 3 |  | Desktop (4,438) ; Laptop (3,288) ; Virtual (561) |
| `operating_system` | VARCHAR | 0.00% | 2 |  | Microsoft Windows 11 Enterprise (6,071) ; Microsoft Windows 10 Enterprise (2,216) |
| `os_version` | VARCHAR | 0.00% | 2 |  | 10.0.22631 (6,071) ; 10.0.19045 (2,216) |
| `is_virtual` | VARCHAR | 0.00% | 2 |  | No (7,726) ; Yes (561) |
| `country` | VARCHAR | 0.00% | 1 |  | Demo (8,287) |
| `serial_number` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `ram_gb` | VARCHAR | 0.00% | 1 |  | 16 GB (8,287) |
| `reboot_required` | VARCHAR | 0.00% | 1 |  | No (8,287) |

Full table: `dict/archive__demo__data__monthly_pull__controls.jsonl_v2.columns.csv`.

## Anything odd

- `country`: constant column (one distinct value, 0.0% null)
- `ram_gb`: constant column (one distinct value, 0.0% null)
- `reboot_required`: constant column (one distinct value, 0.0% null)
