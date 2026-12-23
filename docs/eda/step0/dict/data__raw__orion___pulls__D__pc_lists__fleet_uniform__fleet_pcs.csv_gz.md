# data__raw__orion___pulls__D__pc_lists__fleet_uniform__fleet_pcs.csv_gz

- **Source id:** `data__raw__orion___pulls__D__pc_lists__fleet_uniform__fleet_pcs.csv_gz`  | **zone:** raw_orion  | **format:** csv (.csv.gz)
- **Files:** 1 (total 4.1 MB on disk); first/last modified 2026-10-23 / 2026-10-23
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists/fleet_uniform` (stem `fleet_pcs`)
- **Rows:** 385,652  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.6 s)

## What one row is

one row per `host` (distinct = rows = 385,652, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 385,651 | 385,651 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 385,651 |  | <id: 385,651 distinct> |
| `chassis_type` | VARCHAR | 0.01% | 110 |  | Mac16,7 ; Notebook ; Mac16,12 ; Mac15,13 ; Desktop |
| `role` | VARCHAR | 0.00% | 11 |  | Standard (231,567) ; Kiosk (94,513) ; Not Available in Tanium (41,064) ; Empty string found (14,619) ; Vendor (2,077) |
| `is_virtual` | VARCHAR | 0.01% | 28 |  | No (353,214) ; Yes (29,752) ; TSE-Error: Sensor evaluation timed out (1,353) ; TSE-Error: Failed to send to sensor c... (524) ; [no results] (340) |
| `dd_days` | DOUBLE | 0.00% | 87 | 1 .. 87 | 87 ; 13 ; 2 ; 85 ; 70 |
| `pf_days` | DOUBLE | 0.00% | 87 | 1 .. 87 | 87 ; 13 ; 2 ; 85 ; 70 |
| `bucket` | BIGINT | 0.00% | 1,000 | 0 .. 999 | 490 ; 662 ; 271 ; 242 ; 649 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__fleet_uniform__fleet_pcs.csv_gz.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
