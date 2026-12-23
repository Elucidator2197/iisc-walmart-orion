# data__raw__orion__events_daily.jsonl_gz

- **Source id:** `data__raw__orion__events_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 38 (total 1,304.7 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/raw/orion/events_daily`
- **Rows (full data):** 87,321,504  | **Columns:** 19
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,369,403 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 45.9 s)

## What one row is

one row per computer_name + day (day) (all 4,369,403 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,369,403 | 22,416 | 4,346,987 | no |
| computer_name + day (day) | 4,369,403 | 4,369,403 | 0 | yes |
| host | 4,369,403 | 22,416 | 4,346,987 | no |
| host + day (day) | 4,369,403 | 4,369,403 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-05 00:00:00 | 2026-10-23 00:00:00 | 87,321,504 | None | 38 | 38 | 1,338,223 / 2,337,055 / 2,385,488 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__events_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_events | 87,321,504 | 38 | 2026-02-05 00:00:00 | 2026-10-23 00:00:00 | 448,365 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,416 |  | <id: 22,416 distinct> |
| `host` | VARCHAR | 0.00% | 22,416 |  | <id: 22,416 distinct> |
| `day` | DATE | 0.00% | 261 | 2026-02-05 .. 2026-10-23 | 2026-04-09 00:00:00 ; 2026-10-15 00:00:00 ; 2026-05-15 00:00:00 ; 2026-09-16 00:00:00 ; 2026-10-21 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 22,399 |  | <id: 22,399 distinct> |
| `serial` | VARCHAR | 0.00% | 21,716 |  | <id: 21,716 distinct> |
| `ev_process_network_latency` | BIGINT | 0.00% | 1,396 | 0 .. 2406 | 0 ; 21 ; 2 ; 7 ; 1 |
| `ev_app_crash` | BIGINT | 0.00% | 1,200 | 0 .. 1992 | 1 ; 0 ; 240 ; 15 ; 10 |
| `ev_memory` | BIGINT | 0.00% | 404 | 0 .. 484 | 0 ; 10 ; 9 ; 2 ; 208 |
| `ev_wifi_signal` | BIGINT | 0.00% | 148 | 0 .. 153 | 0 ; 20 ; 6 ; 1 ; 3 |
| `ev_network_outage` | BIGINT | 0.00% | 117 | 0 .. 126 | 1 ; 0 ; 2 ; 4 ; 5 |
| `ev_cpu` | BIGINT | 0.00% | 129 | 0 .. 225 | 10 ; 0 ; 2 ; 1 ; 3 |
| `ev_disk_capacity` | BIGINT | 0.00% | 236 | 0 .. 687 | 0 ; 4 ; 1 ; 6 ; 8 |
| `ev_disk_latency` | BIGINT | 0.00% | 471 | 0 .. 594 | 0 ; 1 ; 114 ; 43 ; 3 |
| `ev_boot_time` | BIGINT | 0.00% | 23 | 0 .. 165 | 0 ; 2 ; 1 ; 3 ; 4 |
| `ev_logon_time` | BIGINT | 0.00% | 17 | 0 .. 18 | 0 ; 1 ; 2 ; 3 ; 5 |
| `ev_system_crash` | BIGINT | 0.00% | 38 | 0 .. 69 | 0 ; 1 ; 5 ; 2 ; 6 |
| `ev_no_results` | BIGINT | 0.00% | 95 | 0 .. 146 | 8 ; 9 ; 10 ; 11 ; 7 |
| `ev_other_text` | BIGINT | 0.00% | 65 | 0 .. 550 | 0 ; 1 ; 11 ; 10 ; 2 |
| `ev_rows` | BIGINT | 0.00% | 1,569 | 1 .. 2467 | 20 ; 41 ; 251 ; 32 ; 19 |

Full table: `dict/data__raw__orion__events_daily.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name` and `host` are identical in every row
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
