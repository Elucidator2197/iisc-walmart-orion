# data__raw__orion__installed_application_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__installed_application_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 58 (total 2,298.1 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/installed_application_daily_detail`
- **Rows (full data):** 110,625,433  | **Columns:** 18
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 832,737 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 42.1 s)

## What one row is

no tested key is unique. Closest: application_version + load_date (day) -> 832,737 rows, 78,173 distinct, 754,564 surplus rows. Rows repeat on that key; one row is NOT one per this key [tested on the 1-in-20 PC sample]

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 832,737 | 138 | 832,599 | no |
| computer_name + load_date (day) | 832,737 | 5,188 | 827,549 | no |
| computer_name + dataproc_processed_ts (day) | 832,737 | 5,188 | 827,549 | no |
| host | 0 | 0 | 0 | yes |
| host + load_date (day) | 0 | 0 | 0 | yes |
| host + dataproc_processed_ts (day) | 0 | 0 | 0 | yes |
| application_name | 832,737 | 1,505 | 831,232 | no |
| application_name + load_date (day) | 832,737 | 62,338 | 770,399 | no |
| application_name + dataproc_processed_ts (day) | 832,737 | 62,338 | 770,399 | no |
| application_version | 832,737 | 2,561 | 830,176 | no |
| application_version + load_date (day) | 832,737 | 78,173 | 754,564 | no |
| application_version + dataproc_processed_ts (day) | 832,737 | 78,173 | 754,564 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **14,489** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |
| `dataproc_processed_ts` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |
| `tanium_collected_ts` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |

Rows per ISO week for every date column: `dict/data__raw__orion__installed_application_daily_detail.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `application_name` | VARCHAR | 0.00% | 1,505 |  | <id: 1,505 distinct> |
| `application_version` | VARCHAR | 2.41% | 2,561 |  | <id: 2,561 distinct> |
| `application_vendor` | VARCHAR | 0.00% | 399 |  | <string, 399 distinct; length 2/9/162> |
| `week` | VARCHAR | 100.00% | 0 |  |  |
| `first_seen` | DATE | 100.00% | 0 |  |  |
| `last_seen` | DATE | 100.00% | 0 |  |  |
| `days_seen` | BIGINT | 100.00% | 0 |  |  |
| `day` | DATE | 100.00% | 0 |  |  |
| `n_apps` | BIGINT | 100.00% | 0 |  |  |
| `app_new` | BIGINT | 100.00% | 0 |  |  |
| `app_removed` | BIGINT | 100.00% | 0 |  |  |
| `app_changed` | BIGINT | 100.00% | 0 |  |  |
| `computer_name` | VARCHAR | 0.00% | 138 |  | <id: 138 distinct> |
| `computer_id` | VARCHAR | 0.00% | 145 |  | <id: 145 distinct> |
| `load_date` | DATE | 0.00% | 49 | 2026-07-27 .. 2026-09-13 | 2026-09-06 00:00:00 ; 2026-08-21 00:00:00 ; 2026-08-25 00:00:00 ; 2026-08-03 00:00:00 ; 2026-08-07 00:00:00 |
| `dataproc_processed_ts` | VARCHAR | 0.00% | 98 |  | 2026-09-06 12:58:55.108547+00:00 ; 2026-08-21 13:02:06.108478+00:00 ; 2026-08-25 13:20:16.640086+00:00 ; 2026-08-03 13:14:44.250737+00:00 ; 2026-08-07 12:56:46.916287+00:00 |
| `tanium_collected_ts` | VARCHAR | 0.00% | 98 |  | 2026-09-06 10:02:04+00:00 ; 2026-08-21 10:02:01+00:00 ; 2026-08-25 10:36:53+00:00 ; 2026-08-03 10:36:59+00:00 ; 2026-08-07 10:02:07+00:00 |

Full table: `dict/data__raw__orion__installed_application_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `host`: all values empty (null)
- `application_version`: 2.4% blank strings (not null)
- `week`: all values empty (null)
- `first_seen`: all values empty (null)
- `last_seen`: all values empty (null)
- `days_seen`: all values empty (null)
- `day`: all values empty (null)
- `n_apps`: all values empty (null)
- `app_new`: all values empty (null)
- `app_removed`: all values empty (null)
- `app_changed`: all values empty (null)
- date column `load_date`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- date column `dataproc_processed_ts`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- date column `tanium_collected_ts`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- NOTE: full-data side table kept only the PC column and the first date columns (disk limit): no per-file-name breakdown for this source
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
