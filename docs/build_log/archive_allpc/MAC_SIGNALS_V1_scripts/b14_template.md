# MAC_SIGNALS_V1: why Macs do not predict, and whether Mac-specific signals exist (1 Nov 2026)

Written 1 Nov 2026. Three parts. **A**: a label check on local files (the 8-issue tickets of train W22-W31 and validation W32-W36). **B**: a read-only BigQuery search for Mac-specific signals (counts only, 2026-04-01 to 2026-10-28; the Orion tables and the Orion-named and Tanium-named tables of the query project). **C**: a download of Mac-only fields, only if B finds fields that cover 70% or more of Macs on most days and are not already local. Company data only. No device name, serial, user name, IP or MAC address, ticket number or ticket text is in this file or in `reports/mac_signals_v1/`: counts, shares and column names only; Mac PCs appear as "Mac PC 1", "Mac PC 2"; project and dataset names are not written either. BigQuery was read-only (SELECT only), every query was dry-run first and printed, none came near the 200 GB limit (largest 92.7 GB) and the total is **$3.69** (74 queries, 649.8 GB), far under the $20 stop. **Nothing was downloaded** (section 3). No model was trained or scored, no frame was built, no git, no tests, no gate, no `make audit`. The test weeks W37-W41 and the live weeks W42-W43 were never scored: Part A reads train and validation tickets only, and Part B counts fields on days up to 28 Oct without joining any ticket or label. Free disk stayed above the 22 GB floor ({{FREE_DISK}} at the end). Contest name `mac_signals_v1` (a check: no model, so nothing is registered in the run registry). Read first: `MAC_V1.md`, `MAC_CHECK_V1.md`, `mac_bigquery_check.md`, `IMPROVE_V1.md` (the "not a device fault" group), `FUNNEL_AND_HOURS.md`. Code: `docs/build_log/MAC_SIGNALS_V1_scripts/` (every table below is built by `b13_tables.py` and this file by `b14_doc.py` from the files of `reports/mac_signals_v1/`, so no table value is typed by hand); the files are indexed in `reports/mac_signals_v1/README.md`.

## 0. The answer in short

- **Part C downloads nothing.** Of 216 fields in the 28 Orion tables, 68 cover 70% or more of Macs on most days read, and all 68 are already local by column name (61 exact name, 7 derived form). The 12 fields that have Mac values and no local column of that name are date and key columns of the flagged-device lists (at most 46.5% of Macs, 0 days at 70%). `data/raw/orion/mac_extra/` was not created and the manifest holds only its header. One optional gap-fill is sized and not run: OS version, build and chip for the 110 days before W30 (3,988,581 rows, 4.665 GB scanned, $0.0265).
- **Part B: Orion holds no Mac-specific failure signal.** Of the 12 topics of the brief, 3 are present for Macs (macOS version and build; chip type; battery condition and cycle count), 4 only in part (uptime, last reboot and reboot-required but no shutdown cause; crash counts but no hang report; free disk space and latency but no APFS or SMART field; memory pressure but no swap) and 5 are absent (kernel panics; FileVault, MDM or profile status; software update status; login and boot time; thermal or CPU throttling). The Boot Time, Logon Time and System Crash scores are one constant value (100) on every one of about 285 thousand Mac readings, and the Disk Latency and Memory scores are 100 on 99.9% of them. 11 of the 28 tables (Windows event log, hygiene checks, Wi-Fi, DHCP, GPU, drivers, driver errors, Intune certificates, user profiles, stability predictions and targets) hold no Mac row up to 28 Oct. 45,929 Macs were found in the range (36,214 per day, median).
- **Part A: the labels are not the main reason.** Label coverage is the same (89.0% of tickets carry a class or a fix type on both platforms). The project's "not a device fault" share is 27.9% for Macs against 24.1% for Windows. Evidence of a wrong ticket-to-PC link is on 18.5% of Mac tickets against 23.7% of Windows tickets. The 4 Mac PCs with 5 or more tickets (43 tickets, 4.6%) are all wrong links, among them the Mac PC with 20 validation tickets (19 distinct callers, all 20 tied by the short-name rule to an item that is not a computer, median 28.2 h, none closed within an hour), while the 17 Windows PCs with 5 or more tickets get no wrong-link verdict (8 repeat callers, 9 with several callers and device-like tickets). Removing the busy PCs, or every doubtful link, moves a Mac issue share by 5.5 points at most (Boot/power 18.8% to 13.3%).
- **What does differ is the funnel and the kind of ticket.** Only 38.3% of Mac tickets reach the last step-21b group (Windows 68.2%): 13.2% have no frame row and 35.8% sit on PCs first seen under 43 days (Windows 5.0% and 4.5%). That is the Mac fleet's age profile in the store (38.4% of Mac PC-Saturdays count as new in training, Windows 2.5%), not a risk signal: a Mac ticket is on a new PC as often as a Mac PC-Saturday is (ratio 1.06 and 1.01; Windows 1.94 and 2.37). The mix is of another kind: Freezing 15.6% of Mac tickets (Windows 4.5%), Boot/power 18.8% (5.3%), Battery 4.7% (1.4%), Driver reinstall 0.6% (22.1%); class-labelled Mac tickets end as "hardware replaced or repaired" 26.7% of the time (Windows 12.2%); 62.4% go through the Tech Spot / Techbar walk-in desk (Windows 34.6%). Boot/power, the largest hardware-type issue, has no shutdown, panic or power data in Orion.
- **Outside the brief's scope, named but not opened.** The listing of datasets (a free API call, no data) shows Jamf, Intune and SCCM device tables in the production project (14 tables, 5 of them Jamf), a Cascade device catalog (22 tables) and, in the query project, a Mac engineering dataset (20 tables, among them Jamf lake tables, CPU events and daily device, event and performance tables) and a Mac application install dataset (8 tables). The Jamf tables are the natural home of MDM and software-update status for Macs. They are not Orion or Tanium, so their columns were not read (section 2.8).
- **Recommendation: leave Macs to triage** (I8 stays off). Do not retry the Mac model with new fields (none qualify) and do not fix the labels first (it would move shares by a few points, not the picture). One cheap step needs your go-ahead: read the column names (INFORMATION_SCHEMA only, about $0.001) of the Jamf tables and of the Mac engineering dataset, to see whether any holds a panic, shutdown, thermal, SMART/APFS, FileVault or update field. Only if one does, a new brief would pull Mac rows of that field and test it (section 5).

## 1. Part A: do the Mac labels explain it? (local files, Mac against Windows)

**Tickets and groups.** The 8-issue tickets of the project, each ticket once in the training order (Slow, Driver reinstall, Wi-Fi, Disk, Freezing, Crash, Boot/power, Battery), train W22-W31 and validation W32-W36: **934 Mac tickets** (624 train, 310 validation) and **5,188 Windows tickets** (3,763 and 1,425). Macs hold 15.3% of the tickets of the two platforms and 11.7% of their hours. Mac and Windows are the registry classes of `MAC_CHECK_V1.md` (other PCs are left out). The groups are those of the step-21b miss analysis in `IMPROVE_V1.md`, first match in the order a, b, c, d, e+f: **a**, no frame row (fewer than 7 reading days); **b**, new PC (first seen under 43 days); **c**, not a device fault (a resolution class Access / account fix or User guidance / no fault, or one of the 9 fix types FT03, 12, 14, 17, 24, 27, 47, 49, 50); **d**, repeat of the same issue within 14 days; **e+f**, the rest. **Checks:** 31 numbers of this run (ticket counts per block and platform, stored attributes, issue rules) equal the earlier documents (`a0_checks.csv`).

### 1.1 Where the Mac tickets fall (`a1_groups.csv`, `a1_flags.csv`)

{{A_GROUPS}}

- Only 38.3% of Mac tickets are in the last group (Windows 68.2%). Groups a and b, which come before any question about the fault, hold 48.9% of Mac tickets (Windows 9.5%).
- "Not a device fault" (c) is 12.2% of Mac tickets against 18.9% of Windows tickets: lower only because a and b take their tickets first. Section 1.2 measures the label itself.
- The repeat group (d) is nearly empty for Macs (5 tickets, 0.5%, against 3.5%). Over all Mac tickets 3.6% repeat the same issue within 14 days (34 tickets; Windows 5.1%, 264 tickets).
- Mac tickets are closed faster in groups a, b and e+f and slower in c and d (median 1.86 h against 0.91 h in c, 2.11 h against 1.38 h in d).

### 1.2 "Not a device fault": the label itself (`a1_flags.csv`, `a1_label_coverage.csv`, `a1_not_device_fault_types.csv`)

{{A_NOTDEVICE}}

- The project's definition marks 27.9% of the labelled Mac tickets as not a device fault and 24.1% of the labelled Windows tickets: 3.8 points more for Macs. By resolution class alone it is 34.9% against 28.2%, by the 9 fix types alone 19.1% against 16.3%.
- The labels are as complete for Macs as for Windows (89.0% on both). In validation both platforms are less labelled than in training (a fix type on 72.3% of Mac and 70.9% of Windows validation tickets, against 97.3% and 95.9% in training): a time effect, not a Mac effect.

### 1.3 Why group b is so large for Macs (`a1_new_pc_base_rate.csv`)

{{A_NEWBASE}}

- For Windows a new PC is rare (2.5% of PC-Saturdays in training) and raises the ticket rate (1.94 and 2.37 times). For Macs 38.4% of PC-Saturdays in training and 41.8% in validation count as new (median first-seen age 72 and 61 days, against 332 and 382 for Windows), and a Mac ticket is on a new PC 40.6% and 42.4% of the time: 1.06 and 1.01 times the share of PC-Saturdays. **"New" is not a risk marker for Macs.** Group b is the Mac fleet's age profile in the store.
- "First seen" is the first reading day the store has for the PC, so it measures how long the store has seen the PC, not the PC's age. These files cannot tell new hardware from newly reporting Macs (a Jamf enrollment date exists in the sandbox inventory snapshots, section 2.8). The share does not fall from training to validation, so a late start of the Mac readings in the store does not explain it.

### 1.4 Hours to close (`a1_hours.csv`, `a1_hours_by_issue.csv`)

{{A_HOURS}}

Mac tickets are closed faster (median 0.84 h against 1.63 h, 52.4% within an hour against 43.4%); the long tail is similar (10.3% open over 7 days against 12.7%).

### 1.5 What the fix was (`a1_fix_types_top10.csv`, `a1_resolution_classes.csv`)

Top 10 fix types over both platforms, and over Macs alone (* = counts as not a device fault):

{{A_FIX}}

Resolution class of the tickets that have one:

{{A_RESOLUTION}}

- FT01 ("resolved", the generic closing words) is 23.2% of Mac fix-typed tickets (Windows 10.9%). FT02 (Spanish words) and FT25 (live caption, language) are 0.0% for Macs. Four types are in the Mac top 10 and not in the combined one: FT13 (booting, charger, button, press) 8.7% against 2.1%, FT30 (proxy, profile, policy, login) 4.8% against 0.6%, FT31 (charger, faulty, charging) 4.1% against 1.2%, FT34 (disconnected, task, response, voice) 4.0% against 0.7%.
- "Hardware replaced / repaired" is 26.7% of the class-labelled Mac tickets against 12.2%; "Auto-cleared / monitoring" 6.2% against 1.3% (the alert feed); "Access / account fix" 13.0% against 7.7%. The classes that rest on Windows software are nearly absent for Macs: "Driver / patch update" 0.7% against 10.2%, "Known problem / workaround" 0.7% against 9.4%, "Disk cleanup" 0.5% against 3.8%.

### 1.6 How the ticket came in (`a1_channel.csv`, `a1_channel_by_label_and_speed.csv`)

{{A_CHANNEL}}

- 62.4% of Mac tickets are assigned to the Tech Spot / Techbar walk-in desk (Windows 34.6%) and 25.3% have contact type Walk-in (12.3%); 25 Mac tickets (2.7%) have contact type Alert (Windows none); the Mac engineering desk holds 21 tickets with a median of 412 h.
- The not-a-device-fault share depends on the channel: Phone 56.6% (Windows 41.8%), Self-service 23.2% (16.8%), Walk-in contact 22.8% (15.6%), the Global tech support L1 desk 60.0% (50.5%); the Tech Spot desk is about equal (16.2% against 18.2%). The Mac excess is largest in Phone (+14.8 points) and smaller in Walk-in and Self-service contacts (+7.2 and +6.4).

### 1.7 Which issue rule put each Mac ticket into its issue (`a2_issue_mix.csv`, `a2_rule_parts.csv`, `a2_rule_flags.csv`)

{{A_ISSUES}}

Macs have 3.5 times the Windows share of Boot/power and Freezing, 3.3 times of Battery and 1.8 times of Wi-Fi, and almost no Driver reinstall (6 tickets). An issue is fired by a title word or a subcategory. 13 rule parts fire on shares of the issue's tickets that differ by a factor of 2 between the platforms, or have a not-a-device-fault share 20 points apart:

{{A_RULES}}

- *Different words for the same issue.* Freezing is "not responding" in the title for 72.6% of Mac Freezing tickets (Windows 4.3%) and "freez" for 8.2% (77.4%); Boot/power is "power on" for 50.6% (14.1%) and "boot" for 15.3% (47.7%); Disk is "storage" for 37.2% (4.6%) and the Capacity subcategory for 48.8% (19.3%).
- *Windows-only words.* "espacio" fires on 398 Windows Disk tickets and on no Mac ticket; "blue screen / bsod" on 19 Windows Crash tickets and on no Mac ticket.
- *A word that is often not a fault on Macs.* "slow" in the title fires on 17.6% of Mac Slow tickets (Windows 30.0%), and 45.8% of those are not a device fault (Windows 14.3%); "battery" in the title is not a device fault for 41.2% of the Mac tickets (18 tickets) against 0.0% for Windows (10 tickets).

### 1.8 Busy PCs and wrong links (`a3_*.csv`)

{{A_BUSY}}

- **The Mac PC with 20 validation tickets** (Mac PC 1 below) has 20 tickets from 19 distinct callers, all 20 tied to a PC by the short-name rule and to an item that is not a computer; 2 are contact type Alert and 2 category monitoring. It holds 6.5% of the Mac validation tickets (14 of them are Boot/power, 20% of the 70 Mac Boot/power tickets of validation); its median is 28.2 h with none closed within an hour (all Mac validation tickets: 0.93 h). It is also the one Mac PC with a week of 5 or more tickets (10 in its worst week, 18 in two weeks); no Windows PC has such a week (at most 4).

{{A_BUSY_PCS}}

- **The other three** are of the same kind: Mac PC 2 and Mac PC 4 have one caller each and every ticket is an alert from monitoring (8 and 7 tickets); Mac PC 3 has 7 callers for 8 tickets. The verdict for all four is a wrong link, not a failing Mac. The 17 Windows PCs with 5 or more tickets get no wrong-link verdict: 8 repeat callers and 9 with several callers and device-like tickets.

How the Mac tickets were tied to a PC, and the evidence that a link is wrong (the ticket's own serial names another device, its item names another host, or its item is not a computer):

{{A_LINKRULES}}

- 575 Mac tickets are tied by serial, 271 by full name, 38 by a name in the text and 50 by the short name. All 50 short-name tickets are tied to an item that is not a computer, and all 25 Mac tickets of contact type Alert are among them.
- Evidence that a link is wrong is on 18.5% of Mac tickets (173 of 934) against 23.7% of Windows tickets (1,230 of 5,188), and on 14.6% of the Mac tickets without the four busy PCs (130 of 891).
- Without the four busy Mac PCs, without the short-name links, or without every ticket that has link evidence (761 left), a Mac issue share moves by 5.5 points at most: Boot/power 18.8% to 15.9%, 15.5% and 13.3%; Slow 39.5% to 41.3%, 41.6% and 41.3%; Freezing 15.6% to 15.7%, 15.8% and 17.3% (`a3_issue_mix_after_removing_doubtful_links.csv`).

### 1.9 What Part A says about the Mac labels

1. **The labels are not the main reason Macs do not predict.** Coverage, the not-a-device-fault share and the share of doubtful links are alike on both platforms, and cleaning the links moves a share by 5.5 points at most.
2. **Three Mac-specific label problems remain, small but real:** (a) 50 Mac tickets (5.4%) are tied by the short name to an item that is not a computer, among them all 25 alert-feed tickets: drop that rule for Macs; (b) the funnel's "new PC" group takes 35.8% of Mac tickets for a reason that is not a risk (ratio 1.0): recode it for Macs, for example from an enrollment date; (c) "slow" and "battery" titles on Macs are often not a device fault (45.8% and 41.2%): the Mac Slow issue holds how-to and request tickets.
3. **What labels cannot fix:** the mix is of another kind (hardware outcomes 26.7% against 12.2%; Freezing, Boot/power and Battery are 39.2% of Mac tickets against 11.3% of Windows tickets) and Orion holds little sensor data for those issues (section 2).

## 2. Part B: do Mac-specific signals exist? (BigQuery, read-only, counts only)

### 2.1 Scope, method and cost

- **Names.** The columns and tables of the Orion dataset (28 tables, 380 columns) and of the Orion-named and Tanium-named tables of the query project (a copy of the Orion device table, a test view, 8 device-inventory snapshots, 2 Tanium test datasets, a Tanium application list and one personal Tanium sandbox dataset; metadata only) were matched against the 12 topics of the brief: 389 matches, 381 by column name and 8 by table name (`b1_name_search.csv`).
- **Values.** Of the 380 Orion columns, 216 are read as fields; the other 164 are 123 keys and timestamps, 28 identifier columns (IP, MAC, serial, user, certificate) and 13 free-text columns. For each of the 216: Macs with a usable value, days per Mac (quartiles), fill rate, daily coverage, and whether the column name is already local (`b2_field_coverage.csv`).
- **Words.** The free-text columns were never read as values. The evidence text of the event details was searched for 20 topic words (three searches) and only the number of Macs with a match left BigQuery (`b4_event_evidence_patterns.csv`).
- **A Mac** is a short host name with a macOS, Apple-manufacturer or Mac-chassis row on at least one day of the range and never a Windows row: **45,929 Macs**, 36,214 per day (median). It is not the registry's 47,592 Macs (other period and rule). **Usable value:** not NULL and not a missing marker (empty, `No Results`, `Sensor Error`, `Not Collected`, `N/A`, `Unknown`, `TSE-Error...`, -99999, 99999), every value read as text because the declared view types are stale. **Daily coverage:** Macs with a usable value that day over Macs with a device-table row that day (shown at 100% at most). **Covers 70% on most days:** daily coverage of 70% or more on more than half of the days read (106 of 211, or 5 of 8).
- **Days read.** 211 days (2026-04-01 to 2026-10-28) for 18 tables; 8 sample Wednesdays (04-08, 05-06, 06-03, 07-01, 07-29, 08-26, 09-23, 10-21) for the 3 widest (event details, application performance, installed applications); 8 weekly Wednesdays 09-09 to 10-28 for the 7 tables that hold no Mac row before 09-07.
- **Cost.** Every query was dry-run first. A dry run of an external table reports 0 bytes, so a run was capped at its dry-run bytes plus 10% plus 10 MB. 15 dry runs failed on a SQL error (a failed dry run bills nothing) and were corrected before any run.

{{B_COST}}

### 2.2 Which tables hold Mac rows (`b7_table_summary.csv`)

{{B_TABLES}}

17 of the 28 tables hold Mac rows: 11 daily telemetry tables for 96.7% to 100% of the 45,929 Macs, the disk latency table for 88.9% but on 78 of the 211 days only, and 5 lists of flagged devices for 2.9% to 46.5% (only the Macs that were flagged). The 11 tables without a Mac row are the Windows event log, hygiene checks, Wi-Fi, DHCP, GPU, drivers, driver errors, Intune certificates, user profiles, stability predictions and stability targets: the Windows-only tables of `MAC_CHECK_V1.md` plus four more, and none has a Mac row up to 28 Oct (8 weekly days for 7 of them, all 211 days for the other 4).

### 2.3 The fields that cover 70% of Macs on most days (`b2_field_coverage.csv`, `c_screening.csv`)

**216 fields: 68 cover 70% or more of Macs on most days, 66 have Mac values with less coverage, 82 have no Mac value at all.**

{{B_COVERING}}

- The 68 are all already local by column name: 61 by exact name and 7 in a derived form (for example `bat_cycles` from `battery_cycle_count`). Names only; no local value was read.
- The 66 with less coverage are: the 5 lists of flagged devices (57 columns, 2.9% to 46.5% of Macs), the crash log (3: only the Macs that crashed that day, 26.4% median daily coverage), disk latency (3: coverage 97% to 100% but only on 78 days), the performance summary's maximum CPU fields (2: 87.2% of Macs, fill 36.1%, 78 days at 70%) and adapter speed (1: 21.6% of Macs, fill 0.8%).
- The 82 with no Mac value are columns that no Mac row fills (Windows-specific or unused for Macs): 50 in the 11 tables without Mac rows, 22 in the device table, 5 in the performance summary, 1 in the slowness list and 4 in the storage list.

### 2.4 The 12 topics of the brief (`b9_topic_summary.csv`)

{{B_TOPICS}}

The fields found, the closest fields where there are none, and the evidence:

{{B_TOPIC_FIELDS}}

### 2.5 What the Mac readings look like (`b8_mac_score_variation.csv`)

{{B_SCORES}}

Three scores that should carry boot, logon and crash information are one constant (100) on every Mac reading; Disk Latency and Memory are 100 on 99.9% of readings and Disk Capacity on 96.4%. The scores that vary are CPU, Network Outage, Process Network Latency, Wi-Fi Signal, App Crash (68.0% at 100) and the overall Performance Score (59 distinct values). So a Mac model sees usage, network and crash-count signals, and nothing that separates a Mac that fails to boot, freezes or loses power from one that does not.

### 2.6 Event categories and the text search (`b3_key_values.csv`, `b4_event_evidence_patterns.csv`)

Event categories of the event details table (8 sample days; the performance events table has the same 8 categories with Mac counts 0% to 0.8% higher, Memory 150 against 146 Macs, `b3_key_values.csv`):

{{B_EVENTS_DETAILS}}

The evidence text of those events searched for the topic words (Macs with at least one match, over the Macs that have events of that category; 3 searches, `b4_event_evidence_patterns.csv`):

{{B_EVIDENCE}}

- **No panic, thermal, shutdown, FileVault, I/O error or memory-pressure text** in the evidence of the 8 event categories or of the 3 missing-marker values (0 Macs). The 8 categories are CPU, network, Wi-Fi, app crash, disk and memory events: none is a kernel, power or thermal event.
- `kernel_task` is named in the CPU event evidence of 92.9% of the Macs that have CPU events (65.2% of the Mac CPU event rows): the macOS kernel process is the usual top CPU user, a hint at system load and not a throttling field.
- Process names explain the other hits: `apfs` (3,416 Macs in CPU events), the MDM agents `mdmclient`, `jamf`, `intune`, `profiles` (47.5% of Macs in CPU events), `softwareupdate` (12.7% of Macs in CPU events, 24.5% in network latency events) and the hang words (5.3% of Macs in network latency events). They show which processes run, not a disk, MDM or update status.

### 2.7 What a Mac is in Orion (`b5_mac_fleet_make_up.csv`)

{{B_FLEET}}

Apple silicon is 99.4% of the Macs; macOS 26.x runs on 93.0% and 27.x on 6.2%; the battery condition is Normal on 98.7% and "Service Recommended" on 1.1% (about 400 Macs); the action lock is off on every Mac. The custom tags are management groups, not health data:

{{B_TAGS}}

The four tags at 98.5% or more are near-constants (no information about which Mac fails); the Ring tags look like deployment rings.

### 2.8 Outside Orion (`b6_sandbox_*.csv`, `b6_tanium_test_1_fields.csv`)

**Inventory snapshots** (8 Orion-named tables of the query project that carry Orion, Jamf, Intune and Cascade columns side by side; the three read are the latest snapshot and the 30- and 60-day ones):

{{B_SANDBOX}}

- The 15 Jamf fields repeat Orion's (OS version and build, processor type, RAM, battery cycle count, condition and capacity, free disk space, drive capacity) and add 6: core count, processor speed, a managed flag, last check-in, last inventory update and last enrollment. None is a failure signal. The enrollment date could date a Mac (section 1.3). They are snapshots, not a daily history, in a sandbox dataset: outside Part C.
- The Intune fields are empty for Macs (0.0%); the Cascade fields (CPU type, architecture, battery condition, OS version, device type) mostly repeat Orion's, at 93.6% to 97.4% of Mac rows.
- **Tanium test datasets:** the hardware table (an external table of April 2025) holds 1 row, a Windows PC, and no Mac row (its FileVault, battery and OS columns exist, but no Mac row fills them); the test device table is one day of August 2025 with 152,847 Mac rows (35,686 Mac hosts); the one personal Tanium sandbox dataset has 1 table with 3 columns and no match.
- **The copy of the Orion device table** (January to July 2026) holds 1.0 to 1.1 million Mac rows a month for 37,177 to 38,985 Mac hosts: the same fields, nothing new.

**Named but not opened** (the listing of datasets is a free API call; no column was read, because the brief names Orion and Tanium only):

| group | tables | what the table names say |
| :--- | ---: | :--- |
| Jamf, Intune and SCCM device data (production project) | 14 | Jamf: `jamf_device_data`, `jamf_applications`, `jamf_app_version_compliance`, `jamf_patch_releases`, `jamf_software_data_catalog`; Intune: managed device detail, Autopilot devices, history and events; SCCM: device data, device affinity, installed software; `alm_hardware_detail`, `entraid_devices` |
| Cascade device catalog (production project) | 22 (10 are query caches) | `cascade_device`, `device_catalog`, `device_union`, `device_serialID_catalog`, `computer_model_tier`, device assignment tables |
| Mac engineering data (query project) | 20 | `active_macs`, `cpu_events`, `daily_device_detail`, `daily_event_details`, `daily_performance_detail`, `app_performance`, `jamf_data_lake`, `jamf_data_lookup`, `jamf_data_mar26`, `mac_os_adoption`, `mac_application_reporting`, `cascade_data`, `performance_data` |
| Mac application install data (query project) | 8 | `mac_compliance_trends`, `mac_daily_application_info`, `mac_historical_application_info`, `first_seen_test` and 4 more |
| Other Mac-named tables (query project) | 4 | `mac_persona`, `pepc_mac` with `pepc_win`, `Mac_Data` of a hardware-refresh dataset |

## 3. Part C: download

### 3.1 Screening

The rule of the brief: download only fields that cover 70% or more of Macs on most days **and** are not already local; Macs only, 2026-04-01 to 2026-10-28, the device key kept; print rows, bytes and cost first; ask if the cost is over $20; store raw parquet under `data/raw/orion/mac_extra/<table>/` with a manifest.

- **Half 1 (coverage):** 68 of the 216 fields pass (section 2.3).
- **Half 2 (not local):** none of the 68 passes. All are in a local folder that carries the same Orion table, by exact name (61) or in a derived form (7) (`c_screening.csv`).
- **The 12 fields that have Mac values and no local column of that name** are `prediction_date`, `first_flagged_date`, `source_data_date` (flagged-device lists of slowness and storage), `disk_last_seen`, and `run_date`, `target_key`, `dispatched_ts`, `completed_ts`, `user_context` (remediation log): date and key columns of lists that hold 2.9% to 46.5% of Macs and reach 70% on 0 days (`c_not_local_fields.csv`). The other fields with Mac values of the same lists (8 of the 11 slowness fields, 19 of the 23 storage fields, 14 of the 19 remediation fields) are local by name.
- **Result:** nothing is eligible. No download query was run, `data/raw/orion/mac_extra/` was not created, `c_download_manifest.csv` holds only its header (table, columns, rows, first and last day, bytes, query cost), rows 0, bytes 0, cost $0.

### 3.2 The one gap, sized and not run (`c_gapfill_proposal.csv`)

"Local" was judged by column name, and `operating_system`, `os_version`, `operating_system_build_number`, `cpu` and `cpu_architecture` of `device_daily_detail` are local only for W30-W44 (from 20 Jul; `data/raw/orion/device_daily_detail` W30-W43 and `data/features/backfill_vpn2_raw/device_daily_detail` W43-W44). For the 110 days from 2026-04-01 to 2026-07-19 they are not local. A gap-fill of those 5 columns plus host and day, Mac rows only, is **3,988,581 rows, 4.665 GB scanned, $0.0265**, a parquet file under 150 MB (dry run). **It was not run:** by the rule nothing is eligible, and the new information would be one fleet-level factor (the OS version of each week) and the chip, which the Apple model identifier and RAM of the Mac PROFILE already imply. It waits for approval and is not recommended now (section 5).

## 4. Corrections and reading notes

1. **`MAC_V1.md` section 10** says "The macOS version and the CPU type are not in the local data (no new pull)". That is right for the frame inputs and for the days before W30, and wrong for W30-W44: the raw local `device_daily_detail` files hold `operating_system`, `os_version`, `operating_system_build_number`, `cpu` and `cpu_architecture` for those weeks (section 3.2). They were not frame inputs. `MAC_V1.md` itself is not edited.
2. **Group b of the step-21b analysis** (new PC) is not an "unpredictable new PC" group for Macs: 35.8% of Mac tickets fall in it because 38.4% to 41.8% of Mac PC-Saturdays count as new, and the ticket rate on new Macs is the same as on the others (ratio 1.0, section 1.3).
3. **Confirmed:** `mac_bigquery_check.md` and `MAC_CHECK_V1.md` found the Windows-only tables without Mac rows; Part B finds none up to 28 Oct either (8 weekly days per table), and four more tables without Mac rows. The Mac count is 45,929 over 211 days here against 43,736 over 17 Apr to 6 Sep in the earlier check (a different period).

## 5. Recommendation

| Mac issue (share of the 934 Mac tickets) | what Orion holds for Macs | signal |
| :--- | :--- | :--- |
| Slow 39.5% | CPU, memory pressure, free disk space, top-process CPU, application performance (all local) | exists, already used in `MAC_V1.md` |
| Boot/power 18.8% | uptime, last reboot, reboot required; no shutdown cause, panic or power event; Boot Time Score constant | **none** |
| Freezing 15.6% | CPU and memory pressure, application crash counts; no hang report | weak |
| Wi-Fi 9.4% | Wi-Fi signal and network scores, adapters, network latency per process | exists |
| Crash 6.6% | application crash counts; System Crash Score constant; no panic log | weak |
| Battery 4.7% | battery condition, cycle count, capacity | exists |
| Disk 4.6% | free space and latency; no SMART or APFS | partial |
| Driver reinstall 0.6% | none (no driver table has Mac rows) | not applicable |

**Leave Macs to triage; I8 stays off.**

- **Retry the Mac model with the new fields: no.** No field qualifies, and no field of the brief's list that Macs lack (panic, shutdown cause, thermal, SMART or APFS, FileVault, update status) exists in Orion. The model would see what `MAC_V1.md` already tried.
- **Fix the Mac issue labels first: not first.** The labels are not the main reason (section 1.9). The three fixes are cheap if Macs return: drop the short-name links for Macs, recode "new PC" for Macs, and separate the "slow" and "battery" titled tickets that are not a device fault.
- **What would change the answer:** (1) a Mac failure sensor in Orion (panic log, shutdown cause, thermal, SMART or APFS, FileVault, update status); (2) the Jamf tables or the Mac engineering dataset turn out to hold such a field (the check is the column names only, about $0.001, and needs your go-ahead because they are outside Orion and Tanium); (3) a Mac enrollment date to replace "first seen" as the age of a Mac.
- The optional OS and chip gap-fill ($0.0265) is not worth running now: it adds one fleet-level factor, not a signal about which Mac fails.
- The hardware-model fleet report of `MAC_V1.md` stays the Mac recommendation: it shows where Mac tickets concentrate and is not an alert list.

## 6. Checks, cost, caveats, files

- **Checks.** 31 numbers of Part A equal the earlier documents (`a0_checks.csv`). The Part C screening was re-derived from `b2_field_coverage.csv` (68 pass the coverage half, 0 the local half). Privacy scan of this file, the report files and the scripts for host names, serials, user names, IP and MAC addresses, e-mail addresses, ticket numbers, project and dataset names: {{SCAN}}.
- **Cost.** Table in section 2.1: 74 queries, 649.78 GB billed, $3.6936 at $6.25 per TiB; 156 dry runs (141 passed, 15 failed on a SQL error and billed nothing); the largest query read 92.7 GB (the performance categories, 211 days). No query was over 200 GB and the total was never near $20. The job names of 15 rows of `bq_query_log.csv` were relabelled once after the run to hide dataset names; no byte count, status or time was changed.
- **Caveats.** Everything in Part B is counts (Macs, rows, days), never a value of a device. Coverage on the 3 widest tables rests on 8 sample Wednesdays, and on the 7 Windows-only tables on 8 weekly days. "Local" is judged by column name in the local folders and by the weeks of those folders; no local value was read. A Mac here is a host-name rule over device-table rows, not the registry. The `kernel_task` share is a hint, not a thermal field. The Mac issue shares of Part A are of tickets linked to a PC by the project's rules, with the link problems described in section 1.8.
- **Rule slip.** One content search (for references to an earlier document) was started with the project root as its path, against the rule to name folders explicitly. It timed out after 20 s and returned nothing (the search tool skips hidden folders by default); no `.secrets` path was named, listed or read.
- **Files.** `reports/mac_signals_v1/` (index in `README.md`), `docs/build_log/MAC_SIGNALS_V1.md` (this file) and `docs/build_log/MAC_SIGNALS_V1_scripts/` (`common.py` paths and the CSV writer with its privacy guards; `a0` to `a3` Part A; `bqx.py` the read-only BigQuery helper; `b0` to `b12` Part B; `b13_tables.py`, `b14_doc.py`, `b14_template.md` this file; `b15_privacy_scan.py`; `c1_plan.py` the gap-fill sizing). The scratch folder `results/mac_signals_v1/` was deleted at the end. Dataset names for `b2_metadata.py`, `b10_sandbox.py` and `b12_tanium_test1.py` are read from a scratch file (`bqx.sandbox_name`) and are not kept in the code.
