# data__raw__orion__system_events_daily.jsonl_gz

- **Source id:** `data__raw__orion__system_events_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 31 (total 1,556.6 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/raw/orion/system_events_daily`
- **Rows (full data):** 64,159,579  | **Columns:** 51
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 3,216,189 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 57.7 s)

## What one row is

one row per computer_name + day (day) (all 3,216,189 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 3,216,189 | 19,421 | 3,196,768 | no |
| computer_name + day (day) | 3,216,189 | 3,216,189 | 0 | yes |
| host | 3,216,189 | 19,421 | 3,196,768 | no |
| host + day (day) | 3,216,189 | 3,216,189 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-03-23 00:00:00 | 2026-10-23 00:00:00 | 64,159,579 | None | 31 | 31 | 1,469,651 / 2,085,523 / 2,131,251 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__system_events_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_system_events | 64,159,579 | 31 | 2026-03-23 00:00:00 | 2026-10-23 00:00:00 | 387,954 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,421 |  | <id: 19,421 distinct> |
| `host` | VARCHAR | 0.00% | 19,421 |  | <id: 19,421 distinct> |
| `day` | DATE | 0.00% | 215 | 2026-03-23 .. 2026-10-23 | 2026-03-26 00:00:00 ; 2026-07-10 00:00:00 ; 2026-09-11 00:00:00 ; 2026-10-12 00:00:00 ; 2026-06-11 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 19,410 |  | <id: 19,410 distinct> |
| `serial` | VARCHAR | 0.00% | 18,750 |  | <id: 18,750 distinct> |
| `all_critical` | BIGINT | 0.00% | 36 | 0 .. 203 | 0 ; 1 ; 2 ; 7 ; 4 |
| `all_error` | BIGINT | 0.00% | 9,510 | 0 .. 23728 | 1 ; 0 ; 26 ; 42 ; 7 |
| `all_warning` | BIGINT | 0.00% | 894 | 0 .. 15020 | 0 ; 1 ; 8 ; 2 ; 36 |
| `all_information` | BIGINT | 0.00% | 3,606 | 0 .. 20559 | 9 ; 17 ; 25 ; 13 ; 4 |
| `all_verbose` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `all_other_level` | BIGINT | 0.00% | 112 | 0 .. 186 | 12 ; 13 ; 14 ; 11 ; 9 |
| `system_critical` | BIGINT | 0.00% | 36 | 0 .. 203 | 0 ; 1 ; 2 ; 7 ; 4 |
| `system_error` | BIGINT | 0.00% | 141 | 0 .. 1814 | 1 ; 0 ; 26 ; 42 ; 6 |
| `system_warning` | BIGINT | 0.00% | 894 | 0 .. 15020 | 0 ; 1 ; 8 ; 2 ; 36 |
| `system_information` | BIGINT | 0.00% | 283 | 0 .. 9519 | 3 ; 2 ; 9 ; 13 ; 4 |
| `system_verbose` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `storage_critical` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `storage_error` | BIGINT | 0.00% | 9,502 | 0 .. 23728 | 0 ; 9547 ; 9641 ; 10495 ; 9404 |
| `storage_warning` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `storage_information` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `storage_verbose` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `sys_rows` | BIGINT | 0.00% | 10,148 | 1 .. 23752 | 22 ; 30 ; 38 ; 27 ; 43 |
| `logs` | BIGINT | 0.00% | 5 | 0 .. 4 | 3 ; 2 ; 4 ; 1 |
| `evid_507` | BIGINT | 0.00% | 9,366 | 0 .. 21468 | 0 ; 9547 ; 9641 ; 10495 ; 9404 |
| `evid_1010` | BIGINT | 0.00% | 3,547 | 0 .. 20558 | 6 ; 15 ; 16 ; 0 ; 8 |
| `evid_19` | BIGINT | 0.00% | 176 | 0 .. 6096 | 3 ; 2 ; 9 ; 13 ; 4 |
| `evid_17` | BIGINT | 0.00% | 805 | 0 .. 15014 | 0 ; 1 ; 5 ; 13 ; 7 |
| `evid_20` | BIGINT | 0.00% | 139 | 0 .. 1814 | 1 ; 0 ; 26 ; 42 ; 6 |
| `evid_219` | BIGINT | 0.00% | 321 | 0 .. 7163 | 0 ; 8 ; 9 ; 6 ; 20 |
| `evid_37` | BIGINT | 0.00% | 54 | 0 .. 144 | 0 ; 1 ; 2 ; 36 ; 12 |
| `evid_500` | BIGINT | 0.00% | 499 | 0 .. 11858 | 0 ; 1 ; 35 ; 6 ; 4 |
| `evid_505` | BIGINT | 0.00% | 671 | 0 .. 11870 | 0 ; 3 ; 29 ; 2 ; 20 |
| `evid_502` | BIGINT | 0.00% | 580 | 0 .. 11696 | 0 ; 3 ; 28 ; 9 ; 8 |
| `evid_7026` | BIGINT | 0.00% | 122 | 0 .. 331 | 0 ; 1 ; 3 ; 5 ; 2 |
| `evid_20003` | BIGINT | 0.00% | 191 | 0 .. 9516 | 0 ; 2 ; 1 ; 5 ; 6 |
| `evid_0` | BIGINT | 0.00% | 15 | 0 .. 15 | 0 ; 1 ; 15 |
| `evid_41` | BIGINT | 0.00% | 36 | 0 .. 203 | 0 ; 1 ; 2 ; 7 ; 4 |
| `evid_504` | BIGINT | 0.00% | 3 | 0 .. 3 | 0 |
| `evid_503` | BIGINT | 0.00% | 135 | 0 .. 4247 | 0 ; 5 ; 4 ; 75 ; 1 |
| `evid_13` | BIGINT | 0.00% | 28 | 0 .. 301 | 0 ; 1 ; 2 ; 12 |
| `evid_506` | BIGINT | 0.00% | 105 | 0 .. 4571 | 0 ; 5 ; 4 ; 1 ; 61 |
| `evid_10111` | BIGINT | 0.00% | 19 | 0 .. 19 | 0 ; 1 ; 4 ; 5 ; 2 |
| `evid_501` | BIGINT | 0.00% | 50 | 0 .. 685 | 0 ; 1 ; 17 ; 4 ; 28 |
| `evid_4101` | BIGINT | 0.00% | 19 | 0 .. 2861 | 0 ; 1 ; 103 ; 14 |
| `evid_510` | BIGINT | 0.00% | 27 | 0 .. 1819 | 0 ; 1 ; 2 |
| `evid_10110` | BIGINT | 0.00% | 5 | 0 .. 4 | 0 ; 1 |
| `evid_86` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `evid_18` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `evid_none` | BIGINT | 0.00% | 112 | 0 .. 186 | 12 ; 13 ; 14 ; 11 ; 9 |
| `evid_no_results` | BIGINT | 0.00% | 12 | 0 .. 15 | 0 |
| `evid_other` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |

Full table: `dict/data__raw__orion__system_events_daily.jsonl_gz.columns.csv`.

## Anything odd

- `all_verbose`: constant column (one distinct value, 0.0% null)
- `system_verbose`: constant column (one distinct value, 0.0% null)
- `storage_critical`: constant column (one distinct value, 0.0% null)
- `storage_warning`: constant column (one distinct value, 0.0% null)
- `storage_information`: constant column (one distinct value, 0.0% null)
- `storage_verbose`: constant column (one distinct value, 0.0% null)
- `evid_other`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
- `all_critical` and `system_critical` are identical in every row
- `all_warning` and `system_warning` are identical in every row
- `all_verbose` and `system_verbose` are identical in every row
- `all_verbose` and `storage_critical` are identical in every row
- `all_verbose` and `storage_warning` are identical in every row
- `all_verbose` and `storage_information` are identical in every row
- `all_verbose` and `storage_verbose` are identical in every row
- `all_other_level` and `evid_none` are identical in the sample but differ in 68 rows
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
