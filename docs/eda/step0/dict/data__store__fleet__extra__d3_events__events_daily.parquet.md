# data__store__fleet__extra__d3_events__events_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_events__events_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 38 (total 567.6 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_events__events_daily`
- **Rows:** 87,321,504  | **Columns:** 17
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 46.6 s)

## What one row is

one row per pc_key + date (day) (all 87,321,504 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key | 87,321,504 | 448,365 | 86,873,139 | no |
| pc_key + date (day) | 87,321,504 | 87,321,504 | 0 | yes |
| pc_key + day (day) | 87,321,504 | 87,321,504 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-05 00:00:00 | 2026-10-23 00:00:00 | 87,321,504 | 0 | 38 | 38 | 1,338,223 / 2,337,055 / 2,385,488 | none |
| `day` | date | 2026-02-05 00:00:00 | 2026-10-23 00:00:00 | 87,321,504 | 0 | 38 | 38 | 1,338,223 / 2,337,055 / 2,385,488 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_events__events_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 87,321,504 | 38 | 2026-02-05 00:00:00 | 2026-10-23 00:00:00 | 448,365 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 448,365 |  | <id: 448,365 distinct> |
| `date` | DATE | 0.00% | 261 | 2026-02-05 .. 2026-10-23 | 2026-03-07 00:00:00 ; 2026-05-10 00:00:00 ; 2026-07-15 00:00:00 ; 2026-05-19 00:00:00 ; 2026-09-26 00:00:00 |
| `day` | DATE | 0.00% | 261 | 2026-02-05 .. 2026-10-23 | 2026-03-07 00:00:00 ; 2026-05-10 00:00:00 ; 2026-07-15 00:00:00 ; 2026-05-19 00:00:00 ; 2026-09-26 00:00:00 |
| `ev_process_network_latency` | BIGINT | 0.00% | 2,618 | 0 .. 28707 | 4 ; 1 ; 7 ; 0 ; 15 |
| `ev_app_crash` | BIGINT | 0.00% | 1,633 | 0 .. 6205 | 0 ; 240 ; 4 ; 207 ; 1 |
| `ev_memory` | BIGINT | 0.00% | 471 | 0 .. 612 | 3 ; 0 ; 1 ; 18 ; 11 |
| `ev_wifi_signal` | BIGINT | 0.00% | 702 | 0 .. 2844 | 0 ; 6 ; 3 ; 27 ; 9 |
| `ev_network_outage` | BIGINT | 0.00% | 309 | 0 .. 666 | 0 ; 4 ; 1 ; 2 ; 3 |
| `ev_cpu` | BIGINT | 0.00% | 454 | 0 .. 956 | 0 ; 3 ; 1 ; 2 ; 9 |
| `ev_disk_capacity` | BIGINT | 0.00% | 669 | 0 .. 1438 | 0 ; 2 ; 4 ; 9 ; 153 |
| `ev_disk_latency` | BIGINT | 0.00% | 580 | 0 .. 703 | 0 ; 1 ; 6 ; 4 ; 16 |
| `ev_boot_time` | BIGINT | 0.00% | 102 | 0 .. 197 | 0 ; 1 ; 2 ; 3 ; 4 |
| `ev_logon_time` | BIGINT | 0.00% | 33 | 0 .. 82 | 0 ; 1 ; 2 ; 4 ; 3 |
| `ev_system_crash` | BIGINT | 0.00% | 121 | 0 .. 348 | 0 ; 1 ; 3 ; 5 ; 2 |
| `ev_no_results` | BIGINT | 0.00% | 846 | 0 .. 51269 | 9 ; 11 ; 10 ; 8 ; 0 |
| `ev_other_text` | BIGINT | 0.00% | 154 | 0 .. 594 | 0 ; 11 ; 1 ; 3 ; 2 |
| `ev_rows` | BIGINT | 0.00% | 3,196 | 1 .. 51269 | 16 ; 250 ; 256 ; 11 ; 28 |

Full table: `dict/data__store__fleet__extra__d3_events__events_daily.parquet.columns.csv`.

## Anything odd

- `date` and `day` are identical in every row

## Schema variation between files

All files have the same column names and types.
