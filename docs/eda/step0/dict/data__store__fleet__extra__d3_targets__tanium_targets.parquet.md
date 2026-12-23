# data__store__fleet__extra__d3_targets__tanium_targets.parquet

- **Source id:** `data__store__fleet__extra__d3_targets__tanium_targets.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 12 (total 0.9 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_targets__tanium_targets`
- **Rows:** 142,873  | **Columns:** 6
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.5 s)

## What one row is

no tested key is unique. Closest: serial + date (day) + pc_key -> 142,873 rows, 142,867 distinct, 6 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 142,873 | 7,365 | 135,508 | no |
| pc_key + date (day) | 142,873 | 142,774 | 99 | no |
| pc_key + day (day) | 142,873 | 142,774 | 99 | no |
| serial | 142,873 | 7,369 | 135,504 | no |
| serial + date (day) | 142,873 | 142,811 | 62 | no |
| serial + day (day) | 142,873 | 142,811 | 62 | no |
| serial + date (day) + pc_key | 142,873 | 142,867 | 6 | no |
| serial + date (day) + tag_1 | 142,873 | 142,811 | 62 | no |
| serial + date (day) + day | 142,873 | 142,811 | 62 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **6** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on serial + date (day): 46 keys appear more than once, 62 surplus rows; 6 of those keys have identical copies (same values), 40 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-08-03 00:00:00 | 2026-10-23 00:00:00 | 142,873 | 0 | 12 | 12 | 4,271 / 12,264 / 16,925 | none |
| `day` | date | 2026-08-03 00:00:00 | 2026-10-23 00:00:00 | 142,873 | 0 | 12 | 12 | 4,271 / 12,264 / 16,925 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_targets__tanium_targets.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 142,873 | 12 | 2026-08-03 00:00:00 | 2026-10-23 00:00:00 | 7,365 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 7,365 |  | <id: 7,365 distinct> |
| `date` | DATE | 0.00% | 82 | 2026-08-03 .. 2026-10-23 | 2026-08-09 00:00:00 ; 2026-08-18 00:00:00 ; 2026-08-24 00:00:00 ; 2026-09-08 00:00:00 ; 2026-10-06 00:00:00 |
| `serial` | VARCHAR | 0.00% | 7,369 |  | <id: 7,369 distinct> |
| `day` | DATE | 0.00% | 82 | 2026-08-03 .. 2026-10-23 | 2026-08-09 00:00:00 ; 2026-08-18 00:00:00 ; 2026-08-24 00:00:00 ; 2026-09-08 00:00:00 ; 2026-10-06 00:00:00 |
| `tag_1` | VARCHAR | 0.00% | 2 |  | storagecheck_win (125,797) ; storagecheck_mac (17,076) |
| `tag_count` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |

Full table: `dict/data__store__fleet__extra__d3_targets__tanium_targets.parquet.columns.csv`.

## Anything odd

- `tag_count`: constant column (one distinct value, 0.0% null)
- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
