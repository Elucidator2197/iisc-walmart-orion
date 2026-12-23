# data__raw__orion___pulls__D__pc_lists__backfill_extra__missing_runs.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__backfill_extra__missing_runs.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.9 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists/backfill_extra` (stem `missing_runs`)
- **Rows:** 16,753  | **Columns:** 4
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.9 s)

## What one row is

one row per pc_key + from_day (day) (all 16,753 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 16,753 | 15,769 | 984 | no |
| pc_key + from_day (day) | 16,753 | 16,753 | 0 | yes |
| pc_key + to_day (day) | 16,753 | 16,753 | 0 | yes |
| host | 16,753 | 15,769 | 984 | no |
| host + from_day (day) | 16,753 | 16,753 | 0 | yes |
| host + to_day (day) | 16,753 | 16,753 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `from_day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,753 | 0 | 11 | 11 | 23 / 430 / 5,668 | none |
| `to_day` | date | 2026-07-29 00:00:00 | 2026-10-07 00:00:00 | 16,753 | 0 | 11 | 11 | 3 / 240 / 8,021 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__missing_runs.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 15,769 |  | <id: 15,769 distinct> |
| `host` | VARCHAR | 0.00% | 15,769 |  | <id: 15,769 distinct> |
| `from_day` | DATE | 0.00% | 73 | 2026-07-27 .. 2026-10-07 | 2026-08-19 00:00:00 ; 2026-07-29 00:00:00 ; 2026-09-04 00:00:00 ; 2026-09-07 00:00:00 ; 2026-08-31 00:00:00 |
| `to_day` | DATE | 0.00% | 65 | 2026-07-29 .. 2026-10-07 | 2026-08-21 00:00:00 ; 2026-08-25 00:00:00 ; 2026-10-01 00:00:00 ; 2026-10-04 00:00:00 ; 2026-09-27 00:00:00 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__missing_runs.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
