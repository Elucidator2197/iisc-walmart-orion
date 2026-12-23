# data__store__fleet__extra__d3_users_all__device_user_all_weekly.parquet

- **Source id:** `data__store__fleet__extra__d3_users_all__device_user_all_weekly.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 223.6 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_users_all__device_user_all_weekly`
- **Rows:** 19,642,113  | **Columns:** 5
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 7.1 s)

## What one row is

one row per pc_key + week (day) + user (all 19,642,113 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 19,642,113 | 448,957 | 19,193,156 | no |
| pc_key + week (day) | 19,642,113 | 13,199,045 | 6,443,068 | no |
| pc_key + wk (day) | 19,642,113 | 13,199,045 | 6,443,068 | no |
| pc_key + week (day) + days | 19,642,113 | 16,386,417 | 3,255,696 | no |
| pc_key + week (day) + wk | 19,642,113 | 13,199,045 | 6,443,068 | no |
| pc_key + week (day) + user | 19,642,113 | 19,642,113 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on pc_key + week (day): 2,684,454 keys appear more than once, 6,443,068 surplus rows; 0 of those keys have identical copies (same values), 2,684,454 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `week` (primary) | weekstr | 2026-W05 | 2026-W43 | 19,642,113 | 0 | 39 | 39 | 331,943 / 507,323 / 530,537 | none |
| `wk` | weekstr | 2026-W05 | 2026-W43 | 19,642,113 | 0 | 39 | 39 | 331,943 / 507,323 / 530,537 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_users_all__device_user_all_weekly.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | distinct_pc |
|---|---|---|---|
| <W> | 19,642,113 | 39 | 448,957 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 448,957 |  | <id: 448,957 distinct> |
| `week` | VARCHAR | 0.00% | 39 |  | 2026-W21 ; 2026-W19 ; 2026-W12 ; 2026-W28 ; 2026-W27 |
| `wk` | VARCHAR | 0.00% | 39 |  | 2026-W21 ; 2026-W19 ; 2026-W12 ; 2026-W28 ; 2026-W27 |
| `user` | VARCHAR | 0.00% | 849,058 |  | <id: 849,058 distinct> |
| `days` | BIGINT | 0.00% | 7 | 1 .. 7 | 1 ; 7 ; 3 ; 2 ; 5 |

Full table: `dict/data__store__fleet__extra__d3_users_all__device_user_all_weekly.parquet.columns.csv`.

## Anything odd

- `week` and `wk` are identical in every row

## Schema variation between files

All files have the same column names and types.
