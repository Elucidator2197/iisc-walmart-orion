# data__raw__orion__system_events_daily_log.jsonl_gz

- **Source id:** `data__raw__orion__system_events_daily_log.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 4,787.3 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/system_events_daily_log`
- **Rows (full data):** 308,610,349  | **Columns:** 14
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 14,407,114 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 107.2 s)

## What one row is

no tested key is unique. Closest: time_created + load_date (day) -> 14,407,114 rows, 6,261,594 distinct, 8,145,520 surplus rows. Rows repeat on that key; one row is NOT one per this key [tested on the 1-in-20 PC sample]

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 14,407,114 | 1,419 | 14,405,695 | no |
| computer_name + load_date (day) | 14,407,114 | 49,407 | 14,357,707 | no |
| computer_name + time_created (day) | 14,349,844 | 35,057 | 14,314,787 | no |
| host | 0 | 0 | 0 | yes |
| host + load_date (day) | 0 | 0 | 0 | yes |
| host + time_created (day) | 0 | 0 | 0 | yes |
| time_created | 14,407,114 | 5,248,509 | 9,158,605 | no |
| time_created + load_date (day) | 14,407,114 | 6,261,594 | 8,145,520 | no |
| time_created + time_created (day) | 14,349,844 | 5,248,505 | 9,101,339 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **145,785** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 290,660,822 | n/a | 14 | 14 | 117,110 / 20,600,484 / 41,729,474 | none |
| `time_created` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |
| `dataproc_processed_ts` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |
| `tanium_collected_ts` | | | | | | | | | error: not kept in the full-data side table (disk limit); no weekly counts for this column |

Rows per ISO week for every date column: `dict/data__raw__orion__system_events_daily_log.jsonl_gz.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 1,419 |  | <id: 1,419 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-08-24 00:00:00 ; 2026-10-11 00:00:00 ; 2026-10-15 00:00:00 ; 2026-09-25 00:00:00 ; 2026-09-18 00:00:00 |
| `time_created` | VARCHAR | 0.00% | 5,248,509 |  | <id: 5,248,509 distinct> |
| `log_name` | VARCHAR | 25.60% | 6 |  | <text: length min 0 / median 46 / max 46> |
| `level` | VARCHAR | 0.34% | 5 |  | Error (13,960,651) ; Warning (280,263) ; Information (110,530) ;  (49,327) ; Critical (6,343) |
| `source` | VARCHAR | 0.34% | 13 |  | Microsoft-Windows-StorDiag (13,820,082) ; Microsoft-Windows-Kernel-PnP (235,999) ; Microsoft-Windows-WindowsUpdateClient (152,485) ; Microsoft-Windows-Kernel-Processor-Power (68,202) ; Microsoft-Windows-WHEA-Logger (64,802) |
| `event_id` | VARCHAR | 0.34% | 22 |  | 507 (13,693,497) ; 219 (147,246) ; 20 (132,033) ; 1010 (88,753) ; 37 (68,202) |
| `message` | VARCHAR | 0.34% | 18,791 |  | <text: length min 0 / median 50 / max 364> |
| `host` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `day` | DATE | 100.00% | 0 |  |  |
| `n` | BIGINT | 100.00% | 0 |  |  |
| `computer_id` | VARCHAR | 94.02% | 108 |  | <id: 108 distinct> |
| `dataproc_processed_ts` | VARCHAR | 94.02% | 49 |  | 2026-08-03 13:10:33.349913+00:00 ; 2026-08-19 13:16:50.491268+00:00 ; 2026-08-15 13:06:12.050184+00:00 ; 2026-08-17 13:11:55.664872+00:00 ; 2026-08-07 13:15:38.281247+00:00 |
| `tanium_collected_ts` | VARCHAR | 94.02% | 49 |  | 2026-08-03 12:12:18+00:00 ; 2026-08-19 12:14:27+00:00 ; 2026-08-15 12:13:53+00:00 ; 2026-08-17 12:12:54+00:00 ; 2026-08-07 12:12:12+00:00 |

Full table: `dict/data__raw__orion__system_events_daily_log.jsonl_gz.columns.csv`.

## Anything odd

- `log_name`: 0.3% blank strings (not null)
- `level`: 0.3% blank strings (not null)
- `source`: 0.3% blank strings (not null)
- `event_id`: stored as text but 100.0% of sampled values are numbers
- `event_id`: 0.3% blank strings (not null)
- `message`: 0.3% blank strings (not null)
- `host`: all values empty (null)
- `day`: all values empty (null)
- `n`: all values empty (null)
- date column `time_created`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- date column `dataproc_processed_ts`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- date column `tanium_collected_ts`: could not be summarised: not kept in the full-data side table (disk limit); no weekly counts for this column
- NOTE: full-data side table kept only the PC column and the first date columns (disk limit): no per-file-name breakdown for this source
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
