# archive__artifacts.parquet_v13

- **Source id:** `archive__artifacts.parquet_v13`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 15.1 MB on disk); first/last modified 2026-10-12 / 2026-10-12
- **Location:** `_archive/artifacts`
- **Rows:** 669,597  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.3 s)

## What one row is

one row per `number` (distinct = rows = 669,597, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| number | 669,597 | 669,597 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-08-26 00:00:10 | 2026-10-10 04:29:35 | 669,597 | 0 | 7 | 7 | 65,800 / 100,723 / 107,192 | none |
| `week` | weekstr | 2026-W35 | 2026-W41 | 669,597 | 0 | 7 | 7 | 65,800 / 100,723 / 107,192 | none |
| `fixed_at` | date | 2026-08-26 00:01:12 | 2026-10-10 05:40:01 | 551,226 | 0 | 7 | 7 | 43,277 / 84,541 / 89,501 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v13.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `number` | VARCHAR | 0.00% | 669,597 |  | <id: 669,597 distinct> |
| `opened_at` | TIMESTAMP_NS | 0.00% | 564,365 | 2026-08-26 00:00:10 .. 2026-10-10 04:29:35 | 2026-09-06 15:32:09 ; 2026-09-01 16:09:35 ; 2026-09-12 14:01:02 ; 2026-09-10 21:45:13 ; 2026-09-21 11:03:10 |
| `category` | VARCHAR | 0.50% | 25 |  | Application (300,415) ; Hardware (146,642) ; Monitoring (126,497) ; Access (30,160) ; Network (11,709) |
| `assignment_group` | VARCHAR | 0.00% | 2,876 |  | <id: 2,876 distinct> |
| `host` | VARCHAR | 57.27% | 47,845 |  | <id: 47,845 distinct> |
| `resolution` | VARCHAR | 0.00% | 12 |  | <text: length min 11 / median 18 / max 28> |
| `fixed_at` | TIMESTAMP_NS | 17.68% | 486,157 | 2026-08-26 00:01:12 .. 2026-10-10 05:40:01 | 2026-09-06 18:58:16 ; 2026-09-01 18:18:04 ; 2026-09-12 21:15:13 ; 2026-09-10 22:13:53 ; 2026-09-21 11:04:53 |
| `parent_incident` | VARCHAR | 96.90% | 2,267 |  | <id: 2,267 distinct> |
| `problem_id` | VARCHAR | 94.52% | 2,661 |  | <string, 2,661 distinct; length 0/0/10> |
| `week` | VARCHAR | 0.00% | 7 |  | 2026-W36 (107,192) ; 2026-W38 (105,263) ; 2026-W39 (104,564) ; 2026-W40 (100,723) ; 2026-W37 (94,967) |

Full table: `dict/archive__artifacts.parquet_v13.columns.csv`.

## Anything odd

- `assignment_group`: 0.0% blank strings (not null)
- `host`: 57.3% blank strings (not null)
- `parent_incident`: 96.9% blank strings (not null)
- `problem_id`: 94.5% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
