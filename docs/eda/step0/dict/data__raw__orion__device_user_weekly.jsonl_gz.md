# data__raw__orion__device_user_weekly.jsonl_gz

- **Source id:** `data__raw__orion__device_user_weekly.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 27 (total 101.3 MB on disk); first/last modified 2026-10-23 / 2026-10-24
- **Location:** `data/raw/orion/device_user_weekly`
- **Rows:** 8,913,857  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 43.5 s)

## What one row is

no tested key is unique. Closest: computer_name + wk (day) + user_days -> 8,913,857 rows, 8,912,493 distinct, 1,364 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,913,857 | 386,581 | 8,527,276 | no |
| computer_name + wk (day) | 8,913,857 | 8,583,793 | 330,064 | no |
| computer_name + wk (day) + top_user_days | 8,913,857 | 8,881,936 | 31,921 | no |
| computer_name + wk (day) + distinct_users | 8,913,857 | 8,630,007 | 283,850 | no |
| computer_name + wk (day) + user_days | 8,913,857 | 8,912,493 | 1,364 | no |
| computer_name + wk (day) + top_user | 8,913,857 | 8,629,005 | 284,852 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **1,100** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + wk (day): 330,064 keys appear more than once, 330,064 surplus rows; 1,100 of those keys have identical copies (same values), 328,964 have differing values; 330,064 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `wk` (primary) | weekstr | 2026-W18 | 2026-W43 | 8,913,857 | 0 | 26 | 26 | 307,743 / 336,266 / 664,611 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__device_user_weekly.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | distinct_pc |
|---|---|---|---|
| fleet_users | 8,582,101 | 26 | 385,599 |
| newest_users | 331,756 | 1 | 331,756 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 386,581 |  | <id: 386,581 distinct> |
| `wk` | VARCHAR | 0.00% | 26 |  | 2026-W43 (664,611) ; 2026-W31 (344,804) ; 2026-W32 (344,473) ; 2026-W33 (343,610) ; 2026-W34 (343,362) |
| `top_user` | VARCHAR | 0.00% | 489,152 |  | <id: 489,152 distinct> |
| `top_user_days` | BIGINT | 0.00% | 7 | 1 .. 7 | 7 ; 3 ; 5 ; 2 ; 4 |
| `distinct_users` | BIGINT | 0.00% | 98 | 1 .. 395 | 1 ; 5 ; 2 ; 3 ; 4 |
| `user_days` | BIGINT | 0.00% | 209 | 1 .. 1417 | <id: 209 distinct> |

Full table: `dict/data__raw__orion__device_user_weekly.jsonl_gz.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
