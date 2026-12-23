# data__store__fleet__extra__d3_targets__stability_tanium_targets.parquet

- **Source id:** `data__store__fleet__extra__d3_targets__stability_tanium_targets.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 7 (total 1.1 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_targets__stability_tanium_targets`
- **Rows:** 271,029  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.6 s)

## What one row is

one row per pc_key + date (day) + serial (all 271,029 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 271,029 | 17,285 | 253,744 | no |
| pc_key + date (day) | 271,029 | 270,995 | 34 | no |
| pc_key + day (day) | 271,029 | 270,995 | 34 | no |
| serial | 271,029 | 17,306 | 253,723 | no |
| serial + date (day) | 271,029 | 270,988 | 41 | no |
| serial + day (day) | 271,029 | 270,988 | 41 | no |
| pc_key + date (day) + day | 271,029 | 270,995 | 34 | no |
| pc_key + date (day) + serial | 271,029 | 271,029 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on pc_key + date (day): 34 keys appear more than once, 34 surplus rows; 0 of those keys have identical copies (same values), 34 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 271,029 | 0 | 7 | 7 | 5,193 / 44,145 / 48,618 | none |
| `day` | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 271,029 | 0 | 7 | 7 | 5,193 / 44,145 / 48,618 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_targets__stability_tanium_targets.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 271,029 | 7 | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 17,285 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 17,285 |  | <id: 17,285 distinct> |
| `date` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-19 00:00:00 ; 2026-10-16 00:00:00 ; 2026-09-25 00:00:00 |
| `serial` | VARCHAR | 0.00% | 17,306 |  | <id: 17,306 distinct> |
| `day` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-21 00:00:00 ; 2026-10-23 00:00:00 ; 2026-10-19 00:00:00 ; 2026-10-16 00:00:00 ; 2026-09-25 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 1 |  | stabilitycheck_win (271,029) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__store__fleet__extra__d3_targets__stability_tanium_targets.parquet.columns.csv`.

## Anything odd

- `tag_1`: constant column (one distinct value, 0.0% null)
- `tag_count`: constant column (one distinct value, 0.0% null)
- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
