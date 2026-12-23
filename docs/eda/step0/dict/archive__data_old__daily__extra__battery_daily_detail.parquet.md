# archive__data_old__daily__extra__battery_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__battery_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 18.5 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/battery_daily_detail`
- **Rows:** 2,198,504  | **Columns:** 13
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 2.0 s)

## What one row is

no tested key is unique. Closest: computer_name + load_date (day) + designed_capacity_mwh -> 2,198,504 rows, 2,197,210 distinct, 1,294 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 2,198,504 | 39,424 | 2,159,080 | no |
| computer_name + load_date (day) | 2,198,504 | 2,162,251 | 36,253 | no |
| computer_name + day (day) | 2,198,504 | 2,162,251 | 36,253 | no |
| host | 2,198,504 | 37,013 | 2,161,491 | no |
| host + load_date (day) | 2,198,504 | 2,159,610 | 38,894 | no |
| host + day (day) | 2,198,504 | 2,159,610 | 38,894 | no |
| computer_name + load_date (day) + pc_key | 2,198,504 | 2,162,251 | 36,253 | no |
| computer_name + load_date (day) + pulls | 2,198,504 | 2,162,272 | 36,232 | no |
| computer_name + load_date (day) + battery_condition | 2,198,504 | 2,162,504 | 36,000 | no |
| computer_name + load_date (day) + n_raw | 2,198,504 | 2,162,423 | 36,081 | no |
| computer_name + load_date (day) + day | 2,198,504 | 2,162,251 | 36,253 | no |
| computer_name + load_date (day) + capacity_remaining | 2,198,504 | 2,171,900 | 26,604 | no |
| computer_name + load_date (day) + battery_cycle_count | 2,198,504 | 2,192,737 | 5,767 | no |
| computer_name + load_date (day) + designed_capacity_mwh | 2,198,504 | 2,197,210 | 1,294 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on computer_name + load_date (day): 2,521 keys appear more than once, 36,253 surplus rows; 0 of those keys have identical copies (same values), 2,521 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `load_date` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,198,504 | 0 | 14 | 14 | 1,143 / 178,776 / 235,865 | none |
| `day` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 2,198,504 | 0 | 14 | 14 | 1,143 / 178,776 / 235,865 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__battery_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 2,198,504 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 39,424 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |
| `day` | VARCHAR | 0.00% | 89 |  | 2026-10-05 ; 2026-09-08 ; 2026-10-17 ; 2026-09-13 ; 2026-09-11 |
| `computer_name` | VARCHAR | 0.00% | 39,424 |  | <id: 39,424 distinct> |
| `load_date` | VARCHAR | 0.00% | 89 |  | 2026-10-05 ; 2026-09-08 ; 2026-10-17 ; 2026-09-13 ; 2026-09-11 |
| `battery_model` | VARCHAR | 22.45% | 645 |  | <text: length min 0 / median 13 / max 326> |
| `battery_cycle_count` | VARCHAR | 44.00% | 1,700 |  | 0 ; 144 ;  ; 44 ; 2 |
| `capacity_remaining` | VARCHAR | 57.21% | 114 |  | <string, 114 distinct; length 0/3/12> |
| `designed_capacity_mwh` | VARCHAR | 44.00% | 16,518 |  | 78010 ; 99730 ;  ; 60436 ; 68009 |
| `current_full_charge_capacity_mwh` | VARCHAR | 44.00% | 75,040 |  | 46900 ; 93546 ;  ; 60736 ; 66353 |
| `battery_condition` | VARCHAR | 22.42% | 9 |  | Not Available in Tanium (1,328,266) ; Normal (373,258) ; Service Recommended (3,865) ; N/A (190) ; TSE-Error: Sensor evaluation timed out (6) |
| `n_raw` | BIGINT | 0.00% | 21 | 1 .. 26 | 1 ; 2 ; 5 ; 3 ; 4 |
| `pulls` | VARCHAR | 0.00% | 8 |  | option_a (991,859) ; backfill_extra (492,709) ; oct_extend (399,308) ; new_pcs (144,165) ; option_a+sep_incident_pull (113,157) |
| `pc_key` | VARCHAR | 0.00% | 37,013 |  | <id: 37,013 distinct> |

Full table: `dict/archive__data_old__daily__extra__battery_daily_detail.parquet.columns.csv`.

## Anything odd

- `battery_model`: 0.0% blank strings (not null)
- `battery_cycle_count`: stored as text but 100.0% of sampled values are numbers
- `battery_cycle_count`: 44.0% blank strings (not null)
- `capacity_remaining`: 34.8% blank strings (not null)
- `designed_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
- `designed_capacity_mwh`: 44.0% blank strings (not null)
- `current_full_charge_capacity_mwh`: stored as text but 100.0% of sampled values are numbers
- `current_full_charge_capacity_mwh`: 44.0% blank strings (not null)
- `day` and `load_date` are identical in every row

## Schema variation between files

All files have the same column names and types.
