# data__raw__orion__event_details_daily_log.jsonl_gz

- **Source id:** `data__raw__orion__event_details_daily_log.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 11,200.8 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/event_details_daily_log`
- **Rows (full data):** 395,744,992  | **Columns:** 9
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 19,970,070 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 752.8 s)

## What one row is

no tested key is unique. Closest: start_time_utc + dataproc_processed_ts (day) + event_category -> 306,659 rows, 206,868 distinct, 99,791 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 19,970,070 | 4,613 | 19,965,457 | no |
| computer_name + load_date (day) | 19,970,070 | 310,474 | 19,659,596 | no |
| computer_name + dataproc_processed_ts (day) | 306,659 | 5,165 | 301,494 | no |
| computer_id | 306,659 | 142 | 306,517 | no |
| computer_id + load_date (day) | 306,659 | 5,163 | 301,496 | no |
| computer_id + dataproc_processed_ts (day) | 306,659 | 5,163 | 301,496 | no |
| start_time_utc | 19,969,653 | 5,273,579 | 14,696,074 | no |
| start_time_utc + load_date (day) | 19,969,653 | 7,481,286 | 12,488,367 | no |
| start_time_utc + dataproc_processed_ts (day) | 306,659 | 198,094 | 108,565 | no |
| end_time_utc | 18,544,758 | 5,068,084 | 13,476,674 | no |
| end_time_utc + load_date (day) | 18,544,758 | 6,948,801 | 11,595,957 | no |
| end_time_utc + dataproc_processed_ts (day) | 306,659 | 190,855 | 115,804 | no |
| start_time_utc + dataproc_processed_ts (day) + computer_id | 306,659 | 206,455 | 100,204 | no |
| start_time_utc + dataproc_processed_ts (day) + event_category | 306,659 | 206,868 | 99,791 | no |
| start_time_utc + dataproc_processed_ts (day) + computer_name | 306,659 | 206,469 | 100,190 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **4,019,800** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on start_time_utc + dataproc_processed_ts (day): 33,416 keys appear more than once, 108,565 surplus rows; 4,781 of those keys have identical copies (same values), 28,635 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` | | | | | | | | | error: OutOfMemoryException: Out of Memory Error: could not allocate block of size 256.0 KiB (5.5 GiB/5.5 GiB used)  Possible solutions: * Reducing the number of threads (SET threads=X) * Disabling insertion-order preservation (SET preserve_insertion_order=false) * Increasing the memory limit (SET memory_limit='...GB')  See also https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads |
| `dataproc_processed_ts` | str | 2026-07-27 13:04:12.639607 | 2026-09-13 13:29:57.743950 | 9,169,503 | None | 7 | 7 | 625,435 / 1,414,039 / 1,674,077 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:05:20 | 2026-09-13 11:12:16 | 9,169,503 | None | 7 | 7 | 625,435 / 1,414,039 / 1,674,077 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__event_details_daily_log.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 4,613 |  | <id: 4,613 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-10-17 00:00:00 ; 2026-08-12 00:00:00 ; 2026-10-04 00:00:00 ; 2026-07-30 00:00:00 ; 2026-09-20 00:00:00 |
| `event_category` | VARCHAR | 0.00% | 824 |  | <string, 824 distinct; length 2/23/272> |
| `event_evidence` | VARCHAR | 9.35% | 1,354,457 |  | <text: length min 0 / median 20 / max 569> |
| `start_time_utc` | VARCHAR | 0.95% | 5,273,579 |  | <id: 5,273,579 distinct> |
| `end_time_utc` | VARCHAR | 8.05% | 5,068,084 |  | <id: 5,068,084 distinct> |
| `computer_id` | VARCHAR | 98.46% | 142 |  | <id: 142 distinct> |
| `dataproc_processed_ts` | VARCHAR | 98.46% | 98 |  | 2026-08-25 13:10:54.574688+00:00 ; 2026-08-10 13:26:03.430499+00:00 ; 2026-08-06 13:11:29.539530+00:00 ; 2026-08-04 13:20:15.360590+00:00 ; 2026-08-14 13:15:25.264394+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.46% | 98 |  | 2026-08-25 11:11:44+00:00 ; 2026-08-10 11:11:40+00:00 ; 2026-08-06 11:05:22+00:00 ; 2026-08-04 11:05:21+00:00 ; 2026-08-14 11:11:56+00:00 |

Full table: `dict/data__raw__orion__event_details_daily_log.jsonl_gz.columns.csv`.

## Anything odd

- `event_category`: 0.0% blank strings (not null)
- `event_evidence`: 2.2% blank strings (not null)
- `start_time_utc`: 1.0% blank strings (not null)
- `end_time_utc`: 0.9% blank strings (not null)
- date column `load_date`: could not be summarised: OutOfMemoryException: Out of Memory Error: could not allocate block of size 256.0 KiB (5.5 GiB/5.5 GiB used)

Possible solutions:
* Reducing the number of threads (SET threads=X)
* Disabling insertion-order preservation (SET preserve_insertion_order=false)
* Increasing the memory limit (SET memory_limit='...GB')

See also https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads
- NOTE: no full-data side table (disk limit): row count and weekly counts come from direct scans of the files; no per-file-name breakdown
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
