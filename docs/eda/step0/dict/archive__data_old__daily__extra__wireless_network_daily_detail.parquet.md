# archive__data_old__daily__extra__wireless_network_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__wireless_network_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 10.8 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/wireless_network_daily_detail`
- **Rows:** 1,701,827  | **Columns:** 10
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.5 s)

## What one row is

one row per computer_name + load_date (day) + signal_strength (all 1,701,827 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 1,701,827 | 29,417 | 1,672,410 | no |
| computer_name + load_date (day) | 1,701,827 | 1,701,715 | 112 | no |
| computer_name + day (day) | 1,701,827 | 1,701,715 | 112 | no |
| host | 1,701,827 | 29,416 | 1,672,411 | no |
| host + load_date (day) | 1,701,827 | 1,701,690 | 137 | no |
| host + day (day) | 1,701,827 | 1,701,690 | 137 | no |
| ip_address | 73,764 | 164 | 73,600 | no |
| ip_address + load_date (day) | 73,764 | 1,298 | 72,466 | no |
| ip_address + day (day) | 73,764 | 1,298 | 72,466 | no |
| computer_name + load_date (day) + pc_key | 1,701,827 | 1,701,715 | 112 | no |
| computer_name + load_date (day) + n_raw | 1,701,827 | 1,701,715 | 112 | no |
| computer_name + load_date (day) + pulls | 1,701,827 | 1,701,718 | 109 | no |
| computer_name + load_date (day) + signal_strength | 1,701,827 | 1,701,827 | 0 | yes |
| computer_name + load_date (day) + day | 1,701,827 | 1,701,715 | 112 | no |
| computer_name + load_date (day) + ip_address | 1,701,827 | 1,701,715 | 112 | no |
| computer_name + load_date (day) + host | 1,701,827 | 1,701,715 | 112 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 112 keys appear more than once, 112 surplus rows; 0 of those keys have identical copies (same values), 112 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 1,701,827 | 0 | 14 | 14 | 755 / 137,464 / 182,351 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 1,701,827 | 0 | 14 | 14 | 755 / 137,464 / 182,351 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__wireless_network_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 1,701,827 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 29,417 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-09-14 ; 2026-10-14 ; 2026-09-17 ; 2026-08-12 ; 2026-09-04 |
| `computer_name` | VARCHAR | 0.00% | 29,417 |  | <id: 29,417 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-09-14 ; 2026-10-14 ; 2026-09-17 ; 2026-08-12 ; 2026-09-04 |
| `ssid` | VARCHAR | 0.02% | 1,136 |  | <text: length min 2 / median 7 / max 326> |
| `signal_strength` | VARCHAR | 97.45% | 9 |  |  (1,658,143) ; 4 (31,599) ; 5 (6,558) ; 3 (3,088) ; 2 (1,278) |
| `n_raw` | BIGINT | 0.00% | 7 | 1 .. 7 | 1 ; 2 ; 3 ; 4 ; 6 |
| `ip_address` | VARCHAR | 99.93% | 164 |  | <id: 164 distinct> |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (794,425) ; backfill_extra (373,989) ; oct_extend (312,695) ; new_pcs (96,123) ; option_a+sep_incident_pull (73,794) |
| `pc_key` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |

Full table: `dict/archive__data_old__daily__extra__wireless_network_daily_detail.parquet.columns.csv`.

## Anything odd

- `signal_strength`: stored as text but 100.0% of sampled values are numbers
- `signal_strength`: 97.4% blank strings (not null)
- `ip_address`: 4.3% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
