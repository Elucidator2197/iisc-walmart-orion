# Model inputs

*Built by `python3 scripts/build_features.py` (2026-10-23; reports in `runs/2026-10-23_features/`); this file by `scripts/write_features_doc.py`. Code: `src/orion_ew/features/groups.py`. Nothing here was tuned or trained.*

## How every group is built

- **Examples:** every example of `configs/splits.yaml` (v5 protocol: training W35-W39, locked test and fresh-PC test W40-W41) under **both** label versions - v4 and the decided v5 of `runs/2026-10-15_label_check/DECISION.md` (v4 minus the store-device tickets; physical-damage PCs left out) - 47,380 keys (host = pc_key, ref_date, week, role). Files: `data/features/<group>/<week>.parquet`, one row per example; join on host + ref_date + role.
- **Window:** the core one - 30-day lookback ending 3 days (GAP) before the reference day.
- **Summaries:** level readings get the 9 core summaries (mean, min, max, std, first, last, delta, slope, cusum); event counts get total, days with an event, busiest day and last 7 days; version / static / profile / personal inputs are values as of the window end.
- **Has-data flag and missing values:** every group has `<group>__has_data` (any day of the source in the window) and `<group>__days`. Inputs are NaN when the PC has no data in the window - never filled with 0. Counts are 0 only on days the source covered the PC (core-telemetry days in ISO weeks in which the source has a row for that PC). Values beyond float32 (garbage) are treated as missing.
- **Coverage rule:** a group marked *unstable coverage* below changes coverage a lot between weeks; use it only together with its has-data flag, and evaluate it only on the PCs and weeks it covers, so a model cannot learn the week (or the pull) from missing data.
- **Sources:** only the data store (`data/daily/`, `data/tickets/`, `data/daily/pcs.parquet`) and `artifacts/log_events.parquet`; never `data/incoming/`. Prompt 8 builds the new weeks with the same code.

## Summary per group

| group | inputs | examples with data W35 / W36 / W37 / W38 / W39 / W40 / W41 | coverage | has-data AUC (v5) | top input v5 (AUC) | top input v4 (AUC) |
|---|---:|---|---|---:|---|---|
| health_system_events | 83 | 88% / 89% / 88% / 92% / 95% / 96% / 96% | stable | 0.538 | sys_update_fail__cusum (0.62) | sys_update_fail__cusum (0.60) |
| health_smart | 38 | 64% / 63% / 64% / 67% / 64% / 75% / 75% | **unstable** | 0.578 | hyg_disk_errors__min (0.39) | hyg_disk_errors__min (0.39) |
| health_battery | 20 | 86% / 88% / 88% / 91% / 94% / 96% / 96% | **unstable** | 0.539 | bat_health_pct__max (0.42) | bat_health_pct__max (0.43) |
| health_driver_errors | 11 | 88% / 89% / 88% / 91% / 94% / 96% / 96% | stable | 0.539 | drv_errors__max (0.58) | drv_errors__max (0.57) |
| health_app_perf | 20 | 86% / 88% / 88% / 91% / 94% / 96% / 96% | **unstable** | 0.539 | app_max_mem__max (0.59) | app_max_mem__max (0.59) |
| health_top_process | 11 | 86% / 88% / 88% / 91% / 94% / 96% / 96% | **unstable** | 0.539 | proc_max_kernel__last (0.56) | proc_max_kernel__mean (0.57) |
| health_wifi | 11 | 64% / 63% / 64% / 67% / 64% / 75% / 75% | **unstable** | 0.578 | wifi_signal__std (0.63) | wifi_signal__std (0.63) |
| network_adapter | 56 | 86% / 88% / 88% / 91% / 94% / 96% / 96% | **unstable** | 0.539 | net_adapters__max (0.65) | net_adapters__max (0.63) |
| network_dhcp | 38 | 64% / 63% / 64% / 67% / 64% / 75% / 75% | **unstable** | 0.578 | dhcp_ips__min (0.46) | dhcp_ips__min (0.46) |
| eventlog | 66 | 88% / 89% / 88% / 91% / 94% / 96% / 96% | stable | 0.539 | tpl_ed_app_crash__days_with (0.61) | tpl_ed_app_crash__days_with (0.60) |
| versions | 16 | 88% / 89% / 88% / 91% / 94% / 96% / 96% | stable | 0.539 | app_new14 (0.58) | app_new14 (0.59) |
| static | 9 | 88% / 89% / 88% / 91% / 94% / 96% / 96% | stable | 0.539 | os_build (0.56) | os_build (0.55) |
| profile | 8 | 100% / 100% / 100% / 100% / 100% / 100% / 100% | stable | - | model_dh_rate_v4 (0.65) | model_dh_rate_v4 (0.64) |
| personal | 13 | 68% / 86% / 84% / 86% / 86% / 86% / 86% | stable | 0.394 | earlier_callers (0.55) | pcs_same_ip24 (0.55) |

AUC = ROC-AUC of the input for device-health vs healthy examples, training weeks only, examples with data (0.5 = no difference; below 0.5 = lower values for device health). Has-data AUC near 0.5 means having data does not itself separate the classes.

## health_system_events

Source: data/daily/extra/system_events_daily_log. Summaries: 9 core. Share of input values missing: 0.056; examples without data: 6%. Coverage: stable.

PCs / PC-days per week (source): W31 28,884 / 199,679, W32 29,100 / 201,389, W33 29,371 / 203,304, W34 29,769 / 205,770, W35 30,237 / 208,241, W36 30,376 / 209,749, W37 31,400 / 212,950, W38 32,599 / 222,127, W39 32,829 / 227,194, W40 32,885 / 226,975, W41 32,651 / 226,097

Examples with data per week: W35 3,723/4,239, W36 3,364/3,787, W37 3,022/3,428, W38 3,232/3,522, W39 3,503/3,704, W40 16,867/17,538, W41 17,036/17,709, W42 16,998/17,839, W43 7,481/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_system_events__sys_update_fail__cusum | 0.616 | health_system_events__sys_update_fail__cusum | 0.602 |
| 2 | health_system_events__sys_errors_total__cusum | 0.613 | health_system_events__sys_errors_total__cusum | 0.598 |
| 3 | health_system_events__sys_update_fail__mean | 0.607 | health_system_events__sys_update_fail__mean | 0.594 |
| 4 | health_system_events__sys_update_fail__std | 0.607 | health_system_events__sys_update_fail__std | 0.593 |
| 5 | health_system_events__sys_errors_total__mean | 0.605 | health_system_events__sys_errors_total__mean | 0.59 |

- counts_filled_on_covered_days: ['sys_storage_err', 'sys_whea', 'sys_unexpected_shutdown', 'sys_update_fail', 'sys_pnp_warn', 'sys_cpu_throttle', 'sys_acpi_err', 'sys_driver_critical', 'sys_errors_total']

**Inputs (83):** `health_system_events__sys_storage_err__mean`, `health_system_events__sys_storage_err__min`, `health_system_events__sys_storage_err__max`, `health_system_events__sys_storage_err__std`, `health_system_events__sys_storage_err__first`, `health_system_events__sys_storage_err__last`, `health_system_events__sys_storage_err__delta`, `health_system_events__sys_storage_err__slope`, `health_system_events__sys_storage_err__cusum`, `health_system_events__sys_whea__mean`, `health_system_events__sys_whea__min`, `health_system_events__sys_whea__max`, `health_system_events__sys_whea__std`, `health_system_events__sys_whea__first`, `health_system_events__sys_whea__last`, `health_system_events__sys_whea__delta`, `health_system_events__sys_whea__slope`, `health_system_events__sys_whea__cusum`, `health_system_events__sys_unexpected_shutdown__mean`, `health_system_events__sys_unexpected_shutdown__min`, `health_system_events__sys_unexpected_shutdown__max`, `health_system_events__sys_unexpected_shutdown__std`, `health_system_events__sys_unexpected_shutdown__first`, `health_system_events__sys_unexpected_shutdown__last`, `health_system_events__sys_unexpected_shutdown__delta`, `health_system_events__sys_unexpected_shutdown__slope`, `health_system_events__sys_unexpected_shutdown__cusum`, `health_system_events__sys_update_fail__mean`, `health_system_events__sys_update_fail__min`, `health_system_events__sys_update_fail__max`, `health_system_events__sys_update_fail__std`, `health_system_events__sys_update_fail__first`, `health_system_events__sys_update_fail__last`, `health_system_events__sys_update_fail__delta`, `health_system_events__sys_update_fail__slope`, `health_system_events__sys_update_fail__cusum`, `health_system_events__sys_pnp_warn__mean`, `health_system_events__sys_pnp_warn__min`, `health_system_events__sys_pnp_warn__max`, `health_system_events__sys_pnp_warn__std`, `health_system_events__sys_pnp_warn__first`, `health_system_events__sys_pnp_warn__last`, `health_system_events__sys_pnp_warn__delta`, `health_system_events__sys_pnp_warn__slope`, `health_system_events__sys_pnp_warn__cusum`, `health_system_events__sys_cpu_throttle__mean`, `health_system_events__sys_cpu_throttle__min`, `health_system_events__sys_cpu_throttle__max`, `health_system_events__sys_cpu_throttle__std`, `health_system_events__sys_cpu_throttle__first`, `health_system_events__sys_cpu_throttle__last`, `health_system_events__sys_cpu_throttle__delta`, `health_system_events__sys_cpu_throttle__slope`, `health_system_events__sys_cpu_throttle__cusum`, `health_system_events__sys_acpi_err__mean`, `health_system_events__sys_acpi_err__min`, `health_system_events__sys_acpi_err__max`, `health_system_events__sys_acpi_err__std`, `health_system_events__sys_acpi_err__first`, `health_system_events__sys_acpi_err__last`, `health_system_events__sys_acpi_err__delta`, `health_system_events__sys_acpi_err__slope`, `health_system_events__sys_acpi_err__cusum`, `health_system_events__sys_driver_critical__mean`, `health_system_events__sys_driver_critical__min`, `health_system_events__sys_driver_critical__max`, `health_system_events__sys_driver_critical__std`, `health_system_events__sys_driver_critical__first`, `health_system_events__sys_driver_critical__last`, `health_system_events__sys_driver_critical__delta`, `health_system_events__sys_driver_critical__slope`, `health_system_events__sys_driver_critical__cusum`, `health_system_events__sys_errors_total__mean`, `health_system_events__sys_errors_total__min`, `health_system_events__sys_errors_total__max`, `health_system_events__sys_errors_total__std`, `health_system_events__sys_errors_total__first`, `health_system_events__sys_errors_total__last`, `health_system_events__sys_errors_total__delta`, `health_system_events__sys_errors_total__slope`, `health_system_events__sys_errors_total__cusum`, `health_system_events__days`, `health_system_events__has_data`

## health_smart

Source: data/daily/extra/hygiene_checks_daily_summary. Summaries: 9 core. Share of input values missing: 0.305; examples without data: 29%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 11,797 / 81,277, W32 12,059 / 83,061, W33 12,765 / 88,036, W34 14,195 / 97,751, W35 16,545 / 113,344, W36 21,119 / 145,649, W37 24,597 / 167,142, W38 25,419 / 173,565, W39 25,595 / 176,937, W40 22,481 / 155,149, W41 25,374 / 175,621

Examples with data per week: W35 2,707/4,239, W36 2,394/3,787, W37 2,209/3,428, W38 2,348/3,522, W39 2,384/3,704, W40 13,134/17,538, W41 13,350/17,709, W42 12,502/17,839, W43 5,494/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_smart__hyg_disk_errors__min | 0.391 | health_smart__hyg_disk_errors__min | 0.394 |
| 2 | health_smart__hyg_disk_errors__mean | 0.399 | health_smart__hyg_disk_errors__mean | 0.401 |
| 3 | health_smart__hyg_disk_errors__last | 0.4 | health_smart__hyg_disk_errors__last | 0.405 |
| 4 | health_smart__hyg_disk_errors__first | 0.404 | health_smart__hyg_disk_errors__max | 0.409 |
| 5 | health_smart__hyg_disk_errors__max | 0.406 | health_smart__hyg_disk_errors__first | 0.41 |

- counts_filled_on_covered_days: ['hyg_noncompliant']

**Inputs (38):** `health_smart__hyg_disk_errors__mean`, `health_smart__hyg_disk_errors__min`, `health_smart__hyg_disk_errors__max`, `health_smart__hyg_disk_errors__std`, `health_smart__hyg_disk_errors__first`, `health_smart__hyg_disk_errors__last`, `health_smart__hyg_disk_errors__delta`, `health_smart__hyg_disk_errors__slope`, `health_smart__hyg_disk_errors__cusum`, `health_smart__hyg_smart_errors__mean`, `health_smart__hyg_smart_errors__min`, `health_smart__hyg_smart_errors__max`, `health_smart__hyg_smart_errors__std`, `health_smart__hyg_smart_errors__first`, `health_smart__hyg_smart_errors__last`, `health_smart__hyg_smart_errors__delta`, `health_smart__hyg_smart_errors__slope`, `health_smart__hyg_smart_errors__cusum`, `health_smart__hyg_bad_block_pct__mean`, `health_smart__hyg_bad_block_pct__min`, `health_smart__hyg_bad_block_pct__max`, `health_smart__hyg_bad_block_pct__std`, `health_smart__hyg_bad_block_pct__first`, `health_smart__hyg_bad_block_pct__last`, `health_smart__hyg_bad_block_pct__delta`, `health_smart__hyg_bad_block_pct__slope`, `health_smart__hyg_bad_block_pct__cusum`, `health_smart__hyg_noncompliant__mean`, `health_smart__hyg_noncompliant__min`, `health_smart__hyg_noncompliant__max`, `health_smart__hyg_noncompliant__std`, `health_smart__hyg_noncompliant__first`, `health_smart__hyg_noncompliant__last`, `health_smart__hyg_noncompliant__delta`, `health_smart__hyg_noncompliant__slope`, `health_smart__hyg_noncompliant__cusum`, `health_smart__days`, `health_smart__has_data`

## health_battery

Source: data/daily/extra/battery_daily_detail. Summaries: 9 core. Share of input values missing: 0.421; examples without data: 6%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 14,900 / 101,888, W32 15,268 / 104,666, W33 16,361 / 108,596, W34 18,459 / 121,515, W35 21,680 / 137,203, W36 27,019 / 169,431, W37 31,278 / 207,339, W38 32,489 / 221,180, W39 32,767 / 222,451, W40 28,794 / 176,666, W41 32,620 / 186,286

Examples with data per week: W35 3,653/4,239, W36 3,352/3,787, W37 3,009/3,428, W38 3,203/3,522, W39 3,490/3,704, W40 16,842/17,538, W41 16,996/17,709, W42 16,989/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_battery__bat_health_pct__max | 0.425 | health_battery__bat_health_pct__max | 0.432 |
| 2 | health_battery__bat_health_pct__first | 0.429 | health_battery__bat_health_pct__last | 0.434 |
| 3 | health_battery__bat_health_pct__last | 0.429 | health_battery__bat_health_pct__mean | 0.436 |
| 4 | health_battery__bat_health_pct__mean | 0.431 | health_battery__bat_health_pct__first | 0.436 |
| 5 | health_battery__bat_health_pct__min | 0.434 | health_battery__bat_health_pct__min | 0.437 |

- counts_filled_on_covered_days: []

**Inputs (20):** `health_battery__bat_health_pct__mean`, `health_battery__bat_health_pct__min`, `health_battery__bat_health_pct__max`, `health_battery__bat_health_pct__std`, `health_battery__bat_health_pct__first`, `health_battery__bat_health_pct__last`, `health_battery__bat_health_pct__delta`, `health_battery__bat_health_pct__slope`, `health_battery__bat_health_pct__cusum`, `health_battery__bat_cycles__mean`, `health_battery__bat_cycles__min`, `health_battery__bat_cycles__max`, `health_battery__bat_cycles__std`, `health_battery__bat_cycles__first`, `health_battery__bat_cycles__last`, `health_battery__bat_cycles__delta`, `health_battery__bat_cycles__slope`, `health_battery__bat_cycles__cusum`, `health_battery__days`, `health_battery__has_data`

## health_driver_errors

Source: data/daily/extra/device_driver_errors_daily_detail. Summaries: 9 core. Share of input values missing: 0.057; examples without data: 6%. Coverage: stable.

PCs / PC-days per week (source): W31 28,865 / 199,412, W32 29,087 / 201,125, W33 29,357 / 203,073, W34 29,753 / 205,407, W35 30,215 / 207,832, W36 30,343 / 209,342, W37 31,311 / 212,276, W38 32,525 / 221,457, W39 32,814 / 226,837, W40 32,882 / 226,719, W41 32,645 / 225,881

Examples with data per week: W35 3,710/4,239, W36 3,357/3,787, W37 3,012/3,428, W38 3,209/3,522, W39 3,491/3,704, W40 16,853/17,538, W41 17,026/17,709, W42 16,991/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_driver_errors__drv_errors__max | 0.584 | health_driver_errors__drv_errors__max | 0.57 |
| 2 | health_driver_errors__drv_errors__mean | 0.58 | health_driver_errors__drv_errors__mean | 0.566 |
| 3 | health_driver_errors__drv_errors__std | 0.575 | health_driver_errors__drv_errors__std | 0.565 |
| 4 | health_driver_errors__drv_errors__first | 0.563 | health_driver_errors__drv_errors__first | 0.552 |
| 5 | health_driver_errors__drv_errors__cusum | 0.557 | health_driver_errors__drv_errors__cusum | 0.55 |

- counts_filled_on_covered_days: ['drv_errors']

**Inputs (11):** `health_driver_errors__drv_errors__mean`, `health_driver_errors__drv_errors__min`, `health_driver_errors__drv_errors__max`, `health_driver_errors__drv_errors__std`, `health_driver_errors__drv_errors__first`, `health_driver_errors__drv_errors__last`, `health_driver_errors__drv_errors__delta`, `health_driver_errors__drv_errors__slope`, `health_driver_errors__drv_errors__cusum`, `health_driver_errors__days`, `health_driver_errors__has_data`

## health_app_perf

Source: data/daily/extra/application_performance_daily_summary. Summaries: 9 core. Share of input values missing: 0.073; examples without data: 6%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 14,900 / 102,622, W32 15,268 / 105,178, W33 16,361 / 112,822, W34 18,459 / 127,081, W35 21,679 / 148,617, W36 27,019 / 186,318, W37 31,278 / 212,070, W38 32,490 / 221,216, W39 32,768 / 226,547, W40 28,794 / 198,628, W41 32,620 / 225,833

Examples with data per week: W35 3,664/4,239, W36 3,353/3,787, W37 3,010/3,428, W38 3,203/3,522, W39 3,490/3,704, W40 16,842/17,538, W41 17,010/17,709, W42 16,990/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_app_perf__app_max_mem__max | 0.587 | health_app_perf__app_max_mem__max | 0.595 |
| 2 | health_app_perf__app_max_mem__mean | 0.584 | health_app_perf__app_max_mem__mean | 0.593 |
| 3 | health_app_perf__app_max_mem__std | 0.577 | health_app_perf__app_max_mem__std | 0.582 |
| 4 | health_app_perf__app_max_mem__first | 0.576 | health_app_perf__app_max_mem__last | 0.582 |
| 5 | health_app_perf__app_max_mem__last | 0.574 | health_app_perf__app_max_mem__first | 0.581 |

- counts_filled_on_covered_days: ['app_crashing_apps']

**Inputs (20):** `health_app_perf__app_crashing_apps__mean`, `health_app_perf__app_crashing_apps__min`, `health_app_perf__app_crashing_apps__max`, `health_app_perf__app_crashing_apps__std`, `health_app_perf__app_crashing_apps__first`, `health_app_perf__app_crashing_apps__last`, `health_app_perf__app_crashing_apps__delta`, `health_app_perf__app_crashing_apps__slope`, `health_app_perf__app_crashing_apps__cusum`, `health_app_perf__app_max_mem__mean`, `health_app_perf__app_max_mem__min`, `health_app_perf__app_max_mem__max`, `health_app_perf__app_max_mem__std`, `health_app_perf__app_max_mem__first`, `health_app_perf__app_max_mem__last`, `health_app_perf__app_max_mem__delta`, `health_app_perf__app_max_mem__slope`, `health_app_perf__app_max_mem__cusum`, `health_app_perf__days`, `health_app_perf__has_data`

## health_top_process

Source: data/daily/extra/top_process_metric_daily_detail. Summaries: 9 core. Share of input values missing: 0.083; examples without data: 6%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 14,901 / 101,896, W32 15,268 / 104,670, W33 16,362 / 108,608, W34 18,458 / 121,507, W35 21,681 / 137,211, W36 27,019 / 169,441, W37 31,279 / 207,342, W38 32,491 / 221,188, W39 32,769 / 222,445, W40 28,794 / 176,671, W41 32,621 / 186,288

Examples with data per week: W35 3,652/4,239, W36 3,353/3,787, W37 3,009/3,428, W38 3,203/3,522, W39 3,490/3,704, W40 16,841/17,538, W41 16,996/17,709, W42 16,990/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_top_process__proc_max_kernel__last | 0.563 | health_top_process__proc_max_kernel__mean | 0.57 |
| 2 | health_top_process__proc_max_kernel__mean | 0.562 | health_top_process__proc_max_kernel__last | 0.568 |
| 3 | health_top_process__proc_max_kernel__first | 0.558 | health_top_process__proc_max_kernel__first | 0.565 |
| 4 | health_top_process__proc_max_kernel__std | 0.557 | health_top_process__proc_max_kernel__std | 0.563 |
| 5 | health_top_process__proc_max_kernel__max | 0.554 | health_top_process__proc_max_kernel__max | 0.559 |

- counts_filled_on_covered_days: []

**Inputs (11):** `health_top_process__proc_max_kernel__mean`, `health_top_process__proc_max_kernel__min`, `health_top_process__proc_max_kernel__max`, `health_top_process__proc_max_kernel__std`, `health_top_process__proc_max_kernel__first`, `health_top_process__proc_max_kernel__last`, `health_top_process__proc_max_kernel__delta`, `health_top_process__proc_max_kernel__slope`, `health_top_process__proc_max_kernel__cusum`, `health_top_process__days`, `health_top_process__has_data`

## health_wifi

Source: data/daily/extra/wireless_network_daily_detail. Summaries: 9 core. Share of input values missing: 0.968; examples without data: 29%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 11,801 / 80,844, W32 12,063 / 82,754, W33 12,765 / 85,359, W34 14,195 / 94,119, W35 16,545 / 104,320, W36 21,119 / 131,276, W37 24,597 / 163,089, W38 25,419 / 173,549, W39 25,595 / 173,802, W40 22,481 / 137,620, W41 25,374 / 144,743

Examples with data per week: W35 2,701/4,239, W36 2,394/3,787, W37 2,208/3,428, W38 2,348/3,522, W39 2,384/3,704, W40 13,134/17,538, W41 13,342/17,709, W42 12,501/17,839, W43 5,494/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | health_wifi__wifi_signal__std | 0.627 | health_wifi__wifi_signal__std | 0.626 |
| 2 | health_wifi__wifi_signal__max | 0.594 | health_wifi__wifi_signal__cusum | 0.588 |
| 3 | health_wifi__wifi_signal__cusum | 0.583 | health_wifi__wifi_signal__min | 0.413 |
| 4 | health_wifi__wifi_signal__min | 0.421 | health_wifi__wifi_signal__max | 0.585 |
| 5 | health_wifi__wifi_signal__last | 0.473 | health_wifi__wifi_signal__last | 0.473 |

- counts_filled_on_covered_days: []

**Inputs (11):** `health_wifi__wifi_signal__mean`, `health_wifi__wifi_signal__min`, `health_wifi__wifi_signal__max`, `health_wifi__wifi_signal__std`, `health_wifi__wifi_signal__first`, `health_wifi__wifi_signal__last`, `health_wifi__wifi_signal__delta`, `health_wifi__wifi_signal__slope`, `health_wifi__wifi_signal__cusum`, `health_wifi__days`, `health_wifi__has_data`

## network_adapter

Source: data/daily/extra/network_adapter_daily_detail. Summaries: 9 core. Share of input values missing: 0.138; examples without data: 6%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 14,901 / 101,892, W32 15,268 / 104,666, W33 16,361 / 108,595, W34 18,459 / 121,517, W35 21,680 / 137,198, W36 27,019 / 169,433, W37 31,278 / 207,343, W38 32,489 / 221,191, W39 32,768 / 222,449, W40 28,794 / 176,667, W41 32,620 / 186,286

Examples with data per week: W35 3,653/4,239, W36 3,353/3,787, W37 3,009/3,428, W38 3,203/3,522, W39 3,490/3,704, W40 16,842/17,538, W41 16,996/17,709, W42 16,989/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | network_adapter__net_adapters__max | 0.645 | network_adapter__net_adapters__max | 0.633 |
| 2 | network_adapter__net_adapters__mean | 0.642 | network_adapter__net_adapters__mean | 0.63 |
| 3 | network_adapter__net_adapters__last | 0.632 | network_adapter__net_adapters__last | 0.623 |
| 4 | network_adapter__net_adapters__first | 0.629 | network_adapter__net_adapters__first | 0.617 |
| 5 | network_adapter__net_adapters__std | 0.596 | network_adapter__net_adapter_change__mean | 0.594 |

**Inputs (56):** `network_adapter__net_adapters__mean`, `network_adapter__net_adapters__min`, `network_adapter__net_adapters__max`, `network_adapter__net_adapters__std`, `network_adapter__net_adapters__first`, `network_adapter__net_adapters__last`, `network_adapter__net_adapters__delta`, `network_adapter__net_adapters__slope`, `network_adapter__net_adapters__cusum`, `network_adapter__net_max_speed__mean`, `network_adapter__net_max_speed__min`, `network_adapter__net_max_speed__max`, `network_adapter__net_max_speed__std`, `network_adapter__net_max_speed__first`, `network_adapter__net_max_speed__last`, `network_adapter__net_max_speed__delta`, `network_adapter__net_max_speed__slope`, `network_adapter__net_max_speed__cusum`, `network_adapter__net_min_speed__mean`, `network_adapter__net_min_speed__min`, `network_adapter__net_min_speed__max`, `network_adapter__net_min_speed__std`, `network_adapter__net_min_speed__first`, `network_adapter__net_min_speed__last`, `network_adapter__net_min_speed__delta`, `network_adapter__net_min_speed__slope`, `network_adapter__net_min_speed__cusum`, `network_adapter__net_wired_present__mean`, `network_adapter__net_wired_present__min`, `network_adapter__net_wired_present__max`, `network_adapter__net_wired_present__std`, `network_adapter__net_wired_present__first`, `network_adapter__net_wired_present__last`, `network_adapter__net_wired_present__delta`, `network_adapter__net_wired_present__slope`, `network_adapter__net_wired_present__cusum`, `network_adapter__net_adapter_change__mean`, `network_adapter__net_adapter_change__min`, `network_adapter__net_adapter_change__max`, `network_adapter__net_adapter_change__std`, `network_adapter__net_adapter_change__first`, `network_adapter__net_adapter_change__last`, `network_adapter__net_adapter_change__delta`, `network_adapter__net_adapter_change__slope`, `network_adapter__net_adapter_change__cusum`, `network_adapter__net_speed_change__mean`, `network_adapter__net_speed_change__min`, `network_adapter__net_speed_change__max`, `network_adapter__net_speed_change__std`, `network_adapter__net_speed_change__first`, `network_adapter__net_speed_change__last`, `network_adapter__net_speed_change__delta`, `network_adapter__net_speed_change__slope`, `network_adapter__net_speed_change__cusum`, `network_adapter__days`, `network_adapter__has_data`

## network_dhcp

Source: data/daily/extra/dhcp_interface_daily_detail. Summaries: 9 core. Share of input values missing: 0.291; examples without data: 29%. Coverage: **unstable** - use only with the has-data flag.

PCs / PC-days per week (source): W31 11,801 / 80,840, W32 12,063 / 82,761, W33 12,765 / 85,360, W34 14,195 / 94,113, W35 16,545 / 104,318, W36 21,119 / 131,279, W37 24,597 / 163,088, W38 25,419 / 173,550, W39 25,595 / 173,802, W40 22,481 / 137,621, W41 25,374 / 144,743

Examples with data per week: W35 2,701/4,239, W36 2,393/3,787, W37 2,208/3,428, W38 2,348/3,522, W39 2,384/3,704, W40 13,134/17,538, W41 13,342/17,709, W42 12,501/17,839, W43 5,494/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | network_dhcp__dhcp_ips__min | 0.461 | network_dhcp__dhcp_ips__min | 0.463 |
| 2 | network_dhcp__dhcp_ips__last | 0.461 | network_dhcp__dhcp_ips__last | 0.463 |
| 3 | network_dhcp__dhcp_ips__mean | 0.463 | network_dhcp__dhcp_ips__mean | 0.465 |
| 4 | network_dhcp__dhcp_ips__max | 0.464 | network_dhcp__dhcp_ips__max | 0.466 |
| 5 | network_dhcp__dhcp_ips__first | 0.465 | network_dhcp__dhcp_ips__first | 0.467 |

**Inputs (38):** `network_dhcp__dhcp_ips__mean`, `network_dhcp__dhcp_ips__min`, `network_dhcp__dhcp_ips__max`, `network_dhcp__dhcp_ips__std`, `network_dhcp__dhcp_ips__first`, `network_dhcp__dhcp_ips__last`, `network_dhcp__dhcp_ips__delta`, `network_dhcp__dhcp_ips__slope`, `network_dhcp__dhcp_ips__cusum`, `network_dhcp__dhcp_failed_address__mean`, `network_dhcp__dhcp_failed_address__min`, `network_dhcp__dhcp_failed_address__max`, `network_dhcp__dhcp_failed_address__std`, `network_dhcp__dhcp_failed_address__first`, `network_dhcp__dhcp_failed_address__last`, `network_dhcp__dhcp_failed_address__delta`, `network_dhcp__dhcp_failed_address__slope`, `network_dhcp__dhcp_failed_address__cusum`, `network_dhcp__dhcp_interfaces__mean`, `network_dhcp__dhcp_interfaces__min`, `network_dhcp__dhcp_interfaces__max`, `network_dhcp__dhcp_interfaces__std`, `network_dhcp__dhcp_interfaces__first`, `network_dhcp__dhcp_interfaces__last`, `network_dhcp__dhcp_interfaces__delta`, `network_dhcp__dhcp_interfaces__slope`, `network_dhcp__dhcp_interfaces__cusum`, `network_dhcp__dhcp_ip_change__mean`, `network_dhcp__dhcp_ip_change__min`, `network_dhcp__dhcp_ip_change__max`, `network_dhcp__dhcp_ip_change__std`, `network_dhcp__dhcp_ip_change__first`, `network_dhcp__dhcp_ip_change__last`, `network_dhcp__dhcp_ip_change__delta`, `network_dhcp__dhcp_ip_change__slope`, `network_dhcp__dhcp_ip_change__cusum`, `network_dhcp__days`, `network_dhcp__has_data`

## eventlog

Source: data/daily/extra/system_events_daily_log + event_details_daily_log (event type = source:event ID / event category). Summaries: event counts. Share of input values missing: 0.057; examples without data: 6%. Coverage: stable.

PCs / PC-days per week (source): W31 28,865 / 199,412, W32 29,087 / 201,125, W33 29,357 / 203,073, W34 29,753 / 205,406, W35 30,215 / 207,832, W36 30,343 / 209,342, W37 31,311 / 212,276, W38 32,525 / 221,457, W39 32,814 / 226,837, W40 32,882 / 226,719, W41 32,645 / 225,881

Examples with data per week: W35 3,710/4,239, W36 3,357/3,787, W37 3,012/3,428, W38 3,209/3,522, W39 3,491/3,704, W40 16,853/17,538, W41 17,026/17,709, W42 16,991/17,839, W43 7,479/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | eventlog__tpl_ed_app_crash__days_with | 0.607 | eventlog__tpl_ed_app_crash__days_with | 0.604 |
| 2 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__total | 0.606 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__total | 0.595 |
| 3 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__days_with | 0.605 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__days_with | 0.594 |
| 4 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__max_day | 0.602 | eventlog__tpl_ed_app_crash__total | 0.591 |
| 5 | eventlog__tpl_ed_app_crash__total | 0.595 | eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__max_day | 0.591 |

- templates_kept: 16
- templates_dropped_not_every_week: 5368

**Inputs (66):** `eventlog__tpl_ed_app_crash__total`, `eventlog__tpl_ed_app_crash__days_with`, `eventlog__tpl_ed_app_crash__max_day`, `eventlog__tpl_ed_app_crash__last7`, `eventlog__tpl_ed_boot_time__total`, `eventlog__tpl_ed_boot_time__days_with`, `eventlog__tpl_ed_boot_time__max_day`, `eventlog__tpl_ed_boot_time__last7`, `eventlog__tpl_ed_cpu__total`, `eventlog__tpl_ed_cpu__days_with`, `eventlog__tpl_ed_cpu__max_day`, `eventlog__tpl_ed_cpu__last7`, `eventlog__tpl_ed_disk_capacity__total`, `eventlog__tpl_ed_disk_capacity__days_with`, `eventlog__tpl_ed_disk_capacity__max_day`, `eventlog__tpl_ed_disk_capacity__last7`, `eventlog__tpl_ed_logon_time__total`, `eventlog__tpl_ed_logon_time__days_with`, `eventlog__tpl_ed_logon_time__max_day`, `eventlog__tpl_ed_logon_time__last7`, `eventlog__tpl_ed_memory__total`, `eventlog__tpl_ed_memory__days_with`, `eventlog__tpl_ed_memory__max_day`, `eventlog__tpl_ed_memory__last7`, `eventlog__tpl_ed_network_outage__total`, `eventlog__tpl_ed_network_outage__days_with`, `eventlog__tpl_ed_network_outage__max_day`, `eventlog__tpl_ed_network_outage__last7`, `eventlog__tpl_ed_performance_error_performance_error_did_not_receive_respo__total`, `eventlog__tpl_ed_performance_error_performance_error_did_not_receive_respo__days_with`, `eventlog__tpl_ed_performance_error_performance_error_did_not_receive_respo__max_day`, `eventlog__tpl_ed_performance_error_performance_error_did_not_receive_respo__last7`, `eventlog__tpl_ed_process_network_latency__total`, `eventlog__tpl_ed_process_network_latency__days_with`, `eventlog__tpl_ed_process_network_latency__max_day`, `eventlog__tpl_ed_process_network_latency__last7`, `eventlog__tpl_ed_wifi_signal__total`, `eventlog__tpl_ed_wifi_signal__days_with`, `eventlog__tpl_ed_wifi_signal__max_day`, `eventlog__tpl_ed_wifi_signal__last7`, `eventlog__tpl_sys_microsoft_windows_kernel_pnp_219__total`, `eventlog__tpl_sys_microsoft_windows_kernel_pnp_219__days_with`, `eventlog__tpl_sys_microsoft_windows_kernel_pnp_219__max_day`, `eventlog__tpl_sys_microsoft_windows_kernel_pnp_219__last7`, `eventlog__tpl_sys_microsoft_windows_kernel_power_41__total`, `eventlog__tpl_sys_microsoft_windows_kernel_power_41__days_with`, `eventlog__tpl_sys_microsoft_windows_kernel_power_41__max_day`, `eventlog__tpl_sys_microsoft_windows_kernel_power_41__last7`, `eventlog__tpl_sys_microsoft_windows_kernel_processor_power_37__total`, `eventlog__tpl_sys_microsoft_windows_kernel_processor_power_37__days_with`, `eventlog__tpl_sys_microsoft_windows_kernel_processor_power_37__max_day`, `eventlog__tpl_sys_microsoft_windows_kernel_processor_power_37__last7`, `eventlog__tpl_sys_microsoft_windows_stordiag_507__total`, `eventlog__tpl_sys_microsoft_windows_stordiag_507__days_with`, `eventlog__tpl_sys_microsoft_windows_stordiag_507__max_day`, `eventlog__tpl_sys_microsoft_windows_stordiag_507__last7`, `eventlog__tpl_sys_microsoft_windows_whea_logger_17__total`, `eventlog__tpl_sys_microsoft_windows_whea_logger_17__days_with`, `eventlog__tpl_sys_microsoft_windows_whea_logger_17__max_day`, `eventlog__tpl_sys_microsoft_windows_whea_logger_17__last7`, `eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__total`, `eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__days_with`, `eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__max_day`, `eventlog__tpl_sys_microsoft_windows_windowsupdateclient_20__last7`, `eventlog__days`, `eventlog__has_data`

## versions

Source: data/daily/extra/device_drivers_daily_detail, installed_application_daily_detail, device_daily_detail. Summaries: counts of new versions / distinct builds in the last 7, 14, 30 days. Share of input values missing: 0.189; examples without data: 6%. Coverage: stable.

Examples with data per week: W35 3,713/4,239, W36 3,361/3,787, W37 3,014/3,428, W38 3,216/3,522, W39 3,500/3,704, W40 16,887/17,538, W41 17,055/17,709, W42 17,027/17,839, W43 7,503/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | versions__app_new14 | 0.581 | versions__app_new14 | 0.587 |
| 2 | versions__app_new7 | 0.571 | versions__app_new7 | 0.578 |
| 3 | versions__os30_change | 0.563 | versions__drv_new14 | 0.562 |
| 4 | versions__drv_new14 | 0.558 | versions__os30_change | 0.557 |
| 5 | versions__os14_change | 0.555 | versions__drv_new7 | 0.553 |

**Inputs (16):** `versions__drv_new7`, `versions__drv_new14`, `versions__drv_new30`, `versions__drv_has_data`, `versions__app_new7`, `versions__app_new14`, `versions__app_new30`, `versions__app_has_data`, `versions__os7_change`, `versions__os14_change`, `versions__os30_change`, `versions__bios7_change`, `versions__bios14_change`, `versions__bios30_change`, `versions__days`, `versions__has_data`

## static

Source: data/daily/extra/device_daily_detail, device_drivers_daily_detail. Summaries: value as of the window end. Share of input values missing: 0.528; examples without data: 6%. Coverage: stable.

Examples with data per week: W35 3,713/4,239, W36 3,361/3,787, W37 3,014/3,428, W38 3,216/3,522, W39 3,500/3,704, W40 16,887/17,538, W41 17,055/17,709, W42 17,027/17,839, W43 7,503/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | static__os_build | 0.565 | static__os_build | 0.552 |
| 2 | static__bios_age_days | 0.459 | static__bios_age_days | 0.455 |
| 3 | static__disk_total_gb | 0.459 | static__disk_total_gb | 0.475 |
| 4 | static__os_release | 0.522 | static__os_release | 0.524 |
| 5 | - |  | - |  |

- bios_versions_with_known_release_date: 531

**Inputs (9):** `static__bios_age_days`, `static__os_release`, `static__os_build`, `static__disk_total_gb`, `static__driver_median_age_days`, `static__driver_max_age_days`, `static__driver_old_share`, `static__days`, `static__has_data`

## profile

Source: data/daily/pcs.parquet, device_daily_detail (profile history), examples. Summaries: -. Share of input values missing: 0.018; examples without data: 0%. Coverage: stable.

Examples with data per week: W35 4,239/4,239, W36 3,787/3,787, W37 3,428/3,428, W38 3,522/3,522, W39 3,704/3,704, W40 17,538/17,538, W41 17,709/17,709, W42 17,839/17,839, W43 7,913/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | profile__model_dh_rate_v4 | 0.654 | profile__model_dh_rate_v4 | 0.642 |
| 2 | profile__model_dh_rate_v5 | 0.652 | profile__model_dh_rate_v5 | 0.639 |
| 3 | profile__chassis | 0.565 | profile__chassis | 0.565 |
| 4 | profile__os | 0.452 | profile__os | 0.463 |
| 5 | profile__manufacturer | 0.513 | profile__manufacturer | 0.521 |

- model_rate: smoothed (m = 20) share of device-health training examples of the PC model in the weeks before the example's week

**Inputs (8):** `profile__model`, `profile__manufacturer`, `profile__chassis`, `profile__os`, `profile__model_dh_rate_v5`, `profile__model_dh_rate_v4`, `profile__days`, `profile__has_data`

## personal

Source: device_daily_detail (users: September pull only), pcs.parquet (hostname), dhcp_interface_daily_detail (IP), data/tickets (callers). Summaries: derived counts and codes; no names, addresses or user IDs are stored. Share of input values missing: 0.231; examples without data: 16%. Coverage: stable.

Examples with data per week: W35 2,892/4,239, W36 3,267/3,787, W37 2,876/3,428, W38 3,032/3,522, W39 3,191/3,704, W40 15,160/17,538, W41 15,190/17,709, W42 14,671/17,839, W43 6,298/7,913

Top 5 inputs (training weeks, examples with data):

| rank | v5 labels | AUC | v4 labels | AUC |
|---:|---|---:|---|---:|
| 1 | personal__earlier_callers | 0.55 | personal__pcs_same_ip24 | 0.55 |
| 2 | personal__earlier_caller_tickets | 0.55 | personal__earlier_callers | 0.548 |
| 3 | personal__pcs_same_ip24 | 0.547 | personal__earlier_caller_tickets | 0.548 |
| 4 | personal__host_prefix | 0.518 | personal__host_prefix | 0.532 |
| 5 | personal__users_30d | 0.485 | personal__host_pattern | 0.476 |

**Inputs (13):** `personal__users_30d`, `personal__shared_pc`, `personal__users_has_data`, `personal__host_prefix`, `personal__host_pattern`, `personal__ip16_site`, `personal__ip24_site`, `personal__pcs_same_ip24`, `personal__ip_has_data`, `personal__earlier_callers`, `personal__earlier_caller_tickets`, `personal__days`, `personal__has_data`

## Core inputs (unchanged)

**135 telemetry inputs** (15 daily readings x 9 summaries): `perf_score_mean`, `perf_score_min`, `perf_score_max`, `perf_score_std`, `perf_score_first`, `perf_score_last`, `perf_score_delta`, `perf_score_slope`, `perf_score_cusum`, `cpu_util_mean`, `cpu_util_min`, `cpu_util_max`, `cpu_util_std`, `cpu_util_first`, `cpu_util_last`, `cpu_util_delta`, `cpu_util_slope`, `cpu_util_cusum`, `cpu_kernel_mean`, `cpu_kernel_min`, `cpu_kernel_max`, `cpu_kernel_std`, `cpu_kernel_first`, `cpu_kernel_last`, `cpu_kernel_delta`, `cpu_kernel_slope`, `cpu_kernel_cusum`, `cpu_queue_mean`, `cpu_queue_min`, `cpu_queue_max`, `cpu_queue_std`, `cpu_queue_first`, `cpu_queue_last`, `cpu_queue_delta`, `cpu_queue_slope`, `cpu_queue_cusum`, `mem_util_mean`, `mem_util_min`, `mem_util_max`, `mem_util_std`, `mem_util_first`, `mem_util_last`, `mem_util_delta`, `mem_util_slope`, `mem_util_cusum`, `mem_pressure_mean`, `mem_pressure_min`, `mem_pressure_max`, `mem_pressure_std`, `mem_pressure_first`, `mem_pressure_last`, `mem_pressure_delta`, `mem_pressure_slope`, `mem_pressure_cusum`, `disk_pct_mean`, `disk_pct_min`, `disk_pct_max`, `disk_pct_std`, `disk_pct_first`, `disk_pct_last`, `disk_pct_delta`, `disk_pct_slope`, `disk_pct_cusum`, `disk_free_mean`, `disk_free_min`, `disk_free_max`, `disk_free_std`, `disk_free_first`, `disk_free_last`, `disk_free_delta`, `disk_free_slope`, `disk_free_cusum`, `uptime_mean`, `uptime_min`, `uptime_max`, `uptime_std`, `uptime_first`, `uptime_last`, `uptime_delta`, `uptime_slope`, `uptime_cusum`, `event_total_mean`, `event_total_min`, `event_total_max`, `event_total_std`, `event_total_first`, `event_total_last`, `event_total_delta`, `event_total_slope`, `event_total_cusum`, `event_netlat_mean`, `event_netlat_min`, `event_netlat_max`, `event_netlat_std`, `event_netlat_first`, `event_netlat_last`, `event_netlat_delta`, `event_netlat_slope`, `event_netlat_cusum`, `event_appcrash_mean`, `event_appcrash_min`, `event_appcrash_max`, `event_appcrash_std`, `event_appcrash_first`, `event_appcrash_last`, `event_appcrash_delta`, `event_appcrash_slope`, `event_appcrash_cusum`, `event_mem_mean`, `event_mem_min`, `event_mem_max`, `event_mem_std`, `event_mem_first`, `event_mem_last`, `event_mem_delta`, `event_mem_slope`, `event_mem_cusum`, `event_netoutage_mean`, `event_netoutage_min`, `event_netoutage_max`, `event_netoutage_std`, `event_netoutage_first`, `event_netoutage_last`, `event_netoutage_delta`, `event_netoutage_slope`, `event_netoutage_cusum`, `crash_count_mean`, `crash_count_min`, `crash_count_max`, `crash_count_std`, `crash_count_first`, `crash_count_last`, `crash_count_delta`, `crash_count_slope`, `crash_count_cusum`

**Profile codes** (v5_dataset): `profile_model`, `profile_manufacturer`, `profile_chassis`, `profile_os`

## Core inputs: missing readings and pull differences (v5.3, 23 Oct)

- **A reading missing for the whole window counts as missing, never as risk.** Median imputation put every PC with no readings of a kind (e.g. no CPU-table rows: ~3% of examples) on one value the trees could isolate, so the gap itself scored (14 of v5.1's 54 alerts of 21 Oct listed missing CPU readings as a reason). v5.3 wraps the model in `models.estimators.MissingAsMissing` (settings key `predictor.missing: donor`): in training, a missing reading's 9 summaries are copied from a random training example that has the reading; in scoring, the risk is the mean over 5 such fills (the expected risk given the readings the PC has). Out of sample on synthetic data, PCs missing a reading scored 0.618 vs 0.189 under median imputation and 0.231 vs 0.230 with the fill.
- **Collection differences between the store pulls:** `cpu_queue` has no values in W31-W32 in any pull, and from W33 the share of examples with no `cpu_queue` in the window is 0.41 (option_a), 0.40 (option_a_topup), 0.33 (sep_incident_pull), 0.16 (sep_controls); `mem_pressure` 0.62 / 0.63 / 0.71 / 0.88. The other 13 readings are missing for 0-3.5% of examples in every pull. The fill removes the missing-share signal; leaving the two readings out was tried and lowered the clean fold mean (0.6495 vs 0.6566), so they stay.
- **Real differences between the PC populations** (not fixable by input rules): free disk (median 320 GB option_a vs 158 GB sep_controls), disk used, network-outage and latency event days, crash counts per crash day. Crash days are the same share in every pull (0.23-0.25), so the crash table was delivered alike. Pull check (`reports/v5.3/pull_check.json`): mean pairwise ROC-AUC 0.757 as built, 0.753 with the fill.

## Checks and notes

- **Core readings across the two pulls:** 552,844 core PC-days are in both the September and the October pull; 2,008 (0.36%) have a different reading, and the store uses the October value everywhere, so no week mixes the two pulls' meanings. Weekly medians of all 15 readings on a fixed panel of 27,049 PCs show no step at the W37 -> W38 switch (flagged: none). `cpu_queue` is missing for most PCs in W31-W32 (median not defined), which falls inside the windows of W35 examples.
- **v5 rebuild (23 Oct):** every group covers W35-W43 (training, locked test, live check). Performance categories are left out of the model (the source reaches full coverage only from W39). System events and driver errors log only on days with events: a day with core telemetry but no event row counts as 0. Wi-Fi, DHCP and disk hygiene exist for about 12k of 15.3k PCs in every week: use them with their has-data flag. Columns present only in the backfill (MAC address, DHCP server, the device table's IP) are not used.
- **Event logs (group 3):** the September pull holds every level and channel (Information, Kernel-PnP Device Management), the October pull only System Critical / Error / Warning and Storage-ClassPnP Error. v5 counts event types (source + event ID, the S1 template families, plus the event_details categories) from the store, in the levels and channels present in every week, keeping only types seen in every week W31-W43; the S1 templates of artifacts/log_events.parquet end on 9 Oct and are not used for v5.
- **Network adapter events:** the System event feed is curated (~21 event types); it holds no network-adapter or DHCP-client events, so group 2 uses the adapter and DHCP tables only (adapter / speed changes, distinct addresses and servers, self-assigned 169.254 addresses as failed DHCP requests).
- **September-only columns:** BIOS release date, logged-in user and the device's own IP exist only in the September pull (W31-W37, ~12k PCs). BIOS age uses a BIOS-version -> release-date lookup learnt from those rows and applied to every week; the site uses the DHCP address (every week); distinct users stay September-only (unstable).
- **Installed apps:** the 3 unique September installed-app files are already merged into `data/daily/extra/installed_application_daily_detail` (build_data_store keeps their unique rows), so each PC's history has no gap up to 9 Oct; installed apps for 8-21 Oct arrive in Prompt 5e-2 and Prompt 8 builds the new weeks.
- **Model ticket rate (group 6):** for an example in week w, the smoothed device-health share of its PC model among the training examples of the weeks before w - the training weeks of the fold that validates w; missing for W35; the locked and fresh tests use W35-W39. It never sees the week it is scored on.
- **Personal columns:** only derived counts and codes are stored (no names, user IDs or addresses).
- **Why most groups are unstable:** the extra Orion tables cover a fixed set of ~14k PCs in every week (the October pull; restricting to it changes nothing), but examples of W35-W37 are 86% covered and those of W38-W39 only 34-38%: the covered set matches the PCs in the examples up to W37, so PCs first ticketed later mostly lack these tables. Coverage also differs by label (battery table, training: 60% of device-health examples, 56% of other-ticket negatives, 75% of clean negatives). Use these groups only with their has-data flag and compare models only on covered PCs and weeks; Prompt 8's new pull may change this.
- **Ticket links from PC names in the text (not applied):** 100 of 847,129 unlinked tickets name exactly one usable PC in their title or description (+0% on today's 24,045 links); per week W35 6, W36 13, W37 10, W38 15, W39 23, W40 11, W41 15, W42 4, W43 3. Precision on 50 random already-linked tickets that name one PC: 50/50 named the linked PC (99.5% over all 10,950); unlinked tickets may differ (no ground truth for them).
