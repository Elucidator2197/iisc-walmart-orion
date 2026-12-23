# data__raw__orion___pulls__D__pc_lists__new_pcs.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__new_pcs.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.2 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists` (stem `new_pcs`)
- **Rows:** 3,221  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per `pc_key` (distinct = rows = 3,221, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 3,221 | 3,221 | 0 | yes |
| host | 3,221 | 3,221 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `end_day` (primary) | date | 2026-10-21 00:00:00 | 2026-10-21 00:00:00 | 3,221 | 0 | 1 | 1 | 3,221 / 3,221 / 3,221 | none |
| `first_ticket_day` | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 3,221 | 0 | 9 | 6 | 1 / 777 / 1,450 | 2026-W38, 2026-W39, 2026-W40 |
| `start_day` | date | 2026-07-25 00:00:00 | 2026-09-21 00:00:00 | 3,221 | 0 | 10 | 7 | 1 / 236 / 1,369 | 2026-W31, 2026-W34, 2026-W35 |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__new_pcs.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 3,221 |  | <id: 3,221 distinct> |
| `host` | VARCHAR | 0.00% | 3,221 |  | <id: 3,221 distinct> |
| `first_ticket_day` | DATE | 0.00% | 17 | 2026-08-24 .. 2026-10-21 | 2026-10-13 00:00:00 ; 2026-10-21 00:00:00 ; 2026-09-13 00:00:00 ; 2026-10-16 00:00:00 ; 2026-10-14 00:00:00 |
| `start_day` | DATE | 0.00% | 17 | 2026-07-25 .. 2026-09-21 | 2026-09-13 00:00:00 ; 2026-09-21 00:00:00 ; 2026-08-14 00:00:00 ; 2026-09-16 00:00:00 ; 2026-09-14 00:00:00 |
| `end_day` | DATE | 0.00% | 1 | 2026-10-21 .. 2026-10-21 | 2026-10-21 00:00:00 |
| `tickets_in_new_set` | BIGINT | 0.00% | 6 | 1 .. 6 | 1 ; 2 ; 4 ; 3 ; 6 |
| `group` | VARCHAR | 0.00% | 1 |  | B (3,221) |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__new_pcs.csv.columns.csv`.

## Anything odd

- `end_day`: constant column (one distinct value, 0.0% null)
- `group`: constant column (one distinct value, 0.0% null)
- date column `first_ticket_day`: 3 ISO weeks between first and last have no rows
- date column `start_day`: 3 ISO weeks between first and last have no rows
