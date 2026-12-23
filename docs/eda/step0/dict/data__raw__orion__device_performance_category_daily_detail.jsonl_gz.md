# data__raw__orion__device_performance_category_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__device_performance_category_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 47 (total 252.2 MB on disk); first/last modified 2026-09-13 / 2026-10-22
- **Location:** `data/raw/orion/device_performance_category_daily_detail`
- **Rows:** 30,488,009  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 234.8 s)

## What one row is

no tested key is unique. Closest: computer_id + load_date (day) + performance_key -> 1,233,249 rows, 906,682 distinct, 326,567 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 30,488,009 | 37,783 | 30,450,226 | no |
| computer_name + load_date (day) | 30,488,009 | 1,193,993 | 29,294,016 | no |
| computer_name + dataproc_processed_ts (day) | 1,233,249 | 27,050 | 1,206,199 | no |
| computer_id | 1,233,249 | 1,653 | 1,231,596 | no |
| computer_id + load_date (day) | 1,233,249 | 39,511 | 1,193,738 | no |
| computer_id + dataproc_processed_ts (day) | 1,233,249 | 39,511 | 1,193,738 | no |
| computer_id + load_date (day) + dataproc_processed_ts | 1,233,249 | 39,511 | 1,193,738 | no |
| computer_id + load_date (day) + performance_key | 1,233,249 | 906,682 | 326,567 | no |
| computer_id + load_date (day) + computer_name | 1,233,249 | 39,514 | 1,193,735 | no |
| computer_id + load_date (day) + health_status | 1,233,249 | 148,344 | 1,084,905 | no |
| computer_id + load_date (day) + tanium_collected_ts | 1,233,249 | 39,511 | 1,193,738 | no |
| computer_id + load_date (day) + performance_value | 1,233,249 | 333,157 | 900,092 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **1,869,549** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_id + load_date (day): 38,083 keys appear more than once, 1,193,738 surplus rows; 378 of those keys have identical copies (same values), 37,705 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 30,488,009 | 0 | 14 | 14 | 9,082 / 1,184,360 / 5,508,785 | none |
| `dataproc_processed_ts` | str | 2026-07-27 13:11:45.269736 | 2026-09-13 13:29:10.608387 | 1,233,249 | 0 | 7 | 7 | 88,320 / 192,033 / 225,996 | none |
| `tanium_collected_ts` | str | 2026-07-27 12:01:19 | 2026-09-13 12:13:04 | 1,233,249 | 0 | 7 | 7 | 88,320 / 192,033 / 225,996 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_performance_category_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| option_a | 10,828,806 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 16,133 |
| oct_extend | 10,021,947 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,326 |
| backfill_extra | 5,745,799 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,451 |
| new_pcs | 2,506,224 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,545 |
| sep_incident_pull | 1,233,249 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 1,020 |
| text_pcs | 151,984 | 5 | 2026-09-21 00:00:00 | 2026-10-21 00:00:00 | 472 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 37,783 |  | <id: 37,783 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-26 00:00:00 ; 2026-10-08 00:00:00 ; 2026-08-12 00:00:00 ; 2026-10-16 00:00:00 ; 2026-09-13 00:00:00 |
| `performance_key` | VARCHAR | 0.00% | 76 |  | <string, 76 distinct; length 1/17/266> |
| `performance_value` | VARCHAR | 18.97% | 86 |  | 100 ; 10 ; 5 ; 33 ; 86400 |
| `health_status` | VARCHAR | 4.32% | 6 |  | Very Poor (15,830,717) ; Good (12,083,689) ;  (1,315,400) ; Poor (1,056,802) ; Fair (200,259) |
| `computer_id` | VARCHAR | 95.95% | 1,653 |  | <id: 1,653 distinct> |
| `dataproc_processed_ts` | VARCHAR | 95.95% | 49 |  | 2026-08-23 13:14:23.470124+00:00 ; 2026-09-06 13:14:41.795738+00:00 ; 2026-08-11 13:18:23.141297+00:00 ; 2026-08-03 13:15:27.867339+00:00 ; 2026-08-12 13:40:08.762507+00:00 |
| `tanium_collected_ts` | VARCHAR | 95.95% | 49 |  | 2026-08-23 12:11:35+00:00 ; 2026-09-06 12:11:46+00:00 ; 2026-08-11 12:11:45+00:00 ; 2026-08-03 12:11:21+00:00 ; 2026-08-12 12:11:46+00:00 |

Full table: `dict/data__raw__orion__device_performance_category_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `performance_value`: stored as text but 100.0% of sampled values are numbers
- `performance_value`: 0.1% blank strings (not null)
- `health_status`: 4.3% blank strings (not null)
- 1,000,129 of 30,488,009 rows have a primary-date week different from the week in their file path
