# archive__data_old__daily__extra__dhcp_interface_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__dhcp_interface_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 20.3 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/dhcp_interface_daily_detail`
- **Rows:** 1,895,221  | **Columns:** 11
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 1.9 s)

## What one row is

no tested key is unique. Closest: ip_address + load_date (day) + pc_key -> 482,570 rows, 482,560 distinct, 10 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 1,895,221 | 29,417 | 1,865,804 | no |
| computer_name + load_date (day) | 1,895,221 | 1,701,718 | 193,503 | no |
| computer_name + day (day) | 1,895,221 | 1,701,718 | 193,503 | no |
| host | 1,895,221 | 29,416 | 1,865,805 | no |
| host + load_date (day) | 1,895,221 | 1,701,693 | 193,528 | no |
| host + day (day) | 1,895,221 | 1,701,693 | 193,528 | no |
| dhcp_lease_expiration_ts | 1,495,980 | 938,766 | 557,214 | no |
| dhcp_lease_expiration_ts + load_date (day) | 1,495,980 | 1,347,359 | 148,621 | no |
| dhcp_lease_expiration_ts + day (day) | 1,495,980 | 1,347,359 | 148,621 | no |
| ip_address | 482,570 | 32,921 | 449,649 | no |
| ip_address + load_date (day) | 482,570 | 451,737 | 30,833 | no |
| ip_address + day (day) | 482,570 | 451,737 | 30,833 | no |
| ip_address + load_date (day) + interface_alias | 482,570 | 453,811 | 28,759 | no |
| ip_address + load_date (day) + pc_key | 482,570 | 482,560 | 10 | no |
| ip_address + load_date (day) + computer_name | 482,570 | 482,560 | 10 | no |
| ip_address + load_date (day) + n_raw | 482,570 | 452,102 | 30,468 | no |
| ip_address + load_date (day) + pulls | 482,570 | 454,786 | 27,784 | no |
| ip_address + load_date (day) + day | 482,570 | 451,737 | 30,833 | no |
| ip_address + load_date (day) + dhcp_server | 482,570 | 456,326 | 26,244 | no |
| ip_address + load_date (day) + host | 482,570 | 482,560 | 10 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on ip_address + load_date (day): 11,579 keys appear more than once, 30,833 surplus rows; 0 of those keys have identical copies (same values), 11,579 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 1,895,221 | 0 | 14 | 14 | 850 / 152,247 / 205,230 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 1,895,221 | 0 | 14 | 14 | 850 / 152,247 / 205,230 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__dhcp_interface_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 1,895,221 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 29,417 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-09-20 ; 2026-08-05 ; 2026-09-01 ; 2026-09-28 ; 2026-10-11 |
| `computer_name` | VARCHAR | 0.00% | 29,417 |  | <id: 29,417 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-09-20 ; 2026-08-05 ; 2026-09-01 ; 2026-09-28 ; 2026-10-11 |
| `interface_alias` | VARCHAR | 0.02% | 105 |  | <string, 105 distinct; length 3/8/266> |
| `dhcp_lease_expiration_ts` | VARCHAR | 21.16% | 938,766 |  | <id: 938,766 distinct> |
| `n_raw` | BIGINT | 0.00% | 5 | 1 .. 5 | 1 ; 2 |
| `ip_address` | VARCHAR | 74.58% | 32,921 |  | <id: 32,921 distinct> |
| `dhcp_server` | VARCHAR | 74.54% | 9,276 |  | <id: 9,276 distinct> |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (891,422) ; backfill_extra (398,959) ; oct_extend (350,537) ; new_pcs (111,149) ; option_a+sep_incident_pull (83,653) |
| `pc_key` | VARCHAR | 0.00% | 29,416 |  | <id: 29,416 distinct> |

Full table: `dict/archive__data_old__daily__extra__dhcp_interface_daily_detail.parquet.columns.csv`.

## Anything odd

- `dhcp_lease_expiration_ts`: 0.1% blank strings (not null)
- `ip_address`: 0.0% blank strings (not null)
- `dhcp_server`: 0.0% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
