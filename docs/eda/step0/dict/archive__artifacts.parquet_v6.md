# archive__artifacts.parquet_v6

- **Source id:** `archive__artifacts.parquet_v6`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 35.8 MB on disk); first/last modified 2026-10-10 / 2026-10-10
- **Location:** `_archive/artifacts`
- **Rows:** 6,174,676  | **Columns:** 5
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.8 s)

## What one row is

no tested key is unique. Closest: host + first_day (day) + last_day -> 6,174,676 rows, 1,747,878 distinct, 4,426,798 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 6,174,676 | 16,192 | 6,158,484 | no |
| host + first_day (day) | 6,174,676 | 652,578 | 5,522,098 | no |
| host + last_day (day) | 6,174,676 | 643,686 | 5,530,990 | no |
| host + first_day (day) + kind | 6,174,676 | 743,106 | 5,431,570 | no |
| host + first_day (day) + last_day | 6,174,676 | 1,747,878 | 4,426,798 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + first_day (day): 498,799 keys appear more than once, 5,522,098 surplus rows; 0 of those keys have identical copies (same values), 498,799 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 6,174,676 | 0 | 11 | 11 | 230,020 / 282,262 / 3,187,617 | none |
| `last_day` | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 6,174,676 | 0 | 11 | 11 | 194,022 / 249,137 / 3,661,157 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v6.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 16,192 |  | <id: 16,192 distinct> |
| `kind` | VARCHAR | 0.00% | 2 |  | app (5,411,546) ; driver (763,130) |
| `factor` | VARCHAR | 0.00% | 66,957 |  | <text: length min 2 / median 36 / max 374> |
| `first_day` | TIMESTAMP_NS | 0.00% | 75 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-10-08 00:00:00 ; 2026-07-27 00:00:00 ; 2026-08-08 00:00:00 ; 2026-09-20 00:00:00 ; 2026-10-09 00:00:00 |
| `last_day` | TIMESTAMP_NS | 0.00% | 75 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-10-09 00:00:00 ; 2026-09-24 00:00:00 ; 2026-09-19 00:00:00 ; 2026-09-17 00:00:00 ; 2026-09-21 00:00:00 |

Full table: `dict/archive__artifacts.parquet_v6.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks

## Schema variation between files

All files have the same column names and types.
