# data__store__fleet__extra__d3_remediation__remediation_actions.parquet

- **Source id:** `data__store__fleet__extra__d3_remediation__remediation_actions.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 13 (total 1.1 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_remediation__remediation_actions`
- **Rows (full data):** 32,460  | **Columns:** 23
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.9 s)

## What one row is

no tested key is unique. Closest: computer_id + date (day) + user_profile_resolved -> 32,460 rows, 30,620 distinct, 1,840 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 32,460 | 9,535 | 22,925 | no |
| pc_key + date (day) | 32,460 | 30,362 | 2,098 | no |
| pc_key + day (day) | 32,460 | 30,362 | 2,098 | no |
| computer_id | 32,460 | 9,756 | 22,704 | no |
| computer_id + date (day) | 32,460 | 30,572 | 1,888 | no |
| computer_id + day (day) | 32,460 | 30,572 | 1,888 | no |
| computer_id + date (day) + pc_key | 32,460 | 30,572 | 1,888 | no |
| computer_id + date (day) + os | 32,460 | 30,573 | 1,887 | no |
| computer_id + date (day) + user_profile_resolved | 32,460 | 30,620 | 1,840 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_id + date (day): 1,817 keys appear more than once, 1,888 surplus rows; 0 of those keys have identical copies (same values), 1,817 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-07-14 00:00:00 | 2026-10-23 00:00:00 | 32,460 | 0 | 15 | 13 | 1 / 2,835 / 9,296 | 2026-W31, 2026-W32 |
| `day` | date | 2026-07-14 00:00:00 | 2026-10-23 00:00:00 | 32,460 | 0 | 15 | 13 | 1 / 2,835 / 9,296 | 2026-W31, 2026-W32 |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_remediation__remediation_actions.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 32,460 | 13 | 2026-07-14 00:00:00 | 2026-10-23 00:00:00 | 9,535 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 9,535 |  | <id: 9,535 distinct> |
| `date` | DATE | 0.00% | 74 | 2026-07-14 .. 2026-10-23 | 2026-10-16 00:00:00 ; 2026-10-06 00:00:00 ; 2026-10-07 00:00:00 ; 2026-10-08 00:00:00 ; 2026-10-21 00:00:00 |
| `serial` | VARCHAR | 0.00% | 9,543 |  | <id: 9,543 distinct> |
| `computer_id` | VARCHAR | 0.00% | 9,756 |  | <id: 9,756 distinct> |
| `day` | DATE | 0.00% | 74 | 2026-07-14 .. 2026-10-23 | 2026-10-16 00:00:00 ; 2026-10-06 00:00:00 ; 2026-10-07 00:00:00 ; 2026-10-08 00:00:00 ; 2026-10-21 00:00:00 |
| `action` | VARCHAR | 0.00% | 6 |  | disk_cleanup_enhanced (14,445) ; disk_cleanup (12,503) ; user_profile_delete (5,455) ; clear_app_cache (54) ; reset_update_components (2) |
| `action_version` | VARCHAR | 0.60% | 5 |  | 2.1.0 (19,876) ; 1.0.1 (8,614) ; 1.0.0 (3,724) ; 2.0.0 (50) ; 1.7.0 (1) |
| `model_version` | VARCHAR | 0.00% | 1 |  | v3.0 (32,460) |
| `os` | VARCHAR | 16.81% | 2 |  | Windows (23,335) ; macOS (3,670) |
| `remediation_tag` | VARCHAR | 0.00% | 3 |  | storagecheck_win (23,335) ; storagecheck (5,455) ; storagecheck_mac (3,670) |
| `status` | VARCHAR | 0.00% | 7 |  | success (26,808) ; skipped_empty (4,706) ; deleted (627) ; error (183) ; skipped_unverifiable (79) |
| `retry_count` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 1 ; 2 |
| `disk_total_gb_before` | DOUBLE | 17.54% | 315 | 78.9 .. 951.9 | 236.3 ; 236.3 ; 117.9 ; 237.4 ; 236.4 |
| `disk_free_gb_before` | DOUBLE | 17.54% | 4,044 | 0 .. 804.9 | 35.62 ; 39.36 ; 3.76 ; 11.63 ; 13.68 |
| `disk_total_gb_after` | DOUBLE | 17.54% | 315 | 78.9 .. 951.9 | 236.3 ; 236.3 ; 117.9 ; 237.4 ; 236.4 |
| `disk_free_gb_after` | DOUBLE | 17.54% | 4,800 | 0 .. 804.9 | 35.81 ; 39.92 ; 4.73 ; 11.63 ; 13.83 |
| `freed_mb` | DOUBLE | 17.54% | 15,125 | 0 .. 1.771e+05 | 216.1 ; 605.7 ; 978.4 ; 8.4 ; 140.8 |
| `cleanup_error_count` | BIGINT | 17.38% | 688 | 0 .. 115419 | 28 ; 100 ; 20 ; 69 ; 37 |
| `user_profile_resolved` | BIGINT | 17.54% | 2 | 0 .. 1 | 1 ; 0 |
| `duration_s` | BIGINT | 0.56% | 2,171 | 0 .. 403875 | 0 ; 574 ; 651 ; 470 ; 847 |
| `load_lag_days` | VARCHAR | 0.00% | 70 |  | 0 ; 1 ; 2 ; 4 ; 3 |
| `precondition_detail` | VARCHAR | 17.37% | 17,250 |  | <text: length min 0 / median 59 / max 73> |
| `error` | VARCHAR | 99.39% | 7 |  |  (26,808) ; unexpected_failure: CimException (108) ; unexpected_failure: CmdletInvocationE... (31) ; unexpected_failure: UnauthorizedAcces... (29) ; cleanup_failed_no_space_freed (14) |

Full table: `dict/data__store__fleet__extra__d3_remediation__remediation_actions.parquet.columns.csv`.

## Anything odd

- `model_version`: constant column (one distinct value, 0.0% null)
- `load_lag_days`: stored as text but 100.0% of sampled values are numbers
- `precondition_detail`: 16.8% blank strings (not null)
- `error`: 82.6% blank strings (not null)
- date column `date`: 2 ISO weeks between first and last have no rows
- date column `day`: 2 ISO weeks between first and last have no rows
- `date` and `day` are identical in every row
- `disk_total_gb_before` and `disk_total_gb_after` are identical in every row
- NOTE: file read with the fallback reader (mixed-type columns cast to text per file); first error was: columns typed differently in different weekly files (text in some, JSON in others); read with the fallback from the start

## Schema variation between files

Columns whose arrow type differs between files: `load_lag_days`: int64 in 11 files, double in 2 files
