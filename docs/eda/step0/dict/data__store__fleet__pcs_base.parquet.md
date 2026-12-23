# data__store__fleet__pcs_base.parquet

- **Source id:** `data__store__fleet__pcs_base.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 1 (total 16.1 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet` (stem `pcs_base`)
- **Rows (full data):** 385,644  | **Columns:** 15
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.5 s)

## What one row is

one row per `pc_key` (distinct = rows = 385,644, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 385,644 | 385,644 | 0 | yes |
| host | 385,644 | 385,644 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | str | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 385,644 | 0 | 13 | 13 | 1,275 / 3,685 / 344,925 | none |
| `last_day` | str | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 385,644 | 0 | 13 | 13 | 3,067 / 4,143 / 332,996 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__pcs_base.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 385,644 |  | <id: 385,644 distinct> |
| `host` | VARCHAR | 0.00% | 385,644 |  | <id: 385,644 distinct> |
| `case_variants` | BIGINT | 0.00% | 2 | 1 .. 2 | 1 ; 2 |
| `ambiguous` | BOOLEAN | 0.00% | 2 |  | true=9 ; false=385,635 |
| `serials` | VARCHAR[] | 0.00% | 379,724 |  | <id: 379,724 distinct> |
| `first_day` | VARCHAR | 0.00% | 87 |  | 2026-07-27 ; 2026-08-13 ; 2026-10-20 ; 2026-07-28 ; 2026-10-06 |
| `last_day` | VARCHAR | 0.00% | 87 |  | 2026-10-21 ; 2026-10-07 ; 2026-09-26 ; 2026-09-11 ; 2026-08-30 |
| `is_virtual` | VARCHAR | 0.02% | 15 |  | No (355,666) ; Yes (29,747) ;  (64) ; TSE-Error: Sensor evaluation timed out (60) ; [no results] (33) |
| `model` | VARCHAR | 0.02% | 585 |  | <string, 585 distinct; length 0/13/89> |
| `manufacturer` | VARCHAR | 0.02% | 27 |  | Dell Inc. (216,387) ; HP (67,122) ; Apple (41,048) ; LENOVO (29,869) ; VMware, Inc. (19,565) |
| `chassis_type` | VARCHAR | 0.02% | 88 |  | Desktop ; Notebook ; Convertible ; Mini PC ; All-in-One |
| `operating_system` | VARCHAR | 0.00% | 27 |  | Windows 11 Enterprise (302,124) ; macOS (41,019) ; Windows 10 Enterprise (29,077) ; Windows 11 企业版 (8,928) ; Windows 11 Enterprise multi-session (2,678) |
| `names_for_short_host` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `exclusion` | VARCHAR | 0.00% | 6 |  | in (313,613) ; Mac (41,062) ; virtual machine (29,747) ; chassis type not among store PCs (1,067) ; not Windows (146) |
| `in_population` | BOOLEAN | 0.00% | 2 |  | true=313,613 ; false=72,031 |

Full table: `dict/data__store__fleet__pcs_base.parquet.columns.csv`.

## Anything odd

- `is_virtual`: 0.0% blank strings (not null)
- `model`: 0.0% blank strings (not null)
- `manufacturer`: 0.0% blank strings (not null)
- `chassis_type`: 0.0% blank strings (not null)
- `names_for_short_host`: constant column (one distinct value, 0.0% null)

## Schema variation between files

All files have the same column names and types.
