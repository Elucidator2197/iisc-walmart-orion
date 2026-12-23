# data__raw__orion__app_perf_by_app_daily.jsonl_gz

- **Source id:** `data__raw__orion__app_perf_by_app_daily.jsonl_gz`  | **zone:** raw_orion  | **format:** jsonl (.jsonl.gz)
- **Files:** 39 (total 1,873.0 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/raw/orion/app_perf_by_app_daily`
- **Rows (full data):** 88,635,794  | **Columns:** 42
- **SAMPLE:** PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept); columns, distinct counts, keys and duplicates below are from 4,435,470 sampled rows. Dates and weeks are from the full data.
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 86.4 s)

## What one row is

one row per computer_name + day (day) (all 4,435,470 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| computer_name | 4,435,470 | 22,446 | 4,413,024 | no |
| computer_name + day (day) | 4,435,470 | 4,435,470 | 0 | yes |
| host | 4,435,470 | 22,446 | 4,413,024 | no |
| host + day (day) | 4,435,470 | 4,435,470 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `day` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | None | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |

Rows per ISO week for every date column: `dict/data__raw__orion__app_perf_by_app_daily.jsonl_gz.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| d3_app_perf_by_app | 88,635,794 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,036 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `computer_name` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `host` | VARCHAR | 0.00% | 22,446 |  | <id: 22,446 distinct> |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-09-27 00:00:00 ; 2026-04-28 00:00:00 ; 2026-08-04 00:00:00 ; 2026-06-11 00:00:00 ; 2026-04-03 00:00:00 |
| `computer_id` | VARCHAR | 0.00% | 22,429 |  | <id: 22,429 distinct> |
| `serial` | VARCHAR | 0.00% | 21,744 |  | <id: 21,744 distinct> |
| `app_microsoft_defender_crash` | DOUBLE | 4.76% | 107 | 0 .. 3523 | 0 ; 1 ; 2 ; 3 ; 17 |
| `app_microsoft_defender_cpu` | DOUBLE | 14.88% | 50 | 0 .. 78 | 1 ; 0 ; 2 ; 3 ; 7 |
| `app_microsoft_defender_mem` | DOUBLE | 14.81% | 26 | 0 .. 67 | 2 ; 3 ; 4 ; 6 ; 8 |
| `app_trellix_crash` | DOUBLE | 4.76% | 6 | 0 .. 8 | 0 ; 1 ; 4 |
| `app_trellix_cpu` | DOUBLE | 42.29% | 12 | 0 .. 12 | 0 ; 1 ; 2 ; 3 |
| `app_trellix_mem` | DOUBLE | 38.79% | 9 | 0 .. 8 | 0 ; 4 ; 2 ; 1 ; 5 |
| `app_microsoft_onedrive_crash` | DOUBLE | 26.85% | 127 | 0 .. 450 | 1 ; 0 ; 4 ; 2 ; 67 |
| `app_microsoft_onedrive_cpu` | DOUBLE | 46.52% | 35 | 0 .. 69 | 0 ; 4 ; 2 ; 1 ; 3 |
| `app_microsoft_onedrive_mem` | DOUBLE | 45.47% | 43 | 0 .. 43 | 0 ; 1 ; 2 ; 3 ; 5 |
| `app_microsoft_edge_crash` | DOUBLE | 26.85% | 19 | 0 .. 99 | 0 ; 4 ; 3 ; 1 ; 2 |
| `app_microsoft_edge_cpu` | DOUBLE | 47.90% | 65 | 0 .. 87 | 1 ; 0 ; 5 ; 2 ; 3 |
| `app_microsoft_edge_mem` | DOUBLE | 46.97% | 75 | 0 .. 148 | 6 ; 2 ; 4 ; 1 ; 8 |
| `app_google_chrome_crash` | DOUBLE | 26.85% | 14 | 0 .. 27 | 0 ; 1 ; 3 |
| `app_google_chrome_cpu` | DOUBLE | 61.40% | 85 | 0 .. 92 | 1 ; 0 ; 6 ; 2 ; 4 |
| `app_google_chrome_mem` | DOUBLE | 57.08% | 152 | 0 .. 250 | 0 ; 4 ; 7 ; 26 ; 23 |
| `app_microsoft_teams_crash` | DOUBLE | 26.85% | 18 | 0 .. 1161 | 0 ; 1 |
| `app_microsoft_teams_cpu` | DOUBLE | 64.17% | 26 | 0 .. 63 | 0 ; 1 ; 2 ; 3 ; 7 |
| `app_microsoft_teams_mem` | DOUBLE | 63.12% | 12 | 0 .. 11 | 1 ; 0 ; 4 ; 3 ; 2 |
| `app_cisco_secure_client_crash` | DOUBLE | 26.85% | 6 | 0 .. 10 | 0 ; 1 ; 2 |
| `app_cisco_secure_client_cpu` | DOUBLE | 70.26% | 8 | 0 .. 11 | 0 ; 1 ; 2 ; 3 |
| `app_cisco_secure_client_mem` | DOUBLE | 69.77% | 5 | 0 .. 4 | 0 ; 1 ; 2 |
| `app_microsoft_excel_crash` | DOUBLE | 26.86% | 23 | 0 .. 54 | 0 ; 1 ; 4 ; 2 ; 19 |
| `app_microsoft_excel_cpu` | DOUBLE | 74.10% | 43 | 0 .. 71 | 0 ; 1 ; 3 ; 2 ; 4 |
| `app_microsoft_excel_mem` | DOUBLE | 71.79% | 55 | 0 .. 71 | 0 ; 2 ; 1 ; 4 ; 3 |
| `app_microsoft_outlook_crash` | DOUBLE | 26.86% | 14 | 0 .. 33 | 0 ; 2 ; 1 ; 7 ; 3 |
| `app_microsoft_outlook_cpu` | DOUBLE | 75.54% | 28 | 0 .. 32 | 0 ; 1 ; 2 ; 5 ; 3 |
| `app_microsoft_outlook_mem` | DOUBLE | 74.48% | 18 | 0 .. 20 | 0 ; 2 ; 4 ; 1 ; 3 |
| `app_zoom_crash` | DOUBLE | 26.86% | 2 | 0 .. 1 | 0 |
| `app_zoom_cpu` | DOUBLE | 82.61% | 24 | 0 .. 27 | 0 ; 1 ; 2 ; 4 ; 3 |
| `app_zoom_mem` | DOUBLE | 81.07% | 10 | 0 .. 9 | 1 ; 0 ; 2 ; 3 ; 5 |
| `app_microsoft_word_crash` | DOUBLE | 26.86% | 8 | 0 .. 18 | 0 ; 1 |
| `app_microsoft_word_cpu` | DOUBLE | 87.03% | 29 | 0 .. 37 | 0 ; 1 ; 2 ; 5 ; 8 |
| `app_microsoft_word_mem` | DOUBLE | 85.00% | 18 | 0 .. 46 | 0 ; 2 ; 1 ; 3 ; 5 |
| `app_microsoft_onenote_crash` | DOUBLE | 26.86% | 7 | 0 .. 50 | 0 |
| `app_microsoft_onenote_cpu` | DOUBLE | 88.89% | 15 | 0 .. 15 | 0 ; 1 ; 2 ; 3 |
| `app_microsoft_onenote_mem` | DOUBLE | 85.61% | 21 | 0 .. 26 | 1 ; 0 ; 2 ; 15 ; 3 |
| `apps_listed` | BIGINT | 0.00% | 28 | 0 .. 30 | 28 ; 19 ; 25 ; 1 ; 2 |

Full table: `dict/data__raw__orion__app_perf_by_app_daily.jsonl_gz.columns.csv`.

## Anything odd

- `computer_name` and `host` are identical in every row
- `app_zoom_crash` and `app_microsoft_onenote_crash` are identical in the sample but differ in 287 rows
- NOTE: SAMPLE PROFILE - PC sample: rows of every PC whose hashed normalised `computer_name` falls in 1 of 20 buckets (all weeks kept). Row count, date range, rows per week and distinct PCs per week are from the FULL data; everything else (columns, distinct counts, keys, duplicates) is from the sample.
