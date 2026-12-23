# data__raw__orion__tanium_targets.jsonl_gz

- **Source id:** `data__raw__orion__tanium_targets.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 12 (total 1.1 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/tanium_targets`
- **Rows:** 142,873  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.6 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + serial -> 142,873 rows, 142,867 distinct, 6 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 142,873 | 7,365 | 135,508 | no |
| computer_name + day (day) | 142,873 | 142,774 | 99 | no |
| host | 142,873 | 7,365 | 135,508 | no |
| host + day (day) | 142,873 | 142,774 | 99 | no |
| computer_name + day (day) + tag_1 | 142,873 | 142,774 | 99 | no |
| computer_name + day (day) + host | 142,873 | 142,774 | 99 | no |
| computer_name + day (day) + serial | 142,873 | 142,867 | 6 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **6** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 57 keys appear more than once, 99 surplus rows; 6 of those keys have identical copies (same values), 51 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-08-03 00:00:00 | 2026-10-23 00:00:00 | 142,873 | 0 | 12 | 12 | 4,271 / 12,264 / 16,925 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__tanium_targets.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_targets | 142,873 | 12 | 2026-08-03 00:00:00 | 2026-10-23 00:00:00 | 7,365 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 7,365 |  | <id: 7,365 distinct> |
| `host` | VARCHAR | 0.00% | 7,365 |  | <id: 7,365 distinct> |
| `serial` | VARCHAR | 0.00% | 7,369 |  | <id: 7,369 distinct> |
| `day` | DATE | 0.00% | 82 | 2026-08-03 .. 2026-10-23 | 2026-08-06 00:00:00 ; 2026-08-18 00:00:00 ; 2026-08-29 00:00:00 ; 2026-08-08 00:00:00 ; 2026-09-08 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 2 |  | storagecheck_win (125,797) ; storagecheck_mac (17,076) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__raw__orion__tanium_targets.jsonl_gz.columns.csv`.

## Anything odd

- `tag_count`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
