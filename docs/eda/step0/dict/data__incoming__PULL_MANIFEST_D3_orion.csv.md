# data__incoming__PULL_MANIFEST_D3_orion.csv

- **Source id:** `data__incoming__PULL_MANIFEST_D3_orion.csv`  | **zone:** incoming  | **format:** csv (.csv)
- **Files:** 1 (total 0.3 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/incoming` (stem `PULL_MANIFEST_D3_orion`)
- **Rows:** 490  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.1 s)

## What one row is

one row per `file` (distinct = rows = 490, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| file | 490 | 490 | 0 | yes |
| size_bytes | 490 | 490 | 0 | yes |
| sha256_gz | 490 | 490 | 0 | yes |
| sha256_plain_before_gzip | 490 | 490 | 0 | yes |
| bytes_scanned | 490 | 490 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W05 | 2026-W43 | 490 | 0 | 39 | 39 | 8 / 11 / 21 | none |
| `first_day` | date | 2026-02-01 00:00:00 | 2026-10-19 00:00:00 | 451 | 0 | 39 | 39 | 7 / 10 / 20 | none |
| `pulled_at` | date | 2026-10-24 21:04:17 | 2026-10-25 02:46:32 | 490 | 0 | 1 | 1 | 490 / 490 / 490 | none |
| `last_day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 451 | 0 | 39 | 39 | 7 / 10 / 20 | none |

Rows per ISO week for every date column: `dict/data__incoming__PULL_MANIFEST_D3_orion.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `source` | VARCHAR | 0.00% | 1 |  | orion (490) |
| `table` | VARCHAR | 0.00% | 19 |  | application_performance_daily_summary (78) ; device_daily_detail (78) ; device_drivers_daily_detail (39) ; device_performance_category_daily_detail (39) ; device_performance_daily_summary (39) |
| `pull` | VARCHAR | 0.00% | 15 |  | d3_app_perf (39) ; d3_app_perf_by_app (39) ; d3_device_extra (39) ; d3_drivers (39) ; d3_gpu_disk (39) |
| `group` | VARCHAR | 0.00% | 1 |  | all (490) |
| `week` | VARCHAR | 0.00% | 39 |  | 2026-W34 ; 2026-W10 ; 2026-W36 ; 2026-W30 ; 2026-W35 |
| `file` | VARCHAR | 0.00% | 490 |  | <text: length min 50 / median 61 / max 69> |
| `rows` | BIGINT | 0.00% | 450 | 1 .. 4.87e+06 | 2376069 ; 2343838 ; 2359160 ; 2366117 ; 519687 |
| `pcs` | BIGINT | 0.00% | 408 | 1 .. 344994 | 343509 ; 339041 ; 341681 ; 344985 ; 343285 |
| `first_day` | DATE | 7.96% | 47 | 2026-02-01 .. 2026-10-19 | 2026-08-17 00:00:00 ; 2026-03-02 00:00:00 ; 2026-08-31 00:00:00 ; 2026-07-20 00:00:00 ; 2026-08-24 00:00:00 |
| `last_day` | DATE | 7.96% | 42 | 2026-02-01 .. 2026-10-23 | 2026-08-23 00:00:00 ; 2026-03-08 00:00:00 ; 2026-09-06 00:00:00 ; 2026-07-26 00:00:00 ; 2026-08-30 00:00:00 |
| `size_bytes` | BIGINT | 0.00% | 490 | 390 .. 8.563e+07 | 19253593 ; 35393887 ; 37389522 ; 53373572 ; 10351978 |
| `sha256_gz` | VARCHAR | 0.00% | 490 |  | <text: length min 64 / median 64 / max 64> |
| `sha256_plain_before_gzip` | VARCHAR | 0.00% | 490 |  | <text: length min 64 / median 64 / max 64> |
| `verified` | VARCHAR | 0.00% | 1 |  | gunzip sha256 == plain sha256 (490) |
| `bytes_scanned` | BIGINT | 0.00% | 490 | 323 .. 1.944e+11 | 734732773 ; 5582372824 ; 4390204446 ; 5635435231 ; 266903014 |
| `cost_usd` | DOUBLE | 0.00% | 148 | 0 .. 1.215 | 0.0046 ; 0.0349 ; 0.0274 ; 0.0352 ; 0.0017 |
| `query_job` | VARCHAR | 0.00% | 21 |  | 27e0aa9d-afd (39) ; 703fd515-94b (39) ; 8f08f40e-48d (39) ; 969dd47f-a5c (39) ; b9d8fd9a-83b (39) |
| `pulled_at` | TIMESTAMP | 0.00% | 454 | 2026-10-24 21:04:17 .. 2026-10-25 02:46:32 | 2026-10-24 21:25:28 ; 2026-10-25 02:35:53 ; 2026-10-24 21:40:47 ; 2026-10-25 01:53:08 ; 2026-10-24 21:16:40 |
| `notes` | VARCHAR | 0.00% | 21 |  | <text: length min 128 / median 213 / max 279> |

Full table: `dict/data__incoming__PULL_MANIFEST_D3_orion.csv.columns.csv`.

## Anything odd

- `source`: constant column (one distinct value, 0.0% null)
- `group`: constant column (one distinct value, 0.0% null)
- `verified`: constant column (one distinct value, 0.0% null)
