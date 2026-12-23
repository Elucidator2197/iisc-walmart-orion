# archive__data_old__daily__extra__device_drivers_daily_detail.parquet

- **Source id:** `archive__data_old__daily__extra__device_drivers_daily_detail.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 14 (total 38.0 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/device_drivers_daily_detail`
- **Rows:** 9,567,684  | **Columns:** 14
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 5.0 s)

## What one row is

no tested key is unique. Closest: host + first_seen (day) + driver_name -> 9,567,684 rows, 9,536,112 distinct, 31,572 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 9,567,684 | 29,044 | 9,538,640 | no |
| host + first_seen (day) | 9,567,684 | 393,738 | 9,173,946 | no |
| host + last_seen (day) | 9,567,684 | 391,332 | 9,176,352 | no |
| pc_key | 9,567,684 | 29,044 | 9,538,640 | no |
| pc_key + first_seen (day) | 9,567,684 | 393,738 | 9,173,946 | no |
| pc_key + last_seen (day) | 9,567,684 | 391,332 | 9,176,352 | no |
| driver_name | 9,567,634 | 3,253 | 9,564,381 | no |
| driver_name + first_seen (day) | 9,567,634 | 89,503 | 9,478,131 | no |
| driver_name + last_seen (day) | 9,567,634 | 89,661 | 9,477,973 | no |
| driver_version | 9,567,634 | 4,392 | 9,563,242 | no |
| driver_version + first_seen (day) | 9,567,634 | 121,009 | 9,446,625 | no |
| driver_version + last_seen (day) | 9,567,634 | 122,703 | 9,444,931 | no |
| host + first_seen (day) + driver_class | 9,567,684 | 522,482 | 9,045,202 | no |
| host + first_seen (day) + driver_provider | 9,567,684 | 533,379 | 9,034,305 | no |
| host + first_seen (day) + driver_date | 9,567,684 | 6,040,741 | 3,526,943 | no |
| host + first_seen (day) + driver_name | 9,567,684 | 9,536,112 | 31,572 | no |
| host + first_seen (day) + hardware_id | 9,567,684 | 892,055 | 8,675,629 | no |
| host + first_seen (day) + driver_version | 9,567,684 | 6,588,028 | 2,979,656 | no |
| host + first_seen (day) + pc_key | 9,567,684 | 393,738 | 9,173,946 | no |
| host + first_seen (day) + n_raw | 9,567,684 | 396,715 | 9,170,969 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + first_seen (day): 270,583 keys appear more than once, 9,173,946 surplus rows; 0 of those keys have identical copies (same values), 270,583 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `first_seen` (primary) | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 9,567,684 | 0 | 14 | 14 | 21,368 / 614,115 / 1,200,762 | none |
| `last_seen` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 9,567,684 | 0 | 14 | 14 | 21,368 / 614,115 / 1,200,762 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__device_drivers_daily_detail.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 9,567,684 | 14 | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 29,044 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `driver_name` | VARCHAR | 2.27% | 3,253 |  | <id: 3,253 distinct> |
| `driver_version` | VARCHAR | 0.66% | 4,392 |  | <id: 4,392 distinct> |
| `driver_date` | VARCHAR | 2.92% | 2,442 |  | <id: 2,442 distinct> |
| `first_seen` | VARCHAR | 0.00% | 89 |  | 2026-08-06 ; 2026-08-17 ; 2026-10-19 ; 2026-09-28 ; 2026-10-12 |
| `last_seen` | VARCHAR | 0.00% | 89 |  | 2026-08-09 ; 2026-08-23 ; 2026-10-21 ; 2026-10-04 ; 2026-10-18 |
| `days_seen` | INTEGER | 0.00% | 7 | 1 .. 7 | 4 ; 7 ; 3 ; 5 ; 1 |
| `n_raw` | BIGINT | 0.00% | 2 | 1 .. 2 | 1 ; 2 |
| `driver_class` | VARCHAR | 94.67% | 49 |  | AUDIOPROCESSINGOBJECT ; SYSTEM ; NET ; DISPLAY ;  |
| `driver_provider` | VARCHAR | 94.71% | 121 |  | <string, 121 distinct; length 0/6/52> |
| `hardware_id` | VARCHAR | 94.71% | 3,366 |  | <id: 3,366 distinct> |
| `driver_id` | VARCHAR | 94.58% | 9,718 |  | <text: length min 0 / median 60 / max 143> |
| `host` | VARCHAR | 0.00% | 29,044 |  | <id: 29,044 distinct> |
| `pulls` | VARCHAR | 0.00% | 7 |  | option_a (4,831,933) ; oct_extend (2,690,584) ; new_pcs (809,360) ; option_a+sep_incident_pull (522,582) ; option_a+oct_extend (252,509) |
| `pc_key` | VARCHAR | 0.00% | 29,044 |  | <id: 29,044 distinct> |

Full table: `dict/archive__data_old__daily__extra__device_drivers_daily_detail.parquet.columns.csv`.

## Anything odd

- `driver_name`: 2.3% blank strings (not null)
- `driver_version`: 0.7% blank strings (not null)
- `driver_date`: 2.9% blank strings (not null)
- `driver_class`: 0.1% blank strings (not null)
- `driver_provider`: 0.2% blank strings (not null)
- `hardware_id`: 0.2% blank strings (not null)
- `driver_id`: 0.0% blank strings (not null)

## Schema variation between files

All files have the same column names and types.
