# data__raw__orion___pulls__D__pc_lists__text_pcs.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__text_pcs.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.1 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists` (stem `text_pcs`)
- **Rows:** 996  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.0 s)

## What one row is

one row per `host` (distinct = rows = 996, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 996 | 996 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `end_day` (primary) | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 996 | 0 | 9 | 9 | 46 / 104 / 177 | none |
| `first_mention_day` | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 996 | 0 | 9 | 9 | 43 / 103 / 186 | none |
| `last_mention_day` | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 996 | 0 | 9 | 9 | 46 / 104 / 177 | none |
| `start_day` | date | 2026-07-25 00:00:00 | 2026-09-21 00:00:00 | 996 | 0 | 10 | 10 | 12 / 100 / 159 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__text_pcs.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 996 |  | <id: 996 distinct> |
| `first_mention_day` | DATE | 0.00% | 59 | 2026-08-24 .. 2026-10-21 | 2026-09-11 00:00:00 ; 2026-09-13 00:00:00 ; 2026-09-19 00:00:00 ; 2026-10-20 00:00:00 ; 2026-09-01 00:00:00 |
| `last_mention_day` | DATE | 0.00% | 59 | 2026-08-24 .. 2026-10-21 | 2026-09-11 00:00:00 ; 2026-09-13 00:00:00 ; 2026-09-19 00:00:00 ; 2026-10-20 00:00:00 ; 2026-09-01 00:00:00 |
| `tickets_naming_it` | BIGINT | 0.00% | 5 | 1 .. 5 | 1 ; 3 ; 2 ; 5 ; 4 |
| `start_day` | DATE | 0.00% | 59 | 2026-07-25 .. 2026-09-21 | 2026-08-12 00:00:00 ; 2026-08-14 00:00:00 ; 2026-08-20 00:00:00 ; 2026-09-20 00:00:00 ; 2026-08-02 00:00:00 |
| `end_day` | DATE | 0.00% | 59 | 2026-08-24 .. 2026-10-21 | 2026-09-11 00:00:00 ; 2026-09-13 00:00:00 ; 2026-09-19 00:00:00 ; 2026-10-20 00:00:00 ; 2026-09-01 00:00:00 |
| `group` | VARCHAR | 0.00% | 1 |  | C (996) |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__text_pcs.csv.columns.csv`.

## Anything odd

- `group`: constant column (one distinct value, 0.0% null)
- `last_mention_day` and `end_day` are identical in every row
