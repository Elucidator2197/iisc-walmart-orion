# DATA_DESCRIPTION_V1: what the data is, how it is collected and what is normal (step 20-D)

Written for the thesis: a reader who has never seen the data. Company data only: no PC name, serial, user name, ticket number or ticket text appears here; the PCs are written "PCs" and no operating system is named. Read-only step: no pull, no training, no test or live week. Readings used are those dated 25 May to 6 Sep 2026 (ISO weeks W22-W36); nothing dated W37 or later was read. Tickets are those opened up to 6 Sep 2026.

## 0. How the numbers were made

- **Population:** the PCs scored on at least one Saturday of W22-W36 in the first-round frame (`frame_v3b`): 316,773 PCs; 285,407 to 289,815 PCs are eligible on a given Saturday (a PC needs 7 or more days with readings in the 43 days before). Saturdays are 30 May to 5 Sep 2026.
- **Sample for every value statistic:** a fixed random sample of **50,000 PCs** (seed 0, drawn from those 316,773). Sample PC-days = 50,000 x 105 days (25 May to 6 Sep) = 5,250,000.
- **Normal values (section 3)** use the 43 days 24 Jul to 4 Sep 2026, the window of the last scored Saturday (5 Sep); a PC counts when it has 7 or more days with a telemetry row in that window (45,589 of the 50,000). Each PC contributes the average of its own days; the statistics are taken over PCs.
- **Week before a ticket** uses the 7 days before the Saturday that opens the week in which the ticket was opened, for Saturdays W23-W36 (14 Saturdays, so that the 7 days lie inside W22-W36). A "ticket week" is a PC-Saturday labelled with the issue by the project's rules; "no ticket" is a PC-Saturday without any ticket of the 8 issues and without a ticket of the 7 excluded hardware issues.
- **Eight issues** (the model's targets): Slow / unresponsive, Freezing / hanging, Crash / blue screen / restart, Boot / power, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger.

## 1. Orion and Tanium inputs of the model

The inputs of arm A4 are 924 numbers per PC and Saturday. They are summaries (section 1.3) of daily readings in the 43 days that end the day before the Saturday, plus the PC's profile, its recent changes, its installed software and its own ticket history.

### 1.1 Group table

| group | what it holds | inputs built | inputs kept (A4) | dropped by the input rules |
|---|---|---|---|---|
| CORE | 13 daily telemetry readings (performance score, CPU, memory, disk, uptime, event and crash counts), each summarised nine ways (13 x 9) | 117 | 117 | 0 |
| EVENTS | daily counts of Orion-detected events by category and of event-log entries by level and by event number, each summarised three ways (mean, max, last) | 147 | 146 | 1 |
| NEW | the newer reading tables (battery, disk health, performance summary, Wi-Fi, network adapters, DHCP, application crashes, top processes, application performance, driver errors, GPU, performance events) summarised five ways, plus six counts of installed-software and driver changes | 536 | 361 | 175 |
| PRESENCE | 1 or 0 for each of the 100 most common installed applications and the 100 most common drivers | 200 | 188 | 12 |
| PROFILE | what kind of PC it is: hardware model, chassis, maker, role, operating-system version class, days since first seen, available memory, store-PC flag, has-a-battery-reading flag | 65 | 63 | 2 |
| HISTORY | the PC's own earlier tickets of the 8 issues: counts in the last 7, 28 and 90 days, days since the last one, whether one is open, which issue was last | 49 | 49 | 0 |
| **Total** |  | **1,114** | **924** | **190** |

Confirmed against the build list `FRAME_V3B_INPUTS.csv`: CORE 117, EVENTS 146, NEW 361, PRESENCE 188, PROFILE 63, HISTORY 49 = **924 kept of 1,114 built**. The rules (section 4.3) drop an input that is constant, more than 90% empty, an exact copy of another input, or whose source table has no value in some weeks.

### 1.2 The tables behind the inputs

Columns: **rows per PC-day** is measured in the stored daily table (sample, W22-W36) and, for the raw detail pull of one August week (10-16 Aug, uniform fleet pull), in the raw table it comes from; **PC-days present** is the share of the 5,250,000 sample PC-days with a row, and, in brackets, the share of the days on which the PC has a telemetry row. **Inputs** = built / kept.

| table | what it captures | columns used | rows per PC-day (stored / raw) | PC-days present | group | inputs built / kept |
|---|---|---|---|---|---|---|
| Fleet telemetry | one row per PC and day: the main health readings | `perf_score, cpu_util, cpu_kernel, mem_util, disk_pct, disk_free, uptime, event_total, event_netlat, event_appcrash, event_mem, event_netoutage, crash_count` | 1.00 / 1.01 (device_performance_daily_summary) | 86.9% (100.0%) | CORE | 117 / 117 |
| Events (D3 events) | daily count of events Orion detected, by category (application crash, memory, CPU, disk capacity, disk latency, boot time, logon time, system crash, network outage, network latency, Wi-Fi signal), plus the 'no result' and 'other' counts | 14 columns `ev_*` | 1.00 / 57.10 (event_details_daily_log) | 86.9% (100.0%) | EVENTS | 42 / 42 |
| System events (D3 system events) | daily count of event-log entries by level (critical, error, warning, information, other), by log, and for 25 chosen event numbers (e.g. 41 unexpected restart, 219 driver could not load, 500-series storage errors, 1010 device removed) | 35 columns: `all_*`, `system_*`, `sys_rows`, `logs`, `evid_*` | 1.00 / aggregate pull: counts per PC-day | 86.9% (100.0%) | EVENTS | 105 / 104 |
| Battery | battery health (full-charge capacity as % of design) and charge cycles | `bat_health_pct, bat_cycles` | 1.00 / 1.01 (battery_daily_detail) | 86.9% (100.0%) | NEW | 10 / 10 |
| Disk health (hygiene checks) | disk error count, SMART error count, bad-block percentage, number of non-compliant checks | `hyg_disk_errors, hyg_smart_errors, hyg_bad_block_pct, hyg_noncompliant` | 1.00 / 3.04 (hygiene_checks_daily_summary) | 86.9% (100.0%) | NEW | 20 / 20 |
| Performance summary | average CPU, CPU kernel time, CPU queue length, memory use, memory pressure, overall score | `avg_cpu_utilization, avg_cpu_kernel_utilization, avg_cpu_queue_length, avg_memory_utilization, memory_pressure_avg, performance_overall_score` | 1.00 / 1.01 (device_performance_daily_summary) | 52.0% (59.9%) | NEW | 30 / 0 |
| Wi-Fi (wireless rows only) | wireless records of the PC that day: number, networks, signal level 1-5 | `wl_rows, wl_ssids, wl_signal_min/mean/max, wl_signal_n` | 1.00 / 1.01 (wireless_network_daily_detail) | 1.6% (1.9%) | NEW | 30 / 0 |
| Network adapters | how many network adapters the PC lists and how many are from each maker | `adapters` + 19 maker counts `man_*` | 1.00 / 3.90 (network_adapter_daily_detail) | 86.9% (100.0%) | NEW | 100 / 65 |
| DHCP | number of network interfaces with a lease, wired and Wi-Fi | `dh_interfaces, dh_ethernet, dh_wifi` | 1.00 / 1.10 (dhcp_interface_daily_detail) | 86.9% (100.0%) | NEW | 15 / 13 |
| Application crashes | crash records of the day: rows, total crashes, largest count of one program, number of programs | `cr_rows, cr_total, cr_max, cr_processes` | 1.00 / 1.10 (application_crash_daily_log) | 86.9% (100.0%) | NEW | 20 / 18 |
| Top processes | the busiest processes of the day by a resource metric: counts and the metric of the top 10 | 16 columns `metric_*`, `n_*` | 1.00 / 4.90 (top_process_metric_daily_detail) | 86.9% (100.0%) | NEW | 80 / 46 |
| Application performance | per-day crashes, CPU and memory of applications: rows, maximum, mean, sum | 11 columns `app_*` | 1.00 / 36.11 (application_performance_daily_summary) | 86.9% (100.0%) | NEW | 55 / 44 |
| Driver errors | driver error rows of the day, drivers affected, counts by error code (10, 14, 22, 24, 28, 43, other) | 10 columns `de_*` | 1.00 / 1.21 (device_driver_errors_daily_detail) | 86.9% (100.0%) | NEW | 50 / 41 |
| GPU | graphics-card utilisation (average, maximum, minimum), number of cards, samples | 12 columns (from 16 Apr) | 1.00 / aggregate pull: counts per PC-day | 86.9% (100.0%) | NEW | 60 / 50 |
| Performance events | Orion event matches by category for the day (11 categories + rows); 7 Jun is blank at the source | 12 columns `pe_*` | 1.00 / 1.86 (device_performance_event_daily_summary) | 86.1% (99.0%) | NEW | 60 / 48 |
| Driver and application changes | change log: days with a change, names changed, largest day, for applications and drivers in the window | `hc_apps_days/names/maxday`, `hc_drivers_days/names/maxday` | rows only on days with a change | n/a (event log) | NEW | 6 / 6 |
| Installed applications and drivers (presence) | weekly list of installed applications and drivers; a flag for each of the 100 most common of each | 200 flags `pr_apps__r1..r100`, `pr_drivers__r1..r100` | weekly list (not daily) | flag empty in 6.2% of training rows | PRESENCE | 200 / 188 |
| Registry and D3 device table | what the PC is (registry) and its latest device description (available memory, days since first seen, store-PC flag) | model, chassis, maker, role, version class (one-hot) + `pf_first_seen_days, pf_ram_gb, pf_store_pc, pf_has_battery_reading` | 1.00 / 1.01 (device_daily_detail) | 86.9% (device table) | PROFILE | 65 / 63 |
| Ticket history | the PC's earlier tickets of the 8 issues, from the project ticket population (section 2) | `hx_n7d, hx_n28d, hx_n90d, hx_days_since, hx_open, hx_last_issue` (x 8 issues) + `hx_days_since__any` | n/a | n/a (from tickets) | HISTORY | 49 / 49 |

Read the numbers: every stored table has exactly 1.00 rows per PC-day (rows equal PC-days). The raw tables have more rows per PC-day because one raw row is one check, one adapter, one program or one event; about 1% of PC-days appear in two raw pulls (1.01) and are combined with the maximum when the daily table is built. The application-performance and event-detail raw pulls of that week cover about 52,000 PCs only, so their raw rows per PC-day describe the PCs that were pulled. The performance-summary table ends on 26 Jul (no reading in W31-W36), the Wi-Fi table has a row only when the PC has a wireless record (1.6% of PC-days), and the performance events table is blank on 7 Jun.

**PCs.** Telemetry rows exist for 86.9% of sample PC-days; for a PC that is eligible on a Saturday the share is 95.1% on the day before (range 94.8% to 95.5% over the 15 Saturdays).

### 1.3 The ten summaries

Each daily reading of the 43-day window (days with no row count as missing, not as zero) is turned into these numbers. CORE uses all except ndays; EVENTS uses mean, max, last; NEW uses mean, max, last, trend (= slope) and ndays.

| summary | definition |
|---|---|
| mean | average of the days with a reading |
| min | lowest daily value |
| max | highest daily value |
| std | standard deviation of the daily values (divisor n) |
| first | value on the first day with a reading |
| last | value on the last day with a reading (the day before the Saturday when the PC reported) |
| delta | last minus first |
| slope (called trend in NEW) | least-squares straight-line change per day over the days with a reading |
| cusum | largest cumulative drift of the PC away from its own median in the bad direction (up for most readings, down for free disk and performance score); the running sum restarts at 0 when it would go negative |
| ndays | number of days with a reading in the window (0 to 43) |

The window is 43 days long and ends one day before the Saturday (gap 1). Two scalings exist (raw and week-standardised); the headline model uses raw values.

### 1.4 How the data is collected

| item | finding |
|---|---|
| One row per PC per day | In the stored daily tables every PC has at most one row per day (rows = PC-days in all 16 tables above, checked on the sample). Raw pulls hold 1.01 rows per PC-day for the three reading tables because about 1% of PC-days arrive in two pulls; they are merged. |
| `load_date` convention | `load_date` is the calendar day the reading describes. A reading of day D is loaded on day D itself: in the source check of 14 days (14-27 Oct) 100% of rows were loaded the same day. |
| Usual collection time | The collection stamp is at 11:16 UTC (median; 95th percentile 12:15 UTC) and the processing stamp at 13:05 UTC, both on `load_date` itself. The raw files of W22-W36 hold no time-stamp column (the project pulls only the columns it reads), so this comes from the 14-day source check, not from W22-W36. Because a reading of day D is complete in the afternoon of day D, the input window may end the day before the Saturday. |
| Missing day | A PC that has no row on a day gives a missing value, not a zero. 13.1% of sample PC-days have no telemetry row; 4.9% for PCs eligible on a Saturday on the day before it. |
| Reporting by weekday | Share of the sample reporting on a day: mean 86.9%, lowest day 86.0%, highest 87.6%; every weekday is within 86.9%-87.2% (no weekday effect). |

**"No reading" markers.** The source writes the number -99999 for "no reading" (and a sign-less 99999 was read by an old parser until step 14). The stored daily tables of W22-W36 contain **0** such values in all columns checked (the readers also turn -99999 and 99999 into missing as a second lock). Text markers in the raw pulls (one August week, uniform fleet pull, share of rows in the column with the largest share):

| marker | meaning and handling | where | largest share |
|---|---|---|---|
| `[no results]` | the check ran and found nothing (a real zero in the crash, driver-error and event tables; a missing reading in the performance table) | 13 tables / 52 columns | 66.5% (`process_name` in application_crash_daily_log) |
| `Not Available in Tanium` | the sensor could not read the field (missing) | 3 tables / 8 columns | 89.2% (`battery_condition` in battery_daily_detail) |
| `NaN` | not a number (missing) | 1 table / 2 columns | 7.9% (`avg_cpu_queue_length` in device_performance_daily_summary) |
| `99999` | sign-less no-reading marker (missing) | 1 table / 1 column | 0.0002% (`current_full_charge_capacity_mwh`) |
| `N/A` | not applicable (missing) | 2 tables / 2 columns | 6.6% (`adapter_speed` in network_adapter_daily_detail) |
| `<missing>` | empty cell (missing) | 13 tables / 37 columns | 28.6% (`avg_cpu_queue_length` in device_performance_daily_summary) |

Handling: a marker becomes missing (no value) in the daily table; XGBoost, the model, keeps missing as missing; the median imputer fills the inputs of the other algorithms. "-99999" and "99999" are set to missing in every reader; two values that are impossible readings are set to missing too (battery health above 120%, battery cycles exactly 65535).

## 2. Ticket fields (ServiceNow)

Tickets held up to 6 Sep 2026: 3,251,358 (weeks W05-W36). Tied to a PC by a link rule: 114,681 (3.53%). In population P (tied, no conflict, the PC has readings before the ticket): 105,240. Tickets of the 8 issues in P, opened 25 May to 6 Sep: 6,502 (a ticket that fits several issues counts once here).

| field | what it is | used for | share filled, all tickets (3,251,358) | share filled, 8-issue tickets in P (6,502) |
|---|---|---|---|---|
| `opened_at / opened_at_ts` | time the ticket was opened | label window (a ticket opened in [Saturday, Saturday+7 days) makes the PC-Saturday a case), ticket-history inputs, hours, the date blocks | opened_at 100%, opened_at_ts 100% | opened_at 100%, opened_at_ts 100% |
| `resolved_at` | time the ticket was resolved | hours (resolved minus opened), 'an issue the PC already has open is never offered' | 95.1% | 98.4% |
| `short_description` | the title | issue rules (title words), linking by a PC name in the text, triage text at opening | 100% | 100% |
| `description` | the free text of the request | linking by a PC name in the text, triage text at opening | 94.9% | 97.7% |
| `category, subcategory, u_ci_class_name` | the ticket's classification and the class of the configuration item | issue rules and the device-health flag (with the title) | category 100%, subcategory 64.9%, u_ci_class_name 100% | category 100%, subcategory 86.9%, u_ci_class_name 100% |
| `cmdb_ci` | configuration item: usually the PC name | linking (full name, short name) | 43.0% | 50.5% |
| `u_serial_number` | serial number typed on the ticket | linking (serial) | 26.3% | 78.0% |
| `assignment_group` | the support team holding the ticket | team target of the knowledge graph and triage; the filter of one bulk-closed batch | 100% | 100% |
| `close_notes` | the resolver's closing text | fix type (nearest of 50 fix types) and the fix target | 93.4% | 96.2% |
| `close_code, u_resolution_type, resolution` | how the ticket was closed (codes) and the project's label | label checks; the 'not a device fault' share | close_code 95.4%, u_resolution_type 93.1%, resolution 100% | close_code 98.8%, u_resolution_type 97.6%, resolution 100% |
| `cause, u_workaround, u_possible_root_cause` | optional cause fields | looked at for fix types; too empty to use (section 4) | cause 4.1%, u_workaround 0.6%, u_possible_root_cause 0.0% | cause 4.1%, u_workaround 5.5%, u_possible_root_cause 0.0% |
| `assigned_to, resolved_by, additional_assignee_list, group_list, reopened_time, work_notes` | people and hand-over fields | only to test whether a hand-over can be counted (it cannot: no team history) | assigned_to 60.7%, resolved_by 72.8%, additional_assignee_list 1.8%, group_list 0.0%, reopened_time 2.4%, work_notes 93.6% | assigned_to 95.6%, resolved_by 95.3%, additional_assignee_list 2.7%, group_list 0.0%, reopened_time 1.9%, work_notes 88.6% |
| `caller_id` | who raised the ticket | caller-to-PC linking (tested, not adopted: 76.9% agreement) | 100% | 100% |
| `state, contact_type, closed_at` | state, channel, closing time | funnel and EDA only; not a model input | state 100%, contact_type 100%, closed_at 98.6% | state 100%, contact_type 100%, closed_at 99.0% |

Not used: the other 90-odd fields of the ticket record (names, addresses, workflow flags, major-incident fields); `number` is the ticket key and is only ever stored as a salted key.

### 2.1 Date range of the tickets

| measure | value |
|---|---|
| Earliest opened date held (store) | 31 Jan 2026 |
| Latest opened date held (store) | 28 Oct 2026 (step 20-C: 3,998,450 tickets in all weeks W05-W44) |
| Used in this description | 31 Jan to 6 Sep 2026 (W05-W36): 3,251,358 tickets |
| Of the 8 issues, in P, opened 25 May to 6 Sep (W22-W36) | Slow / unresponsive 2,936, Freezing / hanging 661, Crash / blue screen / restart 537, Boot / power 533, Disk space / storage 756, Driver reinstall 1,213, Wi-Fi 811, Battery / charger 140 (a ticket can fit more than one issue) |
| Tickets per month (all) | 2026-02 441,337; 2026-03 499,963; 2026-04 466,553; 2026-05 428,557; 2026-06 439,734; 2026-07 446,385; 2026-08 438,045; 2026-09 90,779 |

### 2.2 Linking tickets to PCs

A ticket gets a PC from four rules tried in this order; a name or serial that matches more than one PC never links, and junk serials never link. If two rules point at different PCs the ticket is dropped later ("conflicting links").

| rule | how it matches | tickets (W05-W36) | share of all tickets | share of P | share of the 8-issue tickets in P |
|---|---|---|---|---|---|
| full name | the PC's full name in `cmdb_ci` | 49,012 | 1.51% | 44.40% | 37.74% |
| short name | the first part of the name in `cmdb_ci` equals one PC's short name | 4,722 | 0.15% | 0.60% | 0.65% |
| serial | `u_serial_number` equals one PC's serial | 27,750 | 0.85% | 24.93% | 32.84% |
| text name | a PC name (7+ characters with a digit, unique to one PC) found in the title or text | 33,197 | 1.02% | 30.07% | 28.78% |
| serial matches several PCs / ambiguous | never links | 1,218 | 0.04% | - | - |
| no rule | not tied | 3,135,459 | 96.44% | - | - |

About 3.5% of tickets are tied to a PC; the share by month is 02: 3.1%, 03: 3.0%, 04: 3.3%, 05: 3.7%, 06: 4.0%, 07: 4.0%, 08: 3.7%, 09: 3.4%. Most tickets name no PC (many are about access, applications and requests). The caller-based rule that would tie more (the PC the caller last used) agreed with the existing links only 76.9% of the time and was not adopted.

## 3. Normal values

Sample: 50,000 PCs (seed 0); 43 days 24 Jul to 4 Sep 2026; PCs with 7+ telemetry days (45,589). **Normal** = median over PCs of each PC's own 43-day average; **normal range** = 25th to 75th percentile of PCs; **unusual when** = the worst 5% of PCs (95th percentile for readings where high is bad, 5th where low is bad). **Week before a ticket** = median of the PC's 7-day average in the 7 days before the Saturday of the ticket week, for PCs with a ticket of the related issue, against PCs with no ticket (W23-W36). Counts per day are averages of daily counts.

| reading | what it means | normal (median PC) | normal range (25th-75th) | unusual when (worst 5%) | related issue: week before a ticket vs no ticket |
|---|---|---|---|---|---|
| CPU use (% of CPU in use) | average share of the processor busy during the day | 10.3% | 5.00 to 20.1% | above 34.8% | Slow / unresponsive: 13.3% vs 9.43% (n=282) |
| CPU kernel time (%) | share of the processor spent in the operating system itself | 5.02% | 2.84 to 10.9% | above 18.8% | Slow / unresponsive: 7.29% vs 4.86% (n=282) |
| Memory use (% of memory in use) | average share of memory in use during the day | 60.4% | 51.7 to 73.6% | above 84.0% | Slow / unresponsive: 59.5% vs 60.9% (n=282) |
| Memory available to the system (GB) | installed memory as the system sees it (a 16 GB PC shows about 15.7) | 15.8 GB | 15.7 to 31.4 GB | below 7.89 GB | Slow / unresponsive: 31.4 GB vs 15.8 GB (n=293) |
| Free disk (GB, main disk) | unused space on the main disk | 154 GB | 101 to 306 GB | below 26.7 GB | Disk space / storage: 48.3 GB vs 150 GB (n=63) |
| Free disk (% of main disk) | unused share of the main disk (100 minus the used share) | 61.1% | 40.9 to 70.0% | below 9.09% | Disk space / storage: 10.7% vs 59.7% (n=63) |
| Orion performance score (0-100) | Orion's overall score of the day, 100 = best | 92.6 | 86.3 to 96.3 | below 72.6 | Slow / unresponsive: 90.9 vs 91.3 (n=282) |
| Uptime (days since last restart) | days the PC has been on since its last restart (under a day counts 0.5) | 5.60 d | 3.44 to 8.84 d | above 15.5 d | Boot / power: 2.00 d vs 4.57 d (n=37) |
| Orion problem events (all kinds, per day) | events Orion matched against its problem catalogue, all categories | 7.50 | 2.58 to 36.5 | above 279 | Slow / unresponsive: 18.6 vs 10.0 (n=290) |
| Application crashes (per day, telemetry) | programs that crashed that day, all programs added up | 0.651 | 0.140 to 1.23 | above 31.5 | Crash / blue screen / restart: 0.429 vs 0.286 (n=50) |
| Orion events: application crash (per day) | Orion-detected application-crash events | 0.674 | 0.140 to 1.26 | above 27.9 | Freezing / hanging: 0.214 vs 0.286 (n=60) |
| Unexpected restarts (event 41, per day) | event-log entries 'restarted without a clean shutdown' | 0.023 | 0 to 0.047 | above 0.233 | Crash / blue screen / restart: 0 vs 0 (n=50); share of PC-weeks with any: 14% vs 19% |
| Application hangs | programs that stop responding | not recorded | - | - | no table in the data counts hangs (see note 2) |
| Orion events: system crash (per day) | Orion-detected system-crash events (blue-screen type) | 0 | 0 to 0 | above 0.023 | Crash / blue screen / restart: 0 vs 0 (n=50); share of PC-weeks with any: 2% vs 2% |
| Driver error rows (per day) | device-driver error records of the day | 0.070 | 0 to 0.977 | above 1.95 | Driver reinstall: 1.00 vs 0 (n=167) |
| Driver load failures (event 219, per day) | event-log entries 'a driver could not be loaded' | 0.233 | 0 to 1.12 | above 5.21 | Driver reinstall: 0.857 vs 0 (n=167) |
| Network adapters (count) | network adapters the PC lists (physical and virtual) | 4.00 | 3.00 to 5.98 | below 1.00 | Wi-Fi: 4.86 vs 4.00 (n=94) |
| Battery health (% of design capacity) | full-charge capacity as a share of the designed capacity; PCs with a battery only (17,185 PCs) | 82.6% | 71.5 to 98.4% | below 44.7% | Battery / charger: 83.7% vs 81.6% (n=7) (n<30, indicative) |
| Battery charge cycles | charge cycles counted by the battery; PCs with a battery only | 37.1 | 1.85 to 156 | above 544 | Battery / charger: 315 vs 39.4 (n=7) (n<30, indicative) |
| Disk errors (hygiene check count) | disk errors counted by the disk health check (the usual reading is 2, status compliant) | 2.00 | 2.00 to 2.03 | above 2.14 | Disk space / storage: 0 vs 2.00 (n=63) |
| Disk SMART errors | errors reported by the disk's self-monitoring (SMART) | 0 | 0 to 0 | above 0 | Disk space / storage: 0 vs 0 (n=63); share of PC-weeks with any: 0% vs 0% |
| Disk bad blocks (%) | share of bad blocks reported by the disk health check | 0% | 0 to 0% | above 0.660% | Disk space / storage: 0% vs 0% (n=63); share of PC-weeks with any: 3% vs 17% |

Notes. (1) Rare-event readings are mostly zero: the share of PCs with at least one in the 43 days is unexpected restarts 53%; driver error rows 54%; driver load failures 66%; orion events: system crash 7%; application crashes 90%; disk bad blocks 17%. (2) **Application hangs are not a reading in the data**: no table counts them (the nearest are the Orion application-crash events above and the 'display driver stopped responding' event, which is almost never seen); the Freezing issue is therefore learned from other readings. (3) Installed memory looks higher for PCs that raised a Slow ticket (31 GB against 16 GB): large-memory workstations raise more tickets; it is a PC-type effect, not a cause. (4) Rows marked n<30 rest on few ticket weeks and show direction only. (5) The performance-summary table (CPU, memory) stops on 26 Jul, so the CPU and memory rows come from telemetry.

Ticket weeks in the sample (PC-Saturdays W23-W36 with a ticket of the issue): Slow / unresponsive 294, Freezing / hanging 60, Crash / blue screen / restart 51, Boot / power 37, Disk space / storage 64, Driver reinstall 168, Wi-Fi 96, Battery / charger 7; PC-Saturdays with no ticket: 634,509.

### 3.1 The fleet in a week

Weekly shares over the 15 ISO weeks W22-W36 (about 43,500 to 44,100 sample PCs report each week). State readings (disk, battery, uptime) use the PC's last reading of the week; event readings count a PC if the event occurred on at least one day of the week. The base of each row is the PCs that have a row of that table in the week.

| share of PCs in a week | base | median week | range over the weeks |
|---|---|---|---|
| PCs with free disk under 10% (used share above 90%) | PCs with a telemetry row | 5.1% | 4.7% to 5.8% |
| PCs with an unexpected restart (event 41) | PCs with a system-events row | 18.6% | 17.4% to 20.2% |
| PCs with an application crash | PCs with a telemetry row | 63.5% | 56.2% to 77.2% |
| PCs with a driver error | PCs with a driver-errors row | 47.2% | 46.3% to 53.6% |
| PCs with battery health under 80% (PCs with a battery reading) | PCs with a battery reading (15,826-16,285) | 46.1% | 45.2% to 47.2% |
| PCs with uptime over 14 days | PCs with a telemetry row | 12.8% | 3.0% to 29.5% |
| PCs reporting on a given day (telemetry row) | sample PCs (50,000) | 87.0% | 86.0% to 87.6% over 105 days |
| PCs reporting on the day before a Saturday, among the PCs eligible that Saturday | eligible sample PCs | 95.1% | 94.8% to 95.5% over 15 Saturdays |

The uptime-over-14-days share swings strongly from week to week (3% to 30%), consistent with fleet-wide restarts; the cause was not investigated. The application-crash share is high because any single crash on any day counts, and a few programs crash many times per day. Weekly detail:

| week | PCs reporting | disk free <10% | unexpected restart | application crash | driver error | battery <80% | uptime >14 d |
|---|---|---|---|---|---|---|---|
| W22 | 43,587 | 4.9% | 18.9% | 71.5% | 53.2% | 46.7% | 14.5% |
| W23 | 43,548 | 4.9% | 18.4% | 65.6% | 53.6% | 46.7% | 15.0% |
| W24 | 43,596 | 4.8% | 19.6% | 67.1% | 53.0% | 47.2% | 7.4% |
| W25 | 43,685 | 4.7% | 20.2% | 66.5% | 52.0% | 46.8% | 7.0% |
| W26 | 43,908 | 4.7% | 18.6% | 66.1% | 48.7% | 46.8% | 3.0% |
| W27 | 43,910 | 4.9% | 18.1% | 61.4% | 46.6% | 46.8% | 19.0% |
| W28 | 44,032 | 5.0% | 19.2% | 63.5% | 46.3% | 46.3% | 29.5% |
| W29 | 44,111 | 5.3% | 19.5% | 66.1% | 47.5% | 46.1% | 12.8% |
| W30 | 44,042 | 5.5% | 19.0% | 58.8% | 46.4% | 46.0% | 10.3% |
| W31 | 43,994 | 5.6% | 18.1% | 57.2% | 46.7% | 45.9% | 18.2% |
| W32 | 44,000 | 5.6% | 17.4% | 57.1% | 46.6% | 45.9% | 10.6% |
| W33 | 43,975 | 5.6% | 18.6% | 56.2% | 46.7% | 46.0% | 10.3% |
| W34 | 44,062 | 5.8% | 19.0% | 77.2% | 47.3% | 45.5% | 18.9% |
| W35 | 44,143 | 5.6% | 18.3% | 57.8% | 46.8% | 45.2% | 16.8% |
| W36 | 43,864 | 5.1% | 17.9% | 60.0% | 47.2% | 45.3% | 5.7% |

## 4. Data quality

### 4.1 Impossible, extreme and clipped values (sample, W22-W36)

| item | finding | handling |
|---|---|---|
| CPU use above 100% | 201 PC-days of 4,384,960; maximum 143 | kept as is |
| Battery health above 100% | 106,310 PC-days of 1,660,452; maximum 110; values above 120 (up to 981 in the full history) are set to missing | above 120 -> missing |
| Battery charge cycles | maximum 52,105; the value 65535 (largest 16-bit number) is set to missing (28 PC-days, 1 PC in the history) | 65535 -> missing |
| Uptime | maximum 7,312 days (about 20 years: impossible); 7,355 PC-days above 100 days | kept as is (a PC that never restarted or a faulty clock) |
| Application crashes per day | maximum 42,431 in one PC-day; 99.9th percentile 895 | kept as is |
| Orion problem events per day | maximum 1,163; 99.9th percentile 602 | kept as is |
| GPU utilisation | values above 100 on 928 PC-days; 16 PC-days above 1,000,000 (maximum 1.8e+14) | kept as is (tree models ignore the size; the 12 columns are the least clean ones) |
| Top-process metrics | maximum 451,280; every top-process column is clipped at its 99.9th percentile of the training weeks (caps such as 154.3, 49.5) | 25,408 PC-days clipped in the 43-day periods used |
| Disk errors | the value 2 is the usual reading (80% of PCs), a compliant baseline, not an error count | kept (little information) |
| Performance events, 7 Jun | partial day at the source (95,168 PCs against about 332,000) | set to missing, not zero |
| Negative values | 0 in all 171 columns checked | none |
| -99999 / 99999 | 0 in all 171 columns checked | none left |

### 4.2 Gaps and thin sources

| source | finding |
|---|---|
| Performance summary | no reading after 26 Jul (W31-W36 empty at the source); 52% of sample PC-days; all 30 inputs dropped. CPU and memory come from telemetry instead. |
| Wi-Fi | a row only for a PC that has a wireless record: 1.6% of PC-days, 1,916 of 50,000 sample PCs; about 98% of the raw Wi-Fi rows are a wired placeholder with no signal and about 0.1% are sensor error texts, and none counts as a reading. All 30 inputs are dropped (96.4% empty in training, 96.9% in validation). The Wi-Fi issue therefore has no Wi-Fi reading as an input. |
| Battery | 38% of PCs have a battery value; desktop-type PCs have none (the source's no-reading marker was once read as 99999 cycles and 100% health: fixed in step 14, tables rebuilt). |
| Memory pressure | 'Not Available in Tanium' in 89% of rows: unusable, in the dropped performance-summary table anyway. |
| Event-log table | starts 23 Mar; the raw message files hold only some providers, so two event numbers (17, 19) count more than the raw text shows and are not used as a group. |
| GPU and disk latency | GPU from 16 Apr; disk latency from 12 Aug (not an input). |
| Telemetry | 13.1% of sample PC-days have no row (PC off or not reporting); 4.9% for eligible PCs on the day before a Saturday. |
| Installed applications and drivers | the weekly list is missing for about 3-6% of rows (training 6.2%, validation 3.2% on average per flag); 12 of 200 flags are dropped. |

### 4.3 Inputs dropped by the input rules

Rules, applied on training and validation rows: keep an input only if it is not constant, at most 90% empty in training and in validation, not an exact copy of an input already kept, and its source table has values in the weeks W16-W36 (this last rule only fired for the performance-summary table). **190 of 1,114 inputs were dropped**; an input can fail several rules.

| rule | inputs failing it |
|---|---|
| exact copy of another input | 74 |
| more than 90% empty in training or validation | 55 |
| constant or no value at all | 46 |
| source table has no value in some weeks of W16-W36 | 30 |

| source table | built | dropped | why |
|---|---|---|---|
| network adapter (D3 aggregate) | 100 | 35 | maker counts that never change (13 constant) and 22 copies of the adapter count |
| top processes | 80 | 34 | 20 constant columns (top-N slots that are empty on almost every PC) and 14 copies |
| Wi-Fi (wireless rows only) | 30 | 30 | only 3-4% of 43-day periods hold a wireless record: over 90% empty (all 30 dropped) |
| performance summary | 30 | 30 | no readings from W31: the table stops on 26 Jul (all 30 dropped) |
| driver and application presence flags | 200 | 12 | 12 flags: constant, copies or over 90% empty (rare names) |
| performance events | 60 | 12 | 12 columns over 90% empty in training or validation |
| application performance (D3 aggregate) | 55 | 11 | 4 constant columns and 7 copies |
| GPU (D3 aggregate, from 16 Apr) | 60 | 10 | 10 copies of the card count / sample counts |
| driver errors | 50 | 9 | 9 copies of the row count |
| DHCP | 15 | 2 | 2 copies of the interface count |
| application crashes | 20 | 2 | 2 copies of the row count |
| registry and D3 device table | 65 | 2 | 2 copies (a model flag equal to another) |
| D3 system events | 105 | 1 | 1 constant column (event 86, last) |

### 4.4 What a reader should know

- **A reading is a daily summary, not a stream.** Counts are per PC per day; the model sees 43 days of them condensed into the ten summaries, so it cannot see the time of day.
- **Missing is not zero.** A day without a row is missing; the number of days with a reading is itself an input (ndays).
- **Selection.** A PC is scored only with 7 or more days of readings in the window, so very new, rarely-on or retired PCs are never scored; the sample is of PCs scored at least once.
- **Rare events dominate counts.** Most event readings are zero for most PCs and heavy-tailed for the rest (the 95th percentile of Orion problem events is 37 times the median), which is why the tables give the share of PCs with any event.
- **Tickets are a weak label for a device fault.** Only about 3.5% of tickets name a PC at all, and of those about a quarter (24% by the earlier label check) are not about the device; the 8 issues are defined by rules on the title, category and class, not by a field the resolver filled.
- **Ticket text fields are partly empty.** `subcategory` is filled for 65% of all tickets and `cmdb_ci` for 43%; `cause` and `u_workaround` are almost empty and `group_list` and `u_possible_root_cause` are empty in every ticket.
- **Sample.** Value statistics use 50,000 PCs; they are medians and percentiles, so their sampling error is small, but the rows that rest on few ticket weeks (battery, boot) are indicative only.
- **The data ends on 6 Sep for this description.** Later readings and the final test weeks were not read.

## 5. Where the numbers come from

Scripts (scratch, not kept): a population and sample step, a table and column statistics step, a baseline step, a ticket step and a raw-pull step; results by table in `docs/build_log/FRAME_V3B_INPUTS.csv`, `ISSUE_B2_INPUTS_PLAIN.md` (plain-language definition of every input) and `DATA_EXPLAINED.md` (raw columns). Source-check timing: the 14-day check B2 (`data/raw/orion/_checks_vpn1/b2_delay_by_day.csv`).
