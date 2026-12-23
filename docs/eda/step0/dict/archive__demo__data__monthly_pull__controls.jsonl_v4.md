# archive__demo__data__monthly_pull__controls.jsonl_v4

- **Source id:** `archive__demo__data__monthly_pull__controls.jsonl_v4`  | **zone:** archive (ARCHIVE/old)  | **format:** jsonl (.jsonl)
- **Files:** 1 (total 1.7 MB on disk); first/last modified 2026-10-11 / 2026-10-11
- **Location:** `_archive/demo/data/monthly_pull/controls`
- **Rows:** 13,116  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per computer_name + load_date (day) + event_category (all 13,116 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 13,116 | 150 | 12,966 | no |
| computer_name + load_date (day) | 13,116 | 7,245 | 5,871 | no |
| computer_name + load_date (day) + event_match_count | 13,116 | 7,286 | 5,830 | no |
| computer_name + load_date (day) + event_category | 13,116 | 13,116 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 4,344 keys appear more than once, 5,871 surplus rows; 0 of those keys have identical copies (same values), 4,344 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-20 06:00:00 | 2026-09-17 06:00:00 | 13,116 | 0 | 9 | 9 | 879 / 1,540 / 1,582 | none |

Rows per ISO week for every date column: `dict/archive__demo__data__monthly_pull__controls.jsonl_v4.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 150 |  | <id: 150 distinct> |
| `load_date` | TIMESTAMP | 0.00% | 60 | 2026-07-20 06:00:00 .. 2026-09-17 06:00:00 | 2026-08-15 06:00:00 ; 2026-08-27 06:00:00 ; 2026-09-03 06:00:00 ; 2026-09-16 06:00:00 ; 2026-08-24 06:00:00 |
| `event_category` | VARCHAR | 0.00% | 4 |  | NetLat (5,160) ; Mem (3,245) ; AppCrash (3,196) ; NetOutage (1,515) |
| `event_match_count` | VARCHAR | 0.00% | 2 |  | 1-4 (13,063) ; 5-19 (53) |

Full table: `dict/archive__demo__data__monthly_pull__controls.jsonl_v4.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
