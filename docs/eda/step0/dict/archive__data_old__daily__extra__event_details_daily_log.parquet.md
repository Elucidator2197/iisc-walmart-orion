# archive__data_old__daily__extra__event_details_daily_log.parquet

- **Source id:** `archive__data_old__daily__extra__event_details_daily_log.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 45 (total 1,016.8 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/event_details_daily_log`
- **Rows (full data):** 82,087,563  | **Columns:** 11
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,313,082 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 23.0 s)

## What one row is

no tested key is unique. Closest: end_time_utc + day (day) + pc_key -> 3,544,617 rows, 2,679,218 distinct, 865,399 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 4,313,082 | 1,832 | 4,311,250 | no |
| host + day (day) | 4,313,082 | 74,411 | 4,238,671 | no |
| host + first_load_date (day) | 4,313,082 | 71,876 | 4,241,206 | no |
| pc_key | 4,313,082 | 1,832 | 4,311,250 | no |
| pc_key + day (day) | 4,313,082 | 74,411 | 4,238,671 | no |
| pc_key + first_load_date (day) | 4,313,082 | 71,876 | 4,241,206 | no |
| start_time_utc | 4,313,074 | 2,645,510 | 1,667,564 | no |
| start_time_utc + day (day) | 4,313,074 | 2,645,676 | 1,667,398 | no |
| start_time_utc + first_load_date (day) | 4,313,074 | 2,707,412 | 1,605,662 | no |
| end_time_utc | 3,544,617 | 2,151,319 | 1,393,298 | no |
| end_time_utc + day (day) | 3,544,617 | 2,171,274 | 1,373,343 | no |
| end_time_utc + first_load_date (day) | 3,544,617 | 2,164,459 | 1,380,158 | no |
| end_time_utc + day (day) + event_category | 3,544,617 | 2,382,869 | 1,161,748 | no |
| end_time_utc + day (day) + pc_key | 3,544,617 | 2,679,218 | 865,399 | no |
| end_time_utc + day (day) + pulls | 3,544,617 | 2,280,670 | 1,263,947 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on end_time_utc + day (day): 664,374 keys appear more than once, 1,373,343 surplus rows; 0 of those keys have identical copies (same values), 664,374 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | str | 2025-09-07 00:00:00 | 2026-10-21 00:00:00 | 82,087,563 | None | 60 | 45 | 1 / 22 / 9,268,527 | 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W43, 2025-W45, 2025-W48, 2025-W49, 2025-W51, 2025-W52, 2026-W01, 2026-W03, 2026-W05, 2026-W06, 2026-W11 |
| `first_load_date` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 82,087,563 | None | 14 | 14 | 45,501 / 6,274,449 / 9,689,163 | none |
| `last_load_date` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 82,087,563 | None | 14 | 14 | 37,811 / 6,201,517 / 9,643,632 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__event_details_daily_log.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 82,087,563 | 45 | 2025-09-07 00:00:00 | 2026-10-21 00:00:00 | 37,014 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 1,832 |  | <id: 1,832 distinct> |
| `day` | VARCHAR | 0.00% | 122 |  | 2026-09-08 ; 2026-10-14 ; 2026-09-21 ; 2026-09-03 ; 2026-09-16 |
| `event_category` | VARCHAR | 0.00% | 363 |  | <string, 363 distinct; length 3/23/249> |
| `start_time_utc` | VARCHAR | 0.03% | 2,645,510 |  | <id: 2,645,510 distinct> |
| `end_time_utc` | VARCHAR | 17.84% | 2,151,319 |  | <id: 2,151,319 distinct> |
| `event_evidence` | VARCHAR | 19.33% | 444,634 |  | <text: length min 0 / median 23 / max 569> |
| `n_raw` | BIGINT | 0.00% | 772 | 1 .. 2214 | 1 ; 3 ; 2 ; 4 ; 12 |
| `first_load_date` | VARCHAR | 0.00% | 89 |  | 2026-09-08 ; 2026-10-15 ; 2026-09-21 ; 2026-09-04 ; 2026-09-16 |
| `last_load_date` | VARCHAR | 0.00% | 89 |  | 2026-09-08 ; 2026-10-15 ; 2026-09-21 ; 2026-09-06 ; 2026-09-16 |
| `pulls` | VARCHAR | 0.00% | 10 |  | option_a (2,198,588) ; oct_extend (848,611) ; backfill_extra (768,457) ; option_a+sep_incident_pull (187,889) ; new_pcs (183,773) |
| `pc_key` | VARCHAR | 0.00% | 1,832 |  | <id: 1,832 distinct> |

Full table: `dict/archive__data_old__daily__extra__event_details_daily_log.parquet.columns.csv`.

## Anything odd

- `start_time_utc`: 0.0% blank strings (not null)
- `end_time_utc`: 0.0% blank strings (not null)
- `event_evidence`: 1.5% blank strings (not null)
- date column `day`: 15 ISO weeks between first and last have no rows
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

All files have the same column names and types.
