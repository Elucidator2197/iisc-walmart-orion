# data__incoming__PULL_MANIFEST_D3.csv

- **Source id:** `data__incoming__PULL_MANIFEST_D3.csv`  | **zone:** incoming  | **format:** csv (.csv)
- **Files:** 1 (total 0.0 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/incoming` (stem `PULL_MANIFEST_D3`)
- **Rows:** 19  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per `week` (distinct = rows = 19, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| week | 19 | 19 | 0 | yes |
| file | 19 | 19 | 0 | yes |
| rows | 19 | 19 | 0 | yes |
| pcs | 19 | 19 | 0 | yes |
| first_day | 19 | 19 | 0 | yes |
| last_day | 19 | 19 | 0 | yes |
| size_bytes | 19 | 19 | 0 | yes |
| sha256_gz | 19 | 19 | 0 | yes |
| sha256_plain_before_gzip | 19 | 19 | 0 | yes |
| pulled_at | 19 | 19 | 0 | yes |
| notes | 19 | 19 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_day` (primary) | date | 2026-01-31 00:00:00 | 2026-10-22 00:00:00 | 19 | 0 | 39 | 18 | 1 / 1 / 2 | 2026-W22, 2026-W23, 2026-W24, 2026-W25, 2026-W26, 2026-W27, 2026-W28, 2026-W29, 2026-W30, 2026-W31, 2026-W32, 2026-W33, 2026-W34, 2026-W35, 2026-W36, 2026-W37, 2026-W38, 2026-W39, 2026-W40, 2026-W41, 2026-W42 |
| `last_day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 19 | 0 | 39 | 19 | 1 / 1 / 1 | 2026-W23, 2026-W24, 2026-W25, 2026-W26, 2026-W27, 2026-W28, 2026-W29, 2026-W30, 2026-W31, 2026-W32, 2026-W33, 2026-W34, 2026-W35, 2026-W36, 2026-W37, 2026-W38, 2026-W39, 2026-W40, 2026-W41, 2026-W42 |
| `pulled_at` | date | 2026-10-24 20:37:46 | 2026-10-24 22:16:31 | 19 | 0 | 1 | 1 | 19 / 19 / 19 | none |

Rows per ISO week for every date column: `dict/data__incoming__PULL_MANIFEST_D3.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `source` | VARCHAR | 0.00% | 1 |  | snow (19) |
| `table` | VARCHAR | 0.00% | 1 |  | incidents (19) |
| `pull` | VARCHAR | 0.00% | 2 |  | snow_history_2 (18) ; snow_repull_D3 (1) |
| `group` | VARCHAR | 0.00% | 1 |  | tickets (19) |
| `week` | VARCHAR | 0.00% | 19 |  | 2026-W05 (1) ; 2026-W06 (1) ; 2026-W07 (1) ; 2026-W08 (1) ; 2026-W09 (1) |
| `file` | VARCHAR | 0.00% | 19 |  | <text: length min 49 / median 52 / max 52> |
| `rows` | BIGINT | 0.00% | 19 | 11023 .. 118283 | 107128 ; 111693 ; 108204 ; 107551 ; 113588 |
| `pcs` | BIGINT | 0.00% | 19 | 1866 .. 15313 | 8160 ; 13229 ; 9774 ; 12165 ; 9883 |
| `first_day` | DATE | 0.00% | 19 | 2026-01-31 .. 2026-10-22 | 2026-05-03 00:00:00 ; 2026-03-15 00:00:00 ; 2026-02-08 00:00:00 ; 2026-03-22 00:00:00 ; 2026-02-01 00:00:00 |
| `last_day` | DATE | 0.00% | 19 | 2026-02-01 .. 2026-10-23 | 2026-05-10 00:00:00 ; 2026-03-22 00:00:00 ; 2026-02-15 00:00:00 ; 2026-03-29 00:00:00 ; 2026-02-08 00:00:00 |
| `size_bytes` | BIGINT | 0.00% | 19 | 5.605e+06 .. 6.559e+07 | 62322577 ; 62427868 ; 63496814 ; 60996999 ; 64911081 |
| `sha256_gz` | VARCHAR | 0.00% | 19 |  | <text: length min 64 / median 64 / max 64> |
| `sha256_plain_before_gzip` | VARCHAR | 0.00% | 19 |  | <text: length min 64 / median 64 / max 64> |
| `verified` | VARCHAR | 0.00% | 1 |  | gunzip sha256 == plain sha256 (19) |
| `bytes_scanned` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `cost_usd` | BIGINT | 0.00% | 1 | 0 .. 0 | 0 |
| `query_job` | VARCHAR | 100.00% | 0 |  |  |
| `pulled_at` | TIMESTAMP | 0.00% | 19 | 2026-10-24 20:37:46 .. 2026-10-24 22:16:31 | 2026-10-24 21:18:21 ; 2026-10-24 22:16:31 ; 2026-10-24 21:31:39 ; 2026-10-24 22:07:59 ; 2026-10-24 21:22:50 |
| `notes` | VARCHAR | 0.00% | 19 |  | <text: length min 122 / median 247 / max 248> |

Full table: `dict/data__incoming__PULL_MANIFEST_D3.csv.columns.csv`.

## Anything odd

- `source`: constant column (one distinct value, 0.0% null)
- `table`: constant column (one distinct value, 0.0% null)
- `group`: constant column (one distinct value, 0.0% null)
- `verified`: constant column (one distinct value, 0.0% null)
- `bytes_scanned`: constant column (one distinct value, 0.0% null)
- `cost_usd`: constant column (one distinct value, 0.0% null)
- `query_job`: all values empty (null)
- date column `first_day`: 21 ISO weeks between first and last have no rows
- date column `last_day`: 20 ISO weeks between first and last have no rows
- `bytes_scanned` and `cost_usd` are identical in every row
