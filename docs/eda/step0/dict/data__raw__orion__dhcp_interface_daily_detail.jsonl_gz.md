# data__raw__orion__dhcp_interface_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__dhcp_interface_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 500.4 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/dhcp_interface_daily_detail`
- **Rows:** 30,707,867  | **Columns:** 9
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 265.7 s)

## What one row is

no tested key is unique. Closest: ip_address + dataproc_processed_ts (day) + computer_id -> 86,948 rows, 83,785 distinct, 3,163 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 30,707,867 | 344,633 | 30,363,234 | no |
| computer_name + load_date (day) | 30,707,867 | 26,042,130 | 4,665,737 | no |
| computer_name + dataproc_processed_ts (day) | 86,963 | 73,793 | 13,170 | no |
| computer_id | 86,963 | 2,150 | 84,813 | no |
| computer_id + load_date (day) | 86,963 | 74,380 | 12,583 | no |
| computer_id + dataproc_processed_ts (day) | 86,963 | 74,380 | 12,583 | no |
| dhcp_lease_expiration_ts | 30,282,708 | 6,800,488 | 23,482,220 | no |
| dhcp_lease_expiration_ts + load_date (day) | 30,282,708 | 16,809,035 | 13,473,673 | no |
| dhcp_lease_expiration_ts + dataproc_processed_ts (day) | 86,948 | 74,829 | 12,119 | no |
| ip_address | 508,957 | 33,036 | 475,921 | no |
| ip_address + load_date (day) | 508,957 | 461,262 | 47,695 | no |
| ip_address + dataproc_processed_ts (day) | 86,948 | 80,649 | 6,299 | no |
| ip_address + dataproc_processed_ts (day) + computer_id | 86,948 | 83,785 | 3,163 | no |
| ip_address + dataproc_processed_ts (day) + computer_name | 86,948 | 83,756 | 3,192 | no |
| ip_address + dataproc_processed_ts (day) + tanium_collected_ts | 86,948 | 80,649 | 6,299 | no |
| ip_address + dataproc_processed_ts (day) + load_date | 86,948 | 80,649 | 6,299 | no |
| ip_address + dataproc_processed_ts (day) + dhcp_server | 86,948 | 81,384 | 5,564 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **1,570,470** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on ip_address + dataproc_processed_ts (day): 4,915 keys appear more than once, 6,299 surplus rows; 2,734 of those keys have identical copies (same values), 2,181 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 30,707,867 | 0 | 14 | 14 | 852 / 2,472,456 / 2,500,556 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:52:34.355286 | 2026-09-13 13:11:40.327573 | 86,963 | 0 | 7 | 7 | 5,408 / 14,119 / 15,954 | none |
| `tanium_collected_ts` | str | 2026-07-27 12:00:30 | 2026-09-13 12:11:31 | 86,963 | 0 | 7 | 7 | 5,408 / 14,119 / 15,954 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__dhcp_interface_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 28,675,179 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 344,633 |
| option_a | 1,002,286 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 13,107 |
| backfill_extra | 422,036 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 12,388 |
| oct_extend | 376,446 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 24,505 |
| new_pcs | 111,286 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,150 |
| sep_incident_pull | 86,963 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 2,040 |
| text_pcs | 33,671 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 344,633 |  | <id: 344,633 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-24 00:00:00 ; 2026-07-27 00:00:00 ; 2026-07-31 00:00:00 ; 2026-09-13 00:00:00 ; 2026-10-16 00:00:00 |
| `interface_alias` | VARCHAR | 0.01% | 357 |  | <text: length min 0 / median 8 / max 326> |
| `dhcp_lease_expiration_ts` | VARCHAR | 1.48% | 6,800,488 |  | <id: 6,800,488 distinct> |
| `ip_address` | VARCHAR | 98.35% | 33,036 |  | <id: 33,036 distinct> |
| `dhcp_server` | VARCHAR | 98.34% | 9,278 |  | <id: 9,278 distinct> |
| `computer_id` | VARCHAR | 99.72% | 2,150 |  | <id: 2,150 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.72% | 49 |  | 2026-08-24 12:58:38.003689+00:00 ; 2026-09-09 12:59:14.666659+00:00 ; 2026-08-08 12:52:47.060802+00:00 ; 2026-09-03 12:56:16.058099+00:00 ; 2026-08-20 12:55:50.416408+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.72% | 49 |  | 2026-08-24 12:01:55+00:00 ; 2026-09-09 12:10:35+00:00 ; 2026-08-08 12:10:58+00:00 ; 2026-09-03 12:10:41+00:00 ; 2026-08-20 12:10:54+00:00 |

Full table: `dict/data__raw__orion__dhcp_interface_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `interface_alias`: 0.0% blank strings (not null)
- `dhcp_lease_expiration_ts`: 0.1% blank strings (not null)
- `ip_address`: 0.0% blank strings (not null)
- `dhcp_server`: 0.0% blank strings (not null)
- 70,656 of 30,707,867 rows have a primary-date week different from the week in their file path
