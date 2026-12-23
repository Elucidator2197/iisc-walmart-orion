# data__store__fleet__extra__d3_perf_category__perf_category_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_perf_category__perf_category_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 325.2 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_perf_category__perf_category_daily`
- **Rows:** 46,148,006  | **Columns:** 37
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 31.4 s)

## What one row is

one row per pc_key + date (day) (all 46,148,006 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 46,148,006 | 434,512 | 45,713,494 | no |
| pc_key + date (day) | 46,148,006 | 46,148,006 | 0 | yes |
| pc_key + day (day) | 46,148,006 | 46,148,006 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 46,148,006 | 0 | 39 | 39 | 249,934 / 257,460 / 2,348,598 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 46,148,006 | 0 | 39 | 39 | 249,934 / 257,460 / 2,348,598 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_perf_category__perf_category_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 46,148,006 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 434,512 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 434,512 |  | <id: 434,512 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-04-22 00:00:00 ; 2026-04-19 00:00:00 ; 2026-07-18 00:00:00 ; 2026-06-26 00:00:00 ; 2026-03-29 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-04-22 00:00:00 ; 2026-04-19 00:00:00 ; 2026-07-18 00:00:00 ; 2026-06-26 00:00:00 ; 2026-03-29 00:00:00 |
| `cat_boot_time_score` | DOUBLE | 3.74% | 20 | 0 .. 100 | 100 ; 50 ; 33 ; 25 ; 20 |
| `cat_boot_time_status` | BIGINT | 3.74% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_boot_time_weight` | DOUBLE | 3.74% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_cpu_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 33 ; 4 ; 100 ; 13 ; 20 |
| `cat_cpu_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 2 ; 3 ; 0 |
| `cat_cpu_weight` | DOUBLE | 3.73% | 1 | 10 .. 10 | 10 |
| `cat_app_crash_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 50 ; 100 ; 25 ; 33 ; 17 |
| `cat_app_crash_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 2 ; 0 ; 3 |
| `cat_app_crash_weight` | DOUBLE | 3.73% | 2 | 15 .. 20 | 15 ; 20 |
| `cat_disk_capacity_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 100 ; 1 ; 33 ; 6 ; 5 |
| `cat_disk_capacity_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_disk_capacity_weight` | DOUBLE | 3.73% | 2 | 10 .. 20 | 10 ; 20 |
| `cat_disk_latency_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 100 ; 14 ; 10 ; 33 ; 0 |
| `cat_disk_latency_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_disk_latency_weight` | DOUBLE | 3.73% | 2 | 5 .. 10 | 5 ; 10 |
| `cat_logon_time_score` | DOUBLE | 3.74% | 20 | 0 .. 100 | 100 ; 50 ; 33 ; 25 ; 20 |
| `cat_logon_time_status` | BIGINT | 3.74% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_logon_time_weight` | DOUBLE | 3.74% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_memory_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 100 ; 20 ; 4 ; 50 ; 2 |
| `cat_memory_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_memory_weight` | DOUBLE | 3.73% | 2 | 10 .. 15 | 15 ; 10 |
| `cat_network_outage_score` | DOUBLE | 3.73% | 19 | 1 .. 100 | 13 ; 50 ; 100 ; 20 ; 10 |
| `cat_network_outage_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 3 ; 2 ; 0 |
| `cat_network_outage_weight` | DOUBLE | 3.73% | 2 | 0 .. 10 | 10 ; 0 |
| `cat_wifi_signal_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 8 ; 5 ; 13 ; 33 ; 100 |
| `cat_wifi_signal_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 3 ; 2 ; 0 |
| `cat_wifi_signal_weight` | DOUBLE | 3.73% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_system_crash_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 100 ; 50 ; 25 ; 33 ; 8 |
| `cat_system_crash_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_system_crash_weight` | DOUBLE | 3.73% | 2 | 15 .. 30 | 15 ; 30 |
| `cat_process_network_latency_score` | DOUBLE | 3.73% | 20 | 0 .. 100 | 0 ; 100 ; 1 ; 33 ; 4 |
| `cat_process_network_latency_status` | BIGINT | 3.73% | 3 | 0 .. 3 | 3 ; 0 ; 2 |
| `cat_process_network_latency_weight` | DOUBLE | 3.73% | 2 | 0 .. 5 | 5 ; 0 |
| `cat_lookback_seconds` | DOUBLE | 3.73% | 1 | 86400 .. 86400 | 86400 |

Full table: `dict/data__store__fleet__extra__d3_perf_category__perf_category_daily.parquet.columns.csv`.

## Anything odd

- `cat_cpu_weight`: constant column (one distinct value, 3.7% null)
- `cat_lookback_seconds`: constant column (one distinct value, 3.7% null)
- `date` and `day` are identical in every row
- `cat_boot_time_weight` and `cat_logon_time_weight` are identical in every row
- `cat_wifi_signal_weight` and `cat_process_network_latency_weight` are identical in every row

## Schema variation between files

All files have the same column names and types.
