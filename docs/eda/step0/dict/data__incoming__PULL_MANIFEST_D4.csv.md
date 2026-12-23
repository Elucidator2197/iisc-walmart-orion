# data__incoming__PULL_MANIFEST_D4.csv

- **Source id:** `data__incoming__PULL_MANIFEST_D4.csv`  | **zone:** incoming  | **format:** csv (.csv)
- **Files:** 1 (total 0.0 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/incoming` (stem `PULL_MANIFEST_D4`)
- **Rows:** 1  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.4 s)

## What one row is

one row per `source` (distinct = rows = 1, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| source | 1 | 1 | 0 | yes |
| table | 1 | 1 | 0 | yes |
| pull | 1 | 1 | 0 | yes |
| group | 1 | 1 | 0 | yes |
| week | 1 | 1 | 0 | yes |
| file | 1 | 1 | 0 | yes |
| rows | 1 | 1 | 0 | yes |
| pcs | 1 | 1 | 0 | yes |
| first_day | 1 | 1 | 0 | yes |
| last_day | 1 | 1 | 0 | yes |
| size_bytes | 1 | 1 | 0 | yes |
| sha256_gz | 1 | 1 | 0 | yes |
| sha256_plain_before_gzip | 1 | 1 | 0 | yes |
| verified | 1 | 1 | 0 | yes |
| bytes_scanned | 1 | 1 | 0 | yes |
| cost_usd | 1 | 1 | 0 | yes |
| pulled_at | 1 | 1 | 0 | yes |
| notes | 1 | 1 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-10-23 00:00:00 | 2026-10-23 00:00:00 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `last_day` | date | 2026-10-24 00:00:00 | 2026-10-24 00:00:00 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |
| `pulled_at` | date | 2026-10-25 03:53:05 | 2026-10-25 03:53:05 | 1 | 0 | 1 | 1 | 1 / 1 / 1 | none |

Rows per ISO week for every date column: `dict/data__incoming__PULL_MANIFEST_D4.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `source` | VARCHAR | 0.00% | 1 |  | snow (1) |
| `table` | VARCHAR | 0.00% | 1 |  | incidents (1) |
| `pull` | VARCHAR | 0.00% | 1 |  | D4_tickets (1) |
| `group` | VARCHAR | 0.00% | 1 |  | tickets (1) |
| `week` | VARCHAR | 0.00% | 1 |  | D4_2026-10-24 (1) |
| `file` | VARCHAR | 0.00% | 1 |  | <text: length min 45 / median 45 / max 45> |
| `rows` | BIGINT | 0.00% | 1 | 8424 .. 8424 | 8424 |
| `pcs` | BIGINT | 0.00% | 1 | 1145 .. 1145 | 1145 |
| `first_day` | DATE | 0.00% | 1 | 2026-10-23 .. 2026-10-23 | 2026-10-23 00:00:00 |
| `last_day` | DATE | 0.00% | 1 | 2026-10-24 .. 2026-10-24 | 2026-10-24 00:00:00 |
| `size_bytes` | BIGINT | 0.00% | 1 | 4.87e+06 .. 4.87e+06 | 4870408 |
| `sha256_gz` | VARCHAR | 0.00% | 1 |  | <text: length min 64 / median 64 / max 64> |
| `sha256_plain_before_gzip` | VARCHAR | 0.00% | 1 |  | <text: length min 64 / median 64 / max 64> |
| `verified` | VARCHAR | 0.00% | 1 |  | gunzip sha256 == plain sha256 (1) |
| `bytes_scanned` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `cost_usd` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `query_job` | VARCHAR | 100.00% | 0 |  |  |
| `pulled_at` | TIMESTAMP | 0.00% | 1 | 2026-10-25 03:53:05 .. 2026-10-25 03:53:05 | 2026-10-25 03:53:05 |
| `notes` | VARCHAR | 0.00% | 1 |  | <text: length min 227 / median 227 / max 227> |

Full table: `dict/data__incoming__PULL_MANIFEST_D4.csv.columns.csv`.

## Anything odd

- `source`: constant column (one distinct value, 0.0% null)
- `table`: constant column (one distinct value, 0.0% null)
- `pull`: constant column (one distinct value, 0.0% null)
- `group`: constant column (one distinct value, 0.0% null)
- `week`: constant column (one distinct value, 0.0% null)
- `file`: constant column (one distinct value, 0.0% null)
- `rows`: constant column (one distinct value, 0.0% null)
- `pcs`: constant column (one distinct value, 0.0% null)
- `first_day`: constant column (one distinct value, 0.0% null)
- `last_day`: constant column (one distinct value, 0.0% null)
- `size_bytes`: constant column (one distinct value, 0.0% null)
- `sha256_gz`: constant column (one distinct value, 0.0% null)
- `sha256_plain_before_gzip`: constant column (one distinct value, 0.0% null)
- `verified`: constant column (one distinct value, 0.0% null)
- `bytes_scanned`: constant column (one distinct value, 0.0% null)
- `cost_usd`: constant column (one distinct value, 0.0% null)
- `query_job`: all values empty (null)
- `pulled_at`: constant column (one distinct value, 0.0% null)
- `notes`: constant column (one distinct value, 0.0% null)
- `bytes_scanned` and `cost_usd` are identical in every row
