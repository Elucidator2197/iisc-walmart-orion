# archive__demo__data__monthly_pull__controls.jsonl_v3

- **Source id:** `archive__demo__data__monthly_pull__controls.jsonl_v3`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 0.3 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/controls`
- **Rows:** 2,121  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.5 s)

## What one row is

one row per computer_name + load_date (day) (all 2,121 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,121 | 150 | 1,971 | no |
| computer_name + load_date (day) | 2,121 | 2,121 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 2,121 | 0 | 9 | 9 | 130 / 243 / 275 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__controls.jsonl_v3.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-08-06 06:00:00 ; 2026-09-11 06:00:00 ; 2026-09-09 06:00:00 ; 2026-07-24 06:00:00 ; 2026-08-19 06:00:00 |
| `process_name` | VARCHAR | 0.00% | 4 |  | teams.exe (556) ; explorer.exe (536) ; chrome.exe (524) ; outlook.exe (505) |
| `crash_count` | BIGINT | 0.00% | 4 | 1 .. 4 | 1 ; 2 ; 4 ; 3 |

Full table: `dict/archive__demo__data__monthly_pull__controls.jsonl_v3.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
