# archive__data_old__daily__extra__system_events_daily_log.parquet

- **Source id:** `archive__data_old__daily__extra__system_events_daily_log.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 20 (total 1,132.6 MB on disk); first/last modified 2026-10-22 / 2026-10-22
- **Location:** `_archive/data_old/daily/extra/system_events_daily_log`
- **Rows (full data):** 247,222,745  | **Columns:** 13
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 12,527,167 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 57.5 s)

## What one row is

no tested key is unique. Closest: time_created + first_load_date (day) + pc_key -> 12,527,167 rows, 12,353,915 distinct, 173,252 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 12,527,167 | 1,416 | 12,525,751 | no |
| host + day (day) | 12,527,167 | 35,057 | 12,492,110 | no |
| host + first_load_date (day) | 12,527,167 | 34,761 | 12,492,406 | no |
| pc_key | 12,527,167 | 1,416 | 12,525,751 | no |
| pc_key + day (day) | 12,527,167 | 35,057 | 12,492,110 | no |
| pc_key + first_load_date (day) | 12,527,167 | 34,761 | 12,492,406 | no |
| time_created | 12,527,167 | 5,248,505 | 7,278,662 | no |
| time_created + day (day) | 12,527,167 | 5,248,505 | 7,278,662 | no |
| time_created + first_load_date (day) | 12,527,167 | 5,311,853 | 7,215,314 | no |
| time_created + first_load_date (day) + source | 12,527,167 | 5,461,988 | 7,065,179 | no |
| time_created + first_load_date (day) + event_id | 12,527,167 | 5,521,026 | 7,006,141 | no |
| time_created + first_load_date (day) + pc_key | 12,527,167 | 12,353,915 | 173,252 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on time_created + first_load_date (day): 3,223,218 keys appear more than once, 7,215,314 surplus rows; 0 of those keys have identical copies (same values), 3,223,218 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | str | 2026-06-12 00:00:00 | 2026-10-21 00:00:00 | 247,222,745 | None | 20 | 20 | 126 / 12,946,396 / 38,341,834 | none |
| `first_load_date` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 247,222,745 | None | 14 | 14 | 110,417 / 15,919,761 / 38,826,547 | none |
| `last_load_date` | str | 2026-07-25 00:00:00 | 2026-10-21 00:00:00 | 247,222,745 | None | 14 | 14 | 109,022 / 15,629,062 / 38,794,334 | none |
| `time_created` | str | 2026-06-12 20:16:13 | 2026-10-21 20:00:42 | 247,222,745 | None | 20 | 20 | 126 / 12,946,396 / 38,341,834 | none |

Rows per ISO week for every date column: `dict/archive__data_old__daily__extra__system_events_daily_log.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 247,222,745 | 20 | 2026-06-12 00:00:00 | 2026-10-21 00:00:00 | 28,354 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 1,416 |  | <id: 1,416 distinct> |
| `day` | VARCHAR | 0.00% | 109 |  | 2026-08-15 ; 2026-09-13 ; 2026-08-29 ; 2026-10-01 ; 2026-08-07 |
| `time_created` | VARCHAR | 0.00% | 5,248,505 |  | <id: 5,248,505 distinct> |
| `log_name` | VARCHAR | 28.43% | 5 |  | <text: length min 6 / median 46 / max 46> |
| `source` | VARCHAR | 0.00% | 11 |  | Microsoft-Windows-StorDiag (12,172,575) ; Microsoft-Windows-Kernel-PnP (141,103) ; Microsoft-Windows-WindowsUpdateClient (118,563) ; Microsoft-Windows-Kernel-Processor-Power (58,834) ; Microsoft-Windows-WHEA-Logger (31,199) |
| `level` | VARCHAR | 0.00% | 4 |  | Error (12,276,100) ; Warning (159,831) ; Information (87,512) ; Critical (3,724) |
| `event_id` | VARCHAR | 0.00% | 20 |  | 507 (12,109,279) ; 20 (103,158) ; 1010 (71,318) ; 219 (69,785) ; 37 (58,834) |
| `message` | VARCHAR | 0.00% | 18,784 |  | <text: length min 27 / median 50 / max 364> |
| `n_raw` | BIGINT | 0.00% | 36 | 1 .. 41 | 1 ; 2 ; 4 ; 3 ; 7 |
| `first_load_date` | VARCHAR | 0.00% | 89 |  | 2026-08-15 ; 2026-09-14 ; 2026-08-30 ; 2026-10-02 ; 2026-08-08 |
| `last_load_date` | VARCHAR | 0.00% | 89 |  | 2026-08-15 ; 2026-09-14 ; 2026-08-30 ; 2026-10-02 ; 2026-08-08 |
| `pulls` | VARCHAR | 0.00% | 11 |  | option_a (4,814,823) ; backfill_extra (3,562,076) ; oct_extend (2,738,642) ; option_a+sep_incident_pull (601,567) ; new_pcs (452,109) |
| `pc_key` | VARCHAR | 0.00% | 1,416 |  | <id: 1,416 distinct> |

Full table: `dict/archive__data_old__daily__extra__system_events_daily_log.parquet.columns.csv`.

## Anything odd

- `event_id`: stored as text but 100.0% of sampled values are numbers
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `host` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.

## Schema variation between files

All files have the same column names and types.
