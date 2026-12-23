# archive__data_old__daily__extra__hygiene_checks_daily_summary.parquet

- **Source id:** `archive__data_old__daily__extra__hygiene_checks_daily_summary.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 9.5 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/hygiene_checks_daily_summary`
- **Rows:** 5,050,389  | **Columns:** 11
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.8 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + additional_data -> 5,050,389 rows, 4,820,246 distinct, 230,143 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 5,050,389 | 29,417 | 5,020,972 | no |
| computer_name + load_date (day) | 5,050,389 | 1,701,662 | 3,348,727 | no |
| computer_name + day (day) | 5,050,389 | 1,701,662 | 3,348,727 | no |
| host | 5,050,389 | 29,416 | 5,020,973 | no |
| host + load_date (day) | 5,050,389 | 1,701,637 | 3,348,752 | no |
| host + day (day) | 5,050,389 | 1,701,637 | 3,348,752 | no |
| computer_name + load_date (day) + check_type | 5,050,389 | 4,357,021 | 693,368 | no |
| computer_name + load_date (day) + pc_key | 5,050,389 | 1,701,662 | 3,348,727 | no |
| computer_name + load_date (day) + n_raw | 5,050,389 | 1,710,616 | 3,339,773 | no |
| computer_name + load_date (day) + pulls | 5,050,389 | 1,719,040 | 3,331,349 | no |
| computer_name + load_date (day) + day | 5,050,389 | 1,701,662 | 3,348,727 | no |
| computer_name + load_date (day) + additional_data | 5,050,389 | 4,820,246 | 230,143 | no |
| computer_name + load_date (day) + host | 5,050,389 | 1,701,662 | 3,348,727 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 1,671,220 keys appear more than once, 3,348,727 surplus rows; 0 of those keys have identical copies (same values), 1,671,220 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 5,050,389 | 0 | 14 | 14 | 2,273 / 405,649 / 547,757 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 5,050,389 | 0 | 14 | 14 | 2,273 / 405,649 / 547,757 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__hygiene_checks_daily_summary.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 5,050,389 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 29,417 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-08-29 ; 2026-09-30 ; 2026-09-03 ; 2026-07-31 ; 2026-07-28 |
| `computer_name` | VARCHAR | 0.00% | 29,417 |  | <id: 29,417 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-08-29 ; 2026-09-30 ; 2026-09-03 ; 2026-07-31 ; 2026-07-28 |
| `check_type` | VARCHAR | 20.94% | 3 |  | Hard Disk Failures (1,333,446) ; Hard Disk Bad Blocks (1,330,433) ; Hard Disk SMART Failures (1,328,968) |
| `status` | VARCHAR | 0.01% | 37 |  | <text: length min 6 / median 10 / max 326> |
| `status_message` | VARCHAR | 21.00% | 15 |  | <text: length min 0 / median 28 / max 39> |
| `additional_data` | VARCHAR | 8.18% | 287 |  | <string, 287 distinct; length 0/22/167> |
| `n_raw` | BIGINT | 0.00% | 7 | 1 .. 7 | 1 ; 2 ; 3 ; 4 ; 5 |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (2,389,333) ; backfill_extra (1,057,542) ; oct_extend (939,365) ; new_pcs (289,081) ; option_a+sep_incident_pull (222,051) |
| `pc_key` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |

Full table: `dict/archive__data_old__daily__extra__hygiene_checks_daily_summary.parquet.columns.csv`.

## Anything odd

- `status_message`: 0.1% blank strings (not null)
- `additional_data`: 8.2% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
