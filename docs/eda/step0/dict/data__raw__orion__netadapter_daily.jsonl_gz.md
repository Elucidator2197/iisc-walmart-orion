# data__raw__orion__netadapter_daily.jsonl_gz

- **Source id:** `data__raw__orion__netadapter_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 709.1 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/netadapter_daily`
- **Rows (full data):** 88,643,667  | **Columns:** 24
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,435,880 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 49.5 s)

## What one row is

one row per computer_name + day (day) (all 4,435,880 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,435,880 | 22,446 | 4,413,434 | no |
| computer_name + day (day) | 4,435,880 | 4,435,880 | 0 | yes |
| host | 4,435,880 | 22,446 | 4,413,434 | no |
| host + day (day) | 4,435,880 | 4,435,880 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,643,667 | None | 39 | 39 | 331,150 / 2,336,484 / 2,385,562 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__netadapter_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_netadapter | 88,643,667 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,093 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `host` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-05-08 00:00:00 ; 2026-07-28 00:00:00 ; 2026-05-25 00:00:00 ; 2026-04-05 00:00:00 ; 2026-07-24 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 28,439 |  | <id: 28,439 distinct> |
| `adapters` | BIGINT | 0.00% | 26 | 1 .. 26 | 1 ; 4 ; 6 ; 2 ; 5 |
| `man_microsoft` | BIGINT | 0.00% | 18 | 0 .. 17 | 0 ; 3 ; 4 ; 1 ; 2 |
| `man_intel` | BIGINT | 0.00% | 6 | 0 .. 5 | 0 ; 1 ; 2 ; 3 ; 4 |
| `man_realtek` | BIGINT | 0.00% | 6 | 0 .. 6 | 0 ; 1 ; 2 ; 3 ; 4 |
| `man_cisco` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_broadcom` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_vmware` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_mellanox` | BIGINT | 0.00% | 12 | 0 .. 11 | 0 ; 1 ; 2 ; 5 ; 3 |
| `man_asix` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 ; 2 |
| `man_nutanix` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `man_fortinet` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 2 ; 1 |
| `man_displaylink` | BIGINT | 0.00% | 3 | 0 .. 2 | 0 ; 1 |
| `man_mediatek` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_qualcomm` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_wwan` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_dell` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_hp` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `man_marvell` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_other` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `man_missing` | BIGINT | 0.00% | 13 | 0 .. 12 | 1 ; 0 ; 2 ; 3 ; 5 |

Full table: `dict/data__raw__orion__netadapter_daily.jsonl_gz.columns.csv`.

## Anything odd

- `man_nutanix`: constant column (one distinct value, 0.0% null)
- `man_hp`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
- `man_nutanix` and `man_hp` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
