# Full funnel and hours per issue

Written for the project team. Produced by `docs/build_log/FUNNEL_AND_HOURS_scripts/funnel_and_hours.py` (one process; read-only on the data; counts, hours and issue names only: no PC name, serial, user name, ticket number or ticket text). Every number below is also in `docs/build_log/FUNNEL_AND_HOURS.csv` (column `table` tells the table).

## Definitions

- **Tickets**: the active ticket store `data/store/tickets_refresh_vpn1` (the refreshed store of 28 Oct), 3,998,450 tickets, each counted once (ticket numbers are unique). **Period**: opened 2026-01-31 23:32 to 2026-10-28 10:36, i.e. 31 Jan to 28 Oct 2026 (the pull ended on 28 Oct, 10:36). No ticket of the store is left out of the period.
- **Tied to a PC**: `ticket_links.parquet` of the store gives a PC key. **Conflicting links**: two of the linking rules (full name, short name, serial, name in the text) that fire point at different PCs; the test is the one of `ew.issue_b.population` (run here on the tied tickets). **Population P**: `results/issue_b_refresh/population/P.parquet` (131,689 tickets); the PC has an Orion telemetry reading on a day before the ticket was opened. P equals tied minus conflicts minus the tickets whose PC has no earlier reading, and equals `population_counts.json` of the refresh (3,998,450 / 141,739 / 1,707 / 131,689).
- **Issues**: the rules of `docs/eda/issues/scripts/issue_rules.py`, unchanged (title words, category, subcategory, CI class); a ticket can fit several issues. **Device / hardware issues** = the 8 predicted issues (Slow / unresponsive, Freezing / hanging, Crash / blue screen / restart, Boot / power, Disk space / storage, Driver reinstall, Wi-Fi, Battery / charger) plus the 7 left-out device issues (Windows OS issue, Component failure, PC offline, Network connectivity, PC whole-unit / hardware replacement, Monitor / display / screen, Memory (RAM)). **Not about the PC itself** = a ticket that fits at least one of the other rules (73 rules, 73 of them fire in P) and no device issue. **Fitting no issue** = no rule fires. A ticket that fits a device issue and a non-device issue goes to device / hardware.
- **Hours** = resolved_at minus opened_at in hours, summed over the tickets, **no cap and nothing left out**. A ticket with no resolved time is counted as a ticket, has no hours, and is not in the mean. **Mean** = total hours / tickets with a resolved time. Median and 90th percentile (linear interpolation) are over the tickets with a resolved time. Data notes: 2 tickets of the store have a resolved time before the opened time (-1.12 h in all; 0 of them in P) and 26,618 have exactly 0 h; they are included as they are. The earlier documents (ISSUE_B_TICKET_HOURS) left out 'unusable' resolved times (negative, opened before 2026, or after the pull); in the refreshed P that rule leaves out 0 tickets, so for P their hours and the ones here are the same (checked below).
- **Blocks** (as in ISSUE_B_TICKET_HOURS): the block of the Saturday window the ticket opens in (window = Saturday S up to S+7 days). Train W22-W31 = tickets opened Sat 30 May to Fri 7 Aug; validation W32-W36 = Sat 8 Aug to Fri 11 Sep; test W37-W41 = Sat 12 Sep to Fri 16 Oct; live W42-W43 = Sat 17 Oct to the end of the pull (28 Oct). Window W05 starts on Saturday 31 Jan and window W43 on Saturday 24 Oct, so **the whole period W05-W43 is exactly the funnel period, 31 Jan - 28 Oct**. Tickets of the windows W05-W21 (31 Jan - 29 May) belong to no block and are shown on their own line so that everything adds up.
- **Each ticket once** = under its first issue in training-block order. The 8 predicted issues come first, in the order of their ticket counts in the training Saturdays: Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger (the same order as in ISSUE_B_RAW_COUNTS / ISSUE_B_TICKET_HOURS). The 7 left-out issues follow, in the order of their ticket counts in the same Saturdays: PC whole-unit / hardware replacement, Monitor / display / screen, Network connectivity, Component failure, PC offline, Windows OS issue, Memory (RAM). A ticket that fits one of the 8 is never counted under a left-out issue. **Every issue it fits** = a ticket is counted in each issue it fits (the rows add up to more than the tickets).
- **Open over 7 days**: tickets with a resolved time more than 168 h after opening (count and hours); and, in a separate column, tickets with no resolved time that have been open more than 7 days at the end of the pull (28 Oct 10:36); these have no hours.

## 1. Funnel (each ticket counted once; 31 Jan to 28 Oct 2026)

Shares: 'of the step before' and 'of all' (all = step a). Hours: sum of resolved_at - opened_at, no cap; mean = total / tickets with a resolved time.

| step | tickets | share of the step before | share of all | removed at this step | no resolved time | total hours | mean hours |
|---|---|---|---|---|---|---|---|
| a. all tickets | 3,998,450 |  | 100.00% |  | 275,338 | 485,646,906.3 | 130.44 |
| b. tied to a PC | 141,739 | 3.54% | 3.54% | 3,856,711 | 5,399 | 10,184,204.3 | 74.70 |
| c. conflicting links removed (two rules point to different PCs) | 140,032 | 98.80% | 3.50% | 1,707 | 5,364 | 10,043,247.6 | 74.58 |
| d. population P (the PC has Orion readings before the ticket) | 131,689 | 94.04% | 3.29% | 8,343 | 4,995 | 9,594,701.2 | 75.73 |

Tickets removed at each step (the same rows seen from the other side):

| removed set | tickets | no resolved time | total hours | mean hours |
|---|---|---|---|---|
| not tied to a PC (removed at b) | 3,856,711 | 269,939 | 475,462,702.0 | 132.56 |
| conflicting links (removed at c) | 1,707 | 35 | 140,956.7 | 84.30 |
| no Orion reading before the ticket (removed at d) | 8,343 | 369 | 448,546.4 | 56.25 |

### e and f. Split of population P (131,689 tickets)

(i), (ii), (iii) add up to P; the 8 and the 7 add up to (i). 'share of P' is added for reading.

| step | tickets | share of the step before | share of all | share of P | no resolved time | total hours | mean hours |
|---|---|---|---|---|---|---|---|
| e(i). device / hardware issues (the 8 predicted + the 7 left-out device issues) | 34,386 | 26.11% (of P) | 0.86% | 26.11% | 1,328 | 3,096,742.4 | 93.68 |
| e(ii). not about the PC itself (every other issue) | 83,047 | 63.06% (of P) | 2.08% | 63.06% | 2,758 | 4,867,752.0 | 60.63 |
| e(iii). fitting no issue | 14,256 | 10.83% (of P) | 0.36% | 10.83% | 909 | 1,630,206.8 | 122.14 |
| f.8. within (i): the 8 predicted issues (each ticket once) | 15,164 | 44.10% (of (i)) | 0.38% | 11.52% | 371 | 1,515,943.9 | 102.48 |
| f.7. within (i): the 7 left-out device issues (each ticket once, tickets not in the 8) | 19,222 | 55.90% (of (i)) | 0.48% | 14.60% | 957 | 1,580,798.5 | 86.55 |

### f. Within device / hardware (i), each ticket once, whole period

(order = the order of 'each ticket once'; 'tickets' of the 8 add up to the line f.8, of the 7 to f.7)

| group | issue | tickets | no resolved time | total hours | mean hours |
|---|---|---|---|---|---|
| predicted (8) | Slow / unresponsive | 7,374 | 135 | 677,262.3 | 93.56 |
| predicted (8) | Driver reinstall | 2,041 | 53 | 184,405.8 | 92.76 |
| predicted (8) | Wi-Fi | 794 | 32 | 112,887.4 | 148.15 |
| predicted (8) | Disk space / storage | 1,519 | 18 | 98,529.7 | 65.64 |
| predicted (8) | Freezing / hanging | 990 | 28 | 105,555.5 | 109.73 |
| predicted (8) | Crash / blue screen / restart | 1,009 | 40 | 211,351.2 | 218.11 |
| predicted (8) | Boot / power | 1,150 | 43 | 117,320.8 | 105.98 |
| predicted (8) | Battery / charger | 287 | 22 | 8,631.4 | 32.57 |
| left out (7) | PC whole-unit / hardware replacement | 6,042 | 247 | 1,015,166.3 | 175.18 |
| left out (7) | Monitor / display / screen | 4,232 | 238 | 223,759.2 | 56.02 |
| left out (7) | Network connectivity | 3,649 | 31 | 127,692.0 | 35.29 |
| left out (7) | Component failure | 1,824 | 4 | 82,755.3 | 45.47 |
| left out (7) | PC offline | 2,692 | 413 | 81,042.7 | 35.56 |
| left out (7) | Windows OS issue | 761 | 21 | 42,903.3 | 57.98 |
| left out (7) | Memory (RAM) | 22 | 3 | 7,479.7 | 393.67 |

### The 10 largest non-device issues (inside (ii), not about the PC itself)

Ranked by tickets that fit the issue (a ticket that fits several non-device issues is in each, so the first block of columns adds up to more than (ii)); the last three columns put each ticket under its largest issue only.

| issue | family | tickets (fits the issue) | no resolved time | total hours | mean hours | tickets (each once, under its largest issue) | hours (each once) | mean hours (each once) |
|---|---|---|---|---|---|---|---|---|
| Password reset | Access | 10,887 | 56 | 89,612.2 | 8.27 | 10,887 | 89,612.2 | 8.27 |
| Login / sign-in failure | Access | 8,675 | 201 | 602,892.7 | 71.15 | 7,673 | 592,259.5 | 79.21 |
| 2-step verification / MFA | Access | 6,529 | 20 | 105,295.6 | 16.18 | 5,223 | 65,794.4 | 12.64 |
| VPN | Access | 4,081 | 56 | 99,742.9 | 24.78 | 1,937 | 76,141.4 | 40.24 |
| Application installation | Software | 3,456 | 148 | 314,626.2 | 95.11 | 3,338 | 308,114.3 | 96.38 |
| Incident reassignment | How-to | 3,285 | 189 | 457,591.2 | 147.80 | 3,285 | 457,591.2 | 147.80 |
| Signature pad | Store equipment | 2,749 | 117 | 164,019.1 | 62.32 | 2,740 | 160,557.3 | 61.21 |
| Knowledge gap / issue not specified | How-to | 2,702 | 17 | 111,029.8 | 41.35 | 2,566 | 103,039.3 | 40.41 |
| Outlook / email | Software | 2,591 | 78 | 223,887.8 | 89.09 | 2,383 | 216,336.2 | 93.37 |
| VDI access | VDI | 2,495 | 5 | 61,018.7 | 24.51 | 910 | 26,298.1 | 28.93 |

Note on the definition of 'device': only the 8 + 7 issues count as device issues, as asked. 11,412 of the 83,047 tickets of (ii) fit a rule of the family 'Hardware' of the rule file that is not among the 15 (largest: PC troubleshooting (generic) 2,443, PC failure report (MX, falla) 2,140, Peripherals / cables 1,689, Notebook / desktop incident (CL) 1,315, Hardware issue validation 1,010, Peripherals validation / request 958); they stay in (ii).

## 2. Per issue: the 8 predicted and the 7 left-out device issues

Scopes: the whole period W05-W43 (31 Jan - 28 Oct), the four blocks, and W05-W21 (before the blocks). 'Over 7 days' = tickets resolved more than 168 h after opening, with their hours; the last column counts the tickets with no resolved time that were open more than 7 days at the end of the pull.

### 2a. Each ticket once (under its first issue in training-block order)

**whole period W05-W43**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 7,374 | 6,247 | 135 | 677,262.3 | 93.56 | 1.40 | 256.8 | 1,071 | 563,517.3 | 118 |
| Driver reinstall | 2,041 | 1,807 | 53 | 184,405.8 | 92.76 | 1.08 | 168.7 | 201 | 159,382.4 | 49 |
| Wi-Fi | 794 | 752 | 32 | 112,887.4 | 148.15 | 19.07 | 450.1 | 155 | 94,663.3 | 28 |
| Disk space / storage | 1,519 | 1,144 | 18 | 98,529.7 | 65.64 | 9.50 | 171.3 | 175 | 67,624.2 | 12 |
| Freezing / hanging | 990 | 930 | 28 | 105,555.5 | 109.73 | 1.77 | 270.6 | 134 | 89,701.9 | 21 |
| Crash / blue screen / restart | 1,009 | 955 | 40 | 211,351.2 | 218.11 | 27.64 | 553.9 | 277 | 191,089.4 | 37 |
| Boot / power | 1,150 | 971 | 43 | 117,320.8 | 105.98 | 1.52 | 202.5 | 135 | 100,719.1 | 35 |
| Battery / charger | 287 | 251 | 22 | 8,631.4 | 32.57 | 0.54 | 40.6 | 15 | 6,990.0 | 20 |
| PC whole-unit / hardware replacement | 6,042 | 5,825 | 247 | 1,015,166.3 | 175.18 | 161.88 | 330.5 | 2,604 | 737,729.3 | 157 |
| Monitor / display / screen | 4,232 | 3,783 | 238 | 223,759.2 | 56.02 | 2.78 | 122.7 | 314 | 160,040.1 | 211 |
| Network connectivity | 3,649 | 3,322 | 31 | 127,692.0 | 35.29 | 0.44 | 55.7 | 177 | 96,594.1 | 29 |
| Component failure | 1,824 | 1,718 | 4 | 82,755.3 | 45.47 | 0.93 | 89.9 | 111 | 63,467.0 | 4 |
| PC offline | 2,692 | 2,293 | 413 | 81,042.7 | 35.56 | 7.84 | 96.5 | 99 | 29,440.3 | 408 |
| Windows OS issue | 761 | 738 | 21 | 42,903.3 | 57.98 | 2.75 | 175.9 | 85 | 28,887.2 | 20 |
| Memory (RAM) | 22 | 22 | 3 | 7,479.7 | 393.67 | 21.58 | 990.5 | 6 | 7,197.2 | 3 |
| TOTAL of the 8 | 15,164 | 12,293 | 371 | 1,515,943.9 | 102.48 | 2.15 | 241.8 | 2,163 | 1,273,687.5 | 320 |
| TOTAL of the 7 left-out | 19,222 | 16,671 | 957 | 1,580,798.5 | 86.55 | 6.34 | 231.3 | 3,396 | 1,123,355.2 | 832 |
| TOTAL of the 15 (each ticket once) | 34,386 | 27,520 | 1,328 | 3,096,742.4 | 93.68 | 3.66 | 235.8 | 5,559 | 2,397,042.7 | 1,152 |

**train W22-W31**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 2,129 | 1,914 | 14 | 156,639.6 | 74.06 | 1.16 | 214.3 | 278 | 124,337.6 | 14 |
| Driver reinstall | 910 | 830 | 5 | 45,151.4 | 49.89 | 0.89 | 124.3 | 63 | 32,207.7 | 5 |
| Wi-Fi | 278 | 269 | 7 | 23,640.4 | 87.23 | 8.56 | 175.1 | 38 | 15,613.8 | 7 |
| Disk space / storage | 451 | 391 | 3 | 25,931.5 | 57.88 | 6.10 | 147.7 | 44 | 19,066.2 | 3 |
| Freezing / hanging | 260 | 254 | 2 | 21,912.7 | 84.93 | 0.90 | 217.0 | 34 | 19,015.5 | 2 |
| Crash / blue screen / restart | 263 | 258 | 7 | 39,604.2 | 154.70 | 30.00 | 409.4 | 64 | 32,961.1 | 7 |
| Boot / power | 311 | 294 | 10 | 24,681.7 | 82.00 | 1.10 | 170.7 | 33 | 20,813.6 | 10 |
| Battery / charger | 84 | 79 | 1 | 1,010.3 | 12.17 | 0.57 | 22.8 | 1 | 179.9 | 1 |
| PC whole-unit / hardware replacement | 1,580 | 1,540 | 23 | 240,502.6 | 154.47 | 148.53 | 273.4 | 600 | 155,535.7 | 23 |
| Monitor / display / screen | 1,074 | 993 | 41 | 59,685.5 | 57.78 | 2.45 | 160.8 | 99 | 44,837.7 | 41 |
| Network connectivity | 1,032 | 978 | 7 | 34,694.9 | 33.85 | 0.43 | 51.2 | 51 | 26,000.9 | 7 |
| Component failure | 581 | 563 | 4 | 18,649.1 | 32.32 | 0.88 | 68.0 | 25 | 13,135.4 | 4 |
| PC offline | 676 | 579 | 98 | 24,402.9 | 42.22 | 17.21 | 103.8 | 28 | 8,862.9 | 98 |
| Windows OS issue | 292 | 285 | 4 | 12,185.7 | 42.31 | 2.23 | 146.2 | 26 | 7,386.9 | 4 |
| Memory (RAM) | 6 | 6 | 0 | 694.2 | 115.71 | 2.26 | 344.7 | 1 | 546.0 | 0 |
| TOTAL of the 8 | 4,686 | 4,142 | 49 | 338,571.7 | 73.02 | 1.52 | 191.2 | 555 | 264,195.4 | 49 |
| TOTAL of the 7 left-out | 5,241 | 4,777 | 177 | 390,814.9 | 77.18 | 5.43 | 198.7 | 830 | 256,305.5 | 177 |
| TOTAL of the 15 (each ticket once) | 9,927 | 8,667 | 226 | 729,386.6 | 75.19 | 2.58 | 196.1 | 1,385 | 520,500.9 | 226 |

**validation W32-W36**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 799 | 745 | 16 | 45,311.1 | 57.87 | 0.80 | 185.2 | 90 | 32,515.8 | 16 |
| Driver reinstall | 251 | 227 | 15 | 6,722.3 | 28.48 | 0.32 | 22.7 | 15 | 5,788.3 | 15 |
| Wi-Fi | 95 | 91 | 4 | 8,807.4 | 96.78 | 21.24 | 214.9 | 18 | 6,967.0 | 4 |
| Disk space / storage | 198 | 184 | 4 | 10,427.8 | 53.75 | 18.51 | 170.0 | 23 | 5,677.7 | 4 |
| Freezing / hanging | 154 | 147 | 2 | 30,564.7 | 201.08 | 20.56 | 970.9 | 37 | 27,859.7 | 2 |
| Crash / blue screen / restart | 108 | 107 | 5 | 18,997.6 | 184.44 | 72.01 | 587.2 | 41 | 16,930.4 | 5 |
| Boot / power | 158 | 137 | 10 | 9,287.6 | 62.75 | 2.09 | 175.8 | 16 | 5,927.6 | 10 |
| Battery / charger | 35 | 35 | 1 | 1,255.2 | 36.92 | 0.59 | 113.2 | 3 | 903.4 | 1 |
| PC whole-unit / hardware replacement | 931 | 908 | 31 | 137,411.8 | 152.68 | 151.12 | 268.8 | 384 | 99,016.3 | 31 |
| Monitor / display / screen | 528 | 490 | 26 | 18,907.9 | 37.67 | 2.92 | 79.6 | 29 | 11,370.6 | 26 |
| Network connectivity | 455 | 433 | 6 | 22,322.4 | 49.72 | 0.46 | 146.1 | 39 | 17,503.6 | 6 |
| Component failure | 294 | 288 | 0 | 9,739.2 | 33.13 | 0.59 | 74.4 | 17 | 6,811.3 | 0 |
| PC offline | 346 | 318 | 47 | 13,805.1 | 46.17 | 17.63 | 113.9 | 13 | 4,554.5 | 47 |
| Windows OS issue | 100 | 97 | 4 | 4,729.0 | 49.26 | 0.98 | 188.4 | 11 | 3,277.1 | 4 |
| Memory (RAM) | 3 | 3 | 0 | 665.3 | 221.77 | 2.80 | 530.0 | 1 | 661.7 | 0 |
| TOTAL of the 8 | 1,798 | 1,629 | 57 | 131,373.7 | 75.46 | 1.42 | 213.8 | 243 | 102,570.0 | 57 |
| TOTAL of the 7 left-out | 2,657 | 2,463 | 114 | 207,580.8 | 81.63 | 8.22 | 221.1 | 494 | 143,195.2 | 114 |
| TOTAL of the 15 (each ticket once) | 4,455 | 4,027 | 171 | 338,954.4 | 79.12 | 3.67 | 219.9 | 737 | 245,765.1 | 171 |

**test W37-W41**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 935 | 885 | 51 | 40,866.5 | 46.23 | 0.95 | 170.8 | 98 | 27,389.3 | 51 |
| Driver reinstall | 140 | 135 | 3 | 5,223.0 | 38.12 | 0.83 | 170.6 | 15 | 4,177.4 | 3 |
| Wi-Fi | 77 | 77 | 3 | 4,698.9 | 63.50 | 4.78 | 204.9 | 12 | 3,184.7 | 3 |
| Disk space / storage | 205 | 188 | 3 | 10,201.9 | 50.50 | 12.42 | 166.9 | 20 | 5,669.1 | 3 |
| Freezing / hanging | 122 | 112 | 11 | 5,567.0 | 50.15 | 18.46 | 110.1 | 8 | 2,257.8 | 11 |
| Crash / blue screen / restart | 71 | 70 | 6 | 7,557.1 | 116.26 | 30.03 | 313.5 | 22 | 6,458.6 | 6 |
| Boot / power | 130 | 106 | 7 | 7,493.6 | 60.92 | 3.49 | 219.0 | 19 | 5,645.7 | 7 |
| Battery / charger | 29 | 26 | 3 | 109.4 | 4.21 | 0.59 | 12.1 | 0 | 0.0 | 3 |
| PC whole-unit / hardware replacement | 813 | 801 | 26 | 103,474.1 | 131.48 | 140.25 | 227.3 | 234 | 55,724.9 | 26 |
| Monitor / display / screen | 550 | 500 | 40 | 17,473.0 | 34.26 | 2.25 | 115.4 | 33 | 10,055.7 | 40 |
| Network connectivity | 488 | 466 | 6 | 10,157.2 | 21.07 | 0.42 | 54.7 | 20 | 6,212.3 | 6 |
| Component failure | 260 | 259 | 0 | 5,003.9 | 19.25 | 0.73 | 52.1 | 6 | 2,095.3 | 0 |
| PC offline | 375 | 344 | 46 | 8,535.1 | 25.94 | 3.58 | 75.3 | 10 | 2,411.2 | 46 |
| Windows OS issue | 104 | 102 | 6 | 4,133.5 | 42.18 | 1.40 | 129.1 | 8 | 1,960.9 | 6 |
| Memory (RAM) | 3 | 3 | 2 | 338.2 | 338.24 | 338.24 | 338.2 | 1 | 338.2 | 2 |
| TOTAL of the 8 | 1,709 | 1,572 | 87 | 81,717.3 | 50.38 | 1.76 | 174.5 | 194 | 54,782.7 | 87 |
| TOTAL of the 7 left-out | 2,593 | 2,401 | 126 | 149,114.9 | 60.44 | 2.93 | 173.9 | 312 | 78,798.5 | 126 |
| TOTAL of the 15 (each ticket once) | 4,302 | 3,888 | 213 | 230,832.3 | 56.45 | 2.31 | 174.2 | 506 | 133,581.2 | 213 |

**live W42-W43**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 229 | 218 | 22 | 3,116.5 | 15.06 | 0.41 | 69.7 | 0 | 0.0 | 5 |
| Driver reinstall | 40 | 39 | 5 | 298.8 | 8.54 | 0.28 | 17.5 | 0 | 0.0 | 1 |
| Wi-Fi | 15 | 15 | 5 | 214.0 | 21.40 | 1.76 | 80.1 | 0 | 0.0 | 1 |
| Disk space / storage | 49 | 48 | 6 | 969.8 | 22.55 | 7.72 | 65.0 | 0 | 0.0 | 0 |
| Freezing / hanging | 29 | 27 | 9 | 183.6 | 9.18 | 1.42 | 25.7 | 0 | 0.0 | 2 |
| Crash / blue screen / restart | 17 | 17 | 5 | 304.1 | 25.34 | 22.20 | 50.7 | 0 | 0.0 | 2 |
| Boot / power | 51 | 46 | 11 | 723.8 | 18.10 | 1.52 | 55.7 | 2 | 375.9 | 3 |
| Battery / charger | 14 | 14 | 2 | 14.1 | 1.18 | 0.43 | 2.5 | 0 | 0.0 | 0 |
| PC whole-unit / hardware replacement | 211 | 208 | 105 | 7,859.5 | 74.15 | 74.88 | 169.7 | 14 | 2,582.7 | 15 |
| Monitor / display / screen | 168 | 159 | 34 | 1,278.1 | 9.54 | 1.93 | 25.2 | 0 | 0.0 | 7 |
| Network connectivity | 111 | 109 | 2 | 581.5 | 5.34 | 0.36 | 20.8 | 0 | 0.0 | 0 |
| Component failure | 65 | 64 | 0 | 482.8 | 7.43 | 0.53 | 5.4 | 1 | 189.0 | 0 |
| PC offline | 35 | 34 | 9 | 408.6 | 15.72 | 7.51 | 52.6 | 0 | 0.0 | 4 |
| Windows OS issue | 23 | 22 | 2 | 491.8 | 23.42 | 0.28 | 95.0 | 2 | 387.4 | 1 |
| Memory (RAM) | 1 | 1 | 1 | 0.0 |  |  |  | 0 | 0.0 | 1 |
| TOTAL of the 8 | 444 | 421 | 65 | 5,824.6 | 15.37 | 0.75 | 55.0 | 2 | 375.9 | 14 |
| TOTAL of the 7 left-out | 614 | 586 | 153 | 11,102.3 | 24.08 | 1.05 | 100.4 | 17 | 3,159.1 | 28 |
| TOTAL of the 15 (each ticket once) | 1,058 | 990 | 218 | 16,926.9 | 20.15 | 0.89 | 83.9 | 19 | 3,535.1 | 42 |

**W05-W21 (before the blocks)**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 3,282 | 2,974 | 32 | 431,328.6 | 132.72 | 3.44 | 402.4 | 605 | 379,274.5 | 32 |
| Driver reinstall | 700 | 632 | 25 | 127,010.2 | 188.16 | 8.25 | 400.8 | 108 | 117,208.9 | 25 |
| Wi-Fi | 329 | 314 | 13 | 75,526.7 | 239.01 | 26.15 | 817.8 | 87 | 68,897.8 | 13 |
| Disk space / storage | 616 | 548 | 2 | 50,998.7 | 83.06 | 18.94 | 192.3 | 88 | 37,211.2 | 2 |
| Freezing / hanging | 425 | 408 | 4 | 47,327.6 | 112.42 | 1.03 | 290.6 | 55 | 40,568.8 | 4 |
| Crash / blue screen / restart | 550 | 520 | 17 | 144,888.3 | 271.84 | 23.07 | 792.8 | 150 | 134,739.3 | 17 |
| Boot / power | 500 | 413 | 5 | 75,134.1 | 151.79 | 1.56 | 273.1 | 65 | 67,956.3 | 5 |
| Battery / charger | 125 | 103 | 15 | 6,242.4 | 56.75 | 0.45 | 76.0 | 11 | 5,906.6 | 15 |
| PC whole-unit / hardware replacement | 2,507 | 2,429 | 62 | 525,918.4 | 215.10 | 174.03 | 410.9 | 1,372 | 424,869.7 | 62 |
| Monitor / display / screen | 1,912 | 1,760 | 97 | 126,414.6 | 69.65 | 3.40 | 136.8 | 153 | 93,776.1 | 97 |
| Network connectivity | 1,563 | 1,451 | 10 | 59,936.0 | 38.59 | 0.45 | 50.8 | 67 | 46,877.2 | 10 |
| Component failure | 624 | 596 | 0 | 48,880.3 | 78.33 | 1.43 | 164.8 | 62 | 41,236.0 | 0 |
| PC offline | 1,260 | 1,103 | 213 | 33,891.0 | 32.37 | 5.21 | 90.0 | 48 | 13,611.7 | 213 |
| Windows OS issue | 242 | 236 | 5 | 21,363.3 | 90.14 | 18.55 | 220.3 | 38 | 15,874.9 | 5 |
| Memory (RAM) | 9 | 9 | 0 | 5,781.9 | 642.44 | 47.30 | 2,179.2 | 3 | 5,651.2 | 0 |
| TOTAL of the 8 | 6,527 | 5,714 | 113 | 958,456.5 | 149.43 | 4.16 | 401.6 | 1,169 | 851,763.5 | 113 |
| TOTAL of the 7 left-out | 8,117 | 7,233 | 387 | 822,185.6 | 106.36 | 15.03 | 283.0 | 1,743 | 641,896.8 | 387 |
| TOTAL of the 15 (each ticket once) | 14,644 | 12,542 | 500 | 1,780,642.1 | 125.89 | 6.29 | 308.8 | 2,912 | 1,493,660.3 | 500 |

### 2b. Counted under every issue it fits

(a ticket that fits two issues is in both rows; the TOTAL rows count each ticket once; 'TOTAL of the 7 left-out' here counts every ticket that fits at least one of the 7, also when it fits one of the 8)

**whole period W05-W43**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 7,374 | 6,247 | 135 | 677,262.3 | 93.56 | 1.40 | 256.8 | 1,071 | 563,517.3 | 118 |
| Driver reinstall | 2,175 | 1,906 | 53 | 189,845.4 | 89.47 | 1.01 | 165.8 | 210 | 163,387.1 | 49 |
| Wi-Fi | 1,299 | 1,184 | 40 | 147,491.1 | 117.15 | 3.84 | 275.8 | 200 | 119,463.8 | 36 |
| Disk space / storage | 1,768 | 1,345 | 18 | 130,270.3 | 74.44 | 8.80 | 178.6 | 216 | 94,604.2 | 12 |
| Freezing / hanging | 1,698 | 1,558 | 65 | 186,078.1 | 113.95 | 5.78 | 338.4 | 292 | 154,851.2 | 50 |
| Crash / blue screen / restart | 1,431 | 1,341 | 57 | 278,508.2 | 202.70 | 24.02 | 514.1 | 379 | 251,196.0 | 54 |
| Boot / power | 1,301 | 1,111 | 45 | 142,169.9 | 113.19 | 1.45 | 221.3 | 161 | 124,021.7 | 37 |
| Battery / charger | 339 | 299 | 23 | 25,850.5 | 81.81 | 0.56 | 118.8 | 25 | 23,156.7 | 20 |
| PC whole-unit / hardware replacement | 6,209 | 5,985 | 247 | 1,017,053.2 | 170.59 | 153.90 | 321.4 | 2,608 | 738,685.2 | 157 |
| Monitor / display / screen | 4,823 | 4,298 | 253 | 278,440.0 | 60.93 | 2.56 | 139.5 | 384 | 205,779.9 | 225 |
| Network connectivity | 4,275 | 3,887 | 39 | 203,870.4 | 48.13 | 0.53 | 104.6 | 305 | 161,837.3 | 36 |
| Component failure | 3,627 | 3,341 | 6 | 125,407.2 | 34.63 | 0.87 | 65.9 | 177 | 93,506.4 | 6 |
| PC offline | 2,996 | 2,538 | 415 | 89,789.2 | 34.79 | 6.73 | 95.9 | 110 | 33,341.4 | 410 |
| Windows OS issue | 1,740 | 1,612 | 39 | 166,230.5 | 97.73 | 18.53 | 266.3 | 361 | 130,572.3 | 30 |
| Memory (RAM) | 55 | 54 | 5 | 10,373.7 | 207.47 | 21.44 | 565.8 | 13 | 9,619.6 | 4 |
| TOTAL of the 8 (distinct tickets) | 15,164 | 12,293 | 371 | 1,515,943.9 | 102.48 | 2.15 | 241.8 | 2,163 | 1,273,687.5 | 320 |
| TOTAL of the 7 left-out (distinct tickets) | 21,849 | 18,697 | 996 | 1,830,708.0 | 87.79 | 5.15 | 235.4 | 3,843 | 1,332,287.9 | 862 |
| TOTAL of the 15 (each ticket once) | 34,386 | 27,520 | 1,328 | 3,096,742.4 | 93.68 | 3.66 | 235.8 | 5,559 | 2,397,042.7 | 1,152 |

**train W22-W31**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 2,129 | 1,914 | 14 | 156,639.6 | 74.06 | 1.16 | 214.3 | 278 | 124,337.6 | 14 |
| Driver reinstall | 969 | 872 | 5 | 46,245.4 | 47.97 | 0.82 | 123.1 | 65 | 32,635.8 | 5 |
| Wi-Fi | 690 | 630 | 8 | 41,030.5 | 60.16 | 2.43 | 156.1 | 61 | 24,756.9 | 8 |
| Disk space / storage | 540 | 477 | 3 | 39,591.5 | 73.73 | 5.74 | 168.6 | 57 | 30,738.4 | 3 |
| Freezing / hanging | 419 | 402 | 6 | 42,541.6 | 103.01 | 3.82 | 306.2 | 73 | 35,494.8 | 6 |
| Crash / blue screen / restart | 387 | 368 | 9 | 53,613.2 | 141.83 | 24.28 | 384.2 | 87 | 44,576.3 | 9 |
| Boot / power | 359 | 339 | 10 | 28,486.1 | 81.62 | 1.13 | 194.1 | 41 | 24,139.4 | 10 |
| Battery / charger | 93 | 87 | 1 | 1,051.5 | 11.43 | 0.55 | 20.4 | 1 | 179.9 | 1 |
| PC whole-unit / hardware replacement | 1,631 | 1,588 | 23 | 240,869.4 | 149.79 | 147.43 | 269.5 | 600 | 155,535.7 | 23 |
| Monitor / display / screen | 1,240 | 1,146 | 46 | 72,478.6 | 60.70 | 2.20 | 160.7 | 114 | 55,578.9 | 46 |
| Network connectivity | 1,216 | 1,154 | 9 | 46,393.0 | 38.44 | 0.51 | 104.6 | 74 | 33,063.1 | 9 |
| Component failure | 1,136 | 1,085 | 6 | 33,232.1 | 29.41 | 0.88 | 49.4 | 49 | 23,993.6 | 6 |
| PC offline | 753 | 646 | 98 | 27,078.1 | 41.34 | 15.10 | 103.1 | 34 | 10,458.4 | 98 |
| Windows OS issue | 556 | 540 | 5 | 40,944.1 | 74.31 | 3.08 | 218.0 | 88 | 31,133.8 | 5 |
| Memory (RAM) | 15 | 14 | 0 | 1,359.0 | 90.60 | 21.79 | 247.4 | 3 | 1,019.9 | 0 |
| TOTAL of the 8 (distinct tickets) | 4,686 | 4,142 | 49 | 338,571.7 | 73.02 | 1.52 | 191.2 | 555 | 264,195.4 | 49 |
| TOTAL of the 7 left-out (distinct tickets) | 6,050 | 5,496 | 185 | 449,650.7 | 76.67 | 4.14 | 198.8 | 936 | 303,051.5 | 185 |
| TOTAL of the 15 (each ticket once) | 9,927 | 8,667 | 226 | 729,386.6 | 75.19 | 2.58 | 196.1 | 1,385 | 520,500.9 | 226 |

**validation W32-W36**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 799 | 745 | 16 | 45,311.1 | 57.87 | 0.80 | 185.2 | 90 | 32,515.8 | 16 |
| Driver reinstall | 260 | 233 | 15 | 6,727.1 | 27.46 | 0.34 | 22.2 | 15 | 5,788.3 | 15 |
| Wi-Fi | 112 | 105 | 5 | 9,478.2 | 88.58 | 19.38 | 205.9 | 19 | 7,228.4 | 5 |
| Disk space / storage | 207 | 192 | 4 | 10,882.7 | 53.61 | 17.12 | 170.1 | 24 | 5,870.6 | 4 |
| Freezing / hanging | 222 | 212 | 4 | 39,273.9 | 180.16 | 21.34 | 660.2 | 53 | 34,456.7 | 4 |
| Crash / blue screen / restart | 143 | 141 | 7 | 21,543.1 | 158.41 | 44.33 | 494.2 | 49 | 19,087.8 | 7 |
| Boot / power | 178 | 156 | 10 | 9,888.4 | 58.86 | 1.49 | 164.9 | 17 | 6,330.7 | 10 |
| Battery / charger | 39 | 39 | 1 | 1,778.3 | 46.80 | 1.02 | 146.1 | 4 | 1,224.1 | 1 |
| PC whole-unit / hardware replacement | 954 | 931 | 31 | 137,492.3 | 148.96 | 149.49 | 268.3 | 384 | 99,016.3 | 31 |
| Monitor / display / screen | 593 | 553 | 28 | 23,189.3 | 41.04 | 2.70 | 94.9 | 36 | 14,798.8 | 28 |
| Network connectivity | 524 | 500 | 9 | 27,708.5 | 53.80 | 0.56 | 167.6 | 51 | 21,654.3 | 9 |
| Component failure | 601 | 577 | 0 | 13,440.6 | 22.36 | 0.67 | 47.1 | 21 | 8,335.6 | 0 |
| PC offline | 380 | 344 | 47 | 14,805.8 | 44.46 | 16.84 | 106.2 | 14 | 4,868.3 | 47 |
| Windows OS issue | 222 | 212 | 6 | 15,739.0 | 72.87 | 2.98 | 210.5 | 39 | 11,241.4 | 6 |
| Memory (RAM) | 4 | 4 | 0 | 665.6 | 166.39 | 1.78 | 464.1 | 1 | 661.7 | 0 |
| TOTAL of the 8 (distinct tickets) | 1,798 | 1,629 | 57 | 131,373.7 | 75.46 | 1.42 | 213.8 | 243 | 102,570.0 | 57 |
| TOTAL of the 7 left-out (distinct tickets) | 2,967 | 2,745 | 120 | 225,521.2 | 79.21 | 5.72 | 219.9 | 532 | 156,260.6 | 120 |
| TOTAL of the 15 (each ticket once) | 4,455 | 4,027 | 171 | 338,954.4 | 79.12 | 3.67 | 219.9 | 737 | 245,765.1 | 171 |

**test W37-W41**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 935 | 885 | 51 | 40,866.5 | 46.23 | 0.95 | 170.8 | 98 | 27,389.3 | 51 |
| Driver reinstall | 150 | 145 | 3 | 5,340.2 | 36.33 | 0.84 | 159.6 | 15 | 4,177.4 | 3 |
| Wi-Fi | 88 | 86 | 3 | 5,477.2 | 64.44 | 4.62 | 203.4 | 13 | 3,701.3 | 3 |
| Disk space / storage | 213 | 195 | 3 | 11,038.3 | 52.56 | 14.71 | 168.4 | 22 | 6,241.2 | 3 |
| Freezing / hanging | 244 | 233 | 30 | 13,144.8 | 61.42 | 13.09 | 178.3 | 25 | 7,468.2 | 30 |
| Crash / blue screen / restart | 127 | 126 | 12 | 11,106.2 | 96.58 | 23.51 | 279.2 | 33 | 9,342.9 | 12 |
| Boot / power | 148 | 122 | 9 | 7,702.8 | 55.42 | 2.86 | 199.9 | 19 | 5,645.7 | 9 |
| Battery / charger | 32 | 29 | 3 | 311.5 | 10.74 | 0.61 | 20.3 | 1 | 199.6 | 3 |
| PC whole-unit / hardware replacement | 836 | 823 | 26 | 103,624.6 | 127.93 | 136.53 | 223.2 | 234 | 55,724.9 | 26 |
| Monitor / display / screen | 616 | 564 | 42 | 20,651.5 | 35.98 | 2.25 | 121.5 | 39 | 11,975.5 | 42 |
| Network connectivity | 559 | 534 | 6 | 13,961.7 | 25.25 | 0.46 | 72.6 | 30 | 8,964.5 | 6 |
| Component failure | 521 | 506 | 0 | 9,585.5 | 18.40 | 0.60 | 41.4 | 13 | 5,017.9 | 0 |
| PC offline | 406 | 370 | 47 | 9,539.7 | 26.57 | 3.62 | 86.3 | 11 | 2,628.0 | 47 |
| Windows OS issue | 259 | 252 | 9 | 16,234.0 | 64.94 | 2.22 | 189.8 | 39 | 10,668.2 | 9 |
| Memory (RAM) | 7 | 7 | 3 | 1,098.0 | 274.51 | 171.92 | 625.8 | 2 | 1,087.2 | 3 |
| TOTAL of the 8 (distinct tickets) | 1,709 | 1,572 | 87 | 81,717.3 | 50.38 | 1.76 | 174.5 | 194 | 54,782.7 | 87 |
| TOTAL of the 7 left-out (distinct tickets) | 2,936 | 2,707 | 131 | 169,360.0 | 60.38 | 2.69 | 175.0 | 359 | 93,524.8 | 131 |
| TOTAL of the 15 (each ticket once) | 4,302 | 3,888 | 213 | 230,832.3 | 56.45 | 2.31 | 174.2 | 506 | 133,581.2 | 213 |

**live W42-W43**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 229 | 218 | 22 | 3,116.5 | 15.06 | 0.41 | 69.7 | 0 | 0.0 | 5 |
| Driver reinstall | 46 | 45 | 5 | 303.8 | 7.41 | 0.33 | 4.1 | 0 | 0.0 | 1 |
| Wi-Fi | 18 | 18 | 5 | 215.7 | 16.59 | 1.01 | 66.9 | 0 | 0.0 | 1 |
| Disk space / storage | 49 | 48 | 6 | 969.8 | 22.55 | 7.72 | 65.0 | 0 | 0.0 | 0 |
| Freezing / hanging | 55 | 53 | 19 | 1,032.6 | 28.68 | 3.73 | 94.9 | 0 | 0.0 | 4 |
| Crash / blue screen / restart | 24 | 24 | 6 | 306.1 | 17.00 | 1.69 | 50.1 | 0 | 0.0 | 3 |
| Boot / power | 54 | 49 | 11 | 766.1 | 17.82 | 1.50 | 49.6 | 2 | 375.9 | 3 |
| Battery / charger | 15 | 15 | 3 | 14.1 | 1.18 | 0.43 | 2.5 | 0 | 0.0 | 0 |
| PC whole-unit / hardware replacement | 222 | 219 | 105 | 7,862.2 | 67.20 | 3.32 | 169.2 | 14 | 2,582.7 | 15 |
| Monitor / display / screen | 181 | 171 | 36 | 1,371.1 | 9.46 | 1.72 | 25.0 | 0 | 0.0 | 8 |
| Network connectivity | 131 | 129 | 3 | 754.9 | 5.90 | 0.41 | 21.9 | 0 | 0.0 | 0 |
| Component failure | 145 | 142 | 0 | 769.4 | 5.31 | 0.65 | 4.8 | 1 | 189.0 | 0 |
| PC offline | 41 | 40 | 9 | 475.7 | 14.87 | 8.38 | 51.7 | 0 | 0.0 | 4 |
| Windows OS issue | 63 | 62 | 11 | 1,296.2 | 24.93 | 1.38 | 95.8 | 2 | 387.4 | 2 |
| Memory (RAM) | 3 | 3 | 2 | 0.5 | 0.52 | 0.52 | 0.5 | 0 | 0.0 | 1 |
| TOTAL of the 8 (distinct tickets) | 444 | 421 | 65 | 5,824.6 | 15.37 | 0.75 | 55.0 | 2 | 375.9 | 14 |
| TOTAL of the 7 left-out (distinct tickets) | 714 | 683 | 164 | 12,075.4 | 21.96 | 0.95 | 95.1 | 17 | 3,159.1 | 30 |
| TOTAL of the 15 (each ticket once) | 1,058 | 990 | 218 | 16,926.9 | 20.15 | 0.89 | 83.9 | 19 | 3,535.1 | 42 |

**W05-W21 (before the blocks)**

| issue | tickets | distinct PCs | no resolved time | total hours | mean h | median h | 90th pct h | over 7 days (resolved) | hours of those | no resolved time, open over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 3,282 | 2,974 | 32 | 431,328.6 | 132.72 | 3.44 | 402.4 | 605 | 379,274.5 | 32 |
| Driver reinstall | 750 | 678 | 25 | 131,228.9 | 181.01 | 7.32 | 400.8 | 115 | 120,785.5 | 25 |
| Wi-Fi | 391 | 368 | 19 | 91,289.6 | 245.40 | 26.77 | 816.6 | 107 | 83,777.3 | 19 |
| Disk space / storage | 759 | 662 | 2 | 67,788.1 | 89.55 | 16.71 | 196.4 | 113 | 51,754.0 | 2 |
| Freezing / hanging | 758 | 713 | 6 | 90,085.2 | 119.79 | 3.57 | 376.9 | 141 | 77,431.6 | 6 |
| Crash / blue screen / restart | 750 | 702 | 23 | 191,939.7 | 264.02 | 23.19 | 774.2 | 210 | 178,189.1 | 23 |
| Boot / power | 562 | 472 | 5 | 95,326.4 | 171.14 | 1.61 | 350.0 | 82 | 87,529.9 | 5 |
| Battery / charger | 160 | 137 | 15 | 22,695.1 | 156.52 | 0.53 | 311.5 | 19 | 21,553.1 | 15 |
| PC whole-unit / hardware replacement | 2,566 | 2,486 | 62 | 527,204.7 | 210.55 | 172.66 | 406.8 | 1,376 | 425,825.6 | 62 |
| Monitor / display / screen | 2,193 | 2,011 | 101 | 160,749.6 | 76.84 | 3.08 | 151.4 | 195 | 123,426.7 | 101 |
| Network connectivity | 1,845 | 1,714 | 12 | 115,052.3 | 62.77 | 0.56 | 116.6 | 150 | 98,155.4 | 12 |
| Component failure | 1,224 | 1,148 | 0 | 68,379.6 | 55.87 | 1.12 | 120.5 | 93 | 55,970.3 | 0 |
| PC offline | 1,416 | 1,236 | 214 | 37,890.0 | 31.52 | 4.72 | 81.3 | 51 | 15,386.7 | 214 |
| Windows OS issue | 640 | 608 | 8 | 92,017.1 | 145.60 | 47.28 | 380.4 | 193 | 77,141.5 | 8 |
| Memory (RAM) | 26 | 26 | 0 | 7,250.5 | 278.87 | 22.21 | 647.3 | 7 | 6,850.7 | 0 |
| TOTAL of the 8 (distinct tickets) | 6,527 | 5,714 | 113 | 958,456.5 | 149.43 | 4.16 | 401.6 | 1,169 | 851,763.5 | 113 |
| TOTAL of the 7 left-out (distinct tickets) | 9,182 | 8,140 | 396 | 974,100.8 | 110.87 | 12.06 | 288.5 | 1,999 | 776,291.8 | 396 |
| TOTAL of the 15 (each ticket once) | 14,644 | 12,542 | 500 | 1,780,642.1 | 125.89 | 6.29 | 308.8 | 2,912 | 1,493,660.3 | 500 |

## 3. Do the totals add up?

All checks are run by the script and it stops if one is different. Result:

| check | result | detail |
|---|---|---|
| tickets: all = tied + not tied | equal | 3,998,450 = 141,739 + 3,856,711 |
| tickets: tied = after conflicts + conflicts | equal | 141,739 = 140,032 + 1,707 |
| tickets: after conflicts = P + no reading | equal | 140,032 = 131,689 + 8,343 |
| hours: step a = step b + removed set | equal | 485,646,906.29 = 10,184,204.34 + 475,462,701.95 |
| tickets with a resolved time: step a = step b + removed set | equal |  |
| hours: step b = step c + removed set | equal | 10,184,204.34 = 10,043,247.64 + 140,956.70 |
| tickets with a resolved time: step b = step c + removed set | equal |  |
| hours: step c = step d + removed set | equal | 10,043,247.64 = 9,594,701.23 + 448,546.41 |
| tickets with a resolved time: step c = step d + removed set | equal |  |
| P: (i) + (ii) + (iii) = P, tickets | equal | 34,386 + 83,047 + 14,256 = 131,689 |
| P: (i) + (ii) + (iii) = P, hours | equal |  |
| P: (i) + (ii) + (iii) = P, tickets without a resolved time | equal |  |
| (i) = the 8 + the 7 left-out (tickets not in the 8), tickets and hours | equal | 15,164 + 19,222 = 34,386 |
| the 15 issues, each ticket once, add up to (i) | equal |  |
| the 8 issues, each ticket once, add up to 'the 8' | equal | = 15,164 (target tickets of population_counts.json) |
| every ticket of the 8 and the 7 is in exactly one 'once' row | equal |  |
| per issue (once): whole period = W05-W21 + the four blocks, tickets | equal | 34,386 = 34,386 |
| per issue (once): whole period = W05-W21 + the four blocks, hours | equal |  |
| per issue (once): whole period W05-W43: rows add up to TOTAL of the 8 | equal |  |
| per issue (once): whole period W05-W43: rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (once): train W22-W31: rows add up to TOTAL of the 8 | equal |  |
| per issue (once): train W22-W31: rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (once): validation W32-W36: rows add up to TOTAL of the 8 | equal |  |
| per issue (once): validation W32-W36: rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (once): test W37-W41: rows add up to TOTAL of the 8 | equal |  |
| per issue (once): test W37-W41: rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (once): live W42-W43: rows add up to TOTAL of the 8 | equal |  |
| per issue (once): live W42-W43: rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (once): W05-W21 (before the blocks): rows add up to TOTAL of the 8 | equal |  |
| per issue (once): W05-W21 (before the blocks): rows add up to TOTAL of the 7 left-out | equal |  |
| per issue (every issue it fits): whole period = W05-W21 + the four blocks, tickets | equal | 34,386 = 34,386 |
| per issue (every issue it fits): whole period = W05-W21 + the four blocks, hours | equal |  |
| per issue, whole period W05-W43 (31 Jan - 28 Oct) = funnel (i), tickets and hours | equal | 34,386 tickets, 3,096,742.38 h |
| W05-W43 windows cover the whole funnel period | equal | first ticket 2026-01-31 23:32:13, Saturday of W05 2026-01-31, last timestamp 2026-10-28 10:36:51 |
| tickets with no resolved time: no hours and not in the mean | equal |  |
| the 8 issues, each ticket once, train W22-W31: equal to the refreshed ISSUE_B_TICKET_HOURS (tickets, no resolved time, hours, median, 90th percentile, over 7 days) | equal | 4,686 tickets, 338,571.7 h, 555 over 7 days |
| the 8 issues, each ticket once, validation W32-W36: equal to the refreshed ISSUE_B_TICKET_HOURS (tickets, no resolved time, hours, median, 90th percentile, over 7 days) | equal | 1,798 tickets, 131,373.7 h, 243 over 7 days |
| the 8 issues, each ticket once, test W37-W41: equal to the refreshed ISSUE_B_TICKET_HOURS (tickets, no resolved time, hours, median, 90th percentile, over 7 days) | equal | 1,709 tickets, 81,717.3 h, 194 over 7 days |
| the 8 issues, each ticket once, live W42-W43: equal to the refreshed ISSUE_B_TICKET_HOURS (tickets, no resolved time, hours, median, 90th percentile, over 7 days) | equal | 444 tickets, 5,824.6 h, 2 over 7 days |

Reading of the checks: from step a to step d every removed ticket is accounted for, in tickets, in tickets with a resolved time and in hours; (i), (ii) and (iii) add up to P and the 8 and the 7 left-out issues to (i); the per-issue tables (each ticket once) add up to the group totals, the four blocks plus W05-W21 add up to the whole period, and the whole period equals the funnel line (i). The 8 issues alone equal the 'target tickets' of the refreshed population counts, and the issue flags of this script equal the flags stored in P.parquet for every ticket and every one of the 15 issues.

