# Sentinel scan: "no reading" markers in every table (step 14, 29 Oct 2026)

Local data only; nothing was pulled, no VPN. Company data only: no PC names, serials, user names or ticket numbers appear here. `.secrets/` was not opened, listed or counted. No git command, no test, no gate and no `make audit` was run. One heavy process at a time; free disk never fell under 20 GB (34 GB at the start). Test weeks W37-W41 and live weeks W42-W43 were not read at all: only week files up to W36 and days up to 6 Sep 2026 were opened (the issue_b2 contest rule), and no label was read.

Full table: `docs/build_log/SENTINEL_SCAN.csv` (one line per table, column and check with a count above zero; `state` = before / after the fix). Code: `src/ew/data/sentinel_scan.py` (scan), `src/ew/data/sentinel_rebuild.py` (rebuild).

## 1. Answer in short

- **-99999 is the source's "no reading" marker, and it was read as +99999 in two feature tables of the session-1 back-fill** (`addon_tables/backfill_vpn1__battery_daily`: battery cycles; `backfill_vpn1_tables/device_performance_daily`: six performance columns). Raw files: 21,284,763 of 35,905,296 battery rows hold `-99999` as the cycle count and **none holds 99999**; the feature table holds 99999 in 20,759,177 rows (58.8%) after the PC-day merge. Every other table scanned is clean of -99999 / 99999.
- **Battery cycles = 99999 is 100% of Desktop, Mini PC (and Space Saving, Virtual) rows and 0.25% of Notebook rows**: it is a "no battery" flag. Battery health = 100 on the same rows is a second artefact of the same sign loss (100 x 99999 / 99999).
- Nothing else in the 30 tables / 378 numeric columns (and the 937 kept frame inputs) is a marker. The frequent-value rule (one value in over 1% of the rows, more than 10 x from the p99 of the others) fires only on the same 99999 values (and finds no other value).

## 2. Method

For every numeric column (DOUBLE, FLOAT, integer types; text columns are not numeric and were not scanned) of: core telemetry and the fleet D3 tables (`data/store/fleet`), `backfill_vpn1_tables`, `backfill_vpn2_tables`, `addon_tables`, `fix_extra`, and of the issue_b2 frame inputs (train + validation rows, gap 1, raw scaling; the kept columns only, the dropped ones were never stored): the number of rows equal to -99999, 99999, -9999, 9999, 999999, -1, 65535, 4294967295 (a FLOAT column stores 4294967296, so that marker is matched within 1), and for the three most frequent values of the column (`approx_top_k`, then exact counts) whether the value is held by more than 1% of the rows with a value and lies farther than 10 x max(|p99|, 1) from p99 of the other values (approximate quantile). Counts by chassis of the PC from the registry: Desktop, Notebook, Mini PC, other (every other chassis text, including Convertible, Space Saving, Virtual, Mac, and PCs without a registry row). Shares are of all rows of the table (the chassis shares of the rows of that chassis). Columns are scanned in chunks of 60.

Not opened: week files W37 and later, the August-October tail tables `backfill_vpn2_tables/device_performance_daily` and `device_daily` (W43-W44, locked), text columns (the presence, change and snapshot tables hold only text).

### Inventory of the tables scanned

| scope | table | week files | numeric columns | rows (W15-W36, to 6 Sep) |
|---|---|---|---|---|
| core telemetry | telemetry | 52 | 15 | 110,755,521 |
| fleet D3 tables | d3_app_perf__app_perf_daily | 32 | 11 | 73,012,454 |
| fleet D3 tables | d3_app_perf_by_app__app_perf_by_app_daily | 32 | 37 | 73,012,454 |
| fleet D3 tables | d3_device_extra__device_extra_daily | 32 | 15 | 73,012,036 |
| fleet D3 tables | d3_drivers__driver_class_daily | 32 | 4 | 14,480,668 |
| fleet D3 tables | d3_events__events_daily | 31 | 14 | 71,697,551 |
| fleet D3 tables | d3_gpu_disk__disk_latency_daily | 4 | 10 | 8,809,006 |
| fleet D3 tables | d3_gpu_disk__gpu_daily | 21 | 12 | 43,097,837 |
| fleet D3 tables | d3_netadapter__netadapter_daily | 32 | 20 | 73,020,114 |
| fleet D3 tables | d3_perf_category__perf_category_daily | 32 | 34 | 34,681,939 |
| fleet D3 tables | d3_perf_extra__perf_extra_daily | 32 | 10 | 73,020,949 |
| fleet D3 tables | d3_predictions__storage_predictions | 6 | 29 | 1,659,764 |
| fleet D3 tables | d3_remediation__remediation_actions | 6 | 10 | 1,152 |
| fleet D3 tables | d3_system_events__system_events_daily | 24 | 46 | 50,251,218 |
| fleet D3 tables | d3_targets__tanium_targets | 5 | 1 | 79,723 |
| fleet D3 tables | d3_users_all__device_user_all_weekly | 32 | 1 | 16,084,406 |
| backfill_vpn1_tables | device_performance_daily | 16 | 6 | 35,319,833 |
| backfill_vpn2_tables | crash_daily | 22 | 4 | 49,576,543 |
| backfill_vpn2_tables | dhcp_daily | 22 | 3 | 44,198,181 |
| backfill_vpn2_tables | driver_errors_daily | 22 | 10 | 44,198,838 |
| backfill_vpn2_tables | netadapter_daily | 6 | 5 | 14,258,844 |
| backfill_vpn2_tables | perf_event_daily | 22 | 12 | 49,239,628 |
| backfill_vpn2_tables | system_events_daily | 6 | 7 | 5,874,366 |
| backfill_vpn2_tables | top_process_metric_daily_detail | 22 | 16 | 49,580,110 |
| backfill_vpn2_tables | wireless_daily | 22 | 6 | 44,201,295 |
| addon_tables | backfill_vpn1__battery_daily | 16 | 2 | 35,316,753 |
| addon_tables | backfill_vpn1__hygiene_daily | 16 | 4 | 31,473,597 |
| addon_tables | orion_raw__battery_daily | 6 | 2 | 14,259,147 |
| addon_tables | orion_raw__hygiene_daily | 6 | 4 | 12,720,185 |
| fix_extra | fix_extra | 2 | 28 | 52,075 |

### Hits in the feature and store tables, before the fix (every table, every numeric column; a table or column not listed has none of the 8 markers and no frequent far value)

| table (scope) | column | value | count | share of rows | Desktop | Notebook | Mini PC | other | verdict |
|---|---|---|---|---|---|---|---|---|---|
| telemetry (core telemetry) | disk_free | 9999 | 2 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| telemetry (core telemetry) | crash_count | 9999 | 1 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_device_extra__device_extra_daily (fleet D3 tables) | last_reboot_days_ago | -1 | 9 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | not a marker: clock skew or tiny count |
| d3_device_extra__device_extra_daily (fleet D3 tables) | os_install_days_ago | -1 | 382 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | not a marker: clock skew or tiny count |
| d3_drivers__driver_class_daily (fleet D3 tables) | driver_age_days_min | -1 | 274 | 0.00% | 0.00% | 0.00% | 0.01% | 0.00% | not a marker: clock skew or tiny count |
| d3_drivers__driver_class_daily (fleet D3 tables) | driver_age_days_max | -1 | 269 | 0.00% | 0.00% | 0.00% | 0.01% | 0.00% | not a marker: clock skew or tiny count |
| d3_perf_extra__perf_extra_daily (fleet D3 tables) | memory_pressure_max | 9999 | 168 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_predictions__storage_predictions (fleet D3 tables) | disk_delta_7d | -1 | 124,067 | 7.47% | 8.39% | 7.75% | 6.05% | 6.50% | real (neighbours 0, -2, 1, -3 are as frequent) |
| d3_remediation__remediation_actions (fleet D3 tables) | load_lag_days | -1 | 7 | 0.61% | 0.00% | 0.00% | — | 1.02% | not a marker: clock skew or tiny count |
| d3_system_events__system_events_daily (fleet D3 tables) | all_error | 9999 | 153 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_system_events__system_events_daily (fleet D3 tables) | all_information | 9999 | 6 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_system_events__system_events_daily (fleet D3 tables) | storage_error | 9999 | 158 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_system_events__system_events_daily (fleet D3 tables) | sys_rows | 9999 | 192 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_system_events__system_events_daily (fleet D3 tables) | evid_507 | 9999 | 160 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| d3_system_events__system_events_daily (fleet D3 tables) | evid_1010 | 9999 | 14 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| device_performance_daily (backfill_vpn1_tables) | performance_overall_score | 99999 | 1,424,018 | 4.03% | 3.77% | 4.29% | 7.48% | 3.85% | MARKER: -99999 read without its sign |
| device_performance_daily (backfill_vpn1_tables) | avg_cpu_utilization | 99999 | 1,376,663 | 3.90% | 3.64% | 3.79% | 7.43% | 4.10% | MARKER: -99999 read without its sign |
| device_performance_daily (backfill_vpn1_tables) | avg_cpu_kernel_utilization | 99999 | 1,374,021 | 3.89% | 3.64% | 3.79% | 7.41% | 4.09% | MARKER: -99999 read without its sign |
| device_performance_daily (backfill_vpn1_tables) | avg_cpu_queue_length | 99999 | 35,319,833 | 100.00% | 100.00% | 100.00% | 100.00% | 100.00% | MARKER: -99999 read without its sign |
| device_performance_daily (backfill_vpn1_tables) | avg_memory_utilization | 99999 | 1,478,397 | 4.19% | 4.30% | 3.91% | 7.45% | 3.86% | MARKER: -99999 read without its sign |
| device_performance_daily (backfill_vpn1_tables) | memory_pressure_avg | 99999 | 31,728,554 | 89.83% | 100.00% | 100.00% | 100.00% | 55.63% | MARKER: -99999 read without its sign |
| crash_daily (backfill_vpn2_tables) | cr_total | 9999 | 1 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| system_events_daily (backfill_vpn2_tables) | se_events | 9999 | 30 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| system_events_daily (backfill_vpn2_tables) | se_error | 9999 | 30 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| system_events_daily (backfill_vpn2_tables) | se_storage | 9999 | 23 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | real count (a handful of rows) |
| backfill_vpn1__battery_daily (addon_tables) | bat_cycles | 99999 | 20,759,177 | 58.78% | 100.00% | 0.25% | 99.98% | 35.76% | MARKER: -99999 read without its sign |
| orion_raw__battery_daily (addon_tables) | bat_cycles | 65535 | 28 | 0.00% | 0.00% | 0.00% | 0.00% | 0.00% | possible invalid value (16-bit maximum), 28 rows: left as it is |

### The issue_b2 frame (train + validation rows, gap 1, raw scaling, 137,574 rows; inputs with a marker in at least 0.5% of the rows)

| input | value | rows | share | Desktop | Notebook | Mini PC | other | verdict |
|---|---|---|---|---|---|---|---|---|
| core__perf_score_delta | -1 | 4,479 | 3.26% | 2.98% | 3.30% | 6.31% | 3.65% | real (last minus first day is -1) |
| core__cpu_util_delta | -1 | 12,127 | 8.81% | 11.13% | 5.26% | 12.85% | 6.64% | real (last minus first day is -1) |
| core__cpu_kernel_delta | -1 | 14,884 | 10.82% | 12.04% | 8.54% | 16.32% | 10.03% | real (last minus first day is -1) |
| core__mem_util_delta | -1 | 7,152 | 5.20% | 5.18% | 5.18% | 5.02% | 5.49% | real (last minus first day is -1) |
| core__disk_pct_delta | -1 | 10,097 | 7.34% | 7.41% | 7.03% | 8.02% | 7.94% | real (last minus first day is -1) |
| core__disk_free_delta | -1 | 6,073 | 4.41% | 4.74% | 3.74% | 4.26% | 5.33% | real (last minus first day is -1) |
| core__uptime_delta | -1 | 8,533 | 6.20% | 7.46% | 4.28% | 8.00% | 5.16% | real (last minus first day is -1) |
| core__crash_count_delta | -1 | 12,685 | 9.22% | 7.26% | 12.46% | 7.86% | 8.98% | real (last minus first day is -1) |
| nw_battery__bat_cycles_mean | 99999 | 82,759 | 60.16% | 99.07% | 0.11% | 99.22% | 38.23% | MARKER: -99999 read without its sign |
| nw_battery__bat_cycles_max | 99999 | 83,982 | 61.04% | 99.07% | 2.31% | 99.24% | 39.89% | MARKER: -99999 read without its sign |
| nw_battery__bat_cycles_last | 99999 | 82,823 | 60.20% | 99.07% | 0.21% | 99.24% | 38.36% | MARKER: -99999 read without its sign |

The remaining hits are real values or isolated coincidences (counts of 1 to 400 rows in tens of millions): `-1` in the frame is the difference last minus first day or a slope; `9999` is a real count; `disk_delta_7d = -1` sits among 0, -2, 1, -3 of similar frequency. `bat_cycles = 65535` (28 of 14.3 M rows of the October copy) is the 16-bit maximum, a possible invalid value; it is **not confirmed** and was left as it is.

## 3. Where the sign was lost

The raw back-fill files hold plain JSON integers; the builders read every field as text and parse the text with a regular expression that takes the first run of digits, so `-99999` becomes 99999 (the rule had no sign). Checked on the raw day files of `data/raw/orion/backfill_vpn1` (35.9 M rows each):

| raw column | rows with -99999 | rows with 99999 | other negative texts |
|---|---|---|---|
| battery_cycle_count | 21,284,763 | 0 | 0 |
| capacity_remaining, designed_capacity_mwh | 21,284,739 | 0 | 0 |
| current_full_charge_capacity_mwh | 21,284,759 | 54 | 0 |
| performance_overall_score | 1,437,995 | 0 | 0 |
| avg_cpu_utilization / avg_cpu_kernel_utilization | 1,388,958 / 1,386,109 | 0 | 0 |
| avg_cpu_queue_length | 35,908,565 (all rows) | 0 | 0 |
| avg_memory_utilization | 1,492,279 | 0 | 0 |
| memory_pressure_avg | 32,270,426 | 0 | 0 |

Code paths (the same rule, copied in four places):

1. `ew.data.addon_tables.NUM` (SQL): the ELSE branch `regexp_extract(c, '(\\d+(?:\\.\\d+)?)')` has no sign. Used by `addon_tables.build_week` (battery_daily: cycles and health = 100 x full-charge / design; hygiene_daily) and by `ew.vpn.rebuild_orion.build_perf_summary` (device_performance_daily, session 1 and session-2 tail) and, wrapped, by `ew.vpn.rebuild_tables.numx` (which already mapped the text -99999 to missing since step 10g, so the job-E raw-copy tables are clean).
2. `ew.classifiers.fix_extra.NUM`: a copy of the same text.
3. `ew.data.build_store.register_value_macro` (`pv`, store telemetry and D3 tables): same regular expression; the store tables hold no marker, so it was latent.
4. `ew.vpn.wholefleet.pv_function` (BigQuery `pv`): fixed for the text -99999 in step 10h; the top-process table built before that fix still has the defect (see section 6).

## 4. The four suspected stand-ins

| input | verdict | evidence |
|---|---|---|
| battery health = 100 on Desktop and Mini PC rows | **placeholder** (artefact of the sign loss) | Health is 100 x full-charge capacity / design capacity. On Desktop rows both capacities were -99999 and were read as 99999: 100% of Desktop and 99.98% of Mini PC rows have health = 100, and in all of them the cycle count is the 99999 marker too (rows with health 100 and a real cycle count: 0.00% of Desktop, 0.00% of Mini PC). Notebooks: health = 100 in 8.66% of rows, 8.48% of them with a real cycle count: a real reading (6.3% of the rows with a real cycle count; median 86.2, p10 61.8). Real values above 100 exist (1.66 M rows, maximum 981): unknown cause, left as they are. |
| hygiene disk errors = 2 as the median | **real value** (a baseline, little information) | The raw JSON holds `totalDiskErrors: 2` with status Compliant on 418,182 of the 594,164 'Hard Disk Failures' checks of two sample days (70%; 0 on 105,150, 3 on 14,619, not collected on 38,895); 2 is 74.5-75.5% of the rows in every week W15-W36 (Desktop 81.5%, Notebook 69.1%, but Mini PC 4.2% with median 0), and 65% of the PCs with 20 or more days change value over time (only 16% sit constantly on 2). A stable fleet baseline, not a stand-in; `Not Collected` texts become missing. |
| performance events 2.5 | **band midpoint** (a real but censored count) | The source writes count bands ('1-4', '5-9', '10-14', ...); the rule maps a band to its midpoint, '1-4' -> 2.5 (and 'less than 5' -> 2.5; no 'less than' text occurs in the pulls checked: 33.1 M of 70.9 M job-E values are '1-4'). 2.5 is the share 39-99% of the non-empty values of the event columns (boot time 99.6%, log-on time 99.5%, system crash 98.4%). It means "1 to 4 events", not "no reading"; the exact count is unknown. |
| Wi-Fi rows = 1 on wired-only PCs | **placeholder** | In the local wireless copy 2,119,839 of 2,157,670 rows of a week are the text ':wired:' with an empty signal; only 36,790 rows name a network with a signal. `wl_rows` counts that ':wired:' row, so it is 1 on 99.2-99.5% of Desktop and Mini PC rows and on 95-96% of Notebook rows with no signal; DHCP shows Wi-Fi on only 38.8% of those PC-days. Not fixed here (not a numeric marker, not in the list of this step): proposed rule, count only rows whose name is not ':wired:', an error text or '[no results]'. |

## 5. Fix at the building code and rebuild

Rule now (the same in `addon_tables.NUM`, imported by `fix_extra`, and in the store macro `pv`): a leading minus is read (`-5` is -5, `-0.5` is -0.5), and **-99999 and 99999 in any text form ('-99999', '-99999.0', ' 99999.00') are missing**. Tested on 22 texts in both rules (equal): '-99999' missing, '99999' missing, '-5' -5, '1-4' 2.5, 'less than 5' 2.5, '10 - 20' 15, '65535' 65535, '12 GB' 12. Consequence: the 54 raw capacity rows that really hold 99999 mWh are now missing too (1 in 700,000 rows). The frame builder has a second lock: `ew.frame_v3.features.num()` turns the two values into NULL when a table is read.

Rebuilt from the same raw files (old tables moved to `_archive/sentinel_fix_2026-10-29/`, not deleted; `docs/build_log/SENTINEL_REBUILD.csv`):

| table | files | rows before | rows after | what became missing |
|---|---|---|---|---|
| addon_tables/backfill_vpn1__battery_daily (W15-W30) | 16 | 35,316,753 | 35,316,753 | bat_cycles with a value 35,316,753 -> 14,557,898 (99999 in 20,759,177 rows -> 0); bat_health_pct 35,316,753 -> 14,557,848 |
| backfill_vpn1_tables/device_performance_daily (W15-W30) | 16 | 35,319,833 | 35,319,833 | performance_overall_score 1,424,018; avg_cpu_utilization 1,376,663 (33,955,791 left); avg_cpu_kernel_utilization 1,374,021; avg_memory_utilization 1,478,397; memory_pressure_avg 31,728,554 (3,593,059 left); avg_cpu_queue_length all 35,319,833 (no value left) |

PC-days, PCs and files are unchanged. Not rebuilt: hygiene (no marker), the job-E raw-copy tables (already clean), the October copy of battery (no marker), the store tables (no marker; the macro is fixed for the next build).

After the fix the scan was run again over every table: **no -99999 or 99999 anywhere** (`state = after fix` in the CSV); the only hits left are the real or isolated ones above.

## 6. Open points

- The top-process table (`backfill_vpn2_tables/top_process_metric_daily_detail`) still has 3.95% of PC-days with their value columns missing (`sentinel_day` = 1, the job-E pull of 28 Oct read -99999 as 99999 inside BigQuery); only the planned re-pull (step 10h) gets them back. The BigQuery function stays as tested in step 10h (it lists the text -99999 and -99999.0; it does not read other negative numbers, which top-process and application metrics do not have). The exact value 99999.0 in a top-process maximum is set to missing by `rebuild_tables.repair_top_process`.
- The two tail tables of 22-27 Oct (W43-W44) were not opened; the next build of them uses the fixed rule.
- Wi-Fi rows: see section 4.
- Battery health above 100 (maximum 981) is unexplained.
