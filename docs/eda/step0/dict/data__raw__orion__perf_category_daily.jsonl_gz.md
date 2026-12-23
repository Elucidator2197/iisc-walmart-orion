# data__raw__orion__perf_category_daily.jsonl_gz

- **Source id:** `data__raw__orion__perf_category_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 873.8 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/raw/orion/perf_category_daily`
- **Rows (full data):** 46,148,006  | **Columns:** 39
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 2,305,658 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 54.9 s)

## What one row is

one row per computer_name + day (day) (all 2,305,658 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,305,658 | 21,684 | 2,283,974 | no |
| computer_name + day (day) | 2,305,658 | 2,305,658 | 0 | yes |
| host | 2,305,658 | 21,684 | 2,283,974 | no |
| host + day (day) | 2,305,658 | 2,305,658 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 46,148,006 | None | 39 | 39 | 249,934 / 257,460 / 2,348,598 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__perf_category_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_perf_category | 46,148,006 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 434,512 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 21,684 |  | <id: 21,684 distinct> |
| `host` | VARCHAR | 0.00% | 21,684 |  | <id: 21,684 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-08-04 00:00:00 ; 2026-10-23 00:00:00 ; 2026-06-18 00:00:00 ; 2026-03-17 00:00:00 ; 2026-10-05 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 21,675 |  | <id: 21,675 distinct> |
| `serial` | VARCHAR | 0.00% | 21,013 |  | <id: 21,013 distinct> |
| `cat_boot_time_score` | DOUBLE | 3.71% | 20 | 0 .. 100 | 100 ; 50 ; 33 ; 25 ; 20 |
| `cat_boot_time_status` | BIGINT | 3.71% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_boot_time_weight` | DOUBLE | 3.71% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_cpu_score` | DOUBLE | 3.70% | 19 | 1 .. 100 | 5 ; 100 ; 50 ; 7 ; 33 |
| `cat_cpu_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 3 ; 0 ; 2 |
| `cat_cpu_weight` | DOUBLE | 3.70% | 1 | 10 .. 10 | 10 |
| `cat_app_crash_score` | DOUBLE | 3.70% | 20 | 0 .. 100 | 100 ; 33 ; 2 ; 13 ; 50 |
| `cat_app_crash_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_app_crash_weight` | DOUBLE | 3.70% | 2 | 15 .. 20 | 15 ; 20 |
| `cat_disk_capacity_score` | DOUBLE | 3.70% | 20 | 0 .. 100 | 100 ; 17 ; 50 ; 20 ; 33 |
| `cat_disk_capacity_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_disk_capacity_weight` | DOUBLE | 3.70% | 2 | 10 .. 20 | 10 ; 20 |
| `cat_disk_latency_score` | DOUBLE | 3.70% | 20 | 0 .. 100 | 100 ; 2 ; 7 ; 50 ; 33 |
| `cat_disk_latency_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_disk_latency_weight` | DOUBLE | 3.70% | 2 | 5 .. 10 | 5 ; 10 |
| `cat_logon_time_score` | DOUBLE | 3.71% | 19 | 1 .. 100 | 100 ; 33 ; 50 ; 20 ; 25 |
| `cat_logon_time_status` | BIGINT | 3.71% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_logon_time_weight` | DOUBLE | 3.71% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_memory_score` | DOUBLE | 3.70% | 20 | 0 .. 100 | 100 ; 10 ; 17 ; 33 ; 50 |
| `cat_memory_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_memory_weight` | DOUBLE | 3.70% | 2 | 10 .. 15 | 15 ; 10 |
| `cat_network_outage_score` | DOUBLE | 3.70% | 19 | 1 .. 100 | 20 ; 100 ; 9 ; 25 ; 33 |
| `cat_network_outage_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 3 ; 0 ; 2 |
| `cat_network_outage_weight` | DOUBLE | 3.70% | 2 | 0 .. 10 | 10 ; 0 |
| `cat_wifi_signal_score` | DOUBLE | 3.70% | 19 | 1 .. 100 | 4 ; 100 ; 7 ; 33 ; 50 |
| `cat_wifi_signal_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 3 ; 0 ; 2 |
| `cat_wifi_signal_weight` | DOUBLE | 3.70% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_system_crash_score` | DOUBLE | 3.70% | 19 | 1 .. 100 | 100 ; 50 ; 33 ; 25 |
| `cat_system_crash_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_system_crash_weight` | DOUBLE | 3.70% | 2 | 15 .. 30 | 15 ; 30 |
| `cat_process_network_latency_score` | DOUBLE | 3.70% | 20 | 0 .. 100 | 1 ; 9 ; 17 ; 3 ; 25 |
| `cat_process_network_latency_status` | BIGINT | 3.70% | 3 | 0 .. 3 | 3 ; 2 ; 0 |
| `cat_process_network_latency_weight` | DOUBLE | 3.70% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_lookback_seconds` | DOUBLE | 3.70% | 1 | 86400 .. 86400 | 86400 |

Full table: `dict/data__raw__orion__perf_category_daily.jsonl_gz.columns.csv`.

## Anything odd

- `cat_cpu_weight`: constant column (one distinct value, 3.7% null)
- `cat_lookback_seconds`: constant column (one distinct value, 3.7% null)
- `computer_name` and `host` are identical in every row
- `cat_boot_time_weight` and `cat_logon_time_weight` are identical in every row
- `cat_wifi_signal_weight` and `cat_process_network_latency_weight` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
