# data__raw__orion__stability_tanium_targets.jsonl_gz

- **Source id:** `data__raw__orion__stability_tanium_targets.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 7 (total 1.8 MB on disk); first/last modified 2026-10-24 / 2026-10-24
- **Location:** `data/raw/orion/stability_tanium_targets`
- **Rows:** 271,029  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.4 s)

## What one row is

one row per computer_name + day (day) + serial (all 271,029 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 271,029 | 17,285 | 253,744 | no |
| computer_name + day (day) | 271,029 | 270,995 | 34 | no |
| host | 271,029 | 17,285 | 253,744 | no |
| host + day (day) | 271,029 | 270,995 | 34 | no |
| computer_name + day (day) + host | 271,029 | 270,995 | 34 | no |
| computer_name + day (day) + serial | 271,029 | 271,029 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + day (day): 34 keys appear more than once, 34 surplus rows; 0 of those keys have identical copies (same values), 34 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 271,029 | 0 | 7 | 7 | 5,193 / 44,145 / 48,618 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__stability_tanium_targets.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_targets | 271,029 | 7 | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 17,285 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 17,285 |  | <id: 17,285 distinct> |
| `host` | VARCHAR | 0.00% | 17,285 |  | <id: 17,285 distinct> |
| `serial` | VARCHAR | 0.00% | 17,306 |  | <id: 17,306 distinct> |
| `day` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-20 00:00:00 ; 2026-10-13 00:00:00 ; 2026-09-27 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 1 |  | stabilitycheck_win (271,029) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__raw__orion__stability_tanium_targets.jsonl_gz.columns.csv`.

## Anything odd

- `tag_1`: constant column (one distinct value, 0.0% null)
- `tag_count`: constant column (one distinct value, 0.0% null)
- `computer_name` and `host` are identical in every row
