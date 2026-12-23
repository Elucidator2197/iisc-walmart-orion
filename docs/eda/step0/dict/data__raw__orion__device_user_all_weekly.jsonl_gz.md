# data__raw__orion__device_user_all_weekly.jsonl_gz

- **Source id:** `data__raw__orion__device_user_all_weekly.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 393.0 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/device_user_all_weekly`
- **Rows:** 19,642,113  | **Columns:** 7
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 112.6 s)

## What one row is

one row per computer_name + wk (day) + user (all 19,642,113 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 19,642,113 | 448,957 | 19,193,156 | no |
| computer_name + wk (day) | 19,642,113 | 13,199,045 | 6,443,068 | no |
| host | 19,642,113 | 448,957 | 19,193,156 | no |
| host + wk (day) | 19,642,113 | 13,199,045 | 6,443,068 | no |
| computer_name + wk (day) + computer_id | 19,642,113 | 13,283,983 | 6,358,130 | no |
| computer_name + wk (day) + days | 19,642,113 | 16,386,417 | 3,255,696 | no |
| computer_name + wk (day) + serial | 19,642,113 | 13,277,976 | 6,364,137 | no |
| computer_name + wk (day) + host | 19,642,113 | 13,199,045 | 6,443,068 | no |
| computer_name + wk (day) + user | 19,642,113 | 19,642,113 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + wk (day): 2,684,454 keys appear more than once, 6,443,068 surplus rows; 0 of those keys have identical copies (same values), 2,684,454 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `wk` (primary) | weekstr | 2026-W05 | 2026-W43 | 19,642,113 | 0 | 39 | 39 | 331,943 / 507,323 / 530,537 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_user_all_weekly.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | distinct_pc |
|---|---|---|---|
| d3_users_all | 19,642,113 | 39 | 448,957 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 448,957 |  | <id: 448,957 distinct> |
| `host` | VARCHAR | 0.00% | 448,957 |  | <id: 448,957 distinct> |
| `wk` | VARCHAR | 0.00% | 39 |  | 2026-W40 ; 2026-W37 ; 2026-W29 ; 2026-W38 ; 2026-W36 |
| `user` | VARCHAR | 0.00% | 849,058 |  | <id: 849,058 distinct> |
| `days` | BIGINT | 0.00% | 7 | 1 .. 7 | 1 ; 2 ; 7 ; 6 ; 5 |
| `computer_id` | VARCHAR | 0.00% | 557,503 |  | <id: 557,503 distinct> |
| `serial` | VARCHAR | 0.00% | 448,049 |  | <id: 448,049 distinct> |

Full table: `dict/data__raw__orion__device_user_all_weekly.jsonl_gz.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `computer_name` and `host` are identical in every row
