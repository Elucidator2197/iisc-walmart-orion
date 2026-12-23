# data__raw__orion__remediation_actions.jsonl_gz

- **Source id:** `data__raw__orion__remediation_actions.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 13 (total 1.4 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/remediation_actions`
- **Rows:** 32,460  | **Columns:** 23
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.1 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + computer_id -> 32,460 rows, 30,572 distinct, 1,888 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 32,460 | 9,948 | 22,512 | no |
| computer_name + day (day) | 32,460 | 30,429 | 2,031 | no |
| host | 32,460 | 9,535 | 22,925 | no |
| host + day (day) | 32,460 | 30,362 | 2,098 | no |
| computer_name + day (day) + computer_id | 32,460 | 30,572 | 1,888 | no |
| computer_name + day (day) + os | 32,460 | 30,430 | 2,030 | no |
| computer_name + day (day) + user_profile_resolved | 32,460 | 30,477 | 1,983 | no |
| computer_name + day (day) + remediation_tag | 32,460 | 30,430 | 2,030 | no |
| computer_name + day (day) + retry_count | 32,460 | 30,430 | 2,030 | no |
| computer_name + day (day) + action_version | 32,460 | 30,555 | 1,905 | no |
| computer_name + day (day) + action | 32,460 | 30,553 | 1,907 | no |
| computer_name + day (day) + status | 32,460 | 30,457 | 2,003 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 1,950 keys appear more than once, 2,031 surplus rows; 0 of those keys have identical copies (same values), 1,950 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-07-14 00:00:00 | 2026-10-23 00:00:00 | 32,460 | 0 | 15 | 13 | 1 / 2,835 / 9,296 | 2026-W31, 2026-W32 |

Rows per ISO week for every date column: `dict/data__raw__orion__remediation_actions.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_remediation | 32,460 | 13 | 2026-07-14 00:00:00 | 2026-10-23 00:00:00 | 9,948 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 9,948 |  | <id: 9,948 distinct> |
| `host` | VARCHAR | 0.00% | 9,535 |  | <id: 9,535 distinct> |
| `serial` | VARCHAR | 0.00% | 9,543 |  | <id: 9,543 distinct> |
| `computer_id` | VARCHAR | 0.00% | 9,756 |  | <id: 9,756 distinct> |
| `day` | DATE | 0.00% | 74 | 2026-07-14 .. 2026-10-23 | 2026-10-15 00:00:00 ; 2026-10-09 00:00:00 ; 2026-10-08 00:00:00 ; 2026-10-21 00:00:00 ; 2026-10-07 00:00:00 |
| `action` | VARCHAR | 0.00% | 6 |  | disk_cleanup_enhanced (14,445) ; disk_cleanup (12,503) ; user_profile_delete (5,455) ; clear_app_cache (54) ; reset_update_components (2) |
| `action_version` | VARCHAR | 0.60% | 5 |  | 2.1.0 (19,876) ; 1.0.1 (8,614) ; 1.0.0 (3,724) ; 2.0.0 (50) ; 1.7.0 (1) |
| `model_version` | VARCHAR | 0.00% | 1 |  | v3.0 (32,460) |
| `os` | VARCHAR | 16.81% | 2 |  | Windows (23,335) ; macOS (3,670) |
| `remediation_tag` | VARCHAR | 0.00% | 3 |  | storagecheck_win (23,335) ; storagecheck (5,455) ; storagecheck_mac (3,670) |
| `status` | VARCHAR | 0.00% | 7 |  | success (26,808) ; skipped_empty (4,706) ; deleted (627) ; error (183) ; skipped_unverifiable (79) |
| `retry_count` | BIGINT | 0.00% | 4 | 0 .. 3 | 0 ; 2 ; 1 |
| `disk_total_gb_before` | DOUBLE | 17.54% | 315 | 78.9 .. 951.9 | 236.5 ; 118.7 ; 236.6 ; 237.2 ; 236.2 |
| `disk_free_gb_before` | DOUBLE | 17.54% | 4,044 | 0 .. 804.9 | 2.06 ; 8.77 ; 9.25 ; 10.42 ; 31.69 |
| `disk_total_gb_after` | DOUBLE | 17.54% | 315 | 78.9 .. 951.9 | 236.5 ; 118.7 ; 236.6 ; 237.2 ; 236.2 |
| `disk_free_gb_after` | DOUBLE | 17.54% | 4,800 | 0 .. 804.9 | 2.07 ; 8.93 ; 10.18 ; 10.73 ; 33.41 |
| `freed_mb` | DOUBLE | 17.54% | 15,125 | 0 .. 1.771e+05 | 23.2 ; 81.2 ; 941.7 ; 321.8 ; 1134 |
| `cleanup_error_count` | BIGINT | 17.38% | 688 | 0 .. 115419 | 73 ; 56 ; 24 ; 178 ; 34 |
| `user_profile_resolved` | BIGINT | 17.54% | 2 | 0 .. 1 | 1 ; 0 |
| `duration_s` | BIGINT | 0.56% | 2,171 | 0 .. 403875 | 835 ; 624 ; 397 ; 691 ; 1094 |
| `load_lag_days` | HUGEINT | 0.00% | 46 | -1 .. 92 | 1 ; 0 ; 2 ; 3 ; 6 |
| `precondition_detail` | VARCHAR | 17.37% | 17,250 |  | <text: length min 0 / median 59 / max 73> |
| `error` | VARCHAR | 99.39% | 7 |  |  (26,808) ; unexpected_failure: CimException (108) ; unexpected_failure: CmdletInvocationE... (31) ; unexpected_failure: UnauthorizedAcces... (29) ; cleanup_failed_no_space_freed (14) |

Full table: `dict/data__raw__orion__remediation_actions.jsonl_gz.columns.csv`.

## Anything odd

- `model_version`: constant column (one distinct value, 0.0% null)
- `precondition_detail`: 16.8% blank strings (not null)
- `error`: 82.6% blank strings (not null)
- date column `day`: 2 ISO weeks between first and last have no rows
- `disk_total_gb_before` and `disk_total_gb_after` are identical in every row
