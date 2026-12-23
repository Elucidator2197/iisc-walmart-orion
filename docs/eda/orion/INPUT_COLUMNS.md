# Input columns of the Orion tables (read-only list from existing outputs)

Sources: docs/eda/orion/ (2_column_stats.csv, 2_column_weekly_empty_zero_median_p95.csv, 2_duplicate_columns.csv, 1_coverage_weekly.csv, 0a_*.csv, 0b_*.csv), docs/PLAN.md 2.1 and 2.7, configs/data.yaml, configs/frame.yaml, src/ew/cases/features.py, src/ew/freeze/model_b.py, data/_build/event_id_lookup.csv. Shares and first weeks are 1-in-20 PC sample numbers; no big table was scanned again.

## 1. What the current direct model reads
- **Telemetry store** (`data/store/fleet/telemetry/<week>.parquet`, read by `ew.cases.features.load_telemetry`): exactly the 15 readings below, for the days of each 43-day window (45 days back to 3 days before the reference day). Nothing else from Orion is an input of the served direct model.
- **Registry** (`data/store/fleet/pcs.parquet`): only for the four optional profile codes (model, manufacturer, chassis, operating system, hashed). They are a candidate setting (`profile_codes`); the reference setting is false and the smoke winner file also says false. No full-scale winner file exists under results/predictor.
- **Add-on groups** (performance categories, system-events and events tables, and others) are tested one at a time in the add-on contest; PLAN 2.7 says none is in the served model.

| # | Reading (telemetry column) | Meaning | Raw Orion table it was built from |
|---|---|---|---|
| 1 | perf_score | Orion's overall health score of the PC for the day (low = bad) | device_performance_daily_summary (performance_overall_score) |
| 2 | cpu_util | How busy the CPU is, % (average of the day) | device_performance_daily_summary (avg_cpu_utilization) |
| 3 | cpu_kernel | Share of CPU time spent in Windows and drivers, % | device_performance_daily_summary (avg_cpu_kernel_utilization) |
| 4 | cpu_queue | Average number of tasks waiting for the CPU | device_performance_daily_summary (avg_cpu_queue_length) |
| 5 | mem_util | RAM in use, % | device_performance_daily_summary (avg_memory_utilization) |
| 6 | mem_pressure | How short of RAM the PC is (Orion's memory-pressure average) | device_performance_daily_summary (memory_pressure_avg) |
| 7 | disk_pct | How full the disk is, % | device_daily_detail (disk_used_percent) |
| 8 | disk_free | Free disk space, GB (low = bad) | device_daily_detail (disk_free_space_gb) |
| 9 | uptime | Days since the last restart | device_daily_detail (device_uptime_days) |
| 10 | event_total | All Orion performance events counted that day | event_details_daily_log (event_category, event_match_count) |
| 11 | event_netlat | Network-latency performance events that day | event_details_daily_log (one category) |
| 12 | event_appcrash | App-crash performance events that day | event_details_daily_log (one category) |
| 13 | event_mem | Memory performance events that day | event_details_daily_log (one category) |
| 14 | event_netoutage | Network-outage performance events that day | event_details_daily_log (one category) |
| 15 | crash_count | Application crashes that day, all apps added up | application_crash_daily_log (process_name, crash_count) |

Note: the store column `pulls` shows telemetry rows of W31-W42 come from the fleet_uniform pull (built from device_performance_daily_summary, device_daily_detail, event_details_daily_log and application_crash_daily_log), see 0a_telemetry_rows_by_pull_and_week.csv.

## 2. The 9 summaries computed per reading over the window (15 x 9 = 135 inputs)

| Summary | Meaning |
|---|---|
| mean | average over the window |
| min | lowest day in the window |
| max | highest day in the window |
| std | how jumpy the reading is (standard deviation over the days) |
| first | value on the first day with a reading |
| last | value on the latest day with a reading |
| delta | last minus first |
| slope | straight-line trend per day (least squares) |
| cusum | how long and how far the reading kept moving the bad way against the PC's own median (down for disk_free and perf_score, up for the rest) |

Input name = reading + summary, e.g. `disk_pct_slope`. A reading missing for the whole window is filled by rule C6 (random training row that has it).

## 3 and 5. Every column of the four tables, with verdict
Verdict rules: DROP if constant, over 90% empty, a copy of another column, or without values in some week of W22-W41; DROP if the table was pulled for ticket-selected PCs (none of these four tables was: they come from fleet pulls, see 0b_manifest_by_table_and_pull.csv); otherwise KEEP. 'Without values in every week W22-W41' is read as: KEEP needs values in every one of those 20 weeks. Key, date and lineage columns are marked n/a. The verdict is applied to every column, including the 15 readings the model already uses.

### fleet/telemetry  (19 columns; KEEP 13, DROP 2, n/a 4)

| column | meaning | type | empty % | first week with values | in model | verdict | reason |
|---|---|---|---|---|---|---|---|
| pc_key | Salted PC identifier (join key) | string/date key | 0.0 | W37 (2025) | no | n/a | key, date or lineage column, not an input |
| host | PC short name (identifier, not an input) | string/date key | 0.0 | W37 (2025) | no | n/a | key, date or lineage column, not an input |
| date | Day of the reading | string/date key | 0.0 | W37 (2025) | no | n/a | key, date or lineage column, not an input |
| perf_score | Orion's overall health score of the PC for the day (low = bad) | FLOAT | 3.3 | W37 (2025) | yes: 9 summaries | KEEP |  |
| cpu_util | How busy the CPU is, % (average of the day) | FLOAT | 34.4 | W06 (2026) | yes: 9 summaries | KEEP |  |
| cpu_kernel | Share of CPU time spent in Windows and drivers, % | FLOAT | 34.4 | W06 (2026) | yes: 9 summaries | KEEP |  |
| cpu_queue | Average number of tasks waiting for the CPU | FLOAT | 83.5 | W33 (2026) | yes: 9 summaries | DROP | no values in 11 of 20 weeks W22-W41 (first missing W22) |
| mem_util | RAM in use, % | FLOAT | 34.6 | W06 (2026) | yes: 9 summaries | KEEP |  |
| mem_pressure | How short of RAM the PC is (Orion's memory-pressure average) | FLOAT | 94.7 | W16 (2026) | yes: 9 summaries | DROP | over 90% empty (95%) |
| disk_pct | How full the disk is, % | FLOAT | 0.1 | W37 (2025) | yes: 9 summaries | KEEP |  |
| disk_free | Free disk space, GB (low = bad) | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| uptime | Days since the last restart | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| event_total | All Orion performance events counted that day | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| event_netlat | Network-latency performance events that day | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| event_appcrash | App-crash performance events that day | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| event_mem | Memory performance events that day | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| event_netoutage | Network-outage performance events that day | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| crash_count | Application crashes that day, all apps added up | FLOAT | 0.0 | W37 (2025) | yes: 9 summaries | KEEP |  |
| pulls | Label of the data pull this row came from (data lineage, not a reading) | string/date key | 0.0 | W37 (2025) | no | n/a | key, date or lineage column, not an input |

### performance-category table (d3_perf_category)  (36 columns; KEEP 0, DROP 34, n/a 2)

| column | meaning | type | empty % | first week with values | in model | verdict | reason |
|---|---|---|---|---|---|---|---|
| pc_key | Salted PC identifier (join key) | string/date key | 0.0 | W05 (2026) | no | n/a | key, date or lineage column, not an input |
| date | Day | string/date key | 0.0 | W05 (2026) | no | n/a | key, date or lineage column, not an input |
| cat_boot_time_score | Boot time: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_boot_time_status | Boot time: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_boot_time_weight | Boot time: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_cpu_score | Cpu: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_cpu_status | Cpu: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_cpu_weight | Cpu: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | constant (one value); table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_app_crash_score | Application crashes: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_app_crash_status | Application crashes: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_app_crash_weight | Application crashes: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_capacity_score | Disk capacity: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_capacity_status | Disk capacity: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_capacity_weight | Disk capacity: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_app_crash_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_latency_score | Disk latency: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_latency_status | Disk latency: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_disk_latency_weight | Disk latency: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_disk_capacity_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_logon_time_score | Logon time: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_logon_time_status | Logon time: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_logon_time_weight | Logon time: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_boot_time_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_memory_score | Memory: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_memory_status | Memory: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_memory_weight | Memory: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_boot_time_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_network_outage_score | Network outages: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_network_outage_status | Network outages: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_network_outage_weight | Network outages: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_boot_time_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_wifi_signal_score | Wi-fi signal: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_wifi_signal_status | Wi-fi signal: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_wifi_signal_weight | Wi-fi signal: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_boot_time_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_system_crash_score | System crashes: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_system_crash_status | System crashes: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_system_crash_weight | System crashes: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_disk_capacity_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_process_network_latency_score | Process network latency: score of Orion's health category (0-100, low = bad) | DOUBLE | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_process_network_latency_status | Process network latency: status code of the category (0 to 3, higher = worse) | BIGINT | 3.7 | W05 (2026) | no | DROP | table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_process_network_latency_weight | Process network latency: weight of the category in Orion's overall score | DOUBLE | 3.7 | W05 (2026) | no | DROP | copy of cat_wifi_signal_weight; table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |
| cat_lookback_seconds | Look-back period in seconds that Orion used to score the categories | DOUBLE | 3.7 | W05 (2026) | no | DROP | constant (one value); table-level: Windows PCs have no rows 2 May to 20 Sep 2026 (the model's own add-on setting category_gap_where skips those days); only about 8% of registry PCs report in a week |

### system-events table (d3_system_events)  (48 columns; KEEP 35, DROP 11, n/a 2)

| column | meaning | type | empty % | first week with values | in model | verdict | reason |
|---|---|---|---|---|---|---|---|
| pc_key | Salted PC identifier (join key) | string/date key | 0.0 | W13 (2026) | no | n/a | key, date or lineage column, not an input |
| date | Day | string/date key | 0.0 | W13 (2026) | no | n/a | key, date or lineage column, not an input |
| all_critical | Entries at level critical per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| all_error | Entries at level error per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| all_warning | Entries at level warning per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| all_information | Entries at level information per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| all_verbose | Entries at level verbose per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| all_other_level | Entries at level other level per day (all logs) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| system_critical | Entries at level critical per day (system log) | BIGINT | 0.0 | W13 (2026) | no | DROP | copy of all_critical |
| system_error | Entries at level error per day (system log) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| system_warning | Entries at level warning per day (system log) | BIGINT | 0.0 | W13 (2026) | no | DROP | copy of all_warning |
| system_information | Entries at level information per day (system log) | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| system_verbose | Entries at level verbose per day (system log) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| storage_critical | Entries at level critical per day (storage log) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| storage_error | Entries at level error per day (storage log) | BIGINT | 0.0 | W13 (2026) | no | DROP | copy of all_error |
| storage_warning | Entries at level warning per day (storage log) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| storage_information | Entries at level information per day (storage log) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| storage_verbose | Entries at level verbose per day (storage log) | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |
| sys_rows | Number of event-log summary rows the PC had that day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| logs | Number of different Windows logs with entries that day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_507 | Windows event ID 507 (Microsoft-Windows-StorDiag, Error): Completing a failed non-ReadWrite SCSI SRB request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_1010 | Windows event ID 1010 (Microsoft-Windows-Kernel-PnP, Information): Device path has been surprise removed as it is reported as missing on the bus, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_19 | Windows event ID 19 (Microsoft-Windows-WHEA-Logger, Warning): A corrected hardware error has occurred. Reported by component: Processor Core Error Source: Corrected..., count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_17 | Windows event ID 17 (Microsoft-Windows-WHEA-Logger, Warning): A corrected hardware error has occurred. Component: PCI Express Downstream Switch Port Error Source: Advanced..., count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_20 | Windows event ID 20 (Microsoft-Windows-WindowsUpdateClient, Error): Installation Failure: Windows failed to install the following update with error #, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_219 | Windows event ID 219 (Microsoft-Windows-Kernel-PnP, Warning): The driver \Driver\WUDFRd failed to load, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_37 | Windows event ID 37 (Microsoft-Windows-Kernel-Processor-Power, Warning): The speed of processor # in group # is being limited by system firmware, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_500 | Windows event ID 500 (Microsoft-Windows-StorDiag, Error): Completing a failed upper level read request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_505 | Windows event ID 505 (Microsoft-Windows-StorDiag, Error): Completing a failed Read SCSI SRB request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_502 | Windows event ID 502 (Microsoft-Windows-StorDiag, Error): Completing a failed upper level paging read request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_7026 | Windows event ID 7026 (Service Control Manager, Information): The following boot-start or system-start driver(s) did not load, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_20003 | Windows event ID 20003 (Microsoft-Windows-UserPnp, Information): Driver Management has concluded the process to add Service vmwvwebcam for Device Instance ID path with the..., count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_0 | Windows event ID 0 (Sensor, Error): Log 'Microsoft-Windows-Kernel-PnP/Device Management' not found on this system, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_41 | Windows event ID 41 (Microsoft-Windows-Kernel-Power, Critical): The system has rebooted without cleanly shutting down first, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_504 | Windows event ID 504 (Microsoft-Windows-StorDiag, Error): Completing a failed IOCTL request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_503 | Windows event ID 503 (Microsoft-Windows-StorDiag, Error): Completing a failed upper level paging write request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_13 | Windows event ID 13 (ACPI, Error): The embedded controller (EC) did not respond within the specified timeout period, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_506 | Windows event ID 506 (Microsoft-Windows-StorDiag, Error): Completing a failed Write SCSI SRB request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_10111 | Windows event ID 10111 (Microsoft-Windows-DriverFrameworks-UserMode, Critical): The device Intel(R) Dynamic Tuning Technology Device Extension Component (location (unknown)) is offline due..., count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_501 | Windows event ID 501 (Microsoft-Windows-StorDiag, Error): Completing a failed upper level write request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_4101 | Windows event ID 4101 (Display, Warning): Display driver igfx stopped responding and has successfully recovered, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_510 | Windows event ID 510 (Microsoft-Windows-StorDiag, Error): Completing a failed Power request, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_10110 | Windows event ID 10110 (Microsoft-Windows-DriverFrameworks-UserMode, Critical): A problem has occurred with one or more user-mode drivers and the hosting process has been terminated, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_86 | Windows event ID 86 (nan, Error): no message text in the raw files, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_18 | Windows event ID 18 (nan, Error): no message text in the raw files, count per day | BIGINT | 0.0 | W13 (2026) | no | DROP | copy of evid_86 |
| evid_none | Event-log lines with no event ID, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_no_results | Placeholder lines meaning the log query returned nothing, count per day | BIGINT | 0.0 | W13 (2026) | no | KEEP |  |
| evid_other | All event IDs not listed as their own column, count per day | BIGINT | 0.0 | W13 (2026) | no | DROP | constant (one value) |

### events table (d3_events)  (16 columns; KEEP 14, DROP 0, n/a 2)

| column | meaning | type | empty % | first week with values | in model | verdict | reason |
|---|---|---|---|---|---|---|---|
| pc_key | Salted PC identifier (join key) | string/date key | 0.0 | W06 (2026) | no | n/a | key, date or lineage column, not an input |
| date | Day | string/date key | 0.0 | W06 (2026) | no | n/a | key, date or lineage column, not an input |
| ev_process_network_latency | Orion performance events of category 'process network latency' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_app_crash | Orion performance events of category 'app crash' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_memory | Orion performance events of category 'memory' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_wifi_signal | Orion performance events of category 'wifi signal' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_network_outage | Orion performance events of category 'network outage' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_cpu | Orion performance events of category 'cpu' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_disk_capacity | Orion performance events of category 'disk capacity' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_disk_latency | Orion performance events of category 'disk latency' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_boot_time | Orion performance events of category 'boot time' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_logon_time | Orion performance events of category 'logon time' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_system_crash | Orion performance events of category 'system crash' counted that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_no_results | Placeholder lines meaning the event query returned nothing | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_other_text | Events whose category text is not one of the 11 named categories | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |
| ev_rows | Number of event rows the PC had that day | BIGINT | 0.0 | W06 (2026) | no | KEEP |  |

## 4. Table of each named column

| column | table | plain meaning | empty % | first week | verdict | reason |
|---|---|---|---|---|---|---|
| last_reboot_days_ago | d3_device_extra__device_extra_daily | Days since the PC last rebooted (device profile) | 28.1 | 2026-W05 | KEEP |  |
| first_seen_days_ago | d3_device_extra__device_extra_daily | Days since the PC was first seen by Orion | 0.0 | 2026-W05 | KEEP |  |
| app_cpu_rows | d3_app_perf__app_perf_daily | Number of application CPU measurements that day | 0.0 | 2026-W05 | KEEP |  |
| app_mem_rows | d3_app_perf__app_perf_daily | Number of application memory measurements that day | 0.0 | 2026-W05 | KEEP |  |
| app_cisco_secure_client_cpu | d3_app_perf_by_app__app_perf_by_app_daily | CPU use of the Cisco Secure Client application that day | 70.0 | 2026-W14 | KEEP |  |
| man_cisco | d3_netadapter__netadapter_daily | Number of network adapters made by Cisco | 0.0 | 2026-W05 | KEEP |  |
| max_cpu_queue_length | d3_perf_extra__perf_extra_daily | Highest CPU queue length of the day | 76.1 | 2026-W33 | DROP | no values in 11 of 20 weeks W22-W41 (first missing W22) |
| max_cpu_utilization | d3_perf_extra__perf_extra_daily | Highest CPU utilisation of the day, % | 73.1 | 2026-W33 | DROP | no values in 11 of 20 weeks W22-W41 (first missing W22) |
| max_cpu_kernel_utilization | d3_perf_extra__perf_extra_daily | Highest kernel CPU utilisation of the day, % | 73.2 | 2026-W33 | DROP | no values in 11 of 20 weeks W22-W41 (first missing W22) |
| ev_process_network_latency | d3_events__events_daily | Orion process-network-latency events counted that day | 0.0 | 2026-W06 | KEEP |  |

Raw table of the same names: max_cpu_utilization, max_cpu_kernel_utilization and max_cpu_queue_length also exist in raw device_performance_daily_summary (from 25 Jul); the d3_perf_extra copies are 73-76% empty with first values in W33, so they fail the every-week rule (see the verdict).

## KEEP count per table
- events table (d3_events): KEEP 14 of 16
- fleet/telemetry: KEEP 13 of 19
- performance-category table (d3_perf_category): KEEP 0 of 36
- system-events table (d3_system_events): KEEP 35 of 48
