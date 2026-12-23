# archive__data_old__daily__extra__installed_application_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__installed_application_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 233.7 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/installed_application_daily_detail`
- **Rows:** 53,777,622  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 16.9 s)

## What one row is

no tested key is unique. Closest: pc_key + first_seen (day) + application_version -> 53,717,191 rows, 38,650,516 distinct, 15,066,675 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 53,777,622 | 36,513 | 53,741,109 | no |
| host + first_seen (day) | 53,777,622 | 1,175,263 | 52,602,359 | no |
| host + last_seen (day) | 53,777,622 | 1,138,025 | 52,639,597 | no |
| pc_key | 53,717,191 | 36,440 | 53,680,751 | no |
| pc_key + first_seen (day) | 53,717,191 | 1,174,829 | 52,542,362 | no |
| pc_key + last_seen (day) | 53,717,191 | 1,137,591 | 52,579,600 | no |
| application_version | 53,777,622 | 34,433 | 53,743,189 | no |
| application_version + first_seen (day) | 53,777,622 | 516,640 | 53,260,982 | no |
| application_version + last_seen (day) | 53,777,622 | 505,753 | 53,271,869 | no |
| application_vendor | 53,777,622 | 14,555 | 53,763,067 | no |
| application_vendor + first_seen (day) | 53,777,622 | 179,700 | 53,597,922 | no |
| application_vendor + last_seen (day) | 53,777,622 | 170,280 | 53,607,342 | no |
| pc_key + first_seen (day) + application_vendor | 53,717,191 | 10,053,055 | 43,664,136 | no |
| pc_key + first_seen (day) + application_version | 53,717,191 | 38,650,516 | 15,066,675 | no |
| pc_key + first_seen (day) + days_seen | 53,717,191 | 2,412,901 | 51,304,290 | no |
| pc_key + first_seen (day) + pulls | 53,717,191 | 1,243,910 | 52,473,281 | no |
| pc_key + first_seen (day) + n_raw | 53,717,191 | 1,194,381 | 52,522,810 | no |
| pc_key + first_seen (day) + last_seen | 53,717,191 | 2,353,826 | 51,363,365 | no |
| pc_key + first_seen (day) + host | 53,717,191 | 1,174,829 | 52,542,362 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on pc_key + first_seen (day): 991,244 keys appear more than once, 52,542,362 surplus rows; 0 of those keys have identical copies (same values), 991,244 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_seen` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 53,777,622 | 0 | 14 | 14 | 129,525 / 3,264,373 / 7,394,017 | none |
| `last_seen` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 53,777,622 | 0 | 14 | 14 | 129,525 / 3,264,373 / 7,394,017 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__installed_application_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 53,777,622 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 36,513 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `application_name` | VARCHAR | 0.00% | 26,907 |  | <text: length min 1 / median 21 / max 370> |
| `application_version` | VARCHAR | 1.82% | 34,433 |  | <id: 34,433 distinct> |
| `application_vendor` | VARCHAR | 0.00% | 14,555 |  | <id: 14,555 distinct> |
| `first_seen` | VARCHAR | 0.00% | 89 |  | 2026-09-07 ; 2026-09-17 ; 2026-09-21 ; 2026-08-03 ; 2026-09-28 |
| `last_seen` | VARCHAR | 0.00% | 89 |  | 2026-09-13 ; 2026-09-20 ; 2026-09-27 ; 2026-08-09 ; 2026-10-04 |
| `days_seen` | INTEGER | 0.00% | 7 | 1 .. 7 | 7 ; 4 ; 3 ; 6 ; 1 |
| `n_raw` | BIGINT | 0.00% | 9 | 1 .. 14 | 1 ; 2 ; 7 |
| `host` | VARCHAR | 0.00% | 36,513 |  | <id: 36,513 distinct> |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (25,366,043) ; oct_extend (16,433,837) ; new_pcs (4,953,752) ; option_a+sep_incident_pull (3,080,125) ; option_a+oct_extend (1,506,037) |
| `pc_key` | VARCHAR | 0.11% | 36,440 |  | <id: 36,440 distinct> |

Full table: `dict/archive__data_old__daily__extra__installed_application_daily_detail.parquet.columns.csv`.

## Anything odd

- `application_version`: 1.8% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
