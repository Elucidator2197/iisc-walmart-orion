# data__raw__orion__application_performance_daily_summary.jsonl_gz

- **Source id:** `data__raw__orion__application_performance_daily_summary.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 3,010.7 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/application_performance_daily_summary`
- **Rows (full data):** 270,497,801  | **Columns:** 8
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 13,488,735 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 90.4 s)

## What one row is

no tested key is unique. Closest: computer_name + dataproc_processed_ts (day) + application_name -> 205,370 rows, 128,562 distinct, 76,808 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 13,488,735 | 4,612 | 13,484,123 | no |
| computer_name + load_date (day) | 13,488,735 | 310,446 | 13,178,289 | no |
| computer_name + dataproc_processed_ts (day) | 205,370 | 5,162 | 200,208 | no |
| computer_id | 205,370 | 142 | 205,228 | no |
| computer_id + load_date (day) | 205,370 | 5,162 | 200,208 | no |
| computer_id + dataproc_processed_ts (day) | 205,370 | 5,162 | 200,208 | no |
| computer_name + dataproc_processed_ts (day) + metric_name | 205,370 | 14,941 | 190,429 | no |
| computer_name + dataproc_processed_ts (day) + application_name | 205,370 | 128,562 | 76,808 | no |
| computer_name + dataproc_processed_ts (day) + computer_id | 205,370 | 5,162 | 200,208 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **806,776** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + dataproc_processed_ts (day): 4,963 keys appear more than once, 200,208 surplus rows; 34 of those keys have identical copies (same values), 4,929 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 270,497,801 | None | 14 | 14 | 43,690 / 22,266,996 / 24,663,216 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:58:28.436362 | 2026-09-13 13:29:31.760755 | 5,040,167 | None | 7 | 7 | 309,515 / 848,272 / 981,999 | none |
| `tanium_collected_ts` | str | 2026-07-27 12:01:32 | 2026-09-13 12:20:13 | 5,040,167 | None | 7 | 7 | 309,515 / 848,272 / 981,999 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__application_performance_daily_summary.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 172,592,801 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 58,825 |
| option_a | 46,122,291 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,192 |
| backfill_extra | 20,963,389 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,653 |
| oct_extend | 18,467,858 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,326 |
| new_pcs | 6,299,809 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 5,040,167 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 1,011,486 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 4,612 |  | <id: 4,612 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-08-14 00:00:00 ; 2026-08-26 00:00:00 ; 2026-10-15 00:00:00 ; 2026-09-05 00:00:00 ; 2026-09-23 00:00:00 |
| `application_name` | VARCHAR | 0.00% | 51 |  | <id: 51 distinct> |
| `metric_name` | VARCHAR | 0.06% | 5 |  | Daily Application Crashes (8,630,757) ; Average Daily Memory (2,490,409) ; Average Daily CPU (2,351,612) ; [no results] (8,480) ;  (7,383) |
| `metric_value` | VARCHAR | 0.06% | 113 |  | 0 ; 14 ; 1 ; 4 ; 25 |
| `computer_id` | VARCHAR | 98.48% | 142 |  | <id: 142 distinct> |
| `dataproc_processed_ts` | VARCHAR | 98.48% | 98 |  | 2026-08-14 13:24:44.903340+00:00 ; 2026-08-08 13:20:27.141357+00:00 ; 2026-09-01 13:23:01.914021+00:00 ; 2026-08-01 16:48:10.449250+00:00 ; 2026-08-10 13:17:29.584281+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.48% | 98 |  | 2026-08-14 12:01:38+00:00 ; 2026-08-08 12:02:05+00:00 ; 2026-09-01 12:01:56+00:00 ; 2026-08-01 12:11:59+00:00 ; 2026-08-10 12:10:11+00:00 |

Full table: `dict/data__raw__orion__application_performance_daily_summary.jsonl_gz.columns.csv`.

## Anything odd

- `metric_name`: 0.1% blank strings (not null)
- `metric_value`: stored as text but 100.0% of sampled values are numbers
- `metric_value`: 0.1% blank strings (not null)
- 4,021,047 of 270,497,801 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
