# archive__data_old__daily__extra__network_adapter_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__network_adapter_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 21.9 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/network_adapter_daily_detail`
- **Rows:** 8,317,030  | **Columns:** 13
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 4.2 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + adapter_name -> 8,317,030 rows, 8,311,642 distinct, 5,388 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 8,317,030 | 39,424 | 8,277,606 | no |
| computer_name + load_date (day) | 8,317,030 | 2,162,309 | 6,154,721 | no |
| computer_name + day (day) | 8,317,030 | 2,162,309 | 6,154,721 | no |
| host | 8,317,030 | 37,013 | 8,280,017 | no |
| host + load_date (day) | 8,317,030 | 2,159,630 | 6,157,400 | no |
| host + day (day) | 8,317,030 | 2,159,630 | 6,157,400 | no |
| computer_name + load_date (day) + adapter_type | 8,317,030 | 2,708,961 | 5,608,069 | no |
| computer_name + load_date (day) + adapter_manufacturer | 8,317,030 | 2,242,243 | 6,074,787 | no |
| computer_name + load_date (day) + network_connection_id | 8,317,030 | 4,501,086 | 3,815,944 | no |
| computer_name + load_date (day) + adapter_name | 8,317,030 | 8,311,642 | 5,388 | no |
| computer_name + load_date (day) + adapter_speed | 8,317,030 | 4,743,006 | 3,574,024 | no |
| computer_name + load_date (day) + pc_key | 8,317,030 | 2,162,309 | 6,154,721 | no |
| computer_name + load_date (day) + pulls | 8,317,030 | 2,181,808 | 6,135,222 | no |
| computer_name + load_date (day) + day | 8,317,030 | 2,162,309 | 6,154,721 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 1,813,116 keys appear more than once, 6,154,721 surplus rows; 0 of those keys have identical copies (same values), 1,813,116 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 8,317,030 | 0 | 14 | 14 | 4,213 / 675,203 / 890,926 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 8,317,030 | 0 | 14 | 14 | 4,213 / 675,203 / 890,926 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__network_adapter_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 8,317,030 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 39,424 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-08-26 ; 2026-09-19 ; 2026-08-27 ; 2026-10-01 ; 2026-09-15 |
| `computer_name` | VARCHAR | 0.00% | 39,424 |  | <id: 39,424 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-08-26 ; 2026-09-19 ; 2026-08-27 ; 2026-10-01 ; 2026-09-15 |
| `adapter_name` | VARCHAR | 0.01% | 352 |  | <id: 352 distinct> |
| `adapter_type` | VARCHAR | 2.16% | 14 |  | Ethernet 802.3 (7,108,784) ; Ethernet (465,443) ; AirPort (459,930) ;  (179,500) ; 以太网 802.3 (96,067) |
| `adapter_speed` | VARCHAR | 1.16% | 785 |  | <string, 785 distinct; length 0/9/21> |
| `network_connection_id` | VARCHAR | 64.72% | 257 |  | <string, 257 distinct; length 0/0/30> |
| `n_raw` | BIGINT | 0.00% | 173 | 1 .. 390 | 1 ; 2 ; 12 ; 3 ; 19 |
| `adapter_manufacturer` | VARCHAR | 95.85% | 19 |  | Microsoft (188,734) ; unavailable (58,567) ; Intel Corporation (31,281) ; Intel (27,002) ; Realtek (22,794) |
| `mac_address` | VARCHAR | 73.28% | 79,011 |  | <id: 79,011 distinct> |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (3,766,918) ; backfill_extra (1,901,455) ; oct_extend (1,508,672) ; new_pcs (533,413) ; option_a+sep_incident_pull (349,825) |
| `pc_key` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |

Full table: `dict/archive__data_old__daily__extra__network_adapter_daily_detail.parquet.columns.csv`.

## Anything odd

- `adapter_name`: 0.0% blank strings (not null)
- `adapter_type`: 2.2% blank strings (not null)
- `adapter_speed`: 1.2% blank strings (not null)
- `network_connection_id`: 41.9% blank strings (not null)
- `adapter_manufacturer`: 0.1% blank strings (not null)
- `mac_address`: 0.3% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
