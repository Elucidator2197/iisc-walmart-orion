# archive__demo__data__monthly_pull__orion_week_demo.jsonl_v2

- **Source id:** `archive__demo__data__monthly_pull__orion_week_demo.jsonl_v2`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 3.7 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/orion_week_demo`
- **Rows:** 8,306  | **Columns:** 15
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.4 s)

## What one row is

one row per computer_name + load_date (day) (all 8,306 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,306 | 150 | 8,156 | no |
| computer_name + load_date (day) | 8,306 | 8,306 | 0 | yes |
| serial_number | 8,306 | 150 | 8,156 | no |
| serial_number + load_date (day) | 8,306 | 8,306 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 8,306 | 0 | 9 | 9 | 553 / 965 / 988 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v2.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-08-28 06:00:00 ; 2026-08-26 06:00:00 ; 2026-08-14 06:00:00 ; 2026-08-06 06:00:00 ; 2026-08-20 06:00:00 |
| `disk_used_percent` | VARCHAR | 0.00% | 55 |  | <string, 55 distinct; length 6/6/6> |
| `disk_free_space_gb` | VARCHAR | 0.00% | 132 |  | <string, 132 distinct; length 5/6/6> |
| `device_uptime_days` | BIGINT | 0.00% | 48 | 0 .. 47 | <id: 48 distinct> |
| `model` | VARCHAR | 0.00% | 6 |  | ThinkCentre M70q (1,819) ; Surface Laptop 5 (1,544) ; EliteBook 840 G9 (1,397) ; Latitude 5440 (1,282) ; OptiPlex 7010 (1,219) |
| `manufacturer` | VARCHAR | 0.00% | 4 |  | Dell Inc. (3,546) ; Lenovo (1,819) ; Microsoft Corporation (1,544) ; HP (1,397) |
| `chassis_type` | VARCHAR | 0.00% | 2 |  | Laptop (4,223) ; Desktop (4,083) |
| `operating_system` | VARCHAR | 0.00% | 2 |  | Microsoft Windows 11 Enterprise (5,933) ; Microsoft Windows 10 Enterprise (2,373) |
| `os_version` | VARCHAR | 0.00% | 2 |  | 10.0.22631 (5,933) ; 10.0.19045 (2,373) |
| `is_virtual` | VARCHAR | 0.00% | 1 |  | No (8,306) |
| `country` | VARCHAR | 0.00% | 1 |  | Demo (8,306) |
| `serial_number` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `ram_gb` | VARCHAR | 0.00% | 1 |  | 16 GB (8,306) |
| `reboot_required` | VARCHAR | 0.00% | 1 |  | No (8,306) |

Full table: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v2.columns.csv`.

## Anything odd

- `is_virtual`: constant column (one distinct value, 0.0% null)
- `country`: constant column (one distinct value, 0.0% null)
- `ram_gb`: constant column (one distinct value, 0.0% null)
- `reboot_required`: constant column (one distinct value, 0.0% null)
- `is_virtual` and `reboot_required` are identical in every row
