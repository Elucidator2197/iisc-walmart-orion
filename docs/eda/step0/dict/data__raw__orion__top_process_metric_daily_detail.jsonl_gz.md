# data__raw__orion__top_process_metric_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__top_process_metric_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 2,231.6 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/top_process_metric_daily_detail`
- **Rows (full data):** 154,230,499  | **Columns:** 8
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 7,709,566 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 47.0 s)

## What one row is

no tested key is unique. Closest: computer_name + dataproc_processed_ts (day) + process_name -> 25,546 rows, 25,069 distinct, 477 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 7,709,566 | 19,725 | 7,689,841 | no |
| computer_name + load_date (day) | 7,709,566 | 1,464,258 | 6,245,308 | no |
| computer_name + dataproc_processed_ts (day) | 25,546 | 5,163 | 20,383 | no |
| computer_id | 25,546 | 142 | 25,404 | no |
| computer_id + load_date (day) | 25,546 | 5,163 | 20,383 | no |
| computer_id + dataproc_processed_ts (day) | 25,546 | 5,163 | 20,383 | no |
| process_name | 7,597,330 | 1,742 | 7,595,588 | no |
| process_name + load_date (day) | 7,597,330 | 49,104 | 7,548,226 | no |
| process_name + dataproc_processed_ts (day) | 25,546 | 3,441 | 22,105 | no |
| computer_name + dataproc_processed_ts (day) + computer_id | 25,546 | 5,163 | 20,383 | no |
| computer_name + dataproc_processed_ts (day) + process_name | 25,546 | 25,069 | 477 | no |
| computer_name + dataproc_processed_ts (day) + load_date | 25,546 | 5,163 | 20,383 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **429,585** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + dataproc_processed_ts (day): 5,015 keys appear more than once, 20,383 surplus rows; 34 of those keys have identical copies (same values), 4,981 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 154,230,499 | None | 14 | 14 | 5,576 / 12,416,229 / 12,571,822 | none |
| `dataproc_processed_ts` | str | 2026-07-27 13:03:24.761979 | 2026-09-13 13:29:40.813249 | 629,917 | None | 7 | 7 | 41,224 / 100,908 / 115,921 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:14 | 2026-09-13 11:17:25 | 629,917 | None | 7 | 7 | 41,224 / 100,908 / 115,921 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__top_process_metric_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 142,763,092 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,454 |
| option_a | 5,534,356 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,192 |
| backfill_extra | 2,382,921 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,652 |
| oct_extend | 2,091,139 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,329 |
| new_pcs | 700,483 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 629,917 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,059 |
| text_pcs | 128,591 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,725 |  | <id: 19,725 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-10-16 00:00:00 ; 2026-10-11 00:00:00 ; 2026-08-13 00:00:00 ; 2026-09-12 00:00:00 ; 2026-08-25 00:00:00 |
| `metric_category` | VARCHAR | 0.00% | 1 |  | Avg CPU Kernel (7,709,566) |
| `process_name` | VARCHAR | 1.46% | 1,742 |  | <id: 1,742 distinct> |
| `metric` | VARCHAR | 0.55% | 2,386 |  | 7.5 ; 2.5 ; 1.7 ; 2.8 ; 6.0 |
| `computer_id` | VARCHAR | 99.67% | 142 |  | <id: 142 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.67% | 98 |  | 2026-08-04 13:11:05.358483+00:00 ; 2026-08-26 13:08:09.497737+00:00 ; 2026-08-23 13:14:53.240348+00:00 ; 2026-08-12 13:30:57.619350+00:00 ; 2026-08-16 13:07:53.445511+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.67% | 98 |  | 2026-08-04 11:16:37+00:00 ; 2026-08-26 11:16:49+00:00 ; 2026-08-23 11:15:15+00:00 ; 2026-08-12 11:16:43+00:00 ; 2026-08-16 11:16:39+00:00 |

Full table: `dict/data__raw__orion__top_process_metric_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `metric_category`: constant column (one distinct value, 0.0% null)
- `metric`: stored as text but 99.7% of sampled values are numbers
- `metric`: 0.5% blank strings (not null)
- 511,429 of 154,230,499 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
