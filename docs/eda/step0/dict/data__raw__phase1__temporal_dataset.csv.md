# data__raw__phase1__temporal_dataset.csv

- **Source id:** `data__raw__phase1__temporal_dataset.csv`  | **zone:** raw_phase1  | **format:** csv (.csv)
- **Files:** 1 (total 10.2 MB on disk); first/last modified 2026-09-14 / 2026-09-14
- **Location:** `data/raw/phase1` (stem `temporal_dataset`)
- **Rows:** 12,427  | **Columns:** 151
- **Computed by:** `scripts/b1_profile.py` (DuckDB scans over all files; run 2026-10-27; 7.3 s)

## What one row is

not determined: no identifier column and no date column found, and no single column is unique

## Duplicates

- exact duplicate rows (surplus copies beyond the first): **2** (count(*) - count(distinct hash(all columns)), 64-bit hash)

## Dates

No date/time column found.

## Columns

Samples: top values with row counts for short categorical strings; otherwise values from a random sample of up to 20,000 rows. Identifier-like columns show only the distinct count; free text shows length statistics only.

| column | type | share empty (null + blank) | distinct | min .. max | values / note |
|---|---|---:|---:|---|---|
| `label` | BIGINT | 0.00% | 2 | 0 .. 1 | 0 ; 1 |
| `perf_score_mean` | DOUBLE | 0.00% | 2,490 | 0 .. 100 | 92.71 ; 92.93 ; 96.64 ; 94.79 ; 95.75 |
| `perf_score_min` | DOUBLE | 0.00% | 67 | 0 .. 100 | 78 ; 84 ; 73 ; 85 ; 83 |
| `perf_score_max` | DOUBLE | 0.00% | 46 | 0 .. 100 | 100 ; 95 ; 84 ; 0 ; 90 |
| `perf_score_std` | DOUBLE | 0.00% | 7,937 | 0 .. 45.5 | 4.772 ; 5.405 ; 6.171 ; 5.066 ; 4.911 |
| `perf_score_first` | DOUBLE | 0.00% | 58 | 0 .. 100 | 100 ; 98 ; 97 ; 87 ; 95 |
| `perf_score_last` | DOUBLE | 0.00% | 56 | 0 .. 100 | 97 ; 100 ; 88 ; 90 ; 98 |
| `perf_score_delta` | DOUBLE | 0.00% | 108 | -98 .. 96 | -3 ; 2 ; -12 ; -7 ; 13 |
| `perf_score_slope` | DOUBLE | 0.00% | 5,137 | -10 .. 32.14 | -0.1505 ; -0.1193 ; -0.3596 ; 0.04926 ; 0.1185 |
| `perf_score_cusum` | DOUBLE | 0.00% | 343 | 0 .. 23137 | 19 ; 13 ; 94 ; 43 ; 67 |
| `perf_score_n` | DOUBLE | 0.00% | 76 | 0 .. 12597 | 28 ; 27 ; 6 ; 0 ; 19 |
| `cpu_util_mean` | DOUBLE | 0.00% | 2,705 | 0 .. 104 | 9.857 ; 6.286 ; 7.893 ; 18.11 ; 3 |
| `cpu_util_min` | DOUBLE | 0.00% | 88 | 0 .. 104 | 8 ; 5 ; 7 ; 4 ; 3 |
| `cpu_util_max` | DOUBLE | 0.00% | 105 | 0 .. 112 | 16 ; 23 ; 9 ; 60 ; 3 |
| `cpu_util_std` | DOUBLE | 0.00% | 6,481 | 0 .. 45 | 1.529 ; 3.473 ; 0.4884 ; 22.8 ; 0 |
| `cpu_util_first` | DOUBLE | 0.00% | 100 | 0 .. 104 | 11 ; 5 ; 8 ; 3 ; 7 |
| `cpu_util_last` | DOUBLE | 0.00% | 102 | 0 .. 104 | 9 ; 5 ; 8 ; 3 ; 4 |
| `cpu_util_delta` | DOUBLE | 0.00% | 156 | -91 .. 91 | -2 ; 0 ; 1 ; -1 ; 4 |
| `cpu_util_slope` | DOUBLE | 0.00% | 5,013 | -13 .. 21 | 0.001095 ; -0.0717 ; 0.01341 ; 0.8946 ; 0 |
| `cpu_util_cusum` | DOUBLE | 0.00% | 380 | 0 .. 1152 | 1 ; 0 ; 4 ; 10 ; 3 |
| `cpu_util_n` | DOUBLE | 0.00% | 74 | 0 .. 12582 | 28 ; 6 ; 27 ; 0 ; 20 |
| `cpu_kernel_mean` | DOUBLE | 0.00% | 1,937 | 0 .. 67 | 4.357 ; 3.107 ; 3.607 ; 1.929 ; 2.286 |
| `cpu_kernel_min` | DOUBLE | 0.00% | 49 | 0 .. 67 | 4 ; 3 ; 2 ; 1 ; 6 |
| `cpu_kernel_max` | DOUBLE | 0.00% | 65 | 0 .. 86 | 6 ; 5 ; 8 ; 2 ; 3 |
| `cpu_kernel_std` | DOUBLE | 0.00% | 4,395 | 0 .. 26.23 | 0.6103 ; 0.4088 ; 0.4792 ; 2.127 ; 0.2575 |
| `cpu_kernel_first` | DOUBLE | 0.00% | 56 | 0 .. 70 | 5 ; 3 ; 4 ; 2 ; 7 |
| `cpu_kernel_last` | DOUBLE | 0.00% | 57 | 0 .. 70 | 4 ; 3 ; 2 ; 6 ; 5 |
| `cpu_kernel_delta` | DOUBLE | 0.00% | 78 | -53 .. 64 | -1 ; 0 ; 1 ; 3 ; 7 |
| `cpu_kernel_slope` | DOUBLE | 0.00% | 3,976 | -6.5 .. 9 | -0.009305 ; -0.006294 ; 0.0301 ; 0.07964 ; 0.01095 |
| `cpu_kernel_cusum` | DOUBLE | 0.00% | 235 | 0 .. 474 | 0 ; 9 ; 2 ; 5 ; 6 |
| `cpu_kernel_n` | DOUBLE | 0.00% | 78 | 0 .. 12535 | 28 ; 6 ; 0 ; 20 ; 27 |
| `cpu_queue_mean` | DOUBLE | 0.00% | 1,654 | 0 .. 187 | 0 ; 0.08333 ; 0.1111 ; 0.05556 ; 0.09524 |
| `cpu_queue_min` | DOUBLE | 0.00% | 49 | 0 .. 187 | 0 ; 1 ; 6 ; 2 ; 4 |
| `cpu_queue_max` | DOUBLE | 0.00% | 150 | 0 .. 499 | 0 ; 1 ; 9 ; 2 ; 4 |
| `cpu_queue_std` | DOUBLE | 0.00% | 3,026 | 0 .. 196.2 | 0 ; 0.2764 ; 0.3143 ; 0.2291 ; 0.2935 |
| `cpu_queue_first` | DOUBLE | 0.00% | 77 | 0 .. 271 | 0 ; 1 ; 6 ; 5 ; 2 |
| `cpu_queue_last` | DOUBLE | 0.00% | 86 | 0 .. 187 | 0 ; 1 ; 6 ; 13 ; 4 |
| `cpu_queue_delta` | DOUBLE | 0.00% | 126 | -172 .. 164 | 0 ; 1 ; 13 ; 4 ; -5 |
| `cpu_queue_slope` | DOUBLE | 0.00% | 3,306 | -7.029 .. 16.17 | 0 ; -0.03147 ; 0.01032 ; -0.005364 ; -0.009288 |
| `cpu_queue_cusum` | DOUBLE | 0.00% | 141 | 0 .. 1459 | 0 ; 2 ; 1 ; 3 ; 6 |
| `cpu_queue_n` | DOUBLE | 0.00% | 59 | 0 .. 139 | 0 ; 27 ; 12 ; 28 ; 20 |
| `mem_util_mean` | DOUBLE | 0.00% | 3,589 | 0 .. 95.11 | 70.04 ; 53.79 ; 75.86 ; 52.46 ; 60.89 |
| `mem_util_min` | DOUBLE | 0.00% | 91 | 0 .. 94 | 63 ; 47 ; 69 ; 45 ; 51 |
| `mem_util_max` | DOUBLE | 0.00% | 89 | 0 .. 98 | 78 ; 59 ; 82 ; 58 ; 68 |
| `mem_util_std` | DOUBLE | 0.00% | 8,032 | 0 .. 41.37 | 2.679 ; 3.687 ; 3.989 ; 3.756 ; 3.957 |
| `mem_util_first` | DOUBLE | 0.00% | 92 | 0 .. 98 | 71 ; 57 ; 69 ; 56 ; 61 |
| `mem_util_last` | DOUBLE | 0.00% | 91 | 0 .. 98 | 69 ; 57 ; 80 ; 54 ; 59 |
| `mem_util_delta` | DOUBLE | 0.00% | 114 | -83 .. 89 | -2 ; 0 ; 11 ; -9 ; 2 |
| `mem_util_slope` | DOUBLE | 0.00% | 6,279 | -16 .. 51 | 0.0457 ; -0.1834 ; 0.3558 ; -0.142 ; 0.3283 |
| `mem_util_cusum` | DOUBLE | 0.00% | 452 | 0 .. 8573 | 17 ; 50.5 ; 46.5 ; 40 ; 38 |
| `mem_util_n` | DOUBLE | 0.00% | 76 | 0 .. 12587 | 28 ; 27 ; 6 ; 0 ; 18 |
| `mem_pressure_mean` | DOUBLE | 0.00% | 1,455 | 0 .. 4256 | 0 ; 131 ; 92.14 ; 75.5 ; 146.5 |
| `mem_pressure_min` | DOUBLE | 0.00% | 125 | 0 .. 1262 | 0 ; 17 ; 10 ; 46 ; 7 |
| `mem_pressure_max` | DOUBLE | 0.00% | 770 | 0 .. 10881 | 0 ; 317 ; 289 ; 249 ; 347 |
| `mem_pressure_std` | DOUBLE | 0.00% | 1,598 | 0 .. 3171 | 0 ; 80.05 ; 73.54 ; 65.38 ; 64.81 |
| `mem_pressure_first` | DOUBLE | 0.00% | 360 | 0 .. 5531 | 0 ; 76 ; 10 ; 24 ; 126 |
| `mem_pressure_last` | DOUBLE | 0.00% | 373 | 0 .. 6681 | 0 ; 107 ; 59 ; 120 ; 54 |
| `mem_pressure_delta` | DOUBLE | 0.00% | 537 | -5451 .. 6681 | 0 ; 31 ; 49 ; 96 ; -72 |
| `mem_pressure_slope` | DOUBLE | 0.00% | 1,573 | -293.4 .. 271 | 0 ; 2.669 ; -2.091 ; -1.646 ; 0.942 |
| `mem_pressure_cusum` | DOUBLE | 0.00% | 755 | 0 .. 3.246e+04 | 0 ; 239 ; 124 ; 219.5 ; 258 |
| `mem_pressure_n` | DOUBLE | 0.00% | 48 | 0 .. 12446 | 0 ; 23 ; 28 ; 10 ; 3 |
| `disk_pct_mean` | DOUBLE | 0.00% | 3,549 | 0 .. 100 | 37.43 ; 35.93 ; 39.14 ; 31.93 ; 34.39 |
| `disk_pct_min` | DOUBLE | 0.00% | 168 | 0 .. 100 | 35 ; 30 ; 33 ; 9 ; 46 |
| `disk_pct_max` | DOUBLE | 0.00% | 187 | 0 .. 100 | 40 ; 36 ; 47 ; 33 ; 35 |
| `disk_pct_std` | DOUBLE | 0.00% | 3,293 | 0 .. 30.84 | 1.591 ; 0.2575 ; 7.244 ; 1.033 ; 0.5567 |
| `disk_pct_first` | DOUBLE | 0.00% | 175 | 0 .. 100 | 35 ; 36 ; 45 ; 33 ; 10 |
| `disk_pct_last` | DOUBLE | 0.00% | 169 | 0 .. 100 | 40 ; 35 ; 32 ; 34 ; 10 |
| `disk_pct_delta` | DOUBLE | 0.00% | 153 | -87.5 .. 84 | 5 ; -1 ; -13 ; 1 ; 0 |
| `disk_pct_slope` | DOUBLE | 0.00% | 3,601 | -3.045 .. 52 | 0.1905 ; -0.01423 ; -0.7482 ; -0.09852 ; 0.02709 |
| `disk_pct_cusum` | DOUBLE | 0.00% | 358 | 0 .. 1239 | 12 ; 2 ; 177 ; 1 ; 4 |
| `disk_pct_n` | DOUBLE | 0.00% | 77 | 0 .. 13085 | 28 ; 6 ; 20 ; 1 ; 23 |
| `disk_free_mean` | DOUBLE | 0.00% | 7,779 | 0 .. 3803 | 147.8 ; 150.9 ; 143.4 ; 160.5 ; 154.5 |
| `disk_free_min` | DOUBLE | 0.00% | 1,048 | 0 .. 3775 | 141 ; 150 ; 126 ; 159 ; 153 |
| `disk_free_max` | DOUBLE | 0.00% | 1,106 | 0 .. 9966 | 154 ; 165 ; 164 ; 157 ; 866 |
| `disk_free_std` | DOUBLE | 0.00% | 7,056 | 0 .. 3723 | 3.849 ; 1.145 ; 16.97 ; 1.783 ; 0.7792 |
| `disk_free_first` | DOUBLE | 0.00% | 1,047 | 0 .. 9836 | 154 ; 151 ; 129 ; 159 ; 157 |
| `disk_free_last` | DOUBLE | 0.00% | 1,045 | 0 .. 8630 | 142 ; 154 ; 160 ; 162 ; 858 |
| `disk_free_delta` | DOUBLE | 0.00% | 488 | -9817 .. 8571 | -12 ; 3 ; 31 ; -3 ; -14 |
| `disk_free_slope` | DOUBLE | 0.00% | 6,036 | -245 .. 280.1 | -0.4614 ; 0.0457 ; 1.752 ; 0.1752 ; -0.0301 |
| `disk_free_cusum` | DOUBLE | 0.00% | 892 | 0 .. 164967 | 47 ; 3.5 ; 21 ; 13 ; 5 |
| `disk_free_n` | DOUBLE | 0.00% | 77 | 0 .. 13124 | 28 ; 6 ; 20 ; 1 ; 23 |
| `uptime_mean` | DOUBLE | 0.00% | 1,482 | 0 .. 321 | 5.286 ; 3.536 ; 6.929 ; 6.464 ; 11.89 |
| `uptime_min` | DOUBLE | 0.00% | 101 | 0 .. 321 | 1 ; 28 ; 4 ; 8 ; 38 |
| `uptime_max` | DOUBLE | 0.00% | 136 | 0 .. 333 | 14 ; 11 ; 17 ; 16 ; 25 |
| `uptime_std` | DOUBLE | 0.00% | 6,077 | 0 .. 153.7 | 3.881 ; 2.982 ; 4.75 ; 4.96 ; 7.566 |
| `uptime_first` | DOUBLE | 0.00% | 123 | 0 .. 321 | 4 ; 3 ; 8 ; 6 ; 14 |
| `uptime_last` | DOUBLE | 0.00% | 115 | 0 .. 321 | 2 ; 4 ; 17 ; 6 ; 1 |
| `uptime_delta` | DOUBLE | 0.00% | 147 | -305 .. 107 | -2 ; 1 ; 14 ; -5 ; 4 |
| `uptime_slope` | DOUBLE | 0.00% | 4,879 | -42 .. 2.122 | 0.1357 ; -0.205 ; 0.5129 ; -0.3648 ; 0.7567 |
| `uptime_cusum` | DOUBLE | 0.00% | 469 | 0 .. 2363 | 19 ; 14.5 ; 32 ; 34 ; 76.5 |
| `uptime_n` | DOUBLE | 0.00% | 77 | 0 .. 13155 | 28 ; 6 ; 20 ; 1 ; 23 |
| `event_total_mean` | DOUBLE | 0.00% | 4,961 | -1.635e+04 .. 717.9 | -2.229 ; -2.159 ; -2.643 ; -2.167 ; -2.182 |
| `event_total_min` | DOUBLE | 0.00% | 290 | -25497 .. 500 | -8.5 ; -7 ; -12.5 ; -3 ; -2 |
| `event_total_max` | DOUBLE | 0.00% | 163 | -7388 .. 1000 | -1.5 ; 500 ; -51 ; 0 ; 498 |
| `event_total_std` | DOUBLE | 0.00% | 9,242 | 0 .. 5737 | 1.472 ; 1.247 ; 2.799 ; 0.6236 ; 1.534 |
| `event_total_first` | DOUBLE | 0.00% | 229 | -8016 .. 500 | -1.5 ; -3 ; 500 ; -51 ; -2 |
| `event_total_last` | DOUBLE | 0.00% | 234 | -15024 .. 998.5 | -1.5 ; -2 ; -99.5 ; -51 ; -7 |
| `event_total_delta` | DOUBLE | 0.00% | 400 | -7008 .. 606.5 | 0 ; -0.5 ; 1.5 ; -599.5 ; 0.5 |
| `event_total_slope` | DOUBLE | 0.00% | 10,070 | -526.5 .. 43 | -0.05564 ; 0.01332 ; -0.1386 ; -0.000839 ; 0.001972 |
| `event_total_cusum` | DOUBLE | 0.00% | 1,139 | 0 .. 6.956e+04 | 17.5 ; 14.5 ; 16 ; 5.5 ; 15 |
| `event_total_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 24 ; 22 ; 14 ; 18 ; 28 |
| `event_netlat_mean` | DOUBLE | 0.00% | 3,265 | -1.309e+04 .. 721 | -1.5 ; -1.714 ; -1.523 ; -1.531 ; 118.2 |
| `event_netlat_min` | DOUBLE | 0.00% | 48 | -20796 .. 500 | -1.5 ; -2 ; -99.5 ; -49.5 ; 0 |
| `event_netlat_max` | DOUBLE | 0.00% | 25 | -6346 .. 1000 | -1.5 ; 500 ; -49.5 ; 0 ; -24.5 |
| `event_netlat_std` | DOUBLE | 0.00% | 4,864 | 0 .. 4528 | 0 ; 0.2474 ; 0.1041 ; 0.121 ; 284.9 |
| `event_netlat_first` | DOUBLE | 0.00% | 35 | -6576 .. 500 | -1.5 ; 500 ; -49.5 ; -2 ; 0 |
| `event_netlat_last` | DOUBLE | 0.00% | 41 | -1.172e+04 .. 1000 | -1.5 ; -99.5 ; -49.5 ; -2 ; 0 |
| `event_netlat_delta` | DOUBLE | 0.00% | 118 | -5141 .. 599.5 | 0 ; -599.5 ; 0.5 ; 5.5 ; -50 |
| `event_netlat_slope` | DOUBLE | 0.00% | 7,531 | -399.6 .. 40 | 0 ; -0.02488 ; -0.000313 ; -0.004822 ; 2.024 |
| `event_netlat_cusum` | DOUBLE | 0.00% | 627 | 0 .. 52176 | 0 ; 3 ; 0.5 ; 1.5 ; 4.5 |
| `event_netlat_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 8 ; 11 ; 13 ; 14 ; 22 |
| `event_appcrash_mean` | DOUBLE | 0.00% | 995 | -871 .. 500 | -7 ; -1.938 ; -3.625 ; -1.5 ; -2.417 |
| `event_appcrash_min` | DOUBLE | 0.00% | 30 | -1662 .. 500 | -7 ; -9.5 ; -1.5 ; 0 ; -2 |
| `event_appcrash_max` | DOUBLE | 0.00% | 15 | -99.5 .. 810 | -7 ; -1.5 ; 0 ; 500 ; -99.5 |
| `event_appcrash_std` | DOUBLE | 0.00% | 1,178 | 0 .. 593.2 | 0 ; 1.321 ; 3.398 ; 2.05 ; 2.382 |
| `event_appcrash_first` | DOUBLE | 0.00% | 17 | -500 .. 500 | -7 ; -1.5 ; 0 ; -2 ; -99.5 |
| `event_appcrash_last` | DOUBLE | 0.00% | 19 | -898.5 .. 500 | -7 ; -1.5 ; -2 ; 0 ; -99.5 |
| `event_appcrash_delta` | DOUBLE | 0.00% | 66 | -592.5 .. 599.5 | 0 ; -0.5 ; -5.5 ; 0.5 ; 47.5 |
| `event_appcrash_slope` | DOUBLE | 0.00% | 4,191 | -101.4 .. 71.64 | 0 ; 0.02951 ; -0.283 ; -0.1062 ; -0.1132 |
| `event_appcrash_cusum` | DOUBLE | 0.00% | 273 | 0 .. 4012 | 0 ; 7 ; 8 ; 5.5 ; 6.5 |
| `event_appcrash_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 1 ; 16 ; 4 ; 10 ; 6 |
| `event_mem_mean` | DOUBLE | 0.00% | 1,145 | -51.29 .. 0 | -1.5 ; 0 ; -7 ; -1.615 ; -2.472 |
| `event_mem_min` | DOUBLE | 0.00% | 18 | -99.5 .. 0 | -1.5 ; 0 ; -7 ; -2 ; -24.5 |
| `event_mem_max` | DOUBLE | 0.00% | 9 | -49.5 .. 0 | -1.5 ; 0 ; -7 ; -2 ; -24.5 |
| `event_mem_std` | DOUBLE | 0.00% | 1,317 | 0 .. 23.75 | 0 ; 0.2107 ; 2.031 ; 2.194 ; 0.2165 |
| `event_mem_first` | DOUBLE | 0.00% | 13 | -49.5 .. 0 | -1.5 ; 0 ; -7 ; -2 ; -24.5 |
| `event_mem_last` | DOUBLE | 0.00% | 10 | -49.5 .. 0 | -1.5 ; 0 ; -7 ; -2 ; -9.5 |
| `event_mem_delta` | DOUBLE | 0.00% | 37 | -48 .. 48 | 0 ; 0.5 ; -5 ; 15 ; -7.5 |
| `event_mem_slope` | DOUBLE | 0.00% | 2,110 | -47.5 .. 15 | 0 ; 0.009076 ; -0.05442 ; -0.1386 ; -0.01923 |
| `event_mem_cusum` | DOUBLE | 0.00% | 310 | 0 .. 455 | 0 ; 1.5 ; 17.5 ; 19.5 ; 67 |
| `event_mem_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 1 ; 0 ; 2 ; 6 ; 13 |
| `event_netoutage_mean` | DOUBLE | 0.00% | 509 | -402 .. 0 | -1.575 ; 0 ; -1.5 ; -1.75 ; -4.964 |
| `event_netoutage_min` | DOUBLE | 0.00% | 15 | -670.5 .. 0 | -2 ; 0 ; -1.5 ; -9.5 ; -7 |
| `event_netoutage_max` | DOUBLE | 0.00% | 11 | -153.5 .. 0 | -1.5 ; 0 ; -2 ; -7 ; -24.5 |
| `event_netoutage_std` | DOUBLE | 0.00% | 568 | 0 .. 148.5 | 0.1785 ; 0 ; 0.25 ; 3.232 ; 2.593 |
| `event_netoutage_first` | DOUBLE | 0.00% | 12 | -153.5 .. 0 | -1.5 ; 0 ; -2 ; -7 ; -9.5 |
| `event_netoutage_last` | DOUBLE | 0.00% | 13 | -351 .. 0 | -1.5 ; 0 ; -9.5 ; -7 ; -2 |
| `event_netoutage_delta` | DOUBLE | 0.00% | 25 | -197.5 .. 23 | 0 ; 0.5 ; -2.5 ; -5.5 ; -0.5 |
| `event_netoutage_slope` | DOUBLE | 0.00% | 2,544 | -12.9 .. 5.5 | 0.008072 ; 0 ; 0.1667 ; 0.1865 ; -0.339 |
| `event_netoutage_cusum` | DOUBLE | 0.00% | 99 | 0 .. 1468 | 1.5 ; 0 ; 0.25 ; 20 ; 5.5 |
| `event_netoutage_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 20 ; 0 ; 2 ; 1 ; 3 |
| `crash_count_mean` | DOUBLE | 0.00% | 1,631 | 0 .. 9711 | 27 ; 4.312 ; 12.5 ; 2 ; 6 |
| `crash_count_min` | DOUBLE | 0.00% | 101 | 0 .. 2149 | 27 ; 1 ; 0 ; 2 ; 28 |
| `crash_count_max` | DOUBLE | 0.00% | 375 | 0 .. 34078 | 27 ; 43 ; 4 ; 0 ; 3 |
| `crash_count_std` | DOUBLE | 0.00% | 3,517 | 0 .. 1.535e+04 | 0 ; 6.049 ; 17.68 ; 0.8944 ; 9.399 |
| `crash_count_first` | DOUBLE | 0.00% | 215 | 0 .. 34078 | 27 ; 2 ; 1 ; 0 ; 3 |
| `crash_count_last` | DOUBLE | 0.00% | 192 | 0 .. 3106 | 27 ; 3 ; 5 ; 2 ; 0 |
| `crash_count_delta` | DOUBLE | 0.00% | 258 | -34077 .. 3105 | 0 ; 1 ; 4 ; -1 ; 25 |
| `crash_count_slope` | DOUBLE | 0.00% | 6,529 | -1258 .. 443.6 | 0 ; -0.1323 ; 1.538 ; -0.02324 ; 0.5097 |
| `crash_count_cusum` | DOUBLE | 0.00% | 277 | 0 .. 11093 | 0 ; 1 ; 4 ; 2 ; 3 |
| `crash_count_n` | DOUBLE | 0.00% | 29 | 0 .. 28 | 1 ; 16 ; 4 ; 10 ; 6 |

Full table: `dict/data__raw__phase1__temporal_dataset.csv.columns.csv`.

## Anything odd

- `perf_score_delta`: 4,718 negative values (min -98) in a column whose name suggests it cannot be negative
- `perf_score_slope`: 6,201 negative values (min -10) in a column whose name suggests it cannot be negative
- `cpu_util_mean`: max 104 is above 100 in a percentage-named column
- `cpu_util_min`: max 104 is above 100 in a percentage-named column
- `cpu_util_max`: max 112 is above 100 in a percentage-named column
- `cpu_util_first`: max 104 is above 100 in a percentage-named column
- `cpu_util_last`: max 104 is above 100 in a percentage-named column
- `cpu_util_delta`: 4,214 negative values (min -91) in a column whose name suggests it cannot be negative
- `cpu_util_slope`: 5,279 negative values (min -13) in a column whose name suggests it cannot be negative
- `cpu_util_cusum`: max 1152 is above 100 in a percentage-named column
- `cpu_util_n`: max 12582 is above 100 in a percentage-named column
- `mem_util_delta`: 5,237 negative values (min -83) in a column whose name suggests it cannot be negative
- `mem_util_slope`: 5,394 negative values (min -16) in a column whose name suggests it cannot be negative
- `mem_util_cusum`: max 8573 is above 100 in a percentage-named column
- `mem_util_n`: max 12587 is above 100 in a percentage-named column
- `disk_pct_delta`: 3,883 negative values (min -87.5) in a column whose name suggests it cannot be negative
- `disk_pct_slope`: 4,952 negative values (min -3.045) in a column whose name suggests it cannot be negative
- `disk_pct_cusum`: max 1239 is above 100 in a percentage-named column
- `disk_pct_n`: max 13085 is above 100 in a percentage-named column
- `disk_free_delta`: 6,251 negative values (min -9817) in a column whose name suggests it cannot be negative
- `disk_free_slope`: 6,483 negative values (min -245) in a column whose name suggests it cannot be negative
- `uptime_delta`: 5,009 negative values (min -305) in a column whose name suggests it cannot be negative
- `uptime_slope`: 5,384 negative values (min -42) in a column whose name suggests it cannot be negative
- `event_total_mean`: 11,530 negative values (min -1.635e+04) in a column whose name suggests it cannot be negative
- `event_total_min`: 11,851 negative values (min -25497) in a column whose name suggests it cannot be negative
- `event_total_max`: 11,329 negative values (min -7388) in a column whose name suggests it cannot be negative
- `event_total_first`: 11,716 negative values (min -8016) in a column whose name suggests it cannot be negative
- `event_total_last`: 11,733 negative values (min -15024) in a column whose name suggests it cannot be negative
- `event_total_delta`: 4,263 negative values (min -7008) in a column whose name suggests it cannot be negative
- `event_total_slope`: 6,024 negative values (min -526.5) in a column whose name suggests it cannot be negative
- `crash_count_delta`: 2,279 negative values (min -34077) in a column whose name suggests it cannot be negative
- `crash_count_slope`: 2,918 negative values (min -1258) in a column whose name suggests it cannot be negative
