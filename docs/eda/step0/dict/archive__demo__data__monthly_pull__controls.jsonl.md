# archive__demo__data__monthly_pull__controls.jsonl

- **Source id:** `archive__demo__data__monthly_pull__controls.jsonl`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 2.2 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/controls`
- **Rows:** 8,287  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.7 s)

## What one row is

one row per computer_name + load_date (day) (all 8,287 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,287 | 150 | 8,137 | no |
| computer_name + load_date (day) | 8,287 | 8,287 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 8,287 | 0 | 9 | 9 | 562 / 965 / 977 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__controls.jsonl.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-09-06 06:00:00 ; 2026-09-17 06:00:00 ; 2026-09-03 06:00:00 ; 2026-09-04 06:00:00 ; 2026-08-13 06:00:00 |
| `performance_overall_score` | DOUBLE | 0.00% | 314 | 57.4 .. 96.2 | 69.1 ; 73.9 ; 75.4 ; 79.6 ; 72.9 |
| `avg_cpu_utilization` | VARCHAR | 0.00% | 50 |  | <string, 50 distinct; length 2/3/3> |
| `avg_cpu_kernel_utilization` | DOUBLE | 0.00% | 120 | 0.2 .. 12.6 | 6.3 ; 6.4 ; 5.5 ; 7.5 ; 4.8 |
| `avg_cpu_queue_length` | DOUBLE | 0.00% | 313 | 0 .. 3.46 | 1.86 ; 1.1 ; 0.12 ; 1.29 ; 2.11 |
| `avg_memory_utilization` | VARCHAR | 0.00% | 58 |  | <string, 58 distinct; length 3/3/3> |
| `memory_pressure_avg` | DOUBLE | 0.00% | 590 | 0.183 .. 0.892 | 0.515 ; 0.586 ; 0.453 ; 0.684 ; 0.622 |

Full table: `dict/archive__demo__data__monthly_pull__controls.jsonl.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
