# ALLPC_EDA_V1: the analysis from the beginning, for all PCs

Written for the project owner. Contest name `allpc_eda_v1` (a check: no model, so nothing is registered in the run registry). Local files only, off VPN, no BigQuery, no new pull, no git, no tests, no gate, no `make audit`. Test weeks W37-W41 and live weeks W42-W43: **tickets are counted only**; no reading is read after 6 Sep (end of W36) and nothing is scored there. No PC name, serial, user name, ticket number or ticket text is in this file or in `reports/allpc_eda_v1/`: counts, shares, hours, issue names, category values and dictionary words that at least 25 tickets hold (ticket titles were read inside the scripts to apply the issue rules and to count words, never printed). Scripts: `docs/build_log/ALLPC_EDA_V1_scripts/` (p1..p8); every table below is built from the CSV files of `reports/allpc_eda_v1/` by `p8_render.py`. The issue rules file `docs/eda/issues/scripts/issue_rules.py` and every live config are unchanged; the two proposals are `configs/issue_rules_proposal.yaml` and `configs/issues_allpc_proposal.yaml`.

**Populations.** ALL PCs = the PCs users work on: Windows physical + Mac + virtual machines (active registry groups `in`, `Mac`, `virtual machine`): 384,422 PCs (313,613 Windows physical, 41,062 Mac, 29,747 VM). The other registry groups are reported beside them: `retired` (Windows, Mac, VM and other retired PCs: 52,698), `other` (not Windows or Mac, chassis type outside the store list, ambiguous name: 1,222) and `no profile` (881). Registry total 439,223. Every table shows ALL PCs first, then the PC types as breakdown columns. 'Old' means the Windows-only figures of the first analysis (docs/eda/orion, docs/eda/issues, FUNNEL_AND_HOURS.md) or the figures of the earlier documents.

## 0. What the first analysis actually restricted to Windows

I checked the code before redoing anything. **The ticket side was never Windows-only:** the funnel (`FUNNEL_AND_HOURS.md`), the ticket links, the conflict test, the population P (131,689 tickets) and the issue rules use the whole registry (439,223 PCs), so P already holds Mac, VM and retired PCs; the 15 device issues and the 8 predicted issues were counted on all of them. This run reproduces those numbers exactly (section 8) and adds the PC type. **The Windows-only parts are:** (1) `in_population` (Windows active + Windows retired, 358,733 PCs) in the Orion data analysis: case/control groups `8_group_sizes` (group C = 358,733 PCs, 10,288,758 PC-Saturdays), the signal check `90_signal_check.py` (cases = in-population PCs), the availability check `80_availability.py` and step 5 of `95_cat_columns_check.py`; (2) the frame and the eligibility of a model row (`frame.py`, `reg['in_population']`), so Mac and VM tickets existed in P but had no row (439 of 1,798 validation tickets of the 8 issues had no row; MAC_CHECK_V1 section 4); (3) the PROFILE inputs (Windows model, manufacturer, chassis, role and OS one-hots) and the PRESENCE inputs (100 most common Windows application names). Sections 1, 5 and 7 therefore change the most; sections 2-4 mostly split what was already there by PC type.

## 1. Orion data for all PCs (as step 1)

Source: the processed Orion tables of the frame (`frame_v3b`): telemetry (13 daily readings), events, system events, the 12 NEW families, the device table, application / driver presence and change counts (22 tables). Weeks W16-W36 files, days up to 6 Sep; statistics over W22-W36 (22 May-6 Sep, 105 days). Script `p1_data.py`, files `p1_*.csv`. A value counts as filled with the frame's own rule (-99999 / 99999, battery health above 120, cycles 65535 and text markers such as No Results / TSE-Error are no reading).

### 1.1 PCs and reading days

| PC type | registry groups | PCs | PCs with a reading day in W22-W36 | median reading days (W22-W36, PCs with readings) | eligible PCs per Saturday (7+ days in the 43-day window), mean W22-W36 | never 7+ days | no reading at all |
|---|---|---|---|---|---|---|---|
| ALL PCs | Windows physical + Mac + virtual machine | 384,422 | 364,758 | 105 | 334,798 | 24,640 | 19,823 |
| Windows | Windows physical | 313,613 | 296,181 | 105 | 275,684 | 21,366 | 17,526 |
| Mac | Mac | 41,062 | 39,648 | 105 | 36,284 | 2,140 | 1,372 |
| VM | virtual machine | 29,747 | 28,929 | 88 | 22,830 | 1,134 | 925 |
| retired | retired Windows, retired Mac, retired other, retired virtual machine | 52,698 | 22,608 | 29 | 14,488 | 23,842 | 19,809 |
| other | chassis type outside the store list, not Windows or Mac, ambiguous name | 1,222 | 1,170 | 105 | 1,061 | 50 | 39 |
| no profile | no profile | 881 | 20 | 37 | 6 | 862 | 860 |

Old (Windows only, `in_population`): 358,733 PCs (313,613 active + 45,120 retired), 10,288,758 PC-Saturdays W13-W41 (8_group_sizes.csv); eligible Windows active PCs 292,247 at some Saturday W22-W36 (MAC_CHECK_V1, IMPROVE_V2 section 6). New: ALL PCs have 334,798 eligible PCs per Saturday against 275,684 for Windows alone, so Macs add 13.2% and VMs 8.3% to the rows the model could score. (Eligible per Saturday, all W22-W36 Saturdays, are in `p1_eligible_pcs_per_saturday.csv`.)

Registry fields by PC type (share of PCs with a usable value; `p7_registry_fields.csv`):

| registry field | ALL PCs | Windows | Mac | VM |
|---|---|---|---|---|
| chassis_type | 100.0% | 100.0% | 100.0% | 100.0% |
| country | 6.1% | 7.4% | 0.0% | 0.3% |
| device_role_type | 88.9% | 99.5% | 0.0% | 100.0% |
| first_day | 100.0% | 100.0% | 100.0% | 100.0% |
| manufacturer | 100.0% | 100.0% | 100.0% | 100.0% |
| model | 100.0% | 100.0% | 100.0% | 100.0% |
| operating_system | 100.0% | 100.0% | 100.0% | 100.0% |

### 1.2 Reading families: which PC type has which table

'yes' = at least half of the eligible PCs of the type have 7+ days with rows in the 43-day window (mean of the Saturdays W22-W36), 'partly' = 10-50%, 'no' = under 10%. (Presence and change tables: a row = a week or a change day, so the share is of PCs with one or more such rows.)

| table | group | what | ALL PCs | Windows | Mac | VM |
|---|---|---|---|---|---|---|
| telemetry | CORE | fleet telemetry (13 readings) | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| events | EVENTS | D3 events | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| system_events | EVENTS | D3 system events (Windows event log) | yes (89.2%) | yes (100.0%) | no (0.0%) | yes (100.0%) |
| battery | NEW | battery health | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| hygiene | NEW | disk health / hygiene checks | yes (89.2%) | yes (100.0%) | no (0.0%) | yes (100.0%) |
| perf_summary | NEW | performance summary | yes (91.8%) | yes (92.4%) | yes (92.2%) | yes (85.5%) |
| wifi | NEW | Wi-Fi (wireless rows only) | no (2.1%) | no (2.5%) | no (0.0%) | no (0.0%) |
| netadapter | NEW | network adapter (D3 aggregate) | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| dhcp | NEW | DHCP | yes (89.2%) | yes (100.0%) | no (0.0%) | yes (100.0%) |
| crash | NEW | application crashes | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| topproc | NEW | top processes | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| appperf | NEW | application performance (D3 aggregate) | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| drverr | NEW | driver errors | yes (89.2%) | yes (100.0%) | no (0.0%) | yes (100.0%) |
| gpu | NEW | GPU (D3 aggregate, from 16 Apr) | yes (89.2%) | yes (100.0%) | no (0.0%) | yes (100.0%) |
| perfevent | NEW | performance events | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| device_extra | PROFILE | D3 device table (RAM, first seen, role; 42 columns) | yes (100.0%) | yes (100.0%) | yes (100.0%) | yes (100.0%) |
| apps_presence | PRESENCE | application presence flags, session 2 (PC and ISO week) | yes (97.6%) | yes (97.4%) | yes (98.3%) | yes (99.2%) |
| drivers_presence_s1 | PRESENCE | driver presence flags, session 1 (to W30) | yes (58.4%) | yes (65.6%) | no (0.0%) | yes (64.4%) |
| apps_changes | NEW (change counts) | application change days (a row = a day with a change) | yes (89.3%) | yes (90.4%) | yes (89.3%) | yes (77.2%) |
| drivers_changes_s1 | NEW (change counts) | driver change days, session 1 (to W30) | no (1.7%) | no (2.1%) | no (0.0%) | no (0.0%) |
| drivers_changes_local | NEW (change counts) | driver change days, local table (W31 on, keyed by host) | no (1.0%) | no (1.3%) | no (0.0%) | no (0.0%) |
| drivers_presence_local | PRESENCE | driver presence flags, local table (W31 on, keyed by host; flags r1..r100) | partly (28.4%) | partly (32.5%) | no (0.0%) | partly (25.2%) |

### 1.3 Per table: PCs covered, days per PC, rows per day, fill per column

PCs covered = PCs with at least one row in W22-W36. Days per PC = median number of days with a row in W22-W36 (tables of weekly rows: weeks). Rows per day = mean over the days of W22-W36. Fill = share of the rows of the type with a usable value, mean over the table's columns (and the number of columns under 10% filled). Rows are counted where they exist: a table with no rows for a type shows blanks. Full detail per column: `p1_tables_fill.csv`, `p1_tables_windows.csv` (share of eligible PCs with a value in the window).

| table | columns tested | PCs covered: ALL PCs | PCs covered: Windows | PCs covered: Mac | PCs covered: VM |
|---|---|---|---|---|---|
| telemetry | 13 | 364,758 | 296,181 | 39,648 | 28,929 |
| events | 14 | 364,755 | 296,181 | 39,645 | 28,929 |
| system_events | 35 | 325,113 | 296,183 | 1 | 28,929 |
| battery | 2 | 364,755 | 296,181 | 39,645 | 28,929 |
| hygiene | 4 | 325,101 | 296,171 | 1 | 28,929 |
| perf_summary | 6 | 347,836 | 282,283 | 37,902 | 27,651 |
| wifi | 6 | 11,180 | 11,180 |  |  |
| netadapter | 20 | 364,758 | 296,181 | 39,648 | 28,929 |
| dhcp | 3 | 325,108 | 296,178 | 1 | 28,929 |
| crash | 4 | 364,754 | 296,177 | 39,648 | 28,929 |
| topproc | 16 | 364,755 | 296,180 | 39,646 | 28,929 |
| appperf | 11 | 364,759 | 296,182 | 39,648 | 28,929 |
| drverr | 10 | 325,108 | 296,178 | 1 | 28,929 |
| gpu | 12 | 325,109 | 296,179 | 1 | 28,929 |
| perfevent | 12 | 364,727 | 296,150 | 39,648 | 28,929 |
| device_extra | 39 | 364,755 | 296,178 | 39,648 | 28,929 |
| apps_presence | 1 | 358,689 | 290,749 | 39,156 | 28,784 |
| drivers_presence_s1 | 1 | 307,634 | 280,092 | 1 | 27,541 |
| apps_changes | 1 | 349,186 | 282,375 | 38,433 | 28,378 |
| drivers_changes_s1 | 1 | 191,627 | 188,583 | 1 | 3,043 |
| drivers_changes_local | 1 | 218,300 | 214,574 |  | 3,726 |
| drivers_presence_local | 5 | 316,076 | 291,121 |  | 24,955 |

| table | median days per PC: ALL PCs | median days per PC: Windows | median days per PC: Mac | median days per PC: VM | rows per day: ALL PCs | rows per day: Windows | rows per day: Mac | rows per day: VM |
|---|---|---|---|---|---|---|---|---|
| telemetry | 105 | 105 | 105 | 88 | 327,592 | 270,626 | 35,508 | 21,458 |
| events | 105 | 105 | 105 | 88 | 327,591 | 270,623 | 35,510 | 21,458 |
| system_events | 105 | 105 | 54 | 88 | 292,131 | 270,667 | 1 | 21,464 |
| battery | 105 | 105 | 105 | 88 | 327,563 | 270,613 | 35,492 | 21,458 |
| hygiene | 105 | 105 | 54 | 88 | 292,038 | 270,582 | 1 | 21,456 |
| perf_summary | 63 | 63 | 63 | 63 | 320,296 | 266,394 | 34,765 | 19,136 |
| wifi | 39 | 39 |  |  | 4,928 | 4,928 |  |  |
| netadapter | 105 | 105 | 105 | 88 | 327,577 | 270,614 | 35,507 | 21,456 |
| dhcp | 105 | 105 | 54 | 88 | 292,051 | 270,593 | 1 | 21,458 |
| crash | 105 | 105 | 105 | 88 | 327,569 | 270,605 | 35,507 | 21,457 |
| topproc | 105 | 105 | 105 | 88 | 327,583 | 270,616 | 35,509 | 21,457 |
| appperf | 105 | 105 | 105 | 88 | 327,582 | 270,616 | 35,508 | 21,459 |
| drverr | 105 | 105 | 54 | 88 | 292,061 | 270,604 | 1 | 21,456 |
| gpu | 105 | 105 | 54 | 88 | 292,062 | 270,608 | 1 | 21,453 |
| perfevent | 104 | 104 | 104 | 88 | 327,670 | 270,656 | 35,520 | 21,494 |
| device_extra | 105 | 105 | 105 | 88 | 327,555 | 270,599 | 35,500 | 21,457 |
| apps_presence | 15 | 15 | 15 | 15 | 335,508 | 275,096 | 36,486 | 23,926 |
| drivers_presence_s1 | 9 | 9 | 8 | 9 | 287,198 | 267,478 | 1 | 19,719 |
| apps_changes | 53 | 57 | 38 | 28 | 163,639 | 142,062 | 12,965 | 8,611 |
| drivers_changes_s1 | 3 | 3 | 1 | 1 | 11,250 | 11,194 | 1 | 56 |
| drivers_changes_local | 3 | 4 |  | 1 | 20,753 | 20,648 |  | 105 |
| drivers_presence_local | 6 | 6 |  | 6 | 299,140 | 278,192 |  | 20,948 |

| table | mean fill: ALL PCs | mean fill: Windows | mean fill: Mac | mean fill: VM | columns under 10% filled: ALL PCs | columns under 10% filled: Windows | columns under 10% filled: Mac | columns under 10% filled: VM |
|---|---|---|---|---|---|---|---|---|
| telemetry | 98.8% | 98.8% | 98.8% | 99.1% | 0 | 0 | 0 | 0 |
| events | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| system_events | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| battery | 40.5% | 35.9% | 99.7% | 0.0% | 0 | 0 | 0 | 2 |
| hygiene | 93.6% | 93.8% | 43.1% | 91.6% | 0 | 0 | 0 | 0 |
| perf_summary | 65.8% | 64.0% | 80.6% | 64.6% | 1 | 2 | 1 | 2 |
| wifi | 100.0% | 100.0% |  |  | 0 | 0 |  |  |
| netadapter | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| dhcp | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| crash | 82.7% | 83.2% | 82.4% | 77.0% | 0 | 0 | 0 | 1 |
| topproc | 99.3% | 99.3% | 99.1% | 99.5% | 0 | 0 | 0 | 0 |
| appperf | 96.7% | 97.2% | 91.9% | 98.1% | 0 | 0 | 0 | 0 |
| drverr | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| gpu | 93.9% | 97.2% | 63.0% | 51.5% | 0 | 0 | 0 | 0 |
| perfevent | 22.4% | 21.1% | 35.9% | 16.2% | 5 | 7 | 6 | 8 |
| device_extra | 62.5% | 64.4% | 47.4% | 63.6% | 14 | 10 | 20 | 13 |
| apps_presence | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| drivers_presence_s1 | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| apps_changes | 100.0% | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 | 0 |
| drivers_changes_s1 | 98.2% | 98.2% | 100.0% | 96.0% | 0 | 0 | 0 | 0 |
| drivers_changes_local | 100.0% | 100.0% |  | 100.0% | 0 | 0 |  | 0 |
| drivers_presence_local | 100.0% | 100.0% |  | 100.0% | 0 | 0 |  | 0 |

| table | eligible PCs with 7+ days in the window: ALL PCs | eligible PCs with 7+ days in the window: Windows | eligible PCs with 7+ days in the window: Mac | eligible PCs with 7+ days in the window: VM |
|---|---|---|---|---|
| telemetry | 100.0% | 100.0% | 100.0% | 100.0% |
| events | 100.0% | 100.0% | 100.0% | 100.0% |
| system_events | 89.2% | 100.0% | 0.0% | 100.0% |
| battery | 100.0% | 100.0% | 100.0% | 100.0% |
| hygiene | 89.2% | 100.0% | 0.0% | 100.0% |
| perf_summary | 91.8% | 92.4% | 92.2% | 85.5% |
| wifi | 2.1% | 2.5% | 0.0% | 0.0% |
| netadapter | 100.0% | 100.0% | 100.0% | 100.0% |
| dhcp | 89.2% | 100.0% | 0.0% | 100.0% |
| crash | 100.0% | 100.0% | 100.0% | 100.0% |
| topproc | 100.0% | 100.0% | 100.0% | 100.0% |
| appperf | 100.0% | 100.0% | 100.0% | 100.0% |
| drverr | 89.2% | 100.0% | 0.0% | 100.0% |
| gpu | 89.2% | 100.0% | 0.0% | 100.0% |
| perfevent | 100.0% | 100.0% | 100.0% | 100.0% |
| device_extra | 100.0% | 100.0% | 100.0% | 100.0% |
| apps_presence | 97.6% | 97.4% | 98.3% | 99.2% |
| drivers_presence_s1 | 58.4% | 65.6% | 0.0% | 64.4% |
| apps_changes | 89.3% | 90.4% | 89.3% | 77.2% |
| drivers_changes_s1 | 1.7% | 2.1% | 0.0% | 0.0% |
| drivers_changes_local | 1.0% | 1.3% | 0.0% | 0.0% |
| drivers_presence_local | 28.4% | 32.5% | 0.0% | 25.2% |

**Reading.** Tables with no usable coverage (under 10% of eligible PCs) for Macs: system_events, hygiene, wifi, dhcp, drverr, gpu, drivers_presence_s1, drivers_changes_s1, drivers_changes_local, drivers_presence_local. For VMs: wifi, drivers_changes_s1, drivers_changes_local. Old (first analysis, steps 1-3, `docs/eda/orion/SUMMARY.md`): 'telemetry reaches a median 76% of the 439,223 registry PCs a week'; the frame inputs were filled and counted on the Windows frame only (ISSUE_B2_INPUTS_PLAIN.md: 937 kept / 176 dropped; FRAME_V3B_INPUTS.csv: 924 / 190). New: telemetry, events, crash, topproc, appperf, netadapter, perfevent, battery (as a table) cover every type; the Windows event log (system events), DHCP, GPU, hygiene (disk health) and driver errors have no Mac rows at all; Wi-Fi rows exist for only ~2.5% of eligible Windows PCs (wired PCs have none) and for no Mac or VM; battery rows exist for VMs but hold no value (battery health empty for 100% of VM rows); perfevent and device-table columns are sparse on every type (see the 'under 10% filled' columns).

## 2. Tickets to PCs (as steps 10-11)

Source: the active ticket store (`tickets_refresh_vpn1`, 3,998,450 tickets, 31 Jan-28 Oct 2026), its `ticket_links.parquet`, the registry and the population file of the refresh. Script `p2_tickets.py`, files `p2_*.csv`. Block = the Saturday window the ticket opens in (W05-W21 before the blocks, train W22-W31, validation W32-W36, test W37-W41, live W42-W43). Hours = resolved minus opened, uncapped and capped at 30 days (720 h); a ticket with no resolved time has no hours.

### 2.1 Funnel: all tickets -> tied to a PC -> conflicts removed -> P, by PC type (whole period W05-W43)

| step | ALL PCs | Windows | Mac | VM | retired | other | no profile | registry total |
|---|---|---|---|---|---|---|---|---|
| a. all tickets (no PC type yet) |  |  |  |  |  |  |  | 3,998,450 |
| b. tied to a PC | 131,394 | 82,005 | 38,555 | 10,834 | 10,186 | 121 | 38 | 141,739 |
| c. conflicting links removed | 129,858 | 80,985 | 38,107 | 10,766 | 10,021 | 121 | 32 | 140,032 |
| d. population P (the PC has readings before the ticket) | 121,838 | 77,952 | 33,478 | 10,408 | 9,719 | 114 | 18 | 131,689 |
| e. sensitivity: P without short-name links | 120,695 | 77,950 | 32,337 | 10,408 | 9,246 | 114 | 18 | 130,073 |

Old (FUNNEL_AND_HOURS.md, every registry group): 3,998,450 / 141,739 / 140,032 / 131,689; this run's 'registry total' column is equal at every step (section 8). The old figures were never split by PC type; the Windows column is what a Windows-only population would have held (77,952 of 131,689 = 59.2% of P). ALL PCs = Windows + Mac + VM.

Funnel with hours (ALL PCs and by type; hours uncapped / capped at 30 days; mean and median over tickets with a resolved time):

| step | PC type | tickets | distinct PCs | no resolved time | hours uncapped | hours capped 30 d | mean hours | median hours |
|---|---|---|---|---|---|---|---|---|
| b | ALL PCs | 131,394 | 71,888 | 4,880 | 8,972,495 | 7,273,845 | 70.92 | 1.06 |
| b | Windows | 82,005 | 49,389 | 3,565 | 6,582,411 | 5,630,348 | 83.92 | 2.97 |
| b | Mac | 38,555 | 16,602 | 931 | 1,043,810 | 898,223 | 27.74 | 0.36 |
| b | VM | 10,834 | 5,897 | 384 | 1,346,274 | 745,274 | 128.83 | 0.67 |
| b | retired | 10,186 | 6,862 | 507 | 1,198,501 | 1,019,961 | 123.82 | 7.07 |
| b | other | 121 | 69 | 10 | 12,634 | 11,183 | 113.82 | 2.54 |
| b | no profile | 38 | 29 | 2 | 574 | 574 | 15.94 | 0.44 |
| b | registry total (every group) | 141,739 | 78,848 | 5,399 | 10,184,204 | 8,305,563 | 74.70 | 1.15 |
| d | ALL PCs | 121,838 | 69,568 | 4,498 | 8,437,825 | 6,844,457 | 71.91 | 0.97 |
| d | Windows | 77,952 | 47,530 | 3,485 | 6,258,586 | 5,362,900 | 84.05 | 3.08 |
| d | Mac | 33,478 | 16,333 | 637 | 896,544 | 763,285 | 27.30 | 0.30 |
| d | VM | 10,408 | 5,705 | 376 | 1,282,695 | 718,272 | 127.86 | 0.67 |
| d | retired | 9,719 | 6,646 | 486 | 1,144,635 | 983,142 | 123.97 | 7.62 |
| d | other | 114 | 63 | 9 | 12,183 | 10,731 | 116.03 | 2.54 |
| d | no profile | 18 | 11 | 2 | 58 | 58 | 3.63 | 0.36 |
| d | registry total (every group) | 131,689 | 76,288 | 4,995 | 9,594,701 | 7,838,388 | 75.73 | 1.05 |

Funnel by block (tickets in P; 'tied' and 'no conflict' by block are in `p2_funnel_by_type_and_block.csv`):

| step | block | ALL PCs | Windows | Mac | VM | retired | other | no profile | registry total |
|---|---|---|---|---|---|---|---|---|---|
| tied | W05-W21 | 51,168 | 30,919 | 14,810 | 5,439 | 8,139 | 31 | 3 | 59,341 |
| tied | train W22-W31 | 38,343 | 24,284 | 10,792 | 3,267 | 1,560 | 46 | 0 | 39,949 |
| tied | validation W32-W36 | 18,293 | 11,758 | 5,511 | 1,024 | 216 | 22 | 3 | 18,534 |
| tied | test W37-W41 | 18,451 | 11,934 | 5,689 | 828 | 178 | 13 | 2 | 18,644 |
| tied | live W42-W43 | 5,139 | 3,110 | 1,753 | 276 | 93 | 9 | 30 | 5,271 |
| no conflict | W05-W21 | 50,335 | 30,335 | 14,611 | 5,389 | 8,040 | 31 | 1 | 58,407 |
| no conflict | train W22-W31 | 37,949 | 24,016 | 10,671 | 3,262 | 1,511 | 46 | 0 | 39,506 |
| no conflict | validation W32-W36 | 18,142 | 11,660 | 5,466 | 1,016 | 206 | 22 | 1 | 18,371 |
| no conflict | test W37-W41 | 18,316 | 11,873 | 5,619 | 824 | 174 | 13 | 1 | 18,504 |
| no conflict | live W42-W43 | 5,116 | 3,101 | 1,740 | 275 | 90 | 9 | 29 | 5,244 |
| P | W05-W21 | 46,080 | 28,739 | 12,184 | 5,157 | 7,754 | 27 | 0 | 53,861 |
| P | train W22-W31 | 35,193 | 23,122 | 8,921 | 3,150 | 1,495 | 46 | 0 | 36,734 |
| P | validation W32-W36 | 17,493 | 11,411 | 5,068 | 1,014 | 206 | 22 | 0 | 17,721 |
| P | test W37-W41 | 17,979 | 11,601 | 5,566 | 812 | 174 | 11 | 0 | 18,164 |
| P | live W42-W43 | 5,093 | 3,079 | 1,739 | 275 | 90 | 8 | 18 | 5,209 |

By registry group (whole period): `p2_funnel_by_registry_group.csv`:

| registry_group | ptype | tied | tied_pcs | conflicts | in_P | pcs_in_P |
|---|---|---|---|---|---|---|
| Windows physical | Windows | 82,005 | 49,389 | 1,020 | 77,952 | 47,530 |
| Mac | Mac | 38,555 | 16,602 | 448 | 33,478 | 16,333 |
| virtual machine | VM | 10,834 | 5,897 | 68 | 10,408 | 5,705 |
| retired Windows | retired | 8,270 | 5,927 | 159 | 7,906 | 5,721 |
| retired Mac | retired | 1,727 | 790 | 3 | 1,630 | 783 |
| retired other | retired | 189 | 145 | 3 | 183 | 142 |
| chassis type outside the store list | other | 71 | 40 | 0 | 66 | 36 |
| not Windows or Mac | other | 50 | 29 | 0 | 48 | 27 |
| no profile | no profile | 38 | 29 | 6 | 18 | 11 |

### 2.2 Link rules (full name, short name, serial, name in the text) by PC type

'Stored rule' = the rule that fired first and is stored in `ticket_links` (the PC the ticket is tied to). 'Fires' = the rule gives exactly one PC (evaluated for every tied ticket, as the conflict test does). A conflict = two rules that fire point at different PCs.

| PC type | rule | tickets tied by this stored rule | PCs | of them in conflict | in P | hours | no resolved time | tickets where the rule fires | ...and another rule points elsewhere |
|---|---|---|---|---|---|---|---|---|---|
| ALL PCs | full name | 52,660 | 34,489 | 1,103 | 50,387 | 3,334,716 | 1,514 | 52,660 | 1,103 |
| ALL PCs | short name | 5,149 | 3 | 0 | 1,143 | 157,292 | 419 | 57,809 | 1,103 |
| ALL PCs | serial | 36,485 | 23,237 | 433 | 34,869 | 1,818,060 | 904 | 85,551 | 1,260 |
| ALL PCs | text name | 37,100 | 27,727 | 0 | 35,439 | 3,662,426 | 2,043 | 77,489 | 1,111 |
| Windows | full name | 31,589 | 22,278 | 603 | 30,240 | 2,384,147 | 1,297 | 31,589 | 603 |
| Windows | short name | 2 | 1 | 0 | 2 | 152 | 0 | 31,591 | 603 |
| Windows | serial | 20,308 | 12,660 | 417 | 19,025 | 1,198,639 | 533 | 50,709 | 767 |
| Windows | text name | 30,106 | 22,584 | 0 | 28,685 | 2,999,474 | 1,735 | 61,177 | 1,001 |
| Mac | full name | 14,242 | 8,111 | 434 | 13,594 | 184,772 | 98 | 14,242 | 434 |
| Mac | short name | 5,147 | 2 | 0 | 1,141 | 157,141 | 419 | 19,389 | 434 |
| Mac | serial | 16,079 | 10,484 | 14 | 15,750 | 610,959 | 361 | 30,174 | 445 |
| Mac | text name | 3,087 | 2,350 | 0 | 2,993 | 90,938 | 53 | 8,270 | 42 |
| VM | full name | 6,829 | 4,100 | 66 | 6,553 | 765,798 | 119 | 6,829 | 66 |
| VM | short name | 0 | 0 | 0 | 0 | 0 | 0 | 6,829 | 66 |
| VM | serial | 98 | 93 | 2 | 94 | 8,462 | 10 | 4,668 | 48 |
| VM | text name | 3,907 | 2,793 | 0 | 3,761 | 572,014 | 255 | 8,042 | 68 |
| retired | full name | 5,934 | 4,505 | 165 | 5,691 | 676,579 | 279 | 5,934 | 165 |
| retired | short name | 561 | 8 | 0 | 473 | 24,027 | 17 | 6,495 | 165 |
| retired | serial | 0 | 0 | 0 | 0 | 0 | 0 | 136 | 136 |
| retired | text name | 3,691 | 2,913 | 0 | 3,555 | 497,895 | 211 | 7,100 | 87 |
| other | full name | 49 | 36 | 0 | 44 | 2,761 | 6 | 49 | 0 |
| other | short name | 0 | 0 | 0 | 0 | 0 | 0 | 49 | 0 |
| other | serial | 22 | 15 | 0 | 22 | 1,683 | 1 | 67 | 0 |
| other | text name | 50 | 27 | 0 | 48 | 8,190 | 3 | 79 | 0 |
| no profile | full name | 18 | 12 | 6 | 10 | 56 | 1 | 18 | 6 |
| no profile | short name | 0 | 0 | 0 | 0 | 0 | 0 | 18 | 6 |
| no profile | serial | 0 | 0 | 0 | 0 | 0 | 0 | 6 | 6 |
| no profile | text name | 20 | 17 | 0 | 8 | 518 | 1 | 25 | 3 |

Conflicts by pair of rules (tickets where both rules fire / where they point to different PCs):

| PC type | rule a | rule b | both fire | different PCs |
|---|---|---|---|---|
| ALL PCs | full name | short name | 52,660 | 0 |
| ALL PCs | full name | serial | 49,064 | 450 |
| ALL PCs | full name | text name | 31,234 | 674 |
| ALL PCs | short name | serial | 49,066 | 450 |
| ALL PCs | short name | text name | 31,236 | 674 |
| ALL PCs | serial | text name | 38,264 | 816 |
| ALL PCs | (any) | (any) | 61,815 | 1,536 |
| Windows | full name | short name | 31,589 | 0 |
| Windows | full name | serial | 30,399 | 41 |
| Windows | full name | text name | 22,532 | 580 |
| Windows | short name | serial | 30,401 | 41 |
| Windows | short name | text name | 22,534 | 580 |
| Windows | serial | text name | 30,368 | 732 |
| Windows | (any) | (any) | 40,128 | 1,020 |
| Mac | full name | short name | 14,242 | 0 |
| Mac | full name | serial | 14,095 | 406 |
| Mac | full name | text name | 4,593 | 28 |
| Mac | short name | serial | 14,095 | 406 |
| Mac | short name | text name | 4,593 | 28 |
| Mac | serial | text name | 5,164 | 39 |
| Mac | (any) | (any) | 14,832 | 448 |
| VM | full name | short name | 6,829 | 0 |
| VM | full name | serial | 4,570 | 3 |
| VM | full name | text name | 4,109 | 66 |
| VM | short name | serial | 4,570 | 3 |
| VM | short name | text name | 4,109 | 66 |
| VM | serial | text name | 2,732 | 45 |
| VM | (any) | (any) | 6,855 | 68 |

Concentration in P (a few PCs holding many tickets is the sign of a wrong link):

| ptype | tickets_in_P | pcs_in_P | max_tickets_on_one_pc | pcs_with_5_or_more | tickets_on_those_pcs | share_on_the_10_busiest_pcs |
|---|---|---|---|---|---|---|
| ALL PCs | 121,838 | 69,568 | 1,113 | 2,923 | 20,241 | 1.4% |
| Windows | 77,952 | 47,530 | 71 | 1,612 | 10,352 | 0.4% |
| Mac | 33,478 | 16,333 | 1,113 | 1,043 | 7,906 | 4.3% |
| VM | 10,408 | 5,705 | 100 | 268 | 1,983 | 3.1% |

**Reading.** The short-name rule ties 5,147 tickets to 2 Mac PCs (one Mac has 1,113 tickets in P), the pattern MAC_SIGNALS_V1 found (the short name points at an item that is not a computer). For the other types the short-name rule adds nothing the full-name rule does not already give (Windows: 2 tickets, VM: 0). Row e of the funnel shows P without those tickets (Mac loses 1,141 of 33,478 tickets, 3.4%); nothing else in this document uses row e. Conflicts are rare on every type (Windows 1.2%, Mac 1.2%, VM 0.6% of tied tickets); on Macs they come from serial against full/short name (406 tickets), on Windows from text name against serial/full name (732 / 580). The text-name rule ties the largest share of Windows tickets in P after full name (see table) and is the least checked.

### 2.3 Population P by PC type and block, and the 30-ticket floor

P per type and block is the `d` rows of 2.1. P tickets per PC type, share of P: Windows 59.2%, Mac 25.4%, VM 7.9%, retired 7.4%, other 0.1%, no profile 0.0%.

## 3. Issues from the start (as step 3)

The 88 rules of `issue_rules.py` (unchanged) are applied to all 131,689 P tickets (category, subcategory, CI class, lower-case title). A ticket counts under every issue it fits. The 15 device flags equal the stored `P.parquet` flags for every ticket (checked in the script). Scripts `p3_issues.py` (3a) and `p3b_proposal.py` (3b), files `p3a_*.csv`, `p3b_*.csv`.

### 3.1 Ticket classes by PC type (P, whole period)

| ticket class | ALL PCs | Windows | Mac | VM | retired | other | no profile |
|---|---|---|---|---|---|---|---|
| device: one of the 8 predicted issues | 13,967 | 10,867 | 2,148 | 952 | 1,173 | 24 | 0 |
| device: one of the 7 left-out issues only | 15,592 | 12,311 | 2,943 | 338 | 3,605 | 21 | 4 |
| other hardware-family rule only | 10,505 | 8,906 | 1,505 | 94 | 890 | 13 | 4 |
| not about the PC (other rules only) | 68,326 | 35,880 | 24,266 | 8,180 | 3,254 | 45 | 10 |
| fits no issue | 13,448 | 9,988 | 2,616 | 844 | 797 | 11 | 0 |
| all P tickets | 121,838 | 77,952 | 33,478 | 10,408 | 9,719 | 114 | 18 |

| share of the type's P tickets | ALL PCs | Windows | Mac | VM | retired | other | no profile |
|---|---|---|---|---|---|---|---|
| device: one of the 8 predicted issues | 11.5% | 13.9% | 6.4% | 9.2% | 12.1% | 21.1% | 0.0% |
| device: one of the 7 left-out issues only | 12.8% | 15.8% | 8.8% | 3.2% | 37.1% | 18.4% | 22.2% |
| other hardware-family rule only | 8.6% | 11.4% | 4.5% | 0.9% | 9.2% | 11.4% | 22.2% |
| not about the PC (other rules only) | 56.1% | 46.0% | 72.5% | 78.6% | 33.5% | 39.5% | 55.6% |
| fits no issue | 11.0% | 12.8% | 7.8% | 8.1% | 8.2% | 9.7% | 0.0% |

Old (FUNNEL_AND_HOURS.md, all registry groups): device / hardware (8 + 7) 34,386, not about the PC 83,047, no issue 14,256; of the 34,386: 15,164 in the 8 and 19,222 in the 7 (each ticket once). 'Other hardware-family rule only' (11,412 old tickets of the old (ii)) is split out here.

### 3.2 Every device issue the rules know, by PC type (tickets that fit the issue, P, whole period)

| issue | role | ALL PCs | Windows | Mac | VM | retired | other | no profile |
|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | predicted (8) | 6,806 | 5,373 | 951 | 482 | 556 | 12 | 0 |
| Driver reinstall | predicted (8) | 2,053 | 2,012 | 24 | 17 | 121 | 1 | 0 |
| Disk space / storage | predicted (8) | 1,697 | 1,280 | 99 | 318 | 66 | 5 | 0 |
| Freezing / hanging | predicted (8) | 1,550 | 1,103 | 360 | 87 | 140 | 8 | 0 |
| Crash / blue screen / restart | predicted (8) | 1,260 | 990 | 191 | 79 | 167 | 4 | 0 |
| Wi-Fi | predicted (8) | 1,178 | 926 | 236 | 16 | 119 | 2 | 0 |
| Boot / power | predicted (8) | 1,109 | 621 | 330 | 158 | 192 | 0 | 0 |
| Battery / charger | predicted (8) | 297 | 181 | 115 | 1 | 42 | 0 | 0 |
| Monitor / display / screen | left out (7) | 4,423 | 3,327 | 805 | 291 | 393 | 6 | 1 |
| Network connectivity | left out (7) | 3,982 | 2,357 | 1,586 | 39 | 285 | 6 | 2 |
| PC whole-unit / hardware replacement | left out (7) | 3,631 | 3,205 | 422 | 4 | 2,570 | 8 | 0 |
| Component failure | left out (7) | 3,134 | 2,118 | 1,009 | 7 | 489 | 4 | 0 |
| PC offline | left out (7) | 2,685 | 2,678 | 2 | 5 | 308 | 2 | 1 |
| Windows OS issue | left out (7) | 1,585 | 1,526 | 57 | 2 | 154 | 1 | 0 |
| Memory (RAM) | left out (7) | 53 | 16 | 12 | 25 | 2 | 0 | 0 |
| Peripherals / cables | other hardware-family rule | 2,526 | 1,789 | 732 | 5 | 108 | 3 | 0 |
| PC troubleshooting (generic) | other hardware-family rule | 2,397 | 2,397 | 0 | 0 | 227 | 2 | 4 |
| PC failure report (MX, falla) | other hardware-family rule | 2,305 | 2,275 | 4 | 26 | 131 | 8 | 0 |
| Hardware issue validation | other hardware-family rule | 1,526 | 1,121 | 404 | 1 | 142 | 1 | 0 |
| Headset / camera / audio | other hardware-family rule | 1,429 | 1,269 | 106 | 54 | 96 | 3 | 0 |
| Notebook / desktop incident (CL) | other hardware-family rule | 1,307 | 1,292 | 11 | 4 | 157 | 1 | 0 |
| Peripherals validation / request | other hardware-family rule | 1,237 | 894 | 342 | 1 | 47 | 1 | 0 |
| Keyboard / mouse / dock | other hardware-family rule | 1,104 | 955 | 140 | 9 | 113 | 0 | 0 |
| Physical damage | other hardware-family rule | 795 | 479 | 316 | 0 | 203 | 1 | 0 |
| Mac hardware | other hardware-family rule | 785 | 26 | 758 | 1 | 69 | 0 | 0 |
| Recovery lock (Mac) | other hardware-family rule | 561 | 5 | 556 | 0 | 24 | 0 | 0 |
| Laptop repair (CAM) | other hardware-family rule | 467 | 467 | 0 | 0 | 8 | 1 | 0 |
| End of life hardware | other hardware-family rule | 459 | 357 | 98 | 4 | 212 | 0 | 0 |
| KVM switch | other hardware-family rule | 330 | 330 | 0 | 0 | 18 | 0 | 0 |

The 8 predicted and the 7 left-out issues are the 15 of the first analysis; the other 14 rules of the family Hardware (templates by country, peripherals, Mac hardware) were never part of either group and are shown here as candidates.

### 3.3 Tickets that fit no issue, and the words of the device tickets

Tickets in P that fit no issue: 13,448 for ALL PCs (11.0% of the P tickets of ALL PCs). Most common category | subcategory values (written when 25+ tickets hold the value):

**ALL PCs** (no-issue tickets: 13,448): Application | Error/Failure 2,217 (16.5%); Application | (empty) 1,701 (12.7%); Application | Access 1,624 (12.1%); Application | Data 1,491 (11.1%); Hardware | (empty) 760 (5.7%); Access | Other 553 (4.1%); Application | Change 520 (3.9%); Hardware | Error 503 (3.7%); Access | Password / Account issue 487 (3.6%); Application | Procedure 430 (3.2%)

**Windows** (no-issue tickets: 9,988): Application | Error/Failure 1,642 (16.4%); Application | (empty) 1,458 (14.6%); Application | Data 1,446 (14.5%); Application | Access 1,001 (10.0%); Hardware | (empty) 511 (5.1%); Hardware | Error 442 (4.4%); Application | Change 372 (3.7%); Access | Other 351 (3.5%); Hardware | Maintenance 292 (2.9%); Application | Procedure 269 (2.7%)

**Mac** (no-issue tickets: 2,616): Application | Error/Failure 448 (17.1%); Application | Access 440 (16.8%); Access | Password / Account issue 195 (7.4%); Hardware | (empty) 190 (7.3%); Access | Other 149 (5.7%); Application | (empty) 147 (5.6%); Application | Procedure 118 (4.5%); Application | Change 117 (4.5%); Access | Error / Configuration 87 (3.3%); Hardware | Maintenance 75 (2.9%)

**VM** (no-issue tickets: 844): Application | Access 183 (21.7%); Application | Error/Failure 127 (15.0%); Application | (empty) 96 (11.4%); Access | Password / Account issue 79 (9.4%); Hardware | (empty) 59 (7.0%); Access | Other 53 (6.3%); Application | Procedure 43 (5.1%); Application | Data 36 (4.3%); Application | Change 31 (3.7%); Access | Error / Configuration 27 (3.2%)

Most common dictionary words and word pairs in the titles of the no-issue tickets (tickets holding the word; the system dictionary plus a short hardware list; plural / -ing / -ed forms count):

**ALL PCs** words: user 2,714, existing 1,933, win 1,473, application 1,389, other 1,235, support 1,222, mac 1,161, tech 1,157, apex 1,004, access 950, error 928, ade 740, unable 728, laptop 687, prod 466, working 429, software 405, windows 394, account 392, manager 369, pharmacy 368, hardware 356, general 333, installed 315, printer 315, when 312, code 298, export 296, site 287, eagle 281. Pairs: existing user 1,918, tech support 1,114, win existing 1,028, mac existing 455, not working 362, apex prod 328, application error 314, support user 233, application software 227, application manager 221, not able 209, code puppy 209, enhanced export 198, user application 192, hardware standards 177, ade hardware 177, apex collaboration 173, central fill 172, user user 168, not scanning 166, fill prescriptions 164, during checkout 163, scanning during 163, prescriptions not 163.

**Windows** words: user 1,509, win 1,393, existing 1,081, application 955, other 794, apex 676, support 638, error 608, access 600, tech 598, unable 491, laptop 452, ade 398, windows 369, pharmacy 368, hardware 336, prod 319, software 311, working 297, printer 296, export 291, when 259, site 251, manager 248, general 244, installed 239, store 222, server 220, code 211, cam 204. Pairs: existing user 1,076, win existing 970, tech support 569, not working 254, apex prod 218, application error 207, enhanced export 198, central fill 172, hardware standards 170, ade hardware 170, not scanning 165, fill prescriptions 164, during checkout 163, scanning during 163, prescriptions not 163, application software 161, windows hello 148, code puppy 144, application manager 134, not launch 122, support user 122, not able 116, live caption 110, default printer 109.

**Mac** words: mac 1,079, user 848, support 572, tech 551, existing 536, other 311, apex 309, application 296, access 268, ade 259, laptop 226, eagle 212, error 207, unable 161, account 157, prod 144, connect 126, working 113, setup 93, reimage 84, expired 81, able 80, general 78, code 74, manager 71, sync 66, launching 60, puppy 59, suite 58, connection 55. Pairs: tech support 541, existing user 530, mac existing 444, support user 111, apex prod 109, mac laptop 108, on mac 98, support mac 95, not working 93, user account 75, account account 75, not able 67, account expired 66, application error 66, application not 61, ade mac 60, code puppy 59, not launching 59, suite on 58, mac error 58, user user 57, user mac 54, apex collaboration 53, ade suite 51.

**VM** words: user 357, existing 316, application 138, other 130, error 113, desktop 92, account 86, ade 83, access 82, unable 76, expired 51, manager 50, unavailable 50, software 50, connect 34, installed 33, win 33, failed 31, virtual 29, cam 28, able 28, horizon 25, connection 25. Pairs: existing user 312, user account 63, user application 44, account expired 41, application manager 41, application error 41, account account 40, application software 35, user user 27, ade desktop 27, not able 26, win existing 26.

Most common category | subcategory values and words of the **device tickets** (the 15 issues), by type:

**ALL PCs** (device tickets: 29,559): End user equipment | (empty) 2,958 (10.0%); Hardware | Performance 2,443 (8.3%); Application | Performance 2,404 (8.1%); Hardware | Component Failure 2,089 (7.1%); Hardware | Maintenance 1,707 (5.8%); Hardware | Error 1,441 (4.9%); Application | Error/Failure 1,376 (4.7%); Hardware | (empty) 1,337 (4.5%); Application | (empty) 1,330 (4.5%); Hardware | Failure 1,045 (3.5%)

**Windows** (device tickets: 23,178): End user equipment | (empty) 2,958 (12.8%); Application | Performance 2,019 (8.7%); Hardware | Performance 1,988 (8.6%); Hardware | Maintenance 1,569 (6.8%); Hardware | Component Failure 1,340 (5.8%); Hardware | Error 1,306 (5.6%); Application | (empty) 1,232 (5.3%); Hardware | (empty) 1,093 (4.7%); Application | Error/Failure 1,001 (4.3%); Network | (empty) 893 (3.9%)

**Mac** (device tickets: 5,091): Hardware | Component Failure 744 (14.6%); Access | VPN 559 (11.0%); Hardware | Performance 434 (8.5%); Application | Error/Failure 343 (6.7%); Application | Performance 328 (6.4%); Hardware | Failure 265 (5.2%); Hardware | (empty) 227 (4.5%); Hardware | Peripherals / Cables 222 (4.4%); Access | Other 189 (3.7%); Application | Access 155 (3.0%)

**VM** (device tickets: 1,290): VDI | Access 410 (31.8%); VDI | Error 175 (13.6%); VDI | (empty) 130 (10.1%); VDI | Performance 101 (7.8%); VDI | Capacity 62 (4.8%); Application | Performance 57 (4.4%); Access | Other 50 (3.9%); Application | Access 49 (3.8%); Application | Error/Failure 32 (2.5%); VDI | Configuration 29 (2.2%)

**ALL PCs** device-ticket words: windows 7,780, hardware 7,130, user 4,283, ade 4,096, replacement 3,845, mac 3,401, existing 3,380, laptop 3,347, network 3,232, apex 3,046, standards 2,712, unit 2,704, win 2,690, whole 2,662, monitor 2,630, connectivity 2,171, vpn 1,997, support 1,431, tech 1,383, working 1,335, slow 1,266, pharmacy 1,248, application 1,215, screen 1,118, driver 1,077, drivers 987, freezing 928, validation 876, unable 869, computer 831. Pairs: windows hardware 4,943, existing user 3,361, hardware standards 2,711, unit replacement 2,660, whole unit 2,660, hardware whole 2,615, ade hardware 2,485, vpn connectivity 1,757, win existing 1,750, standards windows 1,670, hardware monitor 1,375, tech support 1,318, hardware replacement 970, apex windows 960, not working 933, laptop mac 894, user vpn 821, mac existing 738, driver reinstall 717, windows driver 715, mac hardware 576, standards mac 554, ade mac 474, mac laptop 465.

**Windows** device-ticket words: windows 7,716, hardware 6,404, replacement 3,337, network 2,754, laptop 2,713, unit 2,700, whole 2,662, win 2,597, ade 2,552, user 2,353, monitor 2,334, apex 2,072, standards 2,051, existing 1,920, pharmacy 1,247, working 1,167, connectivity 1,143, slow 1,132, driver 1,046, vpn 1,010, drivers 976, support 964, mac 949, tech 935, application 903, freezing 859, computer 739, screen 726, reinstall 722, wifi 693. Pairs: windows hardware 4,910, unit replacement 2,660, whole unit 2,660, hardware whole 2,615, hardware standards 2,050, existing user 1,909, ade hardware 1,896, win existing 1,688, standards windows 1,635, hardware monitor 1,374, apex windows 951, tech support 899, laptop mac 891, vpn connectivity 868, not working 797, driver reinstall 715, windows driver 712, hardware replacement 548, user vpn 405, windows slow 397, windows laptop 392, on windows 391, usb drivers 354, wifi bluetooth 352.

**Mac** device-ticket words: mac 2,443, user 1,219, ade 1,210, connectivity 1,019, vpn 980, apex 926, existing 887, hardware 719, standards 656, laptop 622, replacement 504, support 463, tech 445, network 377, display 307, monitor 296, screen 277, validation 266, connect 246, responding 237, damage 215, unable 213, application 197, eagle 196, other 190, powering 163, office 161, knowledge 151, working 140, gap 122. Pairs: existing user 885, vpn connectivity 882, mac existing 726, hardware standards 656, ade hardware 584, mac hardware 560, standards mac 539, ade mac 465, mac laptop 460, tech support 418, hardware replacement 418, user vpn 413, not responding 237, laptop network 182, laptop not 169, powering on 162, not powering 161, apex display 147, apex not 145, mac vpn 127, not working 123, knowledge gap 122, physical damage 113, not able 107.

**VM** device-ticket words: user 711, existing 573, login 344, ade 334, performance 321, space 268, disk 260, black 180, display 166, power 156, off 122, application 115, screen 115, machine 115, network 101, initiating 98, powered 98, other 94, latency 94, local 92, related 91, unable 90, horizon 90, increase 84, desktop 84, software 76, slow 61, disconnect 58, client 58, call 57. Pairs: existing user 567, disk space 249, user login 159, performance disk 158, ade performance 143, user ade 119, power on 99, not initiating 98, initiating power 98, powered off 98, network latency 93, local network 91, not related 88, performance not 86, user performance 80, black screen 66, application software 58, call disconnect 55, phones call 55, ade phones 52, ade login 52, horizon client 48, display protocol 46, not available 44.

Tickets that fit only an 'other hardware-family' rule (Hardware templates, peripherals, Mac hardware): ALL PCs 10,505; Windows 8,906; Mac 1,505. Words and categories are in `p3a_*.csv`.

### 3.4 Do the rules miss device problems? Device words by PC type

For each word group: P tickets whose title has it, how many fit one of the 15 device issues, how many fit no device rule at all (not even the other hardware-family rules). `p3b_device_terms_by_type.csv`.

| word group | ALL PCs: tickets / in the 15 / in no device rule | Windows: tickets / in the 15 / in no device rule | Mac: tickets / in the 15 / in no device rule | VM: tickets / in the 15 / in no device rule |
|---|---|---|---|---|
| Wi-Fi | 1,178 / 1,178 / 0 | 926 / 926 / 0 | 236 / 236 / 0 | 16 / 16 / 0 |
| adaptor / adapter | 148 / 54 / 49 | 107 / 45 / 43 | 41 / 9 / 6 | 0 / 0 / 0 |
| battery | 104 / 104 / 0 | 44 / 44 / 0 | 60 / 60 / 0 | 0 / 0 / 0 |
| black / blank screen | 358 / 358 / 0 | 198 / 198 / 0 | 80 / 80 / 0 | 80 / 80 / 0 |
| blue screen / crash | 910 / 910 / 0 | 734 / 734 / 0 | 120 / 120 / 0 | 56 / 56 / 0 |
| bluetooth | 565 / 455 / 49 | 552 / 452 / 46 | 12 / 3 / 3 | 1 / 0 / 0 |
| broken / cracked / damage | 770 / 494 / 0 | 470 / 250 / 0 | 300 / 244 / 0 | 0 / 0 / 0 |
| camera / webcam | 501 / 190 / 0 | 484 / 185 / 0 | 14 / 5 / 0 | 3 / 0 / 0 |
| charging / charger | 490 / 250 / 23 | 270 / 176 / 15 | 219 / 73 / 8 | 1 / 1 / 0 |
| disk / storage | 734 / 669 / 65 | 331 / 295 / 36 | 67 / 57 / 10 | 336 / 317 / 19 |
| display | 825 / 825 / 0 | 300 / 300 / 0 | 355 / 355 / 0 | 170 / 170 / 0 |
| dock / hdmi | 353 / 325 / 1 | 328 / 311 / 1 | 25 / 14 / 0 | 0 / 0 / 0 |
| freezing / hanging | 1,268 / 1,268 / 0 | 1,064 / 1,064 / 0 | 123 / 123 / 0 | 81 / 81 / 0 |
| kernel panic | 6 / 6 / 0 | 0 / 0 / 0 | 6 / 6 / 0 | 0 / 0 / 0 |
| keyboard | 723 / 480 / 0 | 624 / 431 / 0 | 96 / 49 / 0 | 3 / 0 / 0 |
| macOS / operating system | 1,610 / 355 / 1,251 | 243 / 241 / 2 | 1,364 / 113 / 1,248 | 3 / 1 / 1 |
| not responding | 286 / 286 / 0 | 43 / 43 / 0 | 237 / 237 / 0 | 6 / 6 / 0 |
| overheating / fan / hot | 100 / 54 / 18 | 80 / 44 / 14 | 20 / 10 / 4 | 0 / 0 / 0 |
| power on / won't turn on | 356 / 353 / 3 | 136 / 133 / 3 | 219 / 219 / 0 | 1 / 1 / 0 |
| reimage / rebuild | 165 / 19 / 143 | 50 / 15 / 33 | 115 / 4 / 110 | 0 / 0 / 0 |
| replacement | 5,090 / 3,860 / 1,135 | 4,379 / 3,349 / 959 | 704 / 507 / 173 | 7 / 4 / 3 |
| restart / reboot | 355 / 355 / 0 | 260 / 260 / 0 | 72 / 72 / 0 | 23 / 23 / 0 |
| screen | 1,179 / 1,179 / 0 | 758 / 758 / 0 | 300 / 300 / 0 | 121 / 121 / 0 |
| slow | 2,172 / 2,172 / 0 | 1,799 / 1,799 / 0 | 177 / 177 / 0 | 196 / 196 / 0 |
| speaker / audio / sound | 660 / 245 / 43 | 557 / 219 / 42 | 65 / 26 / 1 | 38 / 0 / 0 |
| spill / liquid | 67 / 48 / 0 | 12 / 9 / 0 | 55 / 39 / 0 | 0 / 0 / 0 |
| stuck | 453 / 225 / 221 | 335 / 161 / 168 | 84 / 44 / 40 | 34 / 20 / 13 |
| trackpad / touchpad / touch id | 93 / 44 / 30 | 65 / 32 / 19 | 28 / 12 / 11 | 0 / 0 / 0 |
| unresponsive | 467 / 467 / 0 | 459 / 459 / 0 | 7 / 7 / 0 | 1 / 1 / 0 |
| update / upgrade | 1,823 / 360 / 1,439 | 1,098 / 293 / 787 | 584 / 61 / 517 | 141 / 6 / 135 |
| usb | 567 / 466 / 68 | 542 / 455 / 61 | 21 / 11 / 4 | 4 / 0 / 3 |

**Reading.** The words the brief named are mostly *not* missed: on Macs 'not responding' (237 tickets), 'power on' / 'powering on' (219), 'display' (355) and 'screen' (300) already fire Freezing, Boot / power and Monitor. What fits none of the 15: 'charging' / charger-adaptor titles (168 Mac and 173 Windows tickets, because the Battery rule has 'battery' and 'charger' only), 'trackpad' / 'touchpad' / 'touch id' (63 tickets: 20 Mac, 43 Windows), 'macOS / operating system' and 'update / upgrade' titles (software tasks, not device faults), 'replacement' (requests) and 'reimage' (an action). Of the no-issue tickets of ALL PCs 12.9% (Mac 13.1%) carry the category Hardware but a title that names no fault (the commonest word pairs are 'tech support' and 'ADE hardware'), which no title rule can place; they are the new candidate 'Hardware category, no fault word' in section 4. No device word the brief listed (not responding, power on, keyboard, display, trackpad, charging) is missed in volume on Macs except charging and trackpad.

### 3.5 Where a rule clearly misfires on a PC type: proposed rule changes with counts before and after

Evidence first: the device issues whose tickets also fit a non-device rule (a title another rule explains); only pairs with 25+ tickets and 8%+ of the issue's tickets (`p3b_cofit_device_vs_nondevice.csv`):

| PC type | device issue | issue tickets | also fits | both | share of the issue |
|---|---|---|---|---|---|
| ALL PCs | Battery / charger | 297 | Peripherals / cables | 140 | 47.1% |
| ALL PCs | Battery / charger | 297 | Peripherals validation / request | 31 | 10.4% |
| ALL PCs | Battery / charger | 297 | Physical damage | 26 | 8.8% |
| Mac | Battery / charger | 115 | Peripherals / cables | 47 | 40.9% |
| Windows | Battery / charger | 181 | Peripherals / cables | 92 | 50.8% |
| ALL PCs | Boot / power | 1,109 | Login / sign-in failure | 133 | 12.0% |
| Mac | Boot / power | 330 | POS register | 30 | 9.1% |
| VM | Boot / power | 158 | Login / sign-in failure | 103 | 65.2% |
| VM | Boot / power | 158 | VDI access | 61 | 38.6% |
| VM | Boot / power | 158 | VDI error / failure | 29 | 18.4% |
| ALL PCs | Component failure | 3,134 | Mac hardware | 325 | 10.4% |
| ALL PCs | Component failure | 3,134 | Hardware issue validation | 298 | 9.5% |
| Mac | Component failure | 1,009 | Mac hardware | 316 | 31.3% |
| Mac | Component failure | 1,009 | Physical damage | 133 | 13.2% |
| Mac | Component failure | 1,009 | Hardware issue validation | 87 | 8.6% |
| Windows | Component failure | 2,118 | Hardware issue validation | 211 | 10.0% |
| Windows | Component failure | 2,118 | Headset / camera / audio | 183 | 8.6% |
| ALL PCs | Crash / blue screen / restart | 1,260 | Browser / web | 166 | 13.2% |
| ALL PCs | Crash / blue screen / restart | 1,260 | Microsoft Office | 153 | 12.1% |
| Mac | Crash / blue screen / restart | 191 | Microsoft Office | 28 | 14.7% |
| Windows | Crash / blue screen / restart | 990 | Browser / web | 153 | 15.4% |
| Windows | Crash / blue screen / restart | 990 | Microsoft Office | 109 | 11.0% |
| ALL PCs | Disk space / storage | 1,697 | OneDrive | 382 | 22.5% |
| ALL PCs | Disk space / storage | 1,697 | Storage / NAS | 362 | 21.3% |
| VM | Disk space / storage | 318 | VDI access | 101 | 31.8% |
| VM | Disk space / storage | 318 | VDI capacity | 60 | 18.9% |
| VM | Disk space / storage | 318 | VDI performance | 34 | 10.7% |
| VM | Disk space / storage | 318 | VDI error / failure | 33 | 10.4% |
| Windows | Disk space / storage | 1,280 | Storage / NAS | 361 | 28.2% |
| Windows | Disk space / storage | 1,280 | OneDrive | 359 | 28.1% |
| ALL PCs | Driver reinstall | 2,053 | Account locked / disabled | 356 | 17.3% |
| ALL PCs | Driver reinstall | 2,053 | Signature pad | 335 | 16.3% |
| Windows | Driver reinstall | 2,012 | Account locked / disabled | 356 | 17.7% |
| Windows | Driver reinstall | 2,012 | Signature pad | 335 | 16.7% |
| ALL PCs | Freezing / hanging | 1,550 | Training module (ulearn) | 239 | 15.4% |
| ALL PCs | Freezing / hanging | 1,550 | Desk phone / telephony | 159 | 10.3% |
| Mac | Freezing / hanging | 360 | Desk phone / telephony | 40 | 11.1% |
| VM | Freezing / hanging | 87 | Desk phone / telephony | 55 | 63.2% |
| Windows | Freezing / hanging | 1,103 | Training module (ulearn) | 236 | 21.4% |
| Windows | Freezing / hanging | 1,103 | Connexus application | 117 | 10.6% |
| ALL PCs | Monitor / display / screen | 4,423 | Peripherals / cables | 573 | 13.0% |
| ALL PCs | Monitor / display / screen | 4,423 | Login / sign-in failure | 362 | 8.2% |
| Mac | Monitor / display / screen | 805 | Physical damage | 149 | 18.5% |
| Mac | Monitor / display / screen | 805 | Peripherals / cables | 139 | 17.3% |
| VM | Monitor / display / screen | 291 | Login / sign-in failure | 220 | 75.6% |
| VM | Monitor / display / screen | 291 | VDI access | 131 | 45.0% |
| VM | Monitor / display / screen | 291 | VDI error / failure | 74 | 25.4% |
| VM | Monitor / display / screen | 291 | VDI (no subcategory) | 36 | 12.4% |
| Windows | Monitor / display / screen | 3,327 | Peripherals / cables | 434 | 13.0% |
| Windows | Monitor / display / screen | 3,327 | Keyboard / mouse / dock | 330 | 9.9% |
| ALL PCs | Network connectivity | 3,982 | VPN | 1,858 | 46.7% |
| Mac | Network connectivity | 1,586 | VPN | 930 | 58.6% |
| Windows | Network connectivity | 2,357 | VPN | 920 | 39.0% |
| ALL PCs | PC whole-unit / hardware replacement | 3,631 | Mac hardware | 378 | 10.4% |
| Mac | PC whole-unit / hardware replacement | 422 | Mac hardware | 372 | 88.1% |
| Mac | Slow / unresponsive | 951 | Mac hardware | 111 | 11.7% |
| VM | Slow / unresponsive | 482 | VDI access | 128 | 26.6% |
| VM | Slow / unresponsive | 482 | VDI performance | 78 | 16.2% |
| VM | Slow / unresponsive | 482 | VDI error / failure | 54 | 11.2% |
| VM | Slow / unresponsive | 482 | VDI (no subcategory) | 52 | 10.8% |
| ALL PCs | Wi-Fi | 1,178 | Account locked / disabled | 356 | 30.2% |
| Windows | Wi-Fi | 926 | Account locked / disabled | 356 | 38.4% |
| ALL PCs | Windows OS issue | 1,585 | Login / sign-in failure | 392 | 24.7% |
| Windows | Windows OS issue | 1,526 | Login / sign-in failure | 385 | 25.2% |

Proposed changes (not applied; `configs/issue_rules_proposal.yaml`). Tickets of the issue, P, whole period, before -> after (removed / added):

| id | issue | kind | change | ALL PCs | Windows | Mac | VM | retired |
|---|---|---|---|---|---|---|---|---|
| C1 | Network connectivity | exclude | the title names VPN or AnyConnect (VPN is its own issue) | 3,982 -> 2,140 (-1,842) | 2,357 -> 1,448 (-909) | 1,586 -> 660 (-926) | 39 -> 32 (-7) | 285 -> 156 (-129) |
| C2 | Freezing / hanging | exclude | the title only says hang up / hung up (a phone call), with no freezing, froze or not responding word | 1,550 -> 1,390 (-160) | 1,103 -> 1,036 (-67) | 360 -> 322 (-38) | 87 -> 32 (-55) | 140 -> 121 (-19) |
| C3 | Disk space / storage | exclude | the title names OneDrive, SharePoint, a shared or network drive, a file share, a mailbox or NAS (cloud or shared storage, not the PC's disk), unless the subcategory is Capacity under Hardware / End user equipment | 1,697 -> 1,225 (-472) | 1,280 -> 851 (-429) | 99 -> 76 (-23) | 318 -> 298 (-20) | 66 -> 51 (-15) |
| C4 | Boot / power | exclude | the title is about a Microsoft Power product (Power BI, Power Apps, Power Automate, Power Platform, Power Query, Power User, PowerPoint written as two words, Power Shell) and has no boot / power-on word | 1,109 -> 959 (-150) | 621 -> 524 (-97) | 330 -> 311 (-19) | 158 -> 124 (-34) | 192 -> 184 (-8) |
| C5 | Monitor / display / screen | exclude | the title only names a screen that is not hardware (screen share, screenshot, display name, display protocol, login / sign-in / lock / splash / welcome screen) and not a monitor | 4,423 -> 4,210 (-213) | 3,327 -> 3,244 (-83) | 805 -> 733 (-72) | 291 -> 233 (-58) | 393 -> 383 (-10) |
| C6 | Wi-Fi | exclude | the title says 'wireless' with a peripheral (mouse, keyboard, headset, printer, scanner, dock, display, adapter, charger, handheld, phone, device) and no wifi / wi-fi word | 1,178 -> 1,112 (-66) | 926 -> 875 (-51) | 236 -> 221 (-15) | 16 -> 16 (+0) | 119 -> 115 (-4) |
| C7 | Battery / charger | add | the title has charging, adaptor, power adapter or ac adapter | 297 -> 638 (+341) | 181 -> 354 (+173) | 115 -> 283 (+168) | 1 -> 1 (+0) | 42 -> 70 (+28) |
| C8 | Keyboard / mouse / dock | add | the title has trackpad, touchpad, touch pad or touch id | 1,104 -> 1,167 (+63) | 955 -> 998 (+43) | 140 -> 160 (+20) | 9 -> 9 (+0) | 113 -> 118 (+5) |
| C9 | Slow / unresponsive | exclude (optional) | the title also names a network or application service (VPN, internet, network, Wi-Fi, website, browser, Outlook, email, Teams, Zoom, Webex, OneDrive, SharePoint, download, upload, Citrix, login, printer, print), unless the subcategory is Performance | 6,806 -> 6,408 (-398) | 5,373 -> 5,154 (-219) | 951 -> 893 (-58) | 482 -> 361 (-121) | 556 -> 526 (-30) |
| C10 | Component failure | exclude | the title is the hardware-refresh request template (hardware standards, hardware replacement, whole unit, validation) with no fault word (not powering, not working, broken, cracked, damage, liquid, failed, dead) | 3,134 -> 2,093 (-1,041) | 2,118 -> 1,440 (-678) | 1,009 -> 648 (-361) | 7 -> 5 (-2) | 489 -> 372 (-117) |

Why, per change:

- **C1 Network connectivity** (exclude): the title names VPN or AnyConnect (VPN is its own issue). Evidence: 'connectivity' in a VPN title fires the network rule: VPN titles are 926 of the 1,586 Mac tickets and 909 of the 2,357 Windows tickets of the issue.
- **C2 Freezing / hanging** (exclude): the title only says hang up / hung up (a phone call), with no freezing, froze or not responding word. Evidence: 'hang' fires on telephone 'hang up' titles: 55 of the 87 VM tickets of the issue, 38 of 360 on Macs, 67 of 1,103 on Windows (nearly all fit the desk-phone rule too).
- **C3 Disk space / storage** (exclude): the title names OneDrive, SharePoint, a shared or network drive, a file share, a mailbox or NAS (cloud or shared storage, not the PC's disk), unless the subcategory is Capacity under Hardware / End user equipment. Evidence: 'storage' fires on cloud and shared-storage titles: 429 of the 1,280 Windows tickets of the issue, 23 of 99 on Macs, 20 of 318 on VMs.
- **C4 Boot / power** (exclude): the title is about a Microsoft Power product (Power BI, Power Apps, Power Automate, Power Platform, Power Query, Power User, PowerPoint written as two words, Power Shell) and has no boot / power-on word. Evidence: the whole word 'power' fires on Power products: 34 of the 158 VM tickets of the issue, 97 of 621 on Windows, 19 of 330 on Macs.
- **C5 Monitor / display / screen** (exclude): the title only names a screen that is not hardware (screen share, screenshot, display name, display protocol, login / sign-in / lock / splash / welcome screen) and not a monitor. Evidence: 'display' and 'screen' fire on session and software titles (display protocol of the virtual desktop, screen share, screenshot, display name, login screen): 58 of the 291 VM tickets of the issue, 83 of 3,327 on Windows, 72 of 805 on Macs.
- **C6 Wi-Fi** (exclude): the title says 'wireless' with a peripheral (mouse, keyboard, headset, printer, scanner, dock, display, adapter, charger, handheld, phone, device) and no wifi / wi-fi word. Evidence: 'wireless' fires on wireless peripherals: 51 of 926 Windows and 15 of 236 Mac tickets of the issue.
- **C7 Battery / charger** (add): the title has charging, adaptor, power adapter or ac adapter. Evidence: charging-cable and charger-adaptor tickets fit no device rule today (Hardware category): 168 Mac and 173 Windows tickets would be added.
- **C8 Keyboard / mouse / dock** (add): the title has trackpad, touchpad, touch pad or touch id. Evidence: trackpad titles fit no hardware rule today (the rule has keyboard, mouse, dock, teclado only): 20 Mac and 43 Windows tickets would be added.
- **C9 Slow / unresponsive** (exclude (optional)): the title also names a network or application service (VPN, internet, network, Wi-Fi, website, browser, Outlook, email, Teams, Zoom, Webex, OneDrive, SharePoint, download, upload, Citrix, login, printer, print), unless the subcategory is Performance. Evidence: slowness of a service, not of the PC (step 21f found Mac 'slow' titles that are not a fault; this is the only title-only test for it, so it is marked optional): removes 58 of 951 Mac, 219 of 5,373 Windows and 121 of 482 VM tickets of the issue.
- **C10 Component failure** (exclude): the title is the hardware-refresh request template (hardware standards, hardware replacement, whole unit, validation) with no fault word (not powering, not working, broken, cracked, damage, liquid, failed, dead). Evidence: category Hardware, subcategory Component Failure carries the refresh template: 678 of the 2,118 Windows, 361 of the 1,009 Mac and 2 of the 7 VM tickets of the issue; they are requests, not part failures.

Before and after by block, ALL PCs (tickets of the issue):

| id | issue | W05-W21 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|---|
| C1 | Network connectivity | 1,609 -> 887 | 1,169 -> 631 | 520 -> 273 | 556 -> 285 | 128 -> 64 |
| C2 | Freezing / hanging | 629 -> 567 | 404 -> 343 | 220 -> 196 | 242 -> 232 | 55 -> 52 |
| C3 | Disk space / storage | 704 -> 514 | 530 -> 391 | 204 -> 130 | 211 -> 152 | 48 -> 38 |
| C4 | Boot / power | 430 -> 365 | 313 -> 269 | 169 -> 156 | 147 -> 122 | 50 -> 47 |
| C5 | Monitor / display / screen | 1,853 -> 1,753 | 1,193 -> 1,124 | 589 -> 568 | 610 -> 594 | 178 -> 171 |
| C6 | Wi-Fi | 333 -> 310 | 634 -> 621 | 109 -> 97 | 87 -> 72 | 15 -> 12 |
| C7 | Battery / charger | 122 -> 234 | 89 -> 179 | 39 -> 106 | 32 -> 87 | 15 -> 32 |
| C8 | Keyboard / mouse / dock | 367 -> 397 | 328 -> 341 | 169 -> 179 | 177 -> 186 | 63 -> 64 |
| C9 | Slow / unresponsive | 2,781 -> 2,581 | 2,073 -> 1,958 | 794 -> 756 | 930 -> 891 | 228 -> 222 |
| C10 | Component failure | 821 -> 654 | 1,052 -> 690 | 598 -> 344 | 519 -> 316 | 144 -> 89 |

All changes together (P tickets, whole period): device tickets (the 15) before -> after, tickets that fit no issue before -> after:

| PC type | P tickets | device (the 15) before -> after | no issue before -> after |
|---|---|---|---|
| ALL PCs | 121,838 | 29,559 -> 26,350 | 13,448 -> 13,512 |
| Windows | 77,952 | 23,178 -> 21,324 | 9,988 -> 10,041 |
| Mac | 33,478 | 5,091 -> 4,021 | 2,616 -> 2,619 |
| VM | 10,408 | 1,290 -> 1,005 | 844 -> 852 |
| retired | 9,719 | 4,778 -> 4,560 | 797 -> 808 |

Not proposed (read and left alone): Mac 'not responding' is not a missed word: it already fires Freezing / hanging (237 of the 360 Mac tickets of the issue); 'power on' and 'powering on' fire Boot / power; 'display' and 'screen' fire Monitor / display / screen. Application crashes (a named application with 'crash': 34% of Windows, 35% of Mac, 29% of VM Crash tickets) are kept: Orion has application-crash readings. 'PC offline' fits Windows only (2,678 of 2,685 tickets; 2 on Macs): the rule is a Windows template, not a rule that misfires. The tickets titled 'drivers disabled on laptop (Wi-Fi, Bluetooth, USB)' (about 350) fit Driver reinstall and Wi-Fi together and the access rule 'Account locked / disabled'; the access rule misfires on them, the device issues are right. Short-name links: a different layer (tickets to PCs), see section 2: P without the 1,141 Mac tickets linked by the short-name rule is reported as a sensitivity row.

## 4. Tickets and hours per candidate issue (as steps 4-6 and 14)

Candidates (44): the 15 device issues of the current rules, the other hardware-family rules with 50+ tickets (14), the proposed versions of the ten changed rules (`(proposed Cn)`), one new candidate ('Hardware category, no fault word in the title') and four split / merge variants. Counted under every issue a ticket fits. Script `p4_hours.py`, `p4_candidates_hours.csv` (every candidate x PC type x block) and `p4_once_15_current_and_proposed.csv` (each ticket once). Tickets per 1,000 PC-weeks = tickets of the issue on PCs that have 7+ telemetry days at that Saturday, per 1,000 eligible PC x Saturday rows; train W22-W31 and validation W32-W36 only (test and live: tickets counted only, no reading read). Share without a resolved time = tickets with no resolved time / tickets.

### 4.1 Whole period W05-W43, ALL PCs, current rules (the 15 + other hardware-family rules)

| issue | tickets | distinct PCs | hours uncapped | hours capped 30 d | median h | mean h uncapped | mean h capped | no resolved time |
|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 6,806 | 5,726 | 588,954 | 478,238 | 1.35 | 88.2 | 71.6 | 1.9% |
| Freezing / hanging | 1,550 | 1,418 | 168,269 | 139,190 | 6.45 | 113.2 | 93.6 | 4.1% |
| Crash / blue screen / restart | 1,260 | 1,181 | 231,135 | 161,121 | 25.33 | 191.3 | 133.4 | 4.1% |
| Boot / power | 1,109 | 938 | 111,658 | 70,825 | 1.32 | 104.1 | 66.0 | 3.2% |
| Disk space / storage | 1,697 | 1,283 | 124,638 | 106,078 | 8.53 | 74.2 | 63.2 | 1.1% |
| Driver reinstall | 2,053 | 1,799 | 170,574 | 111,033 | 0.95 | 85.2 | 55.4 | 2.4% |
| Wi-Fi | 1,178 | 1,070 | 132,412 | 104,782 | 3.12 | 116.0 | 91.8 | 3.1% |
| Battery / charger | 297 | 257 | 15,191 | 9,606 | 0.55 | 54.8 | 34.7 | 6.7% |
| Windows OS issue | 1,585 | 1,465 | 147,115 | 136,653 | 18.65 | 94.8 | 88.0 | 2.1% |
| Component failure | 3,134 | 2,871 | 97,841 | 78,543 | 0.85 | 31.3 | 25.1 | 0.2% |
| PC offline | 2,685 | 2,280 | 80,680 | 79,849 | 7.03 | 34.0 | 33.6 | 11.6% |
| Network connectivity | 3,982 | 3,613 | 181,359 | 146,832 | 0.52 | 45.9 | 37.2 | 0.9% |
| PC whole-unit / hardware replacement | 3,631 | 3,490 | 488,711 | 479,301 | 142.71 | 142.0 | 139.3 | 5.2% |
| Monitor / display / screen | 4,423 | 3,919 | 235,756 | 191,856 | 2.54 | 56.1 | 45.7 | 5.0% |
| Memory (RAM) | 53 | 52 | 10,348 | 6,828 | 21.44 | 215.6 | 142.2 | 9.4% |
| Peripherals / cables | 2,526 | 2,308 | 53,347 | 49,970 | 0.38 | 21.1 | 19.8 | 0.2% |
| PC troubleshooting (generic) | 2,397 | 2,218 | 117,065 | 107,228 | 3.51 | 55.4 | 50.7 | 11.8% |
| PC failure report (MX, falla) | 2,305 | 1,818 | 136,908 | 129,663 | 11.43 | 62.7 | 59.4 | 5.2% |
| Hardware issue validation | 1,526 | 1,431 | 31,891 | 21,885 | 0.11 | 21.0 | 14.4 | 0.6% |
| Headset / camera / audio | 1,429 | 1,280 | 136,063 | 85,589 | 0.68 | 98.0 | 61.6 | 2.8% |
| Notebook / desktop incident (CL) | 1,307 | 1,115 | 34,927 | 34,104 | 3.40 | 30.9 | 30.2 | 13.6% |
| Peripherals validation / request | 1,237 | 1,130 | 6,821 | 6,821 | 0.16 | 5.5 | 5.5 | 0.2% |
| Keyboard / mouse / dock | 1,104 | 996 | 61,391 | 46,116 | 0.86 | 56.7 | 42.6 | 2.0% |
| Physical damage | 795 | 712 | 57,517 | 48,096 | 3.74 | 76.2 | 63.7 | 5.0% |
| Mac hardware | 785 | 733 | 10,138 | 9,341 | 0.09 | 13.0 | 11.9 | 0.4% |
| Recovery lock (Mac) | 561 | 524 | 4,302 | 3,630 | 0.37 | 7.7 | 6.5 | 0.4% |
| Laptop repair (CAM) | 467 | 362 | 22,011 | 21,641 | 7.02 | 49.7 | 48.9 | 5.1% |
| End of life hardware | 459 | 447 | 20,606 | 17,288 | 0.55 | 45.0 | 37.8 | 0.2% |
| KVM switch | 330 | 304 | 10,277 | 10,276 | 9.12 | 31.5 | 31.5 | 1.2% |

### 4.2 The same by PC type (whole period): tickets / hours capped 30 d / median hours / share with no resolved time

| issue | ALL PCs | Windows | Mac | VM | retired |
|---|---|---|---|---|---|
| Slow / unresponsive | 6,806 / 478,238 / 1.35 / 1.9% | 5,373 / 369,331 / 1.50 / 1.9% | 951 / 48,875 / 0.39 / 1.6% | 482 / 60,031 / 2.50 / 2.9% | 556 / 68,179 / 3.78 / 0.9% |
| Freezing / hanging | 1,550 / 139,190 / 6.45 / 4.1% | 1,103 / 123,684 / 20.21 / 4.5% | 360 / 13,703 / 0.30 / 2.2% | 87 / 1,804 / 0.22 / 5.8% | 140 / 15,566 / 3.46 / 1.4% |
| Crash / blue screen / restart | 1,260 / 161,121 / 25.33 / 4.1% | 990 / 138,710 / 28.57 / 3.8% | 191 / 14,485 / 18.70 / 5.8% | 79 / 7,926 / 6.80 / 3.8% | 167 / 28,972 / 4.03 / 3.0% |
| Boot / power | 1,109 / 70,825 / 1.32 / 3.2% | 621 / 51,564 / 1.26 / 4.2% | 330 / 8,412 / 1.37 / 2.7% | 158 / 10,850 / 1.50 / 0.6% | 192 / 19,983 / 2.00 / 4.7% |
| Disk space / storage | 1,697 / 106,078 / 8.53 / 1.1% | 1,280 / 66,528 / 15.32 / 0.6% | 99 / 3,191 / 0.39 / 2.0% | 318 / 36,359 / 3.55 / 2.5% | 66 / 4,997 / 18.22 / 0.0% |
| Driver reinstall | 2,053 / 111,033 / 0.95 / 2.4% | 2,012 / 108,098 / 0.95 / 2.3% | 24 / 1,200 / 0.30 / 8.3% | 17 / 1,735 / 5.98 / 5.9% | 121 / 11,086 / 7.23 / 2.5% |
| Wi-Fi | 1,178 / 104,782 / 3.12 / 3.1% | 926 / 80,846 / 2.74 / 2.3% | 236 / 21,343 / 5.59 / 6.8% | 16 / 2,593 / 22.41 / 0.0% | 119 / 12,122 / 26.72 / 2.5% |
| Battery / charger | 297 / 9,606 / 0.55 / 6.7% | 181 / 7,089 / 0.56 / 2.8% | 115 / 2,517 / 0.52 / 13.0% | 1 / 1 / 0.75 / 0.0% | 42 / 4,645 / 2.62 / 7.1% |
| Windows OS issue | 1,585 / 136,653 / 18.65 / 2.1% | 1,526 / 130,770 / 18.36 / 1.7% | 57 / 5,880 / 70.76 / 12.3% | 2 / 2 / 1.14 / 0.0% | 154 / 17,754 / 3.92 / 3.9% |
| Component failure | 3,134 / 78,543 / 0.85 / 0.2% | 2,118 / 65,037 / 0.75 / 0.3% | 1,009 / 12,730 / 1.04 / 0.0% | 7 / 777 / 0.35 / 0.0% | 489 / 22,693 / 0.97 / 0.0% |
| PC offline | 2,685 / 79,849 / 7.03 / 11.6% | 2,678 / 79,032 / 7.03 / 11.6% | 2 / 3 / 1.34 / 0.0% | 5 / 814 / 47.02 / 20.0% | 308 / 8,767 / 5.68 / 33.1% |
| Network connectivity | 3,982 / 146,832 / 0.52 / 0.9% | 2,357 / 109,687 / 0.96 / 1.0% | 1,586 / 33,868 / 0.30 / 0.6% | 39 / 3,276 / 0.80 / 5.1% | 285 / 19,478 / 0.97 / 1.8% |
| PC whole-unit / hardware replacement | 3,631 / 479,301 / 142.71 / 5.2% | 3,205 / 476,286 / 148.68 / 5.8% | 422 / 3,014 / 0.16 / 0.7% | 4 / 1 / 0.12 / 0.0% | 2,570 / 519,029 / 171.74 / 2.1% |
| Monitor / display / screen | 4,423 / 191,856 / 2.54 / 5.0% | 3,327 / 156,239 / 4.13 / 5.4% | 805 / 20,640 / 1.56 / 2.7% | 291 / 14,978 / 0.47 / 6.9% | 393 / 28,856 / 3.41 / 8.1% |
| Memory (RAM) | 53 / 6,828 / 21.44 / 9.4% | 16 / 3,072 / 143.33 / 18.8% | 12 / 1,169 / 5.71 / 0.0% | 25 / 2,587 / 22.84 / 8.0% | 2 / 25 / 12.61 / 0.0% |
| Peripherals / cables | 2,526 / 49,970 / 0.38 / 0.2% | 1,789 / 41,072 / 0.43 / 0.1% | 732 / 8,095 / 0.29 / 0.4% | 5 / 804 / 0.75 / 0.0% | 108 / 5,266 / 0.47 / 0.0% |
| PC troubleshooting (generic) | 2,397 / 107,228 / 3.51 / 11.8% | 2,397 / 107,228 / 3.51 / 11.8% | 0 / 0 /  /  | 0 / 0 /  /  | 227 / 7,608 / 3.67 / 41.4% |
| PC failure report (MX, falla) | 2,305 / 129,663 / 11.43 / 5.2% | 2,275 / 124,817 / 11.03 / 5.1% | 4 / 78 / 16.43 / 0.0% | 26 / 4,767 / 45.03 / 15.4% | 131 / 7,927 / 26.72 / 3.8% |
| Hardware issue validation | 1,526 / 21,885 / 0.11 / 0.6% | 1,121 / 15,074 / 0.12 / 0.7% | 404 / 6,811 / 0.08 / 0.2% | 1 / 0 / 0.29 / 0.0% | 142 / 6,631 / 0.43 / 3.5% |
| Headset / camera / audio | 1,429 / 85,589 / 0.68 / 2.8% | 1,269 / 77,025 / 0.68 / 2.0% | 106 / 2,773 / 0.23 / 1.9% | 54 / 5,791 / 3.46 / 24.1% | 96 / 9,511 / 2.80 / 2.1% |
| Notebook / desktop incident (CL) | 1,307 / 34,104 / 3.40 / 13.6% | 1,292 / 33,114 / 3.31 / 13.5% | 11 / 759 / 41.58 / 27.3% | 4 / 231 / 54.24 / 0.0% | 157 / 6,358 / 23.52 / 14.6% |
| Peripherals validation / request | 1,237 / 6,821 / 0.16 / 0.2% | 894 / 4,803 / 0.23 / 0.1% | 342 / 2,018 / 0.07 / 0.3% | 1 / 0 / 0.04 / 0.0% | 47 / 1,681 / 0.25 / 0.0% |
| Keyboard / mouse / dock | 1,104 / 46,116 / 0.86 / 2.0% | 955 / 43,082 / 0.85 / 1.9% | 140 / 1,903 / 0.87 / 2.9% | 9 / 1,130 / 1.08 / 0.0% | 113 / 13,954 / 8.10 / 1.8% |
| Physical damage | 795 / 48,096 / 3.74 / 5.0% | 479 / 39,502 / 20.87 / 5.2% | 316 / 8,594 / 2.30 / 4.8% | 0 / 0 /  /  | 203 / 14,770 / 3.21 / 4.9% |
| Mac hardware | 785 / 9,341 / 0.09 / 0.4% | 26 / 7 / 0.05 / 0.0% | 758 / 9,333 / 0.10 / 0.4% | 1 / 1 / 0.92 / 0.0% | 69 / 1,401 / 0.42 / 0.0% |
| Recovery lock (Mac) | 561 / 3,630 / 0.37 / 0.4% | 5 / 5 / 0.30 / 0.0% | 556 / 3,624 / 0.37 / 0.4% | 0 / 0 /  /  | 24 / 375 / 0.81 / 0.0% |
| Laptop repair (CAM) | 467 / 21,641 / 7.02 / 5.1% | 467 / 21,641 / 7.02 / 5.1% | 0 / 0 /  /  | 0 / 0 /  /  | 8 / 716 / 36.50 / 0.0% |
| End of life hardware | 459 / 17,288 / 0.55 / 0.2% | 357 / 12,727 / 0.73 / 0.0% | 98 / 3,282 / 0.17 / 1.0% | 4 / 1,278 / 246.28 / 0.0% | 212 / 7,945 / 0.23 / 0.0% |
| KVM switch | 330 / 10,276 / 9.12 / 1.2% | 330 / 10,276 / 9.12 / 1.2% | 0 / 0 /  /  | 0 / 0 /  /  | 18 / 1,449 / 19.36 / 0.0% |

### 4.3 Per block, ALL PCs and by type: tickets (and tickets per 1,000 PC-weeks in train / validation)

| issue | PC type | W05-W21 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|---|
| Slow / unresponsive | ALL PCs | 2,781 | 2,073 (0.60) | 794 (0.43) | 930 | 228 |
| Slow / unresponsive | Windows | 2,143 | 1,653 (0.59) | 657 (0.45) | 748 | 172 |
| Slow / unresponsive | Mac | 368 | 255 (0.65) | 112 (0.54) | 163 | 53 |
| Slow / unresponsive | VM | 270 | 165 (0.76) | 25 (0.18) | 19 | 3 |
| Freezing / hanging | ALL PCs | 629 | 404 (0.12) | 220 (0.12) | 242 | 55 |
| Freezing / hanging | Windows | 454 | 268 (0.10) | 156 (0.11) | 189 | 36 |
| Freezing / hanging | Mac | 142 | 109 (0.26) | 54 (0.23) | 38 | 17 |
| Freezing / hanging | VM | 33 | 27 (0.13) | 10 (0.07) | 15 | 2 |
| Crash / blue screen / restart | ALL PCs | 594 | 375 (0.10) | 141 (0.07) | 126 | 24 |
| Crash / blue screen / restart | Windows | 471 | 296 (0.10) | 114 (0.07) | 94 | 15 |
| Crash / blue screen / restart | Mac | 77 | 56 (0.14) | 20 (0.10) | 30 | 8 |
| Crash / blue screen / restart | VM | 46 | 23 (0.10) | 7 (0.05) | 2 | 1 |
| Boot / power | ALL PCs | 430 | 313 (0.09) | 169 (0.09) | 147 | 50 |
| Boot / power | Windows | 196 | 212 (0.07) | 96 (0.07) | 86 | 31 |
| Boot / power | Mac | 100 | 93 (0.25) | 65 (0.27) | 55 | 17 |
| Boot / power | VM | 134 | 8 (0.03) | 8 (0.06) | 6 | 2 |
| Disk space / storage | ALL PCs | 704 | 530 (0.16) | 204 (0.11) | 211 | 48 |
| Disk space / storage | Windows | 478 | 394 (0.14) | 175 (0.12) | 188 | 45 |
| Disk space / storage | Mac | 31 | 25 (0.07) | 21 (0.10) | 19 | 3 |
| Disk space / storage | VM | 195 | 111 (0.52) | 8 (0.06) | 4 | 0 |
| Driver reinstall | ALL PCs | 675 | 923 (0.26) | 259 (0.14) | 150 | 46 |
| Driver reinstall | Windows | 651 | 914 (0.31) | 254 (0.16) | 148 | 45 |
| Driver reinstall | Mac | 15 | 4 (0.01) | 2 (0.01) | 2 | 1 |
| Driver reinstall | VM | 9 | 5 (0.01) | 3 (0.01) | 0 | 0 |
| Wi-Fi | ALL PCs | 333 | 634 (0.19) | 109 (0.06) | 87 | 15 |
| Wi-Fi | Windows | 226 | 564 (0.20) | 76 (0.05) | 50 | 10 |
| Wi-Fi | Mac | 103 | 63 (0.17) | 29 (0.12) | 36 | 5 |
| Wi-Fi | VM | 4 | 7 (0.04) | 4 (0.03) | 1 | 0 |
| Battery / charger | ALL PCs | 122 | 89 (0.03) | 39 (0.02) | 32 | 15 |
| Battery / charger | Windows | 70 | 53 (0.02) | 25 (0.02) | 22 | 11 |
| Battery / charger | Mac | 51 | 36 (0.10) | 14 (0.07) | 10 | 4 |
| Battery / charger | VM | 1 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Windows OS issue | ALL PCs | 523 | 530 (0.15) | 219 (0.12) | 251 | 62 |
| Windows OS issue | Windows | 506 | 519 (0.18) | 206 (0.14) | 239 | 56 |
| Windows OS issue | Mac | 17 | 10 (0.03) | 13 (0.07) | 11 | 6 |
| Windows OS issue | VM | 0 | 1 (0.01) | 0 (0.00) | 1 | 0 |
| Component failure | ALL PCs | 821 | 1,052 (0.31) | 598 (0.33) | 519 | 144 |
| Component failure | Windows | 561 | 773 (0.27) | 377 (0.26) | 332 | 75 |
| Component failure | Mac | 257 | 279 (0.77) | 217 (1.08) | 187 | 69 |
| Component failure | VM | 3 | 0 (0.00) | 4 (0.03) | 0 | 0 |
| PC offline | ALL PCs | 1,175 | 697 (0.18) | 373 (0.18) | 403 | 37 |
| PC offline | Windows | 1,172 | 693 (0.21) | 373 (0.22) | 403 | 37 |
| PC offline | Mac | 2 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| PC offline | VM | 1 | 4 (0.01) | 0 (0.00) | 0 | 0 |
| Network connectivity | ALL PCs | 1,609 | 1,169 (0.32) | 520 (0.27) | 556 | 128 |
| Network connectivity | Windows | 864 | 758 (0.26) | 336 (0.22) | 330 | 69 |
| Network connectivity | Mac | 728 | 401 (0.95) | 180 (0.84) | 218 | 59 |
| Network connectivity | VM | 17 | 10 (0.04) | 4 (0.03) | 8 | 0 |
| PC whole-unit / hardware replacement | ALL PCs | 476 | 1,194 (0.36) | 927 (0.51) | 822 | 212 |
| PC whole-unit / hardware replacement | Windows | 393 | 1,068 (0.38) | 824 (0.56) | 744 | 176 |
| PC whole-unit / hardware replacement | Mac | 82 | 126 (0.35) | 100 (0.51) | 78 | 36 |
| PC whole-unit / hardware replacement | VM | 1 | 0 (0.00) | 3 (0.02) | 0 | 0 |
| Monitor / display / screen | ALL PCs | 1,853 | 1,193 (0.35) | 589 (0.31) | 610 | 178 |
| Monitor / display / screen | Windows | 1,412 | 915 (0.32) | 436 (0.29) | 448 | 116 |
| Monitor / display / screen | Mac | 297 | 186 (0.50) | 123 (0.56) | 141 | 58 |
| Monitor / display / screen | VM | 144 | 92 (0.44) | 30 (0.18) | 21 | 4 |
| Memory (RAM) | ALL PCs | 25 | 14 (0.00) | 4 (0.00) | 7 | 3 |
| Memory (RAM) | Windows | 4 | 2 (0.00) | 2 (0.00) | 5 | 3 |
| Memory (RAM) | Mac | 6 | 5 (0.01) | 1 (0.01) | 0 | 0 |
| Memory (RAM) | VM | 15 | 7 (0.03) | 1 (0.01) | 2 | 0 |
| Peripherals / cables | ALL PCs | 786 | 691 (0.20) | 449 (0.24) | 444 | 156 |
| Peripherals / cables | Windows | 533 | 520 (0.18) | 315 (0.21) | 306 | 115 |
| Peripherals / cables | Mac | 250 | 169 (0.45) | 134 (0.66) | 138 | 41 |
| Peripherals / cables | VM | 3 | 2 (0.01) | 0 (0.00) | 0 | 0 |
| PC troubleshooting (generic) | ALL PCs | 981 | 577 (0.15) | 333 (0.15) | 374 | 132 |
| PC troubleshooting (generic) | Windows | 981 | 577 (0.18) | 333 (0.19) | 374 | 132 |
| PC troubleshooting (generic) | Mac | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| PC troubleshooting (generic) | VM | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| PC failure report (MX, falla) | ALL PCs | 1,015 | 549 (0.17) | 335 (0.19) | 311 | 95 |
| PC failure report (MX, falla) | Windows | 999 | 543 (0.20) | 331 (0.23) | 308 | 94 |
| PC failure report (MX, falla) | Mac | 2 | 1 (0.00) | 1 (0.01) | 0 | 0 |
| PC failure report (MX, falla) | VM | 14 | 5 (0.01) | 3 (0.02) | 3 | 1 |
| Hardware issue validation | ALL PCs | 361 | 549 (0.16) | 299 (0.16) | 229 | 88 |
| Hardware issue validation | Windows | 261 | 424 (0.15) | 219 (0.15) | 162 | 55 |
| Hardware issue validation | Mac | 99 | 125 (0.32) | 80 (0.39) | 67 | 33 |
| Hardware issue validation | VM | 1 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Headset / camera / audio | ALL PCs | 592 | 394 (0.11) | 196 (0.11) | 192 | 55 |
| Headset / camera / audio | Windows | 534 | 350 (0.12) | 171 (0.12) | 167 | 47 |
| Headset / camera / audio | Mac | 48 | 23 (0.06) | 11 (0.05) | 19 | 5 |
| Headset / camera / audio | VM | 10 | 21 (0.09) | 14 (0.10) | 6 | 3 |
| Notebook / desktop incident (CL) | ALL PCs | 453 | 341 (0.10) | 153 (0.08) | 267 | 93 |
| Notebook / desktop incident (CL) | Windows | 451 | 340 (0.12) | 149 (0.10) | 260 | 92 |
| Notebook / desktop incident (CL) | Mac | 2 | 1 (0.00) | 3 (0.01) | 4 | 1 |
| Notebook / desktop incident (CL) | VM | 0 | 0 (0.00) | 1 (0.01) | 3 | 0 |
| Peripherals validation / request | ALL PCs | 258 | 367 (0.11) | 260 (0.14) | 280 | 72 |
| Peripherals validation / request | Windows | 177 | 283 (0.10) | 187 (0.13) | 196 | 51 |
| Peripherals validation / request | Mac | 81 | 83 (0.22) | 73 (0.36) | 84 | 21 |
| Peripherals validation / request | VM | 0 | 1 (0.01) | 0 (0.00) | 0 | 0 |
| Keyboard / mouse / dock | ALL PCs | 367 | 328 (0.10) | 169 (0.09) | 177 | 63 |
| Keyboard / mouse / dock | Windows | 313 | 289 (0.10) | 144 (0.10) | 157 | 52 |
| Keyboard / mouse / dock | Mac | 50 | 36 (0.09) | 24 (0.10) | 19 | 11 |
| Keyboard / mouse / dock | VM | 4 | 3 (0.01) | 1 (0.01) | 1 | 0 |
| Physical damage | ALL PCs | 218 | 194 (0.06) | 170 (0.09) | 161 | 52 |
| Physical damage | Windows | 134 | 121 (0.04) | 95 (0.07) | 99 | 30 |
| Physical damage | Mac | 84 | 73 (0.20) | 75 (0.33) | 62 | 22 |
| Physical damage | VM | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Mac hardware | ALL PCs | 165 | 222 (0.06) | 187 (0.10) | 143 | 68 |
| Mac hardware | Windows | 2 | 6 (0.00) | 10 (0.01) | 7 | 1 |
| Mac hardware | Mac | 163 | 216 (0.57) | 176 (0.88) | 136 | 67 |
| Mac hardware | VM | 0 | 0 (0.00) | 1 (0.01) | 0 | 0 |
| Recovery lock (Mac) | ALL PCs | 202 | 168 (0.05) | 75 (0.04) | 75 | 41 |
| Recovery lock (Mac) | Windows | 5 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Recovery lock (Mac) | Mac | 197 | 168 (0.43) | 75 (0.37) | 75 | 41 |
| Recovery lock (Mac) | VM | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Laptop repair (CAM) | ALL PCs | 176 | 128 (0.03) | 63 (0.03) | 87 | 13 |
| Laptop repair (CAM) | Windows | 176 | 128 (0.04) | 63 (0.04) | 87 | 13 |
| Laptop repair (CAM) | Mac | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| Laptop repair (CAM) | VM | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| End of life hardware | ALL PCs | 107 | 157 (0.04) | 86 (0.05) | 83 | 26 |
| End of life hardware | Windows | 85 | 124 (0.04) | 63 (0.04) | 63 | 22 |
| End of life hardware | Mac | 19 | 33 (0.08) | 23 (0.12) | 19 | 4 |
| End of life hardware | VM | 3 | 0 (0.00) | 0 (0.00) | 1 | 0 |
| KVM switch | ALL PCs | 155 | 66 (0.02) | 40 (0.02) | 53 | 16 |
| KVM switch | Windows | 155 | 66 (0.02) | 40 (0.03) | 53 | 16 |
| KVM switch | Mac | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |
| KVM switch | VM | 0 | 0 (0.00) | 0 (0.00) | 0 | 0 |

### 4.4 Hours per block, ALL PCs: hours uncapped / capped 30 d / median hours

| issue | W05-W21 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|
| Slow / unresponsive | 353,887 / 261,483 / 3.48 | 147,062 / 129,931 / 1.11 | 44,165 / 43,191 / 0.79 | 40,723 / 40,516 / 0.95 | 3,116 / 3,116 / 0.41 |
| Freezing / hanging | 74,982 / 60,857 / 3.81 | 41,256 / 33,910 / 3.82 | 38,215 / 30,608 / 21.34 | 12,783 / 12,783 / 13.09 | 1,033 / 1,033 / 3.73 |
| Crash / blue screen / restart | 146,058 / 85,914 / 26.31 | 52,123 / 42,973 / 24.36 | 21,542 / 20,822 / 45.45 | 11,106 / 11,106 / 23.51 | 306 / 306 / 1.69 |
| Boot / power | 72,750 / 35,892 / 1.18 | 20,878 / 17,672 / 1.09 | 9,574 / 8,804 / 1.54 | 7,703 / 7,703 / 2.86 | 754 / 754 / 1.52 |
| Disk space / storage | 63,203 / 53,595 / 16.56 | 38,884 / 30,103 / 5.61 | 10,712 / 10,712 / 17.69 | 10,870 / 10,700 / 14.71 | 969 / 969 / 10.28 |
| Driver reinstall | 117,635 / 63,479 / 8.25 | 40,673 / 35,288 / 0.75 | 6,622 / 6,622 / 0.34 | 5,340 / 5,340 / 0.84 | 304 / 304 / 0.33 |
| Wi-Fi | 81,552 / 57,861 / 31.68 | 36,115 / 32,829 / 1.95 | 9,204 / 8,552 / 19.19 | 5,449 / 5,449 / 4.54 | 92 / 92 / 0.95 |
| Battery / charger | 12,220 / 6,635 / 0.47 | 867 / 867 / 0.53 | 1,778 / 1,778 / 1.02 | 312 / 312 / 0.61 | 14 / 14 / 0.43 |
| Windows OS issue | 74,612 / 67,244 / 49.78 | 39,605 / 36,951 / 3.56 | 15,738 / 15,468 / 3.46 | 15,865 / 15,694 / 2.24 | 1,296 / 1,296 / 1.72 |
| Component failure | 46,269 / 31,223 / 1.30 | 27,951 / 24,531 / 0.80 | 13,388 / 12,658 / 0.66 | 9,464 / 9,362 / 0.60 | 769 / 769 / 0.65 |
| PC offline | 31,625 / 30,796 / 4.69 | 24,414 / 24,412 / 15.53 | 14,647 / 14,647 / 16.80 | 9,540 / 9,540 / 3.62 | 455 / 455 / 8.69 |
| Network connectivity | 98,450 / 69,740 / 0.54 | 40,951 / 37,403 / 0.50 | 27,680 / 25,412 / 0.55 | 13,522 / 13,522 / 0.46 | 754 / 754 / 0.44 |
| PC whole-unit / hardware replacement | 77,231 / 73,310 / 143.65 | 169,975 / 166,613 / 144.26 | 132,990 / 131,019 / 148.88 | 101,019 / 100,865 / 136.26 | 7,495 / 7,495 / 2.76 |
| Monitor / display / screen | 125,539 / 91,390 / 3.04 | 65,607 / 57,424 / 2.19 | 23,075 / 21,678 / 2.65 | 20,188 / 20,017 / 2.24 | 1,347 / 1,347 / 1.75 |
| Memory (RAM) | 7,247 / 3,756 / 22.84 | 1,337 / 1,337 / 28.09 | 666 / 666 / 1.78 | 1,098 / 1,069 / 171.92 | 0 / 0 / 0.52 |
| Peripherals / cables | 24,160 / 22,671 / 0.45 | 17,656 / 15,879 / 0.41 | 7,126 / 7,015 / 0.38 | 3,515 / 3,515 / 0.26 | 890 / 890 / 0.31 |
| PC troubleshooting (generic) | 40,945 / 37,751 / 1.90 | 36,283 / 31,029 / 5.96 | 23,070 / 21,862 / 15.14 | 15,496 / 15,313 / 3.42 | 1,271 / 1,271 / 3.95 |
| PC failure report (MX, falla) | 63,124 / 56,808 / 16.60 | 38,512 / 37,665 / 17.18 | 20,713 / 20,632 / 11.25 | 13,582 / 13,582 / 6.05 | 977 / 977 / 2.76 |
| Hardware issue validation | 21,142 / 12,409 / 0.27 | 5,774 / 4,958 / 0.07 | 3,986 / 3,528 / 0.07 | 708 / 708 / 0.10 | 281 / 281 / 0.15 |
| Headset / camera / audio | 96,384 / 51,270 / 0.75 | 27,920 / 22,637 / 0.79 | 5,428 / 5,352 / 0.52 | 5,851 / 5,850 / 0.68 | 480 / 480 / 0.85 |
| Notebook / desktop incident (CL) | 14,002 / 13,179 / 4.57 | 9,166 / 9,166 / 3.50 | 5,163 / 5,163 / 5.76 | 5,749 / 5,749 / 2.75 | 846 / 846 / 1.64 |
| Peripherals validation / request | 3,988 / 3,988 / 0.32 | 1,250 / 1,250 / 0.13 | 1,282 / 1,282 / 0.10 | 278 / 278 / 0.13 | 22 / 22 / 0.11 |
| Keyboard / mouse / dock | 35,738 / 22,887 / 1.54 | 15,958 / 13,774 / 1.01 | 6,682 / 6,442 / 0.79 | 2,657 / 2,657 / 0.43 | 356 / 356 / 0.38 |
| Physical damage | 20,775 / 14,652 / 3.12 | 18,713 / 15,415 / 4.22 | 10,338 / 10,338 / 6.83 | 6,482 / 6,482 / 2.99 | 1,209 / 1,209 / 2.35 |
| Mac hardware | 4,259 / 4,113 / 0.45 | 1,905 / 1,712 / 0.10 | 2,586 / 2,128 / 0.05 | 1,037 / 1,037 / 0.06 | 351 / 351 / 0.05 |
| Recovery lock (Mac) | 2,916 / 2,244 / 0.43 | 140 / 140 / 0.34 | 825 / 825 / 0.35 | 329 / 329 / 0.41 | 92 / 92 / 0.36 |
| Laptop repair (CAM) | 5,224 / 5,224 / 6.84 | 5,894 / 5,894 / 6.55 | 5,390 / 5,022 / 6.08 | 5,147 / 5,145 / 21.56 | 356 / 356 / 7.48 |
| End of life hardware | 9,842 / 8,405 / 3.44 | 6,236 / 4,592 / 0.28 | 2,238 / 2,002 / 0.63 | 2,077 / 2,077 / 0.63 | 212 / 212 / 0.28 |
| KVM switch | 6,476 / 6,474 / 7.53 | 1,226 / 1,226 / 9.47 | 1,044 / 1,044 / 13.68 | 1,415 / 1,415 / 9.32 | 117 / 117 / 3.55 |

### 4.5 With the proposed rule changes (C1-C10), new candidate and variants: whole period, ALL PCs and by type

| candidate | tickets ALL | PCs | hours uncapped | hours capped | median h | mean h capped | no resolved | tickets Windows | tickets Mac | tickets VM |
|---|---|---|---|---|---|---|---|---|---|---|
| Network connectivity (proposed C1) | 2,140 | 1,996 | 158,210 | 127,108 | 1.48 | 60.2 | 1.3% | 1,448 | 660 | 32 |
| Freezing / hanging (proposed C2) | 1,390 | 1,265 | 167,278 | 138,272 | 14.91 | 104.2 | 4.5% | 1,036 | 322 | 32 |
| Disk space / storage (proposed C3) | 1,225 | 1,008 | 105,876 | 87,489 | 5.67 | 72.3 | 1.2% | 851 | 76 | 298 |
| Boot / power (proposed C4) | 959 | 795 | 92,077 | 53,109 | 1.13 | 57.2 | 3.2% | 524 | 311 | 124 |
| Monitor / display / screen (proposed C5) | 4,210 | 3,715 | 203,286 | 174,878 | 2.65 | 43.8 | 5.1% | 3,244 | 733 | 233 |
| Wi-Fi (proposed C6) | 1,112 | 1,007 | 130,714 | 103,085 | 3.00 | 95.5 | 3.0% | 875 | 221 | 16 |
| Battery / charger (proposed C7) | 638 | 565 | 31,217 | 22,095 | 0.59 | 36.0 | 3.9% | 354 | 283 | 1 |
| Keyboard / mouse / dock (proposed C8) | 1,167 | 1,054 | 62,120 | 46,844 | 0.85 | 41.0 | 2.0% | 998 | 160 | 9 |
| Slow / unresponsive (proposed C9) | 6,408 | 5,402 | 499,657 | 428,850 | 1.35 | 68.0 | 1.7% | 5,154 | 893 | 361 |
| Component failure (proposed C10) | 2,093 | 1,945 | 80,189 | 65,134 | 1.42 | 31.2 | 0.3% | 1,440 | 648 | 5 |
| Hardware category, no fault word in the title (new) | 10,536 | 8,381 | 788,400 | 682,020 | 5.34 | 69.4 | 6.8% | 8,373 | 2,009 | 154 |
| Crash: application crash only (split of Crash / blue screen / restart) | 705 | 663 | 91,487 | 76,267 | 29.19 | 113.3 | 4.5% | 542 | 112 | 51 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 555 | 531 | 139,648 | 84,854 | 19.63 | 158.6 | 3.6% | 448 | 79 | 28 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 7,728 | 6,531 | 686,598 | 550,794 | 1.38 | 72.8 | 2.0% | 5,919 | 1,253 | 556 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 8,622 | 7,325 | 751,666 | 611,044 | 1.59 | 72.3 | 2.0% | 6,795 | 1,270 | 557 |

Per block (tickets, ALL PCs) for the proposed versions and variants:

| candidate | W05-W21 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|
| Network connectivity (proposed C1) | 887 | 631 (0.18) | 273 (0.15) | 285 | 64 |
| Freezing / hanging (proposed C2) | 567 | 343 (0.10) | 196 (0.10) | 232 | 52 |
| Disk space / storage (proposed C3) | 514 | 391 (0.12) | 130 (0.07) | 152 | 38 |
| Boot / power (proposed C4) | 365 | 269 (0.08) | 156 (0.08) | 122 | 47 |
| Monitor / display / screen (proposed C5) | 1,753 | 1,124 (0.33) | 568 (0.30) | 594 | 171 |
| Wi-Fi (proposed C6) | 310 | 621 (0.18) | 97 (0.05) | 72 | 12 |
| Battery / charger (proposed C7) | 234 | 179 (0.05) | 106 (0.06) | 87 | 32 |
| Keyboard / mouse / dock (proposed C8) | 397 | 341 (0.10) | 179 (0.10) | 186 | 64 |
| Slow / unresponsive (proposed C9) | 2,581 | 1,958 (0.57) | 756 (0.41) | 891 | 222 |
| Component failure (proposed C10) | 654 | 690 (0.20) | 344 (0.19) | 316 | 89 |
| Hardware category, no fault word in the title (new) | 4,159 | 2,801 (0.80) | 1,419 (0.64) | 1,635 | 522 |
| Crash: application crash only (split of Crash / blue screen / restart) | 315 | 227 (0.06) | 77 (0.04) | 69 | 17 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 279 | 148 (0.04) | 64 (0.03) | 57 | 7 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 3,147 | 2,326 (0.68) | 947 (0.52) | 1,051 | 257 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 3,444 | 2,638 (0.76) | 1,070 (0.58) | 1,180 | 290 |

### 4.6 Each ticket once (first issue in the training order of FUNNEL_AND_HOURS.md): the 8, the 7 and the 15, current rules against proposed rules

tickets / hours capped at 30 days:

| rules | block | group | ALL PCs | Windows | Mac | VM | retired |
|---|---|---|---|---|---|---|---|
| current rules | W05-W21 | TOTAL of the 8 | 5,555 / 529,871 | 4,177 / 416,922 | 818 / 45,689 | 560 / 67,260 | 963 / 113,414 |
| current rules | W05-W21 | TOTAL of the 7 | 5,184 / 253,640 | 3,915 / 215,029 | 1,103 / 26,921 | 166 / 11,690 | 2,931 / 481,624 |
| current rules | W05-W21 | TOTAL of the 15 | 10,739 / 783,511 | 8,092 / 631,952 | 1,921 / 72,610 | 726 / 78,950 | 3,894 / 595,038 |
| current rules | train W22-W31 | TOTAL of the 8 | 4,503 / 270,149 | 3,619 / 210,369 | 599 / 33,069 | 285 / 26,712 | 173 / 19,116 |
| current rules | train W22-W31 | TOTAL of the 7 | 4,637 / 293,330 | 3,779 / 277,849 | 754 / 8,484 | 104 / 6,997 | 593 / 78,384 |
| current rules | train W22-W31 | TOTAL of the 15 | 9,140 / 563,479 | 7,398 / 488,218 | 1,353 / 41,553 | 389 / 33,709 | 766 / 97,500 |
| current rules | validation W32-W36 | TOTAL of the 8 | 1,775 / 118,744 | 1,416 / 101,898 | 301 / 12,504 | 58 / 4,342 | 18 / 1,338 |
| current rules | validation W32-W36 | TOTAL of the 7 | 2,615 / 197,695 | 2,128 / 185,360 | 451 / 11,354 | 36 / 981 | 38 / 4,286 |
| current rules | validation W32-W36 | TOTAL of the 15 | 4,390 / 316,439 | 3,544 / 287,258 | 752 / 23,858 | 94 / 5,323 | 56 / 5,624 |
| current rules | test W37-W41 | TOTAL of the 8 | 1,699 / 80,639 | 1,328 / 69,304 | 329 / 9,622 | 42 / 1,712 | 10 / 700 |
| current rules | test W37-W41 | TOTAL of the 7 | 2,563 / 145,299 | 2,064 / 137,476 | 471 / 7,545 | 28 / 278 | 29 / 3,389 |
| current rules | test W37-W41 | TOTAL of the 15 | 4,262 / 225,938 | 3,392 / 206,781 | 800 / 17,168 | 70 / 1,990 | 39 / 4,090 |
| current rules | live W42-W43 | TOTAL of the 8 | 435 / 5,687 | 327 / 4,772 | 101 / 611 | 7 / 304 | 9 / 138 |
| current rules | live W42-W43 | TOTAL of the 7 | 593 / 10,689 | 425 / 9,781 | 164 / 901 | 4 / 6 | 14 / 315 |
| current rules | live W42-W43 | TOTAL of the 15 | 1,028 / 16,376 | 752 / 14,554 | 265 / 1,512 | 11 / 311 | 23 / 452 |
| current rules | whole period | TOTAL of the 8 | 13,967 / 1,005,090 | 10,867 / 803,265 | 2,148 / 101,494 | 952 / 100,331 | 1,173 / 134,706 |
| current rules | whole period | TOTAL of the 7 | 15,592 / 900,653 | 12,311 / 825,496 | 2,943 / 55,205 | 338 / 19,952 | 3,605 / 567,998 |
| current rules | whole period | TOTAL of the 15 | 29,559 / 1,905,743 | 23,178 / 1,628,761 | 5,091 / 156,700 | 1,290 / 120,282 | 4,778 / 702,704 |
| proposed rules (C1-C10) | W05-W21 | TOTAL of the 8 | 5,177 / 488,175 | 3,901 / 389,734 | 829 / 44,963 | 447 / 53,478 | 923 / 107,772 |
| proposed rules (C1-C10) | W05-W21 | TOTAL of the 7 | 4,309 / 236,084 | 3,547 / 206,870 | 642 / 20,581 | 120 / 8,634 | 2,785 / 476,649 |
| proposed rules (C1-C10) | W05-W21 | TOTAL of the 15 | 9,486 / 724,260 | 7,448 / 596,604 | 1,471 / 65,544 | 567 / 62,112 | 3,708 / 584,420 |
| proposed rules (C1-C10) | train W22-W31 | TOTAL of the 8 | 4,250 / 255,241 | 3,444 / 203,500 | 594 / 30,736 | 212 / 21,005 | 170 / 18,977 |
| proposed rules (C1-C10) | train W22-W31 | TOTAL of the 7 | 3,895 / 280,870 | 3,340 / 268,199 | 467 / 7,194 | 88 / 5,477 | 567 / 78,154 |
| proposed rules (C1-C10) | train W22-W31 | TOTAL of the 15 | 8,145 / 536,111 | 6,784 / 471,698 | 1,061 / 37,930 | 300 / 26,482 | 737 / 97,131 |
| proposed rules (C1-C10) | validation W32-W36 | TOTAL of the 8 | 1,692 / 114,276 | 1,346 / 99,127 | 306 / 11,626 | 40 / 3,524 | 17 / 1,338 |
| proposed rules (C1-C10) | validation W32-W36 | TOTAL of the 7 | 2,263 / 192,116 | 1,916 / 183,056 | 313 / 8,080 | 34 / 980 | 37 / 4,286 |
| proposed rules (C1-C10) | validation W32-W36 | TOTAL of the 15 | 3,955 / 306,392 | 3,262 / 282,183 | 619 / 19,706 | 74 / 4,503 | 54 / 5,624 |
| proposed rules (C1-C10) | test W37-W41 | TOTAL of the 8 | 1,623 / 77,924 | 1,264 / 67,753 | 331 / 9,522 | 28 / 648 | 10 / 700 |
| proposed rules (C1-C10) | test W37-W41 | TOTAL of the 7 | 2,207 / 142,532 | 1,863 / 135,980 | 316 / 6,274 | 28 / 278 | 29 / 3,389 |
| proposed rules (C1-C10) | test W37-W41 | TOTAL of the 15 | 3,830 / 220,455 | 3,127 / 203,734 | 647 / 15,796 | 56 / 925 | 39 / 4,090 |
| proposed rules (C1-C10) | live W42-W43 | TOTAL of the 8 | 431 / 5,611 | 321 / 4,891 | 106 / 616 | 4 / 104 | 9 / 138 |
| proposed rules (C1-C10) | live W42-W43 | TOTAL of the 7 | 503 / 10,314 | 382 / 9,643 | 117 / 664 | 4 / 6 | 13 / 314 |
| proposed rules (C1-C10) | live W42-W43 | TOTAL of the 15 | 934 / 15,924 | 703 / 14,534 | 223 / 1,281 | 8 / 110 | 22 / 452 |
| proposed rules (C1-C10) | whole period | TOTAL of the 8 | 13,173 / 941,228 | 10,276 / 765,004 | 2,166 / 97,464 | 731 / 78,759 | 1,129 / 128,925 |
| proposed rules (C1-C10) | whole period | TOTAL of the 7 | 13,177 / 861,915 | 11,048 / 803,748 | 1,855 / 42,793 | 274 / 15,374 | 3,431 / 562,792 |
| proposed rules (C1-C10) | whole period | TOTAL of the 15 | 26,350 / 1,803,143 | 21,324 / 1,568,752 | 4,021 / 140,257 | 1,005 / 94,133 | 4,560 / 691,717 |

Per issue, each ticket once, whole period, ALL PCs and by type (current rules; tickets / hours uncapped / median hours): `p4_once_15_current_and_proposed.csv` (the registry-total rows equal FUNNEL_AND_HOURS.md section 2a, section 8).

| issue | ALL PCs | Windows | Mac | VM | retired |
|---|---|---|---|---|---|
| Slow / unresponsive | 6,806 / 588,954 / 1.35 | 5,373 / 405,995 / 1.50 | 951 / 53,636 / 0.39 | 482 / 129,324 / 2.50 | 556 / 88,034 / 3.78 |
| Driver reinstall | 1,927 / 165,610 / 1.04 | 1,887 / 163,253 / 1.03 | 24 / 1,200 / 0.30 | 16 / 1,157 / 2.74 | 113 / 18,796 / 7.23 |
| Wi-Fi | 730 / 101,793 / 15.05 | 490 / 69,496 / 19.90 | 224 / 29,284 / 5.37 | 16 / 3,012 / 22.41 | 63 / 11,094 / 53.71 |
| Disk space / storage | 1,453 / 93,252 / 9.40 | 1,216 / 64,242 / 11.51 | 89 / 2,421 / 0.32 | 148 / 26,590 / 16.18 | 61 / 4,641 / 19.63 |
| Freezing / hanging | 921 / 97,400 / 1.93 | 546 / 86,297 / 21.23 | 301 / 8,459 / 0.24 | 74 / 2,644 / 0.18 | 67 / 8,155 / 1.33 |
| Crash / blue screen / restart | 890 / 177,304 / 29.77 | 682 / 147,493 / 45.75 | 150 / 13,442 / 17.10 | 58 / 16,369 / 22.17 | 116 / 34,045 / 5.35 |
| Boot / power | 981 / 92,857 / 1.49 | 516 / 62,516 / 1.53 | 308 / 8,133 / 1.45 | 157 / 22,208 / 1.39 | 169 / 24,464 / 1.87 |
| Battery / charger | 259 / 7,059 / 0.54 | 157 / 5,313 / 0.55 | 101 / 1,745 / 0.49 | 1 / 1 / 0.75 | 28 / 1,573 / 0.69 |
| PC whole-unit / hardware replacement | 3,513 / 487,622 / 144.53 | 3,139 / 484,665 / 149.72 | 371 / 2,956 / 0.15 | 3 / 0 / 0.10 | 2,521 / 526,603 / 172.78 |
| Monitor / display / screen | 3,918 / 197,426 / 2.76 | 2,926 / 142,495 / 4.90 | 713 / 17,955 / 1.62 | 279 / 36,975 / 0.44 | 308 / 26,246 / 2.97 |
| Network connectivity | 3,412 / 116,169 / 0.44 | 1,927 / 74,526 / 0.78 | 1,448 / 31,878 / 0.28 | 37 / 9,765 / 0.64 | 231 / 10,490 / 0.56 |
| Component failure | 1,612 / 70,282 / 0.92 | 1,220 / 57,186 / 1.01 | 388 / 9,547 / 0.69 | 4 / 3,549 / 28.07 | 210 / 12,466 / 0.97 |
| PC offline | 2,405 / 73,254 / 8.06 | 2,400 / 72,529 / 8.07 | 1 / 2 / 1.72 | 4 / 723 / 0.13 | 285 / 7,788 / 6.12 |
| Windows OS issue | 710 / 38,578 / 3.19 | 693 / 37,854 / 3.39 | 16 / 722 / 0.16 | 1 / 1 / 0.78 | 50 / 4,326 / 0.68 |
| Memory (RAM) | 22 / 7,480 / 21.58 | 6 / 3,138 / 499.99 | 6 / 560 / 3.49 | 10 / 3,782 / 21.58 | 0 / 0 /  |

## 5. Can it be predicted? One-input checks, no model

Script `p5_signals.py`, files `p5_*.csv`. **Rows** = PC x Saturday S, training Saturdays W22-W31 only (the PC has 7+ days with telemetry in the 43 days ending the day before S). **Label** of a candidate = the PC has a P ticket of that issue opened in [S, S+7). **Inputs**: (a) the score of each of 15 reading families (mean over the family's columns that have a value of the within-Saturday percentile rank, over all eligible PCs, of the column's mean over S-7..S-1; direction fixed beforehand: disk_free and perf_score bad when low, every other column bad when high; nothing fitted); (b) the PC's own past tickets: tickets of the same issue in the 28 and the 90 days before S, tickets of any issue in the 28 days. A row without any value for a family is not scored; the AUC is on scored rows and the share of the issue's cases that are scored is written beside it (a family that exists for part of the PCs can show a high AUC only because of which PCs have it). Three AUCs: the raw one-input ROC-AUC with the fixed direction (`p5_auc_one_input.csv` column auc_fixed_direction); **the AUC inside classes** (PC type x 'has battery values', a laptop proxy; pooled over classes with the weights n_pos x n_neg: the chance that a case outranks a non-case of the same class, which removes 'laptop or desktop' and 'Mac or Windows'); and the best-direction value max(AUC, 1-AUC). In the tables below the within-class best-direction AUC is used. **No selection correction:** the best of 18 inputs is reported, so a value under about 0.53 is noise for 500 cases (standard error 0.01-0.013) and under about 0.62 for 30 cases (standard error 0.05); the verdict in section 6 asks for 3 standard errors.

### 5.1 Cases per block (the 30-case floor)

Cases = PC x Saturday rows with at least one ticket of the issue in the next 7 days, among PCs with readings (train W22-W31 and validation W32-W36). Test W37-W41 and live W42-W43: tickets counted only (no readings read, so no case is built). '<30' marks a block under the floor. ALL PCs, then by type; current rules, proposed versions, new candidate and variants (all candidates and types are in `p5_cases_by_block.csv`).

| candidate | PC type | cases train | cases validation | tickets W05-W21 | tickets test | tickets live | eligible PC-weeks train | cases per 1,000 PC-weeks train | validation |
|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | ALL PCs | 1,909 | 739 | 2,781 | 930 | 228 | 3,264,886 | 0.58 | 0.42 |
| Slow / unresponsive | Windows | 1,532 | 614 | 2,143 | 748 | 172 | 2,709,020 | 0.57 | 0.43 |
| Slow / unresponsive | Mac | 226 | 101 | 368 | 163 | 53 | 354,644 | 0.64 | 0.53 |
| Slow / unresponsive | VM | 151 | 24<30 | 270 | 19<30 | 3<30 | 201,222 | 0.75 | 0.17 |
| Freezing / hanging | ALL PCs | 374 | 204 | 629 | 242 | 55 | 3,264,886 | 0.12 | 0.12 |
| Freezing / hanging | Windows | 257 | 150 | 454 | 189 | 36 | 2,709,020 | 0.10 | 0.10 |
| Freezing / hanging | Mac | 91 | 44 | 142 | 38 | 17<30 | 354,644 | 0.26 | 0.23 |
| Freezing / hanging | VM | 26<30 | 10<30 | 33 | 15<30 | 2<30 | 201,222 | 0.13 | 0.07 |
| Crash / blue screen / restart | ALL PCs | 333 | 131 | 594 | 126 | 24<30 | 3,264,886 | 0.10 | 0.07 |
| Crash / blue screen / restart | Windows | 264 | 106 | 471 | 94 | 15<30 | 2,709,020 | 0.10 | 0.07 |
| Crash / blue screen / restart | Mac | 49 | 19<30 | 77 | 30 | 8<30 | 354,644 | 0.14 | 0.10 |
| Crash / blue screen / restart | VM | 20<30 | 6<30 | 46 | 2<30 | 1<30 | 201,222 | 0.10 | 0.04 |
| Boot / power | ALL PCs | 289 | 153 | 430 | 147 | 50 | 3,264,886 | 0.09 | 0.09 |
| Boot / power | Windows | 198 | 94 | 196 | 86 | 31 | 2,709,020 | 0.07 | 0.07 |
| Boot / power | Mac | 86 | 51 | 100 | 55 | 17<30 | 354,644 | 0.24 | 0.27 |
| Boot / power | VM | 5<30 | 8<30 | 134 | 6<30 | 2<30 | 201,222 | 0.03 | 0.06 |
| Disk space / storage | ALL PCs | 502 | 197 | 704 | 211 | 48 | 3,264,886 | 0.15 | 0.11 |
| Disk space / storage | Windows | 374 | 169 | 478 | 188 | 45 | 2,709,020 | 0.14 | 0.12 |
| Disk space / storage | Mac | 24<30 | 20<30 | 31 | 19<30 | 3<30 | 354,644 | 0.07 | 0.10 |
| Disk space / storage | VM | 104 | 8<30 | 195 | 4<30 | 0<30 | 201,222 | 0.52 | 0.06 |
| Driver reinstall | ALL PCs | 810 | 219 | 675 | 150 | 46 | 3,264,886 | 0.25 | 0.12 |
| Driver reinstall | Windows | 804 | 215 | 651 | 148 | 45 | 2,709,020 | 0.30 | 0.15 |
| Driver reinstall | Mac | 3<30 | 2<30 | 15 | 2<30 | 1<30 | 354,644 | 0.01 | 0.01 |
| Driver reinstall | VM | 3<30 | 2<30 | 9 | 0<30 | 0<30 | 201,222 | 0.01 | 0.01 |
| Wi-Fi | ALL PCs | 579 | 93 | 333 | 87 | 15<30 | 3,264,886 | 0.18 | 0.05 |
| Wi-Fi | Windows | 514 | 67 | 226 | 50 | 10<30 | 2,709,020 | 0.19 | 0.05 |
| Wi-Fi | Mac | 58 | 22<30 | 103 | 36 | 5<30 | 354,644 | 0.16 | 0.12 |
| Wi-Fi | VM | 7<30 | 4<30 | 4 | 1<30 | 0<30 | 201,222 | 0.04 | 0.03 |
| Battery / charger | ALL PCs | 85 | 37 | 122 | 32 | 15<30 | 3,264,886 | 0.03 | 0.02 |
| Battery / charger | Windows | 51 | 24<30 | 70 | 22<30 | 11<30 | 2,709,020 | 0.02 | 0.02 |
| Battery / charger | Mac | 34 | 13<30 | 51 | 10<30 | 4<30 | 354,644 | 0.10 | 0.07 |
| Battery / charger | VM | 0<30 | 0<30 | 1 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Windows OS issue | ALL PCs | 490 | 206 | 523 | 251 | 62 | 3,264,886 | 0.15 | 0.12 |
| Windows OS issue | Windows | 479 | 195 | 506 | 239 | 56 | 2,709,020 | 0.18 | 0.14 |
| Windows OS issue | Mac | 10<30 | 11<30 | 17 | 11<30 | 6<30 | 354,644 | 0.03 | 0.06 |
| Windows OS issue | VM | 1<30 | 0<30 | 0 | 1<30 | 0<30 | 201,222 | 0.01 | 0.00 |
| Component failure | ALL PCs | 996 | 570 | 821 | 519 | 144 | 3,264,886 | 0.30 | 0.32 |
| Component failure | Windows | 731 | 366 | 561 | 332 | 75 | 2,709,020 | 0.27 | 0.26 |
| Component failure | Mac | 265 | 200 | 257 | 187 | 69 | 354,644 | 0.75 | 1.05 |
| Component failure | VM | 0<30 | 4<30 | 3 | 0<30 | 0<30 | 201,222 | 0.00 | 0.03 |
| PC offline | ALL PCs | 533 | 289 | 1,175 | 403 | 37 | 3,264,886 | 0.16 | 0.16 |
| PC offline | Windows | 531 | 289 | 1,172 | 403 | 37 | 2,709,020 | 0.20 | 0.20 |
| PC offline | Mac | 0<30 | 0<30 | 2 | 0<30 | 0<30 | 354,644 | 0.00 | 0.00 |
| PC offline | VM | 2<30 | 0<30 | 1 | 0<30 | 0<30 | 201,222 | 0.01 | 0.00 |
| Network connectivity | ALL PCs | 1,028 | 459 | 1,609 | 556 | 128 | 3,264,886 | 0.32 | 0.26 |
| Network connectivity | Windows | 690 | 297 | 864 | 330 | 69 | 2,709,020 | 0.26 | 0.21 |
| Network connectivity | Mac | 330 | 158 | 728 | 218 | 59 | 354,644 | 0.93 | 0.83 |
| Network connectivity | VM | 8<30 | 4<30 | 17 | 8<30 | 0<30 | 201,222 | 0.04 | 0.03 |
| PC whole-unit / hardware replacement | ALL PCs | 1,148 | 888 | 476 | 822 | 212 | 3,264,886 | 0.35 | 0.51 |
| PC whole-unit / hardware replacement | Windows | 1,027 | 790 | 393 | 744 | 176 | 2,709,020 | 0.38 | 0.55 |
| PC whole-unit / hardware replacement | Mac | 121 | 95 | 82 | 78 | 36 | 354,644 | 0.34 | 0.50 |
| PC whole-unit / hardware replacement | VM | 0<30 | 3<30 | 1 | 0<30 | 0<30 | 201,222 | 0.00 | 0.02 |
| Monitor / display / screen | ALL PCs | 1,106 | 534 | 1,853 | 610 | 178 | 3,264,886 | 0.34 | 0.30 |
| Monitor / display / screen | Windows | 854 | 408 | 1,412 | 448 | 116 | 2,709,020 | 0.32 | 0.29 |
| Monitor / display / screen | Mac | 165 | 102 | 297 | 141 | 58 | 354,644 | 0.47 | 0.54 |
| Monitor / display / screen | VM | 87 | 24<30 | 144 | 21<30 | 4<30 | 201,222 | 0.43 | 0.17 |
| Memory (RAM) | ALL PCs | 13<30 | 4<30 | 25 | 7<30 | 3<30 | 3,264,886 | 0.00 | 0.00 |
| Memory (RAM) | Windows | 2<30 | 2<30 | 4 | 5<30 | 3<30 | 2,709,020 | 0.00 | 0.00 |
| Memory (RAM) | Mac | 5<30 | 1<30 | 6 | 0<30 | 0<30 | 354,644 | 0.01 | 0.01 |
| Memory (RAM) | VM | 6<30 | 1<30 | 15 | 2<30 | 0<30 | 201,222 | 0.03 | 0.01 |
| Peripherals / cables | ALL PCs | 640 | 423 | 786 | 444 | 156 | 3,264,886 | 0.20 | 0.24 |
| Peripherals / cables | Windows | 483 | 299 | 533 | 306 | 115 | 2,709,020 | 0.18 | 0.21 |
| Peripherals / cables | Mac | 155 | 124 | 250 | 138 | 41 | 354,644 | 0.44 | 0.65 |
| Peripherals / cables | VM | 2<30 | 0<30 | 3 | 0<30 | 0<30 | 201,222 | 0.01 | 0.00 |
| PC troubleshooting (generic) | ALL PCs | 486 | 270 | 981 | 374 | 132 | 3,264,886 | 0.15 | 0.15 |
| PC troubleshooting (generic) | Windows | 486 | 270 | 981 | 374 | 132 | 2,709,020 | 0.18 | 0.19 |
| PC troubleshooting (generic) | Mac | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 354,644 | 0.00 | 0.00 |
| PC troubleshooting (generic) | VM | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| PC failure report (MX, falla) | ALL PCs | 505 | 314 | 1,015 | 311 | 95 | 3,264,886 | 0.15 | 0.18 |
| PC failure report (MX, falla) | Windows | 501 | 310 | 999 | 308 | 94 | 2,709,020 | 0.18 | 0.22 |
| PC failure report (MX, falla) | Mac | 1<30 | 1<30 | 2 | 0<30 | 0<30 | 354,644 | 0.00 | 0.01 |
| PC failure report (MX, falla) | VM | 3<30 | 3<30 | 14 | 3<30 | 1<30 | 201,222 | 0.01 | 0.02 |
| Hardware issue validation | ALL PCs | 514 | 285 | 361 | 229 | 88 | 3,264,886 | 0.16 | 0.16 |
| Hardware issue validation | Windows | 399 | 212 | 261 | 162 | 55 | 2,709,020 | 0.15 | 0.15 |
| Hardware issue validation | Mac | 115 | 73 | 99 | 67 | 33 | 354,644 | 0.32 | 0.39 |
| Hardware issue validation | VM | 0<30 | 0<30 | 1 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Headset / camera / audio | ALL PCs | 357 | 183 | 592 | 192 | 55 | 3,264,886 | 0.11 | 0.10 |
| Headset / camera / audio | Windows | 319 | 159 | 534 | 167 | 47 | 2,709,020 | 0.12 | 0.11 |
| Headset / camera / audio | Mac | 20<30 | 10<30 | 48 | 19<30 | 5<30 | 354,644 | 0.06 | 0.05 |
| Headset / camera / audio | VM | 18<30 | 14<30 | 10 | 6<30 | 3<30 | 201,222 | 0.09 | 0.10 |
| Notebook / desktop incident (CL) | ALL PCs | 313 | 144 | 453 | 267 | 93 | 3,264,886 | 0.10 | 0.08 |
| Notebook / desktop incident (CL) | Windows | 312 | 142 | 451 | 260 | 92 | 2,709,020 | 0.12 | 0.10 |
| Notebook / desktop incident (CL) | Mac | 1<30 | 1<30 | 2 | 4<30 | 1<30 | 354,644 | 0.00 | 0.01 |
| Notebook / desktop incident (CL) | VM | 0<30 | 1<30 | 0 | 3<30 | 0<30 | 201,222 | 0.00 | 0.01 |
| Peripherals validation / request | ALL PCs | 343 | 248 | 258 | 280 | 72 | 3,264,886 | 0.10 | 0.14 |
| Peripherals validation / request | Windows | 267 | 181 | 177 | 196 | 51 | 2,709,020 | 0.10 | 0.13 |
| Peripherals validation / request | Mac | 75 | 67 | 81 | 84 | 21<30 | 354,644 | 0.21 | 0.35 |
| Peripherals validation / request | VM | 1<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.01 | 0.00 |
| Keyboard / mouse / dock | ALL PCs | 304 | 161 | 367 | 177 | 63 | 3,264,886 | 0.09 | 0.09 |
| Keyboard / mouse / dock | Windows | 271 | 141 | 313 | 157 | 52 | 2,709,020 | 0.10 | 0.10 |
| Keyboard / mouse / dock | Mac | 31 | 19<30 | 50 | 19<30 | 11<30 | 354,644 | 0.09 | 0.10 |
| Keyboard / mouse / dock | VM | 2<30 | 1<30 | 4 | 1<30 | 0<30 | 201,222 | 0.01 | 0.01 |
| Physical damage | ALL PCs | 184 | 154 | 218 | 161 | 52 | 3,264,886 | 0.06 | 0.09 |
| Physical damage | Windows | 118 | 93 | 134 | 99 | 30 | 2,709,020 | 0.04 | 0.07 |
| Physical damage | Mac | 66 | 61 | 84 | 62 | 22<30 | 354,644 | 0.19 | 0.32 |
| Physical damage | VM | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Mac hardware | ALL PCs | 204 | 171 | 165 | 143 | 68 | 3,264,886 | 0.06 | 0.10 |
| Mac hardware | Windows | 5<30 | 9<30 | 2 | 7<30 | 1<30 | 2,709,020 | 0.00 | 0.01 |
| Mac hardware | Mac | 199 | 161 | 163 | 136 | 67 | 354,644 | 0.56 | 0.85 |
| Mac hardware | VM | 0<30 | 1<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.01 |
| Recovery lock (Mac) | ALL PCs | 147 | 68 | 202 | 75 | 41 | 3,264,886 | 0.04 | 0.04 |
| Recovery lock (Mac) | Windows | 0<30 | 0<30 | 5 | 0<30 | 0<30 | 2,709,020 | 0.00 | 0.00 |
| Recovery lock (Mac) | Mac | 147 | 68 | 197 | 75 | 41 | 354,644 | 0.41 | 0.36 |
| Recovery lock (Mac) | VM | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Laptop repair (CAM) | ALL PCs | 108 | 56 | 176 | 87 | 13<30 | 3,264,886 | 0.03 | 0.03 |
| Laptop repair (CAM) | Windows | 108 | 56 | 176 | 87 | 13<30 | 2,709,020 | 0.04 | 0.04 |
| Laptop repair (CAM) | Mac | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 354,644 | 0.00 | 0.00 |
| Laptop repair (CAM) | VM | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| End of life hardware | ALL PCs | 145 | 85 | 107 | 83 | 26<30 | 3,264,886 | 0.04 | 0.05 |
| End of life hardware | Windows | 116 | 63 | 85 | 63 | 22<30 | 2,709,020 | 0.04 | 0.04 |
| End of life hardware | Mac | 29<30 | 22<30 | 19 | 19<30 | 4<30 | 354,644 | 0.08 | 0.12 |
| End of life hardware | VM | 0<30 | 0<30 | 3 | 1<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| KVM switch | ALL PCs | 63 | 38 | 155 | 53 | 16<30 | 3,264,886 | 0.02 | 0.02 |
| KVM switch | Windows | 63 | 38 | 155 | 53 | 16<30 | 2,709,020 | 0.02 | 0.03 |
| KVM switch | Mac | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 354,644 | 0.00 | 0.00 |
| KVM switch | VM | 0<30 | 0<30 | 0 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Network connectivity (proposed C1) | ALL PCs | 578 | 246 | 887 | 285 | 64 | 3,264,886 | 0.18 | 0.14 |
| Network connectivity (proposed C1) | Windows | 425 | 180 | 561 | 185 | 41 | 2,709,020 | 0.16 | 0.13 |
| Network connectivity (proposed C1) | Mac | 145 | 64 | 313 | 92 | 23<30 | 354,644 | 0.41 | 0.34 |
| Network connectivity (proposed C1) | VM | 8<30 | 2<30 | 13 | 8<30 | 0<30 | 201,222 | 0.04 | 0.01 |
| Freezing / hanging (proposed C2) | ALL PCs | 316 | 182 | 567 | 232 | 52 | 3,264,886 | 0.10 | 0.10 |
| Freezing / hanging (proposed C2) | Windows | 234 | 140 | 425 | 187 | 35 | 2,709,020 | 0.09 | 0.10 |
| Freezing / hanging (proposed C2) | Mac | 76 | 37 | 131 | 36 | 16<30 | 354,644 | 0.21 | 0.20 |
| Freezing / hanging (proposed C2) | VM | 6<30 | 5<30 | 11 | 9<30 | 1<30 | 201,222 | 0.03 | 0.04 |
| Disk space / storage (proposed C3) | ALL PCs | 368 | 127 | 514 | 152 | 38 | 3,264,886 | 0.11 | 0.07 |
| Disk space / storage (proposed C3) | Windows | 249 | 105 | 310 | 132 | 36 | 2,709,020 | 0.09 | 0.07 |
| Disk space / storage (proposed C3) | Mac | 19<30 | 16<30 | 21 | 16<30 | 2<30 | 354,644 | 0.05 | 0.08 |
| Disk space / storage (proposed C3) | VM | 100 | 6<30 | 183 | 4<30 | 0<30 | 201,222 | 0.50 | 0.04 |
| Boot / power (proposed C4) | ALL PCs | 250 | 141 | 365 | 122 | 47 | 3,264,886 | 0.08 | 0.08 |
| Boot / power (proposed C4) | Windows | 169 | 89 | 153 | 70 | 30 | 2,709,020 | 0.06 | 0.06 |
| Boot / power (proposed C4) | Mac | 79 | 50 | 92 | 52 | 17<30 | 354,644 | 0.22 | 0.26 |
| Boot / power (proposed C4) | VM | 2<30 | 2<30 | 120 | 0<30 | 0<30 | 201,222 | 0.01 | 0.01 |
| Monitor / display / screen (proposed C5) | ALL PCs | 1,044 | 514 | 1,753 | 594 | 171 | 3,264,886 | 0.32 | 0.29 |
| Monitor / display / screen (proposed C5) | Windows | 826 | 399 | 1,375 | 442 | 114 | 2,709,020 | 0.30 | 0.28 |
| Monitor / display / screen (proposed C5) | Mac | 145 | 92 | 276 | 131 | 53 | 354,644 | 0.41 | 0.48 |
| Monitor / display / screen (proposed C5) | VM | 73 | 23<30 | 102 | 21<30 | 4<30 | 201,222 | 0.36 | 0.16 |
| Wi-Fi (proposed C6) | ALL PCs | 566 | 81 | 310 | 72 | 12<30 | 3,264,886 | 0.17 | 0.05 |
| Wi-Fi (proposed C6) | Windows | 506 | 58 | 207 | 38 | 7<30 | 2,709,020 | 0.19 | 0.04 |
| Wi-Fi (proposed C6) | Mac | 53 | 19<30 | 99 | 33 | 5<30 | 354,644 | 0.15 | 0.10 |
| Wi-Fi (proposed C6) | VM | 7<30 | 4<30 | 4 | 1<30 | 0<30 | 201,222 | 0.04 | 0.03 |
| Battery / charger (proposed C7) | ALL PCs | 166 | 102 | 234 | 87 | 32 | 3,264,886 | 0.05 | 0.06 |
| Battery / charger (proposed C7) | Windows | 96 | 57 | 118 | 55 | 20<30 | 2,709,020 | 0.04 | 0.04 |
| Battery / charger (proposed C7) | Mac | 70 | 45 | 115 | 32 | 12<30 | 354,644 | 0.20 | 0.24 |
| Battery / charger (proposed C7) | VM | 0<30 | 0<30 | 1 | 0<30 | 0<30 | 201,222 | 0.00 | 0.00 |
| Keyboard / mouse / dock (proposed C8) | ALL PCs | 316 | 169 | 397 | 186 | 64 | 3,264,886 | 0.10 | 0.10 |
| Keyboard / mouse / dock (proposed C8) | Windows | 279 | 146 | 334 | 165 | 53 | 2,709,020 | 0.10 | 0.10 |
| Keyboard / mouse / dock (proposed C8) | Mac | 35 | 22<30 | 59 | 20<30 | 11<30 | 354,644 | 0.10 | 0.12 |
| Keyboard / mouse / dock (proposed C8) | VM | 2<30 | 1<30 | 4 | 1<30 | 0<30 | 201,222 | 0.01 | 0.01 |
| Slow / unresponsive (proposed C9) | ALL PCs | 1,807 | 702 | 2,581 | 891 | 222 | 3,264,886 | 0.55 | 0.40 |
| Slow / unresponsive (proposed C9) | Windows | 1,479 | 596 | 2,037 | 719 | 168 | 2,709,020 | 0.55 | 0.42 |
| Slow / unresponsive (proposed C9) | Mac | 214 | 91 | 343 | 155 | 52 | 354,644 | 0.60 | 0.48 |
| Slow / unresponsive (proposed C9) | VM | 114 | 15<30 | 201 | 17<30 | 2<30 | 201,222 | 0.57 | 0.11 |
| Component failure (proposed C10) | ALL PCs | 655 | 326 | 654 | 316 | 89 | 3,264,886 | 0.20 | 0.19 |
| Component failure (proposed C10) | Windows | 490 | 201 | 473 | 197 | 45 | 2,709,020 | 0.18 | 0.14 |
| Component failure (proposed C10) | Mac | 165 | 123 | 178 | 119 | 44 | 354,644 | 0.47 | 0.65 |
| Component failure (proposed C10) | VM | 0<30 | 2<30 | 3 | 0<30 | 0<30 | 201,222 | 0.00 | 0.01 |
| Hardware category, no fault word in the title (new) | ALL PCs | 2,540 | 1,081 | 4,159 | 1,635 | 522 | 3,264,886 | 0.78 | 0.61 |
| Hardware category, no fault word in the title (new) | Windows | 2,191 | 957 | 3,504 | 1,086 | 323 | 2,709,020 | 0.81 | 0.67 |
| Hardware category, no fault word in the title (new) | Mac | 306 | 109 | 587 | 536 | 191 | 354,644 | 0.86 | 0.57 |
| Hardware category, no fault word in the title (new) | VM | 43 | 15<30 | 68 | 13<30 | 8<30 | 201,222 | 0.21 | 0.11 |
| Crash: application crash only (split of Crash / blue screen / restart) | ALL PCs | 196 | 71 | 315 | 69 | 17<30 | 3,264,886 | 0.06 | 0.04 |
| Crash: application crash only (split of Crash / blue screen / restart) | Windows | 151 | 60 | 241 | 51 | 10<30 | 2,709,020 | 0.06 | 0.04 |
| Crash: application crash only (split of Crash / blue screen / restart) | Mac | 31 | 8<30 | 45 | 16<30 | 6<30 | 354,644 | 0.09 | 0.04 |
| Crash: application crash only (split of Crash / blue screen / restart) | VM | 14<30 | 3<30 | 29 | 2<30 | 1<30 | 201,222 | 0.07 | 0.02 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | ALL PCs | 137 | 60 | 279 | 57 | 7<30 | 3,264,886 | 0.04 | 0.03 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | Windows | 113 | 46 | 230 | 43 | 5<30 | 2,709,020 | 0.04 | 0.03 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | Mac | 18<30 | 11<30 | 32 | 14<30 | 2<30 | 354,644 | 0.05 | 0.06 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | VM | 6<30 | 3<30 | 17 | 0<30 | 0<30 | 201,222 | 0.03 | 0.02 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | ALL PCs | 2,137 | 879 | 3,147 | 1,051 | 257 | 3,264,886 | 0.66 | 0.50 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | Windows | 1,656 | 713 | 2,364 | 827 | 187 | 2,709,020 | 0.61 | 0.50 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | Mac | 305 | 137 | 482 | 194 | 66 | 354,644 | 0.86 | 0.72 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | VM | 176 | 29<30 | 301 | 30 | 4<30 | 201,222 | 0.88 | 0.20 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | ALL PCs | 2,414 | 991 | 3,444 | 1,180 | 290 | 3,264,886 | 0.74 | 0.56 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | Windows | 1,930 | 821 | 2,659 | 952 | 217 | 2,709,020 | 0.71 | 0.58 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | Mac | 307 | 141 | 484 | 198 | 69 | 354,644 | 0.87 | 0.74 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | VM | 177 | 29<30 | 301 | 30 | 4<30 | 201,222 | 0.88 | 0.20 |

### 5.2 One-input AUC inside classes, ALL PCs (best direction): every reading family and the PC's own past tickets

A * marks a family that scores fewer than half of the issue's cases (the AUC then says which PCs have the family, not whether the PC fails; the Wi-Fi table, for example, exists for ~3% of the PCs); such values are never used as the best input in section 6.

| issue | telemetry | events | system_events | battery | hygiene | perf_summary | wifi | netadapter | dhcp | crash | topproc | appperf | drverr | gpu | perfevent | hist same 28d | hist same 90d | hist any 28d |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 0.568 | 0.568 | 0.534 | 0.545 | 0.529 | 0.587 | 0.520* | 0.538 | 0.554 | 0.547 | 0.588 | 0.529 | 0.507 | 0.622 | 0.564 | 0.542 | 0.570 | 0.615 |
| Freezing / hanging | 0.590 | 0.548 | 0.543 | 0.523 | 0.532 | 0.532 | 0.593* | 0.526 | 0.541 | 0.517 | 0.523 | 0.521 | 0.550 | 0.573 | 0.580 | 0.522 | 0.533 | 0.567 |
| Crash / blue screen / restart | 0.550 | 0.543 | 0.607 | 0.561 | 0.576 | 0.517 | 0.547* | 0.557 | 0.576 | 0.526 | 0.590 | 0.530 | 0.505 | 0.606 | 0.518 | 0.515 | 0.526 | 0.579 |
| Boot / power | 0.589 | 0.554 | 0.557 | 0.577 | 0.584 | 0.549 | 0.696* | 0.548 | 0.551 | 0.552 | 0.552 | 0.523 | 0.543 | 0.527 | 0.523 | 0.507 | 0.512 | 0.568 |
| Disk space / storage | 0.699 | 0.730 | 0.700 | 0.625* | 0.763 | 0.508 | 0.512* | 0.779 | 0.524 | 0.610 | 0.556 | 0.610 | 0.572 | 0.674 | 0.626 | 0.560 | 0.636 | 0.570 |
| Driver reinstall | 0.603 | 0.577 | 0.539 | 0.554 | 0.584 | 0.689 | 0.508* | 0.536 | 0.560 | 0.532 | 0.526 | 0.559 | 0.574 | 0.568 | 0.617 | 0.538 | 0.543 | 0.620 |
| Wi-Fi | 0.500 | 0.510 | 0.539 | 0.512 | 0.579 | 0.541 | 0.525* | 0.536 | 0.591 | 0.522 | 0.511 | 0.510 | 0.561 | 0.555 | 0.541 | 0.522 | 0.528 | 0.553 |
| Battery / charger | 0.636 | 0.687 | 0.582 | 0.535 | 0.622 | 0.547 | 0.951* | 0.599 | 0.509 | 0.541 | 0.578 | 0.565 | 0.554 | 0.677 | 0.579 | 0.506 | 0.516 | 0.516 |
| Windows OS issue | 0.639 | 0.560 | 0.635 | 0.564* | 0.538 | 0.597 | 0.609* | 0.591 | 0.562 | 0.552 | 0.542 | 0.584 | 0.592 | 0.526 | 0.569 | 0.504 | 0.518 | 0.558 |
| Component failure | 0.530 | 0.553 | 0.573 | 0.594 | 0.556 | 0.561 | 0.501* | 0.540 | 0.509 | 0.515 | 0.581 | 0.516 | 0.504 | 0.561 | 0.562 | 0.513 | 0.524 | 0.586 |
| PC offline | 0.631 | 0.601 | 0.555 | 0.501* | 0.576 | 0.532 | 0.672* | 0.540 | 0.517 | 0.571 | 0.519 | 0.567 | 0.558 | 0.542 | 0.593 | 0.544 | 0.553 | 0.573 |
| Network connectivity | 0.539 | 0.503 | 0.549 | 0.565 | 0.544 | 0.555 | 0.521* | 0.522 | 0.535 | 0.502 | 0.518 | 0.535 | 0.508 | 0.513 | 0.519 | 0.515 | 0.527 | 0.571 |
| PC whole-unit / hardware replacement | 0.523 | 0.516 | 0.539 | 0.520* | 0.675 | 0.575 | 0.571* | 0.526 | 0.584 | 0.543 | 0.510 | 0.503 | 0.515 | 0.515 | 0.513 | 0.506 | 0.511 | 0.548 |
| Monitor / display / screen | 0.507 | 0.525 | 0.514 | 0.554* | 0.541 | 0.565 | 0.537* | 0.536 | 0.536 | 0.553 | 0.516 | 0.528 | 0.523 | 0.516 | 0.531 | 0.523 | 0.537 | 0.563 |
| Memory (RAM) | 0.572 | 0.551 | 0.774 | 0.665* | 0.649 | 0.711 |  | 0.548 | 0.520 | 0.724 | 0.724 | 0.721 | 0.590 | 0.575 | 0.515 | 0.518 | 0.518 | 0.759 |
| Peripherals / cables | 0.537 | 0.549 | 0.554 | 0.576 | 0.561 | 0.577 | 0.507* | 0.551 | 0.579 | 0.513 | 0.561 | 0.525 | 0.529 | 0.600 | 0.563 | 0.514 | 0.528 | 0.584 |
| PC troubleshooting (generic) | 0.599 | 0.528 | 0.555 | 0.675* | 0.539 | 0.617 | 0.725* | 0.569 | 0.534 | 0.573 | 0.505 | 0.622 | 0.524 | 0.501 | 0.529 | 0.514 | 0.528 | 0.578 |
| PC failure report (MX, falla) | 0.746 | 0.734 | 0.669 | 0.596* | 0.857 | 0.528 | 0.557* | 0.747 | 0.592 | 0.652 | 0.530 | 0.664 | 0.627 | 0.628 | 0.699 | 0.538 | 0.576 | 0.538 |
| Hardware issue validation | 0.530 | 0.512 | 0.634 | 0.652 | 0.600 | 0.534 | 0.503* | 0.545 | 0.529 | 0.540 | 0.575 | 0.530 | 0.507 | 0.526 | 0.534 | 0.511 | 0.518 | 0.573 |
| Headset / camera / audio | 0.631 | 0.578 | 0.561 | 0.582 | 0.578 | 0.642 | 0.537* | 0.658 | 0.572 | 0.585 | 0.597 | 0.524 | 0.533 | 0.656 | 0.609 | 0.526 | 0.547 | 0.645 |
| Notebook / desktop incident (CL) | 0.608 | 0.661 | 0.513 | 0.578 | 0.796 | 0.525 | 0.545* | 0.607 | 0.682 | 0.613 | 0.541 | 0.572 | 0.678 | 0.617 | 0.655 | 0.534 | 0.552 | 0.529 |
| Peripherals validation / request | 0.595 | 0.574 | 0.565 | 0.658 | 0.601 | 0.615 | 0.604* | 0.619 | 0.605 | 0.557 | 0.573 | 0.531 | 0.556 | 0.600 | 0.595 | 0.511 | 0.518 | 0.612 |
| Keyboard / mouse / dock | 0.564 | 0.557 | 0.546 | 0.546 | 0.545 | 0.547 | 0.507* | 0.531 | 0.630 | 0.605 | 0.609 | 0.580 | 0.508 | 0.699 | 0.534 | 0.521 | 0.534 | 0.604 |
| Physical damage | 0.581 | 0.518 | 0.522 | 0.537 | 0.606 | 0.590 | 0.642* | 0.592 | 0.527 | 0.572 | 0.560 | 0.508 | 0.541 | 0.581 | 0.542 | 0.504 | 0.505 | 0.531 |
| Mac hardware | 0.543 | 0.556 | 0.702* | 0.557 | 0.708* | 0.537 | 0.762* | 0.549 | 0.595* | 0.578 | 0.531 | 0.532 | 0.516* | 0.583* | 0.522 | 0.504 | 0.510 | 0.558 |
| Recovery lock (Mac) | 0.577 | 0.535 |  | 0.516 |  | 0.563 |  | 0.537 |  | 0.551 | 0.543 | 0.502 |  |  | 0.524 | 0.526 | 0.528 | 0.570 |
| Laptop repair (CAM) | 0.614 | 0.639 | 0.537 | 0.559 | 0.819 | 0.572 | 0.857* | 0.657 | 0.646 | 0.610 | 0.569 | 0.508 | 0.697 | 0.684 | 0.679 | 0.555 | 0.622 | 0.553 |
| End of life hardware | 0.599 | 0.552 | 0.558 | 0.605 | 0.597 | 0.554 | 0.552* | 0.670 | 0.507 | 0.559 | 0.561 | 0.567 | 0.538 | 0.606 | 0.514 | 0.508 | 0.510 | 0.545 |
| KVM switch | 0.530 | 0.622 | 0.590 |  | 0.539 | 0.773 |  | 0.654 | 0.546 | 0.791 | 0.718 | 0.744 | 0.519 | 0.814 | 0.669 | 0.524 | 0.539 | 0.578 |
| Network connectivity (proposed C1) | 0.536 | 0.512 | 0.534 | 0.530 | 0.500 | 0.544 | 0.511* | 0.505 | 0.504 | 0.513 | 0.514 | 0.542 | 0.546 | 0.512 | 0.516 | 0.509 | 0.517 | 0.558 |
| Freezing / hanging (proposed C2) | 0.593 | 0.550 | 0.548 | 0.511* | 0.530 | 0.528 | 0.572* | 0.520 | 0.541 | 0.518 | 0.533 | 0.519 | 0.549 | 0.574 | 0.583 | 0.523 | 0.533 | 0.569 |
| Disk space / storage (proposed C3) | 0.686 | 0.703 | 0.689 | 0.600* | 0.711 | 0.522 | 0.641* | 0.741 | 0.506 | 0.613 | 0.531 | 0.606 | 0.558 | 0.664 | 0.603 | 0.537 | 0.581 | 0.557 |
| Boot / power (proposed C4) | 0.576 | 0.560 | 0.556 | 0.575 | 0.582 | 0.536 | 0.696* | 0.542 | 0.541 | 0.538 | 0.551 | 0.514 | 0.535 | 0.515 | 0.542 | 0.508 | 0.509 | 0.559 |
| Monitor / display / screen (proposed C5) | 0.506 | 0.525 | 0.515 | 0.552* | 0.541 | 0.563 | 0.564* | 0.535 | 0.537 | 0.556 | 0.517 | 0.530 | 0.522 | 0.519 | 0.530 | 0.524 | 0.538 | 0.561 |
| Wi-Fi (proposed C6) | 0.501 | 0.510 | 0.539 | 0.510 | 0.578 | 0.544 | 0.525* | 0.539 | 0.591 | 0.523 | 0.508 | 0.514 | 0.565 | 0.557 | 0.542 | 0.522 | 0.528 | 0.553 |
| Battery / charger (proposed C7) | 0.602 | 0.633 | 0.549 | 0.560 | 0.596 | 0.531 | 0.558* | 0.602 | 0.505 | 0.513 | 0.573 | 0.550 | 0.565 | 0.611 | 0.572 | 0.508 | 0.514 | 0.515 |
| Keyboard / mouse / dock (proposed C8) | 0.563 | 0.556 | 0.545 | 0.544 | 0.546 | 0.542 | 0.507* | 0.534 | 0.629 | 0.606 | 0.610 | 0.579 | 0.508 | 0.698 | 0.532 | 0.521 | 0.533 | 0.603 |
| Slow / unresponsive (proposed C9) | 0.569 | 0.571 | 0.531 | 0.544 | 0.529 | 0.590 | 0.529* | 0.539 | 0.552 | 0.548 | 0.587 | 0.530 | 0.510 | 0.623 | 0.565 | 0.543 | 0.570 | 0.616 |
| Component failure (proposed C10) | 0.525 | 0.571 | 0.561 | 0.586 | 0.530 | 0.574 | 0.596* | 0.521 | 0.501 | 0.522 | 0.577 | 0.514 | 0.502 | 0.563 | 0.570 | 0.508 | 0.518 | 0.580 |
| Hardware category, no fault word in the title (new) | 0.551 | 0.506 | 0.536 | 0.526* | 0.549 | 0.591 | 0.574* | 0.524 | 0.531 | 0.564 | 0.516 | 0.577 | 0.501 | 0.514 | 0.516 | 0.538 | 0.562 | 0.567 |
| Crash: application crash only (split of Crash / blue screen / restart) | 0.545 | 0.551 | 0.592 | 0.594 | 0.575 | 0.506 | 0.506* | 0.551 | 0.606 | 0.541 | 0.607 | 0.533 | 0.503 | 0.604 | 0.519 | 0.518 | 0.529 | 0.579 |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 0.558 | 0.532 | 0.627 | 0.514 | 0.577 | 0.532 | 0.580* | 0.565 | 0.535 | 0.506 | 0.569 | 0.527 | 0.516 | 0.609 | 0.517 | 0.507 | 0.513 | 0.578 |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 0.571 | 0.555 | 0.540 | 0.545 | 0.530 | 0.582 | 0.543* | 0.530 | 0.553 | 0.547 | 0.579 | 0.523 | 0.501 | 0.618 | 0.549 | 0.540 | 0.568 | 0.609 |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 0.590 | 0.528 | 0.556 | 0.544 | 0.529 | 0.590 | 0.569* | 0.503 | 0.558 | 0.551 | 0.565 | 0.504 | 0.517 | 0.592 | 0.522 | 0.536 | 0.562 | 0.600 |

Share of the issue's cases that are scored by the family (ALL PCs): families with a value for under half of the cases are marked with the share in the best-input choice of section 6; the full table is `p5_auc_one_input.csv` (columns rows_scored, cases_scored, share_of_cases_scored, auc_fixed_direction, auc_within_class, auc_best_direction, auc_se).

| issue | telemetry | events | system_events | battery | hygiene | perf_summary | wifi | netadapter | dhcp | crash | topproc | appperf | drverr | gpu | perfevent |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 99% | 99% | 88% | 56% | 88% | 97% | 3% | 99% | 88% | 99% | 99% | 99% | 88% | 88% | 99% |
| Freezing / hanging | 99% | 99% | 75% | 51% | 75% | 97% | 3% | 99% | 75% | 99% | 99% | 99% | 75% | 75% | 99% |
| Crash / blue screen / restart | 99% | 99% | 84% | 80% | 84% | 97% | 4% | 99% | 84% | 99% | 99% | 99% | 84% | 84% | 99% |
| Boot / power | 98% | 98% | 68% | 82% | 68% | 97% | 2% | 98% | 68% | 98% | 98% | 98% | 68% | 68% | 98% |
| Disk space / storage | 100% | 100% | 95% | 20% | 95% | 93% | 1% | 100% | 95% | 100% | 100% | 100% | 95% | 95% | 100% |
| Driver reinstall | 98% | 98% | 97% | 67% | 97% | 96% | 4% | 98% | 97% | 98% | 98% | 98% | 97% | 97% | 98% |
| Wi-Fi | 97% | 97% | 87% | 94% | 87% | 95% | 5% | 97% | 87% | 97% | 97% | 97% | 87% | 87% | 97% |
| Battery / charger | 99% | 99% | 59% | 99% | 59% | 94% | 1% | 99% | 59% | 99% | 99% | 99% | 59% | 59% | 99% |
| Windows OS issue | 98% | 98% | 96% | 48% | 96% | 94% | 4% | 98% | 96% | 98% | 98% | 98% | 96% | 96% | 98% |
| Component failure | 99% | 99% | 73% | 88% | 73% | 97% | 4% | 99% | 73% | 99% | 99% | 99% | 73% | 73% | 99% |
| PC offline | 96% | 96% | 96% | 0% | 96% | 93% | 1% | 96% | 96% | 96% | 96% | 96% | 96% | 96% | 96% |
| Network connectivity | 98% | 98% | 67% | 79% | 67% | 96% | 2% | 98% | 67% | 98% | 98% | 98% | 67% | 67% | 98% |
| PC whole-unit / hardware replacement | 99% | 99% | 89% | 27% | 89% | 93% | 2% | 99% | 89% | 99% | 99% | 99% | 89% | 89% | 99% |
| Monitor / display / screen | 99% | 99% | 84% | 46% | 84% | 97% | 2% | 99% | 84% | 99% | 99% | 99% | 84% | 84% | 99% |
| Memory (RAM) | 100% | 100% | 62% | 46% | 62% | 92% | 0% | 100% | 62% | 100% | 100% | 100% | 62% | 62% | 100% |
| Peripherals / cables | 100% | 100% | 75% | 80% | 75% | 98% | 2% | 100% | 75% | 100% | 100% | 100% | 75% | 75% | 100% |
| PC troubleshooting (generic) | 99% | 99% | 99% | 0% | 99% | 96% | 0% | 99% | 99% | 99% | 99% | 99% | 99% | 99% | 99% |
| PC failure report (MX, falla) | 100% | 100% | 99% | 23% | 99% | 91% | 0% | 100% | 99% | 100% | 100% | 100% | 99% | 99% | 100% |
| Hardware issue validation | 99% | 99% | 77% | 98% | 77% | 98% | 6% | 99% | 77% | 99% | 99% | 99% | 77% | 77% | 99% |
| Headset / camera / audio | 99% | 99% | 94% | 61% | 94% | 98% | 1% | 99% | 94% | 99% | 99% | 99% | 94% | 94% | 99% |
| Notebook / desktop incident (CL) | 99% | 99% | 99% | 74% | 99% | 92% | 1% | 99% | 99% | 99% | 99% | 99% | 99% | 99% | 99% |
| Peripherals validation / request | 99% | 99% | 77% | 82% | 77% | 97% | 2% | 99% | 77% | 99% | 99% | 99% | 77% | 77% | 99% |
| Keyboard / mouse / dock | 100% | 100% | 90% | 67% | 90% | 98% | 1% | 100% | 90% | 100% | 100% | 100% | 90% | 90% | 100% |
| Physical damage | 99% | 99% | 64% | 90% | 64% | 97% | 3% | 99% | 64% | 99% | 99% | 99% | 64% | 64% | 99% |
| Mac hardware | 99% | 99% | 2% | 99% | 2% | 98% | 1% | 99% | 2% | 99% | 99% | 99% | 2% | 2% | 99% |
| Recovery lock (Mac) | 98% | 98% | 0% | 98% | 0% | 98% | 0% | 98% | 0% | 98% | 98% | 98% | 0% | 0% | 98% |
| Laptop repair (CAM) | 99% | 99% | 99% | 68% | 99% | 96% | 1% | 99% | 99% | 99% | 99% | 99% | 99% | 99% | 99% |
| End of life hardware | 100% | 100% | 80% | 90% | 80% | 98% | 8% | 100% | 80% | 100% | 100% | 100% | 80% | 80% | 100% |
| KVM switch | 100% | 100% | 100% | 0% | 100% | 100% | 0% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| Network connectivity (proposed C1) | 99% | 99% | 74% | 65% | 74% | 97% | 2% | 99% | 74% | 99% | 99% | 99% | 74% | 74% | 99% |
| Freezing / hanging (proposed C2) | 100% | 100% | 76% | 49% | 76% | 98% | 3% | 100% | 76% | 100% | 100% | 100% | 76% | 76% | 100% |
| Disk space / storage (proposed C3) | 100% | 100% | 95% | 20% | 95% | 93% | 1% | 100% | 95% | 100% | 100% | 100% | 95% | 95% | 100% |
| Boot / power (proposed C4) | 98% | 98% | 66% | 84% | 66% | 97% | 3% | 98% | 66% | 98% | 98% | 98% | 66% | 66% | 98% |
| Monitor / display / screen (proposed C5) | 99% | 99% | 85% | 45% | 85% | 97% | 2% | 99% | 85% | 99% | 99% | 99% | 85% | 85% | 99% |
| Wi-Fi (proposed C6) | 97% | 97% | 88% | 94% | 88% | 95% | 5% | 97% | 88% | 97% | 97% | 97% | 88% | 88% | 97% |
| Battery / charger (proposed C7) | 98% | 98% | 57% | 98% | 57% | 94% | 2% | 98% | 57% | 98% | 98% | 98% | 57% | 57% | 98% |
| Keyboard / mouse / dock (proposed C8) | 100% | 100% | 89% | 68% | 89% | 98% | 1% | 100% | 89% | 100% | 100% | 100% | 89% | 89% | 100% |
| Slow / unresponsive (proposed C9) | 99% | 99% | 88% | 56% | 88% | 97% | 3% | 99% | 88% | 99% | 99% | 99% | 88% | 88% | 99% |
| Component failure (proposed C10) | 99% | 99% | 74% | 84% | 74% | 97% | 4% | 99% | 74% | 99% | 99% | 99% | 74% | 74% | 99% |
| Hardware category, no fault word in the title (new) | 98% | 98% | 86% | 38% | 86% | 96% | 2% | 98% | 86% | 98% | 98% | 98% | 86% | 86% | 98% |
| Crash: application crash only (split of Crash / blue screen / restart) | 99% | 99% | 84% | 81% | 84% | 97% | 3% | 99% | 84% | 99% | 99% | 99% | 84% | 84% | 99% |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 99% | 99% | 85% | 80% | 85% | 97% | 7% | 99% | 85% | 99% | 99% | 99% | 85% | 85% | 99% |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 99% | 99% | 85% | 56% | 85% | 98% | 3% | 99% | 85% | 99% | 99% | 99% | 85% | 85% | 99% |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 99% | 99% | 86% | 54% | 86% | 97% | 3% | 99% | 86% | 99% | 99% | 99% | 86% | 86% | 99% |

### 5.3 By PC type: best input per candidate (within-class best-direction AUC; inputs that score at least half of the cases)

| issue | ALL PCs | Windows | Mac | VM |
|---|---|---|---|---|
| Slow / unresponsive | 0.622 (gpu, z 17) | 0.623 (gpu, z 16) | 0.567 (perf_summary, z 3) | 0.722 (events, z 9) |
| Freezing / hanging | 0.590 (telemetry, z 6) | 0.602 (telemetry, z 6) | 0.569 (hist any 28d, z 2) | 0.632 (dhcp, z 3) |
| Crash / blue screen / restart | 0.607 (system_events, z 6) | 0.608 (gpu, z 6) | 0.594 (appperf, z 2) | 0.636 (hygiene, z 2) |
| Boot / power | 0.589 (telemetry, z 5) | 0.610 (telemetry, z 5) | 0.591 (appperf, z 3) | 0.764 (drverr, z 2) |
| Disk space / storage | 0.779 (netadapter, z 21) | 0.786 (netadapter, z 19) | 0.601 (netadapter, z 2) | 0.833 (telemetry, z 14) |
| Driver reinstall | 0.689 (perf_summary, z 18) | 0.689 (perf_summary, z 18) | 0.939 (perf_summary, z 11) | 0.826 (netadapter, z 2) |
| Wi-Fi | 0.591 (dhcp, z 8) | 0.591 (dhcp, z 7) | 0.566 (netadapter, z 2) | 0.713 (dhcp, z 2) |
| Battery / charger | 0.687 (events, z 6) | 0.684 (events, z 5) | 0.701 (events, z 4) |  |
| Windows OS issue | 0.639 (telemetry, z 12) | 0.641 (telemetry, z 12) | 0.712 (topproc, z 2) | 0.970 (appperf, z 4) |
| Component failure | 0.594 (battery, z 9) | 0.599 (battery, z 8) | 0.615 (events, z 6) |  |
| PC offline | 0.630 (telemetry, z 13) | 0.630 (telemetry, z 13) |  | 0.810 (topproc, z 3) |
| Network connectivity | 0.571 (hist any 28d, z 8) | 0.581 (battery, z 6) | 0.547 (hist any 28d, z 3) | 0.832 (drverr, z 4) |
| PC whole-unit / hardware replacement | 0.675 (hygiene, z 19) | 0.675 (hygiene, z 19) | 0.582 (events, z 3) |  |
| Monitor / display / screen | 0.565 (perf_summary, z 8) | 0.569 (perf_summary, z 7) | 0.560 (events, z 3) | 0.678 (telemetry, z 6) |
| Memory (RAM) | 0.774 (system_events, z 3) | 0.978 (perf_summary, z 33) | 0.767 (hist any 28d, z 2) | 0.889 (hygiene, z 4) |
| Peripherals / cables | 0.600 (gpu, z 7) | 0.600 (gpu, z 7) | 0.554 (events, z 2) | 0.887 (hygiene, z 2) |
| PC troubleshooting (generic) | 0.622 (appperf, z 13) | 0.622 (appperf, z 12) |  |  |
| PC failure report (MX, falla) | 0.857 (hygiene, z 64) | 0.858 (hygiene, z 63) | 0.897 (netadapter, z 2) | 0.953 (crash, z 5) |
| Hardware issue validation | 0.652 (battery, z 11) | 0.667 (battery, z 11) | 0.587 (crash, z 3) |  |
| Headset / camera / audio | 0.658 (netadapter, z 10) | 0.663 (netadapter, z 10) | 0.601 (telemetry, z 2) | 0.751 (appperf, z 4) |
| Notebook / desktop incident (CL) | 0.796 (hygiene, z 35) | 0.796 (hygiene, z 34) | 0.965 (events, z 4) |  |
| Peripherals validation / request | 0.658 (battery, z 9) | 0.676 (battery, z 8) | 0.573 (hist any 28d, z 2) | 0.944 (netadapter, z 3) |
| Keyboard / mouse / dock | 0.699 (gpu, z 11) | 0.698 (gpu, z 11) | 0.644 (netadapter, z 3) | 0.949 (events, z 4) |
| Physical damage | 0.606 (hygiene, z 4) | 0.616 (netadapter, z 4) | 0.616 (events, z 3) |  |
| Mac hardware | 0.578 (crash, z 4) | 0.787 (hist any 28d, z 2) | 0.584 (crash, z 4) |  |
| Recovery lock (Mac) | 0.577 (telemetry, z 3) |  | 0.577 (telemetry, z 3) |  |
| Laptop repair (CAM) | 0.819 (hygiene, z 24) | 0.819 (hygiene, z 23) |  |  |
| End of life hardware | 0.670 (netadapter, z 7) | 0.681 (netadapter, z 7) | 0.703 (crash, z 4) |  |
| KVM switch | 0.814 (gpu, z 19) | 0.814 (gpu, z 19) |  |  |
| Network connectivity (proposed C1) | 0.558 (hist any 28d, z 5) | 0.559 (hist any 28d, z 4) | 0.556 (perf_summary, z 2) | 0.832 (drverr, z 4) |
| Freezing / hanging (proposed C2) | 0.593 (telemetry, z 6) | 0.606 (telemetry, z 6) | 0.575 (events, z 2) | 0.735 (system_events, z 2) |
| Disk space / storage (proposed C3) | 0.741 (netadapter, z 16) | 0.749 (netadapter, z 13) | 0.601 (appperf, z 2) | 0.848 (telemetry, z 14) |
| Boot / power (proposed C4) | 0.582 (hygiene, z 4) | 0.599 (telemetry, z 4) | 0.601 (appperf, z 3) | 0.870 (appperf, z 2) |
| Monitor / display / screen (proposed C5) | 0.563 (perf_summary, z 7) | 0.566 (perf_summary, z 7) | 0.564 (events, z 3) | 0.662 (events, z 5) |
| Wi-Fi (proposed C6) | 0.591 (dhcp, z 8) | 0.590 (dhcp, z 7) | 0.552 (perfevent, z 1) | 0.713 (dhcp, z 2) |
| Battery / charger (proposed C7) | 0.633 (events, z 6) | 0.640 (netadapter, z 5) | 0.685 (events, z 5) |  |
| Keyboard / mouse / dock (proposed C8) | 0.698 (gpu, z 12) | 0.698 (gpu, z 11) | 0.630 (netadapter, z 2) | 0.949 (events, z 4) |
| Slow / unresponsive (proposed C9) | 0.623 (gpu, z 16) | 0.624 (gpu, z 16) | 0.564 (perf_summary, z 3) | 0.710 (telemetry, z 8) |
| Component failure (proposed C10) | 0.586 (battery, z 7) | 0.586 (battery, z 6) | 0.649 (events, z 6) |  |
| Hardware category, no fault word in the title (new) | 0.591 (perf_summary, z 16) | 0.593 (perf_summary, z 16) | 0.560 (telemetry, z 4) | 0.662 (system_events, z 3) |
| Crash: application crash only (split of Crash / blue screen / restart) | 0.607 (topproc, z 5) | 0.621 (topproc, z 5) | 0.609 (appperf, z 2) | 0.670 (dhcp, z 3) |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 0.627 (system_events, z 5) | 0.627 (system_events, z 5) | 0.613 (battery, z 2) | 0.741 (netadapter, z 2) |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 0.618 (gpu, z 17) | 0.620 (gpu, z 16) | 0.562 (hist any 28d, z 4) | 0.704 (events, z 9) |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 0.600 (hist any 28d, z 16) | 0.602 (hist any 28d, z 15) | 0.565 (hist any 28d, z 4) | 0.704 (events, z 9) |

**Reading, the current 8.**

- Slow / unresponsive (current rules): ALL PCs 0.622 (gpu, signal); Windows 0.623 (gpu, signal); Mac 0.567 (perf_summary, signal); VM 0.722 (events, signal).
- Freezing / hanging (current rules): ALL PCs 0.590 (telemetry, signal); Windows 0.602 (telemetry, signal); Mac 0.569 (hist any 28d, no clear signal); VM 0.632 (dhcp, no clear signal).
- Crash / blue screen / restart (current rules): ALL PCs 0.607 (system_events, signal); Windows 0.608 (gpu, signal); Mac 0.594 (appperf, no clear signal); VM 0.636 (hygiene, no clear signal).
- Boot / power (current rules): ALL PCs 0.589 (telemetry, signal); Windows 0.610 (telemetry, signal); Mac 0.591 (appperf, no clear signal); VM 0.764 (drverr, no clear signal).
- Disk space / storage (current rules): ALL PCs 0.779 (netadapter, signal); Windows 0.786 (netadapter, signal); Mac 0.601 (netadapter, no clear signal); VM 0.833 (telemetry, signal).
- Driver reinstall (current rules): ALL PCs 0.689 (perf_summary, signal); Windows 0.689 (perf_summary, signal); Mac 0.939 (perf_summary, signal); VM 0.826 (netadapter, no clear signal).
- Wi-Fi (current rules): ALL PCs 0.591 (dhcp, signal); Windows 0.591 (dhcp, signal); Mac 0.566 (netadapter, no clear signal); VM 0.713 (dhcp, no clear signal).
- Battery / charger (current rules): ALL PCs 0.687 (events, signal); Windows 0.684 (events, signal); Mac 0.701 (events, signal); VM no AUC.

Across the 8: Disk space has the clearest reading signal (telemetry, events, disk health and network-adapter families 0.70-0.78); Battery / charger and Driver reinstall come next (0.63-0.69); Slow, Freezing, Crash, Boot / power and Wi-Fi are weak (0.58-0.62). The PC's own past tickets of any issue in the 28 days before S score 0.52-0.62 (0.55-0.62 for nine of the ten issues of the proposed set): a PC that has just had a ticket is more likely to have another one, whatever the issue, while the history of the same issue is weaker (28 days 0.51-0.56, 90 days 0.51-0.64, the top being Disk space). Mac: only Battery / charger, Component failure, Driver reinstall (3 cases) and Slow reach the signal bar; VM: only Disk space, Slow and (with a handful of cases) Windows OS issue and Memory. Windows has a signal for all 8.

Old (Windows only, `docs/eda/orion/9_top5_per_issue.csv`, case/control Cohen's d of the strongest column, matched controls): Battery / charger event_netlat max d +0.72; Boot / power cat_network_outage_status d +0.28; Crash cat_system_crash_status d +0.42; Disk space cat_disk_capacity_status d +1.22; Driver reinstall first_seen_days_ago d -0.30; Freezing app_cisco_secure_client_cpu d +0.32; Slow app_cpu_rows d +0.24; Wi-Fi max_cpu_utilization d +0.39. A d of 0.2 corresponds to an AUC of 0.556. Those are single columns chosen from hundreds on a matched case/control sample; the AUCs here are family scores on all rows, so the two are not the same measure; they agree on the order (Disk space is the clearest, Boot / power, Freezing and Wi-Fi the weakest of the 8).

## 6. The proposed issue set for ALL PCs

### 6.1 The criteria of the first analysis (quoted)

- **K1** at least 50 tickets in P (docs/eda/issues/scripts/03_issues.py: MIN_N = 50, 'An issue is listed only if it has >= 50 tickets in P')
- **K2** at least 30 in every block (03_issues.py MIN_BLOCK = 30; T3b/T3d/T4 flag_under_30; frame_v3b.yaml min_positives: 30)
- **K3** the ticket is about the PC itself (DECISIONS.md 28A: the 8 issues of issue_rules.py; the 7 hardware issues of the same file are excluded; one issue per row, one model per issue)
- **K4** Orion shows a signal (docs/eda/orion/SUMMARY.md item 9: strongest column per issue, Cohen d >= 0.2); here AUC >= 0.56 and >= 3 standard errors above 0.5
- **K5** success = tickets named correctly and their hours (DECISIONS.md 28E)

The first analysis did not write down why the seven hardware issues were left out beyond DECISIONS.md 28A ("the 7 hardware issues of the same file are excluded"); their pattern is the one in the K3 column below: orders and states (replacement, offline), peripherals (monitor, network), a generic part list. K3 here is therefore a judgement, written per candidate in `p6_issue_set.py` (KIND) with its reason. K2 is applied to cases for train and validation (readings exist) and to tickets for test; live under 30 is flagged, not cut (as in T3b). K4: AUC >= 0.56 and >= 3 standard errors above 0.5 (see section 5).

### 6.2 Ranking of every candidate (ALL PCs, one row per issue: the proposed version when one exists)

| rank (mean of 3) | issue | kind | tickets | hours capped 30 d | median h | cases train / validation | tickets test / live | best AUC (input) | verdict | reasons |
|---|---|---|---|---|---|---|---|---|---|---|
| 5.0 | PC whole-unit / hardware replacement | process, template or state | 3,631 | 479,301 | 142.71 | 1,148 / 888 | 822 / 212 | 0.675 (hygiene) | out | process, template or state: a replacement order or refresh request (Mac: 88% are the hardware-standards template), not a fault |
| 5.7 | PC failure report (MX, falla) | process, template or state | 2,305 | 129,663 | 11.43 | 505 / 314 | 311 / 95 | 0.857 (hygiene) | out | process, template or state: a country template (Mexico) |
| 7.3 | Slow / unresponsive (proposed C9) | PC fault | 6,408 | 428,850 | 1.35 | 1,807 / 702 | 891 / 222 | 0.623 (gpu) | in |  |
| 8.3 | Hardware category, no fault word in the title (new) | process, template or state | 10,536 | 682,020 | 5.34 | 2,540 / 1,081 | 1,635 / 522 | 0.591 (perf_summary) | out | process, template or state: category Hardware with a title that names no fault |
| 9.7 | Driver reinstall | PC fault | 2,053 | 111,033 | 0.95 | 810 / 219 | 150 / 46 | 0.689 (perf_summary) | in |  |
| 11.0 | Windows OS issue | PC fault | 1,585 | 136,653 | 18.65 | 490 / 206 | 251 / 62 | 0.639 (telemetry) | in |  |
| 12.0 | PC offline | process, template or state | 2,685 | 79,849 | 7.03 | 533 / 289 | 403 / 37 | 0.630 (telemetry) | out | process, template or state: the PC is offline: the absence of readings is the symptom, so readings cannot predict it |
| 12.0 | Monitor / display / screen (proposed C5) | peripheral or physical | 4,210 | 174,878 | 2.65 | 1,044 / 514 | 594 / 171 | 0.563 (perf_summary) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 12.0 | PC troubleshooting (generic) | process, template or state | 2,397 | 107,228 | 3.51 | 486 / 270 | 374 / 132 | 0.622 (appperf) | out | process, template or state: a generic troubleshooting template (Windows only) |
| 12.7 | Disk space / storage (proposed C3) | PC fault | 1,225 | 87,489 | 5.67 | 368 / 127 | 152 / 38 | 0.741 (netadapter) | in |  |
| 13.0 | Headset / camera / audio | peripheral or physical | 1,429 | 85,589 | 0.68 | 357 / 183 | 192 / 55 | 0.658 (netadapter) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 13.7 | Notebook / desktop incident (CL) | process, template or state | 1,307 | 34,104 | 3.40 | 313 / 144 | 267 / 93 | 0.796 (hygiene) | out | process, template or state: a country template (Chile) |
| 13.7 | Crash / blue screen / restart | PC fault | 1,260 | 161,121 | 25.33 | 333 / 131 | 126 / 24 | 0.607 (system_events) | in |  |
| 14.3 | Freezing / hanging (proposed C2) | PC fault | 1,390 | 138,272 | 14.91 | 316 / 182 | 232 / 52 | 0.593 (telemetry) | in |  |
| 15.0 | Peripherals / cables | peripheral or physical | 2,526 | 49,970 | 0.38 | 640 / 423 | 444 / 156 | 0.600 (gpu) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 15.7 | Keyboard / mouse / dock (proposed C8) | peripheral or physical | 1,167 | 46,844 | 0.85 | 316 / 169 | 186 / 64 | 0.698 (gpu) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 16.0 | Network connectivity (proposed C1) | PC fault | 2,140 | 127,108 | 1.48 | 578 / 246 | 285 / 64 | 0.558 (hist any 28d) | watch | no clear signal (best AUC under 0.56 or under 3 standard errors) |
| 16.3 | Hardware issue validation | process, template or state | 1,526 | 21,885 | 0.11 | 514 / 285 | 229 / 88 | 0.652 (battery) | out | process, template or state: a validation template |
| 17.0 | Component failure (proposed C10) | PC fault | 2,093 | 65,134 | 1.42 | 655 / 326 | 316 / 89 | 0.586 (battery) | in |  |
| 17.7 | Laptop repair (CAM) | process, template or state | 467 | 21,641 | 7.02 | 108 / 56 | 87 / 13 | 0.819 (hygiene) | out | process, template or state: a country template (Central America) |
| 18.7 | Wi-Fi (proposed C6) | PC fault | 1,112 | 103,085 | 3.00 | 566 / 81 | 72 / 12 | 0.591 (dhcp) | in |  |
| 19.3 | KVM switch | peripheral or physical | 330 | 10,276 | 9.12 | 63 / 38 | 53 / 16 | 0.814 (gpu) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 19.7 | Peripherals validation / request | process, template or state | 1,237 | 6,821 | 0.16 | 343 / 248 | 280 / 72 | 0.658 (battery) | out | process, template or state: a request template |
| 20.7 | Battery / charger (proposed C7) | PC fault | 638 | 22,095 | 0.59 | 166 / 102 | 87 / 32 | 0.633 (events) | in |  |
| 20.7 | Physical damage | peripheral or physical | 795 | 48,096 | 3.74 | 184 / 154 | 161 / 52 | 0.606 (hygiene) | watch | peripheral or physical: Orion has no sensor for the part itself |
| 21.0 | End of life hardware | process, template or state | 459 | 17,288 | 0.55 | 145 / 85 | 83 / 26 | 0.670 (netadapter) | out | process, template or state: a lifecycle request |
| 21.0 | Memory (RAM) | PC fault | 53 | 6,828 | 21.44 | 13 / 4 | 7 / 3 | 0.774 (system_events) | watch | under 30 cases in train or validation; under 30 test tickets; no clear signal (best AUC under 0.56 or under 3 standard errors) |
| 21.7 | Boot / power (proposed C4) | PC fault | 959 | 53,109 | 1.13 | 250 / 141 | 122 / 47 | 0.582 (hygiene) | in |  |
| 26.0 | Mac hardware | process, template or state | 785 | 9,341 | 0.09 | 204 / 171 | 143 / 68 | 0.578 (crash) | out | process, template or state: the Mac hardware-standards template |
| 28.0 | Recovery lock (Mac) | process, template or state | 561 | 3,630 | 0.37 | 147 / 68 | 75 / 41 | 0.577 (telemetry) | out | process, template or state: a lock-status request |

Rank columns (by tickets, by capped hours, by best AUC) are in `p6_candidates_all_types.csv`. The rank puts process templates and country templates high (they are many tickets and many hours, and their AUC mostly reflects which country or site the PC is in: the hygiene family, present for few countries, scores 0.80-0.86 for the Mexico / Chile / Central America templates); that is why K3 comes before the rank.

### 6.3 The proposed set, and what changes against the current 8

**Proposed set (10 issues):** Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger, Component failure, Windows OS issue. **Kept from the current 8:** Slow / unresponsive, Freezing / hanging, Crash / blue screen / restart, Boot / power, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger. **Added:** Component failure, Windows OS issue. **Dropped:** none.

| issue | rules | tickets ALL PCs | cases train / validation | tickets test / live | hours capped 30 d | median h | best AUC (input) |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | proposed rule (see issue_rules_proposal.yaml) | 6,408 | 1,807 / 702 | 891 / 222 | 428,850 | 1.35 | 0.623 (gpu) |
| Driver reinstall | current rules | 2,053 | 810 / 219 | 150 / 46 | 111,033 | 0.95 | 0.689 (perf_summary) |
| Wi-Fi | proposed rule (see issue_rules_proposal.yaml) | 1,112 | 566 / 81 | 72 / 12 | 103,085 | 3.00 | 0.591 (dhcp) |
| Disk space / storage | proposed rule (see issue_rules_proposal.yaml) | 1,225 | 368 / 127 | 152 / 38 | 87,489 | 5.67 | 0.741 (netadapter) |
| Freezing / hanging | proposed rule (see issue_rules_proposal.yaml) | 1,390 | 316 / 182 | 232 / 52 | 138,272 | 14.91 | 0.593 (telemetry) |
| Crash / blue screen / restart | current rules | 1,260 | 333 / 131 | 126 / 24 | 161,121 | 25.33 | 0.607 (system_events) |
| Boot / power | proposed rule (see issue_rules_proposal.yaml) | 959 | 250 / 141 | 122 / 47 | 53,109 | 1.13 | 0.582 (hygiene) |
| Battery / charger | proposed rule (see issue_rules_proposal.yaml) | 638 | 166 / 102 | 87 / 32 | 22,095 | 0.59 | 0.633 (events) |
| Component failure | proposed rule (see issue_rules_proposal.yaml) | 2,093 | 655 / 326 | 316 / 89 | 65,134 | 1.42 | 0.586 (battery) |
| Windows OS issue | current rules | 1,585 | 490 / 206 | 251 / 62 | 136,653 | 18.65 | 0.639 (telemetry) |

**Two of the added issues need a caution.** *Windows OS issue* (1,526 of its 1,585 tickets are Windows): the title rule fires mostly on the template 'APEX Windows ...' (917 tickets: Windows slow / low disk space / system freezing / missing icons), 43% of its tickets are already Slow / unresponsive, 14% Freezing, 13% Disk space: it adds a separate label for the same symptoms; the merge variant 'Slow, freezing or Windows OS' loses AUC (0.600) against the separate heads (Windows OS 0.639, Slow 0.622), so it stays separate in the proposal but could be mapped onto the performance issues instead. *Component failure* (generic category Hardware, subcategory Component Failure): before change C10, 35% of its Windows and Mac tickets are the hardware-standards refresh template; the proposed set uses the version after C10.

Watch list (kept out of the set; reason):

- Network connectivity: no clear signal (best AUC under 0.56 or under 3 standard errors)
- Monitor / display / screen: peripheral or physical: Orion has no sensor for the part itself
- Memory (RAM): under 30 cases in train or validation; under 30 test tickets; no clear signal (best AUC under 0.56 or under 3 standard errors)

Out (process, template or state): PC offline, PC whole-unit / hardware replacement.

**Merged or split** (variants evaluated beside their parents, ALL PCs; not in the proposed set by themselves):

| variant | tickets | cases train / validation | hours capped 30 d | best AUC (input) |
|---|---|---|---|---|
| Crash: application crash only (split of Crash / blue screen / restart) | 705 | 196 / 71 | 76,267 | 0.607 (topproc) |
| Crash: system crash, blue screen or restart (split of Crash / blue screen / restart) | 555 | 137 / 60 | 84,854 | 0.627 (system_events) |
| Slow or freezing (merge of Slow / unresponsive and Freezing / hanging) | 7,728 | 2,137 / 879 | 550,794 | 0.618 (gpu) |
| Slow, freezing or Windows OS (merge of Slow, Freezing and Windows OS issue) | 8,622 | 2,414 / 991 | 611,044 | 0.600 (hist any 28d) |
| (parent) Crash / blue screen / restart | 1,260 | 333 / 131 | 161,121 | 0.607 (system_events) |
| (parent) Slow / unresponsive | 6,806 | 1,909 / 739 | 478,238 | 0.622 (gpu) |
| (parent) Freezing / hanging | 1,550 | 374 / 204 | 139,190 | 0.590 (telemetry) |
| (parent) Windows OS issue | 1,585 | 490 / 206 | 136,653 | 0.639 (telemetry) |

**Reading.** *Split Crash:* system crash / blue screen / restart reaches 0.627 (137 / 60 cases) and application crash 0.607 (196 / 71 cases) against 0.607 for the parent; both parts clear the 30-case floor, but a gain of 0.02 is under one standard error of a 137-case part (about 0.03), so no split is proposed (offered as an option; 705 of the 1,260 tickets name an application and fit the application-crash readings of the crash family). *Merge Slow and Freezing:* 7,728 tickets, 0.618 against 0.622 and 0.590: no gain, so no merge in the model; 44% of the Freezing tickets already fit Slow, so the two alert lists will show many of the same PCs (a merge is an option for the list, not for the model). *Merge in Windows OS issue:* 0.600, a loss against its own head (0.639), so it stays separate. *Driver reinstall* is a Windows issue in practice (2,012 of its 2,053 tickets; 24 Mac, 17 VM): kept as one issue with the type flag, not split.

Overlap between issues in the set and the current 15 (tickets in both / share of the smaller; ALL PCs, proposed rules; pairs with 10%+ of the smaller):

| issue_a | issue_b | tickets_a | tickets_b | tickets_in_both | share_of_the_smaller | jaccard |
|---|---|---|---|---|---|---|
| Slow / unresponsive | Freezing / hanging | 6,408 | 1,390 | 614 | 44.2% | 0.085 |
| Slow / unresponsive | Windows OS issue | 6,408 | 1,585 | 681 | 43.0% | 0.093 |
| Driver reinstall | Wi-Fi | 2,053 | 1,112 | 395 | 35.5% | 0.143 |
| Slow / unresponsive | Memory (RAM) | 6,408 | 53 | 15 | 28.3% | 0.002 |
| Boot / power | Component failure | 959 | 2,093 | 195 | 20.3% | 0.068 |
| Component failure | Monitor / display / screen | 2,093 | 4,210 | 406 | 19.4% | 0.069 |
| Slow / unresponsive | Disk space / storage | 6,408 | 1,225 | 228 | 18.6% | 0.031 |
| Slow / unresponsive | Crash / blue screen / restart | 6,408 | 1,260 | 224 | 17.8% | 0.03 |
| Wi-Fi | Network connectivity | 1,112 | 2,140 | 169 | 15.2% | 0.055 |
| Freezing / hanging | Windows OS issue | 1,390 | 1,585 | 200 | 14.4% | 0.072 |
| Monitor / display / screen | Memory (RAM) | 4,210 | 53 | 7 | 13.2% | 0.002 |
| Disk space / storage | Windows OS issue | 1,225 | 1,585 | 154 | 12.6% | 0.058 |
| PC offline | Network connectivity | 2,685 | 2,140 | 266 | 12.4% | 0.058 |
| Disk space / storage | Memory (RAM) | 1,225 | 53 | 6 | 11.3% | 0.005 |
| Network connectivity | Monitor / display / screen | 2,140 | 4,210 | 223 | 10.4% | 0.036 |

### 6.4 Coverage: current 8 against the proposed set (P tickets, each ticket once, whole period; hours capped at 30 days)

| set | ALL PCs | Windows | Mac | VM |
|---|---|---|---|---|
| current 8 (current rules) | 13,967 tickets (11.5% of P; 47.2% of the 15); 1,005,090 h (14.7% of P hours; 52.7% of the 15's hours) | 10,867 tickets (13.9% of P; 46.9% of the 15); 803,265 h (15.0% of P hours; 49.3% of the 15's hours) | 2,148 tickets (6.4% of P; 42.2% of the 15); 101,494 h (13.3% of P hours; 64.8% of the 15's hours) | 952 tickets (9.2% of P; 73.8% of the 15); 100,331 h (14.0% of P hours; 83.4% of the 15's hours) |
| current 8 (proposed rule changes) | 13,173 tickets (10.8% of P; 43.6% of the 15); 941,228 h (13.8% of P hours; 48.9% of the 15's hours) | 10,276 tickets (13.2% of P; 43.8% of the 15); 765,004 h (14.3% of P hours; 46.5% of the 15's hours) | 2,166 tickets (6.5% of P; 39.6% of the 15); 97,464 h (12.8% of P hours; 60.9% of the 15's hours) | 731 tickets (7.0% of P; 56.7% of the 15); 78,759 h (11.0% of P hours; 65.5% of the 15's hours) |
| proposed set (current rules) | 17,215 tickets (14.1% of P; 58.2% of the 15); 1,107,920 h (16.2% of P hours; 58.1% of the 15's hours) | 13,231 tickets (17.0% of P; 57.1% of the 15); 892,340 h (16.6% of P hours; 54.8% of the 15's hours) | 3,025 tickets (9.0% of P; 59.4% of the 15); 114,472 h (15.0% of P hours; 73.0% of the 15's hours) | 959 tickets (9.2% of P; 74.3% of the 15); 101,108 h (14.1% of P hours; 84.1% of the 15's hours) |
| proposed set (proposed rule changes) | 15,481 tickets (12.7% of P; 51.4% of the 15); 1,031,988 h (15.1% of P hours; 53.7% of the 15's hours) | 12,063 tickets (15.5% of P; 51.5% of the 15); 847,131 h (15.8% of P hours; 51.6% of the 15's hours) | 2,682 tickets (8.0% of P; 49.7% of the 15); 105,321 h (13.8% of P hours; 66.0% of the 15's hours) | 736 tickets (7.1% of P; 57.0% of the 15); 79,536 h (11.1% of P hours; 66.1% of the 15's hours) |
| current 15 (current rules) | 29,559 tickets (24.3% of P; 100.0% of the 15); 1,905,743 h (27.8% of P hours; 100.0% of the 15's hours) | 23,178 tickets (29.7% of P; 100.0% of the 15); 1,628,761 h (30.4% of P hours; 100.0% of the 15's hours) | 5,091 tickets (15.2% of P; 100.0% of the 15); 156,700 h (20.5% of P hours; 100.0% of the 15's hours) | 1,290 tickets (12.4% of P; 100.0% of the 15); 120,282 h (16.8% of P hours; 100.0% of the 15's hours) |

Per block (tickets / capped hours), ALL PCs:

| set | W05-W21 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 | whole period |
|---|---|---|---|---|---|---|
| current 8 (current rules) | 5,555 / 529,871 | 4,503 / 270,149 | 1,775 / 118,744 | 1,699 / 80,639 | 435 / 5,687 | 13,967 / 1,005,090 |
| proposed set (current rules) | 6,431 / 574,786 | 5,593 / 299,389 | 2,383 / 135,482 | 2,235 / 91,441 | 573 / 6,822 | 17,215 / 1,107,920 |
| proposed set (proposed rule changes) | 5,905 / 529,374 | 5,014 / 281,833 | 2,066 / 127,263 | 1,975 / 87,005 | 521 / 6,513 | 15,481 / 1,031,988 |

### 6.5 Is each issue valid for each PC type? (cases and best input by type)

An issue 'has enough cases' for a type when it has 30+ cases in train and in validation for that type. A model for ALL PCs still scores every type; the matrix shows where the issue is a Windows issue in practice.

| issue | Windows | Mac | VM |
|---|---|---|---|
| Slow / unresponsive | 1,479 / 596 cases; 0.624 signal | 214 / 91 cases; 0.564 signal | 114 / 15 cases (under floor); 0.710 signal |
| Driver reinstall | 804 / 215 cases; 0.689 signal | 3 / 2 cases (under floor); 0.939 signal | 3 / 2 cases (under floor); 0.826 |
| Wi-Fi | 506 / 58 cases; 0.590 signal | 53 / 19 cases (under floor); 0.552 | 7 / 4 cases (under floor); 0.713 |
| Disk space / storage | 249 / 105 cases; 0.749 signal | 19 / 16 cases (under floor); 0.601 | 100 / 6 cases (under floor); 0.848 signal |
| Freezing / hanging | 234 / 140 cases; 0.606 signal | 76 / 37 cases; 0.575 | 6 / 5 cases (under floor); 0.735 |
| Crash / blue screen / restart | 264 / 106 cases; 0.608 signal | 49 / 19 cases (under floor); 0.594 | 20 / 6 cases (under floor); 0.636 |
| Boot / power | 169 / 89 cases; 0.599 signal | 79 / 50 cases; 0.601 | 2 / 2 cases (under floor); 0.870 |
| Battery / charger | 96 / 57 cases; 0.640 signal | 70 / 45 cases; 0.685 signal | 0 / 0 cases (under floor); no AUC |
| Component failure | 490 / 201 cases; 0.586 signal | 165 / 123 cases; 0.649 signal | 0 / 2 cases (under floor); no AUC |
| Windows OS issue | 479 / 195 cases; 0.641 signal | 10 / 11 cases (under floor); 0.712 | 1 / 0 cases (under floor); 0.970 signal |
| PC offline | 531 / 289 cases; 0.630 signal | 0 / 0 cases (under floor); no AUC | 2 / 0 cases (under floor); 0.810 |
| Network connectivity | 425 / 180 cases; 0.559 | 145 / 64 cases; 0.556 | 8 / 2 cases (under floor); 0.832 signal |
| PC whole-unit / hardware replacement | 1,027 / 790 cases; 0.675 signal | 121 / 95 cases; 0.582 | 0 / 3 cases (under floor); no AUC |
| Monitor / display / screen | 826 / 399 cases; 0.566 signal | 145 / 92 cases; 0.564 | 73 / 23 cases (under floor); 0.662 signal |
| Memory (RAM) | 2 / 2 cases (under floor); 0.978 signal | 5 / 1 cases (under floor); 0.767 | 6 / 1 cases (under floor); 0.889 signal |

## 7. Inputs per PC type (as step 13)

Source: the 1,114 candidate inputs of `frame_v3b` (924 kept, 190 dropped for the Windows frame) read against the fill and window tables of section 1 with the frame's own rules (script `p7_inputs.py`, `p7_*.csv`). Status per type: **available** (10%+ of the eligible PCs of the type have a value in the window and the source has a value in all 21 weeks W16-W36), **recode** (a one-hot of Windows values that needs new columns for the type), **near-constant** (a flag present on under 1% of PC-weeks), **not available**. 'ALL PCs' in this table is the pooled figure, which follows Windows (the largest type); the table after it counts the kept inputs by how many of Windows, Mac and VM can fill them.

| group | PC type | candidates | kept (Windows frame) | dropped | kept and available | kept, recode | kept, near-constant | kept, not available | dropped for emptiness | ...of them available here |
|---|---|---|---|---|---|---|---|---|---|---|
| CORE | ALL PCs | 117 | 117 | 0 | 117 | 0 | 0 | 0 | 0 | 0 |
| CORE | Windows | 117 | 117 | 0 | 117 | 0 | 0 | 0 | 0 | 0 |
| CORE | Mac | 117 | 117 | 0 | 117 | 0 | 0 | 0 | 0 | 0 |
| CORE | VM | 117 | 117 | 0 | 117 | 0 | 0 | 0 | 0 | 0 |
| EVENTS | ALL PCs | 147 | 146 | 1 | 146 | 0 | 0 | 0 | 0 | 0 |
| EVENTS | Windows | 147 | 146 | 1 | 146 | 0 | 0 | 0 | 0 | 0 |
| EVENTS | Mac | 147 | 146 | 1 | 42 | 0 | 0 | 104 | 0 | 0 |
| EVENTS | VM | 147 | 146 | 1 | 146 | 0 | 0 | 0 | 0 | 0 |
| NEW | ALL PCs | 536 | 361 | 175 | 358 | 0 | 0 | 3 | 65 | 0 |
| NEW | Windows | 536 | 361 | 175 | 358 | 0 | 0 | 3 | 65 | 0 |
| NEW | Mac | 536 | 361 | 175 | 216 | 0 | 0 | 145 | 65 | 0 |
| NEW | VM | 536 | 361 | 175 | 341 | 0 | 0 | 20 | 65 | 4 |
| PROFILE | ALL PCs | 65 | 63 | 2 | 63 | 0 | 0 | 0 | 0 | 0 |
| PROFILE | Windows | 65 | 63 | 2 | 63 | 0 | 0 | 0 | 0 | 0 |
| PROFILE | Mac | 65 | 63 | 2 | 3 | 53 | 0 | 7 | 0 | 0 |
| PROFILE | VM | 65 | 63 | 2 | 4 | 59 | 0 | 0 | 0 | 0 |
| PRESENCE | ALL PCs | 200 | 188 | 12 | 188 | 0 | 0 | 0 | 5 | 5 |
| PRESENCE | Windows | 200 | 188 | 12 | 188 | 0 | 0 | 0 | 5 | 5 |
| PRESENCE | Mac | 200 | 188 | 12 | 5 | 0 | 88 | 95 | 5 | 0 |
| PRESENCE | VM | 200 | 188 | 12 | 186 | 0 | 2 | 0 | 5 | 5 |
| HISTORY | ALL PCs | 49 | 49 | 0 | 49 | 0 | 0 | 0 | 0 | 0 |
| HISTORY | Windows | 49 | 49 | 0 | 49 | 0 | 0 | 0 | 0 | 0 |
| HISTORY | Mac | 49 | 49 | 0 | 49 | 0 | 0 | 0 | 0 | 0 |
| HISTORY | VM | 49 | 49 | 0 | 49 | 0 | 0 | 0 | 0 | 0 |
| ALL GROUPS | ALL PCs | 1,114 | 924 | 190 | 921 | 0 | 0 | 3 | 70 | 5 |
| ALL GROUPS | Windows | 1,114 | 924 | 190 | 921 | 0 | 0 | 3 | 70 | 5 |
| ALL GROUPS | Mac | 1,114 | 924 | 190 | 432 | 53 | 88 | 351 | 70 | 0 |
| ALL GROUPS | VM | 1,114 | 924 | 190 | 843 | 59 | 2 | 20 | 70 | 9 |

Kept inputs by how many PC types can fill them (Windows, Mac, VM), per source:

| group | family | kept_inputs | available_in_all_3_types | available_in_2_types | available_in_1_type | available_in_no_type | usable_in_all_3_after_recode |
|---|---|---|---|---|---|---|---|
| CORE | telemetry | 117 | 117 | 0 | 0 | 0 | 117 |
| EVENTS | events | 42 | 42 | 0 | 0 | 0 | 42 |
| EVENTS | system_events | 104 | 0 | 104 | 0 | 0 | 0 |
| HISTORY | history (P tickets) | 49 | 49 | 0 | 0 | 0 | 49 |
| NEW | appperf | 44 | 44 | 0 | 0 | 0 | 44 |
| NEW | apps_changes | 3 | 3 | 0 | 0 | 0 | 3 |
| NEW | battery | 10 | 0 | 10 | 0 | 0 | 0 |
| NEW | crash | 18 | 18 | 0 | 0 | 0 | 18 |
| NEW | dhcp | 13 | 0 | 13 | 0 | 0 | 0 |
| NEW | drivers_changes | 3 | 0 | 0 | 3 | 0 | 0 |
| NEW | drverr | 41 | 0 | 41 | 0 | 0 | 0 |
| NEW | gpu | 50 | 0 | 50 | 0 | 0 | 0 |
| NEW | hygiene | 20 | 0 | 20 | 0 | 0 | 0 |
| NEW | netadapter | 65 | 65 | 0 | 0 | 0 | 65 |
| NEW | perfevent | 48 | 25 | 20 | 1 | 2 | 25 |
| NEW | topproc | 46 | 46 | 0 | 0 | 0 | 46 |
| PRESENCE | apps_presence | 96 | 5 | 89 | 2 | 0 | 5 |
| PRESENCE | drivers_presence | 92 | 0 | 92 | 0 | 0 | 0 |
| PROFILE | profile (registry + device table) | 63 | 3 | 1 | 59 | 0 | 56 |
| ALL GROUPS | (all) | 924 | 417 | 440 | 65 | 2 | 470 |

Per source family and type (kept inputs available / recode / not available + near-constant; dropped-for-emptiness inputs that this type could fill, after the +):

| group | source | kept | dropped | Windows | Mac | VM |
|---|---|---|---|---|---|---|
| CORE | telemetry | 117 | 0 | 117 / 0 / 0; +0 | 117 / 0 / 0; +0 | 117 / 0 / 0; +0 |
| EVENTS | events | 42 | 0 | 42 / 0 / 0; +0 | 42 / 0 / 0; +0 | 42 / 0 / 0; +0 |
| EVENTS | system_events | 104 | 1 | 104 / 0 / 0; +0 | 0 / 0 / 104; +0 | 104 / 0 / 0; +0 |
| NEW | battery | 10 | 0 | 10 / 0 / 0; +0 | 10 / 0 / 0; +0 | 0 / 0 / 10; +0 |
| NEW | hygiene | 20 | 0 | 20 / 0 / 0; +0 | 0 / 0 / 20; +0 | 20 / 0 / 0; +0 |
| NEW | perf_summary | 0 | 30 | 0 / 0 / 0; +0 | 0 / 0 / 0; +0 | 0 / 0 / 0; +0 |
| NEW | wifi | 0 | 30 | 0 / 0 / 0; +0 | 0 / 0 / 0; +0 | 0 / 0 / 0; +0 |
| NEW | netadapter | 65 | 35 | 65 / 0 / 0; +0 | 65 / 0 / 0; +0 | 65 / 0 / 0; +0 |
| NEW | dhcp | 13 | 2 | 13 / 0 / 0; +0 | 0 / 0 / 13; +0 | 13 / 0 / 0; +0 |
| NEW | crash | 18 | 2 | 18 / 0 / 0; +0 | 18 / 0 / 0; +0 | 18 / 0 / 0; +0 |
| NEW | topproc | 46 | 34 | 46 / 0 / 0; +0 | 46 / 0 / 0; +0 | 46 / 0 / 0; +0 |
| NEW | appperf | 44 | 11 | 44 / 0 / 0; +0 | 44 / 0 / 0; +0 | 44 / 0 / 0; +0 |
| NEW | drverr | 41 | 9 | 41 / 0 / 0; +0 | 0 / 0 / 41; +0 | 41 / 0 / 0; +0 |
| NEW | gpu | 50 | 10 | 50 / 0 / 0; +0 | 0 / 0 / 50; +0 | 50 / 0 / 0; +0 |
| NEW | perfevent | 48 | 12 | 45 / 0 / 3; +0 | 30 / 0 / 18; +0 | 41 / 0 / 7; +4 |
| NEW | apps_changes | 3 | 0 | 3 / 0 / 0; +0 | 3 / 0 / 0; +0 | 3 / 0 / 0; +0 |
| NEW | drivers_changes | 3 | 0 | 3 / 0 / 0; +0 | 0 / 0 / 3; +0 | 0 / 0 / 3; +0 |
| PRESENCE | apps_presence | 96 | 4 | 96 / 0 / 0; +0 | 5 / 0 / 91; +0 | 94 / 0 / 2; +0 |
| PRESENCE | drivers_presence | 92 | 8 | 92 / 0 / 0; +5 | 0 / 0 / 92; +0 | 92 / 0 / 0; +5 |
| PROFILE | profile (registry + device table) | 63 | 2 | 63 / 0 / 0; +0 | 3 / 53 / 7; +0 | 4 / 59 / 0; +0 |
| HISTORY | history (P tickets) | 49 | 0 | 49 / 0 / 0; +0 | 49 / 0 / 0; +0 | 49 / 0 / 0; +0 |

**In plain words**

- **Kept inputs a type can fill: Windows all; Mac all; VM all** (384 kept inputs): telemetry 117, events 42, netadapter 65 (35 dropped), crash 18 (2 dropped), topproc 46 (34 dropped), appperf 44 (11 dropped), apps_changes 3, history (P tickets) 49.
- **Kept inputs a type can fill: Windows all; Mac none; VM all** (320 kept inputs): system_events 104 (1 dropped), hygiene 20, dhcp 13 (2 dropped), drverr 41 (9 dropped), gpu 50 (10 dropped), drivers_presence 92 (8 dropped).
- **Kept inputs a type can fill: Windows all; Mac all; VM none** (10 kept inputs): battery 10.
- **Kept inputs a type can fill: no kept input (all dropped for the Windows frame)** (0 kept inputs): perf_summary 0 (30 dropped), wifi 0 (30 dropped).
- **Kept inputs a type can fill: Windows 94%; Mac 62%; VM 85%** (48 kept inputs): perfevent 48 (12 dropped).
- **Kept inputs a type can fill: Windows all; Mac none; VM none** (3 kept inputs): drivers_changes 3.
- **Kept inputs a type can fill: Windows all; Mac 5%; VM 98%** (96 kept inputs): apps_presence 96 (4 dropped).
- **Kept inputs a type can fill: Windows all; Mac 5% (+53 after a recode); VM 6% (+59 after a recode)** (63 kept inputs): profile (registry + device table) 63 (2 dropped).
- **Totals of the 924 kept inputs:** Windows 921 available; Mac 432 available + 53 to recode; VM 843 available + 59 to recode. The Mac figure (432) is the one MAC_CHECK_V1 found as an upper bound. The Wi-Fi inputs are all dropped for the Windows frame (wireless rows exist for ~3% of eligible PCs: wired PCs have none), so Wi-Fi has no kept input on any type; battery health is empty for VMs; the 100 application-presence flags are near-constant on Macs (about 3 of the 100 names per Mac PC-week against 79 on Windows).

Application presence flags (the four weeks before the Saturdays W22, W27, W32, W36; `p7_presence_apps_summary.csv`):

| ptype | pc_weeks_with_a_row | mean_names_present_of_100 | median_names_present | pc_weeks_under_10_names |
|---|---|---|---|---|
| ALL PCs | 1,337,527 | 70.7 | 82.0 | 144,938 |
| Mac | 144,941 | 3.1 | 3.0 | 144,934 |
| VM | 95,768 | 66.2 | 78.0 | 0 |
| Windows | 1,096,818 | 80.1 | 87.0 | 4 |

Dropped inputs by reason, and whether another type could fill them (`p7_dropped_inputs_by_reason.csv`):

| group | frame_reason_short | dropped | available_ALL_PCs | available_Windows | available_Mac | available_VM |
|---|---|---|---|---|---|---|
| EVENTS | constant (or no value at all) | 1 | 1 | 1 | 0 | 1 |
| NEW | constant (or no value at all) | 37 | 37 | 37 | 37 | 37 |
| NEW | constant (or no value at all); over # empty in the training or the val | 6 | 0 | 0 | 0 | 0 |
| NEW | constant (or no value at all); the source has no value in # week(s) of | 1 | 0 | 0 | 0 | 0 |
| NEW | exact copy of nw_appperf__app_cpu_max_ndays | 1 | 1 | 1 | 1 | 1 |
| NEW | exact copy of nw_appperf__app_crashes_max_ndays | 2 | 2 | 2 | 2 | 2 |
| NEW | exact copy of nw_appperf__app_crashes_rows_ndays | 3 | 3 | 3 | 3 | 3 |
| NEW | exact copy of nw_appperf__app_mem_max_ndays | 1 | 1 | 1 | 1 | 1 |
| NEW | exact copy of nw_crash__cr_rows_ndays | 2 | 2 | 2 | 2 | 2 |
| NEW | exact copy of nw_dhcp__dh_interfaces_ndays | 2 | 2 | 2 | 0 | 2 |
| NEW | exact copy of nw_drverr__de_rows_ndays | 9 | 9 | 9 | 0 | 9 |
| NEW | exact copy of nw_gpu__avg_utilization_max_ndays | 7 | 7 | 7 | 0 | 7 |
| NEW | exact copy of nw_gpu__gpu_rows_ndays | 3 | 3 | 3 | 0 | 3 |
| NEW | exact copy of nw_netadapter__adapters_ndays | 19 | 19 | 19 | 19 | 19 |
| NEW | exact copy of nw_netadapter__man_dell_max | 1 | 1 | 1 | 1 | 1 |
| NEW | exact copy of nw_netadapter__man_vmware_mean | 2 | 2 | 2 | 2 | 2 |
| NEW | exact copy of nw_topproc__metric_max_ndays | 2 | 2 | 2 | 2 | 2 |
| NEW | exact copy of nw_topproc__n_rows_ndays | 12 | 12 | 12 | 12 | 12 |
| NEW | over # empty in the training or the validation block | 41 | 0 | 0 | 0 | 4 |
| NEW | over # empty in the training or the validation block; the source has n | 3 | 0 | 0 | 0 | 0 |
| NEW | the source has no value in # week(s) of W#-W# (first W#) | 21 | 0 | 0 | 0 | 0 |
| PRESENCE | constant (or no value at all) | 1 | 1 | 1 | 0 | 1 |
| PRESENCE | exact copy of pr_apps__r# | 3 | 3 | 3 | 0 | 1 |
| PRESENCE | exact copy of pr_drivers__r# | 3 | 3 | 3 | 0 | 3 |
| PRESENCE | over # empty in the training or the validation block; no input value f | 5 | 5 | 5 | 0 | 5 |
| PROFILE | exact copy of pf_model__None | 2 | 2 | 2 | 0 | 0 |

Old (ISSUE_B2_INPUTS_PLAIN.md, the B2 frame): 937 kept / 176 dropped of 1,113 (CORE 117, EVENTS 146 / 1, NEW 563 / 173, PROFILE 62 / 2, HISTORY 49); frame_v3b: 924 kept / 190 dropped of 1,114, all measured on Windows PCs only. ALLPC_V1 built a unified 1,061-input frame (Windows 924 + PC-type flags + Mac-only inputs; missing values left to XGBoost). This table says which of the 924 each type can actually fill.

## 8. Checks, files, how to rerun

28 of 28 checks equal (tickets and hours of the registry-total rows; all 15 device-issue flags equal `P.parquet`, checked inside `p3_issues.py`):

| check | this run | earlier document | equal |
|---|---|---|---|
| all tickets | 3,998,450 | 3,998,450 | True |
| tied to a PC | 141,739 | 141,739 | True |
| after conflicts removed | 140,032 | 140,032 | True |
| population P | 131,689 | 131,689 | True |
| conflicts | 1,707 | 1,707 | True |
| train W22-W31: TOTAL of the 8 | 4,686 | 4,686 | True |
| train W22-W31: TOTAL of the 7 | 5,241 | 5,241 | True |
| train W22-W31: Slow / unresponsive | 2,129 | 2,129 | True |
| train W22-W31: PC whole-unit / hardware replacement | 1,580 | 1,580 | True |
| validation W32-W36: TOTAL of the 8 | 1,798 | 1,798 | True |
| validation W32-W36: TOTAL of the 7 | 2,657 | 2,657 | True |
| validation W32-W36: Slow / unresponsive | 799 | 799 | True |
| validation W32-W36: Battery / charger | 35 | 35 | True |
| test W37-W41: TOTAL of the 8 | 1,709 | 1,709 | True |
| test W37-W41: TOTAL of the 7 | 2,593 | 2,593 | True |
| test W37-W41: Crash / blue screen / restart | 71 | 71 | True |
| live W42-W43: TOTAL of the 8 | 444 | 444 | True |
| live W42-W43: TOTAL of the 7 | 614 | 614 | True |
| live W42-W43: Memory (RAM) | 1 | 1 | True |
| W05-W21: TOTAL of the 8 | 6,527 | 6,527 | True |
| W05-W21: TOTAL of the 7 | 8,117 | 8,117 | True |
| W05-W21: Wi-Fi | 329 | 329 | True |
| whole period: TOTAL of the 8 | 15,164 | 15,164 | True |
| whole period: TOTAL of the 7 | 19,222 | 19,222 | True |
| whole period: TOTAL of the 15 | 34,386 | 34,386 | True |
| whole period: Slow / unresponsive | 7,374 | 7,374 | True |
| whole period: Driver reinstall | 2,041 | 2,041 | True |
| whole period: Memory (RAM) | 22 | 22 | True |

Commands (project root, one process at a time): `p1_data.py` (4 min), `p2_tickets.py` (30 s), `p3_issues.py` (25 s), `p3b_proposal.py` (30 s), `p4_hours.py` (10 s), `p5_signals.py` (8 min), `p6_issue_set.py` (10 s), `p7_inputs.py` (15 s), `p8_render.py`; all with `.venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/<script>`. Scratch tables with ticket numbers and PC keys are in `results/allpc_eda_v1/_tmp/` (outside docs/ and reports/) and were deleted at the end.

