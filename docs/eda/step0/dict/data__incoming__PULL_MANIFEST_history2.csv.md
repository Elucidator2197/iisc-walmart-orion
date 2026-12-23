# data__incoming__PULL_MANIFEST_history2.csv

- **Source id:** `data__incoming__PULL_MANIFEST_history2.csv`  | **zone:** incoming  | **format:** csv (.csv)
- **Files:** 1 (total 0.0 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming` (stem `PULL_MANIFEST_history2`)
- **Rows:** 14  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.4 s)

## What one row is

one row per `week` (distinct = rows = 14, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| week | 14 | 14 | 0 | yes |
| file | 14 | 14 | 0 | yes |
| rows | 14 | 14 | 0 | yes |
| pcs | 14 | 14 | 0 | yes |
| first_day | 14 | 14 | 0 | yes |
| last_day | 14 | 14 | 0 | yes |
| size_bytes | 14 | 14 | 0 | yes |
| sha256_gz | 14 | 14 | 0 | yes |
| sha256_plain_before_gzip | 14 | 14 | 0 | yes |
| pulled_at | 14 | 14 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W05 | 2026-W18 | 14 | 0 | 14 | 14 | 1 / 1 / 1 | none |
| `first_day` | date | 2026-02-01 00:00:00 | 2026-04-27 00:00:00 | 14 | 0 | 14 | 14 | 1 / 1 / 1 | none |
| `last_day` | date | 2026-02-01 00:00:00 | 2026-04-30 00:00:00 | 14 | 0 | 14 | 14 | 1 / 1 / 1 | none |
| `pulled_at` | date | 2026-10-24 01:44:39 | 2026-10-24 01:49:57 | 14 | 0 | 1 | 1 | 14 / 14 / 14 | none |

Rows per ISO week for every date column: `dict/data__incoming__PULL_MANIFEST_history2.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `source` | VARCHAR | 0.00% | 1 |  | orion (14) |
| `table` | VARCHAR | 0.00% | 1 |  | core_readings_daily (14) |
| `pull` | VARCHAR | 0.00% | 1 |  | fleet_history_2 (14) |
| `group` | VARCHAR | 0.00% | 1 |  | all (14) |
| `week` | VARCHAR | 0.00% | 14 |  | 2026-W05 (1) ; 2026-W06 (1) ; 2026-W07 (1) ; 2026-W08 (1) ; 2026-W09 (1) |
| `file` | VARCHAR | 0.00% | 14 |  | <text: length min 64 / median 64 / max 64> |
| `rows` | BIGINT | 0.00% | 14 | 285684 .. 2.128e+06 | 2093027 ; 285684 ; 2077768 ; 2016867 ; 2084286 |
| `pcs` | BIGINT | 0.00% | 14 | 285684 .. 306986 | 301394 ; 285684 ; 299088 ; 291255 ; 299902 |
| `first_day` | DATE | 0.00% | 14 | 2026-02-01 .. 2026-04-27 | 2026-03-30 00:00:00 ; 2026-02-01 00:00:00 ; 2026-03-16 00:00:00 ; 2026-02-02 00:00:00 ; 2026-03-23 00:00:00 |
| `last_day` | DATE | 0.00% | 14 | 2026-02-01 .. 2026-04-30 | 2026-04-05 00:00:00 ; 2026-02-01 00:00:00 ; 2026-03-22 00:00:00 ; 2026-02-08 00:00:00 ; 2026-03-29 00:00:00 |
| `size_bytes` | BIGINT | 0.00% | 14 | 4.545e+06 .. 3.712e+07 | 35718838 ; 4544668 ; 34014519 ; 30539156 ; 35149950 |
| `sha256_gz` | VARCHAR | 0.00% | 14 |  | <text: length min 64 / median 64 / max 64> |
| `sha256_plain_before_gzip` | VARCHAR | 0.00% | 14 |  | <text: length min 64 / median 64 / max 64> |
| `verified` | VARCHAR | 0.00% | 1 |  | gunzip sha256 == plain sha256 (14) |
| `bytes_scanned` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `cost_usd` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `query_job` | VARCHAR | 0.00% | 1 |  | bd01670f-835 (14) |
| `pulled_at` | TIMESTAMP | 0.00% | 14 | 2026-10-24 01:44:39 .. 2026-10-24 01:49:57 | 2026-10-24 01:46:22 ; 2026-10-24 01:49:57 ; 2026-10-24 01:47:15 ; 2026-10-24 01:49:53 ; 2026-10-24 01:46:50 |
| `notes` | VARCHAR | 0.00% | 3 |  | <text: length min 202 / median 202 / max 202> |

Full table: `dict/data__incoming__PULL_MANIFEST_history2.csv.columns.csv`.

## Anything odd

- `source`: constant column (one distinct value, 0.0% null)
- `table`: constant column (one distinct value, 0.0% null)
- `pull`: constant column (one distinct value, 0.0% null)
- `group`: constant column (one distinct value, 0.0% null)
- `verified`: constant column (one distinct value, 0.0% null)
- `bytes_scanned`: constant column (one distinct value, 0.0% null)
- `cost_usd`: constant column (one distinct value, 0.0% null)
- `query_job`: constant column (one distinct value, 0.0% null)
- `bytes_scanned` and `cost_usd` are identical in every row
