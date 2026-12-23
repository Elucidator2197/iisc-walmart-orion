# data__raw__orion__hygiene_checks_daily_summary.jsonl_gz

- **Source id:** `data__raw__orion__hygiene_checks_daily_summary.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 988.6 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/hygiene_checks_daily_summary`
- **Rows (full data):** 84,119,153  | **Columns:** 9
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,219,869 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 29.1 s)

## What one row is

no tested key is unique. Closest: computer_name + dataproc_processed_ts (day) + check_type -> 12,102 rows, 11,835 distinct, 267 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,219,869 | 17,241 | 4,202,628 | no |
| computer_name + load_date (day) | 4,219,869 | 1,305,467 | 2,914,402 | no |
| computer_name + dataproc_processed_ts (day) | 12,102 | 3,945 | 8,157 | no |
| computer_id | 12,102 | 108 | 11,994 | no |
| computer_id + load_date (day) | 12,102 | 3,945 | 8,157 | no |
| computer_id + dataproc_processed_ts (day) | 12,102 | 3,945 | 8,157 | no |
| computer_name + dataproc_processed_ts (day) + check_type | 12,102 | 11,835 | 267 | no |
| computer_name + dataproc_processed_ts (day) + computer_id | 12,102 | 3,945 | 8,157 | no |
| computer_name + dataproc_processed_ts (day) + status | 12,102 | 4,198 | 7,904 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **231,482** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + dataproc_processed_ts (day): 3,945 keys appear more than once, 8,157 surplus rows; 0 of those keys have identical copies (same values), 3,945 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 84,119,153 | None | 14 | 14 | 2,289 / 6,769,009 / 6,838,007 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:59:08.111226 | 2026-09-13 13:17:14.372612 | 231,292 | None | 7 | 7 | 14,256 / 37,491 / 42,457 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:01:11 | 231,292 | None | 7 | 7 | 14,256 / 37,491 / 42,457 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__hygiene_checks_daily_summary.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 78,684,881 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 344,630 |
| option_a | 2,692,493 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 13,107 |
| backfill_extra | 1,123,851 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 12,388 |
| oct_extend | 1,010,966 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 24,505 |
| new_pcs | 289,945 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,150 |
| sep_incident_pull | 231,292 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 2,040 |
| text_pcs | 85,725 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 17,241 |  | <id: 17,241 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-08-18 00:00:00 ; 2026-08-12 00:00:00 ; 2026-10-10 00:00:00 ; 2026-10-03 00:00:00 ; 2026-09-23 00:00:00 |
| `check_type` | VARCHAR | 1.25% | 3 |  | Hard Disk SMART Failures (1,389,047) ; Hard Disk Bad Blocks (1,389,046) ; Hard Disk Failures (1,389,046) |
| `status` | VARCHAR | 0.01% | 29 |  | Compliant  (3,809,510) ; Error  (359,698) ; Non-Compliant  (30,851) ; Not-Applicable  (17,260) ; TSE-Error: Sensor evaluation timed out (1,672) |
| `status_message` | VARCHAR | 1.31% | 14 |  | <text: length min 0 / median 28 / max 36> |
| `additional_data` | VARCHAR | 8.99% | 309 |  | <string, 309 distinct; length 0/22/185> |
| `computer_id` | VARCHAR | 99.71% | 108 |  | <id: 108 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.71% | 49 |  | 2026-09-04 13:02:13.750189+00:00 ; 2026-08-02 13:01:10.588925+00:00 ; 2026-08-19 13:08:48.400867+00:00 ; 2026-08-31 13:04:35.414194+00:00 ; 2026-08-25 13:04:30.395498+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.71% | 49 |  | 2026-09-04 12:00:30+00:00 ; 2026-08-02 11:15:56+00:00 ; 2026-08-19 12:10:42+00:00 ; 2026-08-31 12:00:27+00:00 ; 2026-08-25 12:00:54+00:00 |

Full table: `dict/data__raw__orion__hygiene_checks_daily_summary.jsonl_gz.columns.csv`.

## Anything odd

- `status_message`: 0.0% blank strings (not null)
- `additional_data`: 9.0% blank strings (not null)
- 188,083 of 84,119,153 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
