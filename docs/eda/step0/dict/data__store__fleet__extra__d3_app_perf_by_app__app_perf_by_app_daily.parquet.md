# data__store__fleet__extra__d3_app_perf_by_app__app_perf_by_app_daily.parquet

- **Source id:** `data__store__fleet__extra__d3_app_perf_by_app__app_perf_by_app_daily.parquet`  | **zone:** store_fleet  | **format:** parquet (.parquet)
- **Files:** 39 (total 673.8 MB on disk); first/last modified 2026-10-25 / 2026-10-25
- **Location:** `data/store/fleet/extra/d3_app_perf_by_app__app_perf_by_app_daily`
- **Rows (full data):** 88,635,794  | **Columns:** 40
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 41.0 s)

## What one row is

one row per pc_key + date (day) (all 88,635,794 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| pc_key + date (day) | 88,635,794 | 88,635,794 | 0 | yes |

## Duplicates

- exact duplicate rows: not computed (not computed in the light profile)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | 0 | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |
| `day` | date | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 88,635,794 | 0 | 39 | 39 | 331,004 / 2,336,442 / 2,385,567 | none |

Rows per ISO week for every date column: `dict/data__store__fleet__extra__d3_app_perf_by_app__app_perf_by_app_daily.parquet.weeks.csv`.

## Pull / file-name breakdown

| pull | rows | files | first | last | distinct_pc |
|---|---|---|---|---|---|
| <W> | 88,635,794 | 39 | 2026-02-01 00:00:00 | 2026-10-23 00:00:00 | 449,036 |

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `pc_key` | VARCHAR | 0.00% | 449,036 |  | <id: 449,036 distinct> |
| `date` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-06-21 00:00:00 ; 2026-09-10 00:00:00 ; 2026-06-09 00:00:00 ; 2026-03-26 00:00:00 ; 2026-04-25 00:00:00 |
| `day` | DATE | 0.00% | 265 | 2026-02-01 .. 2026-10-23 | 2026-06-21 00:00:00 ; 2026-09-10 00:00:00 ; 2026-06-09 00:00:00 ; 2026-03-26 00:00:00 ; 2026-04-25 00:00:00 |
| `app_microsoft_defender_crash` | DOUBLE | 4.78% | 423 | 0 .. 6658 | 0 ; 1 ; 2 ; 3 ; 52 |
| `app_microsoft_defender_cpu` | DOUBLE | 15.02% | 85 | 0 .. 100 | 0 ; 1 ; 2 ; 5 ; 3 |
| `app_microsoft_defender_mem` | DOUBLE | 14.94% | 92 | 0 .. 239 | 2 ; 4 ; 3 ; 7 ; 5 |
| `app_trellix_crash` | DOUBLE | 4.78% | n/a | 0 .. 8 | 0 ; 1 ; 2 |
| `app_trellix_cpu` | DOUBLE | 42.45% | n/a | 0 .. 100 | 0 ; 1 |
| `app_trellix_mem` | DOUBLE | 38.95% | n/a | 0 .. 9 | 0 ; 3 ; 1 ; 2 ; 4 |
| `app_microsoft_onedrive_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_onedrive_cpu` | JSON | 46.71% | n/a |  | <nested> |
| `app_microsoft_onedrive_mem` | JSON | 45.61% | n/a |  | <nested> |
| `app_microsoft_edge_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_edge_cpu` | JSON | 48.06% | n/a |  | <nested> |
| `app_microsoft_edge_mem` | JSON | 47.07% | n/a |  | <nested> |
| `app_google_chrome_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_google_chrome_cpu` | JSON | 61.63% | n/a |  | <nested> |
| `app_google_chrome_mem` | JSON | 57.21% | n/a |  | <nested> |
| `app_microsoft_teams_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_teams_cpu` | JSON | 64.40% | n/a |  | <nested> |
| `app_microsoft_teams_mem` | JSON | 63.30% | n/a |  | <nested> |
| `app_cisco_secure_client_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_cisco_secure_client_cpu` | JSON | 70.32% | n/a |  | <nested> |
| `app_cisco_secure_client_mem` | JSON | 69.83% | n/a |  | <nested> |
| `app_microsoft_excel_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_excel_cpu` | JSON | 74.56% | n/a |  | <nested> |
| `app_microsoft_excel_mem` | JSON | 72.28% | n/a |  | <nested> |
| `app_microsoft_outlook_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_outlook_cpu` | JSON | 75.73% | n/a |  | <nested> |
| `app_microsoft_outlook_mem` | JSON | 74.67% | n/a |  | <nested> |
| `app_zoom_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_zoom_cpu` | JSON | 82.71% | n/a |  | <nested> |
| `app_zoom_mem` | JSON | 81.12% | n/a |  | <nested> |
| `app_microsoft_word_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_word_cpu` | JSON | 87.29% | n/a |  | <nested> |
| `app_microsoft_word_mem` | JSON | 85.30% | n/a |  | <nested> |
| `app_microsoft_onenote_crash` | JSON | 26.88% | n/a |  | <nested> |
| `app_microsoft_onenote_cpu` | JSON | 89.23% | n/a |  | <nested> |
| `app_microsoft_onenote_mem` | JSON | 85.96% | n/a |  | <nested> |
| `apps_listed` | BIGINT | 0.00% | n/a | 0 .. 32 | 25 ; 2 ; 19 ; 24 ; 28 |

Full table: `dict/data__store__fleet__extra__d3_app_perf_by_app__app_perf_by_app_daily.parquet.columns.csv`.

## Anything odd

- nothing flagged by the automatic checks
- NOTE: LIGHT PROFILE: distinct counts only for identifier-like and date-like columns; key/duplicate tests limited; no per-column top values.

## Schema variation between files

Columns whose arrow type differs between files: `app_microsoft_onedrive_crash`: string in 9 files, double in 30 files; `app_microsoft_onedrive_cpu`: string in 9 files, double in 30 files; `app_microsoft_onedrive_mem`: string in 9 files, double in 30 files; `app_microsoft_edge_crash`: string in 9 files, double in 30 files; `app_microsoft_edge_cpu`: string in 9 files, double in 30 files; `app_microsoft_edge_mem`: string in 9 files, double in 30 files; `app_google_chrome_crash`: string in 9 files, double in 30 files; `app_google_chrome_cpu`: string in 9 files, double in 30 files; `app_google_chrome_mem`: string in 9 files, double in 30 files; `app_microsoft_teams_crash`: string in 9 files, double in 30 files; `app_microsoft_teams_cpu`: string in 9 files, double in 30 files; `app_microsoft_teams_mem`: string in 9 files, double in 30 files; `app_cisco_secure_client_crash`: string in 9 files, double in 30 files; `app_cisco_secure_client_cpu`: string in 9 files, double in 30 files; `app_cisco_secure_client_mem`: string in 9 files, double in 30 files; `app_microsoft_excel_crash`: string in 9 files, double in 30 files; `app_microsoft_excel_cpu`: string in 9 files, double in 30 files; `app_microsoft_excel_mem`: string in 9 files, double in 30 files; `app_microsoft_outlook_crash`: string in 9 files, double in 30 files; `app_microsoft_outlook_cpu`: string in 9 files, double in 30 files; `app_microsoft_outlook_mem`: string in 9 files, double in 30 files; `app_zoom_crash`: string in 9 files, double in 30 files; `app_zoom_cpu`: string in 9 files, double in 30 files; `app_zoom_mem`: string in 9 files, double in 30 files; `app_microsoft_word_crash`: string in 9 files, double in 30 files; `app_microsoft_word_cpu`: string in 9 files, double in 30 files; `app_microsoft_word_mem`: string in 9 files, double in 30 files; `app_microsoft_onenote_crash`: string in 9 files, double in 30 files; `app_microsoft_onenote_cpu`: string in 9 files, double in 30 files; `app_microsoft_onenote_mem`: string in 9 files, double in 30 files
