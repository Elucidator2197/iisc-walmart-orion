# data__raw__orion__network_adapter_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__network_adapter_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 1,531.6 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/network_adapter_daily_detail`
- **Rows (full data):** 123,181,289  | **Columns:** 11
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 6,192,151 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 43.3 s)

## What one row is

no tested key is unique. Closest: mac_address + dataproc_processed_ts (day) + computer_id -> 16,989 rows, 16,338 distinct, 651 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 6,192,151 | 19,725 | 6,172,426 | no |
| computer_name + load_date (day) | 6,192,151 | 1,464,224 | 4,727,927 | no |
| computer_name + dataproc_processed_ts (day) | 16,989 | 5,161 | 11,828 | no |
| mac_address | 108,790 | 10,374 | 98,416 | no |
| mac_address + load_date (day) | 108,790 | 103,696 | 5,094 | no |
| mac_address + dataproc_processed_ts (day) | 16,989 | 15,751 | 1,238 | no |
| mac_address + dataproc_processed_ts (day) + adapter_manufacturer | 16,989 | 15,882 | 1,107 | no |
| mac_address + dataproc_processed_ts (day) + adapter_type | 16,989 | 15,751 | 1,238 | no |
| mac_address + dataproc_processed_ts (day) + computer_id | 16,989 | 16,338 | 651 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **347,204** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on mac_address + dataproc_processed_ts (day): 739 keys appear more than once, 1,238 surplus rows; 323 of those keys have identical copies (same values), 416 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 123,181,289 | None | 14 | 14 | 4,222 / 9,916,929 / 10,036,728 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:52:23.104801 | 2026-09-13 13:28:05.510934 | 418,397 | None | 7 | 7 | 27,153 / 66,686 / 76,953 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:21:19 | 418,397 | None | 7 | 7 | 27,153 / 66,686 / 76,953 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__network_adapter_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 114,246,109 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 395,456 |
| option_a | 4,293,121 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 17,193 |
| backfill_extra | 1,908,400 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 16,654 |
| oct_extend | 1,633,488 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 32,329 |
| new_pcs | 534,013 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 3,565 |
| sep_incident_pull | 418,397 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 3,060 |
| text_pcs | 147,761 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 19,725 |  | <id: 19,725 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-27 00:00:00 ; 2026-10-19 00:00:00 ; 2026-10-12 00:00:00 ; 2026-09-22 00:00:00 ; 2026-10-03 00:00:00 |
| `adapter_name` | VARCHAR | 0.00% | 280 |  | <id: 280 distinct> |
| `adapter_type` | VARCHAR | 1.81% | 13 |  | Ethernet 802.3 (5,573,992) ; Ethernet (186,258) ; AirPort (183,384) ; 以太网 802.3 (130,166) ;  (112,076) |
| `adapter_speed` | VARCHAR | 1.32% | 742 |  | <string, 742 distinct; length 0/9/16> |
| `network_connection_id` | VARCHAR | 59.54% | 265 |  | <string, 265 distinct; length 0/0/31> |
| `mac_address` | VARCHAR | 98.26% | 10,374 |  | <id: 10,374 distinct> |
| `computer_id` | VARCHAR | 99.73% | 142 |  | <id: 142 distinct> |
| `adapter_manufacturer` | VARCHAR | 99.73% | 11 |  | Microsoft (9,174) ; unavailable (2,583) ; Intel Corporation (1,507) ; Realtek (1,421) ; Intel (1,327) |
| `dataproc_processed_ts` | VARCHAR | 99.73% | 98 |  | 2026-08-01 16:30:40.389170+00:00 ; 2026-08-06 12:52:35.854295+00:00 ; 2026-08-18 12:55:17.129408+00:00 ; 2026-08-22 12:56:45.832903+00:00 ; 2026-08-29 12:55:07.671156+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.73% | 98 |  | 2026-08-01 11:16:00+00:00 ; 2026-08-06 11:15:58+00:00 ; 2026-08-18 12:02:00+00:00 ; 2026-08-22 12:02:29+00:00 ; 2026-08-29 12:11:52+00:00 |

Full table: `dict/data__raw__orion__network_adapter_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `adapter_type`: 1.8% blank strings (not null)
- `adapter_speed`: 1.3% blank strings (not null)
- `network_connection_id`: 58.0% blank strings (not null)
- `mac_address`: 0.0% blank strings (not null)
- `adapter_manufacturer`: 0.0% blank strings (not null)
- 339,783 of 123,181,289 rows have a primary-date week different from the week in their file path
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
