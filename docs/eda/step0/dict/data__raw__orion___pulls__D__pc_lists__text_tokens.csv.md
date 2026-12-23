# data__raw__orion___pulls__D__pc_lists__text_tokens.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__text_tokens.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.1 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists` (stem `text_tokens`)
- **Rows:** 1,440  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.9 s)

## What one row is

one row per `host` (distinct = rows = 1,440, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 1,440 | 1,440 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 1,440 | 0 | 9 | 9 | 93 / 140 / 274 | none |
| `last_day` | date | 2026-08-24 00:00:00 | 2026-10-21 00:00:00 | 1,440 | 0 | 9 | 9 | 97 / 139 / 264 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__text_tokens.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 1,440 |  | <id: 1,440 distinct> |
| `first_day` | DATE | 0.00% | 59 | 2026-08-24 .. 2026-10-21 | 2026-09-14 00:00:00 ; 2026-10-10 00:00:00 ; 2026-09-22 00:00:00 ; 2026-08-24 00:00:00 ; 2026-09-02 00:00:00 |
| `last_day` | DATE | 0.00% | 59 | 2026-08-24 .. 2026-10-21 | 2026-09-14 00:00:00 ; 2026-10-10 00:00:00 ; 2026-09-22 00:00:00 ; 2026-08-24 00:00:00 ; 2026-09-02 00:00:00 |
| `tickets` | BIGINT | 0.00% | 6 | 1 .. 94 | 1 ; 2 ; 5 ; 3 ; 94 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__text_tokens.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
