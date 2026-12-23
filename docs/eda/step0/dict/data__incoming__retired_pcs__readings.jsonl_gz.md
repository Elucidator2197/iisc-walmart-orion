# data__incoming__retired_pcs__readings.jsonl_gz

- **Source id:** `data__incoming__retired_pcs__readings.jsonl_gz`  | **zone:** incoming  | **format:** jsonl (.jsonl.gz)
- **Files:** 26 (total 48.5 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming/retired_pcs/readings`
- **Rows:** 3,250,887  | **Columns:** 17
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 23.5 s)

## What one row is

one row per computer_name + load_date (day) (all 3,250,887 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 3,250,887 | 46,421 | 3,204,466 | no |
| computer_name + load_date (day) | 3,250,887 | 3,250,887 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 3,250,887 | 0 | 26 | 26 | 10,998 / 130,693 / 218,579 | none |

Rows per ISO week for every date column: `dict/data__incoming__retired_pcs__readings.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| core_readings_<W> | 3,250,887 | 26 | 2026-02-01 00:00:00 | 2026-07-26 00:00:00 | 46,421 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 46,421 |  | <id: 46,421 distinct> |
| `load_date` | DATE | 0.00% | 176 | 2026-02-01 .. 2026-07-26 | 2026-04-14 00:00:00 ; 2026-06-12 00:00:00 ; 2026-02-07 00:00:00 ; 2026-02-14 00:00:00 ; 2026-04-01 00:00:00 |
| `perf_score` | DOUBLE | 5.85% | 74 | 2 .. 100 | 76 ; 100 ; 72 ; 83 ; 93 |
| `cpu_util` | DOUBLE | 9.24% | 118 | 0 .. 138 | 38 ; 1 ; 35 ; 37 ; 20 |
| `cpu_kernel` | DOUBLE | 9.50% | 90 | 0 .. 97 | 18 ; 0 ; 20 ; 23 ; 12 |
| `cpu_queue` | JSON | 100.00% | 0 |  | <nested> |
| `mem_util` | DOUBLE | 9.40% | 97 | 2 .. 99 | 85 ; 32 ; 82 ; 78 ; 73 |
| `mem_pressure` | JSON | 100.00% | 0 |  | <nested> |
| `disk_pct` | DOUBLE | 0.12% | 99 | 2 .. 100 | 73 ; 21 ; 89 ; 65 ; 31 |
| `disk_free` | DOUBLE | 0.11% | 1,066 | 1 .. 1023 | 64 ; 187 ; 26 ; 83 ; 326 |
| `uptime` | DOUBLE | 0.12% | 805 | 0.5 .. 3819 | 0.5 ; 9 ; 2 ; 1 ; 4 |
| `event_total` | DOUBLE | 0.00% | 842 | 0 .. 1166 | 17 ; 74.5 ; 26.5 ; 7.5 ; 5 |
| `event_netlat` | DOUBLE | 0.00% | 11 | 0 .. 500 | 0 ; 2.5 ; 149.5 ; 39.5 ; 12 |
| `event_appcrash` | DOUBLE | 0.00% | 11 | 0 .. 500 | 2.5 ; 74.5 ; 0 ; 7 ; 249.5 |
| `event_mem` | DOUBLE | 0.00% | 10 | 0 .. 399.5 | 12 ; 0 ; 2.5 ; 39.5 ; 22 |
| `event_netoutage` | DOUBLE | 0.00% | 8 | 0 .. 149.5 | 0 ; 2.5 ; 39.5 ; 7 ; 12 |
| `crash_count` | DOUBLE | 0.00% | 1,863 | 0 .. 51888 | 1 ; 67 ; 0 ; 3 ; 2 |

Full table: `dict/data__incoming__retired_pcs__readings.jsonl_gz.columns.csv`.

## Anything odd

- `cpu_util`: max 138 is above 100 in a percentage-named column
- `cpu_queue`: all values empty (null)
- `mem_pressure`: all values empty (null)
