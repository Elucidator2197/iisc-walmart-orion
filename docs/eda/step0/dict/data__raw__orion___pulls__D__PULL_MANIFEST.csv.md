# data__raw__orion___pulls__D__PULL_MANIFEST.csv

- **Source id:** `data__raw__orion___pulls__D__PULL_MANIFEST.csv`  | **zone:** raw_orion  | **format:** csv (.csv)
- **Files:** 3 (total 0.4 MB on disk); first/last modified 2026-10-22 / 2026-10-24
- **Location:** `data/raw/orion/_pulls/<D>` (stem `PULL_MANIFEST`)
- **Rows:** 917  | **Columns:** 19
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.8 s)

## What one row is

one row per `file` (distinct = rows = 917, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| file | 917 | 917 | 0 | yes |
| size_bytes | 917 | 917 | 0 | yes |
| sha256_gz | 917 | 917 | 0 | yes |
| sha256_plain_before_gzip | 917 | 917 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W18 | 2026-W43 | 917 | 4 | 26 | 26 | 2 / 62 / 80 | none |
| `first_day` | date | 2026-05-01 00:00:00 | 2026-10-19 00:00:00 | 891 | 0 | 26 | 26 | 1 / 61 / 80 | none |
| `pulled_at` | date | 2026-10-22 12:18:04 | 2026-10-24 00:23:57 | 917 | 0 | 1 | 1 | 917 / 917 / 917 | none |
| `last_day` | date | 2026-05-03 00:00:00 | 2026-10-21 00:00:00 | 891 | 0 | 26 | 26 | 1 / 61 / 80 | none |

Rows per ISO week for every date column: `dict/data__raw__orion___pulls__D__PULL_MANIFEST.csv.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files |
|---|---|---|
| PULL_MANIFEST | 917 | 3 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `source` | VARCHAR | 0.00% | 2 |  | orion (899) ; snow (18) |
| `table` | VARCHAR | 0.00% | 20 |  | device_daily_detail (57) ; application_performance_daily_summary (55) ; battery_daily_detail (55) ; device_driver_errors_daily_detail (55) ; dhcp_interface_daily_detail (55) |
| `pull` | VARCHAR | 0.00% | 12 |  | new_pcs (238) ; text_pcs (229) ; fleet_uniform (169) ; backfill_extra (134) ; oct_extend (51) |
| `group` | VARCHAR | 0.00% | 6 |  | all (247) ; B (238) ; C (229) ; BF (134) ; A (51) |
| `week` | VARCHAR | 0.00% | 30 |  | 2026-W41 (80) ; 2026-W42 (70) ; 2026-W43 (70) ; 2026-W31 (63) ; 2026-W32 (63) |
| `file` | VARCHAR | 0.00% | 917 |  | <text: length min 37 / median 67 / max 84> |
| `rows` | BIGINT | 0.00% | 849 | 77 .. 3.055e+07 | 5099 ; 6304779 ; 213782 ; 82602 ; 2404 |
| `pcs` | BIGINT | 0.00% | 379 | 20 .. 369943 | 749 ; 15138 ; 23755 ; 3264 ; 680 |
| `first_day` | DATE | 2.84% | 46 | 2026-05-01 .. 2026-10-19 | 2026-08-10 00:00:00 ; 2026-09-14 00:00:00 ; 2026-10-19 00:00:00 ; 2026-08-17 00:00:00 ; 2026-07-25 00:00:00 |
| `last_day` | DATE | 2.84% | 28 | 2026-05-03 .. 2026-10-21 | 2026-08-16 00:00:00 ; 2026-09-20 00:00:00 ; 2026-10-21 00:00:00 ; 2026-08-23 00:00:00 ; 2026-07-26 00:00:00 |
| `size_bytes` | BIGINT | 0.00% | 917 | 688 .. 6.683e+08 | 105644 ; 93102999 ; 2079147 ; 883960 ; 23711 |
| `sha256_gz` | VARCHAR | 0.00% | 917 |  | <text: length min 64 / median 64 / max 64> |
| `sha256_plain_before_gzip` | VARCHAR | 0.00% | 917 |  | <text: length min 64 / median 64 / max 64> |
| `verified` | VARCHAR | 0.00% | 1 |  | gunzip sha256 == plain sha256 (917) |
| `bytes_scanned` | BIGINT | 0.00% | 887 | 0 .. 1.118e+12 | 85360062 ; 76797140022 ; 6791430478 ; 725833733 ; 21033602 |
| `cost_usd` | DOUBLE | 0.00% | 366 | 0 .. 6.987 | 0.0005 ; 0.48 ; 0.0424 ; 0.0045 ; 0.0001 |
| `query_job` | VARCHAR | 1.96% | 47 |  | <string, 47 distinct; length 12/12/12> |
| `pulled_at` | TIMESTAMP | 0.00% | 227 | 2026-10-22 12:18:04 .. 2026-10-24 00:23:57 | 2026-10-22 12:30:23 ; 2026-10-22 22:22:34 ; 2026-10-22 12:31:07 ; 2026-10-22 21:58:48 ; 2026-10-22 12:29:26 |
| `notes` | VARCHAR | 0.00% | 37 |  | <text: length min 37 / median 58 / max 272> |

Full table: `dict/data__raw__orion___pulls__D__PULL_MANIFEST.csv.columns.csv`.

## Anything odd

- `verified`: constant column (one distinct value, 0.0% null)
- date column `week`: 4 non-null values could not be parsed as a date
