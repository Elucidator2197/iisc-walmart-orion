# data__raw__orion__intune_cert_daily.jsonl_gz

- **Source id:** `data__raw__orion__intune_cert_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 2 (total 54.6 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/intune_cert_daily`
- **Rows:** 2,948,633  | **Columns:** 20
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 104.4 s)

## What one row is

one row per computer_name + day (day) (all 2,948,633 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,948,633 | 301,021 | 2,647,612 | no |
| computer_name + day (day) | 2,948,633 | 2,948,633 | 0 | yes |
| host | 2,948,633 | 301,021 | 2,647,612 | no |
| host + day (day) | 2,948,633 | 2,948,633 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 2,948,633 | 0 | 2 | 2 | 1,469,505 / 1,479,128 / 1,479,128 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__intune_cert_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_intune_profile | 2,948,633 | 2 | 2026-10-14 00:00:00 | 2026-10-23 00:00:00 | 301,021 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `host` | VARCHAR | 0.00% | 301,021 |  | <id: 301,021 distinct> |
| `day` | DATE | 0.00% | 10 | 2026-10-14 .. 2026-10-23 | 2026-10-23 00:00:00 ; 2026-10-20 00:00:00 ; 2026-10-14 00:00:00 ; 2026-10-22 00:00:00 ; 2026-10-17 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 302,207 |  | <id: 302,207 distinct> |
| `certs` | BIGINT | 0.00% | 40 | 1 .. 500 | 1 ; 2 ; 3 ; 13 ; 5 |
| `status_valid` | BIGINT | 0.00% | 18 | 0 .. 500 | 1 ; 0 ; 2 |
| `status_expired` | BIGINT | 0.00% | 34 | 0 .. 500 | 0 ; 1 ; 2 ; 12 ; 4 |
| `status_missing` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 1 |
| `status_notyetvalid` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 |
| `status_error` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `status_none` | BIGINT | 0.00% | 7 | 0 .. 6 | 0 ; 1 ; 6 |
| `store_location_localmachine` | BIGINT | 0.00% | 41 | 0 .. 500 | 1 ; 0 ; 2 ; 3 ; 13 |
| `store_name_my` | BIGINT | 0.00% | 41 | 0 .. 500 | <id: 41 distinct> |
| `has_private_key_true` | BIGINT | 0.00% | 44 | 0 .. 500 | 1 ; 0 ; 2 ; 3 ; 13 |
| `has_private_key_false` | BIGINT | 0.00% | 5 | 0 .. 500 | 0 ; 1 ; 2 |
| `days_remaining_min` | DOUBLE | 6.71% | 1,210 | 18 .. 2052 | 281 ; 342 ; 173 ; 276 ; 314 |
| `days_remaining_max` | DOUBLE | 6.71% | 1,265 | 19 .. 2052 | 281 ; 342 ; 173 ; 276 ; 314 |
| `days_remaining_mean` | DOUBLE | 6.71% | 2,432 | 19 .. 2052 | 281 ; 342 ; 173 ; 276 ; 314 |
| `cert_expires_in_days_min` | HUGEINT | 6.71% | 1,513 | -2051 .. 365 | 282 ; 342 ; 174 ; 277 ; 315 |
| `cert_age_days_max` | BIGINT | 6.71% | 1,718 | 0 .. 2416 | 81 ; 21 ; 189 ; 87 ; 50 |

Full table: `dict/data__raw__orion__intune_cert_daily.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name` and `host` are identical in every row
- `store_location_localmachine` and `store_name_my` are identical in every row
