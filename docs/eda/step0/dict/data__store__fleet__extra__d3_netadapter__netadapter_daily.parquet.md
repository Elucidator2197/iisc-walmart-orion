# data__store__fleet__extra__d3_netadapter__netadapter_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_netadapter__netadapter_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 332.4 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_netadapter__netadapter_daily`
- **Rows:** 88,643,667  | **Columns:** 23
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 22.8 s)

## What one row is

one row per pc_key + date (day) (all 88,643,667 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 88,643,667 | 449,093 | 88,194,574 | no |
| pc_key + date (day) | 88,643,667 | 88,643,667 | 0 | yes |
| pc_key + day (day) | 88,643,667 | 88,643,667 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,643,667 | 0 | 39 | 39 | 331,150 / 2,336,484 / 2,385,562 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,643,667 | 0 | 39 | 39 | 331,150 / 2,336,484 / 2,385,562 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_netadapter__netadapter_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 88,643,667 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,093 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 449,093 |  | <id: 449,093 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-10-17 00:00:00 ; 2026-07-03 00:00:00 ; 2026-08-07 00:00:00 ; 2026-10-01 00:00:00 ; 2026-09-07 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-10-17 00:00:00 ; 2026-07-03 00:00:00 ; 2026-08-07 00:00:00 ; 2026-10-01 00:00:00 ; 2026-09-07 00:00:00 |
| `adapters` | BIGINT | 0.00% | 354 | 1 .. 558 | 4 ; 5 ; 1 ; 3 ; 2 |
| `man_microsoft` | BIGINT | 0.00% | 20 | 0 .. 21 | 3 ; 0 ; 2 ; 5 ; 4 |
| `man_intel` | BIGINT | 0.00% | 9 | 0 .. 14 | 0 ; 1 ; 2 ; 3 ; 4 |
| `man_realtek` | BIGINT | 0.00% | 8 | 0 .. 7 | 1 ; 0 ; 2 ; 3 |
| `man_cisco` | BIGINT | 0.00% | 8 | 0 .. 19 | 0 ; 1 |
| `man_broadcom` | BIGINT | 0.00% | 7 | 0 .. 6 | 0 ; 1 ; 2 |
| `man_vmware` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_mellanox` | BIGINT | 0.00% | 12 | 0 .. 11 | 0 ; 1 ; 2 ; 5 ; 3 |
| `man_asix` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 1 |
| `man_nutanix` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `man_fortinet` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 3 ; 1 ; 2 |
| `man_displaylink` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 1 |
| `man_mediatek` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_qualcomm` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 |
| `man_wwan` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_dell` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_hp` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `man_marvell` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_other` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_missing` | BIGINT | 0.00% | 355 | 0 .. 558 | 0 ; 1 ; 3 ; 2 ; 4 |

Full table: `dict/data__store__fleet__extra__d3_netadapter__netadapter_daily.parquet.columns.csv`.

## Anything odd

- `date` and `day` are identical in every row
- `man_nutanix` and `man_qualcomm` are identical in the sample but differ in 20,887 rows
- `man_nutanix` and `man_hp` are identical in the sample but differ in 1,533 rows

## Schema variation between files

All files have the same column names and types.
