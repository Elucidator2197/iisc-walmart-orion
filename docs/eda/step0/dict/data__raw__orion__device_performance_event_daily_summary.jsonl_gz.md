# data__raw__orion__device_performance_event_daily_summary.jsonl_gz

- **Source id:** `data__raw__orion__device_performance_event_daily_summary.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 81 (total 703.4 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/device_performance_event_daily_summary`
- **Rows (full data):** 62,225,160  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 205.0 s)

## What one row is

not determined: no identifier column and no date column found, and no single column is unique

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name + load_date (day) | error | | | OutOfMemoryException: Out of Memory Error: could not allocate block of size 256.0 KiB (5.5 GiB/5.5 GiB used)  Possible solutions: * Reducing the number of threads (SET threads=X) * Disabling insertion-order preservation (SET preserve_insertion_order=false) * Increasing the memory limit (SET memory_limit='...GB')  See also https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 62,225,160 | 0 | 14 | 14 | 2,567 / 5,016,032 / 5,171,629 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:57:57.148619 | 2026-09-13 13:29:18.087600 | 1,143,871 | 0 | 7 | 7 | 139,910 / 168,642 / 177,460 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:21:17 | 1,143,871 | 0 | 7 | 7 | 139,910 / 168,642 / 177,460 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_performance_event_daily_summary.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 55,071,490 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,431 |
| option_a | 2,361,123 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| fresh_controls | 1,310,458 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 10,229 |
| option_a_topup | 1,103,213 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 7,723 |
| oct_extend | 849,136 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,328 |
| sep_controls | 848,214 | 1 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 10,194 |
| new_pcs | 326,984 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 295,657 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 58,885 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 395,431 |  | <id: 395,431 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-08-12 00:00:00 ; 2026-09-03 00:00:00 ; 2026-09-15 00:00:00 ; 2026-08-05 00:00:00 ; 2026-09-19 00:00:00 |
| `event_category` | VARCHAR | 0.02% | n/a |  | <text: length min 1 / median 6 / max 352> |
| `event_match_count` | VARCHAR | 1.92% | n/a |  | <string, None distinct; length 0/3/12> |
| `computer_id` | VARCHAR | 98.16% | 14,249 |  | <id: 14,249 distinct> |
| `dataproc_processed_ts` | VARCHAR | 98.16% | 98 |  | 2026-08-13 12:58:56.901480+00:00 ; 2026-08-11 13:00:48.156475+00:00 ; 2026-08-08 12:59:29.538942+00:00 ; 2026-08-07 13:00:09.181465+00:00 ; 2026-08-15 13:10:48.390727+00:00 |
| `tanium_collected_ts` | VARCHAR | 98.16% | 98 |  | 2026-08-13 12:11:01+00:00 ; 2026-08-11 12:11:01+00:00 ; 2026-08-08 11:16:02+00:00 ; 2026-08-07 11:16:01+00:00 ; 2026-08-15 12:21:13+00:00 |

Full table: `dict/data__raw__orion__device_performance_event_daily_summary.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `event_match_count`: 1.9% blank strings (not null)
- 966,526 of 62,225,160 rows have a primary-date week different from the week in their file path
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.
