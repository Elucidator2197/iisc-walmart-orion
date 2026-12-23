# data__store__fleet__extra__d3_targets__slowness_tanium_targets.parquet

- **Source id:** `data__store__fleet__extra__d3_targets__slowness_tanium_targets.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 7 (total 2.0 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_targets__slowness_tanium_targets`
- **Rows:** 391,078  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.8 s)

## What one row is

no tested key is unique. Closest: serial + date (day) + pc_key -> 391,078 rows, 391,033 distinct, 45 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 391,078 | 29,348 | 361,730 | no |
| pc_key + date (day) | 391,078 | 390,052 | 1,026 | no |
| pc_key + day (day) | 391,078 | 390,052 | 1,026 | no |
| serial | 391,078 | 29,381 | 361,697 | no |
| serial + date (day) | 391,078 | 390,962 | 116 | no |
| serial + day (day) | 391,078 | 390,962 | 116 | no |
| serial + date (day) + pc_key | 391,078 | 391,033 | 45 | no |
| serial + date (day) + tag_1 | 391,078 | 390,969 | 109 | no |
| serial + date (day) + day | 391,078 | 390,962 | 116 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **45** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on serial + date (day): 97 keys appear more than once, 116 surplus rows; 45 of those keys have identical copies (same values), 52 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 391,078 | 0 | 7 | 7 | 7,678 / 63,644 / 73,323 | none |
| `day` | date | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 391,078 | 0 | 7 | 7 | 7,678 / 63,644 / 73,323 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_targets__slowness_tanium_targets.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 391,078 | 7 | 2026-09-13 00:00:00 | 2026-10-23 00:00:00 | 29,348 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 29,348 |  | <id: 29,348 distinct> |
| `date` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-18 00:00:00 ; 2026-09-28 00:00:00 ; 2026-09-14 00:00:00 ; 2026-10-01 00:00:00 ; 2026-09-22 00:00:00 |
| `serial` | VARCHAR | 0.01% | 29,381 |  | <id: 29,381 distinct> |
| `day` | DATE | 0.00% | 41 | 2026-09-13 .. 2026-10-23 | 2026-10-18 00:00:00 ; 2026-09-28 00:00:00 ; 2026-09-14 00:00:00 ; 2026-10-01 00:00:00 ; 2026-09-22 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 2 |  | slownesscheck_win (294,475) ; slownesscheck_mac (96,603) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__store__fleet__extra__d3_targets__slowness_tanium_targets.parquet.columns.csv`.

## Anything odd

- `serial`: 0.0% blank strings (not null)
- `tag_count`: constant column (one distinct value, 0.0% null)
- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
