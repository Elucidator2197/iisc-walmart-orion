# data__store__fleet__extra__d3_drivers__driver_class_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_drivers__driver_class_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 124.1 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_drivers__driver_class_daily`
- **Rows:** 16,411,709  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 4.7 s)

## What one row is

no tested key is unique. Closest: pc_key + date (day) + driver_provider -> 16,411,709 rows, 11,454,519 distinct, 4,957,190 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 16,411,709 | 401,487 | 16,010,222 | no |
| pc_key + date (day) | 16,411,709 | 5,491,962 | 10,919,747 | no |
| pc_key + day (day) | 16,411,709 | 5,491,962 | 10,919,747 | no |
| pc_key + date (day) + n_drivers | 16,411,709 | 7,837,237 | 8,574,472 | no |
| pc_key + date (day) + driver_provider | 16,411,709 | 11,454,519 | 4,957,190 | no |
| pc_key + date (day) + kind | 16,411,709 | 5,491,962 | 10,919,747 | no |
| pc_key + date (day) + n_versions | 16,411,709 | 7,840,988 | 8,570,721 | no |
| pc_key + date (day) + day | 16,411,709 | 5,491,962 | 10,919,747 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on pc_key + date (day): 2,028,305 keys appear more than once, 10,919,747 surplus rows; 0 of those keys have identical copies (same values), 2,028,305 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 16,411,709 | 0 | 39 | 39 | 118,729 / 293,263 / 4,869,934 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 16,411,709 | 0 | 39 | 39 | 118,729 / 293,263 / 4,869,934 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_drivers__driver_class_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 16,411,709 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 401,487 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 401,487 |  | <id: 401,487 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-02-01 00:00:00 ; 2026-07-02 00:00:00 ; 2026-02-03 00:00:00 ; 2026-05-27 00:00:00 ; 2026-06-03 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-02-01 00:00:00 ; 2026-07-02 00:00:00 ; 2026-02-03 00:00:00 ; 2026-05-27 00:00:00 ; 2026-06-03 00:00:00 |
| `kind` | VARCHAR | 0.00% | 2 |  | first_seen (10,270,928) ; baseline (6,140,781) |
| `driver_class` | VARCHAR | 2.43% | 570 |  | <text: length min 0 / median 7 / max 30059> |
| `driver_provider` | VARCHAR | 5.00% | 498 |  | <string, 498 distinct; length 0/10/57> |
| `n_versions` | BIGINT | 0.00% | 61 | 1 .. 83 | 1 ; 3 ; 8 ; 2 ; 5 |
| `n_drivers` | BIGINT | 0.00% | 61 | 0 .. 83 | 1 ; 3 ; 8 ; 2 ; 5 |
| `driver_age_days_min` | DOUBLE | 5.34% | 7,537 | -254 .. 21281 | 187 ; 807 ; 586 ; 132 ; 1571 |
| `driver_age_days_max` | DOUBLE | 5.34% | 7,598 | -254 .. 21281 | 187 ; 807 ; 586 ; 132 ; 1654 |

Full table: `dict/data__store__fleet__extra__d3_drivers__driver_class_daily.parquet.columns.csv`.

## Anything odd

- `driver_class`: 2.4% blank strings (not null)
- `driver_provider`: 5.0% blank strings (not null)
- `date` and `day` are identical in every row

## Schema variation between files

Columns whose arrow type differs between files: `driver_age_days_min`: int64 in 10 files, double in 29 files; `driver_age_days_max`: int64 in 11 files, double in 28 files
