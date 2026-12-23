# data__raw__orion__device_drivers_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__device_drivers_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 58 (total 477.0 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/device_drivers_daily_detail`
- **Rows (full data):** 39,692,953  | **Columns:** 22
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 176,776 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 20.2 s)

## What one row is

no tested key is unique. Closest: hardware_id + load_date (day) -> 176,776 rows, 40,169 distinct, 136,607 surplus rows. Rows repeat on that key; one row is NOT one per this key [tested on the 1-in-20 PC sample]

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 176,776 | 106 | 176,670 | no |
| computer_name + load_date (day) | 176,776 | 3,935 | 172,841 | no |
| computer_name + dataproc_processed_ts (day) | 176,776 | 3,935 | 172,841 | no |
| host | 0 | 0 | 0 | yes |
| host + load_date (day) | 0 | 0 | 0 | yes |
| host + dataproc_processed_ts (day) | 0 | 0 | 0 | yes |
| hardware_id | 176,776 | 1,096 | 175,680 | no |
| hardware_id + load_date (day) | 176,776 | 40,169 | 136,607 | no |
| hardware_id + dataproc_processed_ts (day) | 176,776 | 40,169 | 136,607 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **4,189** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,618,264 | n/a | 7 | 7 | 228,878 / 591,036 / 673,432 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:59:59.635715 | 2026-09-13 13:17:37.162102 | 3,618,264 | n/a | 7 | 7 | 228,878 / 591,036 / 673,432 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 11:26:06 | 3,618,264 | n/a | 7 | 7 | 228,878 / 591,036 / 673,432 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_drivers_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_agg | 26,002,467 | 13 | None | None | 0 |
| option_a | 5,859,053 | 11 | None | None | 0 |
| sep_incident_pull | 3,618,264 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 2,040 |
| oct_extend | 3,195,122 | 3 | None | None | 0 |
| new_pcs | 809,360 | 14 | None | None | 0 |
| text_pcs | 208,687 | 14 | None | None | 0 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 100.00% | 0 |  | <id: 0 distinct> |
| `driver_name` | VARCHAR | 12.08% | 510 |  | <id: 510 distinct> |
| `driver_version` | VARCHAR | 0.28% | 682 |  | <string, 682 distinct; length 0/10/42> |
| `driver_date` | VARCHAR | 12.35% | 469 |  | <string, 469 distinct; length 0/25/25> |
| `week` | VARCHAR | 100.00% | 0 |  |  |
| `first_seen` | DATE | 100.00% | 0 |  |  |
| `last_seen` | DATE | 100.00% | 0 |  |  |
| `days_seen` | BIGINT | 100.00% | 0 |  |  |
| `day` | DATE | 100.00% | 0 |  |  |
| `n_drivers` | BIGINT | 100.00% | 0 |  |  |
| `drv_new` | BIGINT | 100.00% | 0 |  |  |
| `drv_changed` | BIGINT | 100.00% | 0 |  |  |
| `os_build` | VARCHAR | 100.00% | 0 |  |  |
| `computer_name` | VARCHAR | 0.00% | 106 |  | <id: 106 distinct> |
| `computer_id` | VARCHAR | 0.00% | 108 |  | <id: 108 distinct> |
| `driver_class` | VARCHAR | 12.08% | 33 |  | SOFTWARECOMPONENT ; AUDIOPROCESSINGOBJECT ; DISPLAY ; FIRMWARE ;  |
| `driver_provider` | VARCHAR | 12.35% | 66 |  | <string, 66 distinct; length 0/5/52> |
| `hardware_id` | VARCHAR | 12.35% | 1,096 |  | <id: 1,096 distinct> |
| `driver_id` | VARCHAR | 0.28% | 2,177 |  | <text: length min 0 / median 60 / max 143> |
| `load_date` | DATE | 0.00% | 49 | 2026-07-27 .. 2026-09-13 | 2026-09-09 00:00:00 ; 2026-08-27 00:00:00 ; 2026-07-30 00:00:00 ; 2026-09-02 00:00:00 ; 2026-09-03 00:00:00 |
| `dataproc_processed_ts` | VARCHAR | 0.00% | 49 |  | 2026-09-09 13:07:27.145172+00:00 ; 2026-08-27 13:14:47.577773+00:00 ; 2026-07-30 13:01:23.585217+00:00 ; 2026-09-02 13:01:47.823773+00:00 ; 2026-09-03 13:04:00.852686+00:00 |
| `tanium_collected_ts` | VARCHAR | 0.00% | 49 |  | 2026-09-09 11:18:29+00:00 ; 2026-08-27 11:18:53+00:00 ; 2026-07-30 11:15:59+00:00 ; 2026-09-02 11:18:59+00:00 ; 2026-09-03 11:18:35+00:00 |

Full table: `dict/data__raw__orion__device_drivers_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `host`: all values empty (null)
- `driver_name`: 12.1% blank strings (not null)
- `driver_version`: 0.3% blank strings (not null)
- `driver_date`: 12.4% blank strings (not null)
- `week`: all values empty (null)
- `first_seen`: all values empty (null)
- `last_seen`: all values empty (null)
- `days_seen`: all values empty (null)
- `day`: all values empty (null)
- `n_drivers`: all values empty (null)
- `drv_new`: all values empty (null)
- `drv_changed`: all values empty (null)
- `os_build`: all values empty (null)
- `driver_class`: 12.1% blank strings (not null)
- `driver_provider`: 12.4% blank strings (not null)
- `hardware_id`: 12.4% blank strings (not null)
- `driver_id`: 0.3% blank strings (not null)
- 2,930,727 of 3,618,264 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
