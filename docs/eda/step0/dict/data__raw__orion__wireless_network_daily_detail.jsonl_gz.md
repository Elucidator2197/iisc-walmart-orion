# data__raw__orion__wireless_network_daily_detail.jsonl_gz

- **Source id:** `data__raw__orion__wireless_network_daily_detail.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 69 (total 268.3 MB on disk); first/last modified 2026-09-13 / 2026-10-23
- **Location:** `data/raw/orion/wireless_network_daily_detail`
- **Rows:** 28,040,519  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 147.6 s)

## What one row is

no tested key is unique. Closest: computer_id + load_date (day) -> 77,097 rows, 74,379 distinct, 2,718 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 28,040,519 | 344,638 | 27,695,881 | no |
| computer_name + load_date (day) | 28,040,519 | 26,041,884 | 1,998,635 | no |
| computer_name + dataproc_processed_ts (day) | 77,097 | 73,794 | 3,303 | no |
| computer_id | 77,097 | 2,150 | 74,947 | no |
| computer_id + load_date (day) | 77,097 | 74,379 | 2,718 | no |
| computer_id + dataproc_processed_ts (day) | 77,097 | 74,379 | 2,718 | no |
| ip_address | 77,067 | 164 | 76,903 | no |
| ip_address + load_date (day) | 77,067 | 1,298 | 75,769 | no |
| ip_address + dataproc_processed_ts (day) | 77,067 | 1,298 | 75,769 | no |
| computer_id + load_date (day) + dataproc_processed_ts | 77,097 | 74,379 | 2,718 | no |
| computer_id + load_date (day) + computer_name | 77,097 | 74,379 | 2,718 | no |
| computer_id + load_date (day) + signal_strength | 77,097 | 74,379 | 2,718 | no |
| computer_id + load_date (day) + tanium_collected_ts | 77,097 | 74,379 | 2,718 | no |
| computer_id + load_date (day) + ip_address | 77,097 | 74,379 | 2,718 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **1,922,515** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_id + load_date (day): 2,658 keys appear more than once, 2,718 surplus rows; 2,658 of those keys have identical copies (same values), 0 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | date | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 28,040,519 | 0 | 14 | 14 | 763 / 2,256,336 / 2,279,321 | none |
| `dataproc_processed_ts` | str | 2026-07-27 12:52:56.591110 | 2026-09-13 13:11:49.179765 | 77,097 | 0 | 7 | 7 | 4,752 / 12,497 / 14,152 | none |
| `tanium_collected_ts` | str | 2026-07-27 11:15:57 | 2026-09-13 12:11:35 | 77,097 | 0 | 7 | 7 | 4,752 / 12,497 / 14,152 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__wireless_network_daily_detail.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| fleet_uniform | 26,229,032 | 13 | 2026-07-27 00:00:00 | 2026-10-21 00:00:00 | 344,638 |
| option_a | 897,558 | 11 | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 13,107 |
| backfill_extra | 374,620 | 11 | 2026-07-27 00:00:00 | 2026-10-07 00:00:00 | 12,388 |
| oct_extend | 336,989 | 3 | 2026-10-08 00:00:00 | 2026-10-21 00:00:00 | 24,505 |
| new_pcs | 96,648 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,150 |
| sep_incident_pull | 77,097 | 3 | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 2,040 |
| text_pcs | 28,575 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 922 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 344,638 |  | <id: 344,638 distinct> |
| `load_date` | DATE | 0.00% | 89 | 2026-07-25 .. 2026-10-21 | 2026-09-19 00:00:00 ; 2026-08-03 00:00:00 ; 2026-10-09 00:00:00 ; 2026-09-09 00:00:00 ; 2026-09-21 00:00:00 |
| `ssid` | VARCHAR | 0.01% | 8,258 |  | <text: length min 0 / median 7 / max 326> |
| `signal_strength` | VARCHAR | 97.90% | 10 |  |  (27,447,427) ; 4 (433,203) ; 5 (84,477) ; 3 (43,875) ; 2 (18,817) |
| `computer_id` | VARCHAR | 99.73% | 2,150 |  | <id: 2,150 distinct> |
| `ip_address` | VARCHAR | 100.00% | 164 |  | <id: 164 distinct> |
| `dataproc_processed_ts` | VARCHAR | 99.73% | 49 |  | 2026-08-22 12:57:09.946501+00:00 ; 2026-08-03 12:53:31.287378+00:00 ; 2026-08-16 12:58:07.655131+00:00 ; 2026-08-17 12:55:22.281961+00:00 ; 2026-08-09 12:51:38.905667+00:00 |
| `tanium_collected_ts` | VARCHAR | 99.73% | 49 |  | 2026-08-22 12:00:49+00:00 ; 2026-08-03 11:15:53+00:00 ; 2026-08-16 12:01:00+00:00 ; 2026-08-17 12:00:27+00:00 ; 2026-08-09 11:16:01+00:00 |

Full table: `dict/data__raw__orion__wireless_network_daily_detail.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name`: 0.0% blank strings (not null)
- `ssid`: 0.0% blank strings (not null)
- `signal_strength`: stored as text but 99.8% of sampled values are numbers
- `signal_strength`: 97.9% blank strings (not null)
- `ip_address`: 0.3% blank strings (not null)
- 62,694 of 28,040,519 rows have a primary-date week different from the week in their file path
