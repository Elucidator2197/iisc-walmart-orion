# data__raw__orion___pulls__D__pc_lists__resolved_machines.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__resolved_machines.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.6 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists` (stem `resolved_machines`)
- **Rows:** 9,120  | **Columns:** 5
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.1 s)

## What one row is

one row per exact + last_day (day) + serial (all 9,120 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 9,120 | 7,349 | 1,771 | no |
| host + first_day (day) | 9,120 | 8,170 | 950 | no |
| host + last_day (day) | 9,120 | 8,189 | 931 | no |
| serial | 9,119 | 6,445 | 2,674 | no |
| serial + first_day (day) | 9,119 | 7,380 | 1,739 | no |
| serial + last_day (day) | 9,119 | 7,376 | 1,743 | no |
| exact | 9,120 | 7,928 | 1,192 | no |
| exact + first_day (day) | 9,120 | 8,194 | 926 | no |
| exact + last_day (day) | 9,120 | 8,217 | 903 | no |
| exact + last_day (day) + first_day | 9,120 | 8,694 | 426 | no |
| exact + last_day (day) + serial | 9,120 | 9,120 | 0 | yes |
| exact + last_day (day) + host | 9,120 | 8,217 | 903 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on exact + last_day (day): 126 keys appear more than once, 903 surplus rows; 0 of those keys have identical copies (same values), 126 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 9,120 | 0 | 13 | 13 | 132 / 261 / 5,827 | none |
| `last_day` | date | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 9,120 | 0 | 13 | 13 | 181 / 248 / 5,970 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__resolved_machines.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `exact` | VARCHAR | 0.00% | 7,928 |  | <id: 7,928 distinct> |
| `host` | VARCHAR | 0.00% | 7,349 |  | <id: 7,349 distinct> |
| `serial` | VARCHAR | 0.01% | 6,445 |  | <id: 6,445 distinct> |
| `first_day` | DATE | 0.00% | 87 | 2026-07-27 .. 2026-10-21 | 2026-07-28 00:00:00 ; 2026-08-06 00:00:00 ; 2026-07-27 00:00:00 ; 2026-08-01 00:00:00 ; 2026-08-21 00:00:00 |
| `last_day` | DATE | 0.00% | 87 | 2026-07-27 .. 2026-10-21 | 2026-10-06 00:00:00 ; 2026-08-06 00:00:00 ; 2026-09-28 00:00:00 ; 2026-10-21 00:00:00 ; 2026-09-17 00:00:00 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__resolved_machines.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
