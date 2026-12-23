# data__raw__orion__slowness_tanium_targets.jsonl_gz

- **Source id:** `data__raw__orion__slowness_tanium_targets.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 7 (total 2.7 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/slowness_tanium_targets`
- **Rows:** 391,078  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.8 s)

## What one row is

no tested key is unique. Closest: computer_name + day (day) + serial -> 391,078 rows, 391,033 distinct, 45 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 391,078 | 29,348 | 361,730 | no |
| computer_name + day (day) | 391,078 | 390,052 | 1,026 | no |
| host | 391,078 | 29,348 | 361,730 | no |
| host + day (day) | 391,078 | 390,052 | 1,026 | no |
| computer_name + day (day) + tag_1 | 391,078 | 390,052 | 1,026 | no |
| computer_name + day (day) + host | 391,078 | 390,052 | 1,026 | no |
| computer_name + day (day) + serial | 391,078 | 391,033 | 45 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **45** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 331 keys appear more than once, 1,026 surplus rows; 45 of those keys have identical copies (same values), 286 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 391,078 | 0 | 7 | 7 | 7,678 / 63,644 / 73,323 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__slowness_tanium_targets.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_targets | 391,078 | 7 | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 29,348 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 29,348 |  | <id: 29,348 distinct> |
| `host` | VARCHAR | 0.00% | 29,348 |  | <id: 29,348 distinct> |
| `serial` | VARCHAR | 0.01% | 29,381 |  | <id: 29,381 distinct> |
| `day` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-14 00:00:00 ; 2026-10-04 00:00:00 ; 2026-09-20 00:00:00 ; 2026-10-02 00:00:00 ; 2026-09-22 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 2 |  | slownesscheck_win (294,475) ; slownesscheck_mac (96,603) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__raw__orion__slowness_tanium_targets.jsonl_gz.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `tag_count`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
