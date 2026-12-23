# data__raw__orion__battery_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__battery_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 545.2 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/battery_daily_detail`
- **Rows (full data):** 31,847,977  | **Columns:** 11
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 1,590,703 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 22.3 s)

## What one row is

no tested key is unique. Closest: computer_name + dataproc_processed_ts (day) -> 5,284 rows, 5,162 distinct, 122 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 1,590,703 | 19,724 | 1,570,979 | no |
| computer_name + load_date (day) | 1,590,703 | 1,464,221 | 126,482 | no |
| computer_name + dataproc_processed_ts (day) | 5,284 | 5,162 | 122 | no |
| computer_id | 5,284 | 142 | 5,142 | no |
| computer_id + load_date (day) | 5,284 | 5,162 | 122 | no |
| computer_id + dataproc_processed_ts (day) | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + computer_id | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + battery_condition | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + load_date | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + tanium_collected_ts | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + capacity_remaining | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + battery_cycle_count | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + designed_capacity_mwh | 5,284 | 5,162 | 122 | no |
| computer_name + dataproc_processed_ts (day) + current_full_charge_capacity_mwh | 5,284 | 5,162 | 122 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **96,816** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + dataproc_processed_ts (day): 122 keys appear more than once, 122 surplus rows; 122 of those keys have identical copies (same values), 0 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 31,847,977 | None | 14 | 14 | 1,151 / 2,565,790 / 2,591,678 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:51:55.780103 | 2026-09-13 13:27:59.241679 | 130,671 | None | 7 | 7 | 8,512 / 20,837 / 24,049 | none |
| `tanium_collected_ts` | str | 2026-07-27 12:00:30 | 2026-09-13 12:22:02 | 130,671 | None | 7 | 7 | 8,512 / 20,837 / 24,049 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__battery_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 29,479,134 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,446 |
| option_a | 1,141,068 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| backfill_extra | 493,347 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,654 |
| oct_extend | 430,485 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,329 |
| new_pcs | 144,697 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 130,671 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 28,575 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,724 |  | <id: 19,724 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-07-29 00:00:00 ; 2026-08-29 00:00:00 ; 2026-08-21 00:00:00 ; 2026-10-15 00:00:00 ; 2026-08-12 00:00:00 |
| `battery_model` | VARCHAR | 1.49% | 570 |  | <text: length min 0 / median 19 / max 326> |
| `battery_cycle_count` | VARCHAR | 57.65% | 1,661 |  |  ; 111 ; 171 ; 52 ; 133 |
| `capacity_remaining` | VARCHAR | 58.53% | 115 |  | <string, 115 distinct; length 0/0/12> |
| `designed_capacity_mwh` | VARCHAR | 57.65% | 13,321 |  |  ; 62010 ; 54417 ; 57000 ; 95081 |
| `current_full_charge_capacity_mwh` | VARCHAR | 57.65% | 58,830 |  |  ; 55526 ; 49690 ; 48169 ; 45349 |
| `battery_condition` | VARCHAR | 1.46% | 8 |  | Not Available in Tanium (1,389,528) ; Normal (175,173) ; Service Recommended (2,341) ; N/A (380) ; TSE-Error: Sensor evaluation timed out (5) |
| `computer_id` | VARCHAR | 99.67% | 142 |  | <id: 142 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.67% | 98 |  | 2026-08-13 12:53:56.061885+00:00 ; 2026-08-18 12:55:02.746472+00:00 ; 2026-08-28 12:55:31.673138+00:00 ; 2026-07-27 12:51:55.780103+00:00 ; 2026-08-12 13:38:45.912179+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.67% | 98 |  | 2026-08-13 12:10:49+00:00 ; 2026-08-18 12:00:32+00:00 ; 2026-08-28 12:00:31+00:00 ; 2026-07-27 12:00:30+00:00 ; 2026-08-12 12:20:36+00:00 |

Full table: `dict/data__raw__orion__battery_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `battery_model`: 0.0% blank strings (not null)
- `battery_cycle_count`: stored as text but 100.0% of sampled values are numbers
- `battery_cycle_count`: 57.6% blank strings (not null)
- `capacity_remaining`: 57.1% blank strings (not null)
- `designed_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
- `designed_capacity_mwh`: 57.6% blank strings (not null)
- `current_full_charge_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
- `current_full_charge_capacity_mwh`: 57.6% blank strings (not null)
- 106,159 of 31,847,977 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
