# archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4

- **Source id:** `archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 1.9 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/orion_week_demo`
- **Rows:** 13,938  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per computer_name + load_date (day) + event_category (all 13,938 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 13,938 | 150 | 13,788 | no |
| computer_name + load_date (day) | 13,938 | 7,389 | 6,549 | no |
| computer_name + load_date (day) + event_match_count | 13,938 | 7,519 | 6,419 | no |
| computer_name + load_date (day) + event_category | 13,938 | 13,938 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 4,646 keys appear more than once, 6,549 surplus rows; 0 of those keys have identical copies (same values), 4,646 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 13,938 | 0 | 9 | 9 | 910 / 1,625 / 1,689 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-07-20 06:00:00 ; 2026-09-12 06:00:00 ; 2026-08-22 06:00:00 ; 2026-08-31 06:00:00 ; 2026-09-10 06:00:00 |
| `event_category` | VARCHAR | 0.00% | 4 |  | NetLat (5,175) ; AppCrash (3,613) ; Mem (3,455) ; NetOutage (1,695) |
| `event_match_count` | VARCHAR | 0.00% | 2 |  | 1-4 (13,783) ; 5-19 (155) |

Full table: `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
