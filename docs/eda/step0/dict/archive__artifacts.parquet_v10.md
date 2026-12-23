# archive__artifacts.parquet_v10

- **Source id:** `archive__artifacts.parquet_v10`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 188.0 MB on disk); first/last modified 2026-10-10 / 2026-10-10
- **Location:** `_archive/artifacts`
- **Rows:** 37,024,977  | **Columns:** 8
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 5.2 s)

## What one row is

no tested key is unique. Closest: host + day (day) + n -> 37,024,977 rows, 3,272,370 distinct, 33,752,607 surplus rows. Rows repeat on that key; one row is NOT one per this key

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 37,024,977 | 16,078 | 37,008,899 | no |
| host + day (day) | 37,024,977 | 991,500 | 36,033,477 | no |
| host + ts (day) | 36,950,182 | 780,546 | 36,169,636 | no |
| host + day (day) + source | 37,024,977 | 1,574,376 | 35,450,601 | no |
| host + day (day) + event_id | 37,024,977 | 2,723,154 | 34,301,823 | no |
| host + day (day) + template_id | 37,024,977 | 2,746,406 | 34,278,571 | no |
| host + day (day) + level | 37,024,977 | 1,501,607 | 35,523,370 | no |
| host + day (day) + n | 37,024,977 | 3,272,370 | 33,752,607 | no |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **1,740,061** (count(*) - count(distinct hash(all columns)), 64-bit hash)
- duplicates on host + day (day): 839,983 keys appear more than once, 36,033,477 surplus rows; 494 of those keys have identical copies (same values), 839,489 have differing values; 0 keys occur in more than one pull-file name

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-07-27 00:00:00 | 2026-10-09 00:00:00 | 37,024,977 | 0 | 11 | 11 | 2,131,118 / 3,614,284 / 3,825,920 | none |
| `ts` | date | 2025-09-07 19:06:55 | 2047-06-23 07:57:18 | 36,950,182 | 0 | 1138 | 43 | 1 / 189 / 4,102,260 | 2025-W37, 2025-W38, 2025-W39, 2025-W40, 2025-W43, 2025-W45, 2025-W47, 2025-W48, 2025-W49, 2025-W51, 2025-W52, 2026-W01, 2026-W02, 2026-W03, 2026-W05, 2026-W06, 2026-W07, 2026-W10, 2026-W11, 2026-W42, 2026-W43, 2026-W44, 2026-W45, 2026-W46, 2026-W47, 2026-W48, 2026-W49, 2026-W50, 2026-W51, 2026-W52, 2026-W53, 2027-W01, 2027-W02, 2027-W03, 2027-W04, 2027-W05, 2027-W06, 2027-W07, 2027-W08, 2027-W09 ... (+1055 more; full list in weeks.csv) |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet_v10.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 16,078 |  | <id: 16,078 distinct> |
| `ts` | TIMESTAMP_NS | 0.20% | 5,429,885 | 2025-09-07 19:06:55 .. 2047-06-23 07:57:18 | 2026-08-29 10:46:10 ; 2026-08-10 22:00:01 ; 2026-09-13 22:01:33 ; 2026-09-03 08:55:11 ; 2026-07-23 10:57:42 |
| `day` | TIMESTAMP_NS | 0.00% | 75 | 2026-07-27 00:00:00 .. 2026-10-09 00:00:00 | 2026-08-30 00:00:00 ; 2026-08-11 00:00:00 ; 2026-09-23 00:00:00 ; 2026-09-03 00:00:00 ; 2026-10-06 00:00:00 |
| `level` | VARCHAR | 0.00% | 4 |  | Event (21,869,364) ; Error (13,756,372) ; Warning (1,338,493) ; Critical (60,748) |
| `source` | VARCHAR | 0.00% | 11 |  | EventDetails (21,869,364) ; Microsoft-Windows-StorDiag (13,281,335) ; Microsoft-Windows-Kernel-PnP (843,393) ; Microsoft-Windows-WindowsUpdateClient (395,919) ; Microsoft-Windows-WHEA-Logger (332,004) |
| `event_id` | VARCHAR | 0.00% | 30 |  | Process Network Latency (14,088,455) ; 507 (12,111,248) ; App Crash (2,188,324) ; WiFi Signal (1,830,377) ; Memory (1,321,288) |
| `template_id` | VARCHAR | 0.00% | 151 |  | <string, 151 distinct; length 6/26/52> |
| `n` | INTEGER | 0.00% | 7,877 | 1 .. 12926 | 1 ; 3 ; 7 ; 4 ; 15 |

Full table: `dict/archive__artifacts.parquet_v10.columns.csv`.

## Anything odd

- `ts`: 1,030 values after today (2026-10-27)
- date column `ts`: 1095 ISO weeks between first and last have no rows

## Schema variation between files

All files have the same column names and types.
