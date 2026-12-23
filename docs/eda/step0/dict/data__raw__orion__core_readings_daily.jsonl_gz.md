# data__raw__orion__core_readings_daily.jsonl_gz

- **Source id:** `data__raw__orion__core_readings_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 101 (total 1,472.1 MB on disk); first/last modified 2026-10-23 / 2026-10-24
- **Location:** `data/raw/orion/core_readings_daily`
- **Rows (full data):** 97,213,297  | **Columns:** 17
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,878,548 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 109.0 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) -> 4,878,548 rows, 4,876,537 distinct, 2,011 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,878,548 | 34,914 | 4,843,634 | no |
| computer_name + load_date (day) | 4,878,548 | 4,876,537 | 2,011 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **2,011** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 2,011 keys appear more than once, 2,011 surplus rows; 2,011 of those keys have identical copies (same values), 0 have differing values; 2,011 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2025-09-08 00:00:00 | 2026-10-23 00:00:00 | 97,213,297 | None | 59 | 47 | 661,623 / 2,286,457 / 2,364,846 | 2026-W31, 2026-W32, 2026-W33, 2026-W34, 2026-W35, 2026-W36, 2026-W37, 2026-W38, 2026-W39, 2026-W40, 2026-W41, 2026-W42 |

Rows per ISO week for every date column: `dict/data__raw__orion__core_readings_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| older_readings | 38,613,264 | 21 | 2025-09-08 00:00:00 | 2026-01-31 00:00:00 | 549,159 |
| fleet_history | 27,661,074 | 13 | 2026-05-01 00:00:00 | 2026-07-26 00:00:00 | 350,021 |
| fleet_history_2 | 26,387,855 | 14 | 2026-02-01 00:00:00 | 2026-04-30 00:00:00 | 318,127 |
| retired_pcs | 3,250,887 | 26 | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 46,421 |
| newest_readings | 661,623 | 1 | 2026-10-22 00:00:00 | 2026-10-23 00:00:00 | 331,934 |
| retired_mac_other | 638,594 | 26 | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 7,823 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 34,914 |  | <id: 34,914 distinct> |
| `load_date` | DATE | 0.00% | 324 | 2025-09-08 .. 2026-10-23 | 2026-03-31 00:00:00 ; 2026-07-04 00:00:00 ; 2026-04-06 00:00:00 ; 2026-04-01 00:00:00 ; 2025-10-27 00:00:00 |
| `perf_score` | DOUBLE | 3.19% | 73 | 2 .. 100 | 91 ; 98 ; 86 ; 81 ; 71 |
| `cpu_util` | DOUBLE | 43.58% | 111 | 0 .. 158 | 12 ; 4 ; 15 ; 21 ; 58 |
| `cpu_kernel` | DOUBLE | 43.59% | 83 | 0 .. 100 | 7 ; 2 ; 10 ; 12 ; 32 |
| `cpu_queue` | DOUBLE | 99.42% | 114 | 0 .. 314 | 3 ; 0 ; 1 ; 2 ; 7 |
| `mem_util` | DOUBLE | 43.72% | 94 | 2 .. 99 | 54 ; 47 ; 79 ; 32 ; 52 |
| `mem_pressure` | DOUBLE | 96.32% | 1,920 | 0 .. 9928 | 85 ; 152 ; 84 ; 0 ; 35 |
| `disk_pct` | DOUBLE | 0.05% | 100 | 1 .. 100 | 40 ; 28 ; 88 ; 75 ; 83 |
| `disk_free` | DOUBLE | 0.05% | 2,088 | 1 .. 9995 | 286 ; 169 ; 28 ; 57 ; 39 |
| `uptime` | DOUBLE | 0.05% | 708 | 0.5 .. 3819 | 11 ; 2 ; 3 ; 1 ; 9 |
| `event_total` | DOUBLE | 0.00% | 1,192 | 0 .. 1154 | 19 ; 2.5 ; 406.5 ; 24.5 ; 68.5 |
| `event_netlat` | DOUBLE | 0.00% | 11 | 0 .. 500 | 12 ; 2.5 ; 399.5 ; 22 ; 7 |
| `event_appcrash` | DOUBLE | 0.00% | 11 | 0 .. 500 | 0 ; 39.5 ; 22 ; 2.5 ; 249.5 |
| `event_mem` | DOUBLE | 0.00% | 10 | 0 .. 399.5 | 0 ; 22 ; 2.5 ; 7 ; 12 |
| `event_netoutage` | DOUBLE | 0.00% | 8 | 0 .. 149.5 | 0 ; 2.5 ; 7 ; 12 ; 22 |
| `crash_count` | DOUBLE | 0.00% | 2,266 | 0 .. 39467 | 0 ; 49 ; 48 ; 15 ; 1 |

Full table: `dict/data__raw__orion__core_readings_daily.jsonl_gz.columns.csv`.

## Anything odd

- `cpu_util`: max 158 is above 100 in a percentage-named column
- date column `load_date`: 12 ISO weeks between first and last have no rows
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
