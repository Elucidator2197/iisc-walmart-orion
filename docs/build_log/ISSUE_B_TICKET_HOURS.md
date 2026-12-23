# Issue B: tickets and hours per block and issue, one definition

Written for the project team. Produced by `src/ew/issue_b/ticket_hours.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text). CSV with every cell: docs/build_log/ISSUE_B_TICKET_HOURS.csv.

## Definition (the same for all blocks)

- **Tickets** = population P tickets of the 8 issues (14,984 in all, opened 2026-02-01 to 2026-10-24). **Block** = the block of the Saturday window the ticket opens in (window = from Saturday S up to S+7 days; S of W22 = 2026-05-30, W31 = 2026-08-01, W32 = 2026-08-08, W36 = 2026-09-05, W37 = 2026-09-12, W41 = 2026-10-10, W42 = 2026-10-17, W43 = 2026-10-24); tickets opened before the W22 Saturday (6,527) or after the W43 window (0) are in no block. Train = W22-W31 (the purged W30-W31 windows are included here: this is a count of tickets, not a training set), validation W32-W36, test W37-W41, live W42-W43.
- **Each ticket once** = counted under the first of its issues in training-block order (Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger), as in ISSUE_B_RAW_COUNTS.md; the **by-issue version** counts a ticket that fits two or more issues in each of them (the rows then add up to more than the total).
- **Hours** = resolved_at minus opened_at in hours; a ticket with no resolved time, or an unusable one (negative, opened before 2026 or resolved after 25 Oct 2026), is left out of hours (not counted as 0) and counted in its own columns. Caps: 7 days = 168 h, 2 days = 48 h, 1 day = 24 h. Median and 90th percentile are of the uncapped hours of the tickets that have hours.
- **Scorable** = the PC is a Windows registry PC (registry population) and has 7 or more days of readings in the 43-day window ending 3 days before S. This is checked for the train and validation blocks; for test and live only the registry part is checked (no readings of W37 onward are read), so their 'scorable' cell is not computed and the registry-PC split is shown instead.

## Table 1. Tickets and hours per block and issue

### 1a. Each ticket once (first issue in training-block order)

| block | issue | tickets | no resolved time | resolved time unusable | scorable | not a Windows registry PC | under 7 days of readings | readiness not computed | hours, uncapped | hours, 7 days | hours, 2 days | hours, 1 day | median h | 90th pct h | over 24 h | over 7 days | flag (under 30) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | Slow / unresponsive | 2,129 | 14 | 0 | 1,629 | 426 | 74 | 0 | 156,639.6 | 79,006.0 | 30,993.9 | 17,514.3 | 1.160 | 214.3 | 616 | 278 | no |
| train W22-W31 | Freezing / hanging | 260 | 2 | 0 | 128 | 127 | 5 | 0 | 21,912.7 | 8,609.2 | 3,540.9 | 2,131.8 | 0.904 | 217.0 | 60 | 34 | no |
| train W22-W31 | Crash / blue screen / restart | 263 | 7 | 0 | 182 | 62 | 19 | 0 | 39,604.2 | 17,395.1 | 6,900.7 | 3,890.6 | 30.0 | 409.4 | 142 | 64 | no |
| train W22-W31 | Boot / power | 311 | 10 | 0 | 186 | 114 | 11 | 0 | 24,681.7 | 9,412.1 | 3,820.3 | 2,267.2 | 1.097 | 170.7 | 76 | 33 | no |
| train W22-W31 | Disk space / storage | 451 | 3 | 0 | 363 | 81 | 7 | 0 | 25,931.5 | 14,257.3 | 7,323.5 | 4,831.7 | 6.099 | 147.7 | 137 | 44 | no |
| train W22-W31 | Driver reinstall | 910 | 5 | 0 | 815 | 12 | 83 | 0 | 45,151.4 | 23,527.7 | 10,483.4 | 6,394.4 | 0.891 | 124.3 | 193 | 63 | no |
| train W22-W31 | Wi-Fi | 278 | 7 | 0 | 195 | 70 | 13 | 0 | 23,640.4 | 14,410.6 | 5,953.2 | 3,363.5 | 8.555 | 175.1 | 124 | 38 | no |
| train W22-W31 | Battery / charger | 84 | 1 | 0 | 52 | 31 | 1 | 0 | 1,010.3 | 998.4 | 516.5 | 345.6 | 0.567 | 22.8 | 8 | 1 | no |
| train W22-W31 | TOTAL of the 8 (each ticket once) | 4,686 | 49 | 0 | 3,550 | 923 | 213 | 0 | 338,571.7 | 167,616.3 | 69,532.4 | 40,739.2 | 1.519 | 191.2 | 1,356 | 555 | no |
| validation W32-W36 | Slow / unresponsive | 787 | 41 | 0 | 624 | 135 | 28 | 0 | 32,194.2 | 21,747.8 | 9,421.1 | 5,520.2 | 0.679 | 147.8 | 185 | 62 | no |
| validation W32-W36 | Freezing / hanging | 155 | 11 | 0 | 102 | 52 | 1 | 0 | 27,666.0 | 7,777.6 | 3,134.9 | 1,871.8 | 19.7 | 1,014.5 | 59 | 32 | no |
| validation W32-W36 | Crash / blue screen / restart | 108 | 12 | 0 | 74 | 27 | 7 | 0 | 16,574.7 | 7,869.5 | 2,810.8 | 1,533.1 | 56.9 | 559.8 | 60 | 37 | no |
| validation W32-W36 | Boot / power | 160 | 16 | 0 | 78 | 78 | 4 | 0 | 7,945.0 | 5,299.7 | 2,380.7 | 1,408.5 | 1.892 | 148.2 | 47 | 13 | no |
| validation W32-W36 | Disk space / storage | 195 | 5 | 0 | 164 | 28 | 3 | 0 | 9,727.0 | 8,114.1 | 4,120.9 | 2,526.3 | 16.9 | 169.8 | 80 | 22 | no |
| validation W32-W36 | Driver reinstall | 252 | 21 | 0 | 225 | 5 | 22 | 0 | 4,655.5 | 2,498.4 | 1,027.9 | 673.6 | 0.317 | 12.9 | 16 | 10 | no |
| validation W32-W36 | Wi-Fi | 95 | 10 | 0 | 57 | 31 | 7 | 0 | 5,670.9 | 3,957.3 | 1,805.2 | 1,131.5 | 19.4 | 191.8 | 35 | 13 | no |
| validation W32-W36 | Battery / charger | 35 | 3 | 0 | 21 | 13 | 1 | 0 | 565.5 | 519.7 | 274.5 | 177.0 | 0.571 | 47.2 | 5 | 1 | no |
| validation W32-W36 | TOTAL of the 8 (each ticket once) | 1,787 | 119 | 0 | 1,345 | 369 | 73 | 0 | 104,998.9 | 57,784.1 | 24,975.9 | 14,841.9 | 1.101 | 175.8 | 487 | 190 | no |
| test W37-W41 | Slow / unresponsive | 923 | 60 | 0 | 0 | 181 | 0 | 742 | 31,940.7 | 26,367.0 | 11,428.8 | 6,815.0 | 0.881 | 159.9 | 231 | 77 | no |
| test W37-W41 | Freezing / hanging | 121 | 11 | 0 | 0 | 41 | 0 | 80 | 4,875.8 | 4,463.7 | 2,452.0 | 1,425.6 | 17.5 | 109.0 | 48 | 7 | no |
| test W37-W41 | Crash / blue screen / restart | 70 | 13 | 0 | 0 | 24 | 0 | 46 | 4,396.5 | 3,595.0 | 1,473.9 | 862.6 | 24.5 | 221.6 | 29 | 15 | no |
| test W37-W41 | Boot / power | 132 | 12 | 0 | 0 | 57 | 0 | 75 | 5,884.5 | 4,535.9 | 2,026.6 | 1,255.5 | 3.338 | 192.7 | 37 | 16 | no |
| test W37-W41 | Disk space / storage | 204 | 6 | 0 | 0 | 19 | 0 | 185 | 8,796.9 | 7,220.8 | 3,802.0 | 2,505.6 | 9.975 | 146.2 | 75 | 16 | no |
| test W37-W41 | Driver reinstall | 140 | 5 | 0 | 0 | 2 | 0 | 138 | 4,215.1 | 3,229.6 | 1,312.5 | 803.7 | 0.807 | 150.5 | 23 | 13 | no |
| test W37-W41 | Wi-Fi | 77 | 3 | 0 | 0 | 35 | 0 | 42 | 4,698.9 | 3,530.2 | 1,374.0 | 793.2 | 4.783 | 204.9 | 26 | 12 | no |
| test W37-W41 | Battery / charger | 29 | 3 | 0 | 0 | 9 | 0 | 20 | 109.4 | 109.4 | 109.4 | 90.4 | 0.588 | 12.1 | 2 | 0 | yes |
| test W37-W41 | TOTAL of the 8 (each ticket once) | 1,696 | 113 | 0 | 0 | 368 | 0 | 1,328 | 64,917.7 | 53,051.5 | 23,979.1 | 14,551.6 | 1.564 | 167.2 | 471 | 156 | no |
| live W42-W43 | Slow / unresponsive | 146 | 23 | 0 | 0 | 28 | 0 | 118 | 1,037.2 | 1,037.2 | 784.3 | 487.5 | 0.424 | 38.1 | 14 | 0 | no |
| live W42-W43 | Freezing / hanging | 18 | 8 | 0 | 0 | 7 | 0 | 11 | 88.1 | 88.1 | 88.1 | 66.3 | 4.038 | 17.3 | 1 | 0 | yes |
| live W42-W43 | Crash / blue screen / restart | 14 | 5 | 0 | 0 | 7 | 0 | 7 | 194.5 | 194.5 | 190.0 | 122.7 | 20.9 | 50.0 | 3 | 0 | yes |
| live W42-W43 | Boot / power | 29 | 9 | 0 | 0 | 11 | 0 | 18 | 85.6 | 85.6 | 82.2 | 58.2 | 0.784 | 6.528 | 1 | 0 | yes |
| live W42-W43 | Disk space / storage | 38 | 7 | 0 | 0 | 3 | 0 | 35 | 543.2 | 543.2 | 458.5 | 374.5 | 7.469 | 33.7 | 8 | 0 | no |
| live W42-W43 | Driver reinstall | 25 | 4 | 0 | 0 | 1 | 0 | 24 | 218.0 | 218.0 | 135.1 | 85.2 | 0.491 | 26.4 | 3 | 0 | yes |
| live W42-W43 | Wi-Fi | 10 | 4 | 0 | 0 | 4 | 0 | 6 | 33.9 | 33.9 | 33.9 | 33.9 | 1.711 | 15.0 | 0 | 0 | yes |
| live W42-W43 | Battery / charger | 8 | 0 | 0 | 0 | 1 | 0 | 7 | 11.5 | 11.5 | 11.5 | 11.5 | 0.485 | 3.550 | 0 | 0 | yes |
| live W42-W43 | TOTAL of the 8 (each ticket once) | 288 | 60 | 0 | 0 | 62 | 0 | 226 | 2,212.1 | 2,212.1 | 1,783.4 | 1,239.7 | 0.764 | 36.0 | 30 | 0 | no |

### 1b. By issue (a two-issue ticket in both issues; the TOTAL row counts each ticket once)

| block | issue | tickets | no resolved time | resolved time unusable | scorable | not a Windows registry PC | under 7 days of readings | readiness not computed | hours, uncapped | hours, 7 days | hours, 2 days | hours, 1 day | median h | 90th pct h | over 24 h | over 7 days | flag (under 30) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | Slow / unresponsive | 2,129 | 14 | 0 | 1,629 | 426 | 74 | 0 | 156,639.6 | 79,006.0 | 30,993.9 | 17,514.3 | 1.160 | 214.3 | 616 | 278 | no |
| train W22-W31 | Freezing / hanging | 419 | 6 | 0 | 268 | 143 | 8 | 0 | 42,541.6 | 19,310.9 | 7,649.1 | 4,423.2 | 3.817 | 306.2 | 142 | 73 | no |
| train W22-W31 | Crash / blue screen / restart | 387 | 9 | 0 | 281 | 81 | 25 | 0 | 53,613.2 | 23,652.9 | 9,257.5 | 5,209.2 | 24.3 | 384.2 | 190 | 87 | no |
| train W22-W31 | Boot / power | 359 | 10 | 0 | 227 | 119 | 13 | 0 | 28,486.1 | 11,234.7 | 4,564.9 | 2,693.9 | 1.129 | 194.1 | 91 | 41 | no |
| train W22-W31 | Disk space / storage | 540 | 3 | 0 | 392 | 140 | 8 | 0 | 39,591.5 | 18,429.1 | 9,018.3 | 5,796.9 | 5.742 | 168.6 | 170 | 57 | no |
| train W22-W31 | Driver reinstall | 969 | 5 | 0 | 870 | 12 | 87 | 0 | 46,245.4 | 24,529.6 | 10,970.6 | 6,665.5 | 0.820 | 123.1 | 202 | 65 | no |
| train W22-W31 | Wi-Fi | 690 | 8 | 0 | 588 | 75 | 27 | 0 | 41,030.5 | 26,521.6 | 11,547.5 | 6,685.7 | 2.427 | 156.1 | 231 | 61 | no |
| train W22-W31 | Battery / charger | 93 | 1 | 0 | 55 | 37 | 1 | 0 | 1,051.5 | 1,039.6 | 557.7 | 386.8 | 0.552 | 20.4 | 8 | 1 | no |
| train W22-W31 | TOTAL of the 8 (each ticket once) | 4,686 | 49 | 0 | 3,550 | 923 | 213 | 0 | 338,571.7 | 167,616.3 | 69,532.4 | 40,739.2 | 1.519 | 191.2 | 1,356 | 555 | no |
| validation W32-W36 | Slow / unresponsive | 787 | 41 | 0 | 624 | 135 | 28 | 0 | 32,194.2 | 21,747.8 | 9,421.1 | 5,520.2 | 0.679 | 147.8 | 185 | 62 | no |
| validation W32-W36 | Freezing / hanging | 227 | 23 | 0 | 159 | 64 | 4 | 0 | 33,520.2 | 11,437.3 | 4,638.3 | 2,756.5 | 20.3 | 648.8 | 89 | 42 | no |
| validation W32-W36 | Crash / blue screen / restart | 143 | 18 | 0 | 106 | 29 | 8 | 0 | 17,854.7 | 8,929.7 | 3,192.1 | 1,750.8 | 26.2 | 467.2 | 67 | 41 | no |
| validation W32-W36 | Boot / power | 180 | 16 | 0 | 95 | 81 | 4 | 0 | 8,664.8 | 5,714.7 | 2,531.7 | 1,487.5 | 1.271 | 148.2 | 50 | 15 | no |
| validation W32-W36 | Disk space / storage | 204 | 5 | 0 | 171 | 30 | 3 | 0 | 10,181.9 | 8,544.1 | 4,289.7 | 2,623.2 | 15.9 | 169.8 | 83 | 23 | no |
| validation W32-W36 | Driver reinstall | 261 | 21 | 0 | 234 | 5 | 22 | 0 | 4,660.2 | 2,503.1 | 1,032.6 | 678.3 | 0.323 | 10.0 | 16 | 10 | no |
| validation W32-W36 | Wi-Fi | 112 | 12 | 0 | 70 | 33 | 9 | 0 | 6,225.6 | 4,418.5 | 1,995.3 | 1,241.0 | 12.6 | 188.2 | 39 | 14 | no |
| validation W32-W36 | Battery / charger | 39 | 3 | 0 | 23 | 14 | 2 | 0 | 1,088.6 | 890.2 | 465.7 | 273.0 | 0.728 | 101.7 | 9 | 2 | no |
| validation W32-W36 | TOTAL of the 8 (each ticket once) | 1,787 | 119 | 0 | 1,345 | 369 | 73 | 0 | 104,998.9 | 57,784.1 | 24,975.9 | 14,841.9 | 1.101 | 175.8 | 487 | 190 | no |
| test W37-W41 | Slow / unresponsive | 923 | 60 | 0 | 0 | 181 | 0 | 742 | 31,940.7 | 26,367.0 | 11,428.8 | 6,815.0 | 0.881 | 159.9 | 231 | 77 | no |
| test W37-W41 | Freezing / hanging | 245 | 38 | 0 | 0 | 52 | 0 | 193 | 10,228.4 | 8,679.1 | 4,244.9 | 2,498.6 | 11.7 | 160.3 | 83 | 18 | no |
| test W37-W41 | Crash / blue screen / restart | 126 | 19 | 0 | 0 | 31 | 0 | 95 | 7,945.6 | 6,107.7 | 2,430.9 | 1,424.9 | 22.3 | 230.9 | 49 | 26 | no |
| test W37-W41 | Boot / power | 149 | 14 | 0 | 0 | 60 | 0 | 89 | 6,070.7 | 4,722.0 | 2,131.1 | 1,312.0 | 2.789 | 172.9 | 39 | 16 | no |
| test W37-W41 | Disk space / storage | 212 | 6 | 0 | 0 | 23 | 0 | 189 | 9,633.2 | 7,821.1 | 4,045.5 | 2,629.0 | 10.8 | 155.8 | 80 | 18 | no |
| test W37-W41 | Driver reinstall | 150 | 5 | 0 | 0 | 2 | 0 | 148 | 4,332.2 | 3,346.7 | 1,372.6 | 839.8 | 0.826 | 130.5 | 24 | 13 | no |
| test W37-W41 | Wi-Fi | 88 | 3 | 0 | 0 | 37 | 0 | 51 | 5,477.2 | 3,959.9 | 1,579.4 | 926.7 | 4.616 | 203.4 | 30 | 13 | no |
| test W37-W41 | Battery / charger | 32 | 3 | 0 | 0 | 10 | 0 | 22 | 311.5 | 279.9 | 159.9 | 116.9 | 0.607 | 20.3 | 3 | 1 | no |
| test W37-W41 | TOTAL of the 8 (each ticket once) | 1,696 | 113 | 0 | 0 | 368 | 0 | 1,328 | 64,917.7 | 53,051.5 | 23,979.1 | 14,551.6 | 1.564 | 167.2 | 471 | 156 | no |
| live W42-W43 | Slow / unresponsive | 146 | 23 | 0 | 0 | 28 | 0 | 118 | 1,037.2 | 1,037.2 | 784.3 | 487.5 | 0.424 | 38.1 | 14 | 0 | no |
| live W42-W43 | Freezing / hanging | 39 | 21 | 0 | 0 | 11 | 0 | 28 | 255.7 | 255.7 | 194.5 | 124.8 | 2.427 | 51.0 | 3 | 0 | no |
| live W42-W43 | Crash / blue screen / restart | 19 | 6 | 0 | 0 | 8 | 0 | 11 | 195.1 | 195.1 | 190.5 | 123.3 | 2.097 | 48.5 | 3 | 0 | yes |
| live W42-W43 | Boot / power | 30 | 10 | 0 | 0 | 11 | 0 | 19 | 85.6 | 85.6 | 82.2 | 58.2 | 0.784 | 6.528 | 1 | 0 | no |
| live W42-W43 | Disk space / storage | 38 | 7 | 0 | 0 | 3 | 0 | 35 | 543.2 | 543.2 | 458.5 | 374.5 | 7.469 | 33.7 | 8 | 0 | no |
| live W42-W43 | Driver reinstall | 29 | 4 | 0 | 0 | 1 | 0 | 28 | 222.1 | 222.1 | 139.2 | 89.3 | 0.491 | 17.5 | 3 | 0 | yes |
| live W42-W43 | Wi-Fi | 12 | 4 | 0 | 0 | 4 | 0 | 8 | 34.9 | 34.9 | 34.9 | 34.9 | 0.983 | 11.7 | 0 | 0 | yes |
| live W42-W43 | Battery / charger | 9 | 1 | 0 | 0 | 2 | 0 | 7 | 11.5 | 11.5 | 11.5 | 11.5 | 0.485 | 3.550 | 0 | 0 | yes |
| live W42-W43 | TOTAL of the 8 (each ticket once) | 288 | 60 | 0 | 0 | 62 | 0 | 226 | 2,212.1 | 2,212.1 | 1,783.4 | 1,239.7 | 0.764 | 36.0 | 30 | 0 | no |

**Flags (under 30 tickets).** By issue: live W42-W43 / Crash / blue screen / restart (19), live W42-W43 / Driver reinstall (29), live W42-W43 / Wi-Fi (12), live W42-W43 / Battery / charger (9). Each ticket once: test W37-W41 / Battery / charger (29), live W42-W43 / Freezing / hanging (18), live W42-W43 / Crash / blue screen / restart (14), live W42-W43 / Boot / power (29), live W42-W43 / Driver reinstall (25), live W42-W43 / Wi-Fi (10), live W42-W43 / Battery / charger (8). No block total is under 30.

### 1c. Stale resolution times: tickets by Saturday week

The resolution times of **W36 and W37** are stale: the W36 and W37 ticket pulls were made before most of their tickets closed (the finding of ISSUE_B_EXPLAINED.md), so their hours are lower bounds and their share with no resolved time is high. The ISO weeks W36 and W37 are Mon 31 Aug - Sun 13 Sep, which in Saturday windows is the second half of window W35 (31 Aug - 4 Sep), the whole of window W36 (5-11 Sep) and the first two days of window W37 (12-13 Sep): window W36 shows it clearly (16.9% with no resolved time, no ticket over 7 days). The latest tickets (W42, 20.9% with no resolved time) are short of resolution times because they are recent: the last ticket in P opened on 24 Oct, so a ticket of W42 has had at most 2 weeks to close; hours of W36-W43 are right-censored. By Saturday window week:

| week | Saturday | tickets | no resolved time | share with no resolved time | median h | tickets over 24 h | tickets over 7 days |
|---|---|---|---|---|---|---|---|
| W22 | 2026-05-30 | 388 | 4 | 1.0% | 2.194 | 129 | 59 |
| W23 | 2026-06-06 | 458 | 6 | 1.3% | 1.734 | 140 | 57 |
| W24 | 2026-06-13 | 539 | 1 | 0.2% | 6.506 | 228 | 81 |
| W25 | 2026-06-20 | 679 | 7 | 1.0% | 1.231 | 150 | 77 |
| W26 | 2026-06-27 | 367 | 2 | 0.5% | 2.348 | 114 | 48 |
| W27 | 2026-07-04 | 459 | 5 | 1.1% | 1.262 | 123 | 47 |
| W28 | 2026-07-11 | 473 | 7 | 1.5% | 1.729 | 136 | 50 |
| W29 | 2026-07-18 | 441 | 2 | 0.5% | 0.695 | 97 | 39 |
| W30 | 2026-07-25 | 465 | 5 | 1.1% | 1.040 | 109 | 44 |
| W31 | 2026-08-01 | 417 | 10 | 2.4% | 1.214 | 130 | 53 |
| W32 | 2026-08-08 | 378 | 16 | 4.2% | 2.482 | 131 | 55 |
| W33 | 2026-08-15 | 385 | 12 | 3.1% | 1.559 | 133 | 74 |
| W34 | 2026-08-22 | 331 | 10 | 3.0% | 1.898 | 97 | 32 |
| W35 | 2026-08-29 | 380 | 28 | 7.4% | 0.920 | 91 | 29 |
| W36 | 2026-09-05 | 313 | 53 | 16.9% | 0.550 | 35 | 0 |
| W37 | 2026-09-12 | 336 | 11 | 3.3% | 1.594 | 100 | 38 |
| W38 | 2026-09-19 | 331 | 22 | 6.6% | 1.427 | 93 | 38 |
| W39 | 2026-09-26 | 327 | 21 | 6.4% | 1.330 | 74 | 26 |
| W40 | 2026-10-03 | 357 | 30 | 8.4% | 2.495 | 116 | 33 |
| W41 | 2026-10-10 | 345 | 29 | 8.4% | 1.324 | 88 | 21 |
| W42 | 2026-10-17 | 282 | 59 | 20.9% | 0.766 | 30 | 0 |
| W43 | 2026-10-24 | 6 | 1 | 16.7% | 0.393 | 0 | 0 |

By ISO calendar week of opening (the weeks of the ticket files and of T4):

| ISO week | first day | tickets | no resolved time | share with no resolved time | tickets over 7 days | longest ticket h |
|---|---|---|---|---|---|---|
| ISO W32 | 2026-08-03 | 416 | 11 | 2.6% | 56 | 1,455.2 |
| ISO W33 | 2026-08-10 | 375 | 15 | 4.0% | 59 | 1,266.0 |
| ISO W34 | 2026-08-17 | 386 | 12 | 3.1% | 71 | 1,244.1 |
| ISO W35 | 2026-08-24 | 351 | 15 | 4.3% | 29 | 1,026.6 |
| ISO W36 | 2026-08-31 | 362 | 28 | 7.7% | 27 | 261.5 |
| ISO W37 | 2026-09-07 | 304 | 53 | 17.4% | 1 | 890.9 |
| ISO W38 | 2026-09-14 | 346 | 8 | 2.3% | 39 | 528.8 |
| ISO W39 | 2026-09-21 | 328 | 26 | 7.9% | 39 | 384.2 |
| ISO W40 | 2026-09-28 | 322 | 18 | 5.6% | 26 | 437.8 |
| ISO W41 | 2026-10-05 | 362 | 29 | 8.0% | 32 | 362.8 |
| ISO W42 | 2026-10-12 | 344 | 29 | 8.4% | 19 | 245.4 |
| ISO W43 | 2026-10-19 | 264 | 58 | 22.0% | 0 | 102.0 |

## Table 2. Validation (W32-W36): tickets named correctly and their hours

Tickets in the windows: 1,787; **scorable (a model row exists): 1,345**; gap **442** = 1,787 - 1,345, by reason: **369** are on a PC that is not a Windows registry PC (virtual machine, Mac, retired or no profile in the registry) and **73** are on a registry PC with under 7 days of readings in the 43-day window; 0 other. Per issue:

| issue | tickets | scorable | not scorable | not a Windows registry PC | under 7 days of readings | hours of the not scorable, uncapped | hours of the not scorable, 7 days |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 163 | 135 | 28 | 7,947.4 | 5,214.2 |
| Freezing / hanging | 155 | 102 | 53 | 52 | 1 | 1,395.9 | 764.5 |
| Crash / blue screen / restart | 108 | 74 | 34 | 27 | 7 | 2,931.4 | 1,900.3 |
| Boot / power | 160 | 78 | 82 | 78 | 4 | 2,378.6 | 2,142.5 |
| Disk space / storage | 195 | 164 | 31 | 28 | 3 | 468.8 | 467.8 |
| Driver reinstall | 252 | 225 | 27 | 5 | 22 | 1,201.9 | 704.8 |
| Wi-Fi | 95 | 57 | 38 | 31 | 7 | 1,479.9 | 1,383.1 |
| Battery / charger | 35 | 21 | 14 | 13 | 1 | 237.7 | 237.7 |
| TOTAL | 1,787 | 1,345 | 442 | 369 | 73 | 18,041.6 | 12,815.0 |

**random forest** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 622 | 412 | 16,533.6 | 16,532.8 | 100.0% | 10,221.1 | 61.8% | 4,212.4 | 4,211.7 | 100.0% | 2,653.7 | 63.0% |
| Freezing / hanging | 102 | 84 | 62 | 7,013.1 | 6,650.1 | 94.8% | 4,839.4 | 69.0% | 1,671.4 | 1,578.4 | 94.4% | 1,197.8 | 71.7% |
| Crash / blue screen / restart | 74 | 33 | 3 | 5,969.2 | 2,215.9 | 37.1% | 168.9 | 2.8% | 1,092.3 | 412.5 | 37.8% | 24.9 | 2.3% |
| Boot / power | 78 | 30 | 4 | 3,157.2 | 837.7 | 26.5% | 0.344 | 0.0% | 711.7 | 191.4 | 26.9% | 0.344 | 0.0% |
| Disk space / storage | 164 | 138 | 126 | 7,646.3 | 6,254.0 | 81.8% | 5,145.3 | 67.3% | 2,396.2 | 2,118.1 | 88.4% | 1,876.1 | 78.3% |
| Driver reinstall | 225 | 206 | 62 | 1,793.6 | 1,266.2 | 70.6% | 357.3 | 19.9% | 463.2 | 367.8 | 79.4% | 158.0 | 34.1% |
| Wi-Fi | 57 | 7 | 1 | 2,574.2 | 316.0 | 12.3% | 0.378 | 0.0% | 744.6 | 117.5 | 15.8% | 0.378 | 0.1% |
| Battery / charger | 21 | 11 | 9 | 282.0 | 173.8 | 61.6% | 171.5 | 60.8% | 60.8 | 29.8 | 49.0% | 27.5 | 45.2% |
| TOTAL | 1,345 | 1,131 | 679 | 44,969.1 | 34,246.5 | 76.2% | 20,904.2 | 46.5% | 11,352.6 | 9,027.1 | 79.5% | 5,938.7 | 52.3% |

**XGBoost** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 618 | 405 | 16,533.6 | 16,162.4 | 97.8% | 11,415.2 | 69.0% | 4,212.4 | 4,134.6 | 98.2% | 2,777.1 | 65.9% |
| Freezing / hanging | 102 | 80 | 40 | 7,013.1 | 6,450.9 | 92.0% | 3,289.2 | 46.9% | 1,671.4 | 1,528.0 | 91.4% | 823.2 | 49.3% |
| Crash / blue screen / restart | 74 | 23 | 3 | 5,969.2 | 988.6 | 16.6% | 364.4 | 6.1% | 1,092.3 | 290.9 | 26.6% | 72.0 | 6.6% |
| Boot / power | 78 | 21 | 3 | 3,157.2 | 468.7 | 14.8% | 0.240 | 0.0% | 711.7 | 100.2 | 14.1% | 0.240 | 0.0% |
| Disk space / storage | 164 | 141 | 130 | 7,646.3 | 6,357.2 | 83.1% | 5,693.3 | 74.5% | 2,396.2 | 2,124.1 | 88.6% | 1,967.7 | 82.1% |
| Driver reinstall | 225 | 218 | 76 | 1,793.6 | 1,443.0 | 80.5% | 279.0 | 15.6% | 463.2 | 400.7 | 86.5% | 142.9 | 30.8% |
| Wi-Fi | 57 | 19 | 2 | 2,574.2 | 812.1 | 31.5% | 19.6 | 0.8% | 744.6 | 276.2 | 37.1% | 19.6 | 2.6% |
| Battery / charger | 21 | 5 | 1 | 282.0 | 170.4 | 60.4% | 0.134 | 0.0% | 60.8 | 26.4 | 43.5% | 0.134 | 0.2% |
| TOTAL | 1,345 | 1,125 | 660 | 44,969.1 | 32,853.4 | 73.1% | 21,061.0 | 46.8% | 11,352.6 | 8,881.1 | 78.2% | 5,802.8 | 51.1% |

**logistic regression** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 536 | 253 | 16,533.6 | 13,896.2 | 84.0% | 5,073.0 | 30.7% | 4,212.4 | 3,564.0 | 84.6% | 1,369.7 | 32.5% |
| Freezing / hanging | 102 | 84 | 50 | 7,013.1 | 6,549.9 | 93.4% | 4,390.1 | 62.6% | 1,671.4 | 1,501.0 | 89.8% | 1,034.3 | 61.9% |
| Crash / blue screen / restart | 74 | 28 | 5 | 5,969.2 | 2,056.2 | 34.4% | 152.1 | 2.5% | 1,092.3 | 437.9 | 40.1% | 49.7 | 4.5% |
| Boot / power | 78 | 38 | 19 | 3,157.2 | 1,168.9 | 37.0% | 698.5 | 22.1% | 711.7 | 289.3 | 40.6% | 144.0 | 20.2% |
| Disk space / storage | 164 | 142 | 112 | 7,646.3 | 6,501.6 | 85.0% | 4,697.0 | 61.4% | 2,396.2 | 2,130.8 | 88.9% | 1,685.0 | 70.3% |
| Driver reinstall | 225 | 200 | 59 | 1,793.6 | 953.0 | 53.1% | 171.1 | 9.5% | 463.2 | 321.7 | 69.5% | 128.9 | 27.8% |
| Wi-Fi | 57 | 12 | 2 | 2,574.2 | 453.6 | 17.6% | 25.0 | 1.0% | 744.6 | 163.4 | 21.9% | 24.5 | 3.3% |
| Battery / charger | 21 | 4 | 2 | 282.0 | 102.3 | 36.3% | 101.3 | 35.9% | 60.8 | 25.1 | 41.3% | 24.1 | 39.7% |
| TOTAL | 1,345 | 1,044 | 502 | 44,969.1 | 31,681.8 | 70.5% | 15,308.2 | 34.0% | 11,352.6 | 8,433.2 | 74.3% | 4,460.2 | 39.3% |

**rule a (training top 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 624 | 624 | 16,533.6 | 16,533.6 | 100.0% | 16,533.6 | 100.0% | 4,212.4 | 4,212.4 | 100.0% | 4,212.4 | 100.0% |
| Freezing / hanging | 102 | 0 | 0 | 7,013.1 | 0.000 | 0.0% | 0.000 | 0.0% | 1,671.4 | 0.000 | 0.0% | 0.000 | 0.0% |
| Crash / blue screen / restart | 74 | 0 | 0 | 5,969.2 | 0.000 | 0.0% | 0.000 | 0.0% | 1,092.3 | 0.000 | 0.0% | 0.000 | 0.0% |
| Boot / power | 78 | 0 | 0 | 3,157.2 | 0.000 | 0.0% | 0.000 | 0.0% | 711.7 | 0.000 | 0.0% | 0.000 | 0.0% |
| Disk space / storage | 164 | 0 | 0 | 7,646.3 | 0.000 | 0.0% | 0.000 | 0.0% | 2,396.2 | 0.000 | 0.0% | 0.000 | 0.0% |
| Driver reinstall | 225 | 225 | 0 | 1,793.6 | 1,793.6 | 100.0% | 0.000 | 0.0% | 463.2 | 463.2 | 100.0% | 0.000 | 0.0% |
| Wi-Fi | 57 | 57 | 0 | 2,574.2 | 2,574.2 | 100.0% | 0.000 | 0.0% | 744.6 | 744.6 | 100.0% | 0.000 | 0.0% |
| Battery / charger | 21 | 0 | 0 | 282.0 | 0.000 | 0.0% | 0.000 | 0.0% | 60.8 | 0.000 | 0.0% | 0.000 | 0.0% |
| TOTAL | 1,345 | 906 | 624 | 44,969.1 | 20,901.3 | 46.5% | 16,533.6 | 36.8% | 11,352.6 | 5,420.2 | 47.7% | 4,212.4 | 37.1% |

**rule b (own last 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 624 | 585 | 16,533.6 | 16,533.6 | 100.0% | 15,574.5 | 94.2% | 4,212.4 | 4,212.4 | 100.0% | 3,901.8 | 92.6% |
| Freezing / hanging | 102 | 6 | 6 | 7,013.1 | 102.1 | 1.5% | 102.1 | 1.5% | 1,671.4 | 61.1 | 3.7% | 61.1 | 3.7% |
| Crash / blue screen / restart | 74 | 5 | 3 | 5,969.2 | 503.5 | 8.4% | 168.0 | 2.8% | 1,092.3 | 72.0 | 6.6% | 24.0 | 2.2% |
| Boot / power | 78 | 5 | 5 | 3,157.2 | 168.1 | 5.3% | 168.1 | 5.3% | 711.7 | 24.1 | 3.4% | 24.1 | 3.4% |
| Disk space / storage | 164 | 67 | 65 | 7,646.3 | 2,275.2 | 29.8% | 1,981.0 | 25.9% | 2,396.2 | 1,022.8 | 42.7% | 974.8 | 40.7% |
| Driver reinstall | 225 | 224 | 37 | 1,793.6 | 1,793.3 | 100.0% | 181.9 | 10.1% | 463.2 | 463.0 | 100.0% | 37.9 | 8.2% |
| Wi-Fi | 57 | 55 | 6 | 2,574.2 | 2,498.1 | 97.0% | 352.7 | 13.7% | 744.6 | 719.6 | 96.6% | 90.3 | 12.1% |
| Battery / charger | 21 | 1 | 1 | 282.0 | 1.287 | 0.5% | 1.287 | 0.5% | 60.8 | 1.287 | 2.1% | 1.287 | 2.1% |
| TOTAL | 1,345 | 987 | 708 | 44,969.1 | 23,875.2 | 53.1% | 18,529.7 | 41.2% | 11,352.6 | 6,576.3 | 57.9% | 5,115.3 | 45.1% |

**rule c (random 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 266 | 84 | 16,533.6 | 7,499.0 | 45.4% | 2,513.8 | 15.2% | 4,212.4 | 1,897.3 | 45.0% | 576.0 | 13.7% |
| Freezing / hanging | 102 | 43 | 14 | 7,013.1 | 3,728.3 | 53.2% | 1,254.5 | 17.9% | 1,671.4 | 884.0 | 52.9% | 300.5 | 18.0% |
| Crash / blue screen / restart | 74 | 34 | 8 | 5,969.2 | 2,907.8 | 48.7% | 693.2 | 11.6% | 1,092.3 | 530.2 | 48.5% | 117.2 | 10.7% |
| Boot / power | 78 | 28 | 12 | 3,157.2 | 1,470.0 | 46.6% | 575.7 | 18.2% | 711.7 | 316.7 | 44.5% | 144.6 | 20.3% |
| Disk space / storage | 164 | 51 | 15 | 7,646.3 | 2,430.3 | 31.8% | 667.4 | 8.7% | 2,396.2 | 715.3 | 29.9% | 224.7 | 9.4% |
| Driver reinstall | 225 | 92 | 31 | 1,793.6 | 312.7 | 17.4% | 52.5 | 2.9% | 463.2 | 126.5 | 27.3% | 52.5 | 11.3% |
| Wi-Fi | 57 | 24 | 8 | 2,574.2 | 1,336.9 | 51.9% | 573.7 | 22.3% | 744.6 | 327.3 | 44.0% | 141.5 | 19.0% |
| Battery / charger | 21 | 7 | 1 | 282.0 | 8.090 | 2.9% | 4.334 | 1.5% | 60.8 | 8.090 | 13.3% | 4.334 | 7.1% |
| TOTAL | 1,345 | 545 | 173 | 44,969.1 | 19,693.0 | 43.8% | 6,335.0 | 14.1% | 11,352.6 | 4,805.4 | 42.3% | 1,561.4 | 13.8% |

Totals under the four caps, every model and rule (hours of the 1,345 scorable tickets and of those named correctly):

| rule | cap | scorable hours | top-3 named: hours | top-3 share | top-1 named: hours | top-1 share |
|---|---|---|---|---|---|---|
| random forest | uncapped | 86,957.2 | 65,868.6 | 75.7% | 41,534.6 | 47.8% |
| random forest | 7 days | 44,969.1 | 34,246.5 | 76.2% | 20,904.2 | 46.5% |
| random forest | 2 days | 19,172.8 | 15,105.0 | 78.8% | 9,745.1 | 50.8% |
| random forest | 1 day | 11,352.6 | 9,027.1 | 79.5% | 5,938.7 | 52.3% |
| XGBoost | uncapped | 86,957.2 | 62,415.9 | 71.8% | 36,857.2 | 42.4% |
| XGBoost | 7 days | 44,969.1 | 32,853.4 | 73.1% | 21,061.0 | 46.8% |
| XGBoost | 2 days | 19,172.8 | 14,757.8 | 77.0% | 9,603.2 | 50.1% |
| XGBoost | 1 day | 11,352.6 | 8,881.1 | 78.2% | 5,802.8 | 51.1% |
| logistic regression | uncapped | 86,957.2 | 60,124.8 | 69.1% | 30,666.5 | 35.3% |
| logistic regression | 7 days | 44,969.1 | 31,681.8 | 70.5% | 15,308.2 | 34.0% |
| logistic regression | 2 days | 19,172.8 | 14,048.9 | 73.3% | 7,303.7 | 38.1% |
| logistic regression | 1 day | 11,352.6 | 8,433.2 | 74.3% | 4,460.2 | 39.3% |
| rule a (training top 3) | uncapped | 86,957.2 | 31,891.4 | 36.7% | 24,246.8 | 27.9% |
| rule a (training top 3) | 7 days | 44,969.1 | 20,901.3 | 46.5% | 16,533.6 | 36.8% |
| rule a (training top 3) | 2 days | 19,172.8 | 9,043.2 | 47.2% | 7,153.7 | 37.3% |
| rule a (training top 3) | 1 day | 11,352.6 | 5,420.2 | 47.7% | 4,212.4 | 37.1% |
| rule b (own last 3) | uncapped | 86,957.2 | 35,420.6 | 40.7% | 27,412.5 | 31.5% |
| rule b (own last 3) | 7 days | 44,969.1 | 23,875.2 | 53.1% | 18,529.7 | 41.2% |
| rule b (own last 3) | 2 days | 19,172.8 | 10,823.2 | 56.5% | 8,488.5 | 44.3% |
| rule b (own last 3) | 1 day | 11,352.6 | 6,576.3 | 57.9% | 5,115.3 | 45.1% |
| rule c (random 3) | uncapped | 86,957.2 | 39,421.9 | 45.3% | 11,609.2 | 13.4% |
| rule c (random 3) | 7 days | 44,969.1 | 19,693.0 | 43.8% | 6,335.0 | 14.1% |
| rule c (random 3) | 2 days | 19,172.8 | 8,094.0 | 42.2% | 2,568.7 | 13.4% |
| rule c (random 3) | 1 day | 11,352.6 | 4,805.4 | 42.3% | 1,561.4 | 13.8% |

## Table 3. Reconciliation with T4_issue_counts_by_block.csv

T4 counts by the **ISO calendar week the ticket opened** (Monday to Sunday), this document by the **Saturday window** (Saturday to the next Friday). The population P (tickets tied to a PC with a prior reading, rule conflicts removed) and the 8 issue rules are the same; so the two differ only by which block a ticket is put in. A Saturday window W_k covers Saturday and Sunday of ISO week k and Monday-Friday of week k+1, so every block boundary moves by five days: the calendar block holds the Monday-Friday before its first Saturday and misses the Monday-Friday after its last Saturday.

Tickets of the 8 issues, calendar block (rows, T4's rule) against window block (columns, this document):

| calendar block (T4) \ Saturday-window block (here) | before W22 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|
| before W22 | 6,215 | 0 | 0 | 0 | 0 |
| train W22-W31 | 312 | 4,297 | 0 | 0 | 0 |
| validation W32-W36 | 0 | 389 | 1,501 | 0 | 0 |
| test W37-W41 | 0 | 0 | 286 | 1,376 | 0 |
| live W42-W43 | 0 | 0 | 0 | 320 | 288 |

| block | T4 tickets | rebuilt from P by ISO week | this document (Saturday windows) | difference | in window, not in calendar block | in calendar block, not in window | T4 hours (usable) | hours, this document | hours of tickets moved in | hours of tickets moved out | hours difference |
|---|---|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | 4,609 | 4,609 | 4,686 | 77 | 389 | 312 | 345,959.9 | 338,571.7 | 30,700.8 | 38,089.0 | -7,388.2 |
| validation W32-W36 | 1,890 | 1,890 | 1,787 | -103 | 286 | 389 | 134,030.5 | 104,998.9 | 1,669.3 | 30,700.8 | -29,031.6 |
| test W37-W41 | 1,662 | 1,662 | 1,696 | 34 | 320 | 286 | 58,027.9 | 64,917.7 | 8,559.1 | 1,669.3 | 6,889.8 |
| live W42-W43 | 608 | 608 | 288 | -320 | 0 | 320 | 10,771.2 | 2,212.1 | 0.000 | 8,559.1 | -8,559.1 |

'Rebuilt from P by ISO week' reproduces T4 exactly for every block, so every difference is a boundary effect: difference = tickets moved in - tickets moved out, and the hours difference = hours moved in - hours moved out.

The four strips that move (Monday-Friday of the first ISO week of a block: T4 puts them in that block, the Saturday windows in the previous block):

| strip | tickets | hours (uncapped) | what happens |
|---|---|---|---|
| Mon 25 May - Fri 29 May (Mon-Fri of W22) | 312 | 38,089.0 | T4 train (ISO W22), before the first Saturday window |
| Mon 3 Aug - Fri 7 Aug (Mon-Fri of W32) | 389 | 30,700.8 | T4 validation (ISO W32), but in the W31 Saturday window = train here |
| Mon 7 Sep - Fri 11 Sep (Mon-Fri of W37) | 286 | 1,669.3 | T4 test (ISO W37), but in the W36 Saturday window = validation here |
| Mon 12 Oct - Fri 16 Oct (Mon-Fri of W42) | 320 | 8,559.1 | T4 live (ISO W42), but in the W41 Saturday window = test here |

**Live W42-W43.** The W43 window runs to 30 Oct, but the latest ticket in P opened 2026-10-24 19:15, so the live block is cut at the end of the pull: it holds Sat 17 Oct to 2026-10-24 here and Mon 12 Oct to Sun 25 Oct in T4 (the 320 tickets of Mon-Fri W42 are in the test block here); the W43 window holds only 6 tickets (Saturday 24 Oct). **Test W37-W41** here = Sat 12 Sep to Fri 16 Oct. The **tickets before the first W22 window** (Mon-Fri 25-29 May) are T4 train but in no block here.

Per issue (T4's issue rows count a two-issue ticket in each issue, so the comparison is with the by-issue version 1b):

| block | issue | T4 (by issue) | rebuilt by ISO week | this document (by issue) | difference | moved in | moved out | T4 tickets without resolved time | no resolved time here |
|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | Slow / unresponsive | 2,096 | 2,096 | 2,129 | 33 | 198 | 165 | 13 | 14 |
| train W22-W31 | Freezing / hanging | 417 | 417 | 419 | 2 | 49 | 47 | 5 | 6 |
| train W22-W31 | Crash / blue screen / restart | 385 | 385 | 387 | 2 | 35 | 33 | 9 | 9 |
| train W22-W31 | Boot / power | 348 | 348 | 359 | 11 | 31 | 20 | 8 | 10 |
| train W22-W31 | Disk space / storage | 540 | 540 | 540 | 0 | 40 | 40 | 1 | 3 |
| train W22-W31 | Driver reinstall | 946 | 946 | 969 | 23 | 46 | 23 | 5 | 5 |
| train W22-W31 | Wi-Fi | 700 | 700 | 690 | -10 | 16 | 26 | 7 | 8 |
| train W22-W31 | Battery / charger | 97 | 97 | 93 | -4 | 8 | 12 | 2 | 1 |
| validation W32-W36 | Slow / unresponsive | 836 | 836 | 787 | -49 | 149 | 198 | 27 | 41 |
| validation W32-W36 | Freezing / hanging | 247 | 247 | 227 | -20 | 29 | 49 | 16 | 23 |
| validation W32-W36 | Crash / blue screen / restart | 150 | 150 | 143 | -7 | 28 | 35 | 8 | 18 |
| validation W32-W36 | Boot / power | 187 | 187 | 180 | -7 | 24 | 31 | 13 | 16 |
| validation W32-W36 | Disk space / storage | 216 | 216 | 204 | -12 | 28 | 40 | 6 | 5 |
| validation W32-W36 | Driver reinstall | 268 | 268 | 261 | -7 | 39 | 46 | 16 | 21 |
| validation W32-W36 | Wi-Fi | 111 | 111 | 112 | 1 | 17 | 16 | 6 | 12 |
| validation W32-W36 | Battery / charger | 43 | 43 | 39 | -4 | 4 | 8 | 2 | 3 |
| test W37-W41 | Slow / unresponsive | 918 | 918 | 923 | 5 | 154 | 149 | 63 | 60 |
| test W37-W41 | Freezing / hanging | 221 | 221 | 245 | 24 | 53 | 29 | 36 | 38 |
| test W37-W41 | Crash / blue screen / restart | 132 | 132 | 126 | -6 | 22 | 28 | 26 | 19 |
| test W37-W41 | Boot / power | 146 | 146 | 149 | 3 | 27 | 24 | 17 | 14 |
| test W37-W41 | Disk space / storage | 193 | 193 | 212 | 19 | 47 | 28 | 3 | 6 |
| test W37-W41 | Driver reinstall | 150 | 150 | 150 | 0 | 39 | 39 | 11 | 5 |
| test W37-W41 | Wi-Fi | 92 | 92 | 88 | -4 | 13 | 17 | 10 | 3 |
| test W37-W41 | Battery / charger | 29 | 29 | 32 | 3 | 7 | 4 | 3 | 3 |
| live W42-W43 | Slow / unresponsive | 300 | 300 | 146 | -154 | 0 | 154 | 37 | 23 |
| live W42-W43 | Freezing / hanging | 92 | 92 | 39 | -53 | 0 | 53 | 32 | 21 |
| live W42-W43 | Crash / blue screen / restart | 41 | 41 | 19 | -22 | 0 | 22 | 10 | 6 |
| live W42-W43 | Boot / power | 57 | 57 | 30 | -27 | 0 | 27 | 12 | 10 |
| live W42-W43 | Disk space / storage | 85 | 85 | 38 | -47 | 0 | 47 | 11 | 7 |
| live W42-W43 | Driver reinstall | 68 | 68 | 29 | -39 | 0 | 39 | 4 | 4 |
| live W42-W43 | Wi-Fi | 25 | 25 | 12 | -13 | 0 | 13 | 4 | 4 |
| live W42-W43 | Battery / charger | 16 | 16 | 9 | -7 | 0 | 7 | 2 | 1 |

**Explanation of every difference.** (1) Saturday window against ISO calendar week: the five Monday-Friday days at each block boundary change block (strips above). (2) The first calendar week of train (ISO W22, Mon 25 May) starts five days before the first Saturday window, so its Monday-Friday tickets (312) are in no block here. (3) The live block ends where the ticket pull ends (24 Oct), so the W43 window is nearly empty. (4) Within a block the per-issue rows add up to more than the total in both documents because a ticket with two issues is in both; in 1a each such ticket is counted once under its first issue, so the 1a issue rows differ from T4's issue rows by the two-issue tickets (T4 TOTAL rows are each ticket once and compare directly). (5) T4's 'tickets without a resolved time' counts only an empty resolved_at, as here ('no resolved time'); an unusable resolved time (negative, outside 2026-01-01..2026-10-25) is a separate column here and joins T4's 'no usable resolution'. Nothing else differs: P, the issue rules and the hours rule are those of T4.

