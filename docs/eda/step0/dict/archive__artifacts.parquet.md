# archive__artifacts.parquet

- **Source id:** `archive__artifacts.parquet`  | **zone:** archive (ARCHIVE/old)  | **format:** parquet (.parquet)
- **Files:** 1 (total 0.7 MB on disk); first/last modified 2026-10-04 / 2026-10-04
- **Location:** `_archive/artifacts`
- **Rows:** 100,667  | **Columns:** 30
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 0.7 s)

## What one row is

one row per host + date (day) (all 100,667 rows distinct on this key)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| host | 100,667 | 2,781 | 97,886 | no |
| host + date (day) | 100,667 | 100,667 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `date` (primary) | date | 2026-07-27 00:00:00 | 2026-09-13 00:00:00 | 100,667 | 0 | 7 | 7 | 6,263 / 16,403 / 18,288 | none |

Rows per ISO week for every date column: `dict/archive__artifacts.parquet.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `host` | VARCHAR | 0.00% | 2,781 |  | <id: 2,781 distinct> |
| `date` | TIMESTAMP_NS | 0.00% | 49 | 2026-07-27 00:00:00 .. 2026-09-13 00:00:00 | 2026-08-24 00:00:00 ; 2026-09-08 00:00:00 ; 2026-08-26 00:00:00 ; 2026-08-28 00:00:00 ; 2026-09-01 00:00:00 |
| `cat_boot` | FLOAT | 74.63% | 1 | 0 .. 0 | 0 |
| `cat_disk_latency` | FLOAT | 74.63% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_logon` | FLOAT | 74.63% | 1 | 0 .. 0 | 0 |
| `cat_system_crash` | FLOAT | 74.63% | 1 | 0 .. 0 | 0 |
| `cat_wifi` | FLOAT | 74.63% | 3 | 0 .. 3 | 0 ; 3 ; 2 |
| `cat_app_crash` | FLOAT | 74.63% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_net_outage` | FLOAT | 74.63% | 3 | 0 .. 3 | 0 ; 2 ; 3 |
| `cat_net_latency` | FLOAT | 74.63% | 3 | 0 .. 3 | 3 ; 2 ; 0 |
| `sys_storage_err` | FLOAT | 0.00% | 1,424 | 0 .. 13858 | 9382 ; 0 ; 10672 ; 9179 ; 7140 |
| `sys_whea` | FLOAT | 0.00% | 124 | 0 .. 5775 | 0 ; 2 ; 13 ; 3 ; 4 |
| `sys_unexpected_shutdown` | FLOAT | 0.00% | 26 | 0 .. 33 | 0 ; 1 ; 3 ; 2 ; 4 |
| `sys_update_fail` | FLOAT | 0.00% | 51 | 0 .. 1032 | 0 ; 1 ; 2 ; 3 ; 4 |
| `sys_pnp_warn` | FLOAT | 0.00% | 97 | 0 .. 404 | 0 ; 1 ; 4 ; 2 ; 5 |
| `sys_cpu_throttle` | FLOAT | 0.00% | 12 | 0 .. 14 | 0 ; 1 ; 2 ; 4 ; 3 |
| `sys_acpi_err` | FLOAT | 0.00% | 5 | 0 .. 4 | 0 ; 1 ; 2 |
| `sys_driver_critical` | FLOAT | 0.00% | 8 | 0 .. 13 | 0 ; 1 ; 2 ; 13 ; 3 |
| `sys_errors_total` | FLOAT | 0.00% | 1,433 | 0 .. 13858 | 9382 ; 0 ; 1 ; 2 ; 10672 |
| `hyg_disk_errors` | FLOAT | 34.42% | 98 | 0 .. 103 | 2 ; 1 ; 3 ; 0 ; 4 |
| `hyg_smart_errors` | FLOAT | 34.52% | 5 | 0 .. 54 | 0 ; 6 ; 4 ; 54 ; 50 |
| `hyg_bad_block_pct` | FLOAT | 34.35% | 17 | 0 .. 1.33 | 0 ; 0.68 ; 0.1 ; 0.01 ; 0.45 |
| `hyg_noncompliant` | FLOAT | 0.00% | 5 | 0 .. 4 | 0 ; 1 ; 2 ; 4 ; 3 |
| `bat_health_pct` | FLOAT | 47.31% | 22,380 | 18.18 .. 108.5 | 88.78 ; 99.91 ; 67.07 ; 100.2 ; 101.5 |
| `bat_cycles` | FLOAT | 47.31% | 958 | 0 .. 1720 | 208 ; 5 ; 672 ; 6 ; 29 |
| `drv_errors` | FLOAT | 0.00% | 21 | 0 .. 59 | 0 ; 1 ; 2 ; 7 ; 3 |
| `app_crashing_apps` | FLOAT | 0.00% | 5 | 0 .. 4 | 0 ; 1 ; 2 ; 3 |
| `app_max_mem` | FLOAT | 7.06% | 70 | 0 .. 78 | 8 ; 7 ; 12 ; 9 ; 13 |
| `proc_max_kernel` | FLOAT | 4.50% | 1,345 | 0.3 .. 728.9 | 4.1 ; 12.1 ; 8 ; 3 ; 7.6 |
| `wifi_signal` | FLOAT | 98.76% | 5 | 1 .. 5 | 2 ; 4 ; 3 ; 5 ; 1 |

Full table: `dict/archive__artifacts.parquet.columns.csv`.

## Anything odd

- `cat_boot`: constant column (one distinct value, 74.6% null)
- `cat_logon`: constant column (one distinct value, 74.6% null)
- `cat_system_crash`: constant column (one distinct value, 74.6% null)
- `bat_health_pct`: max 108.5 is above 100 in a percentage-named column
- `cat_boot` and `cat_logon` are identical in every row
- `cat_boot` and `cat_system_crash` are identical in every row

## Schema variation between files

All files have the same column names and types.
