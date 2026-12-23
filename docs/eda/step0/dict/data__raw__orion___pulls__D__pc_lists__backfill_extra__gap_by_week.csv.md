# data__raw__orion___pulls__D__pc_lists__backfill_extra__gap_by_week.csv

- **Source id:** `data__raw__orion___pulls__D__pc_lists__backfill_extra__gap_by_week.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 1 (total 0.0 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `data/raw/orion/_pulls/<D>/pc_lists/backfill_extra` (stem `gap_by_week`)
- **Rows:** 7  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.4 s)

## What one row is

one row per `week` (distinct = rows = 7, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| week | 7 | 7 | 0 | yes |
| complete | 7 | 7 | 0 | yes |
| no extra rows at all | 7 | 7 | 0 | yes |
| examples | 7 | 7 | 0 | yes |
| pcs_to_pull | 7 | 7 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W35 | 2026-W41 | 7 | 0 | 7 | 7 | 1 / 1 / 1 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__gap_by_week.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `week` | VARCHAR | 0.00% | 7 |  | 2026-W35 (1) ; 2026-W36 (1) ; 2026-W37 (1) ; 2026-W38 (1) ; 2026-W39 (1) |
| `complete` | BIGINT | 0.00% | 7 | 1209 .. 8501 | 2675 ; 6998 ; 1329 ; 3224 ; 2024 |
| `no extra rows at all` | BIGINT | 0.00% | 7 | 180 .. 8115 | 254 ; 7595 ; 2175 ; 273 ; 180 |
| `partly covered` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `examples` | BIGINT | 0.00% | 7 | 2205 .. 16616 | 2929 ; 14593 ; 3504 ; 3497 ; 2205 |
| `pcs_to_pull` | BIGINT | 0.00% | 7 | 181 .. 8115 | 254 ; 7595 ; 2175 ; 273 ; 181 |

Full table: `dict/data__raw__orion___pulls__D__pc_lists__backfill_extra__gap_by_week.csv.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
