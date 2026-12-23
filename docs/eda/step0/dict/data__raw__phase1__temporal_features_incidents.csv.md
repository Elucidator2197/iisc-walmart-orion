# data__raw__phase1__temporal_features_incidents.csv

- **Source id:** `data__raw__phase1__temporal_features_incidents.csv`  | **zone:** raw_phase1  | **format:** csv (.csv)
- **Files:** 1 (total 2.2 MB on disk); first/last modified 2026-09-13 / 2026-09-13
- **Location:** `data/raw/phase1` (stem `temporal_features_incidents`)
- **Rows:** 2,711  | **Columns:** 153
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 3.8 s)

## What one row is

one row per `hostname` (distinct = rows = 2,711, no nulls)

| key tested | rows tested | distinct | surplus rows | unique? |
|---|---:|---:|---:|---|
| hostname | 2,711 | 2,711 | 0 | yes |

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **0** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

| date column | kind | first | last | non-null rows | unparsed | ISO weeks first..last | weeks with rows | rows/week min / median / max | weeks with NO rows |
|---|---|---|---|---:|---:|---:|---:|---|---|
| `opened_at` (primary) | date | 2026-08-26 00:00:00 | 2026-09-13 00:00:00 | 2,711 | 0 | 3 | 3 | 630 / 899 / 1,182 | none |

Rows per ISO week for every date column: `dict/data__raw__phase1__temporal_features_incidents.csv.weeks.csv`.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `hostname` | VARCHAR | 0.00% | 2,711 |  | <id: 2,711 distinct> |
| `opened_at` | DATE | 0.00% | 19 | 2026-08-26 .. 2026-09-13 | 2026-09-08 00:00:00 ; 2026-09-04 00:00:00 ; 2026-09-11 00:00:00 ; 2026-08-28 00:00:00 ; 2026-09-05 00:00:00 |
| `label` | BIGINT | 0.00% | 1 | 1 .. 1 | 1 |
| `perf_score_mean` | DOUBLE | 0.00% | 1,241 | 0 .. 100 | 68.4 ; 96.46 ; 94.29 ; 0 ; 96.07 |
| `perf_score_min` | DOUBLE | 0.00% | 57 | 0 .. 100 | 61 ; 86 ; 82 ; 0 ; 75 |
| `perf_score_max` | DOUBLE | 0.00% | 36 | 0 .. 100 | 79 ; 100 ; 0 ; 83 ; 90 |
| `perf_score_std` | DOUBLE | 0.00% | 2,285 | 0 .. 45.5 | 4.552 ; 4.263 ; 5.013 ; 0 ; 5.077 |
| `perf_score_first` | DOUBLE | 0.00% | 51 | 0 .. 100 | 71 ; 100 ; 96 ; 0 ; 93 |
| `perf_score_last` | DOUBLE | 0.00% | 49 | 0 .. 100 | 66 ; 86 ; 100 ; 0 ; 90 |
| `perf_score_delta` | DOUBLE | 0.00% | 80 | -98 .. 96 | -5 ; -14 ; 4 ; 0 ; -10 |
| `perf_score_slope` | DOUBLE | 0.00% | 1,867 | -9.1 .. 32.14 | -0.1662 ; -0.1169 ; 0.0892 ; 0 ; -0.1877 |
| `perf_score_cusum` | DOUBLE | 0.00% | 258 | 0 .. 23137 | 42 ; 31.5 ; 50.5 ; 0 ; 84 |
| `perf_score_n` | DOUBLE | 0.00% | 59 | 0 .. 12597 | 25 ; 28 ; 0 ; 27 ; 4 |
| `cpu_util_mean` | DOUBLE | 0.00% | 1,354 | 0 .. 100 | 15.48 ; 19.86 ; 12.93 ; 0 ; 6.25 |
| `cpu_util_min` | DOUBLE | 0.00% | 52 | 0 .. 100 | 8 ; 14 ; 7 ; 0 ; 5 |
| `cpu_util_max` | DOUBLE | 0.00% | 100 | 0 .. 101 | 27 ; 32 ; 22 ; 0 ; 8 |
| `cpu_util_std` | DOUBLE | 0.00% | 2,003 | 0 .. 38.25 | 4.614 ; 5.488 ; 4.008 ; 0 ; 0.8292 |
| `cpu_util_first` | DOUBLE | 0.00% | 79 | 0 .. 100 | 13 ; 17 ; 11 ; 0 ; 5 |
| `cpu_util_last` | DOUBLE | 0.00% | 79 | 0 .. 100 | 18 ; 21 ; 9 ; 0 ; 6 |
| `cpu_util_delta` | DOUBLE | 0.00% | 106 | -76 .. 87 | 5 ; 4 ; -2 ; 0 ; 1 |
| `cpu_util_slope` | DOUBLE | 0.00% | 1,729 | -9.5 .. 9 | 0.1117 ; 0.0088 ; -0.098 ; 0 ; -0.02 |
| `cpu_util_cusum` | DOUBLE | 0.00% | 245 | 0 .. 1152 | 9 ; 17 ; 19 ; 0 ; 2 |
| `cpu_util_n` | DOUBLE | 0.00% | 57 | 0 .. 12582 | 25 ; 28 ; 0 ; 27 ; 13 |
| `cpu_kernel_mean` | DOUBLE | 0.00% | 1,022 | 0 .. 66.74 | 6.16 ; 9 ; 6.286 ; 0 ; 3.75 |
| `cpu_kernel_min` | DOUBLE | 0.00% | 30 | 0 .. 41 | 3 ; 7 ; 0 ; 6 ; 8 |
| `cpu_kernel_max` | DOUBLE | 0.00% | 55 | 0 .. 80 | 10 ; 13 ; 12 ; 0 ; 4 |
| `cpu_kernel_std` | DOUBLE | 0.00% | 1,604 | 0 .. 24.27 | 1.782 ; 1.982 ; 1.829 ; 0 ; 0.433 |
| `cpu_kernel_first` | DOUBLE | 0.00% | 44 | 0 .. 70 | 5 ; 8 ; 6 ; 0 ; 3 |
| `cpu_kernel_last` | DOUBLE | 0.00% | 42 | 0 .. 70 | 8 ; 9 ; 5 ; 0 ; 4 |
| `cpu_kernel_delta` | DOUBLE | 0.00% | 54 | -53 .. 52 | 3 ; 1 ; -1 ; 0 ; 2 |
| `cpu_kernel_slope` | DOUBLE | 0.00% | 1,397 | -6 .. 2.4 | 0.0276 ; -0.017 ; -0.0197 ; 0 ; -0.0057 |
| `cpu_kernel_cusum` | DOUBLE | 0.00% | 137 | 0 .. 426 | 3 ; 15 ; 9 ; 0 ; 7 |
| `cpu_kernel_n` | DOUBLE | 0.00% | 58 | 0 .. 12535 | 25 ; 28 ; 0 ; 27 ; 13 |
| `cpu_queue_mean` | DOUBLE | 0.00% | 680 | 0 .. 183.1 | 0 ; 1.81 ; 5.63 ; 1 ; 3.5 |
| `cpu_queue_min` | DOUBLE | 0.00% | 20 | 0 .. 109 | 0 ; 1 ; 3 ; 2 ; 4 |
| `cpu_queue_max` | DOUBLE | 0.00% | 91 | 0 .. 415 | 0 ; 5 ; 10 ; 4 ; 8 |
| `cpu_queue_std` | DOUBLE | 0.00% | 842 | 0 .. 196.2 | 0 ; 1.052 ; 1.543 ; 0.9487 ; 2.598 |
| `cpu_queue_first` | DOUBLE | 0.00% | 42 | 0 .. 132 | 0 ; 1 ; 5 ; 8 ; 2 |
| `cpu_queue_last` | DOUBLE | 0.00% | 44 | 0 .. 177 | 0 ; 3 ; 5 ; 1 ; 2 |
| `cpu_queue_delta` | DOUBLE | 0.00% | 67 | -110 .. 164 | 0 ; 2 ; 1 ; -6 ; 4 |
| `cpu_queue_slope` | DOUBLE | 0.00% | 851 | -7.029 .. 16.17 | 0 ; 0.061 ; 0.0129 ; 0.0163 ; -1.8 |
| `cpu_queue_cusum` | DOUBLE | 0.00% | 84 | 0 .. 378 | 0 ; 7 ; 10 ; 4 ; 15 |
| `cpu_queue_n` | DOUBLE | 0.00% | 44 | 0 .. 115 | 0 ; 21 ; 27 ; 22 ; 20 |
| `mem_util_mean` | DOUBLE | 0.00% | 1,697 | 0 .. 95.11 | 68.56 ; 64.04 ; 62.26 ; 0 ; 61.68 |
| `mem_util_min` | DOUBLE | 0.00% | 84 | 0 .. 94 | 48 ; 54 ; 36 ; 0 ; 53 |
| `mem_util_max` | DOUBLE | 0.00% | 85 | 0 .. 98 | 76 ; 79 ; 75 ; 0 ; 69 |
| `mem_util_std` | DOUBLE | 0.00% | 2,333 | 0 .. 41.37 | 5.615 ; 7.748 ; 10.96 ; 0 ; 3.827 |
| `mem_util_first` | DOUBLE | 0.00% | 87 | 0 .. 98 | 76 ; 59 ; 0 ; 12 ; 71 |
| `mem_util_last` | DOUBLE | 0.00% | 85 | 0 .. 98 | 63 ; 69 ; 0 ; 58 ; 76 |
| `mem_util_delta` | DOUBLE | 0.00% | 94 | -66 .. 89 | -13 ; -7 ; 10 ; 0 ; -1 |
| `mem_util_slope` | DOUBLE | 0.00% | 2,027 | -7 .. 10.2 | -0.4524 ; 0.3281 ; 0.3249 ; 0 ; -0.136 |
| `mem_util_cusum` | DOUBLE | 0.00% | 303 | 0 .. 8573 | 56 ; 89.5 ; 127 ; 0 ; 34 |
| `mem_util_n` | DOUBLE | 0.00% | 58 | 0 .. 12587 | 25 ; 28 ; 27 ; 0 ; 23 |
| `mem_pressure_mean` | DOUBLE | 0.00% | 628 | 0 .. 4256 | 169.8 ; 0 ; 88.68 ; 212.2 ; 157.4 |
| `mem_pressure_min` | DOUBLE | 0.00% | 74 | 0 .. 1262 | 0 ; 6 ; 43 ; 17 ; 246 |
| `mem_pressure_max` | DOUBLE | 0.00% | 443 | 0 .. 10881 | 639 ; 0 ; 428 ; 455 ; 336 |
| `mem_pressure_std` | DOUBLE | 0.00% | 644 | 0 .. 3171 | 178.5 ; 0 ; 95.69 ; 97.7 ; 97.8 |
| `mem_pressure_first` | DOUBLE | 0.00% | 239 | 0 .. 5531 | 111 ; 0 ; 72 ; 455 ; 295 |
| `mem_pressure_last` | DOUBLE | 0.00% | 249 | 0 .. 6681 | 126 ; 0 ; 41 ; 293 ; 238 |
| `mem_pressure_delta` | DOUBLE | 0.00% | 334 | -5451 .. 6681 | 15 ; 0 ; -31 ; -162 ; -57 |
| `mem_pressure_slope` | DOUBLE | 0.00% | 636 | -293.4 .. 271 | -3.653 ; 0 ; -2.267 ; -1.592 ; -3.576 |
| `mem_pressure_cusum` | DOUBLE | 0.00% | 407 | 0 .. 3.246e+04 | 219 ; 0 ; 151 ; 667.5 ; 1103 |
| `mem_pressure_n` | DOUBLE | 0.00% | 47 | 0 .. 12446 | 28 ; 0 ; 27 ; 22 ; 23 |
| `disk_pct_mean` | DOUBLE | 0.00% | 1,630 | 0 .. 100 | 1.518 ; 19.66 ; 35.64 ; 98.96 ; 42.29 |
| `disk_pct_min` | DOUBLE | 0.00% | 131 | 0 .. 100 | 1.5 ; 16 ; 34 ; 97 ; 40 |
| `disk_pct_max` | DOUBLE | 0.00% | 157 | 0 .. 100 | 2 ; 34.5 ; 37 ; 100 ; 43 |
| `disk_pct_std` | DOUBLE | 0.00% | 1,321 | 0 .. 27.15 | 0.0928 ; 6.495 ; 0.895 ; 1.085 ; 0.8806 |
| `disk_pct_first` | DOUBLE | 0.00% | 147 | 0 .. 100 | 1.5 ; 34 ; 37 ; 100 ; 43 |
| `disk_pct_last` | DOUBLE | 0.00% | 141 | 0 .. 100 | 1.5 ; 17.5 ; 34 ; 100 ; 40 |
| `disk_pct_delta` | DOUBLE | 0.00% | 100 | -87.5 .. 84 | 0 ; -16.5 ; -3 ; 2.5 ; -0.5 |
| `disk_pct_slope` | DOUBLE | 0.00% | 1,479 | -1.769 .. 2.39 | 0.0026 ; -0.4807 ; -0.069 ; 0.0889 ; -0.0854 |
| `disk_pct_cusum` | DOUBLE | 0.00% | 185 | 0 .. 285 | 0 ; 5 ; 15 ; 13 ; 12 |
| `disk_pct_n` | DOUBLE | 0.00% | 59 | 0 .. 13085 | 28 ; 27 ; 13 ; 20 ; 24 |
| `disk_free_mean` | DOUBLE | 0.00% | 2,406 | 0 .. 3803 | 716.5 ; 147.9 ; 304.9 ; 128.5 ; 135.5 |
| `disk_free_min` | DOUBLE | 0.00% | 675 | 0 .. 3775 | 701 ; 94 ; 299 ; 1 ; 133 |
| `disk_free_max` | DOUBLE | 0.00% | 721 | 0 .. 9836 | 722 ; 161 ; 313 ; 931 ; 140 |
| `disk_free_std` | DOUBLE | 0.00% | 2,285 | 0 .. 3047 | 4.54 ; 24.53 ; 3.922 ; 222 ; 1.973 |
| `disk_free_first` | DOUBLE | 0.00% | 692 | 0 .. 9836 | 720 ; 95 ; 299 ; 1 ; 135 |
| `disk_free_last` | DOUBLE | 0.00% | 705 | 0 .. 6075 | 714 ; 157.5 ; 312 ; 25 ; 140 |
| `disk_free_delta` | DOUBLE | 0.00% | 281 | -9817 .. 6052 | -6 ; 62.5 ; 13 ; 24 ; 5 |
| `disk_free_slope` | DOUBLE | 0.00% | 2,170 | -142.1 .. 119.5 | -0.416 ; 1.89 ; 0.3358 ; 12.92 ; 0.1875 |
| `disk_free_cusum` | DOUBLE | 0.00% | 538 | 0 .. 164967 | 53.5 ; 339 ; 35.5 ; 19.5 ; 21 |
| `disk_free_n` | DOUBLE | 0.00% | 59 | 0 .. 13124 | 28 ; 24 ; 13 ; 20 ; 53 |
| `uptime_mean` | DOUBLE | 0.00% | 784 | 0 .. 210.5 | 59.61 ; 1 ; 5.286 ; 3.321 ; 13.43 |
| `uptime_min` | DOUBLE | 0.00% | 63 | 0 .. 209 | 45 ; 1 ; 31 ; 12 ; 5 |
| `uptime_max` | DOUBLE | 0.00% | 95 | 0 .. 211 | 73 ; 1 ; 12 ; 14 ; 27 |
| `uptime_std` | DOUBLE | 0.00% | 1,922 | 0 .. 90.24 | 8.191 ; 0 ; 3.183 ; 2.619 ; 8.152 |
| `uptime_first` | DOUBLE | 0.00% | 87 | 0 .. 209 | 45 ; 1 ; 2 ; 14 ; 6 |
| `uptime_last` | DOUBLE | 0.00% | 80 | 0 .. 211 | 73 ; 1 ; 7 ; 5 ; 2 |
| `uptime_delta` | DOUBLE | 0.00% | 102 | -180 .. 107 | 28 ; 0 ; 5 ; -9 ; -4 |
| `uptime_slope` | DOUBLE | 0.00% | 1,779 | -32.1 .. 2.073 | 1.002 ; 0 ; 0.0602 ; -0.0889 ; -0.0323 |
| `uptime_cusum` | DOUBLE | 0.00% | 287 | 0 .. 2352 | 102 ; 0 ; 18.5 ; 12 ; 68 |
| `uptime_n` | DOUBLE | 0.00% | 59 | 0 .. 13155 | 28 ; 25 ; 13 ; 20 ; 24 |
| `event_total_mean` | DOUBLE | 0.00% | 1,806 | -1.635e+04 .. 503 | -25.48 ; -1.7 ; -3.143 ; 0 ; -2.214 |
| `event_total_min` | DOUBLE | 0.00% | 211 | -25497 .. 0 | -40 ; -3 ; -8.5 ; 0 ; -7 |
| `event_total_max` | DOUBLE | 0.00% | 98 | -7388 .. 1000 | -5 ; -1.5 ; 0 ; -11.5 ; -7 |
| `event_total_std` | DOUBLE | 0.00% | 2,298 | 0 .. 5737 | 9.73 ; 0.5099 ; 1.827 ; 0 ; 1.46 |
| `event_total_first` | DOUBLE | 0.00% | 144 | -8016 .. 500 | -30 ; -1.5 ; -2 ; 0 ; -26 |
| `event_total_last` | DOUBLE | 0.00% | 152 | -15024 .. 498.5 | -31.5 ; -3 ; -1.5 ; 0 ; -26 |
| `event_total_delta` | DOUBLE | 0.00% | 240 | -7008 .. 546.5 | -1.5 ; 0.5 ; 0 ; 4 ; -2 |
| `event_total_slope` | DOUBLE | 0.00% | 2,065 | -526.5 .. 24.6 | -0.0131 ; -0.0285 ; -0.0156 ; 0 ; -0.0107 |
| `event_total_cusum` | DOUBLE | 0.00% | 570 | 0 .. 6.956e+04 | 10 ; 3 ; 7 ; 0 ; 243.5 |
| `event_total_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 25 ; 15 ; 21 ; 0 ; 14 |
| `event_netlat_mean` | DOUBLE | 0.00% | 1,262 | -1.309e+04 .. 163.7 | -2.76 ; -1.5 ; -2.35 ; 0 ; -32.29 |
| `event_netlat_min` | DOUBLE | 0.00% | 26 | -20796 .. 0 | -9.5 ; -1.5 ; -7 ; 0 ; -49.5 |
| `event_netlat_max` | DOUBLE | 0.00% | 19 | -6346 .. 500 | -1.5 ; 0 ; -7 ; -2 ; -24.5 |
| `event_netlat_std` | DOUBLE | 0.00% | 1,451 | 0 .. 4528 | 2.178 ; 0 ; 1.566 ; 14.45 ; 0.1145 |
| `event_netlat_first` | DOUBLE | 0.00% | 21 | -6576 .. 500 | -2 ; -1.5 ; 0 ; -24.5 ; -9.5 |
| `event_netlat_last` | DOUBLE | 0.00% | 28 | -1.172e+04 .. 500 | -2 ; -1.5 ; 0 ; -24.5 ; -9.5 |
| `event_netlat_delta` | DOUBLE | 0.00% | 79 | -5141 .. 549.5 | 0 ; 0.5 ; 7.5 ; 5 ; 40 |
| `event_netlat_slope` | DOUBLE | 0.00% | 1,548 | -399.6 .. 25.5 | 0.0262 ; 0 ; 0.002 ; -1.06 ; 0.0013 |
| `event_netlat_cusum` | DOUBLE | 0.00% | 352 | 0 .. 52176 | 20 ; 0 ; 9.5 ; 250 ; 0.5 |
| `event_netlat_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 25 ; 3 ; 20 ; 0 ; 8 |
| `event_appcrash_mean` | DOUBLE | 0.00% | 341 | -871 .. 424.8 | -18.48 ; -1.5 ; 0 ; -2.111 ; -1.643 |
| `event_appcrash_min` | DOUBLE | 0.00% | 20 | -1662 .. 0 | -24.5 ; -1.5 ; 0 ; -7 ; -2 |
| `event_appcrash_max` | DOUBLE | 0.00% | 15 | -99.5 .. 810 | -1.5 ; 0 ; -7 ; -2 ; -49.5 |
| `event_appcrash_std` | DOUBLE | 0.00% | 368 | 0 .. 593.2 | 8.954 ; 0 ; 1.728 ; 0.2259 ; 0.1785 |
| `event_appcrash_first` | DOUBLE | 0.00% | 14 | -500 .. 500 | -24.5 ; -1.5 ; 0 ; -7 ; -2 |
| `event_appcrash_last` | DOUBLE | 0.00% | 17 | -898.5 .. 500 | -24.5 ; -1.5 ; 0 ; -7 ; -3 |
| `event_appcrash_delta` | DOUBLE | 0.00% | 45 | -592.5 .. 524.5 | 0 ; -5.5 ; -1.5 ; 5.5 ; -5 |
| `event_appcrash_slope` | DOUBLE | 0.00% | 804 | -101.4 .. 15.97 | -0.0338 ; 0 ; 0.0139 ; 0.0062 ; 0.0051 |
| `event_appcrash_cusum` | DOUBLE | 0.00% | 122 | 0 .. 4012 | 0 ; 5.5 ; 1 ; 1.5 ; 6 |
| `event_appcrash_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 25 ; 1 ; 0 ; 9 ; 7 |
| `event_mem_mean` | DOUBLE | 0.00% | 225 | -49.5 .. 0 | 0 ; -1.5 ; -2 ; -2.429 ; -1.577 |
| `event_mem_min` | DOUBLE | 0.00% | 12 | -99.5 .. 0 | 0 ; -1.5 ; -2 ; -7 ; -3 |
| `event_mem_max` | DOUBLE | 0.00% | 9 | -49.5 .. 0 | 0 ; -1.5 ; -2 ; -3 ; -24.5 |
| `event_mem_std` | DOUBLE | 0.00% | 231 | 0 .. 21.58 | 0 ; 1.879 ; 0.1804 ; 0.1571 ; 0.2 |
| `event_mem_first` | DOUBLE | 0.00% | 9 | -49.5 .. 0 | 0 ; -1.5 ; -2 ; -3 ; -24.5 |
| `event_mem_last` | DOUBLE | 0.00% | 9 | -49.5 .. 0 | 0 ; -1.5 ; -2 ; -3 ; -49.5 |
| `event_mem_delta` | DOUBLE | 0.00% | 25 | -40 .. 42.5 | 0 ; -1.5 ; -25 ; 0.5 ; 25 |
| `event_mem_slope` | DOUBLE | 0.00% | 302 | -7.5 .. 5 | 0 ; -0.0874 ; -0.0033 ; 0.0051 ; -0.0068 |
| `event_mem_cusum` | DOUBLE | 0.00% | 95 | 0 .. 455 | 0 ; 6.5 ; 1 ; 0.5 ; 12.5 |
| `event_mem_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 0 ; 4 ; 1 ; 7 ; 2 |
| `event_netoutage_mean` | DOUBLE | 0.00% | 299 | -402 .. 0 | -1.625 ; 0 ; -1.6 ; -1.5 ; -1.684 |
| `event_netoutage_min` | DOUBLE | 0.00% | 13 | -670.5 .. 0 | -2 ; 0 ; -1.5 ; -9.5 ; -7 |
| `event_netoutage_max` | DOUBLE | 0.00% | 11 | -153.5 .. 0 | -1.5 ; 0 ; -3 ; -4.5 ; -2 |
| `event_netoutage_std` | DOUBLE | 0.00% | 295 | 0 .. 148.5 | 0.2165 ; 0 ; 0.2 ; 0.2412 ; 2.504 |
| `event_netoutage_first` | DOUBLE | 0.00% | 11 | -153.5 .. 0 | -1.5 ; 0 ; -2 ; -7 ; -3 |
| `event_netoutage_last` | DOUBLE | 0.00% | 12 | -351 .. 0 | -1.5 ; 0 ; -2 ; -3 ; -24.5 |
| `event_netoutage_delta` | DOUBLE | 0.00% | 20 | -197.5 .. 23 | 0 ; -0.5 ; 0.5 ; 5 ; -1.5 |
| `event_netoutage_slope` | DOUBLE | 0.00% | 469 | -12.9 .. 2.5 | 0.0095 ; 0 ; -0.0228 ; 0.013 ; -0.0471 |
| `event_netoutage_cusum` | DOUBLE | 0.00% | 66 | 0 .. 1468 | 1.5 ; 0 ; 1 ; 3.5 ; 26.25 |
| `event_netoutage_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 12 ; 0 ; 10 ; 2 ; 1 |
| `crash_count_mean` | DOUBLE | 0.00% | 559 | 0 .. 3313 | 42.72 ; 1 ; 0 ; 4.778 ; 3.625 |
| `crash_count_min` | DOUBLE | 0.00% | 45 | 0 .. 1147 | 3 ; 1 ; 0 ; 2 ; 26 |
| `crash_count_max` | DOUBLE | 0.00% | 155 | 0 .. 5328 | 97 ; 1 ; 0 ; 27 ; 7 |
| `crash_count_std` | DOUBLE | 0.00% | 884 | 0 .. 1145 | 20.38 ; 0 ; 7.871 ; 2.643 ; 1.166 |
| `crash_count_first` | DOUBLE | 0.00% | 101 | 0 .. 2405 | 58 ; 1 ; 0 ; 2 ; 4 |
| `crash_count_last` | DOUBLE | 0.00% | 89 | 0 .. 2856 | 50 ; 1 ; 0 ; 3 ; 2 |
| `crash_count_delta` | DOUBLE | 0.00% | 134 | -2290 .. 827 | -8 ; 0 ; 1 ; -1 ; -2 |
| `crash_count_slope` | DOUBLE | 0.00% | 1,346 | -458 .. 61.41 | -0.1459 ; 0 ; -0.029 ; -0.0954 ; -0.0602 |
| `crash_count_cusum` | DOUBLE | 0.00% | 124 | 0 .. 11093 | 209 ; 0 ; 1 ; 2 ; 3 |
| `crash_count_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 25 ; 1 ; 2 ; 0 ; 9 |

Full table: `dict/data__raw__phase1__temporal_features_incidents.csv.columns.csv`.

## Anything odd

- `label`: constant column (one distinct value, 0.0% null)
- `perf_score_delta`: 1,083 negative values (min -98) in a column whose name suggests it cannot be negative
- `perf_score_slope`: 1,346 negative values (min -9.1) in a column whose name suggests it cannot be negative
- `cpu_util_max`: max 101 is above 100 in a percentage-named column
- `cpu_util_delta`: 988 negative values (min -76) in a column whose name suggests it cannot be negative
- `cpu_util_slope`: 1,180 negative values (min -9.5) in a column whose name suggests it cannot be negative
- `cpu_util_cusum`: max 1152 is above 100 in a percentage-named column
- `cpu_util_n`: max 12582 is above 100 in a percentage-named column
- `mem_util_delta`: 1,177 negative values (min -66) in a column whose name suggests it cannot be negative
- `mem_util_slope`: 1,213 negative values (min -7) in a column whose name suggests it cannot be negative
- `mem_util_cusum`: max 8573 is above 100 in a percentage-named column
- `mem_util_n`: max 12587 is above 100 in a percentage-named column
- `disk_pct_delta`: 856 negative values (min -87.5) in a column whose name suggests it cannot be negative
- `disk_pct_slope`: 1,072 negative values (min -1.769) in a column whose name suggests it cannot be negative
- `disk_pct_cusum`: max 285 is above 100 in a percentage-named column
- `disk_pct_n`: max 13085 is above 100 in a percentage-named column
- `disk_free_delta`: 1,425 negative values (min -9817) in a column whose name suggests it cannot be negative
- `disk_free_slope`: 1,446 negative values (min -142.1) in a column whose name suggests it cannot be negative
- `uptime_delta`: 1,068 negative values (min -180) in a column whose name suggests it cannot be negative
- `uptime_slope`: 1,164 negative values (min -32.1) in a column whose name suggests it cannot be negative
- `event_total_mean`: 2,594 negative values (min -1.635e+04) in a column whose name suggests it cannot be negative
- `event_total_min`: 2,618 negative values (min -25497) in a column whose name suggests it cannot be negative
- `event_total_max`: 2,562 negative values (min -7388) in a column whose name suggests it cannot be negative
- `event_total_first`: 2,609 negative values (min -8016) in a column whose name suggests it cannot be negative
- `event_total_last`: 2,613 negative values (min -15024) in a column whose name suggests it cannot be negative
- `event_total_delta`: 993 negative values (min -7008) in a column whose name suggests it cannot be negative
- `event_total_slope`: 1,359 negative values (min -526.5) in a column whose name suggests it cannot be negative
- `crash_count_delta`: 506 negative values (min -2290) in a column whose name suggests it cannot be negative
- `crash_count_slope`: 663 negative values (min -458) in a column whose name suggests it cannot be negative
