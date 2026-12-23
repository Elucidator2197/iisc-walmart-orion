# ORION_BASELINE_V1: what each Orion reading is, how it is captured, and what is normal

Written for: someone seeing Orion for the first time. Read only: no model, no data change, new files only. Company data only; this file holds no PC name, serial, user name or ticket text (reading names, hardware class and OS names only).

## Scope and choices (read first)

- **Population:** all PCs as one (Windows, Mac, VM), PC type as a breakdown. 50,000 PCs (Windows 40,775, Mac 5,362, VM 3,863) out of 384,422; the sample is the first 50,000 of the registry in hash order. Fleet coverage (part 4) uses all PCs.
- **Period:** development weeks W22-W37, readings Mon 25 May to Sun 13 Sep 2026 (day-to-day change needs two consecutive days). Pre-ticket weeks use days from 23 May. Tickets opened up to Fri 18 Sep were used to find the cases (the W38 ticket file was opened for its 14-18 Sep rows only). Nothing later was read. Week files above W37 were never opened.
- **A PC-day** is one PC on one day that has a row in the table. **Fill** = share of those rows with a usable value (no marker, no -99999). Percentiles are over PC-days with a value.
- **Counts** (events, crashes, errors): "with one or more" is the share of PC-days with a value of 1 or more; "median on those days" is the median of the days with at least one.
- **Day-to-day variation** = median absolute change of the same PC between two consecutive days.
- **Healthy vs before a ticket** (part 3): a PC-week is a PC and a Saturday S of W22-W37; its value is the mean of the 7 days S-7 to S-1 (3 days needed). A **case** is an eligible PC-week (7+ reading days in the 43 days before S) with a ticket that fits the issue, opened in [S, S+7), with the live rules (`issue_rules_allpc.py`). **Healthy** = eligible PC-weeks of the sampled PCs with no ticket of any of the 15 device issues in [S, S+7). Healthy medians are weighted to the same Saturdays and the same PC-type mix as the cases. "Most related" = the one-input AUC inside each PC type (cases against healthy of the same type), the 10 strongest, skipping a reading whose rank correlation with an already chosen one is above 0.9. This is descriptive: the readings are chosen on the same weeks they are shown on, so differences are larger than they would be on new weeks.
- **Disk limit:** you changed the stop limit from 22 GB to 12 GB free during the run (free disk moved between 20 and 25 GB because of other processes); it never fell under 12 GB. Free disk was checked before every table.
- **Left out of the main table** (in `reading_stats.csv` and `part2_baseline_by_type.csv`): the 19 adapter-maker counts, the fleet's no. 1-10 top-process columns, event records with no category, the 12 performance-event matches (copies of the events), Orion category status and weight columns, and counts of "number of rows" type. Installed-software flags, driver/app change counts, hardware-model one-hots and ticket history are inputs of the model but not daily readings.
- **Known limits of the data:** the Mac disk-used reading is wrong (part 1). Windows event log, DHCP, GPU, hygiene and driver errors have no Mac rows. Orion category scores exist only for Macs in the period. Top-process values are clipped at the model's training 99.9th percentile.

## MAIN TABLE: every reading, by area

"Normal value" = fleet median of PC-days; "normal range" = 25th to 75th percentile; "unusual when" = the 95th percentile (or the 5th for readings where low is bad); the last column is the median over PC-weeks of the 7-day average before a ticket of the issue the reading is most related to, against healthy PC-weeks of the same Saturdays and PC mix (the issue is in brackets; "no clear difference" marks readings whose best AUC is under 0.53, i.e. not really related to any issue). Rows marked Windows + VM only have no Mac readings, so "all PCs" there means Windows and VM.

| Reading | What it means | Unit | Normal value on a typical PC | Normal range (25th to 75th percentile) | Unusual when (95th or 5th percentile, the bad side) | Typical value in the week before a ticket of its most related issue |
|---|---|---|---|---|---|---|
| CPU: CPU use | average share of the processor in use during the day | % | 10% | 5% to 19% | above 36% | 19% vs 10% healthy (Wi-Fi) |
| CPU: CPU kernel time | average share of the processor spent inside the operating system itself | % | 5% | 3% to 10% | above 19% | 10% vs 5% healthy (Wi-Fi) |
| CPU: CPU events | Orion event records 'CPU' (processor overload) that day | count per day | 0 | 0 (same for most PCs) | above 3 | any in 30% of weeks vs 21% healthy (Disk) |
| CPU: Processor speed limited (event 37) (Windows + VM only) | Kernel-Processor-Power warning: processor running slower than its rated speed | count per day | 0 | 0 (same for most PCs) | above 12 | any in 21% of weeks vs 15% healthy (Wi-Fi - no clear difference) |
| CPU: Busiest process (kernel CPU) | CPU kernel time of the busiest process of the day | % of CPU | 8% | 3% to 18% | above 65% | 18% vs 10% healthy (Wi-Fi) |
| CPU: Average busy process (kernel CPU) | average CPU kernel time of the listed processes | % of CPU | 5% | 2% to 10% | above 28% | 11% vs 5% healthy (Wi-Fi) |
| CPU: All busy processes (kernel CPU) | CPU kernel time of the listed processes added up | % of CPU | 24% | 12% to 52% | above 141% | 56% vs 26% healthy (Wi-Fi) |
| CPU: CPU of the hungriest program | highest average CPU of one program that day | % of CPU | 1% | 1% to 2% | above 6% | 2% vs 1% healthy (Battery) |
| CPU: GPU load, average (busiest card) (Windows + VM only) | highest, over the day's cards, of the card's average utilisation | % | 0% | 0% to 2% | above 9% | 4% vs 1% healthy (Battery) |
| CPU: GPU load, peak (busiest card) (Windows + VM only) | highest over the cards of the card's peak utilisation | % | 6% | 1% to 14% | above 43% | 17% vs 8% healthy (Crash) |
| Memory: Memory use | average share of the installed memory in use during the day | % | 61% | 51% to 74% | above 85% | 53% vs 61% healthy (Driver) |
| Memory: Memory events (daily summary) | Orion 'memory' problem matches that day | count per day | 0 | 0 (same for most PCs) | above 12 | any in 46% of weeks vs 26% healthy (Disk) |
| Memory: Memory events | Orion event records 'memory' that day | count per day | 0 | 0 (same for most PCs) | above 14 | any in 47% of weeks vs 26% healthy (Disk) |
| Memory: Memory of the hungriest program | highest average memory of one program that day (unit not documented) | memory units (not documented) | 8 | 4 to 14 | above 25 | 14 vs 8.9 healthy (Disk) |
| Memory: Installed memory (usable) | memory the operating system can use | GB | 16 GB | 16 to 31 GB | below 7.9 GB | 31 GB vs 16 GB healthy (Driver) |
| Disk: Disk used | share of the main disk that is full. Mac values are not usable: the parser reads the first volume of the Mac disk text (Mac median 4% used). | % | 38% | 27% to 57% | above 90% | 89% vs 42% healthy (Disk) |
| Disk: Free disk space | free space left on the main disk | GB | 153 GB | 91 to 314 GB | below 22 GB | 47 GB vs 137 GB healthy (Disk) |
| Disk: Free disk space (share) | share of the main disk that is still free (100 minus disk used). Mac values are not usable (derived from disk used). | % | 62% | 43% to 73% | below 10% | 11% vs 58% healthy (Disk) |
| Disk: Disk-capacity events | Orion event records 'disk capacity' (disk nearly full) that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 4% of PC-days) | 0.43 vs 0 healthy (Disk) |
| Disk: Disk-latency events | Orion event records 'disk latency' (slow disk) that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.5% of PC-days) | any in 2% of weeks vs 1% healthy (Freezing - no clear difference) |
| Disk: Windows Storage log: Error entries (Windows + VM only) | Error entries in the Storage log (disk and storage driver) that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 4% of PC-days) | any in 2% of weeks vs 7% healthy (Wi-Fi - no clear difference) |
| Disk: Storage diagnostic error 507 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 4% of PC-days) | any in 2% of weeks vs 6% healthy (Disk - no clear difference) |
| Disk: Storage diagnostic error 500 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 1% of weeks vs 2% healthy (Wi-Fi - no clear difference) |
| Disk: Storage diagnostic error 501 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 1% of weeks vs 0% healthy (Freezing - no clear difference) |
| Disk: Storage diagnostic error 502 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 1% of PC-days) | any in 3% of weeks vs 1% healthy (Freezing - no clear difference) |
| Disk: Storage diagnostic error 503 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 1% of weeks vs 0% healthy (Freezing - no clear difference) |
| Disk: Storage diagnostic error 504 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 0% of weeks vs 0% healthy (Driver - no clear difference) |
| Disk: Storage diagnostic error 505 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 1% of PC-days) | any in 3% of weeks vs 1% healthy (Freezing - no clear difference) |
| Disk: Storage diagnostic error 506 (Windows + VM only) | StorDiag error entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 1% of weeks vs 0% healthy (Freezing - no clear difference) |
| Disk: Storage diagnostic entry 510 (Windows + VM only) | StorDiag entry (disk / storage diagnostics) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 1% of weeks vs 0% healthy (Wi-Fi - no clear difference) |
| Disk: Disk errors (Windows + VM only) | largest total-disk-error count over the day's disk health checks | count | 2 | 2 (same for most PCs) | above 3 | 2 vs 2 healthy (Disk) |
| Disk: Disk SMART errors (Windows + VM only) | largest SMART (disk self-test) error count over the day's checks | count | 0 | 0 (same for most PCs) | any (1 or more; 0.2% of PC-days) | any in 1% of weeks vs 0% healthy (Freezing - no clear difference) |
| Disk: Disk bad blocks (Windows + VM only) | largest share of unreadable disk blocks over the day's checks | % | 0% | 0% (same for most PCs) | above 1% | 0% vs 0% healthy (Wi-Fi) |
| Disk: Non-compliant disk checks (Windows + VM only) | number of the day's disk hygiene checks with status Non-Compliant | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 4% of weeks vs 2% healthy (Freezing - no clear difference) |
| Disk: Main disk size | total size of the primary disk | GB | 236 GB | 236 to 474 GB | above 951 GB | 474 GB vs 236 GB healthy (Driver) |
| Disk: Free disk space (device table) | free space on the primary disk, from the device table | GB | 152 GB | 90 to 313 GB | below 21 GB | 22 GB vs 136 GB healthy (Disk) |
| Disk: Free disk space (share of main disk) | free space as a share of the main disk, from the device table (free / total) | % | 59% | 41% to 69% | below 9% | 11% vs 57% healthy (Disk) |
| Battery: Battery health | the battery's full-charge capacity as a share of its design capacity; 100 is like new | % | 86% | 74% to 98% | below 48% | 93% vs 85% healthy (Crash) |
| Battery: Battery charge cycles | how many times the battery has been fully charged and drained | cycles | 69 cycles | 7 to 202 cycles | above 554 cycles | 158 cycles vs 89 cycles healthy (Battery) |
| Network: Slow-network events (daily summary) | Orion 'slow network response' matches that day | count per day | 2.5 | 0 to 22 | above 250 | 98 vs 9.7 healthy (Battery) |
| Network: Network-outage events (daily summary) | Orion 'network outage' matches that day | count per day | 0 | 0 (same for most PCs) | above 2.5 | 1.4 vs 0 healthy (Wi-Fi) |
| Network: Slow-network events | Orion event records 'process network latency' that day | count per day | 2 | 0 to 16 | above 248 | 93 vs 9 healthy (Battery) |
| Network: Wi-Fi signal events | Orion event records 'Wi-Fi signal' (weak signal) that day | count per day | 0 | 0 (same for most PCs) | above 8 | 0.71 vs 0 healthy (Battery) |
| Network: Network-outage events | Orion event records 'network outage' that day | count per day | 0 | 0 (same for most PCs) | above 4 | 1 vs 0 healthy (Wi-Fi) |
| Network: Wi-Fi records (Windows only) | number of Wi-Fi network records of the PC that day | count per day | 1 | 1 (same for most PCs) | above 1 | 1 vs 1 healthy (Slow - no clear difference) |
| Network: Wi-Fi networks seen (Windows only) | number of different Wi-Fi network names seen that day | count per day | 1 | 1 (same for most PCs) | above 1 | 1 vs 1 healthy (Slow - no clear difference) |
| Network: Wi-Fi signal, strongest (Windows only) | strongest Wi-Fi signal reading of the day; whole numbers 1 to 5, higher is stronger (inferred) | signal level 1-5 (inferred) | 4 | 4 (same for most PCs) | below 2 | 4 vs 4 healthy (Slow) |
| Network: Wi-Fi signal, weakest (Windows only) | weakest Wi-Fi signal reading of the day; whole numbers 1 to 5 (inferred) | signal level 1-5 (inferred) | 4 | 4 (same for most PCs) | below 2 | 4 vs 4 healthy (Slow) |
| Network: Wi-Fi signal, average (Windows only) | average Wi-Fi signal reading of the day; 1 to 5 (inferred) | signal level 1-5 (inferred) | 4 | 4 (same for most PCs) | below 2 | 4 vs 4 healthy (Slow) |
| Network: Network adapters | number of network adapters (physical and virtual) the PC lists that day | count | 4 | 2 to 5 | above 8 | 5 vs 4 healthy (Disk) |
| Network: Network interfaces with DHCP (Windows + VM only) | number of network interfaces with a DHCP record that day | count | 1 | 1 (same for most PCs) | above 2 | 1 vs 1 healthy (Crash) |
| Network: Wi-Fi interfaces with DHCP (Windows + VM only) | number of those interfaces that are wireless | count | 0 | 0 to 1 | above 1 | 1 vs 0 healthy (Battery) |
| Network: Wired interfaces with DHCP (Windows + VM only) | number of those interfaces that are wired Ethernet | count | 1 | 0 to 1 | above 1 | 0 vs 1 healthy (Battery) |
| Crashes and errors: Orion events, all kinds | problems Orion matched on the PC that day, all categories added up | count per day | 9.5 | 2.5 to 77 | above 274 | 115 vs 30 healthy (Battery) |
| Crashes and errors: Application-crash events (daily summary) | Orion 'application crash' matches that day | count per day | 0 | 0 to 2.5 | above 250 | 1.1 vs 0.36 healthy (Disk) |
| Crashes and errors: Application crashes | program crashes logged that day, all programs added up | count per day | 0 | 0 to 1 | above 240 | 0.71 vs 0.14 healthy (Disk) |
| Crashes and errors: Application-crash events | Orion event records 'application crash' that day | count per day | 0 | 0 to 1 | above 240 | 0.71 vs 0.14 healthy (Disk) |
| Crashes and errors: System-crash events | Orion event records 'system crash' (blue screen) that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.4% of PC-days) | any in 6% of weeks vs 2% healthy (Crash - no clear difference) |
| Crashes and errors: Orion event records, all | all Orion event records of the PC that day | count per day | 17 | 11 to 75 | above 286 | 115 vs 36 healthy (Battery) |
| Crashes and errors: Windows log: Critical entries (Windows + VM only) | Windows event-log entries of level Critical that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 5% of PC-days) | any in 37% of weeks vs 18% healthy (Disk) |
| Crashes and errors: Windows log: Error entries (Windows + VM only) | Windows event-log entries of level Error that day | count per day | 0 | 0 to 1 | above 21 | 0.29 vs 0.14 healthy (Windows OS) |
| Crashes and errors: Windows log: Warning entries (Windows + VM only) | Windows event-log entries of level Warning that day | count per day | 0 | 0 to 1 | above 12 | 1.7 vs 0.14 healthy (Battery) |
| Crashes and errors: Windows System log: Error entries (Windows + VM only) | Error entries in the System log that day | count per day | 0 | 0 (same for most PCs) | above 14 | 0.29 vs 0.14 healthy (Windows OS) |
| Crashes and errors: Windows Update failed (event 20) (Windows + VM only) | WindowsUpdateClient error: an update failed to install | count per day | 0 | 0 (same for most PCs) | above 14 | 0.29 vs 0.14 healthy (Windows OS) |
| Crashes and errors: Driver failed to load (event 219) (Windows + VM only) | Kernel-PnP warning: a driver could not be loaded for a device | count per day | 0 | 0 (same for most PCs) | above 7 | 1.4 vs 0 healthy (Battery) |
| Crashes and errors: Hardware error corrected (event 17) (Windows + VM only) | WHEA-Logger warning: the hardware reported a corrected error | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 16% of weeks vs 4% healthy (Crash) |
| Crashes and errors: Sensor error (event 0) (Windows + VM only) | 'Sensor' source error entry | count per day | 0 | 0 (same for most PCs) | above 1 | any in 0% of weeks vs 11% healthy (Battery) |
| Crashes and errors: ACPI error (event 13) (Windows + VM only) | ACPI error entry (power / hardware management) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.2% of PC-days) | any in 3% of weeks vs 1% healthy (Component failure - no clear difference) |
| Crashes and errors: User-mode driver crashed (event 10111) (Windows + VM only) | DriverFrameworks-UserMode critical: a user-mode driver stopped | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.2% of PC-days) | any in 4% of weeks vs 1% healthy (Wi-Fi - no clear difference) |
| Crashes and errors: Display driver recovered (event 4101) (Windows + VM only) | Display warning: the video driver stopped responding and recovered | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.1% of PC-days) | any in 0% of weeks vs 0% healthy (Driver - no clear difference) |
| Crashes and errors: Application crashes (crash log) | crashes of all programs added up (crash log) | count per day | 0 | 0 to 1 | above 240 | 0.71 vs 0.14 healthy (Disk) |
| Crashes and errors: Crashes of the worst program | crash count of the program that crashed most that day | count per day | 3 | 1 to 50 | above 241 | 1.3 vs 7 healthy (Battery) |
| Crashes and errors: Programs that crashed | number of different programs that crashed that day | count per day | 0 | 0 to 1 | above 2 | 0.43 vs 0.14 healthy (Disk) |
| Crashes and errors: Crashes of the worst program (app table) | crash count of the program that crashed most that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 12% of weeks vs 9% healthy (Disk - no clear difference) |
| Crashes and errors: Application crashes (app table) | crashes of all programs added up (application performance table) | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 12% of weeks vs 9% healthy (Disk - no clear difference) |
| Crashes and errors: Drivers with an error (Windows + VM only) | drivers with a Device Manager error code above 0 | count per day | 0 | 0 to 1 | above 2 | 1.3 vs 0.14 healthy (Wi-Fi) |
| Crashes and errors: Driver error 10 (Windows + VM only) | device cannot start | count per day | 0 | 0 (same for most PCs) | above 1 | 0.62 vs 0 healthy (Wi-Fi) |
| Crashes and errors: Driver error 14 (Windows + VM only) | device needs a restart to work | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 1% of PC-days) | any in 9% of weeks vs 3% healthy (Battery - no clear difference) |
| Crashes and errors: Driver error 22 (Windows + VM only) | device is disabled | count per day | 0 | 0 to 1 | above 1 | 0.71 vs 0 healthy (Wi-Fi) |
| Crashes and errors: Driver error 24 (Windows + VM only) | device is not present or not working | count per day | 0 | 0 (same for most PCs) | above 1 | any in 1% of weeks vs 6% healthy (Battery - no clear difference) |
| Crashes and errors: Driver error 28 (Windows + VM only) | drivers for the device are not installed | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 1% of weeks vs 3% healthy (Disk - no clear difference) |
| Crashes and errors: Driver error 43 (Windows + VM only) | Windows stopped the device because it reported problems | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 6% of weeks vs 4% healthy (Component failure - no clear difference) |
| Crashes and errors: Driver error, other code (Windows + VM only) | records with another error code above 0 | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 1% of PC-days) | any in 13% of weeks vs 2% healthy (Wi-Fi) |
| Boot and logon: Slow-boot events | Orion event records 'boot time' that day | count per day | 0 | 0 (same for most PCs) | above 1 | any in 35% of weeks vs 20% healthy (Wi-Fi) |
| Boot and logon: Slow-logon events | Orion event records 'logon time' that day | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 2% of PC-days) | any in 25% of weeks vs 5% healthy (Disk) |
| Boot and logon: Boot driver failed (event 7026) (Windows + VM only) | Service Control Manager: a boot-start driver did not load | count per day | 0 | 0 (same for most PCs) | above 1 | any in 5% of weeks vs 32% healthy (Battery) |
| Scores: Orion performance score | Orion's overall health score of the PC for the day; 100 is best | score 0-100 | 90 | 83 to 98 | below 68 | 80 vs 92 healthy (Disk) |
| Scores: Orion boot time score (Mac only) | Orion's 0-100 score for the 'boot time' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Boot - no clear difference) |
| Scores: Orion CPU score (Mac only) | Orion's 0-100 score for the 'CPU' category of the PC that day; 100 is best | score 0-100 | 33 | 14 to 100 | below 6 | 52 vs 48 healthy (Boot - no clear difference) |
| Scores: Orion application crash score (Mac only) | Orion's 0-100 score for the 'application crash' category of the PC that day; 100 is best | score 0-100 | 100 | 50 to 100 | below 1 | 87 vs 93 healthy (Battery - no clear difference) |
| Scores: Orion disk capacity score (Mac only) | Orion's 0-100 score for the 'disk capacity' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Battery) |
| Scores: Orion disk latency score (Mac only) | Orion's 0-100 score for the 'disk latency' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Boot - no clear difference) |
| Scores: Orion logon time score (Mac only) | Orion's 0-100 score for the 'logon time' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Boot - no clear difference) |
| Scores: Orion memory score (Mac only) | Orion's 0-100 score for the 'memory' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Boot - no clear difference) |
| Scores: Orion network outage score (Mac only) | Orion's 0-100 score for the 'network outage' category of the PC that day; 100 is best | score 0-100 | 50 | 33 to 100 | below 13 | 57 vs 59 healthy (Battery) |
| Scores: Orion Wi-Fi signal score (Mac only) | Orion's 0-100 score for the 'Wi-Fi signal' category of the PC that day; 100 is best | score 0-100 | 14 | 8 to 33 | below 4 | 14 vs 19 healthy (Battery) |
| Scores: Orion system crash score (Mac only) | Orion's 0-100 score for the 'system crash' category of the PC that day; 100 is best | score 0-100 | 100 | 100 (same for most PCs) | below 100 | 100 vs 100 healthy (Boot - no clear difference) |
| Scores: Orion process network latency score (Mac only) | Orion's 0-100 score for the 'process network latency' category of the PC that day; 100 is best | score 0-100 | 5 | 1 to 13 | below 0 | 1 vs 7 healthy (Battery) |
| Uptime and reboots: Uptime | days since the last restart (under 1 day is read as 0.5) | days | 4 days | 1 to 9 days | above 24 days | 2.1 days vs 4 days healthy (Disk) |
| Uptime and reboots: Unexpected restart (event 41) (Windows + VM only) | Kernel-Power critical entry: the PC restarted without a clean shutdown | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 5% of PC-days) | any in 35% of weeks vs 17% healthy (Disk) |
| Uptime and reboots: Days since last reboot (device table) | days between the day and the last reboot time recorded in the device table | days | 5 days | 2 to 11 days | above 28 days | 2.7 days vs 5 days healthy (Disk) |
| Other: Windows Update installed (event 19) (Windows + VM only) | WindowsUpdateClient: an update was installed | count per day | 4 | 3 to 6 | above 11 | 4.9 vs 4 healthy (Crash) |
| Other: Device driver loaded (event 1010) (Windows + VM only) | Kernel-PnP information: a device driver was loaded | count per day | 2 | 0 to 9 | above 44 | 10 vs 2.6 healthy (Battery) |
| Other: Device driver service added (event 20003) (Windows + VM only) | UserPnp: a driver service was added | count per day | 0 | 0 (same for most PCs) | any (1 or more; happens on 4% of PC-days) | any in 31% of weeks vs 15% healthy (Disk) |
| Other: User-mode driver started (event 10110) (Windows + VM only) | DriverFrameworks-UserMode: a user-mode driver host process was started | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 0% of weeks vs 0% healthy (Disk - no clear difference) |
| Other: Event 86 (Windows + VM only) | Windows event number 86 (source not checked in this project) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 0% of weeks vs 0% healthy (Driver - no clear difference) |
| Other: Event 18 (Windows + VM only) | Windows event number 18 (source not checked in this project) | count per day | 0 | 0 (same for most PCs) | any (1 or more; 0.0% of PC-days) | any in 0% of weeks vs 0% healthy (Battery - no clear difference) |

### The same table for Mac, only where the Mac normal value differs by more than 20% from all PCs

(When the all-PC median is 0, any non-zero Mac median counts as different; for counts with a zero median the share of PC-days with one or more is compared.)

| Area | Reading | Unit | Normal value (Mac) | Normal range (Mac) | Unusual when (Mac) | All PCs normal | Difference |
|---|---|---|---|---|---|---|---|
| CPU | CPU use | % | 18% | 13% to 24% | above 39% | 10% | 80% (median) |
| CPU | CPU kernel time | % | 7% | 5% to 9% | above 15% | 5% | 40% (median) |
| CPU | CPU events | count per day | 1 | 0 to 5 | above 15 | 0 | all-PC median is 0 |
| CPU | Busiest process (kernel CPU) | % of CPU | 14% | 10% to 25% | above 154% | 8% | 77% (median) |
| CPU | Average busy process (kernel CPU) | % of CPU | 7% | 5% to 12% | above 49% | 5% | 56% (median) |
| CPU | All busy processes (kernel CPU) | % of CPU | 37% | 25% to 58% | above 257% | 24% | 55% (median) |
| Memory | Memory events (daily summary) | count per day | 0 | 0 to 0 | any (1 or more; 0.1% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Memory | Memory events | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Memory | Memory of the hungriest program | memory units (not documented) | 16 | 9 to 23 | above 36 | 8 | 100% (median) |
| Memory | Installed memory (usable) | GB | 36 GB | 24 to 48 GB | below 16 GB | 16 GB | 128% (median) |
| Disk | Disk used | % | 4% | 3% to 6% | above 18% | 38% | 89% (median) |
| Disk | Free disk space | GB | 339 GB | 248 to 566 GB | below 72 GB | 153 GB | 122% (median) |
| Disk | Free disk space (share) | % | 96% | 94% to 97% | below 82% | 62% | 55% (median) |
| Disk | Disk-latency events | count per day | 0 | 0 to 0 | any (1 or more; 0.1% of PC-days) | 0 | 79% (share of PC-days with one or more) |
| Disk | Main disk size | GB | 494 GB | 494 to 995 GB | above 995 GB | 236 GB | 109% (median) |
| Disk | Free disk space (device table) | GB | 338 GB | 246 to 555 GB | below 67 GB | 152 GB | 122% (median) |
| Battery | Battery charge cycles | cycles | 150 cycles | 68 to 282 cycles | above 551 cycles | 69 cycles | 117% (median) |
| Network | Slow-network events (daily summary) | count per day | 22 | 7 to 74 | above 250 | 2.5 | 780% (median) |
| Network | Network-outage events (daily summary) | count per day | 2.5 | 0 to 2.5 | above 7 | 0 | all-PC median is 0 |
| Network | Slow-network events | count per day | 19 | 6 to 73 | above 228 | 2 | 850% (median) |
| Network | Wi-Fi signal events | count per day | 6 | 2 to 11 | above 22 | 0 | all-PC median is 0 |
| Network | Network-outage events | count per day | 1 | 0 to 2 | above 7 | 0 | all-PC median is 0 |
| Network | Network adapters | count | 2 | 2 to 2 | above 3 | 4 | 50% (median) |
| Crashes and errors | Orion events, all kinds | count per day | 48 | 19 to 143 | above 308 | 9.5 | 405% (median) |
| Crashes and errors | System-crash events | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Orion event records, all | count per day | 52 | 26 to 118 | above 266 | 17 | 206% (median) |
| Crashes and errors | Crashes of the worst program | count per day | 6 | 1 to 51 | above 346 | 3 | 100% (median) |
| Crashes and errors | Crashes of the worst program (app table) | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 63% (share of PC-days with one or more) |
| Crashes and errors | Application crashes (app table) | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 63% (share of PC-days with one or more) |
| Boot and logon | Slow-boot events | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Boot and logon | Slow-logon events | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Uptime and reboots | Uptime | days | 7 days | 2 to 17 days | above 45 days | 4 days | 75% (median) |
| Uptime and reboots | Days since last reboot (device table) | days | 9 days | 3 to 19 days | above 49 days | 5 days | 80% (median) |

### The same table for VM, only where the VM normal value differs by more than 20% from all PCs

| Area | Reading | Unit | Normal value (VM) | Normal range (VM) | Unusual when (VM) | All PCs normal | Difference |
|---|---|---|---|---|---|---|---|
| CPU | Processor speed limited (event 37) | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| CPU | Busiest process (kernel CPU) | % of CPU | 4% | 2% to 6% | above 35% | 8% | 54% (median) |
| CPU | Average busy process (kernel CPU) | % of CPU | 2% | 2% to 4% | above 12% | 5% | 51% (median) |
| CPU | All busy processes (kernel CPU) | % of CPU | 12% | 8% to 18% | above 91% | 24% | 50% (median) |
| CPU | GPU load, average (busiest card) | % | 0% | 0% to 1% | above 3% | 0% | 83% (median) |
| CPU | GPU load, peak (busiest card) | % | 2% | 0% to 5% | above 20% | 6% | 76% (median) |
| Memory | Memory events (daily summary) | count per day | 0 | 0 to 0 | above 2.5 | 0 | 44% (share of PC-days with one or more) |
| Memory | Memory events | count per day | 0 | 0 to 0 | above 2 | 0 | 44% (share of PC-days with one or more) |
| Disk | Disk used | % | 49% | 42% to 62% | above 91% | 38% | 29% (median) |
| Disk | Free disk space | GB | 65 GB | 48 to 75 GB | below 12 GB | 153 GB | 58% (median) |
| Disk | Disk-latency events | count per day | 0 | 0 to 0 | any (1 or more; happens on 3% of PC-days) | 0 | 610% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 500 | count per day | 0 | 0 to 0 | any (1 or more; happens on 3% of PC-days) | 0 | 50% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 501 | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 1189% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 502 | count per day | 0 | 0 to 0 | any (1 or more; happens on 3% of PC-days) | 0 | 331% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 503 | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 1067% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 504 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 505 | count per day | 0 | 0 to 0 | any (1 or more; happens on 3% of PC-days) | 0 | 296% (share of PC-days with one or more) |
| Disk | Storage diagnostic error 506 | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 1092% (share of PC-days with one or more) |
| Disk | Storage diagnostic entry 510 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Disk | Disk SMART errors | count | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Disk | Disk bad blocks | % | 0% | 0% to 0% | above 0% | 0% | 100% (share of PC-days with one or more) |
| Disk | Non-compliant disk checks | count per day | 0 | 0 to 0 | any (1 or more; happens on 5% of PC-days) | 0 | 147% (share of PC-days with one or more) |
| Disk | Main disk size | GB | 128 GB | 128 to 128 GB | above 255 GB | 236 GB | 46% (median) |
| Disk | Free disk space (device table) | GB | 65 GB | 48 to 75 GB | below 12 GB | 152 GB | 57% (median) |
| Network | Slow-network events (daily summary) | count per day | 0 | 0 to 2.5 | above 150 | 2.5 | 100% (median) |
| Network | Network-outage events (daily summary) | count per day | 0 | 0 to 0 | any (1 or more; happens on 2% of PC-days) | 0 | 88% (share of PC-days with one or more) |
| Network | Slow-network events | count per day | 0 | 0 to 1 | above 111 | 2 | 100% (median) |
| Network | Wi-Fi signal events | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Network | Network-outage events | count per day | 0 | 0 to 0 | any (1 or more; happens on 2% of PC-days) | 0 | 88% (share of PC-days with one or more) |
| Network | Network adapters | count | 1 | 1 to 2 | above 4 | 4 | 75% (median) |
| Network | Wi-Fi interfaces with DHCP | count | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Orion events, all kinds | count per day | 2.5 | 0 to 5 | above 150 | 9.5 | 74% (median) |
| Crashes and errors | Application-crash events (daily summary) | count per day | 0 | 0 to 0 | above 2.5 | 0 | 73% (share of PC-days with one or more) |
| Crashes and errors | Application crashes | count per day | 0 | 0 to 0 | above 1 | 0 | 73% (share of PC-days with one or more) |
| Crashes and errors | Application-crash events | count per day | 0 | 0 to 0 | above 1 | 0 | 73% (share of PC-days with one or more) |
| Crashes and errors | System-crash events | count per day | 0 | 0 to 0 | any (1 or more; 0.2% of PC-days) | 0 | 58% (share of PC-days with one or more) |
| Crashes and errors | Orion event records, all | count per day | 11 | 11 to 13 | above 130 | 17 | 35% (median) |
| Crashes and errors | Windows log: Error entries | count per day | 0 | 0 to 0 | above 2 | 0 | 56% (share of PC-days with one or more) |
| Crashes and errors | Windows System log: Error entries | count per day | 0 | 0 to 0 | above 1 | 0 | 54% (share of PC-days with one or more) |
| Crashes and errors | Windows Update failed (event 20) | count per day | 0 | 0 to 0 | above 1 | 0 | 54% (share of PC-days with one or more) |
| Crashes and errors | Driver failed to load (event 219) | count per day | 0 | 0 to 0 | above 8 | 0 | 54% (share of PC-days with one or more) |
| Crashes and errors | Hardware error corrected (event 17) | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Sensor error (event 0) | count per day | 0 | 0 to 0 | any (1 or more; happens on 3% of PC-days) | 0 | 75% (share of PC-days with one or more) |
| Crashes and errors | ACPI error (event 13) | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | User-mode driver crashed (event 10111) | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 222% (share of PC-days with one or more) |
| Crashes and errors | Display driver recovered (event 4101) | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Application crashes (crash log) | count per day | 0 | 0 to 0 | above 1 | 0 | 73% (share of PC-days with one or more) |
| Crashes and errors | Crashes of the worst program | count per day | 1 | 1 to 3 | above 24 | 3 | 67% (median) |
| Crashes and errors | Programs that crashed | count per day | 0 | 0 to 0 | above 1 | 0 | 73% (share of PC-days with one or more) |
| Crashes and errors | Crashes of the worst program (app table) | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 49% (share of PC-days with one or more) |
| Crashes and errors | Application crashes (app table) | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 49% (share of PC-days with one or more) |
| Crashes and errors | Driver error 14 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Driver error 22 | count per day | 0 | 0 to 0 | above 1 | 0 | 62% (share of PC-days with one or more) |
| Crashes and errors | Driver error 24 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Crashes and errors | Driver error 28 | count per day | 0 | 0 to 0 | above 2 | 0 | 871% (share of PC-days with one or more) |
| Crashes and errors | Driver error 43 | count per day | 0 | 0 to 0 | any (1 or more; happens on 1% of PC-days) | 0 | 58% (share of PC-days with one or more) |
| Crashes and errors | Driver error, other code | count per day | 0 | 0 to 0 | any (1 or more; happens on 4% of PC-days) | 0 | 180% (share of PC-days with one or more) |
| Boot and logon | Slow-boot events | count per day | 0 | 0 to 0 | above 1 | 0 | 194% (share of PC-days with one or more) |
| Boot and logon | Slow-logon events | count per day | 0 | 0 to 0 | any (1 or more; happens on 2% of PC-days) | 0 | 37% (share of PC-days with one or more) |
| Boot and logon | Boot driver failed (event 7026) | count per day | 0 | 0 to 1 | above 2 | 0 | 218% (share of PC-days with one or more) |
| Uptime and reboots | Uptime | days | 2 days | 1 to 5 days | above 17 days | 4 days | 50% (median) |
| Other | Device driver service added (event 20003) | count per day | 0 | 0 to 0 | above 2 | 0 | 273% (share of PC-days with one or more) |
| Other | User-mode driver started (event 10110) | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 274% (share of PC-days with one or more) |
| Other | Event 86 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |
| Other | Event 18 | count per day | 0 | 0 to 0 | any (1 or more; 0.0% of PC-days) | 0 | 100% (share of PC-days with one or more) |

## Part 1. How each reading is captured

Orion is a BigQuery dataset of 28 views; every readings view has `computer_name`, `load_date` and the collection time `tanium_collected_ts` (so the data comes from Tanium) plus `dataproc_processed_ts` (when the daily job processed it). There is **no data dictionary of Orion in the project**; the descriptions below come from `docs/build_log/DATA_EXPLAINED.md`, `docs/build_log/mac_bigquery_check.md`, `docs/build_log/ISSUE_B2_INPUTS_PLAIN.md`, the pull manifests (`data/incoming/PULL_MANIFEST_D3_orion.csv`), the build code (`src/ew/data/build_store.py`, `configs/data.yaml`) and the values themselves. "Documented" = stated in those project files; **inferred** = my reading of the data, with the evidence named.

| Orion table (local name) | One row is | Collected | Source | How the value is formed | Status |
|---|---|---|---|---|---|
| device_performance_daily_summary -> telemetry: perf_score, cpu_util, cpu_kernel, mem_util | one PC on one day (1.01 rows per PC-day in the raw pull) | once a day (one Tanium collection time per row, about 11:00-12:30 UTC; processed about 13:00 UTC) | Tanium client on the PC; the score is computed by Orion | `performance_overall_score` is a 0-100 integer; `avg_cpu_utilization`, `avg_cpu_kernel_utilization`, `avg_memory_utilization` are whole-number percentages with an `avg_` prefix | table, column names, timestamps and rows per PC-day: documented in the project notes (DATA_EXPLAINED.md); "average over the day" is read from the column prefix; the score being Orion-computed is **inferred**: integers only, range 2-100, never above 100 |
| device_daily_detail -> telemetry: disk_pct, disk_free, uptime (and the device-table readings) | one PC on one day (1.01 rows per PC-day) | once a day, same collection time | Tanium sensors that describe the device; error text such as "TSE-Error: Failed to receive from sensor child process" and "Not Available in Tanium" appear as values | text is stored, e.g. "C: 14%", "C: 815 GB", "14 days" or "Less than 1 day"; the project's parser (`pv()` in `src/ew/data/build_store.py`) takes the first number, and "less than N" becomes N/2 (so under 1 day = 0.5) | text format and parser: documented. That these are **snapshots at collection time**, not daily averages, is **inferred** (one text value per row, no min/max columns). Macs: the disk text lists several volumes ("/: 2%, /System/Volumes/Preboot: 1%, ..."), and the first number is taken, which gives a median of 4% used: **a likely parser problem, to confirm** |
| device_performance_event_daily_summary -> telemetry: event_total, event_netlat, event_appcrash, event_mem, event_netoutage | one PC, one event category, one day | once a day | Orion event detection on top of Tanium data | `event_match_count` per category; the project takes the max per category and day and sums categories for `event_total`; text bands such as "less than 5" are read as their middle (2.5) | counts and the band reading: documented in the pull notes; **inferred**: that a "match" is one detected episode (43% of the daily event totals end in .5, which fits bands read as midpoints) |
| application_crash_daily_log -> telemetry: crash_count; crash: cr_* | one crashing program on one PC on one day | once a day | Tanium (crash log) | `crash_count` per program, max per program and day, then summed over programs (telemetry) or max / number of programs (crash table); placeholder rows (error text instead of a program name) exist | documented (DATA_EXPLAINED.md); only about a third of the rows carry a real program name: **inferred** from the sampled check in that file |
| event_details_daily_log -> events (d3_events) | one detected event of one PC (category, evidence, start, end) in the raw table; **one PC-day** in d3_events | once a day | Orion event detection | count of event rows per category and day (D3 pull, aggregated in BigQuery) | row definition and counts: documented (DATA_EXPLAINED.md, pull manifest "Prompt D3 d3_events"); the exact aggregation SQL is not in the project: **inferred** from the column names and one row per PC-day |
| system_events_daily_log -> system_events (d3_system_events) | one Windows event-log entry in the raw table; **one PC-day** of counts in d3_system_events | once a day | Windows event log (System and Storage logs) read through Tanium; no Mac or Linux rows | count of entries per level and per chosen event number | documented (DATA_EXPLAINED.md: levels, sources, 25 event numbers). The plain meaning of each event number is general Windows knowledge, not checked in the project, except the source and level of the 20 most common (checked in the raw message file) |
| battery_daily_detail -> battery | one battery of one PC on one day, reduced to one PC-day | once a day | Tanium | lowest full-charge-capacity / design-capacity ratio over the PC's batteries (%) and the highest cycle count; 99999 / -99999 are "no reading" markers | documented in the frame notes (ISSUE_B2_INPUTS_PLAIN.md); values above 100 (12% of Mac days) are real readings of new batteries or rounding: **inferred** |
| hygiene_checks_daily_summary -> hygiene | one disk health check of one PC on one day, reduced to one PC-day | once a day | Tanium (disk health / SMART checks); Windows and VM only | largest error count, largest SMART error count, largest bad-block share, and number of non-compliant checks | documented (frame notes); bad-block unit % : **inferred** (0 to 1.35) |
| wireless_network_daily_detail -> wifi | one Wi-Fi network record of one PC on one day | once a day, only PCs using Wi-Fi (about 2-3% of eligible PCs) | Tanium | records, networks seen, strongest / weakest / average signal | counts: documented. **Signal: whole numbers 1 to 5, probably a bars rating, not dBm; inferred from the value range** |
| network_adapter_daily_detail -> netadapter (d3_netadapter) | one network adapter of one PC on one day; one PC-day in d3_netadapter | once a day | Tanium | count of adapters, split by maker | documented in the pull manifest; maker split is a count of rows |
| dhcp_interface_daily_detail -> dhcp | one network interface of one PC on one day | once a day | Tanium; Windows and VM only | number of interfaces with a DHCP record, how many Wi-Fi, how many wired | documented (frame notes) |
| top_process_metric_daily_detail -> topproc | one busy process of one PC on one day (about 5 per PC-day) | once a day | Tanium | the day's busiest processes; the metric is CPU kernel time in % of the CPU according to the project notes; values are clipped at the training 99.9th percentile as in the model (raw values up to 1e227 exist) | metric meaning: documented in ISSUE_B2_INPUTS_PLAIN.md, raw unit **not confirmed**; the raw data contains impossible values |
| application_performance_daily_summary -> appperf (d3_app_perf) | one program on one PC on one day; one PC-day in d3_app_perf | once a day | Tanium | highest and mean value over the PC's programs for crash count, CPU and memory | CPU 0-100 (%): **inferred** from the range; **memory unit not documented** (whole numbers 0-326) |
| device_driver_errors_daily_detail -> drverr | one driver record of one PC on one day | once a day | Tanium (Device Manager); Windows and VM only | number of records, records with an error code above 0, and counts of the codes 10, 14, 22, 24, 28, 43 and other | documented (frame notes); the meaning of each code is general Windows knowledge |
| gpu_utilization_daily_detail -> gpu (d3_gpu_disk) | one graphics card on one PC for one reporting period | once a day (several periods possible) | Tanium; Windows and VM only | average / minimum / peak utilisation per card, reduced to highest and mean over cards | % : **inferred**, but values reach 8,816 so some are impossible |
| device_performance_category_daily_detail -> perf_category (d3_perf_category) | one PC on one day: a 0-100 score, a status code and a weight for each of 11 categories | once a day | computed by Orion | `*_score` (0-100, 19 distinct values, so steps), `*_status` (0 to 3), `*_weight` (always 10 for CPU) | table and column names: documented. Meaning of the status code and the weight: **inferred / not documented**. **Windows and VM rows stop after W18 (early May); in W22-W37 only Macs have category scores** |
| device_daily_detail (numeric columns) -> device_extra | one PC on one day (snapshot) | once a day | Tanium | primary disk size and free space (GB), usable RAM (GB), days since last reboot / last online | sizes in GB: documented in the column names; snapshot: **inferred** |

### Kind of value and unit

| Reading | Kind of value | Unit |
|---|---|---|
| Orion performance score (perf_score) | score computed by Orion, one per PC-day | 0-100, higher is better |
| CPU use, CPU kernel time, memory use | daily average | % |
| Disk used, free disk space, uptime | snapshot at the time of the daily collection | %, GB, days |
| Orion events (daily summary), slow-network events etc. | daily count of matches, max per category (bands read as midpoints) | count per day |
| Events (d3_events), Windows log entries, driver errors, crash-log counts | daily total (count of rows) | count per day |
| Application crashes (telemetry) | daily total over all programs | count per day |
| Battery health, bad blocks | snapshot, worst value over the day's batteries / checks | % |
| Battery cycles | snapshot, highest over the day's batteries | cycles |
| Wi-Fi signal | snapshot values of the day's records: strongest, weakest, mean | level 1-5 (inferred) |
| Top-process readings | the day's busiest processes | % of CPU (kernel time), clipped |
| Application CPU / memory | highest and mean over programs | % ; memory unit not documented |
| GPU load | per card, highest and mean over cards | % (inferred; contains impossible values) |
| Orion category scores | score computed by Orion, one per PC-day and category | 0-100 |

## Part 2. What is normal: the baseline per PC-day

Numbers for ALL PCs are below; the same figures per PC type (Windows, Mac, VM) for every reading, with fill, minimum / maximum, 1st to 99th percentiles, zero share, share of PC-days with one or more, median on those days, day-to-day change and range checks, are in `reports/orion_baseline_v1/part2_baseline_by_type.csv`. Coverage of each table against the telemetry PC-days is in `table_coverage.csv`.

### 2a. Levels and scores

| Reading | Unit | Filled | 10th | 25th | Median | 75th | 90th | 99th | Zeros | Typical day-to-day change (median |change|) |
|---|---|---|---|---|---|---|---|---|---|---|
| CPU use | % | 96% | 3% | 5% | 10% | 19% | 29% | 60% | 0% | 1% |
| CPU kernel time | % | 96% | 2% | 3% | 5% | 10% | 15% | 29% | 2% | 0% |
| Busiest process (kernel CPU) | % of CPU | 100% | 2% | 3% | 8% | 18% | 37% | 154% | 0% | 0% |
| Average busy process (kernel CPU) | % of CPU | 100% | 2% | 2% | 5% | 10% | 18% | 49% | 0% | 0% |
| All busy processes (kernel CPU) | % of CPU | 100% | 8% | 12% | 24% | 52% | 90% | 257% | 0% | 1% |
| CPU of the hungriest program | % of CPU | 94% | 0% | 1% | 1% | 2% | 4% | 12% | 18% | 0% |
| GPU load, average (busiest card) | % | 91% | 0% | 0% | 0% | 2% | 6% | 25% | 16% | 0% |
| GPU load, peak (busiest card) | % | 91% | 0% | 1% | 6% | 14% | 27% | 100% | 9% | 2% |
| Memory use | % | 96% | 45% | 51% | 61% | 74% | 81% | 90% | 0% | 1% |
| Memory of the hungriest program | memory units (not documented) | 95% | 3 | 4 | 8 | 14 | 20 | 36 | 0% | 1 |
| Installed memory (usable) | GB | 100% | 15 GB | 16 GB | 16 GB | 31 GB | 32 GB | 48 GB | 0% | 0 GB |
| Disk used | % | 100% | 10% | 27% | 38% | 57% | 79% | 99% | 0% | 0% |
| Free disk space | GB | 100% | 42 GB | 91 GB | 153 GB | 314 GB | 397 GB | 843 GB | 0% | 1 GB |
| Free disk space (share) | % | 100% | 21% | 43% | 62% | 73% | 90% | 98% | 0% | 0% |
| Disk bad blocks | % | 91% | 0% | 0% | 0% | 0% | 0% | 1% | 85% | 0% |
| Main disk size | GB | 100% | 235 GB | 236 GB | 236 GB | 474 GB | 494 GB | 995 GB | 0% | 0 GB |
| Free disk space (device table) | GB | 100% | 41 GB | 90 GB | 152 GB | 313 GB | 395 GB | 841 GB | 0% | 1 GB |
| Free disk space (share of main disk) | % | 100% | 19% | 41% | 59% | 69% | 77% | 88% | 0% | 0% |
| Battery health | % | 40% | 62% | 74% | 86% | 98% | 100% | 103% | 0% | 0% |
| Battery charge cycles | cycles | 40% | 0 cycles | 7 cycles | 69 cycles | 202 cycles | 397 cycles | 963 cycles | 18% | 0 cycles |
| Wi-Fi signal, strongest | signal level 1-5 (inferred) | 100% | 3 | 4 | 4 | 4 | 5 | 5 | 0% | 0 |
| Wi-Fi signal, weakest | signal level 1-5 (inferred) | 100% | 3 | 4 | 4 | 4 | 5 | 5 | 0% | 0 |
| Wi-Fi signal, average | signal level 1-5 (inferred) | 100% | 3 | 4 | 4 | 4 | 5 | 5 | 0% | 0 |
| Orion performance score | score 0-100 | 96% | 74 | 83 | 90 | 98 | 100 | 100 | 0% | 2 |
| Orion boot time score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion CPU score | score 0-100 | 97% | 8 | 14 | 33 | 100 | 100 | 100 | 0% | 2 |
| Orion application crash score | score 0-100 | 97% | 2 | 50 | 100 | 100 | 100 | 100 | 3% | 0 |
| Orion disk capacity score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion disk latency score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion logon time score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion memory score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion network outage score | score 0-100 | 97% | 17 | 33 | 50 | 100 | 100 | 100 | 0% | 5 |
| Orion Wi-Fi signal score | score 0-100 | 97% | 6 | 8 | 14 | 33 | 100 | 100 | 0% | 3 |
| Orion system crash score | score 0-100 | 97% | 100 | 100 | 100 | 100 | 100 | 100 | 0% | 0 |
| Orion process network latency score | score 0-100 | 97% | 1 | 1 | 5 | 13 | 33 | 100 | 7% | 1 |
| Uptime | days | 100% | 0.50 days | 1 days | 4 days | 9 days | 17 days | 48 days | 0% | 1 days |
| Days since last reboot (device table) | days | 78% | 1 days | 2 days | 5 days | 11 days | 21 days | 54 days | 7% | 1 days |

### 2b. Counts per day

| Reading | Filled | PC-days with 1 or more | Median on those days | Median (all days) | 90th | 99th | Typical day-to-day change |
|---|---|---|---|---|---|---|---|
| CPU events | 100% | 10.8% | 2 | 0 | 1 | 12 | 0 |
| Processor speed limited (event 37) | 100% | 11.7% | 8 | 0 | 1 | 12 | 0 |
| Memory events (daily summary) | 100% | 14.7% | 7 | 0 | 2.5 | 74 | 0 |
| Memory events | 100% | 14.8% | 6 | 0 | 3 | 92 | 0 |
| Disk-capacity events | 100% | 4.3% | 4 | 0 | 0 | 13 | 0 |
| Disk-latency events | 100% | 0.5% | 3 | 0 | 0 | 0 | 0 |
| Windows Storage log: Error entries | 100% | 4.3% | 166 | 0 | 0 | 9,373 | 0 |
| Storage diagnostic error 507 | 100% | 3.8% | 1,216 | 0 | 0 | 9,371 | 0 |
| Storage diagnostic error 500 | 100% | 1.8% | 32 | 0 | 0 | 30 | 0 |
| Storage diagnostic error 501 | 100% | 0.0% | 3 | 0 | 0 | 0 | 0 |
| Storage diagnostic error 502 | 100% | 0.6% | 4 | 0 | 0 | 0 | 0 |
| Storage diagnostic error 503 | 100% | 0.0% | 7 | 0 | 0 | 0 | 0 |
| Storage diagnostic error 504 | 100% | 0.0% | 1 | 0 | 0 | 0 | 0 |
| Storage diagnostic error 505 | 100% | 0.7% | 4 | 0 | 0 | 0 | 0 |
| Storage diagnostic error 506 | 100% | 0.0% | 7 | 0 | 0 | 0 | 0 |
| Storage diagnostic entry 510 | 100% | 0.0% | 1 | 0 | 0 | 0 | 0 |
| Disk errors | 91% | 80.8% | 2 | 2 | 2 | 46 | 0 |
| Disk SMART errors | 91% | 0.2% | 14 | 0 | 0 | 0 | 0 |
| Non-compliant disk checks | 100% | 1.9% | 1 | 0 | 0 | 1 | 0 |
| Slow-network events (daily summary) | 100% | 64.9% | 7 | 2.5 | 150 | 500 | 0 |
| Network-outage events (daily summary) | 100% | 19.7% | 2.5 | 0 | 2.5 | 12 | 0 |
| Slow-network events | 100% | 62.7% | 9 | 2 | 108 | 553 | 1 |
| Wi-Fi signal events | 100% | 14.7% | 5 | 0 | 3 | 20 | 0 |
| Network-outage events | 100% | 19.6% | 2 | 0 | 2 | 10 | 0 |
| Wi-Fi records | 100% | 100.0% | 1 | 1 | 1 | 1 | 0 |
| Wi-Fi networks seen | 100% | 100.0% | 1 | 1 | 1 | 1 | 0 |
| Network adapters | 100% | 100.0% | 4 | 4 | 7 | 8 | 0 |
| Network interfaces with DHCP | 100% | 100.0% | 1 | 1 | 1 | 2 | 0 |
| Wi-Fi interfaces with DHCP | 100% | 39.3% | 1 | 0 | 1 | 2 | 0 |
| Wired interfaces with DHCP | 100% | 61.6% | 1 | 1 | 1 | 1 | 0 |
| Orion events, all kinds | 100% | 79.3% | 22 | 9.5 | 250 | 502 | 2.5 |
| Application-crash events (daily summary) | 100% | 30.4% | 2.5 | 0 | 40 | 250 | 0 |
| Application crashes | 100% | 30.5% | 4 | 0 | 48 | 242 | 0 |
| Application-crash events | 100% | 30.4% | 4 | 0 | 48 | 242 | 0 |
| System-crash events | 100% | 0.4% | 1 | 0 | 0 | 0 | 0 |
| Orion event records, all | 100% | 100.0% | 17 | 17 | 250 | 591 | 2 |
| Windows log: Critical entries | 100% | 4.9% | 1 | 0 | 0 | 1 | 0 |
| Windows log: Error entries | 100% | 33.7% | 1 | 0 | 11 | 9,374 | 0 |
| Windows log: Warning entries | 100% | 26.6% | 6 | 0 | 8 | 26 | 0 |
| Windows System log: Error entries | 100% | 23.8% | 2 | 0 | 2 | 23 | 0 |
| Windows Update failed (event 20) | 100% | 23.6% | 2 | 0 | 2 | 23 | 0 |
| Driver failed to load (event 219) | 100% | 15.7% | 4 | 0 | 3 | 16 | 0 |
| Hardware error corrected (event 17) | 100% | 2.0% | 3 | 0 | 0 | 3 | 0 |
| Sensor error (event 0) | 100% | 10.2% | 1 | 0 | 1 | 1 | 0 |
| ACPI error (event 13) | 100% | 0.2% | 1 | 0 | 0 | 0 | 0 |
| User-mode driver crashed (event 10111) | 100% | 0.2% | 1 | 0 | 0 | 0 | 0 |
| Display driver recovered (event 4101) | 100% | 0.1% | 1 | 0 | 0 | 0 | 0 |
| Application crashes (crash log) | 100% | 30.5% | 4 | 0 | 48 | 243 | 0 |
| Crashes of the worst program | 31% | 100.0% | 3 | 3 | 240 | 376 | 0 |
| Programs that crashed | 100% | 30.5% | 1 | 0 | 1 | 3 | 0 |
| Crashes of the worst program (app table) | 95% | 2.0% | 1 | 0 | 0 | 1 | 0 |
| Application crashes (app table) | 95% | 2.0% | 1 | 0 | 0 | 1 | 0 |
| Drivers with an error | 100% | 39.6% | 1 | 0 | 2 | 3 | 0 |
| Driver error 10 | 100% | 16.1% | 1 | 0 | 1 | 1 | 0 |
| Driver error 14 | 100% | 1.2% | 1 | 0 | 0 | 1 | 0 |
| Driver error 22 | 100% | 25.3% | 1 | 0 | 1 | 1 | 0 |
| Driver error 24 | 100% | 5.0% | 2 | 0 | 0 | 2 | 0 |
| Driver error 28 | 100% | 2.0% | 1 | 0 | 0 | 1 | 0 |
| Driver error 43 | 100% | 2.2% | 1 | 0 | 0 | 1 | 0 |
| Driver error, other code | 100% | 1.4% | 1 | 0 | 0 | 1 | 0 |
| Slow-boot events | 100% | 5.3% | 1 | 0 | 0 | 1 | 0 |
| Slow-logon events | 100% | 1.5% | 1 | 0 | 0 | 1 | 0 |
| Boot driver failed (event 7026) | 100% | 11.5% | 1 | 0 | 1 | 3 | 0 |
| Unexpected restart (event 41) | 100% | 4.7% | 1 | 0 | 0 | 1 | 0 |
| Windows Update installed (event 19) | 100% | 95.3% | 4 | 4 | 8 | 23 | 1 |
| Device driver loaded (event 1010) | 100% | 62.2% | 6 | 2 | 26 | 140 | 1 |
| Device driver service added (event 20003) | 100% | 3.7% | 2 | 0 | 0 | 4 | 0 |
| User-mode driver started (event 10110) | 100% | 0.0% | 1 | 0 | 0 | 0 | 0 |
| Event 86 | 100% | 0.0% | 1 | 0 | 0 | 0 | 0 |
| Event 18 | 100% | 0.0% | 1 | 0 | 0 | 0 | 0 |

## Part 3. Healthy PCs against the week before a ticket

Case counts (PC-weeks) per issue are in the first line of each block. In plain words the ratio reads, for example, "free disk 11% before a Disk ticket vs 58% on healthy PCs". Many of the strongest readings for the non-disk issues (event 1010 "device driver loaded", Wi-Fi interface count, installed RAM) describe the kind of PC (laptop on Wi-Fi, docks, larger memory), not a fault: use them as "who files tickets", not as warning signs. Every reading's strength for every issue is in `part3_all_readings_by_issue.csv`.

**Slow / unresponsive**: 2,673 PC-weeks with a ticket (Windows 2,209, Mac 334, VM 130) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 8.4 | 2.7 | x3.11 | Device driver loaded (event 1010): 8.4 per day in the week before a Slow ticket vs 2.7 per day on healthy PCs |
| 2 | Driver failed to load (event 219) | 1 | 0 | healthy median 0 | Driver failed to load (event 219): 1 per day in the week before a Slow ticket vs 0 per day on healthy PCs |
| 3 | GPU load, average (busiest card) | 2% | 1% | x3.05 | GPU load, average (busiest card): 2% in the week before a Slow ticket vs 1% on healthy PCs (77% of the cases have this reading) |
| 4 | GPU load, peak (busiest card) | 14% | 8% | x1.77 | GPU load, peak (busiest card): 14% in the week before a Slow ticket vs 8% on healthy PCs (77% of the cases have this reading) |
| 5 | Main disk size | 474 GB | 236 GB | x2.01 | Main disk size: 474 GB in the week before a Slow ticket vs 236 GB on healthy PCs |
| 6 | Uptime | 2.9 days | 4.7 days | x0.62 | Uptime: 2.9 days in the week before a Slow ticket vs 4.7 days on healthy PCs |
| 7 | Windows log: Warning entries | 1 | 0.14 | x7.00 | Windows log: Warning entries: 1 per day in the week before a Slow ticket vs 0.14 per day on healthy PCs |
| 8 | Installed memory (usable) | 31 GB | 16 GB | x1.99 | Installed memory (usable): 31 GB in the week before a Slow ticket vs 16 GB on healthy PCs |
| 9 | Average busy process (kernel CPU) | 9% | 5% | x1.65 | Average busy process (kernel CPU): 9% in the week before a Slow ticket vs 5% on healthy PCs |
| 10 | Free disk space | 295 GB | 154 GB | x1.92 | Free disk space: 295 GB in the week before a Slow ticket vs 154 GB on healthy PCs |

**Driver reinstall**: 1,035 PC-weeks with a ticket (Windows 1,025, Mac 5, VM 5) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 10 | 2.6 | x4.00 | Device driver loaded (event 1010): 10 per day in the week before a Driver ticket vs 2.6 per day on healthy PCs |
| 2 | Installed memory (usable) | 31 GB | 16 GB | x2.00 | Installed memory (usable): 31 GB in the week before a Driver ticket vs 16 GB on healthy PCs |
| 3 | Main disk size | 474 GB | 236 GB | x2.01 | Main disk size: 474 GB in the week before a Driver ticket vs 236 GB on healthy PCs |
| 4 | Driver failed to load (event 219) | 1 | 0 | healthy median 0 | Driver failed to load (event 219): 1 per day in the week before a Driver ticket vs 0 per day on healthy PCs |
| 5 | Free disk space (device table) | 305 GB | 148 GB | x2.06 | Free disk space (device table): 305 GB in the week before a Driver ticket vs 148 GB on healthy PCs |
| 6 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Driver ticket vs 0 on healthy PCs |
| 7 | Slow-network events (daily summary) | 7.9 | 2.5 | x3.14 | Slow-network events (daily summary): 7.9 per day in the week before a Driver ticket vs 2.5 per day on healthy PCs |
| 8 | Network-outage events (daily summary) | 0.62 | 0 | healthy median 0 | Network-outage events (daily summary): 0.62 per day in the week before a Driver ticket vs 0 per day on healthy PCs |
| 9 | Memory use | 53% | 61% | x0.88 | Memory use: 53% in the week before a Driver ticket vs 61% on healthy PCs |
| 10 | Driver error 22 | 0.57 | 0 | healthy median 0 | Driver error 22: 0.57 per day in the week before a Driver ticket vs 0 per day on healthy PCs |

**Component failure**: 1,018 PC-weeks with a ticket (Windows 713, Mac 303, VM 2) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 12 | 2.6 | x4.47 | Device driver loaded (event 1010): 12 per day in the week before a Component failure ticket vs 2.6 per day on healthy PCs (70% of the cases have this reading) |
| 2 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Component failure ticket vs 0 on healthy PCs (70% of the cases have this reading) |
| 3 | GPU load, average (busiest card) | 3% | 1% | x4.77 | GPU load, average (busiest card): 3% in the week before a Component failure ticket vs 1% on healthy PCs (59% of the cases have this reading) |
| 4 | Wired interfaces with DHCP | 0 | 1 | x0.00 | Wired interfaces with DHCP: 0 in the week before a Component failure ticket vs 1 on healthy PCs (70% of the cases have this reading) |
| 5 | Driver failed to load (event 219) | 1 | 0 | healthy median 0 | Driver failed to load (event 219): 1 per day in the week before a Component failure ticket vs 0 per day on healthy PCs (70% of the cases have this reading) |
| 6 | Driver error 22 | 0.57 | 0 | healthy median 0 | Driver error 22: 0.57 per day in the week before a Component failure ticket vs 0 per day on healthy PCs (70% of the cases have this reading) |
| 7 | All busy processes (kernel CPU) | 57% | 33% | x1.73 | All busy processes (kernel CPU): 57% in the week before a Component failure ticket vs 33% on healthy PCs |
| 8 | Slow-network events | 20 | 6 | x3.36 | Slow-network events: 20 per day in the week before a Component failure ticket vs 6 per day on healthy PCs |
| 9 | GPU load, peak (busiest card) | 15% | 8% | x1.78 | GPU load, peak (busiest card): 15% in the week before a Component failure ticket vs 8% on healthy PCs (59% of the cases have this reading) |
| 10 | Drivers with an error | 1 | 0 | healthy median 0 | Drivers with an error: 1 per day in the week before a Component failure ticket vs 0 per day on healthy PCs (70% of the cases have this reading) |

**Windows OS issue**: 735 PC-weeks with a ticket (Windows 708, Mac 25, VM 2) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Crashes of the worst program | 1.7 | 4.6 | x0.36 | Crashes of the worst program: 1.7 per day in the week before a Windows OS ticket vs 4.6 per day on healthy PCs (30% of the cases have this reading) |
| 2 | Driver failed to load (event 219) | 0.57 | 0 | healthy median 0 | Driver failed to load (event 219): 0.57 per day in the week before a Windows OS ticket vs 0 per day on healthy PCs |
| 3 | Device driver loaded (event 1010) | 5.9 | 2.6 | x2.28 | Device driver loaded (event 1010): 5.9 per day in the week before a Windows OS ticket vs 2.6 per day on healthy PCs |
| 4 | Uptime | 3 days | 4.7 days | x0.64 | Uptime: 3 days in the week before a Windows OS ticket vs 4.7 days on healthy PCs |
| 5 | Windows log: Warning entries | 0.86 | 0.14 | x6.00 | Windows log: Warning entries: 0.86 per day in the week before a Windows OS ticket vs 0.14 per day on healthy PCs |
| 6 | Windows System log: Error entries | 0.29 | 0.14 | x2.00 | Windows System log: Error entries: 0.29 per day in the week before a Windows OS ticket vs 0.14 per day on healthy PCs |
| 7 | Memory use | 55% | 61% | x0.90 | Memory use: 55% in the week before a Windows OS ticket vs 61% on healthy PCs |
| 8 | Disk errors | 2 | 2 | x1.00 | Disk errors: 2 in the week before a Windows OS ticket vs 2 on healthy PCs |
| 9 | Average busy process (kernel CPU) | 9% | 5% | x1.78 | Average busy process (kernel CPU): 9% in the week before a Windows OS ticket vs 5% on healthy PCs |
| 10 | GPU load, peak (busiest card) | 13% | 8% | x1.58 | GPU load, peak (busiest card): 13% in the week before a Windows OS ticket vs 8% on healthy PCs |

**Crash / blue screen / restart**: 486 PC-weeks with a ticket (Windows 380, Mac 78, VM 28) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 14 | 2.7 | x5.05 | Device driver loaded (event 1010): 14 per day in the week before a Crash ticket vs 2.7 per day on healthy PCs |
| 2 | GPU load, average (busiest card) | 4% | 1% | x5.65 | GPU load, average (busiest card): 4% in the week before a Crash ticket vs 1% on healthy PCs (66% of the cases have this reading) |
| 3 | GPU load, peak (busiest card) | 17% | 8% | x2.09 | GPU load, peak (busiest card): 17% in the week before a Crash ticket vs 8% on healthy PCs (66% of the cases have this reading) |
| 4 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Crash ticket vs 0 on healthy PCs |
| 5 | Driver failed to load (event 219) | 0.86 | 0 | healthy median 0 | Driver failed to load (event 219): 0.86 per day in the week before a Crash ticket vs 0 per day on healthy PCs |
| 6 | Average busy process (kernel CPU) | 11% | 6% | x1.92 | Average busy process (kernel CPU): 11% in the week before a Crash ticket vs 6% on healthy PCs |
| 7 | Installed memory (usable) | 31 GB | 16 GB | x1.99 | Installed memory (usable): 31 GB in the week before a Crash ticket vs 16 GB on healthy PCs |
| 8 | Driver error 22 | 0.43 | 0 | healthy median 0 | Driver error 22: 0.43 per day in the week before a Crash ticket vs 0 per day on healthy PCs |
| 9 | Crashes of the worst program | 1.8 | 5.4 | x0.32 | Crashes of the worst program: 1.8 per day in the week before a Crash ticket vs 5.4 per day on healthy PCs (32% of the cases have this reading) |
| 10 | CPU kernel time | 9% | 5% | x1.62 | CPU kernel time: 9% in the week before a Crash ticket vs 5% on healthy PCs |

**Disk space / storage**: 514 PC-weeks with a ticket (Windows 371, Mac 37, VM 106) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Free disk space (share of main disk) | 11% | 57% | x0.19 | Free disk space (share of main disk): 11% in the week before a Disk ticket vs 57% on healthy PCs |
| 2 | Disk used | 89% | 42% | x2.12 | Disk used: 89% in the week before a Disk ticket vs 42% on healthy PCs |
| 3 | Free disk space (device table) | 22 GB | 136 GB | x0.16 | Free disk space (device table): 22 GB in the week before a Disk ticket vs 136 GB on healthy PCs |
| 4 | Orion performance score | 80 | 92 | x0.87 | Orion performance score: 80 in the week before a Disk ticket vs 92 on healthy PCs |
| 5 | Disk-capacity events | 0.43 | 0 | healthy median 0 | Disk-capacity events: 0.43 per day in the week before a Disk ticket vs 0 per day on healthy PCs |
| 6 | Device driver loaded (event 1010) | 11 | 3.1 | x3.64 | Device driver loaded (event 1010): 11 per day in the week before a Disk ticket vs 3.1 per day on healthy PCs |
| 7 | GPU load, peak (busiest card) | 15% | 8% | x1.85 | GPU load, peak (busiest card): 15% in the week before a Disk ticket vs 8% on healthy PCs (74% of the cases have this reading) |
| 8 | Busiest process (kernel CPU) | 18% | 7% | x2.48 | Busiest process (kernel CPU): 18% in the week before a Disk ticket vs 7% on healthy PCs |
| 9 | Network adapters | 5 | 4 | x1.25 | Network adapters: 5 in the week before a Disk ticket vs 4 on healthy PCs |
| 10 | Memory of the hungriest program | 14 | 8.9 | x1.60 | Memory of the hungriest program: 14 in the week before a Disk ticket vs 8.9 on healthy PCs |

**Freezing / hanging**: 533 PC-weeks with a ticket (Windows 400, Mac 120, VM 13) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | GPU load, peak (busiest card) | 12% | 8% | x1.50 | GPU load, peak (busiest card): 12% in the week before a Freezing ticket vs 8% on healthy PCs (74% of the cases have this reading) |
| 2 | Disk errors | 2 | 2 | x1.00 | Disk errors: 2 in the week before a Freezing ticket vs 2 on healthy PCs (77% of the cases have this reading) |
| 3 | Days since last reboot (device table) | 4.2 days | 5.7 days | x0.74 | Days since last reboot (device table): 4.2 days in the week before a Freezing ticket vs 5.7 days on healthy PCs |
| 4 | Uptime | 3.7 days | 5 days | x0.74 | Uptime: 3.7 days in the week before a Freezing ticket vs 5 days on healthy PCs |
| 5 | Windows Update failed (event 20) | 0.14 | 0 | healthy median 0 | Windows Update failed (event 20): 0.14 per day in the week before a Freezing ticket vs 0 per day on healthy PCs (77% of the cases have this reading) |
| 6 | Wired interfaces with DHCP | 1 | 1 | x1.00 | Wired interfaces with DHCP: 1 in the week before a Freezing ticket vs 1 on healthy PCs (77% of the cases have this reading) |
| 7 | Slow-network events (daily summary) | 2.5 | 4.8 | x0.52 | Slow-network events (daily summary): 2.5 per day in the week before a Freezing ticket vs 4.8 per day on healthy PCs |
| 8 | Device driver loaded (event 1010) | 3.4 | 2.6 | x1.33 | Device driver loaded (event 1010): 3.4 per day in the week before a Freezing ticket vs 2.6 per day on healthy PCs (77% of the cases have this reading) |
| 9 | Orion event records, all | 17 | 25 | x0.67 | Orion event records, all: 17 per day in the week before a Freezing ticket vs 25 per day on healthy PCs |
| 10 | GPU load, average (busiest card) | 1% | 1% | x1.25 | GPU load, average (busiest card): 1% in the week before a Freezing ticket vs 1% on healthy PCs (74% of the cases have this reading) |

**Wi-Fi**: 645 PC-weeks with a ticket (Windows 557, Mac 77, VM 11) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Wi-Fi ticket vs 0 on healthy PCs |
| 2 | Drivers with an error | 1.3 | 0.14 | x9.00 | Drivers with an error: 1.3 per day in the week before a Wi-Fi ticket vs 0.14 per day on healthy PCs |
| 3 | Driver error 22 | 0.71 | 0 | healthy median 0 | Driver error 22: 0.71 per day in the week before a Wi-Fi ticket vs 0 per day on healthy PCs |
| 4 | Wired interfaces with DHCP | 0 | 1 | x0.00 | Wired interfaces with DHCP: 0 in the week before a Wi-Fi ticket vs 1 on healthy PCs |
| 5 | CPU kernel time | 10% | 5% | x2.03 | CPU kernel time: 10% in the week before a Wi-Fi ticket vs 5% on healthy PCs |
| 6 | Network-outage events (daily summary) | 1.4 | 0 | healthy median 0 | Network-outage events (daily summary): 1.4 per day in the week before a Wi-Fi ticket vs 0 per day on healthy PCs |
| 7 | Average busy process (kernel CPU) | 11% | 5% | x2.11 | Average busy process (kernel CPU): 11% in the week before a Wi-Fi ticket vs 5% on healthy PCs |
| 8 | Driver error 10 | 0.62 | 0 | healthy median 0 | Driver error 10: 0.62 per day in the week before a Wi-Fi ticket vs 0 per day on healthy PCs |
| 9 | Device driver loaded (event 1010) | 11 | 2.7 | x4.05 | Device driver loaded (event 1010): 11 per day in the week before a Wi-Fi ticket vs 2.7 per day on healthy PCs |
| 10 | Driver failed to load (event 219) | 1.1 | 0 | healthy median 0 | Driver failed to load (event 219): 1.1 per day in the week before a Wi-Fi ticket vs 0 per day on healthy PCs |

**Boot / power**: 399 PC-weeks with a ticket (Windows 267, Mac 128, VM 4) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 11 | 2.6 | x4.44 | Device driver loaded (event 1010): 11 per day in the week before a Boot ticket vs 2.6 per day on healthy PCs (67% of the cases have this reading) |
| 2 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Boot ticket vs 0 on healthy PCs (67% of the cases have this reading) |
| 3 | Orion process network latency score | 2 | 7 | x0.24 | Orion process network latency score: 2 in the week before a Boot ticket vs 7 on healthy PCs (32% of the cases have this reading) |
| 4 | Crashes of the worst program | 1.5 | 7.2 | x0.21 | Crashes of the worst program: 1.5 per day in the week before a Boot ticket vs 7.2 per day on healthy PCs (30% of the cases have this reading) |
| 5 | GPU load, average (busiest card) | 3% | 1% | x4.00 | GPU load, average (busiest card): 3% in the week before a Boot ticket vs 1% on healthy PCs (57% of the cases have this reading) |
| 6 | Driver error 22 | 0.57 | 0 | healthy median 0 | Driver error 22: 0.57 per day in the week before a Boot ticket vs 0 per day on healthy PCs (67% of the cases have this reading) |
| 7 | Installed memory (usable) | 31 GB | 16 GB | x1.97 | Installed memory (usable): 31 GB in the week before a Boot ticket vs 16 GB on healthy PCs |
| 8 | Wired interfaces with DHCP | 0 | 1 | x0.00 | Wired interfaces with DHCP: 0 in the week before a Boot ticket vs 1 on healthy PCs (67% of the cases have this reading) |
| 9 | Driver failed to load (event 219) | 0.86 | 0 | healthy median 0 | Driver failed to load (event 219): 0.86 per day in the week before a Boot ticket vs 0 per day on healthy PCs (67% of the cases have this reading) |
| 10 | Average busy process (kernel CPU) | 10% | 7% | x1.53 | Average busy process (kernel CPU): 10% in the week before a Boot ticket vs 7% on healthy PCs |

**Battery / charger**: 281 PC-weeks with a ticket (Windows 162, Mac 119, VM 0) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Battery ticket vs 0 on healthy PCs (57% of the cases have this reading) |
| 2 | GPU load, average (busiest card) | 4% | 1% | x6.60 | GPU load, average (busiest card): 4% in the week before a Battery ticket vs 1% on healthy PCs (51% of the cases have this reading) |
| 3 | Wired interfaces with DHCP | 0 | 1 | x0.00 | Wired interfaces with DHCP: 0 in the week before a Battery ticket vs 1 on healthy PCs (57% of the cases have this reading) |
| 4 | Orion process network latency score | 1 | 7 | x0.16 | Orion process network latency score: 1 in the week before a Battery ticket vs 7 on healthy PCs (42% of the cases have this reading) |
| 5 | Device driver loaded (event 1010) | 10 | 2.6 | x4.00 | Device driver loaded (event 1010): 10 per day in the week before a Battery ticket vs 2.6 per day on healthy PCs (58% of the cases have this reading) |
| 6 | Driver failed to load (event 219) | 1.4 | 0 | healthy median 0 | Driver failed to load (event 219): 1.4 per day in the week before a Battery ticket vs 0 per day on healthy PCs (58% of the cases have this reading) |
| 7 | All busy processes (kernel CPU) | 61% | 35% | x1.72 | All busy processes (kernel CPU): 61% in the week before a Battery ticket vs 35% on healthy PCs |
| 8 | CPU kernel time | 10% | 6% | x1.52 | CPU kernel time: 10% in the week before a Battery ticket vs 6% on healthy PCs |
| 9 | Crashes of the worst program | 1.3 | 7 | x0.19 | Crashes of the worst program: 1.3 per day in the week before a Battery ticket vs 7 per day on healthy PCs (30% of the cases have this reading) |
| 10 | Orion event records, all | 115 | 36 | x3.23 | Orion event records, all: 115 per day in the week before a Battery ticket vs 36 per day on healthy PCs |

**Network connectivity**: 863 PC-weeks with a ticket (Windows 637, Mac 216, VM 10) against 683,714 healthy PC-weeks.

| # | Reading | Week before a ticket | Healthy PC-weeks | Ratio | In plain words |
|---|---|---|---|---|---|
| 1 | Device driver loaded (event 1010) | 5.7 | 2.6 | x2.22 | Device driver loaded (event 1010): 5.7 per day in the week before a Network ticket vs 2.6 per day on healthy PCs (75% of the cases have this reading) |
| 2 | Drivers with an error | 0.86 | 0 | healthy median 0 | Drivers with an error: 0.86 per day in the week before a Network ticket vs 0 per day on healthy PCs (75% of the cases have this reading) |
| 3 | Wi-Fi interfaces with DHCP | 1 | 0 | healthy median 0 | Wi-Fi interfaces with DHCP: 1 in the week before a Network ticket vs 0 on healthy PCs (75% of the cases have this reading) |
| 4 | Free disk space | 293 GB | 161 GB | x1.82 | Free disk space: 293 GB in the week before a Network ticket vs 161 GB on healthy PCs |
| 5 | Network-outage events | 0.43 | 0 | healthy median 0 | Network-outage events: 0.43 per day in the week before a Network ticket vs 0 per day on healthy PCs |
| 6 | Driver failed to load (event 219) | 0.43 | 0 | healthy median 0 | Driver failed to load (event 219): 0.43 per day in the week before a Network ticket vs 0 per day on healthy PCs (75% of the cases have this reading) |
| 7 | Wired interfaces with DHCP | 0 | 1 | x0.00 | Wired interfaces with DHCP: 0 in the week before a Network ticket vs 1 on healthy PCs (75% of the cases have this reading) |
| 8 | Main disk size | 474 GB | 237 GB | x2.00 | Main disk size: 474 GB in the week before a Network ticket vs 237 GB on healthy PCs |
| 9 | Free disk space (share of main disk) | 65% | 61% | x1.08 | Free disk space (share of main disk): 65% in the week before a Network ticket vs 61% on healthy PCs |
| 10 | Free disk space (share) | 70% | 66% | x1.06 | Free disk space (share): 70% in the week before a Network ticket vs 66% on healthy PCs |


## Part 4. Fleet-level baselines in one table

Each cell: mean over the 16 weeks W22-W37 of the share of PCs that reported in that week (lowest-highest week). Denominator = PCs with a value that week in the table of the reading (battery health: PCs with a battery value, 36% of Windows PCs; unexpected restart, driver errors: Windows and VM only). Definitions: free disk is the device-table share (free / total); "under 5%" uses the PC's median of the week; memory above 90% on more than half of the days; unexpected restart = at least one Windows event 41; application crash = at least one crash on any day; driver error = at least one driver with an error code; battery health = median of the week under 80%; uptime = last day of the week above 14 days; Orion scores = median of the week under 50 (category scores only exist for Macs).

| Measure (share of PCs that reported in the week) | ALL PCs: mean of 16 weeks (lowest-highest week) | Windows | Mac | VM |
|---|---|---|---|---|
| Free disk under 5% | 2.5% (1.9-3.1) | 2.7% (2.2-3.3) | 0.7% (0.0-1.8) | 2.3% (1.6-2.9) |
| Free disk under 10% | 5.0% (4.2-5.7) | 5.4% (4.7-6.1) | 1.9% (0.0-4.2) | 5.4% (4.2-7.1) |
| Memory use above 90% on most days | 0.7% (0.4-0.9) | 0.8% (0.4-1.1) | 0.0% (0.0-0.0) | 0.0% (0.0-0.2) |
| At least one unexpected restart (event 41) | 18.0% (16.6-19.8) | 18.5% (17.0-20.2) | no data | 11.8% (8.3-17.2) |
| At least one application crash | 61.0% (53.6-72.9) | 63.7% (56.4-77.4) | 62.8% (47.0-76.9) | 23.9% (14.0-39.6) |
| At least one driver with an error | 47.8% (45.5-52.0) | 48.4% (46.3-53.2) | no data | 40.0% (31.9-49.6) |
| Battery health under 80% | 34.9% (34.5-35.3) | 46.5% (45.6-47.1) | 3.3% (2.9-3.7) | no data |
| Uptime over 14 days (last day of the week) | 14.3% (5.7-29.4) | 12.8% (2.6-29.9) | 30.4% (22.3-36.6) | 6.1% (1.0-13.5) |
| Orion performance score under 50 | 0.1% (0.1-0.2) | 0.1% (0.1-0.2) | 0.0% (0.0-0.1) | 0.0% (0.0-0.1) |
| Orion boot score under 50 | 0.0% (0.0-0.0) | 0.0% (0.0-0.0) | 0.0% (0.0-0.0) | no data |
| Orion logon score under 50 | 0.0% (0.0-0.0) | 0.0% (0.0-0.0) | 0.0% (0.0-0.0) | no data |
| Orion application-crash score under 50 | 18.5% (11.4-39.1) | 0.0% (0.0-0.0) | 18.5% (11.4-39.1) | no data |
| Fleet coverage: PCs reporting per day / registry | 85.3% (80.9-88.4) | 86.4% (82.9-88.8) | 86.6% (82.2-89.6) | 71.7% (58.6-91.5) |
| Fleet coverage: PCs with at least one day in the week / registry | 86.3% (81.6-89.5) | 87.3% (83.5-89.8) | 88.0% (83.5-91.0) | 74.2% (59.6-93.4) |

## Part 5. Orion scores (0-100)

Orion provides one overall score (`performance_overall_score`, in telemetry as `perf_score`) and an 11-category set (`cat_*_score`, each with a status code 0-3 and a weight). The overall score seems to measure the PC's general health for the day; the median PC scores 90 and 75% of PC-days are 83 or higher. Category scores seem to measure how well the PC did in one area (boot, CPU, application crashes, disk capacity, disk latency, logon, memory, network outage, Wi-Fi signal, system crash, process network latency); they move in steps (19 distinct values), and several are constant. They exist only for Macs in W22-W37 (Windows and VM rows stop after W18 in this pull). The overall score is under 50 for only 0.1% of PC-weeks (part 4); the Mac application-crash score is under 50 for 18.5% of Macs in a week.

| Score | ALL PCs | Windows | Mac | VM |
|---|---|---|---|---|
| Orion performance score (overall) | median 90 (10th 74, 25th 83, 75th 98, 90th 100) | median 91 (10th 76, 25th 83, 75th 98, 90th 100) | median 80 (10th 66, 25th 74, 75th 86, 90th 91) | median 98 (10th 87, 25th 94, 75th 100, 90th 100) |
| Orion boot time score | constant 100 | no rows in W22-W37 | constant 100 | no rows in W22-W37 |
| Orion CPU score | median 33 (10th 8, 25th 14, 75th 100, 90th 100) | no rows in W22-W37 | median 33 (10th 8, 25th 14, 75th 100, 90th 100) | no rows in W22-W37 |
| Orion application crash score | median 100 (10th 2, 25th 50, 75th 100, 90th 100) | no rows in W22-W37 | median 100 (10th 2, 25th 50, 75th 100, 90th 100) | no rows in W22-W37 |
| Orion disk capacity score | constant 100 for 90%+ of days; median 100 (10th 100, 25th 100, 75th 100, 90th 100) | no rows in W22-W37 | constant 100 for 90%+ of days; median 100 (10th 100, 25th 100, 75th 100, 90th 100) | no rows in W22-W37 |
| Orion disk latency score | constant 100 | no rows in W22-W37 | constant 100 | no rows in W22-W37 |
| Orion logon time score | constant 100 | no rows in W22-W37 | constant 100 | no rows in W22-W37 |
| Orion memory score | constant 100 | no rows in W22-W37 | constant 100 | no rows in W22-W37 |
| Orion network outage score | median 50 (10th 17, 25th 33, 75th 100, 90th 100) | no rows in W22-W37 | median 50 (10th 17, 25th 33, 75th 100, 90th 100) | no rows in W22-W37 |
| Orion Wi-Fi signal score | median 14 (10th 6, 25th 8, 75th 33, 90th 100) | no rows in W22-W37 | median 14 (10th 6, 25th 8, 75th 33, 90th 100) | no rows in W22-W37 |
| Orion system crash score | constant 100 | no rows in W22-W37 | constant 100 | no rows in W22-W37 |
| Orion process network latency score | median 5 (10th 1, 25th 1, 75th 13, 90th 33) | no rows in W22-W37 | median 5 (10th 1, 25th 1, 75th 13, 90th 33) | no rows in W22-W37 |

Where scores are constant: boot, disk latency, logon, memory and system-crash scores are 100 on every Mac day; the disk-capacity score is 100 on 90%+ of days. The CPU, network-outage, Wi-Fi-signal and process-network-latency scores are low for most Macs (median 33, 50, 14 and 5), so a low category score is normal on a Mac and says little by itself.

## Readings whose capture method is only inferred (for the owner to confirm)

1. **Orion performance score and the category scores are computed by Orion** (not read from a Windows or Tanium sensor), and 100 is best. Inferred from integer values in 0-100 and from the names.
2. **Collection frequency: one collection per PC per day** at about 11:00-12:30 UTC. Inferred from 1.01 rows per PC-day and the `tanium_collected_ts` times.
3. **CPU use, CPU kernel time and memory use are averages over the day**, and over what window (24 h?) is not stated. Only the memory-pressure columns state a 24 h look-back.
4. **Disk used, free disk space, uptime and the device-table sizes are snapshots at collection time** (not daily averages or minimums). Inferred from a single text value per row.
5. **Mac disk used**: the first volume of the Mac disk text is taken (median 4% used). Probably wrong; the free-space share from the device table (Mac median 64% free) is the usable one.
6. **Orion events**: what one "match" is; values come as 0, 2.5, 5, ... because text bands like "less than 5" are read as 2.5.
7. **d3_events and d3_system_events**: the aggregation (count of rows per category / level / event number per PC-day) is inferred from column names, the pull manifest and one row per PC-day; the SQL itself is not in the project. The plain meaning of each Windows event number other than the 20 most common is general knowledge only.
8. **Wi-Fi signal** is a level from 1 to 5 (inferred), not dBm.
9. **Application memory** (`app_mem_*`): unit not documented (whole numbers 0 to 326).
10. **Top-process metric** is CPU kernel time in % of the CPU (project notes only); raw values contain impossible numbers (up to 1e227) and are clipped at the model's training 99.9th percentile.
11. **GPU load** is a percentage (inferred), with impossible values (peak up to 8,816).
12. **Battery health** is a share of design capacity; values up to 114% occur and are kept as readings (the project only drops values above 120).
13. **Orion category status (0-3) and weight**: meaning not documented.
14. **Orion category scores exist only for Macs in W22-W37**; Windows and VM rows stop after W18. Please confirm that the Windows feed was switched off (not a loss in our pull).
15. **Hygiene (disk health) bad-block percentage** unit and the meaning of "disk errors = 2" as the normal value (almost every Windows PC shows 2).

## Files

`reports/orion_baseline_v1/`: `main_table.csv`, `main_table_mac.csv`, `main_table_vm.csv`, `reading_stats.csv` and `part2_baseline_by_type.csv` (every reading x PC type), `table_coverage.csv`, `fleet_weekly.csv`, `part3_case_counts.csv`, `part3_top10_by_issue.csv`, `part3_all_readings_by_issue.csv`, `part4_fleet_table.csv`, `part4_coverage_weekly.csv`, `part5_scores.csv`, `sample_sizes.csv`. Scripts: `docs/build_log/ORION_BASELINE_V1_scripts/` (a_cases, b_baseline, c_before_ticket, d_coverage, e_render, f_doc, catalog). Scratch tables with PC keys stayed in the session scratch folder and are deleted at the end.
