# archive__artifacts.parquet_v3

- **Source id:** `archive__artifacts.parquet_v3`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 0.3 MB on disk); first/last modified 2026-10-12 / 2026-10-12
- **Location:** `_archive/artifacts`
- **Rows:** 26,280  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.4 s)

## What one row is

no tested key is unique. Closest: host -> 26,280 rows, 23,108 distinct, 3,172 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 26,280 | 23,108 | 3,172 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 23,108 |  | <id: 23,108 distinct> |
| `day` | BIGINT | 0.00% | 75 | 20661 .. 20735 | 20661 ; 20666 ; 20722 ; 20663 ; 20669 |
| `model` | VARCHAR | 0.01% | 246 |  | Dell Pro Tower Plus QBT1250 ; HP EliteDesk 800 G3 DM 65W ; Dell Pro Slim Plus QBS1250 ; OptiPlex 3050 ; OptiPlex 3070 |
| `manufacturer` | VARCHAR | 0.03% | 19 |  | Dell Inc. (12,079) ; Apple (6,098) ; LENOVO (3,934) ; HP (2,560) ; Microsoft Corporation (743) |
| `chassis_type` | VARCHAR | 0.02% | 59 |  | Desktop ; Mini PC ; Notebook ; Mini Tower ; TSE-Error: Error |
| `operating_system` | VARCHAR | 0.00% | 21 |  | Windows 11 Enterprise (17,683) ; macOS (6,072) ; Windows 10 Enterprise (1,647) ; TSE-Error: Sensor evaluation timed out (367) ; Windows 11 企业版 (219) |

Full table: `dict/archive__artifacts.parquet_v3.columns.csv`.

## Anything odd

- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
