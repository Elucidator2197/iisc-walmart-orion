# data__store__fleet__extra__d3_intune_profile__intune_cert_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_intune_profile__intune_cert_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 2 (total 22.9 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_intune_profile__intune_cert_daily`
- **Rows:** 2,948,633  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.3 s)

## What one row is

one row per pc_key + date (day) (all 2,948,633 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 2,948,633 | 301,021 | 2,647,612 | no |
| pc_key + date (day) | 2,948,633 | 2,948,633 | 0 | yes |
| pc_key + day (day) | 2,948,633 | 2,948,633 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,633 | 0 | 2 | 2 | 1,469,505 / 1,479,128 / 1,479,128 | none |
| `day` | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,633 | 0 | 2 | 2 | 1,469,505 / 1,479,128 / 1,479,128 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_intune_profile__intune_cert_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,948,633 | 2 | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 301,021 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `date` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-22 00:00:00 ; 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-14 00:00:00 ; 2026-10-17 00:00:00 |
| `day` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-22 00:00:00 ; 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-14 00:00:00 ; 2026-10-17 00:00:00 |
| `certs` | BIGINT | 0.00% | 40 | 1 .. 500 | 1 ; 2 ; 3 ; 6 ; 4 |
| `status_valid` | BIGINT | 0.00% | 18 | 0 .. 500 | 1 ; 0 ; 2 |
| `status_expired` | BIGINT | 0.00% | 34 | 0 .. 500 | 0 ; 1 ; 2 ; 5 ; 3 |
| `status_missing` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 1 |
| `status_notyetvalid` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `status_error` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `status_none` | BIGINT | 0.00% | 7 | 0 .. 6 | 0 ; 1 |
| `store_location_localmachine` | BIGINT | 0.00% | 41 | 0 .. 500 | 1 ; 0 ; 2 ; 3 ; 6 |
| `store_name_my` | BIGINT | 0.00% | 41 | 0 .. 500 | <id: 41 distinct> |
| `has_private_key_true` | BIGINT | 0.00% | 44 | 0 .. 500 | 1 ; 0 ; 2 ; 3 ; 6 |
| `has_private_key_false` | BIGINT | 0.00% | 5 | 0 .. 500 | 0 ; 1 |
| `days_remaining_min` | DOUBLE | 6.71% | 1,210 | 18 .. 2052 | 307 ; 318 ; 355 ; 352 ; 126 |
| `days_remaining_max` | DOUBLE | 6.71% | 1,265 | 19 .. 2052 | 307 ; 318 ; 355 ; 352 ; 126 |
| `days_remaining_mean` | DOUBLE | 6.71% | 2,432 | 19 .. 2052 | 307 ; 318 ; 355 ; 352 ; 126 |
| `cert_expires_in_days_min` | DOUBLE | 6.71% | 1,513 | -2051 .. 365 | 308 ; 319 ; 356 ; 352 ; 126 |
| `cert_age_days_max` | BIGINT | 6.71% | 1,718 | 0 .. 2416 | 56 ; 46 ; 9 ; 12 ; 238 |

Full table: `dict/data__store__fleet__extra__d3_intune_profile__intune_cert_daily.parquet.columns.csv`.

## Anything odd

- `date` and `day` are identical in every row
- `store_location_localmachine` and `store_name_my` are identical in every row

## Schema variation between files

All files have the same column names and types.
