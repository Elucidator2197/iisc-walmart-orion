# archive__demo__data__monthly_pull__orion_week_demo.jsonl

- **Source id:** `archive__demo__data__monthly_pull__orion_week_demo.jsonl`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 2.2 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/orion_week_demo`
- **Rows:** 8,306  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per computer_name + load_date (day) (all 8,306 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,306 | 150 | 8,156 | no |
| computer_name + load_date (day) | 8,306 | 8,306 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 8,306 | 0 | 9 | 9 | 553 / 965 / 988 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-08-28 06:00:00 ; 2026-08-26 06:00:00 ; 2026-08-14 06:00:00 ; 2026-08-06 06:00:00 ; 2026-08-20 06:00:00 |
| `performance_overall_score` | DOUBLE | 0.00% | 333 | 52.3 .. 94.4 | 67.3 ; 69.6 ; 74.2 ; 67.7 ; 76.9 |
| `avg_cpu_utilization` | VARCHAR | 0.00% | 52 |  | <string, 52 distinct; length 2/3/3> |
| `avg_cpu_kernel_utilization` | DOUBLE | 0.00% | 126 | 0.2 .. 13 | 8.9 ; 6.3 ; 6.2 ; 7 ; 7.3 |
| `avg_cpu_queue_length` | DOUBLE | 0.00% | 343 | 0 .. 4.68 | 1.86 ; 1.56 ; 1.36 ; 0.76 ; 1.43 |
| `avg_memory_utilization` | VARCHAR | 0.00% | 59 |  | <string, 59 distinct; length 3/3/3> |
| `memory_pressure_avg` | DOUBLE | 0.00% | 591 | 0.197 .. 0.911 | 0.514 ; 0.512 ; 0.537 ; 0.625 ; 0.416 |

Full table: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
