# MAC_CHECK_V1: what Orion holds for Macs, from the files already on this Mac (1 Nov 2026)

Written 1 Nov 2026. A read-only check of the data already on this Mac, to decide whether Macs can join the early warning. Company data only: no PC name, serial, user name, ticket number or ticket text is in this file or in `reports/mac_check_v1/` (aggregate counts only; the registry key and the host name were used in memory and never written). Local files only, off VPN: **no BigQuery query was run**, nothing was pulled, no model was fitted or scored, no frame was built, no git, no tests, no gate, no `make audit`. Reading tables were read up to 6 Sep 2026 (week files W16-W36) and tickets only when opened before 12 Sep 2026; the test weeks W37-W41 and the live weeks W42-W43 were not read or scored, and tables dated after W36 were not opened. New files only; one heavy process at a time; the free disk stayed above the 22 GB floor. Contest name `mac_check_v1` (a check: no model, so nothing is registered in the run registry). Background: `docs/build_log/mac_bigquery_check.md` (what the source, BigQuery, holds for Macs; its scripts are in `docs/build_log/_mac_check/`), `FRAME_V3.md`, `FRAME_V3B.md`, `DIRECT_V1.md`, `IMPROVE_V2.md` (I4 and section 6), `LINK_V2.md`, `FUNNEL_AND_HOURS.md`. An earlier contest `macs` (PLAN 4.6, the older predictor design: the same code on the Mac group) never ran at scale (STUDIES.md: `results/macs/winner.json` does not exist; OPEN_QUESTIONS.md: the real Mac frame was not built; only smoke runs of 26-27 Oct exist), so the project holds no Mac model result. Code: `docs/build_log/MAC_CHECK_V1_scripts/`; every table is in `reports/mac_check_v1/*.csv`.

## 0. The answer in short

- **Population.** The registry holds 47,592 Macs (41,062 active, 6,530 retired) = 10.8% of its 439,223 PCs; 43,724 of them sent readings in W16-W36. 38,922 of the active Macs (94.8%) have 7 or more reading days in the 43-day window of at least one Saturday W22-W36; 5.2% never do (retired Macs 45.1%; Windows active 6.8%). 15,012 Macs (31.5%) are tied to at least one ticket by the project's linking rules (serial, full name, text name; a short name adds 10 Macs), against 13.3% of Windows PCs.
- **Tables.** Of the 22 tables that feed frame_v3b, 12 hold Mac rows and 10 hold none (at most 4 Mac PCs and 168 rows in any of them, probably reused Windows host names): `system_events`, `hygiene`, `wifi`, `dhcp`, `drverr`, `gpu`, `drivers_presence_s1`, `drivers_changes_s1`, `drivers_changes_local`, `drivers_presence_local` (Windows event log, Wi-Fi, DHCP, GPU, disk-health checks, driver errors and every driver table). Of the 12 reading families, **7 have Mac rows** (battery, performance summary, network adapters, crashes, top processes, application performance, performance events) and **5 have none** (hygiene, Wi-Fi, DHCP, driver errors, GPU); the performance summary ends at W30 and feeds no input for Windows either, so 6 families can feed a Mac model. Of the groups, CORE and HISTORY are complete for Macs, EVENTS has the D3 events but not the Windows system events, NEW has 6 of the 12 families, PROFILE needs new Mac coding (the device role and the store flag are empty), and PRESENCE does not carry over (a Mac has 3.1 of the 100 application names on average, a Windows PC 78.9; no driver table has Macs).
- **Inputs.** Of the 924 inputs kept for Windows (A4), **432 (46.8%) have a Mac source that passes the frame's own empty-share and week rules as they are** (an upper bound: the constant and exact-copy rules need a built frame); 53 PROFILE one-hot columns would be recoded to Apple model identifiers and OS names (about 33 columns), 89 presence flags are almost constant on Macs, 350 are not available (Windows system events, hygiene, DHCP, GPU, driver errors, 18 performance-event columns, role, store flag, driver presence and change counts). A Mac model would have about 411 (A3r) to 460 (A4_noPRES: A3r plus history) inputs, 465 with the 5 presence flags that vary (A4). Of the 20 inputs with the largest gain in A3r, 9 have a Mac source (section 4.2).
- **Tickets.** Macs hold 13.3% of the 8-issue tickets in training (624 of 4,686), **17.2% in validation (310 of 1,798)** and 13.8% in W05-W21 (902 of 6,527), but only 10.8%, 9.9% and 6.4% of their hours: a Mac ticket is closed faster (median 0.93 h in validation against 1.59 h for Windows; mean 42.6 h against 82.2 h). The 7 left-out device issues add 791 Mac tickets in training and 452 in validation (17.0% of those tickets in validation). Per issue and block:

| issue | W05-W21: Mac / all tickets (share); Mac hours (share) | train W22-W31 | validation W32-W36 |
| :--- | ---: | ---: | ---: |
| Slow / unresponsive | 391 / 3,282 (11.9%); 22,865 h (5.3%) | 257 / 2,129 (12.1%); 20,210 h (12.9%) | 112 / 799 (14.0%); 6,012 h (13.3%) |
| Driver reinstall | 16 / 700 (2.3%); 852 h (0.7%) | 4 / 910 (0.4%); 348 h (0.8%) | 2 / 251 (0.8%); 3 h (0.0%) |
| Wi-Fi | 102 / 329 (31.0%); 23,572 h (31.2%) | 61 / 278 (21.9%); 3,572 h (15.1%) | 27 / 95 (28.4%); 969 h (11.0%) |
| Disk space / storage | 32 / 616 (5.2%); 316 h (0.6%) | 22 / 451 (4.9%); 1,734 h (6.7%) | 21 / 198 (10.6%); 292 h (2.8%) |
| Freezing / hanging | 120 / 425 (28.2%); 2,058 h (4.3%) | 99 / 260 (38.1%); 4,454 h (20.3%) | 47 / 154 (30.5%); 1,593 h (5.2%) |
| Crash / blue screen / restart | 63 / 550 (11.5%); 5,918 h (4.1%) | 44 / 263 (16.7%); 4,852 h (12.3%) | 18 / 108 (16.7%); 1,945 h (10.2%) |
| Boot / power | 131 / 500 (26.2%); 4,454 h (5.9%) | 106 / 311 (34.1%); 1,109 h (4.5%) | 70 / 158 (44.3%); 1,686 h (18.2%) |
| Battery / charger | 47 / 125 (37.6%); 904 h (14.5%) | 31 / 84 (36.9%); 336 h (33.2%) | 13 / 35 (37.1%); 446 h (35.5%) |
| **TOTAL of the 8 predicted** | 902 / 6,527 (13.8%); 60,941 h (6.4%) | 624 / 4,686 (13.3%); 36,614 h (10.8%) | 310 / 1,798 (17.2%); 12,946 h (9.9%) |

- **Readiness.** With the frame's own rules a Mac frame would have 11,340 training rows (540 cases, 54.0 per Saturday; 1,134 rows per week) and 12,954 validation rows (254 cases), against 71,631 and 65,943 for Windows (the same code reproduces every Windows count of `saturday_counts.csv` and FRAME_V3.md exactly). Training positives (PC-Saturdays) are Slow 227, Boot / power 94, Freezing 91, Wi-Fi 58, Crash 49, Battery 35, Disk 24, Driver reinstall 3; only Slow (101), Boot / power (51) and Freezing (44) have 30 or more validation positives (Windows: 7 of 8).
- **Build cost** (estimate, nothing was built): under 15 minutes of computing and about 26 MB of disk, one process at a time. The work is code: a Mac population, Mac profile coding, a decision on PRESENCE (section 4.4).
- **Recommendation: build a Mac model now, small and separate** (section 4.5): Macs only, no PRESENCE, the arms A1 / A2 / A3r / A4_noPRES on what Macs have; Slow, Boot / power and Freezing are measurable, Wi-Fi, Crash, Disk and Battery are indicative only, Driver reinstall cannot be modelled; Macs join the weekly list only if the Mac model beats the Mac profile-and-history baseline at the same alert count on W32-W36.

## 1. Population (item 1)

**Definitions.** Registry = `data/store/fleet/pcs.parquet` (one row per PC; 439,223 rows, the same count as the BigQuery check). Mac = registry exclusion `Mac` (active) or `Mac (retired)`; Windows = `in_population` (active 313,613 and retired 45,120, the frame's population); Other = the rest (virtual machines, other chassis, no profile). 'Reading days' = distinct telemetry days; 'eligible' = 7 or more reading days in the 43-day window ending the day before a Saturday S (W22-W36), the frame's rule; 'never 7 days' = not eligible at any Saturday W22-W36. The counts were checked against IMPROVE_V2 section 6 (section 5 below).

| group | PCs | with a serial | with a model | with an OS name | PCs with readings in W22-W36 | eligible at some Saturday | never 7 days | share never 7 days | no reading at all (W16-W36) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows active | 313,613 | 313,594 | 313,613 | 313,613 | 296,181 | 292,247 | 21,366 | 6.8% | 17,526 |
| Windows retired | 45,120 | 0 | 0 | 45,120 | 19,247 | 24,526 | 20,594 | 45.6% | 17,039 |
| Mac active | 41,062 | 41,058 | 41,062 | 41,062 | 39,648 | 38,922 | 2,140 | 5.2% | 1,372 |
| Mac retired | 6,530 | 0 | 0 | 6,530 | 2,827 | 3,588 | 2,942 | 45.1% | 2,496 |
| Other (7 groups) | 32,898 | 30,953 | 30,969 | 31,979 | 30,653 | 30,546 | 2,352 | 7.1% | 2,098 |

**How Macs are identified** (registry; `pop_mac_signals.csv`, `readiness_registry_fields.csv`). Active Macs: `operating_system` = `macOS` (41,017; 43 more carry the malformed variant `macOS)`), `manufacturer` = `Apple` (41,046), and `model` and `chassis_type` both hold the Apple model identifier (for example `Mac16,7`): 41,049 active Macs have a usable model, 60 distinct identifiers (Windows active: 476 model names); the 2 most common cover 50% of the active Macs and the 10 most common 94%. The OS name, the manufacturer and the model or chassis agree for 41,031 of 41,062 active Macs. **Retired Macs** keep only the OS name (5,909 `macOS`, 620 `macOS)`) and the chassis field (6,505 usable, the same Apple identifier): no manufacturer, no model and no serial, so a retired Mac can only be linked to tickets by name. No Windows PC has a Mac signal and no Mac has a Windows OS name; 2 registry PCs outside both groups carry all three Mac signals (class Other). The BigQuery check found the same marks in the source (`operating_system` `macOS`, `manufacturer` `Apple`, a model such as `Mac16,7`) and counted 43,736 Macs with a device row over 17 Apr-6 Sep (this registry: 47,592 Macs, 43,724 with readings in W16-W36), plus 29 short host names that carry both a macOS and a Windows name: the 4 registry Macs that have 42 days of rows in each Windows-only daily table below (168 rows) are probably of that kind, not Mac readings.

**Linked to tickets** (all tickets of the store opened before 12 Sep 2026, linked to a registry PC by the project's rules; P = the population of tickets whose PC has readings before the ticket and whose links do not conflict, the population of the whole project):

| class | registry PCs | PCs with readings | PCs tied to a ticket | share of registry | tickets tied | tickets in P | PCs in P | P tickets per 1,000 PCs with readings | share of P tickets | share of PCs with readings |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | 358,733 | 324,168 | 47,601 | 13.3% | 75,068 | 71,021 | 45,638 | 219.1 | 65.6% | 81.3% |
| Mac | 47,592 | 43,724 | 15,012 | 31.5% | 32,735 | 27,698 | 14,723 | 633.5 | 25.6% | 11.0% |
| Other | 32,898 | 30,800 | 5,444 | 16.5% | 10,021 | 9,597 | 5,244 | 311.6 | 8.9% | 7.7% |

By linking rule (a PC can be tied by more than one rule; `pop_ticket_links_by_rule.csv`, `pop_link_concentration.csv`):

| class | rule | PCs | tickets tied | most tickets on one PC | in P | in P, one of the 8 issues | in P, one of the 15 device issues |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mac | serial | 8,658 | 12,602 | 87 | 12,301 | 1,081 | 2,214 |
| Mac | full name | 7,464 | 12,400 | 412 | 11,849 | 587 | 1,765 |
| Mac | short name | 10 | 4,822 | 4,309 | 728 | 50 | 66 |
| Mac | text name | 2,246 | 2,911 | 22 | 2,820 | 118 | 312 |
| Windows | full name | 22,863 | 31,338 | 67 | 29,852 | 3,624 | 12,210 |
| Windows | text name | 21,128 | 27,592 | 19 | 26,259 | 4,014 | 7,023 |
| Windows | serial | 10,601 | 16,136 | 22 | 14,908 | 2,583 | 4,080 |
| Windows | short name | 1 | 2 | 2 | 2 | 0 | 0 |

Macs are 11.0% of the PCs that send readings but 25.6% of the P tickets: 633.5 P tickets per 1,000 PCs against 219.1 for Windows (2.9 times). Most of that surplus is tickets of no device issue: the 15 device issues are 99.6 against 71.9 tickets per 1,000 PCs with readings (1.4 times) and the 8 predicted issues 42.0 against 31.5 (1.3 times). The short-name rule ties 4,822 Mac tickets to 10 PCs (4,309 on one): short names of Macs are generic. It matters little for the 8 issues (50 of 1,836 Mac tickets, 2.7%), but a Mac-only label count could leave that rule out. The links are the project's (`LINK_V2.md`); nothing was re-linked here.

## 2. Table by table (item 2)

**Method.** For every daily table that feeds frame_v3b and every other Orion table held, the processed local table (`data/features/...`, `data/store/fleet/...`, `data/incoming/fleet_names/...`) was read with column and row filters (week files W16-W36 only), joined to the registry class, and summarised per class: **PCs covered** = PCs with a row in W22-W36; **days per PC** in W22-W36 (median; the period has 105 days, a weekly table has 15 weeks); **the share of the eligible PCs** of the class (7 or more telemetry days in the window) that also have 7 or more days in the table in the same 43-day window, mean over the 15 Saturdays W22-W36 (for a weekly table the presence week before the Saturday; for a change-day table the share with any change day); and the **fill** of every column used by the frame: the share of rows in W22-W36 with a usable value under the frame's own rule (-99999 and 99999 are no reading; battery health above 120 and cycles 65535 are no reading; a text value counts when it is not empty and not a marker such as `No Results`, `Sensor Error`, `Not Collected`, `N/A`, `TSE-Error`). 'Windows' is the registry population. The fill of every column is in `tables_frame_fill.csv` and `tables_other_fill.csv`; the coverage in `tables_frame_coverage.csv` and `tables_other_coverage.csv`.

### 2.1 The tables that feed frame_v3b

| table | group | Mac rows W22-W36 | Mac PCs covered | Windows PCs covered | median days (weeks) per PC, Mac / Windows | eligible PCs with 7+ days in the window, Mac / Windows | columns filled 50% or more, Mac / Windows | median column fill, Mac / Windows | Mac rows? |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `telemetry` | CORE | 3,808,709 | 42,475 | 315,428 | 105 / 105 | 100.0% / 100.0% | 13 / 13 of 13 | 100% / 100% | yes |
| `events` | EVENTS | 3,808,943 | 42,472 | 315,427 | 105 / 105 | 100.0% / 100.0% | 14 / 14 of 14 | 100% / 100% | yes |
| `system_events` | EVENTS | 168 | 4 | 315,428 | - / 105 | 0.0% / 100.0% | - / 35 of 35 | - / 100% | no Mac rows (a handful of PCs) |
| `battery` | NEW | 3,806,577 | 42,461 | 315,427 | 105 / 105 | 100.0% / 100.0% | 2 / 0 of 2 | 100% / 36% | yes |
| `hygiene` | NEW | 168 | 4 | 315,397 | - / 105 | 0.0% / 100.0% | - / 4 of 4 | - / 92% | no Mac rows (a handful of PCs) |
| `perf_summary` | NEW | 2,270,512 | 40,728 | 301,530 | 63 / 63 | 92.2% / 92.4% | 5 / 4 of 6 | 96% / 96% | partial (the table ends at W30) |
| `wifi` | NEW | 0 | 0 | 12,350 | - / 35 | 0.0% / 2.7% | - / 6 of 6 | - / 100% | no Mac rows |
| `netadapter` | NEW | 3,808,568 | 42,474 | 315,428 | 105 / 105 | 100.0% / 100.0% | 20 / 20 of 20 | 100% / 100% | yes |
| `dhcp` | NEW | 168 | 4 | 315,416 | - / 105 | 0.0% / 100.0% | - / 3 of 3 | - / 100% | no Mac rows (a handful of PCs) |
| `crash` | NEW | 3,808,570 | 42,475 | 315,418 | 105 / 105 | 100.0% / 100.0% | 3 / 3 of 4 | 100% / 100% | yes |
| `topproc` | NEW | 3,808,811 | 42,473 | 315,427 | 105 / 105 | 100.0% / 100.0% | 16 / 16 of 16 | 100% / 100% | yes |
| `appperf` | NEW | 3,808,656 | 42,474 | 315,425 | 105 / 105 | 100.0% / 100.0% | 11 / 11 of 11 | 87% / 96% | yes |
| `drverr` | NEW | 168 | 4 | 315,413 | - / 105 | 0.0% / 100.0% | - / 10 of 10 | - / 100% | no Mac rows (a handful of PCs) |
| `gpu` | NEW | 168 | 4 | 315,424 | - / 105 | 0.0% / 100.0% | - / 12 of 12 | - / 96% | no Mac rows (a handful of PCs) |
| `perfevent` | NEW | 3,772,382 | 42,474 | 315,299 | 104 / 104 | 100.0% / 99.9% | 5 / 2 of 12 | 17% / 6% | partial |
| `device_extra` | PROFILE | 3,807,748 | 42,474 | 315,409 | 105 / 105 | 100.0% / 100.0% | 19 / 25 of 39 | 0% / 99% | partial |
| `apps_presence` | PRESENCE | 618,710 | 44,754 | 331,668 | 15 / 15 | 97.8% / 97.2% (any row) | 1 / 1 of 1 | 100% / 100% | yes |
| `drivers_presence_s1` | PRESENCE | 25 | 4 | 296,667 | - / 9 | 0.0% / 64.1% (any row) | - / 1 of 1 | - / 100% | no Mac rows (a handful of PCs) |
| `apps_changes` | NEW (change counts) | 1,367,008 | 39,596 | 290,758 | 38 / 56 | 95.0% / 93.7% (any row) | 1 / 1 of 1 | 100% / 100% | yes |
| `drivers_changes_s1` | NEW (change counts) | 8 | 2 | 192,073 | - / 3 | 0.0% / 51.8% (any row) | - / 1 of 1 | - / 98% | no Mac rows (a handful of PCs) |
| `drivers_changes_local` | NEW (change counts) | 0 | 0 | 214,574 | - / 4 | 0.0% / 24.0% (any row) | - / 1 of 1 | - / 100% | no Mac rows |
| `drivers_presence_local` | PRESENCE | 0 | 0 | 291,123 | - / 6 | 0.0% / 32.0% (any row) | - / 5 of 5 | - / 100% | no Mac rows |

`-` = fewer than 100 Mac PCs (median days) or fewer than 1,000 Mac rows (fill): too few to say anything.

Sources (the processed Orion table the frame reads; week files W16-W36; keys `pc_key`, or `host` for the local tables):

| table | what it is | folder | unit |
| :--- | :--- | :--- | :--- |
| `telemetry` | fleet telemetry (13 readings) | `data/store/fleet/telemetry` | day |
| `events` | D3 events | `data/store/fleet/extra/d3_events__events_daily` | day |
| `system_events` | D3 system events (Windows event log) | `data/store/fleet/extra/d3_system_events__system_events_daily` | day |
| `battery` | battery health | `data/features/addon_tables/backfill_vpn1__battery_daily; data/features/addon_tables/orion_raw__battery_daily` | day |
| `hygiene` | disk health / hygiene checks | `data/features/addon_tables/backfill_vpn1__hygiene_daily; data/features/addon_tables/orion_raw__hygiene_daily` | day |
| `perf_summary` | performance summary | `data/features/backfill_vpn1_tables/device_performance_daily; data/features/backfill_vpn2_tables/device_performance_daily` | day |
| `wifi` | Wi-Fi (wireless rows only) | `data/features/backfill_vpn2_tables/wireless_rows_daily` | day |
| `netadapter` | network adapter (D3 aggregate) | `data/store/fleet/extra/d3_netadapter__netadapter_daily` | day |
| `dhcp` | DHCP | `data/features/backfill_vpn2_tables/dhcp_daily` | day |
| `crash` | application crashes | `data/features/backfill_vpn2_tables/crash_daily` | day |
| `topproc` | top processes | `data/features/backfill_vpn2_tables/top_process_metric_daily_detail` | day |
| `appperf` | application performance (D3 aggregate) | `data/store/fleet/extra/d3_app_perf__app_perf_daily` | day |
| `drverr` | driver errors | `data/features/backfill_vpn2_tables/driver_errors_daily` | day |
| `gpu` | GPU (D3 aggregate, from 16 Apr) | `data/store/fleet/extra/d3_gpu_disk__gpu_daily` | day |
| `perfevent` | performance events | `data/features/backfill_vpn2_tables/perf_event_daily` | day |
| `device_extra` | D3 device table (RAM, first seen, role; 42 columns) | `data/store/fleet/extra/d3_device_extra__device_extra_daily` | day |
| `apps_presence` | application presence flags, session 2 (PC and ISO week) | `data/features/backfill_vpn2_tables` | week |
| `drivers_presence_s1` | driver presence flags, session 1 (to W30) | `data/features/backfill_vpn1_tables` | week |
| `apps_changes` | application change days (a row = a day with a change) | `data/features/backfill_vpn2_tables` | day |
| `drivers_changes_s1` | driver change days, session 1 (to W30) | `data/features/backfill_vpn1_tables` | day |
| `drivers_changes_local` | driver change days, local table (W31 on, keyed by host) | `data/incoming/fleet_names` | day |
| `drivers_presence_local` | driver presence flags, local table (W31 on, keyed by host; flags r1..r100) | `data/incoming/fleet_names` | week |

Notes. (1) Where Macs have rows they report almost every day: telemetry has a median of 105 of the 105 days for Macs (a quarter of the Macs have 92 days or fewer) against 105 (104 for the lower quarter) for Windows; 97.1% of the Macs with readings are in the telemetry table in W22-W36. (2) The 10 tables without Mac rows are the local copies of the 7 source tables the BigQuery check found without Mac rows (driver errors, drivers, DHCP, GPU, hygiene checks, system events, wireless): the back-fill pull SQL had no operating-system filter, so the rows are missing at the source, not lost in the pulls. The 4 Mac PCs with 168 rows in five of them are the exception. (3) `perf_summary` ends at W30 for Macs and Windows alike and is dropped from frame_v3b for both. Per-table remarks:

- `perf_summary`: ends at W30 for Macs and Windows alike; no input of it is kept for Windows either.
- `device_extra`: about half of the columns are Windows fields (provisioning, RAM slots, BIOS and OS install ages, Windows 11, TPM) and are empty for Macs; `hardware_model` is filled for Macs only.
- `perfevent`: dense for Macs in 5 of 12 columns (rows, network latency, network outage, Wi-Fi signal, CPU).
- `apps_presence`: rows exist, but the 100 names are a Windows list (section 4.3); the table has more Macs than telemetry has (a presence row can exist for a Mac with no reading in W22-W36).
- `crash`: rows every day; as on Windows most carry a placeholder instead of a process name (BigQuery check).
- `system_events`: Windows event log: only 4 Mac PCs (42 days each); the other four daily Windows-only tables are the same.

### 2.2 Which columns are filled, Mac against Windows

Columns of the tables above where the fill differs by 20 points or more (tables with 1,000 or more Mac rows; every column is in `tables_frame_fill.csv`):

| table | column | Mac fill | Windows fill |
| :--- | :--- | ---: | ---: |
| `battery` | `bat_health_pct` | 99.7% | 36.4% |
| `battery` | `bat_cycles` | 99.7% | 36.4% |
| `perf_summary` | `memory_pressure_avg` | 98.3% | 0.0% |
| `perfevent` | `pe_wifisignal` | 83.2% | 7.0% |
| `perfevent` | `pe_cpu` | 64.4% | 4.0% |
| `perfevent` | `pe_netoutage` | 57.5% | 16.2% |
| `perfevent` | `pe_netlat` | 91.0% | 64.0% |
| `device_extra` | `provisioning_method` | 0.0% | 100.0% |
| `device_extra` | `provisioning_role` | 0.0% | 100.0% |
| `device_extra` | `bios_release_days_ago` | 0.0% | 100.0% |
| `device_extra` | `os_install_days_ago` | 0.0% | 100.0% |
| `device_extra` | `ram_slots_unused` | 0.0% | 99.0% |
| `device_extra` | `ram_slots_used` | 0.0% | 99.0% |
| `device_extra` | `ram_max_capacity_gb` | 0.0% | 97.0% |
| `device_extra` | `hardware_model` | 51.8% | 0.0% |
| `device_extra` | `last_reboot_days_ago` | 99.9% | 74.6% |

All other columns of these tables are within 20 points. Columns filled on Macs only (Mac 50% or more, Windows under 10%) and on Windows only (Windows 50% or more, Mac under 10%):

- `perf_summary`, Macs only: memory_pressure_avg.
- `perfevent`, Macs only: pe_wifisignal, pe_cpu.
- `device_extra`, Macs only: hardware_model.
- `device_extra`, Windows only: provisioning_method, provisioning_role, ram_slots_unused, ram_slots_used, ram_max_capacity_gb, os_install_days_ago, bios_release_days_ago.

The columns of the tables with no Mac rows are empty for Macs (4 PCs at most).

### 2.3 Every other Orion table held

| table | what it is | Mac rows W22-W36 | Mac PCs | Windows PCs | eligible PCs with any day in the window, Mac / Windows | Mac rows? |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `d3_app_perf_by_app` | application performance by named application (D3) | 3,808,656 | 42,474 | 315,425 | 100.0% / 100.0% | yes (columns filled 50% or more, Mac / Windows: 26 / 22 of 37) |
| `d3_driver_class` | driver classes and ages (D3) | 13 | 3 | 270,679 | 0.0% / 74.5% | no Mac rows (a handful of PCs) (columns filled 50% or more, Mac / Windows: - / 7 of 7) |
| `d3_disk_latency` | disk latency (D3, from W33) | 954,873 | 38,522 | 289,244 | 25.9% / 25.9% | partial: the table starts at W33 (4 weekly files); eligible PCs with 7 or more days in the window at W36, Mac / Windows: 98% / 98% (columns filled 50% or more, Mac / Windows: 10 / 10 of 10) |
| `d3_perf_category` | performance category scores (D3) | 3,808,485 | 42,470 | 19 | 100.0% / 19.3% | yes (columns filled 50% or more, Mac / Windows: 34 / 34 of 34) |
| `d3_perf_extra` | memory pressure and CPU extras (D3) | 3,808,530 | 42,473 | 315,428 | 100.0% / 100.0% | yes (columns filled 50% or more, Mac / Windows: 4 / 0 of 10) |
| `d3_storage_predictions` | storage risk predictions (D3, from W31) | 85,495 | 3,303 | 61,293 | 2.9% / 6.8% | partial: a list of the PCs flagged by the storage predictions (from W31), not a reading of every PC (columns filled 50% or more, Mac / Windows: 31 / 32 of 35) |
| `d3_slowness_predictions` | slowness predictions (D3, from W37) | - | - | - | - | not opened: dated after W36 |
| `d3_stability_predictions` | stability predictions (D3, from W37) | - | - | - | - | not opened: dated after W36 |
| `d3_remediation` | remediation actions (D3, from W29) | 547 | 279 | 574 | 0.1% / 0.0% | partial: a list of the PCs with a remediation action (from W29) (columns filled 50% or more, Mac / Windows: - / 19 of 20) |
| `d3_tanium_targets` | Tanium target lists (D3, from W32) | 5,489 | 638 | 3,113 | 0.4% / 0.3% | partial: a list of the PCs on a Tanium target list (from W32) (columns filled 50% or more, Mac / Windows: 3 / 3 of 3) |
| `d3_slowness_targets` | slowness Tanium targets (D3, from W37) | - | - | - | - | not opened: dated after W36 |
| `d3_stability_targets` | stability Tanium targets (D3, from W37) | - | - | - | - | not opened: dated after W36 |
| `d3_intune_cert` | Intune certificates (D3, from W42) | - | - | - | - | not opened: dated after W36 |
| `d3_user_profile` | user profiles (D3, from W42) | - | - | - | - | not opened: dated after W36 |
| `d3_users_all` | users per PC and week (D3; only counts of filled values are read) | 571,308 | 42,429 | 315,368 | 96.1% / 96.5% | yes (columns filled 50% or more, Mac / Windows: 3 / 3 of 3) |
| `vpn2_wireless_all_rows` | Wi-Fi daily, all wireless-table rows (session 2) | 168 | 4 | 315,427 | 0.0% / 100.0% | no Mac rows (a handful of PCs) (columns filled 50% or more, Mac / Windows: - / 3 of 6) |
| `vpn2_system_events` | system events daily, session-2 copy (W31 on) | 0 | 0 | 280,535 | 0.0% / 35.2% | no Mac rows (columns filled 50% or more, Mac / Windows: - / 5 of 7) |
| `vpn2_netadapter` | network adapter daily, session-2 copy (W31 on) | 1,538,064 | 39,321 | 294,310 | 39.1% / 39.1% | partial: the session-2 copy starts at W31 (6 weekly files); eligible PCs with 7 or more days in the window at W36, Mac / Windows: 100% / 100% (columns filled 50% or more, Mac / Windows: 4 / 5 of 5) |
| `vpn2_device_performance_tail` | performance summary, tail pull (W43-W44 only) | - | - | - | - | not opened: dated after W36 |
| `vpn2_event_details_tail` | event details, tail pull (W43-W44 only) | - | - | - | - | not opened: dated after W36 |
| `vpn2_device_daily_tail` | device table, tail pull (W43-W44 only) | - | - | - | - | not opened: dated after W36 |
| `vpn2_gpu_tail` | GPU, tail pull (W43-W44 only) | - | - | - | - | not opened: dated after W36 |
| `vpn2_application_performance_tail` | application performance, tail pull (W43-W44 only) | - | - | - | - | not opened: dated after W36 |
| `apps_snapshots_s2` | installed applications, snapshots, session 2 (name and version) | 0 | 0 | 0 | 0.0% / 0.0% | no Mac rows |
| `drivers_snapshots_s1` | driver snapshots, session 1 (name and version) | 0 | 0 | 0 | 0.0% / 0.0% | no Mac rows |
| `apps_snapshots_local` | installed applications, snapshots, local table (keyed by host) | 13,543,699 | 38,078 | 283,765 | 37.8% / 38.0% | partial: two snapshot days only in W16-W36 (27 Jul and 24 Aug), not a daily table (columns filled 50% or more, Mac / Windows: 2 / 2 of 2) |
| `drivers_snapshots_local` | driver snapshots, local table (keyed by host) | 0 | 0 | 286,755 | 0.0% / 38.5% | no Mac rows (columns filled 50% or more, Mac / Windows: - / 2 of 2) |
| `apps_changes_local` | application change days, local table (keyed by host) | 573,172 | 36,676 | 272,770 | 36.2% / 36.0% | partial: one local file that covers the later weeks only, a row only on a day with an application change; eligible PCs with 7 or more days in the window at W36, Mac / Windows: 86% / 88% (columns filled 50% or more, Mac / Windows: 1 / 1 of 1) |
| `apps_presence_local` | application presence flags, local table (keyed by host; r1..r100) | 225,949 | 38,848 | 289,962 | 32.2% / 32.0% | partial: one local file with 6 weekly flags per PC, the later weeks only; eligible PCs with 7 or more days in the window at W36, Mac / Windows: 97% / 97% (columns filled 50% or more, Mac / Windows: 5 / 5 of 5) |
| `drivers_ext_changes` | extra driver change days (session 2) | 0 | 0 | 0 | 0.0% / 0.0% | no Mac rows |
| `drivers_ext_presence` | extra driver presence flags (session 2) | 0 | 0 | 0 | 0.0% / 0.0% | no Mac rows |

`-` = fewer than 1,000 Mac rows: too few to give a fill.

Notes. (1) Daily Mac readings: `d3_app_perf_by_app`, `d3_perf_category`, `d3_perf_extra`, `d3_users_all`. Partial (flagged-PC lists, snapshots or tables that start late): `d3_disk_latency`, `d3_storage_predictions`, `d3_remediation`, `d3_tanium_targets`, `vpn2_netadapter`, `apps_snapshots_local`, `apps_changes_local`, `apps_presence_local`. No Mac rows (4 PCs at most): `d3_driver_class`, `vpn2_wireless_all_rows`, `vpn2_system_events`, `apps_snapshots_s2`, `drivers_snapshots_s1`, `drivers_snapshots_local`, `drivers_ext_changes`, `drivers_ext_presence`. (2) The 11 tables dated after W36 were not opened (the D3 slowness and stability predictions and targets from W37, the Intune certificates and user profiles from W42, the five tail pulls of W43-W44): the test and live weeks stay closed; the BigQuery check found 0 rows over 17 Apr-6 Sep, for any class, in the six D3 tables that start after the range. (3) `d3_storage_predictions`, `d3_remediation` and `d3_tanium_targets` are lists of flagged PCs, not daily readings: Macs appear on them (3,303, 279 and 638 PCs against 61,293, 574 and 3,113 Windows PCs). (4) `d3_perf_category` is Mac-only in practice (42,470 Macs, 19 Windows PCs; 34 columns, median fill 96.5% on Macs). (5) `apps_snapshots_s2` and `drivers_snapshots_s1` are single snapshots dated 13 Apr 2026, before the first window day (17 Apr): no row falls in W22-W36 for either class. The local application snapshots have two days inside W16-W36 (27 Jul and 24 Aug): 13,543,699 Mac rows (38,078 Macs; name filled 100.0%, version 94.2%; Windows version 99.2%); the local driver snapshots, the driver presence and driver change tables hold no Mac.

Columns of these tables that differ between the classes (tables with 1,000 or more Mac rows; filled on Macs only = Mac 50% or more and Windows under 10%; Windows only = the other way round):

- `d3_app_perf_by_app`, Windows only: `app_microsoft_defender_cpu`, `app_microsoft_defender_mem`, `app_trellix_cpu`, `app_trellix_mem`, `app_microsoft_edge_cpu`, `app_microsoft_edge_mem`.
- `d3_disk_latency`: no column differs in that way (columns filled 50% or more, Mac / Windows: 10 / 10 of 10).
- `d3_perf_category`: a Mac table in practice (42,470 Macs against 19 Windows PCs); 34 of its 34 columns are filled 50% or more on Macs (median 96.5%).
- `d3_perf_extra`, filled on Macs only: `memory_pressure_sample_count`, `memory_pressure_min`, `memory_pressure_max`, `memory_pressure_lookback_hours`.
- `d3_storage_predictions`, Windows only: `smart_days_in_window`.
- `d3_tanium_targets`: no column differs in that way (columns filled 50% or more, Mac / Windows: 3 / 3 of 3).
- `d3_users_all`: no column differs in that way (columns filled 50% or more, Mac / Windows: 3 / 3 of 3).
- `vpn2_netadapter`, Windows only: `na_speed_max`.
- `apps_snapshots_local`: no column differs in that way (columns filled 50% or more, Mac / Windows: 2 / 2 of 2).
- `apps_changes_local`: no column differs in that way (columns filled 50% or more, Mac / Windows: 1 / 1 of 1).
- `apps_presence_local`: no column differs in that way (columns filled 50% or more, Mac / Windows: 5 / 5 of 5).

Derived files that hold Macs (`tables_derived_index.csv`): `data/cases/sat_coverage_d6_*` (a Saturday coverage list of all classes: 45,857 Macs), `data/store/fleet/pcs_base.parquet` (the registry base: 41,062 active Macs) and the population P (35,108 Mac tickets on 17,116 PCs of 131,689 tickets over the whole store; 27,698 before 12 Sep). The frame files (`frame_R1*`, `eligible_all`, `rows_train`, `rows_validation`, the add-on frames, the frame_v3b inputs) hold Windows PCs only.

### 2.4 Which families and groups exist for Macs

| family or group | candidate inputs | kept for Windows | Mac source as is: of candidates / of kept | needs Mac recoding (candidates) | near-constant on Macs (candidates) | not available (candidates) | exists for Macs? | note |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :--- |
| CORE: fleet telemetry (13 readings) | 117 | 117 | 117 / 117 | 0 | 0 | 0 | yes | the 13 readings of CORE |
| EVENTS: D3 events | 42 | 42 | 42 / 42 | 0 | 0 | 0 | yes | D3 events |
| EVENTS: D3 system events (Windows event log) | 105 | 104 | 0 / 0 | 0 | 0 | 105 | no | Windows event log: no Mac rows |
| NEW 1: battery | 10 | 10 | 10 / 10 | 0 | 0 | 0 | yes | battery health filled on 99.7% of Mac rows against 36.4% of Windows rows (more than half of the Windows PCs are desktops) |
| NEW 2: disk hygiene | 20 | 20 | 0 / 0 | 0 | 0 | 20 | no | disk-health checks: Windows only |
| NEW 3: performance summary | 30 | 0 | 0 / 0 | 0 | 0 | 30 | no (table ends at W30) | the table ends at W30 for both classes and no input of it is kept for Windows |
| NEW 4: Wi-Fi | 30 | 0 | 0 / 0 | 0 | 0 | 30 | no | no Mac rows (the performance events carry a Wi-Fi signal count for Macs) |
| NEW 5: network adapters | 100 | 65 | 100 / 65 | 0 | 0 | 0 | yes | 2.2 rows per Mac-day against 4.0 for Windows (BigQuery check) |
| NEW 6: DHCP | 15 | 13 | 0 / 0 | 0 | 0 | 15 | no | Windows only |
| NEW 7: application crashes | 20 | 18 | 20 / 18 | 0 | 0 | 0 | yes | same placeholder rows as Windows |
| NEW 8: top processes | 80 | 46 | 80 / 46 | 0 | 0 | 0 | yes |  |
| NEW 9: application performance | 55 | 44 | 55 / 44 | 0 | 0 | 0 | yes |  |
| NEW 10: driver errors | 50 | 41 | 0 / 0 | 0 | 0 | 50 | no | Windows only |
| NEW 11: GPU | 60 | 50 | 0 / 0 | 0 | 0 | 60 | no | Windows only |
| NEW 12: performance events | 60 | 48 | 30 / 30 | 0 | 0 | 30 | partly | 30 of the 60 candidate columns are usable for Macs |
| NEW: application change counts | 3 | 3 | 3 / 3 | 0 | 0 | 0 | yes | change days exist for Macs |
| NEW: driver change counts | 3 | 3 | 0 / 0 | 0 | 0 | 3 | no | no driver tables for Macs |
| PRESENCE: 100 application flags | 100 | 96 | 5 / 5 | 0 | 93 | 2 | rows yes, names no | the 100 names are a Windows list: 3.1 of them present in a Mac PC-week on average, 78.9 on Windows |
| PRESENCE: 100 driver flags | 100 | 92 | 0 / 0 | 0 | 0 | 100 | no | no driver tables for Macs |
| PROFILE: registry and D3 device table | 65 | 63 | 3 / 3 | 54 | 0 | 8 | recode | model, OS, first seen and RAM exist for Macs; the role and the store flag do not |
| HISTORY: P tickets | 49 | 49 | 49 / 49 | 0 | 0 | 0 | yes | the same population P and the same linking as Windows |
| **all inputs** | 1,114 | 924 | 514 / 432 | 54 | 93 | 453 |  |  |

By group (inputs kept for Windows; `readiness_inputs_by_group.csv`, `tables_family_summary.csv`):

| group | candidates | kept for Windows | Mac source as is | to recode | near-constant | not available | exists for Macs? |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| CORE | 117 | 117 | 117 | 0 | 0 | 0 | yes: the 13 telemetry readings |
| EVENTS | 147 | 146 | 42 | 0 | 0 | 104 | partly: D3 events yes, Windows system events no |
| NEW | 536 | 361 | 216 | 0 | 0 | 145 | partly: 6 of the 12 families can feed inputs (battery, network adapters, crashes, top processes, application performance, performance events) and the application change counts; the performance summary ends at W30; hygiene, Wi-Fi, DHCP, driver errors, GPU and the driver change counts have no Mac rows |
| PRESENCE | 200 | 188 | 5 | 0 | 89 | 94 | no: the 100 application names are a Windows list, there are no driver tables |
| PROFILE | 65 | 63 | 3 | 53 | 0 | 7 | recode: model, manufacturer, chassis and OS one-hots need Mac values; the role columns and the store flag are empty for Macs |
| HISTORY | 49 | 49 | 49 | 0 | 0 | 0 | yes: tickets are linked for Macs as for Windows |

### 2.5 Columns filled under 50% on Macs (tables with Mac rows)

Mac fill / Windows fill; every other column of these tables is filled 50% or more on Macs.

- `telemetry`: all 13 columns are filled 50% or more on Macs.
- `events`: all 14 columns are filled 50% or more on Macs.
- `battery`: all 2 columns are filled 50% or more on Macs.
- `perf_summary` (1 of 6): `avg_cpu_queue_length` (0.0% / 0.0%).
- `netadapter`: all 20 columns are filled 50% or more on Macs.
- `crash` (1 of 4): `cr_max` (29.8% / 32.8%).
- `topproc`: all 16 columns are filled 50% or more on Macs.
- `appperf`: all 11 columns are filled 50% or more on Macs.
- `perfevent` (7 of 12): `pe_syscrash` (0.0% / 0.5%), `pe_boottime` (0.0% / 5.3%), `pe_logontime` (0.0% / 1.7%), `pe_mem` (0.1% / 17.1%), `pe_disklat` (0.1% / 0.3%), `pe_diskcap` (3.6% / 4.2%), `pe_appcrash` (29.8% / 32.8%).
- `device_extra` (20 of 39): `secure_boot_certificate_status` (0.0% / 0.0%), `tpm_present` (0.0% / 0.0%), `win11_tpm_compatible` (0.0% / 10.8%), `win11_secure_boot_compatible` (0.0% / 10.8%), `win11_processor_compatible` (0.0% / 10.8%), `win11_memory_compatible` (0.0% / 10.8%), `managed_by` (0.0% / 0.0%), `tpm_ready` (0.0% / 0.0%), `tpm_activated` (0.0% / 0.0%), `tpm_version` (0.0% / 0.0%), `tpm_enabled` (0.0% / 0.0%), `tpm_owned` (0.0% / 0.0%), `managed_reboot_days_ago` (0.0% / 5.3%), `ram_slots_unused` (0.0% / 99.0%), `ram_slots_used` (0.0% / 99.0%), `provisioning_role` (0.0% / 100.0%), `ram_max_capacity_gb` (0.0% / 97.0%), `os_install_days_ago` (0.0% / 100.0%), `bios_release_days_ago` (0.0% / 100.0%), `provisioning_method` (0.0% / 100.0%).
- `apps_presence`: its only column is filled 50% or more on Macs.
- `apps_changes`: its only column is filled 50% or more on Macs.

## 3. Tickets on Macs (item 3)

**Definitions** (those of `FUNNEL_AND_HOURS.md`). Tickets of the population P by the Saturday window of `opened`: W05-W21 (before the frame), train W22-W31, validation W32-W36; tickets opened before 12 Sep 2026 only. **Each ticket once**: a ticket that fits several issues is counted under the first in the order Slow, Driver reinstall, Wi-Fi, Disk, Freezing, Crash, Boot / power, Battery for the 8 predicted issues, then PC whole-unit, Monitor, Network, Component failure, PC offline, Windows OS issue, Memory (RAM) for the 7 left-out device issues; 'every issue it fits' counts a ticket under each issue (`tickets_by_block_issue_fits.csv`). **Hours** = resolved minus opened, no cap; a ticket with no resolved time has no hours. Class = the registry class of the PC the ticket is tied to. Every count equals FUNNEL_AND_HOURS (the 8 issues: 6,527 / 4,686 / 1,798 tickets; every issue and block, hours to 0.1; section 5).

### 3.1 Mac, Windows and the rest, W05-W36

| step | Mac tickets | Mac PCs | Windows tickets | Other | All | Mac share of tickets | Mac hours | All hours | Mac share of hours | median h Mac | median h Windows | mean h Mac | mean h Windows |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| d. population P (every issue and none) | 27,698 | 14,723 | 71,021 | 9,597 | 108,316 | 25.6% | 825,908 | 8,796,599 | 9.4% | 0.31 | 4.16 | 30.2 | 97.4 |
| e(i). device / hardware issues (8 + 7) | 4,357 | 3,651 | 23,313 | 1,356 | 29,026 | 15.0% | 172,450 | 2,848,983 | 6.1% | 0.48 | 10.58 | 40.1 | 106.8 |
| f.8 the 8 predicted issues (each ticket once) | 1,836 | 1,618 | 10,221 | 954 | 13,011 | 14.1% | 110,500 | 1,428,402 | 7.7% | 0.69 | 3.06 | 61.6 | 110.7 |
| f.7 the 7 left-out device issues (each ticket once) | 2,521 | 2,228 | 13,092 | 402 | 16,015 | 15.7% | 61,950 | 1,420,581 | 4.4% | 0.41 | 26.53 | 24.7 | 103.7 |

### 3.2 The 8 predicted issues and the 7 left-out device issues on Macs, per block (each ticket once)

Summary (Mac tickets / all tickets, Mac share; Mac hours, Mac share of hours):

| issue | W05-W21: Mac / all tickets (share); Mac hours (share) | train W22-W31 | validation W32-W36 |
| :--- | ---: | ---: | ---: |
| Slow / unresponsive | 391 / 3,282 (11.9%); 22,865 h (5.3%) | 257 / 2,129 (12.1%); 20,210 h (12.9%) | 112 / 799 (14.0%); 6,012 h (13.3%) |
| Driver reinstall | 16 / 700 (2.3%); 852 h (0.7%) | 4 / 910 (0.4%); 348 h (0.8%) | 2 / 251 (0.8%); 3 h (0.0%) |
| Wi-Fi | 102 / 329 (31.0%); 23,572 h (31.2%) | 61 / 278 (21.9%); 3,572 h (15.1%) | 27 / 95 (28.4%); 969 h (11.0%) |
| Disk space / storage | 32 / 616 (5.2%); 316 h (0.6%) | 22 / 451 (4.9%); 1,734 h (6.7%) | 21 / 198 (10.6%); 292 h (2.8%) |
| Freezing / hanging | 120 / 425 (28.2%); 2,058 h (4.3%) | 99 / 260 (38.1%); 4,454 h (20.3%) | 47 / 154 (30.5%); 1,593 h (5.2%) |
| Crash / blue screen / restart | 63 / 550 (11.5%); 5,918 h (4.1%) | 44 / 263 (16.7%); 4,852 h (12.3%) | 18 / 108 (16.7%); 1,945 h (10.2%) |
| Boot / power | 131 / 500 (26.2%); 4,454 h (5.9%) | 106 / 311 (34.1%); 1,109 h (4.5%) | 70 / 158 (44.3%); 1,686 h (18.2%) |
| Battery / charger | 47 / 125 (37.6%); 904 h (14.5%) | 31 / 84 (36.9%); 336 h (33.2%) | 13 / 35 (37.1%); 446 h (35.5%) |
| **TOTAL of the 8 predicted** | 902 / 6,527 (13.8%); 60,941 h (6.4%) | 624 / 4,686 (13.3%); 36,614 h (10.8%) | 310 / 1,798 (17.2%); 12,946 h (9.9%) |

| issue | W05-W21: Mac / all tickets (share); Mac hours (share) | train W22-W31 | validation W32-W36 |
| :--- | ---: | ---: | ---: |
| PC whole-unit / hardware replacement | 117 / 2,507 (4.7%); 3,718 h (0.7%) | 120 / 1,580 (7.6%); 828 h (0.3%) | 92 / 931 (9.9%); 286 h (0.2%) |
| Monitor / display / screen | 296 / 1,912 (15.5%); 11,267 h (8.9%) | 176 / 1,074 (16.4%); 3,778 h (6.3%) | 111 / 528 (21.0%); 2,544 h (13.5%) |
| Network connectivity | 717 / 1,563 (45.9%); 19,796 h (33.0%) | 374 / 1,032 (36.2%); 2,900 h (8.4%) | 162 / 455 (35.6%); 6,312 h (28.3%) |
| Component failure | 143 / 624 (22.9%); 5,417 h (11.1%) | 115 / 581 (19.8%); 643 h (3.5%) | 81 / 294 (27.6%); 3,229 h (33.2%) |
| PC offline | 1 / 1,260 (0.1%); 2 h (0.0%) | 1 / 676 (0.1%); 0 h (0.0%) | 0 / 346 (0.0%); 0 h (0.0%) |
| Windows OS issue | 2 / 242 (0.8%); 647 h (3.0%) | 2 / 292 (0.7%); 23 h (0.2%) | 5 / 100 (5.0%); 0 h (0.0%) |
| Memory (RAM) | 2 / 9 (22.2%); 6 h (0.1%) | 3 / 6 (50.0%); 550 h (79.3%) | 1 / 3 (33.3%); 3 h (0.4%) |
| **TOTAL of the 7 left out** | 1,278 / 8,117 (15.7%); 40,852 h (5.0%) | 791 / 5,241 (15.1%); 8,724 h (2.2%) | 452 / 2,657 (17.0%); 12,374 h (6.0%) |

Detail per block (with medians and means in hours, and the Mac tickets with no resolved time):

**W05-W21**

| issue | Mac tickets | all tickets | Mac share | Mac hours | all hours | Mac share of hours | median h Mac | median h Windows | mean h Mac | mean h Windows | Mac with no resolved time |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Slow / unresponsive | 391 | 3,282 | 11.9% | 22,865 | 431,329 | 5.3% | 0.46 | 4.51 | 59.5 | 118.8 | 7 |
| Driver reinstall | 16 | 700 | 2.3% | 852 | 127,010 | 0.7% | 0.10 | 9.09 | 56.8 | 193.6 | 1 |
| Wi-Fi | 102 | 329 | 31.0% | 23,572 | 75,527 | 31.2% | 49.25 | 24.51 | 243.0 | 242.1 | 5 |
| Disk space / storage | 32 | 616 | 5.2% | 316 | 50,999 | 0.6% | 0.39 | 20.01 | 10.2 | 63.5 | 1 |
| Freezing / hanging | 120 | 425 | 28.2% | 2,058 | 47,328 | 4.3% | 0.31 | 11.98 | 17.3 | 159.5 | 1 |
| Crash / blue screen / restart | 63 | 550 | 11.5% | 5,918 | 144,888 | 4.1% | 4.97 | 25.20 | 102.0 | 280.7 | 5 |
| Boot / power | 131 | 500 | 26.2% | 4,454 | 75,134 | 5.9% | 0.92 | 6.08 | 34.0 | 220.2 | 0 |
| Battery / charger | 47 | 125 | 37.6% | 904 | 6,242 | 14.5% | 0.30 | 0.63 | 25.1 | 73.1 | 11 |
| **TOTAL of the 8 predicted** | 902 | 6,527 | 13.8% | 60,941 | 958,456 | 6.4% | 0.60 | 6.39 | 70.0 | 149.0 | 31 |
| PC whole-unit / hardware replacement | 117 | 2,507 | 4.7% | 3,718 | 525,918 | 0.7% | 0.94 | 183.55 | 32.0 | 224.3 | 1 |
| Monitor / display / screen | 296 | 1,912 | 15.5% | 11,267 | 126,415 | 8.9% | 0.89 | 7.58 | 39.0 | 63.6 | 7 |
| Network connectivity | 717 | 1,563 | 45.9% | 19,796 | 59,936 | 33.0% | 0.29 | 0.86 | 27.6 | 38.1 | 1 |
| Component failure | 143 | 624 | 22.9% | 5,417 | 48,880 | 11.1% | 0.93 | 1.82 | 37.9 | 84.1 | 0 |
| PC offline | 1 | 1,260 | 0.1% | 2 | 33,891 | 0.0% | 1.72 | 5.24 | 1.7 | 32.4 | 0 |
| Windows OS issue | 2 | 242 | 0.8% | 647 | 21,363 | 3.0% | 323.58 | 18.16 | 323.6 | 88.2 | 0 |
| Memory (RAM) | 2 | 9 | 22.2% | 6 | 5,782 | 0.1% | 3.19 | 1,994.72 | 3.2 | 1,994.7 | 0 |
| **TOTAL of the 7 left out** | 1,278 | 8,117 | 15.7% | 40,852 | 822,186 | 5.0% | 0.39 | 32.65 | 32.2 | 116.8 | 9 |

**train W22-W31**

| issue | Mac tickets | all tickets | Mac share | Mac hours | all hours | Mac share of hours | median h Mac | median h Windows | mean h Mac | mean h Windows | Mac with no resolved time |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Slow / unresponsive | 257 | 2,129 | 12.1% | 20,210 | 156,640 | 12.9% | 0.69 | 1.13 | 78.6 | 65.3 | 0 |
| Driver reinstall | 4 | 910 | 0.4% | 348 | 45,151 | 0.8% | 76.15 | 0.86 | 86.9 | 49.0 | 0 |
| Wi-Fi | 61 | 278 | 21.9% | 3,572 | 23,640 | 15.1% | 2.60 | 23.69 | 62.7 | 92.2 | 4 |
| Disk space / storage | 22 | 451 | 4.9% | 1,734 | 25,932 | 6.7% | 1.03 | 6.21 | 78.8 | 43.3 | 0 |
| Freezing / hanging | 99 | 260 | 38.1% | 4,454 | 21,913 | 20.3% | 0.15 | 15.35 | 45.0 | 131.3 | 0 |
| Crash / blue screen / restart | 44 | 263 | 16.7% | 4,852 | 39,604 | 12.3% | 26.00 | 31.79 | 110.3 | 162.1 | 0 |
| Boot / power | 106 | 311 | 34.1% | 1,109 | 24,682 | 4.5% | 0.95 | 1.39 | 10.6 | 124.7 | 1 |
| Battery / charger | 31 | 84 | 36.9% | 336 | 1,010 | 33.2% | 0.65 | 0.54 | 11.2 | 12.7 | 1 |
| **TOTAL of the 8 predicted** | 624 | 4,686 | 13.3% | 36,614 | 338,572 | 10.8% | 0.77 | 1.64 | 59.2 | 70.3 | 6 |
| PC whole-unit / hardware replacement | 120 | 1,580 | 7.6% | 828 | 240,503 | 0.3% | 0.33 | 153.43 | 7.0 | 166.9 | 1 |
| Monitor / display / screen | 176 | 1,074 | 16.4% | 3,778 | 59,686 | 6.3% | 1.63 | 4.04 | 21.6 | 61.6 | 1 |
| Network connectivity | 374 | 1,032 | 36.2% | 2,900 | 34,695 | 8.4% | 0.27 | 0.64 | 7.8 | 46.7 | 2 |
| Component failure | 115 | 581 | 19.8% | 643 | 18,649 | 3.5% | 0.83 | 0.89 | 5.6 | 39.2 | 0 |
| PC offline | 1 | 676 | 0.1% | 0 | 24,403 | 0.0% | 0.45 | 17.21 | 0.5 | 41.2 | 0 |
| Windows OS issue | 2 | 292 | 0.7% | 23 | 12,186 | 0.2% | 11.51 | 2.30 | 11.5 | 42.7 | 0 |
| Memory (RAM) | 3 | 6 | 50.0% | 550 | 694 | 79.3% | 4.18 | 143.33 | 183.5 | 143.3 | 0 |
| **TOTAL of the 7 left out** | 791 | 5,241 | 15.1% | 8,724 | 390,815 | 2.2% | 0.45 | 20.79 | 11.1 | 88.8 | 4 |

**validation W32-W36**

| issue | Mac tickets | all tickets | Mac share | Mac hours | all hours | Mac share of hours | median h Mac | median h Windows | mean h Mac | mean h Windows | Mac with no resolved time |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Slow / unresponsive | 112 | 799 | 14.0% | 6,012 | 45,311 | 13.3% | 0.91 | 0.76 | 54.2 | 58.2 | 1 |
| Driver reinstall | 2 | 251 | 0.8% | 3 | 6,722 | 0.0% | 1.44 | 0.32 | 1.4 | 27.9 | 0 |
| Wi-Fi | 27 | 95 | 28.4% | 969 | 8,807 | 11.0% | 2.52 | 24.16 | 37.3 | 98.2 | 1 |
| Disk space / storage | 21 | 198 | 10.6% | 292 | 10,428 | 2.8% | 0.02 | 22.16 | 13.9 | 58.7 | 0 |
| Freezing / hanging | 47 | 154 | 30.5% | 1,593 | 30,565 | 5.2% | 0.11 | 44.54 | 34.6 | 286.9 | 1 |
| Crash / blue screen / restart | 18 | 108 | 16.7% | 1,945 | 18,998 | 10.2% | 15.64 | 148.78 | 108.1 | 218.6 | 0 |
| Boot / power | 70 | 158 | 44.3% | 1,686 | 9,288 | 18.2% | 1.89 | 2.31 | 25.2 | 94.1 | 3 |
| Battery / charger | 13 | 35 | 37.1% | 446 | 1,255 | 35.5% | 2.40 | 0.56 | 34.3 | 38.5 | 0 |
| **TOTAL of the 8 predicted** | 310 | 1,798 | 17.2% | 12,946 | 131,374 | 9.9% | 0.93 | 1.59 | 42.6 | 82.2 | 6 |
| PC whole-unit / hardware replacement | 92 | 931 | 9.9% | 286 | 137,412 | 0.2% | 0.05 | 165.44 | 3.1 | 170.0 | 0 |
| Monitor / display / screen | 111 | 528 | 21.0% | 2,544 | 18,908 | 13.5% | 2.14 | 4.18 | 22.9 | 41.4 | 0 |
| Network connectivity | 162 | 455 | 35.6% | 6,312 | 22,322 | 28.3% | 0.27 | 0.81 | 39.0 | 56.4 | 0 |
| Component failure | 81 | 294 | 27.6% | 3,229 | 9,739 | 33.2% | 0.35 | 0.72 | 39.9 | 30.7 | 0 |
| PC offline | 0 | 346 | 0.0% | 0 | 13,805 | 0.0% | - | 17.63 | - | 46.2 | 0 |
| Windows OS issue | 5 | 100 | 5.0% | 0 | 4,729 | 0.0% | 0.03 | 1.06 | 0.1 | 51.4 | 2 |
| Memory (RAM) | 1 | 3 | 33.3% | 3 | 665 | 0.4% | 2.80 | 661.75 | 2.8 | 661.8 | 0 |
| **TOTAL of the 7 left out** | 452 | 2,657 | 17.0% | 12,374 | 207,581 | 6.0% | 0.39 | 26.91 | 27.5 | 94.0 | 2 |

Reading. Mac tickets are 13% to 17% of the 8-issue tickets and 15% to 17% of the 7 left-out ones in every block; the shares are highest for Battery (37% to 38%), Boot / power (26% to 44%), Freezing (28% to 38%) and Wi-Fi (22% to 31%), lowest for Driver reinstall (0% to 2%) and Disk (5% to 11%). Hours are a smaller share than tickets (11% in training and 10% in validation against 13% and 17% of the tickets) because most Mac tickets close within an hour (median 0.77 h in training, 0.93 h in validation; over W05-W36 the Mac share is 7.7% of the 8-issue hours against 14.1% of the tickets). The Mac mean is below the Windows mean in every block for Freezing, Boot / power and Crash; for Slow it is not (Mac 79 h against Windows 65 h in training, 54 h against 58 h in validation). Among the 7 left-out issues Macs are 36% of the Network connectivity tickets in training but almost none of the PC offline tickets (1 of 676 in training, 0 of 346 in validation) and 0.2% to 0.7% of the PC whole-unit hours.

### 3.3 Mac active, Mac retired and how concentrated the tickets are

| block | group | 8-issue tickets | hours | 7 left-out tickets | hours |
| :--- | :--- | ---: | ---: | ---: | ---: |
| W05-W21 | Mac active | 818 | 58,736 | 1,103 | 34,316 |
| W05-W21 | Mac retired | 84 | 2,205 | 175 | 6,536 |
| train W22-W31 | Mac active | 599 | 36,480 | 754 | 8,484 |
| train W22-W31 | Mac retired | 25 | 134 | 37 | 240 |
| validation W32-W36 | Mac active | 301 | 12,871 | 451 | 12,373 |
| validation W32-W36 | Mac retired | 9 | 75 | 1 | 0 |

Tickets per PC among the 8-issue tickets (each once; counts only):

| class | block | tickets | PCs | most tickets on one PC | PCs with 3 or more | share on the 10 busiest PCs |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Mac | train W22-W31 | 624 | 585 | 6 | 6 | 5.3% |
| Mac | validation W32-W36 | 310 | 277 | 20 | 2 | 13.2% |
| Mac | W05-W21 | 902 | 805 | 37 | 6 | 7.6% |
| Windows | train W22-W31 | 3,763 | 3,280 | 7 | 82 | 1.4% |
| Windows | validation W32-W36 | 1,425 | 1,291 | 5 | 15 | 2.5% |
| Windows | W05-W21 | 5,033 | 4,474 | 5 | 76 | 0.9% |

One Mac PC carries 20 of the 310 validation tickets (and 37 of the 902 in W05-W21): a repeat caller or a mislinked name. In the frame a PC-Saturday is one row, and the busiest Mac PC has 3 case Saturdays in training and 2 in validation (Windows 5 and 3), so the label counts are not driven by a few PCs. The Mac retired tickets (25 in training, 9 in validation) have almost no readings: 10 of 25 in training and 0 of 9 in validation sit in an eligible PC-Saturday.

## 4. Readiness: could a Mac model be built from what we hold? (item 4)

**Replication.** The frame's row rules (`src/ew/issue_b2/rows.py`) were replicated on the registry and the telemetry day counts: eligible = 7 or more reading days in the 43-day window ending the day before the Saturday; label = a P ticket of the issue opened in [S, S+7); case = any of the 8; a PC with only excluded-issue tickets is dropped; healthy rows = 20 (training) or 50 (validation) times the cases of the same number of reading days, capped by the healthy PCs of that stratum. Run on the Windows population it reproduces `saturday_counts.csv` in every one of the 15 weeks (eligible PCs, cases, excluded-only, positives of the 8 issues), the 4,319,176 eligible PC-Saturdays and the totals of 71,631 and 65,943 rows (section 5). The same code on Macs gives the numbers below.

### 4.1 Rows per week, cases and positives

| group | block | eligible PCs per Saturday | cases | cases per Saturday (mean) | min-max | healthy rows kept | rows | rows per Saturday (mean) | min-max | cases per 1,000 eligible PC-Saturdays | distinct case PCs | most case Saturdays on one PC | cases on the 10 busiest PCs |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | train W22-W31 | 287,308 | 3,411 | 341.1 | 259-511 | 68,220 | 71,631 | 7,163 | 5,439-10,731 | 1.19 | 3,107 | 5 | 1.3% |
| Windows | validation W32-W36 | 289,218 | 1,293 | 258.6 | 230-287 | 64,650 | 65,943 | 13,189 | 11,730-14,637 | 0.89 | 1,234 | 3 | 1.9% |
| Mac (active + retired) | train W22-W31 | 37,943 | 540 | 54.0 | 41-66 | 10,800 | 11,340 | 1,134 | 861-1,386 | 1.42 | 525 | 3 | 4.1% |
| Mac (active + retired) | validation W32-W36 | 38,439 | 254 | 50.8 | 46-60 | 12,700 | 12,954 | 2,591 | 2,346-3,060 | 1.32 | 249 | 2 | 5.9% |
| Mac active | train W22-W31 | 35,464 | 530 | 53.0 | 39-66 | 10,600 | 11,130 | 1,113 | 819-1,386 | 1.49 | 515 | 3 | 4.2% |
| Mac active | validation W32-W36 | 37,924 | 254 | 50.8 | 46-60 | 12,691 | 12,945 | 2,589 | 2,346-3,060 | 1.34 | 249 | 2 | 5.9% |
| Mac retired | train W22-W31 | 2,478 | 10 | 1.0 | 0-2 | 200 | 210 | 21 | 0-42 | 0.40 | 10 | 1 | 100.0% |
| Mac retired | validation W32-W36 | 644 | 0 | 0.0 | 0-0 | 0 | 0 | 0 | 0-0 | 0.00 | 0 | 0 | - |

Per Saturday for Macs (active and retired; `readiness_saturday_counts.csv` has every group):

| week | block | eligible Macs | cases | healthy rows | rows | Slow | Freezing | Crash | Boot / power | Disk | Driver reinstall | Wi-Fi | Battery |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-W22 | train | 37,554 | 45 | 900 | 945 | 15 | 5 | 3 | 12 | 3 | 0 | 8 | 1 |
| 2026-W23 | train | 37,729 | 59 | 1,180 | 1,239 | 28 | 9 | 3 | 13 | 1 | 0 | 5 | 4 |
| 2026-W24 | train | 37,846 | 58 | 1,160 | 1,218 | 21 | 6 | 5 | 12 | 2 | 0 | 7 | 7 |
| 2026-W25 | train | 37,913 | 65 | 1,300 | 1,365 | 31 | 10 | 7 | 8 | 4 | 0 | 9 | 3 |
| 2026-W26 | train | 37,934 | 49 | 980 | 1,029 | 21 | 10 | 5 | 11 | 0 | 0 | 4 | 2 |
| 2026-W27 | train | 37,938 | 41 | 820 | 861 | 20 | 7 | 5 | 5 | 2 | 0 | 1 | 6 |
| 2026-W28 | train | 37,873 | 57 | 1,140 | 1,197 | 17 | 11 | 9 | 14 | 0 | 2 | 4 | 4 |
| 2026-W29 | train | 38,048 | 53 | 1,060 | 1,113 | 24 | 12 | 6 | 5 | 4 | 0 | 7 | 1 |
| 2026-W30 | train | 38,279 | 47 | 940 | 987 | 25 | 8 | 3 | 6 | 2 | 0 | 7 | 2 |
| 2026-W31 | train | 38,312 | 66 | 1,320 | 1,386 | 25 | 13 | 3 | 8 | 6 | 1 | 6 | 5 |
| 2026-W32 | validation | 38,375 | 51 | 2,550 | 2,601 | 26 | 10 | 5 | 6 | 2 | 0 | 4 | 4 |
| 2026-W33 | validation | 38,480 | 46 | 2,300 | 2,346 | 17 | 12 | 2 | 8 | 7 | 0 | 1 | 2 |
| 2026-W34 | validation | 38,537 | 51 | 2,550 | 2,601 | 16 | 11 | 4 | 14 | 0 | 0 | 6 | 3 |
| 2026-W35 | validation | 38,444 | 60 | 3,000 | 3,060 | 21 | 8 | 5 | 13 | 2 | 1 | 10 | 2 |
| 2026-W36 | validation | 38,361 | 46 | 2,300 | 2,346 | 21 | 3 | 3 | 10 | 9 | 1 | 1 | 2 |

Mac training rows per week: 1,134 on average (861 to 1,386), of which 54.0 cases (41 to 66); validation 2,591 rows a week (2,346 to 3,060), of which 50.8 cases (46 to 60) and 50 healthy rows per case. Windows has 7,163 and 13,189. The Mac fleet that reports grows during the period (eligible active Macs: 34,123 in W22, 38,361 in W36). Mac cases are 15.8% (training) and 19.6% (validation) of the Windows cases, from 13.2% and 13.3% of the eligible PC-Saturdays: Macs have more cases per eligible PC (1.42 and 1.32 per 1,000 against 1.19 and 0.89). The healthy supply is not a limit: with active and retired Macs together no stratum is short; with active Macs only 9 of the 12,700 validation healthy rows are missing. Retired Macs add 10 cases in training and 0 in validation: in practice the frame is the active Macs.

Positives per issue (PC-Saturdays with a ticket of the issue in [S, S+7); an issue can share a Saturday with another; `readiness_positives_by_issue.csv`):

| issue | Mac training positives | distinct PCs | Mac validation positives | distinct PCs | 30 or more in validation (Mac) | Windows training | Windows validation | 30 or more (Windows) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Slow / unresponsive | 227 | 224 | 101 | 101 | yes | 1,577 | 614 | yes |
| Freezing / hanging | 91 | 90 | 44 | 44 | yes | 262 | 150 | yes |
| Crash / blue screen / restart | 49 | 48 | 19 | 19 | **no** | 273 | 106 | yes |
| Boot / power | 94 | 92 | 51 | 48 | yes | 223 | 94 | yes |
| Disk space / storage | 24 | 23 | 20 | 20 | **no** | 379 | 169 | yes |
| Driver reinstall | 3 | 3 | 2 | 2 | **no** | 843 | 215 | yes |
| Wi-Fi | 58 | 58 | 22 | 21 | **no** | 559 | 67 | yes |
| Battery / charger | 35 | 33 | 13 | 13 | **no** | 54 | 24 | no |

The frame flags an issue whose validation count is under 30 as not reliable (`min_positives` 30, `flag_under_30_tickets` in the measures). For Macs 5 of the 8 are under it (Crash / blue screen / restart, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger), for Windows 1 (Battery / charger). The training skip rule of the direct model is fewer than 3 positives or fewer than 3 negatives, so Driver reinstall (3 training positives) would be fitted on the edge and should not be offered. Each of the five out-of-fold folds (two weeks) holds about a fifth of the training positives, so the isotonic calibration of a Mac issue with 50 positives rests on about 10 per fold. A 95% interval for a caught share of 50% is about plus or minus 6 points on the 254 Mac validation cases (Windows 1,293: 3 points), 10 points for Slow (101), 15 for Freezing (44), 21 for Wi-Fi (22) (normal approximation, a single share; a difference between two lists on the same cases is tighter).

Mac tickets that would still have no row (the PC-Saturday has fewer than 7 reading days), 8 issues, each ticket once:

| class | block | tickets | in an eligible cell | share | no cell: 1-6 days | no cell: no reading | distinct PC-Saturday cells (= case rows) | hours | hours in a cell |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Windows | train W22-W31 | 3,763 | 3,570 | 94.9% | 98 | 95 | 3,411 | 262,025 | 247,950 |
| Windows | validation W32-W36 | 1,425 | 1,359 | 95.4% | 42 | 24 | 1,293 | 113,544 | 108,181 |
| Mac (active + retired) | train W22-W31 | 624 | 554 | 88.8% | 55 | 15 | 540 | 36,614 | 31,157 |
| Mac (active + retired) | validation W32-W36 | 310 | 257 | 82.9% | 29 | 24 | 254 | 12,946 | 11,693 |
| Mac active | train W22-W31 | 599 | 544 | 90.8% | 52 | 3 | 530 | 36,480 | 31,128 |
| Mac active | validation W32-W36 | 301 | 257 | 85.4% | 29 | 15 | 254 | 12,871 | 11,693 |
| Mac retired | train W22-W31 | 25 | 10 | 40.0% | 3 | 12 | 10 | 134 | 29 |
| Mac retired | validation W32-W36 | 9 | 0 | 0.0% | 0 | 9 | 0 | 75 | 0 |

A Mac frame would give a row to 83% of the Mac validation tickets (89% in training) against 95% for Windows: 53 of the 310 validation tickets stay unscored (29 on PC-Saturdays with 1 to 6 reading days, 24 with none, 9 of them on retired Macs), the same kind of loss that I4 of IMPROVE_V2 addresses for Windows (66 of 1,425: 58 PCs seen before the Saturday with 0 to 6 reading days that I4 scores and 8 first seen after it or never). Today none of the 310 Mac validation tickets has a row.

### 4.2 Inputs available per family

Section 2.4 gives the count per family. The frame's input rules were applied to the Mac figures of step 2 as far as counts allow: not more than 90% empty (the share of eligible Macs with a value in the window, mean of W22, W27, W32, W36, must be 10% or more), a value in every week W16-W36, some value at all. The same lookup on the Windows figures passes 615 of the 618 reading inputs the frame kept and rejects 72 of the 176 it dropped (the others were dropped for being constant or an exact copy, which the counts cannot show), so the Mac numbers are an upper bound. The 190 inputs dropped for Windows were not re-screened for Macs (82 of them have a Mac source).

What a Mac model would be built on (inputs kept for Windows that have a Mac source): CORE 117 (all 13 telemetry readings), EVENTS 42 (D3 events), NEW 216 (battery 10, network adapters 65, crashes 18, top processes 46, application performance 44, performance events 30, application change counts 3), HISTORY 49, and the PROFILE inputs: 3 as they are (first seen, RAM, battery flag) and 53 one-hot columns to recode (model, manufacturer, chassis, OS: the registry has the Apple model identifier for 41,049 active Macs, one manufacturer and 3 OS names, so about 33 model and OS columns would replace them); the device role is empty for every Mac (6 role columns would be constant) and the store flag comes from the role: not available. PRESENCE: 5 of the 96 kept application flags have any variation worth using on Macs (3 names present in half of the PC-weeks or more, 5 in 1% or more), 89 are near-constant (present in under 1% of Mac PC-weeks) and the 92 driver flags have no Mac. That is about 411 (A3r) to 460 (A4_noPRES) inputs, 465 with those flags (A4), against 687 and 924 for Windows. Sources that hold Mac rows and that frame_v3b does not use: `d3_perf_category` (34 columns, Mac-only in practice), `hardware_model` of `device_extra` (51.8% filled on Macs), the four memory-pressure columns of `d3_perf_extra`, and the D3 tables `d3_disk_latency` (from W33), `d3_app_perf_by_app` and `d3_users_all` (section 2.3).

Of the 20 inputs with the largest gain in A3r (`DIRECT_V1.md`, top-20 table), **9 have a Mac source** (disk-capacity events, disk used, battery-health days, the battery flag, RAM, network-latency events and spread, application CPU rows, top-process load) and **11 do not**: Windows system events 219 and 7026 (4 inputs), hygiene disk errors (2), DHCP interfaces, GPU count, the device role, the store flag, and the disk-capacity day count of the performance events (only 7.6% of eligible Macs have a value). So Disk, Battery and Slow keep some of their best Windows signals, Driver reinstall (system events 7026 and 219, driver presence) loses its main ones, and Wi-Fi has no Windows Wi-Fi input to lose (all 30 were dropped for Windows).

### 4.3 PRESENCE does not carry over

The 100 application names are the most common names of the fleet, in practice a Windows list. For the presence weeks before the Saturdays W22, W27, W32 and W36 (164,017 Mac and 1,233,723 Windows PC-weeks with a row): a Mac has a median of 3 of the 100 names present (mean 3.1), a Windows PC 86 (mean 78.9); 163,986 of 164,017 Mac PC-weeks have fewer than 10 names; 5 names are present in 1% of Mac PC-weeks or more (3 in half or more, 2 in over 99%), 2 never. The driver presence tables hold no Mac PC at all. A Mac list would have to be rebuilt from the 13.5 million Mac rows of the local application snapshots (two snapshots in range, 27 Jul and 24 Aug) or from daily installed-application pulls (not held, would need the VPN); the frame design already has arms without PRESENCE (A3r, A4_noPRES), and on Windows the flags did not help overall (`DIRECT_V1.md`: A3 1,161 against A3r 1,162 tickets in the top 3; in A4 they carry a large share of the gain for Driver reinstall, an issue Macs cannot model anyway), so the first Mac model can leave them out.

### 4.4 Time and disk to build a Mac frame and a Mac direct model (estimate, not built)

Same design: 43-day window, weekly Saturday, gap 1, XGBoost per issue (learning rate 0.03, depth 3, 200 rounds), one full fit and five out-of-fold fits per issue, isotonic calibration. This Mac: 12 CPUs, 38.65 GB RAM.

| step | Windows reference | scale used | Mac estimate | basis |
| :--- | :--- | :--- | :--- | :--- |
| Frame, rows stage (eligible PC-Saturdays, labels, case and healthy rows) | the same logic run here for all PCs: 2.7 s (readiness_timing.csv); `ew.frame_v3 rows 1` only copies the rows | Macs only: 24,294 rows against 137,574 | under 10 s | measured here for all PCs |
| Frame, inputs stage (the 43-day windows read from the daily tables) | about 2 minutes for 137,574 rows (`ew.frame_v3 inputs 1`, FRAME_V3.md); a plain pass over the 22 frame tables for all PCs took 166 s here (step 2) | rows x 0.177; the week files hold every PC, so the reading cost stays close to Windows; about 465 inputs instead of 1,114 candidates | 1 to 2 minutes for the tables that exist | FRAME_V3.md and step 2 timing |
| Frame, Mac-specific pieces that do not exist yet | PROFILE one-hots (30 models, manufacturers, chassis, roles, Windows versions), the top-process caps from training rows, the top-100 application and driver lists | Apple model identifiers (about 30 + other), OS names, caps from Mac training rows, no PRESENCE | code, not compute: seconds each to run | section 4.2 |
| Frame, disk | 247 MiB for gap 1 (train and validation inputs, raw and week-standardised, eligible_all 28 MB); `FRAME_V3B.md`: about 250 MB | (247 - 28) x rows 0.177 x inputs 465/1,114, plus eligible_all x 0.132 | about 20 MB | du of results/frame_v3b/frame/gap1 |
| Direct model, A1 + A2 + A3r + A4_noPRES (XGBoost per issue: 1 full fit + 5 out-of-fold fits, 8 issues, isotonic calibration) | A1 19.5 s, A2 16.3 s, A3r 243.8 s, A4 288.3 s (one process, seed 0): about 0.31 s per input at 71,631 rows | inputs 411-460 for A3r-A4_noPRES, 11,340 training rows (15.8% of 71,631) | about 50 s for the four arms by scaling; allow 2 to 5 minutes with calibration and writing | results/runs/index.parquet (fit_seconds, n_inputs), arms table below |
| Direct model, report (measures with intervals, per-issue tables) | not timed here | Mac validation rows 12,954 against 65,943 | under 5 minutes | scales with validation rows |
| Direct model, disk | results/direct_v1 17 MB for two arms (A3r, A4) with their validation scores; the run registry is 199 MB for all runs | rows x 0.177 | about 1.5 MB per arm | du of results/direct_v1 |
| Both together |  |  | under 15 minutes of computing and about 26 MB of disk, one process at a time; no VPN and no new pull; the Windows frame fitted in this Mac's 38.65 GB of memory and this one has 17.7% of its rows |  |
| Pooled alternative: Windows and Mac rows in one frame (Mac flag as an input) | frame 247 MiB, A4 288.3 s | rows x 1.18 | A4 about 334 s, frame about 291 MiB; the median imputer of the direct pipeline would fill the Windows-only inputs of Mac rows with Windows medians, so they would have to be flagged first | linear in rows |

Direct arms (Mac inputs = the kept Windows inputs with a Mac source, plus about 33 Apple-model and OS columns in PROFILE; fit seconds = the Windows fit seconds x Mac inputs / Windows inputs x Mac training rows / 71,631):

| arm | Windows inputs | Windows fit seconds | Mac inputs (estimate) | Mac training rows | Mac fit seconds (scaled) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| A1 | 63 | 19.5 | 36 | 11,340 | 1.8 |
| A2 | 49 | 16.3 | 49 | 11,340 | 2.6 |
| A3_noNEW | 514 | 143.2 | 200 | 11,340 | 8.8 |
| A3r | 687 | 243.8 | 411 | 11,340 | 23.1 |
| A3 | 875 | 279.0 | 416 | 11,340 | 21.0 |
| A4 | 924 | 288.3 | 465 | 11,340 | 23.0 |
| A4_noPRES | 736 | - | 460 | 11,340 | 22.7 |

The Windows fit takes about 0.31 s per input at 71,631 rows (0.28 to 0.36 s over the six registered runs, `results/runs/index.parquet`); Mac training has 15.8% of the rows. A4_noPRES (A3r plus history) has no registered Windows run (736 inputs): its Mac seconds are scaled from the seconds per input of A4. The scaling is linear in rows and inputs; the real time has a fixed part (isotonic calibration, writing, reports), hence the allowance. Computing is not the constraint: the free disk is above 32 GB against the 22 GB floor and the step-2 scan of every frame table needed a few hundred MB of temporary files.

### 4.5 Recommendation

**Build a Mac model now, as a small separate step** (frame and direct model for the Macs, same rules and settings, new names so nothing of the Windows results is touched), for these reasons:

1. Macs are the largest block of 8-issue tickets the early warning cannot see: 310 of the 439 validation tickets with no frame row (301 on active Macs, 9 on retired; IMPROVE_V2 section 6), 17% of the validation tickets and 10% of their hours.
2. Everything needed is already on this Mac: 6 reading families, CORE, D3 events, battery (better filled than for Windows), HISTORY and a profile, for the 94.8% of active Macs that are eligible at some Saturday; no pull and no VPN. The compute is minutes and the disk under 100 MB.
3. The Windows results say that the profile and the history carry much of the signal (`DIRECT_V1.md`: at 1% of the PCs A4 catches 257 tickets against 184 for the profile alone and 196 for the history alone), and both exist for Macs.
4. The Mac signal is not thin: 1.42 and 1.32 cases per 1,000 eligible PC-Saturdays against 1.19 and 0.89 for Windows, about 54 cases a week.

Scope and limits to fix before the build (what the numbers above set):

- **Population:** the Mac rule of the frame: registry Macs, 7 reading days in 43; retired Macs add 10 cases in training and none in validation, so in practice the active Macs (an owner decision whether to keep the retired ones for symmetry with Windows).
- **Inputs:** CORE, EVENTS (D3 events only), NEW (6 families and the application change counts), HISTORY and a Mac PROFILE (Apple model identifier top 30 + other, OS name); **no PRESENCE** at first (3 of 100 names present), no Windows-only family. Arms: A1 (profile), A2 (history), A3r and A4_noPRES (A3r plus history), the set names of `configs/input_sets.yaml` (direct_v1 registered A3r and A4; A4_noPRES is defined there but has no registered run); about 411 to 460 inputs.
- **Issues:** Slow (101 validation positives), Boot / power (51) and Freezing (44) can be measured; Wi-Fi (22), Crash (19), Disk (20) and Battery (13) are under the frame's 30 and would be reported as indicative only; **Driver reinstall (3 training and 2 validation positives) cannot be modelled** and should not be offered for Macs.
- **Coverage:** 53 of the 310 Mac validation tickets would still have no row; a low-reading row as in I4 would recover the 29 with 1 to 6 days.
- **Adoption rule** (the one used for Windows): the Mac list must beat the Mac profile-and-history baseline (A1, A2, hardware-model risk) at the same alert count on W32-W36, with the same measures and 95% intervals as direct_v1 (tickets and hours in the top 3 and caught at 1% and 5% of the Macs); the test weeks are scored once, at the end. If it does not, Macs stay on a hardware-model list (the 2 most common models cover 50% of the Macs).
- **Not tested here:** whether a Windows model could score Macs (it cannot as built: PROFILE, PRESENCE and the Windows system events are missing), and a **pooled** frame with a Mac flag (+17.7% rows, same compute; a second arm worth trying because the shared families would learn from the Windows cases, with the Windows-only inputs flagged as missing instead of imputed).

**Why not later or leave Macs out.** Later buys nothing: the Mac weeks accumulate at about 51 cases a week, and it is the frame code that is missing, not data. Out of scope would leave 17% of the validation tickets unseen at a cost of minutes of computing. The argument for waiting is that Mac tickets are short (median 0.93 h; 10% of the hours), so the hours an alert can save are smaller than the ticket count suggests, and that only three issues can be measured; neither makes the first step expensive, and the adoption rule above answers both.

**Decisions that are the owner's:** (1) Mac active only, or active and retired as for Windows; (2) leave PRESENCE out for Macs, or rebuild a Mac application list from the snapshots; (3) report the four issues under 30 validation positives as indicative, or drop them; (4) run the pooled arm as well; (5) whether a Mac list is shown beside the Windows weekly list or merged into it.

## 5. Checks

Every replication reproduces the earlier document it is compared with (`pop_checks.csv`, `tickets_checks.csv`, `readiness_checks.csv`): population (step 1): 17 of 17 equal; tickets (step 3): 67 of 67 equal; readiness (step 4): 22 of 22 equal. They include: the registry rows (439,223), the Mac and Windows groups (41,062; 6,530; 313,613; 45,120), the never-7-days and no-reading counts of IMPROVE_V2 section 6 for those four groups, the 141,739 tied tickets, the 131,689 and 108,316 tickets of P, the tickets and hours of every issue and block of FUNNEL_AND_HOURS (15 issues x 3 blocks), and for Windows every weekly count of `saturday_counts.csv`, the 4,319,176 eligible PC-Saturdays, the 71,631 and 65,943 rows and the 439 = 310 Mac + 63 Other + 66 Windows validation tickets with no frame row.

**Privacy.** No script of this step selects a ticket number, a ticket text or a user name (`s3_tickets.py` reads only the PC key, the opened and resolved times and the issue flags of the population P; the user table is read for counts of filled values only); the registry key and the host name stay in memory and `common.write_csv` refuses identifier column names. Before closing, every new text file of this step (this document, `reports/mac_check_v1/*`, the scripts) and the files of the BigQuery check (145 files in all) were also searched for any registry key, host name or serial (about 1.27 million values of 6 or more characters) and for ticket-like numbers, e-mail addresses, user paths and IP addresses: no hit.

## 6. What this check did not do

- It read the processed local tables, not the raw pulls; the BigQuery check shows that the pull SQL had no operating-system filter and that the source holds no Mac rows in the seven Windows-only tables, so the raw files cannot hold more.
- Input availability for Macs applies the frame's empty-share, week and some-value rules to counts; the constant and exact-copy rules need the built frame, so the count of inputs is an upper bound. No Mac frame or model was built, so nothing here says how well a Mac model would do.
- The tables dated after W36 were not opened (test and live weeks) and the tickets opened from 12 Sep were not read.
- Ticket links are those of the project. Mac names are shorter and more generic (the short-name rule ties 4,822 tickets to 10 Macs), so a Mac label may carry more noise than a Windows one: the 8-issue tickets by link rule are 1,081 serial, 587 full name, 118 text name, 50 short name.
- The time and disk figures are scaled from the registered Windows runs and a measured scan, not measured on a Mac build.

## 7. Files

`reports/mac_check_v1/` (aggregate counts only; `README.md` lists them): `pop_all_tickets.csv`, `pop_checks.csv`, `pop_link_concentration.csv`, `pop_mac_signals.csv`, `pop_p_rule_match.csv`, `pop_registry_groups.csv`, `pop_ticket_links_by_rule.csv`, `pop_ticket_links_totals.csv`, `pop_windows_signals.csv`, `readiness_blocks.csv`, `readiness_checks.csv`, `readiness_estimate.csv`, `readiness_estimate_arms.csv`, `readiness_inputs_by_family.csv`, `readiness_inputs_by_group.csv`, `readiness_inputs_detail.csv`, `readiness_inputs_proxy_check.csv`, `readiness_positives_by_issue.csv`, `readiness_presence_apps.csv`, `readiness_presence_apps_ranks.csv`, `readiness_registry_fields.csv`, `readiness_saturday_counts.csv`, `readiness_tickets_cells.csv`, `readiness_timing.csv`, `tables_derived_index.csv`, `tables_family_summary.csv`, `tables_frame_coverage.csv`, `tables_frame_fill.csv`, `tables_frame_index.csv`, `tables_frame_presence_local_flags.csv`, `tables_frame_summary.csv`, `tables_frame_windows.csv`, `tables_other_coverage.csv`, `tables_other_fill.csv`, `tables_other_index.csv`, `tables_other_presence_local_flags.csv`, `tables_other_summary.csv`, `tickets_by_block_issue_fits.csv`, `tickets_by_block_issue_once.csv`, `tickets_checks.csv`, `tickets_concentration.csv`, `tickets_funnel_by_class.csv`, `tickets_mac_active_retired.csv`, `tickets_mac_share.csv`.
Scripts: `docs/build_log/MAC_CHECK_V1_scripts/` (run from the project root with `.venv/bin/python -I`, one process at a time: `s1_population.py`, `s2a_frame_tables.py`, `s2b_other_tables.py`, `s3_tickets.py`, `s4_readiness.py`, `s4b_inputs.py`, `s5_render.py`; `common.py` and `tables.py` are shared). The scripts of the BigQuery check are in `docs/build_log/_mac_check/` (they hold the relative paths of their earlier place and were not changed or re-run).
