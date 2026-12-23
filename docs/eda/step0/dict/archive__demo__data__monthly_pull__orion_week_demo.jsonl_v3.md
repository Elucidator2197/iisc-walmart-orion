# archive__demo__data__monthly_pull__orion_week_demo.jsonl_v3

- **Source id:** `archive__demo__data__monthly_pull__orion_week_demo.jsonl_v3`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 0.3 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/orion_week_demo`
- **Rows:** 2,490  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.4 s)

## What one row is

one row per computer_name + load_date (day) (all 2,490 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,490 | 150 | 2,340 | no |
| computer_name + load_date (day) | 2,490 | 2,490 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 2,490 | 0 | 9 | 9 | 158 / 285 / 351 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v3.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-08-31 06:00:00 ; 2026-09-10 06:00:00 ; 2026-08-04 06:00:00 ; 2026-09-07 06:00:00 ; 2026-08-07 06:00:00 |
| `process_name` | VARCHAR | 0.00% | 4 |  | chrome.exe (657) ; teams.exe (640) ; explorer.exe (599) ; outlook.exe (594) |
| `crash_count` | BIGINT | 0.00% | 6 | 1 .. 6 | 2 ; 1 ; 3 ; 4 ; 6 |

Full table: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v3.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
