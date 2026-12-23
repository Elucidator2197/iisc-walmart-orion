# data__raw__orion__driver_class_daily.jsonl_gz

- **Source id:** `data__raw__orion__driver_class_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 217.4 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/raw/orion/driver_class_daily`
- **Rows:** 16,411,709  | **Columns:** 12
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 408.9 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + driver_age_days_max -> 16,411,709 rows, 15,171,535 distinct, 1,240,174 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 16,411,709 | 401,487 | 16,010,222 | no |
| computer_name + day (day) | 16,411,709 | 5,491,962 | 10,919,747 | no |
| host | 16,411,709 | 401,487 | 16,010,222 | no |
| host + day (day) | 16,411,709 | 5,491,962 | 10,919,747 | no |
| computer_name + day (day) + n_drivers | 16,411,709 | 7,837,237 | 8,574,472 | no |
| computer_name + day (day) + driver_provider | 16,411,709 | 11,454,519 | 4,957,190 | no |
| computer_name + day (day) + driver_age_days_min | 16,411,709 | 14,723,381 | 1,688,328 | no |
| computer_name + day (day) + driver_age_days_max | 16,411,709 | 15,171,535 | 1,240,174 | no |
| computer_name + day (day) + computer_id | 16,411,709 | 5,491,962 | 10,919,747 | no |
| computer_name + day (day) + kind | 16,411,709 | 5,491,962 | 10,919,747 | no |
| computer_name + day (day) + n_versions | 16,411,709 | 7,840,988 | 8,570,721 | no |
| computer_name + day (day) + serial | 16,411,709 | 5,491,962 | 10,919,747 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 2,028,305 keys appear more than once, 10,919,747 surplus rows; 0 of those keys have identical copies (same values), 2,028,305 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 16,411,709 | 0 | 39 | 39 | 118,729 / 293,263 / 4,869,934 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__driver_class_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_drivers | 16,411,709 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 401,487 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 401,487 |  | <id: 401,487 distinct> |
| `host` | VARCHAR | 0.00% | 401,487 |  | <id: 401,487 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-02-01 00:00:00 ; 2026-07-02 00:00:00 ; 2026-02-05 00:00:00 ; 2026-05-29 00:00:00 ; 2026-06-03 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 398,593 |  | <id: 398,593 distinct> |
| `serial` | VARCHAR | 0.00% | 371,485 |  | <id: 371,485 distinct> |
| `kind` | VARCHAR | 0.00% | 2 |  | first_seen (10,270,928) ; baseline (6,140,781) |
| `driver_class` | VARCHAR | 2.43% | 570 |  | <text: length min 0 / median 7 / max 30059> |
| `driver_provider` | VARCHAR | 5.00% | 498 |  | <string, 498 distinct; length 0/9/57> |
| `n_versions` | BIGINT | 0.00% | 61 | 1 .. 83 | 15 ; 1 ; 3 ; 2 ; 8 |
| `n_drivers` | BIGINT | 0.00% | 61 | 0 .. 83 | 15 ; 1 ; 3 ; 2 ; 8 |
| `driver_age_days_min` | HUGEINT | 5.34% | 7,537 | -254 .. 21281 | 318 ; 153 ; 578 ; 466 ; 136 |
| `driver_age_days_max` | HUGEINT | 5.34% | 7,598 | -254 .. 21281 | 21017 ; 153 ; 578 ; 466 ; 136 |

Full table: `dict/data__raw__orion__driver_class_daily.jsonl_gz.columns.csv`.

## Anything odd

- `driver_class`: 2.4% blank strings (not null)
- `driver_provider`: 5.0% blank strings (not null)
- `computer_name` and `host` are identical in every row
