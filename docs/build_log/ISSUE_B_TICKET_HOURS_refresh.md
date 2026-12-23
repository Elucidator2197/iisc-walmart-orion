# Issue B: tickets and hours per block and issue, one definition

Written for the project team. Produced by `src/ew/issue_b/ticket_hours.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text). CSV with every cell: docs/build_log/ISSUE_B_TICKET_HOURS.csv.

## Definition (the same for all blocks)

- **Tickets** = population P tickets of the 8 issues (15,164 in all, opened 2026-02-01 to 2026-10-28). **Block** = the block of the Saturday window the ticket opens in (window = from Saturday S up to S+7 days; S of W22 = 2026-05-30, W31 = 2026-08-01, W32 = 2026-08-08, W36 = 2026-09-05, W37 = 2026-09-12, W41 = 2026-10-10, W42 = 2026-10-17, W43 = 2026-10-24); tickets opened before the W22 Saturday (6,527) or after the W43 window (0) are in no block. Train = W22-W31 (the purged W30-W31 windows are included here: this is a count of tickets, not a training set), validation W32-W36, test W37-W41, live W42-W43.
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
| validation W32-W36 | Slow / unresponsive | 799 | 16 | 0 | 618 | 139 | 28 | 14 | 45,311.1 | 27,915.2 | 11,309.1 | 6,455.3 | 0.802 | 185.2 | 224 | 90 | no |
| validation W32-W36 | Freezing / hanging | 154 | 2 | 0 | 101 | 52 | 1 | 0 | 30,564.7 | 8,921.0 | 3,518.9 | 2,063.8 | 20.6 | 970.9 | 67 | 37 | no |
| validation W32-W36 | Crash / blue screen / restart | 108 | 5 | 0 | 74 | 26 | 7 | 1 | 18,997.6 | 8,955.2 | 3,146.8 | 1,701.1 | 72.0 | 587.2 | 67 | 41 | no |
| validation W32-W36 | Boot / power | 158 | 10 | 0 | 76 | 78 | 4 | 0 | 9,287.6 | 6,048.0 | 2,620.6 | 1,528.5 | 2.087 | 175.8 | 52 | 16 | no |
| validation W32-W36 | Disk space / storage | 198 | 4 | 0 | 164 | 29 | 3 | 2 | 10,427.8 | 8,614.1 | 4,312.9 | 2,622.3 | 18.5 | 170.0 | 84 | 23 | no |
| validation W32-W36 | Driver reinstall | 251 | 15 | 0 | 224 | 5 | 22 | 0 | 6,722.3 | 3,454.0 | 1,315.4 | 817.1 | 0.323 | 22.7 | 22 | 15 | no |
| validation W32-W36 | Wi-Fi | 95 | 4 | 0 | 57 | 31 | 7 | 0 | 8,807.4 | 4,864.5 | 2,093.2 | 1,275.5 | 21.2 | 214.9 | 41 | 18 | no |
| validation W32-W36 | Battery / charger | 35 | 1 | 0 | 21 | 13 | 1 | 0 | 1,255.2 | 855.7 | 370.5 | 225.0 | 0.585 | 113.2 | 7 | 3 | no |
| validation W32-W36 | TOTAL of the 8 (each ticket once) | 1,798 | 57 | 0 | 1,335 | 373 | 73 | 17 | 131,373.7 | 69,627.7 | 28,687.4 | 16,688.5 | 1.423 | 213.8 | 564 | 243 | no |
| test W37-W41 | Slow / unresponsive | 935 | 51 | 0 | 0 | 183 | 0 | 752 | 40,866.5 | 29,941.1 | 12,483.0 | 7,342.9 | 0.949 | 170.8 | 253 | 98 | no |
| test W37-W41 | Freezing / hanging | 122 | 11 | 0 | 0 | 42 | 0 | 80 | 5,567.0 | 4,653.2 | 2,521.4 | 1,471.0 | 18.5 | 110.1 | 49 | 8 | no |
| test W37-W41 | Crash / blue screen / restart | 71 | 6 | 0 | 0 | 25 | 0 | 46 | 7,557.1 | 4,794.5 | 1,833.4 | 1,054.1 | 30.0 | 313.5 | 36 | 22 | no |
| test W37-W41 | Boot / power | 130 | 7 | 0 | 0 | 57 | 0 | 73 | 7,493.6 | 5,039.9 | 2,170.6 | 1,327.5 | 3.490 | 219.0 | 40 | 19 | no |
| test W37-W41 | Disk space / storage | 205 | 3 | 0 | 0 | 19 | 0 | 186 | 10,201.9 | 7,892.8 | 3,994.0 | 2,601.6 | 12.4 | 166.9 | 79 | 20 | no |
| test W37-W41 | Driver reinstall | 140 | 3 | 0 | 0 | 2 | 0 | 138 | 5,223.0 | 3,565.6 | 1,408.5 | 851.7 | 0.826 | 170.6 | 25 | 15 | no |
| test W37-W41 | Wi-Fi | 77 | 3 | 0 | 0 | 35 | 0 | 42 | 4,698.9 | 3,530.2 | 1,374.0 | 793.2 | 4.783 | 204.9 | 26 | 12 | no |
| test W37-W41 | Battery / charger | 29 | 3 | 0 | 0 | 9 | 0 | 20 | 109.4 | 109.4 | 109.4 | 90.4 | 0.588 | 12.1 | 2 | 0 | yes |
| test W37-W41 | TOTAL of the 8 (each ticket once) | 1,709 | 87 | 0 | 0 | 372 | 0 | 1,337 | 81,717.3 | 59,526.6 | 25,894.3 | 15,532.5 | 1.756 | 174.5 | 510 | 194 | no |
| live W42-W43 | Slow / unresponsive | 229 | 22 | 0 | 0 | 56 | 0 | 173 | 3,116.5 | 3,116.5 | 1,775.5 | 1,010.3 | 0.405 | 69.7 | 34 | 0 | no |
| live W42-W43 | Freezing / hanging | 29 | 9 | 0 | 0 | 14 | 0 | 15 | 183.6 | 183.6 | 183.6 | 143.8 | 1.423 | 25.7 | 2 | 0 | yes |
| live W42-W43 | Crash / blue screen / restart | 17 | 5 | 0 | 0 | 8 | 0 | 9 | 304.1 | 304.1 | 269.8 | 172.0 | 22.2 | 50.7 | 5 | 0 | yes |
| live W42-W43 | Boot / power | 51 | 11 | 0 | 0 | 21 | 0 | 30 | 723.8 | 683.9 | 319.2 | 199.2 | 1.522 | 55.7 | 5 | 2 | no |
| live W42-W43 | Disk space / storage | 49 | 6 | 0 | 0 | 3 | 0 | 46 | 969.8 | 969.8 | 694.4 | 538.0 | 7.722 | 65.0 | 12 | 0 | no |
| live W42-W43 | Driver reinstall | 40 | 5 | 0 | 0 | 1 | 0 | 39 | 298.8 | 298.8 | 186.4 | 112.4 | 0.284 | 17.5 | 4 | 0 | no |
| live W42-W43 | Wi-Fi | 15 | 5 | 0 | 0 | 4 | 0 | 11 | 214.0 | 214.0 | 131.2 | 83.2 | 1.761 | 80.1 | 2 | 0 | yes |
| live W42-W43 | Battery / charger | 14 | 2 | 0 | 0 | 3 | 0 | 11 | 14.1 | 14.1 | 14.1 | 14.1 | 0.426 | 2.500 | 0 | 0 | yes |
| live W42-W43 | TOTAL of the 8 (each ticket once) | 444 | 65 | 0 | 0 | 110 | 0 | 334 | 5,824.6 | 5,784.7 | 3,574.0 | 2,273.1 | 0.749 | 55.0 | 64 | 2 | no |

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
| validation W32-W36 | Slow / unresponsive | 799 | 16 | 0 | 618 | 139 | 28 | 14 | 45,311.1 | 27,915.2 | 11,309.1 | 6,455.3 | 0.802 | 185.2 | 224 | 90 | no |
| validation W32-W36 | Freezing / hanging | 222 | 4 | 0 | 154 | 64 | 4 | 0 | 39,273.9 | 13,721.2 | 5,327.2 | 3,092.5 | 21.3 | 660.2 | 103 | 53 | no |
| validation W32-W36 | Crash / blue screen / restart | 143 | 7 | 0 | 103 | 29 | 8 | 3 | 21,543.1 | 10,687.4 | 3,720.1 | 2,014.8 | 44.3 | 494.2 | 78 | 49 | no |
| validation W32-W36 | Boot / power | 178 | 10 | 0 | 93 | 81 | 4 | 0 | 9,888.4 | 6,413.7 | 2,771.6 | 1,607.5 | 1.494 | 164.9 | 55 | 17 | no |
| validation W32-W36 | Disk space / storage | 207 | 4 | 0 | 171 | 31 | 3 | 2 | 10,882.7 | 9,044.1 | 4,481.7 | 2,719.2 | 17.1 | 170.1 | 87 | 24 | no |
| validation W32-W36 | Driver reinstall | 260 | 15 | 0 | 233 | 5 | 22 | 0 | 6,727.1 | 3,458.7 | 1,320.1 | 821.8 | 0.344 | 22.2 | 22 | 15 | no |
| validation W32-W36 | Wi-Fi | 112 | 5 | 0 | 70 | 33 | 9 | 0 | 9,478.2 | 5,441.8 | 2,331.3 | 1,409.0 | 19.4 | 205.9 | 46 | 19 | no |
| validation W32-W36 | Battery / charger | 39 | 1 | 0 | 23 | 14 | 2 | 0 | 1,778.3 | 1,226.2 | 561.7 | 321.0 | 1.018 | 146.1 | 11 | 4 | no |
| validation W32-W36 | TOTAL of the 8 (each ticket once) | 1,798 | 57 | 0 | 1,335 | 373 | 73 | 17 | 131,373.7 | 69,627.7 | 28,687.4 | 16,688.5 | 1.423 | 213.8 | 564 | 243 | no |
| test W37-W41 | Slow / unresponsive | 935 | 51 | 0 | 0 | 183 | 0 | 752 | 40,866.5 | 29,941.1 | 12,483.0 | 7,342.9 | 0.949 | 170.8 | 253 | 98 | no |
| test W37-W41 | Freezing / hanging | 244 | 30 | 0 | 0 | 53 | 0 | 191 | 13,144.8 | 9,876.6 | 4,602.4 | 2,688.1 | 13.1 | 178.3 | 90 | 25 | no |
| test W37-W41 | Crash / blue screen / restart | 127 | 12 | 0 | 0 | 32 | 0 | 95 | 11,106.2 | 7,307.3 | 2,790.4 | 1,616.4 | 23.5 | 279.2 | 56 | 33 | no |
| test W37-W41 | Boot / power | 148 | 9 | 0 | 0 | 61 | 0 | 87 | 7,702.8 | 5,249.1 | 2,298.2 | 1,407.1 | 2.862 | 199.9 | 42 | 19 | no |
| test W37-W41 | Disk space / storage | 213 | 3 | 0 | 0 | 23 | 0 | 190 | 11,038.3 | 8,493.1 | 4,237.5 | 2,725.0 | 14.7 | 168.4 | 84 | 22 | no |
| test W37-W41 | Driver reinstall | 150 | 3 | 0 | 0 | 2 | 0 | 148 | 5,340.2 | 3,682.7 | 1,468.6 | 887.8 | 0.837 | 159.6 | 26 | 15 | no |
| test W37-W41 | Wi-Fi | 88 | 3 | 0 | 0 | 37 | 0 | 51 | 5,477.2 | 3,959.9 | 1,579.4 | 926.7 | 4.616 | 203.4 | 30 | 13 | no |
| test W37-W41 | Battery / charger | 32 | 3 | 0 | 0 | 10 | 0 | 22 | 311.5 | 279.9 | 159.9 | 116.9 | 0.607 | 20.3 | 3 | 1 | no |
| test W37-W41 | TOTAL of the 8 (each ticket once) | 1,709 | 87 | 0 | 0 | 372 | 0 | 1,337 | 81,717.3 | 59,526.6 | 25,894.3 | 15,532.5 | 1.756 | 174.5 | 510 | 194 | no |
| live W42-W43 | Slow / unresponsive | 229 | 22 | 0 | 0 | 56 | 0 | 173 | 3,116.5 | 3,116.5 | 1,775.5 | 1,010.3 | 0.405 | 69.7 | 34 | 0 | no |
| live W42-W43 | Freezing / hanging | 55 | 19 | 0 | 0 | 19 | 0 | 36 | 1,032.6 | 1,032.6 | 585.4 | 353.6 | 3.734 | 94.9 | 10 | 0 | no |
| live W42-W43 | Crash / blue screen / restart | 24 | 6 | 0 | 0 | 9 | 0 | 15 | 306.1 | 306.1 | 271.8 | 174.0 | 1.686 | 50.1 | 5 | 0 | yes |
| live W42-W43 | Boot / power | 54 | 11 | 0 | 0 | 21 | 0 | 33 | 766.1 | 726.2 | 361.5 | 223.5 | 1.498 | 49.6 | 6 | 2 | no |
| live W42-W43 | Disk space / storage | 49 | 6 | 0 | 0 | 3 | 0 | 46 | 969.8 | 969.8 | 694.4 | 538.0 | 7.722 | 65.0 | 12 | 0 | no |
| live W42-W43 | Driver reinstall | 46 | 5 | 0 | 0 | 1 | 0 | 45 | 303.8 | 303.8 | 191.4 | 117.5 | 0.332 | 4.144 | 4 | 0 | no |
| live W42-W43 | Wi-Fi | 18 | 5 | 0 | 0 | 5 | 0 | 13 | 215.7 | 215.7 | 132.9 | 84.9 | 1.012 | 66.9 | 2 | 0 | yes |
| live W42-W43 | Battery / charger | 15 | 3 | 0 | 0 | 4 | 0 | 11 | 14.1 | 14.1 | 14.1 | 14.1 | 0.426 | 2.500 | 0 | 0 | yes |
| live W42-W43 | TOTAL of the 8 (each ticket once) | 444 | 65 | 0 | 0 | 110 | 0 | 334 | 5,824.6 | 5,784.7 | 3,574.0 | 2,273.1 | 0.749 | 55.0 | 64 | 2 | no |

**Flags (under 30 tickets).** By issue: live W42-W43 / Crash / blue screen / restart (24), live W42-W43 / Wi-Fi (18), live W42-W43 / Battery / charger (15). Each ticket once: test W37-W41 / Battery / charger (29), live W42-W43 / Freezing / hanging (29), live W42-W43 / Crash / blue screen / restart (17), live W42-W43 / Wi-Fi (15), live W42-W43 / Battery / charger (14). No block total is under 30.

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
| W34 | 2026-08-22 | 331 | 8 | 2.4% | 2.074 | 100 | 35 |
| W35 | 2026-08-29 | 382 | 12 | 3.1% | 1.325 | 110 | 48 |
| W36 | 2026-09-05 | 322 | 9 | 2.8% | 0.839 | 90 | 31 |
| W37 | 2026-09-12 | 343 | 12 | 3.5% | 1.804 | 105 | 42 |
| W38 | 2026-09-19 | 329 | 8 | 2.4% | 1.733 | 106 | 51 |
| W39 | 2026-09-26 | 329 | 18 | 5.5% | 1.481 | 79 | 31 |
| W40 | 2026-10-03 | 357 | 28 | 7.8% | 2.573 | 118 | 35 |
| W41 | 2026-10-10 | 351 | 21 | 6.0% | 1.607 | 102 | 35 |
| W42 | 2026-10-17 | 293 | 38 | 13.0% | 1.078 | 61 | 2 |
| W43 | 2026-10-24 | 151 | 27 | 17.9% | 0.282 | 3 | 0 |

By ISO calendar week of opening (the weeks of the ticket files and of T4):

| ISO week | first day | tickets | no resolved time | share with no resolved time | tickets over 7 days | longest ticket h |
|---|---|---|---|---|---|---|
| ISO W32 | 2026-08-03 | 416 | 11 | 2.6% | 56 | 1,455.2 |
| ISO W33 | 2026-08-10 | 375 | 15 | 4.0% | 59 | 1,266.0 |
| ISO W34 | 2026-08-17 | 386 | 12 | 3.1% | 71 | 1,244.1 |
| ISO W35 | 2026-08-24 | 352 | 11 | 3.1% | 35 | 1,310.7 |
| ISO W36 | 2026-08-31 | 364 | 11 | 3.0% | 47 | 830.8 |
| ISO W37 | 2026-09-07 | 317 | 13 | 4.1% | 30 | 1,047.1 |
| ISO W38 | 2026-09-14 | 349 | 7 | 2.0% | 43 | 860.8 |
| ISO W39 | 2026-09-21 | 325 | 10 | 3.1% | 53 | 749.0 |
| ISO W40 | 2026-09-28 | 324 | 18 | 5.6% | 28 | 515.4 |
| ISO W41 | 2026-10-05 | 362 | 27 | 7.5% | 34 | 478.7 |
| ISO W42 | 2026-10-12 | 350 | 21 | 6.0% | 33 | 328.0 |
| ISO W43 | 2026-10-19 | 288 | 38 | 13.2% | 2 | 191.6 |

## Table 2. Validation (W32-W36): tickets named correctly and their hours

Tickets in the windows: 1,798; **scorable (a model row exists): 1,335**; gap **463** = 1,787 - 1,345, by reason: **373** are on a PC that is not a Windows registry PC (virtual machine, Mac, retired or no profile in the registry) and **73** are on a registry PC with under 7 days of readings in the 43-day window; 17 other. Per issue:

| issue | tickets | scorable | not scorable | not a Windows registry PC | under 7 days of readings | hours of the not scorable, uncapped | hours of the not scorable, 7 days |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 799 | 618 | 181 | 139 | 28 | 14,489.0 | 8,537.2 |
| Freezing / hanging | 154 | 101 | 53 | 52 | 1 | 1,593.2 | 932.5 |
| Crash / blue screen / restart | 108 | 74 | 34 | 26 | 7 | 3,555.3 | 2,068.3 |
| Boot / power | 158 | 76 | 82 | 78 | 4 | 2,863.7 | 2,554.9 |
| Disk space / storage | 198 | 164 | 34 | 29 | 3 | 694.3 | 693.4 |
| Driver reinstall | 251 | 224 | 27 | 5 | 22 | 1,471.5 | 872.8 |
| Wi-Fi | 95 | 57 | 38 | 31 | 7 | 3,948.3 | 1,887.1 |
| Battery / charger | 35 | 21 | 14 | 13 | 1 | 448.3 | 405.7 |
| TOTAL | 1,798 | 1,335 | 463 | 373 | 73 | 29,063.7 | 17,951.9 |

**random forest** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 616 | 404 | 19,378.0 | 19,377.3 | 100.0% | 11,512.5 | 59.4% | 4,620.1 | 4,619.4 | 100.0% | 2,821.5 | 61.1% |
| Freezing / hanging | 101 | 83 | 61 | 7,988.5 | 7,625.5 | 95.5% | 5,357.4 | 67.1% | 1,839.4 | 1,746.4 | 94.9% | 1,293.8 | 70.3% |
| Crash / blue screen / restart | 74 | 33 | 3 | 6,886.8 | 2,965.5 | 43.1% | 309.4 | 4.5% | 1,236.3 | 532.5 | 43.1% | 48.9 | 4.0% |
| Boot / power | 76 | 29 | 4 | 3,493.1 | 837.7 | 24.0% | 0.344 | 0.0% | 759.6 | 191.4 | 25.2% | 0.344 | 0.0% |
| Disk space / storage | 164 | 138 | 126 | 7,920.7 | 6,528.5 | 82.4% | 5,251.8 | 66.3% | 2,444.2 | 2,166.1 | 88.6% | 1,900.1 | 77.7% |
| Driver reinstall | 224 | 205 | 62 | 2,581.2 | 2,053.8 | 79.6% | 809.4 | 31.4% | 582.8 | 487.4 | 83.6% | 230.0 | 39.5% |
| Wi-Fi | 57 | 7 | 1 | 2,977.4 | 316.0 | 10.6% | 0.378 | 0.0% | 816.6 | 117.5 | 14.4% | 0.378 | 0.0% |
| Battery / charger | 21 | 11 | 9 | 450.0 | 173.8 | 38.6% | 171.5 | 38.1% | 84.8 | 29.8 | 35.1% | 27.5 | 32.4% |
| TOTAL | 1,335 | 1,122 | 670 | 51,675.8 | 39,878.0 | 77.2% | 23,412.7 | 45.3% | 12,383.8 | 9,890.3 | 79.9% | 6,322.4 | 51.1% |

**XGBoost** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 612 | 400 | 19,378.0 | 19,006.9 | 98.1% | 12,711.2 | 65.6% | 4,620.1 | 4,542.3 | 98.3% | 2,945.1 | 63.7% |
| Freezing / hanging | 101 | 79 | 39 | 7,988.5 | 7,304.8 | 91.4% | 3,471.2 | 43.5% | 1,839.4 | 1,672.0 | 90.9% | 871.2 | 47.4% |
| Crash / blue screen / restart | 74 | 23 | 3 | 6,886.8 | 1,446.9 | 21.0% | 364.4 | 5.3% | 1,236.3 | 362.9 | 29.4% | 72.0 | 5.8% |
| Boot / power | 76 | 20 | 2 | 3,493.1 | 468.7 | 13.4% | 0.184 | 0.0% | 759.6 | 100.1 | 13.2% | 0.184 | 0.0% |
| Disk space / storage | 164 | 141 | 130 | 7,920.7 | 6,631.7 | 83.7% | 5,799.8 | 73.2% | 2,444.2 | 2,172.1 | 88.9% | 1,991.7 | 81.5% |
| Driver reinstall | 224 | 217 | 76 | 2,581.2 | 2,230.7 | 86.4% | 899.1 | 34.8% | 582.8 | 520.3 | 89.3% | 238.9 | 41.0% |
| Wi-Fi | 57 | 19 | 2 | 2,977.4 | 812.1 | 27.3% | 19.6 | 0.7% | 816.6 | 276.2 | 33.8% | 19.6 | 2.4% |
| Battery / charger | 21 | 5 | 1 | 450.0 | 170.4 | 37.9% | 0.134 | 0.0% | 84.8 | 26.4 | 31.2% | 0.134 | 0.2% |
| TOTAL | 1,335 | 1,116 | 653 | 51,675.8 | 38,072.1 | 73.7% | 23,265.6 | 45.0% | 12,383.8 | 9,672.3 | 78.1% | 6,138.7 | 49.6% |

**logistic regression** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 530 | 247 | 19,378.0 | 16,740.7 | 86.4% | 6,399.9 | 33.0% | 4,620.1 | 3,971.7 | 86.0% | 1,561.5 | 33.8% |
| Freezing / hanging | 101 | 83 | 50 | 7,988.5 | 7,403.8 | 92.7% | 4,740.1 | 59.3% | 1,839.4 | 1,645.0 | 89.4% | 1,106.3 | 60.1% |
| Crash / blue screen / restart | 74 | 28 | 5 | 6,886.8 | 2,056.2 | 29.9% | 152.1 | 2.2% | 1,236.3 | 437.9 | 35.4% | 49.7 | 4.0% |
| Boot / power | 76 | 37 | 18 | 3,493.1 | 1,168.9 | 33.5% | 698.5 | 20.0% | 759.6 | 289.2 | 38.1% | 143.9 | 18.9% |
| Disk space / storage | 164 | 142 | 112 | 7,920.7 | 6,776.1 | 85.5% | 4,803.5 | 60.6% | 2,444.2 | 2,178.8 | 89.1% | 1,709.0 | 69.9% |
| Driver reinstall | 224 | 199 | 59 | 2,581.2 | 1,740.7 | 67.4% | 507.1 | 19.6% | 582.8 | 441.3 | 75.7% | 176.9 | 30.4% |
| Wi-Fi | 57 | 12 | 2 | 2,977.4 | 453.6 | 15.2% | 25.0 | 0.8% | 816.6 | 163.4 | 20.0% | 24.5 | 3.0% |
| Battery / charger | 21 | 4 | 2 | 450.0 | 102.3 | 22.7% | 101.3 | 22.5% | 84.8 | 25.1 | 29.6% | 24.1 | 28.4% |
| TOTAL | 1,335 | 1,035 | 495 | 51,675.8 | 36,442.2 | 70.5% | 17,427.5 | 33.7% | 12,383.8 | 9,152.4 | 73.9% | 4,795.9 | 38.7% |

**rule a (training top 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 618 | 618 | 19,378.0 | 19,378.0 | 100.0% | 19,378.0 | 100.0% | 4,620.1 | 4,620.1 | 100.0% | 4,620.1 | 100.0% |
| Freezing / hanging | 101 | 0 | 0 | 7,988.5 | 0.000 | 0.0% | 0.000 | 0.0% | 1,839.4 | 0.000 | 0.0% | 0.000 | 0.0% |
| Crash / blue screen / restart | 74 | 0 | 0 | 6,886.8 | 0.000 | 0.0% | 0.000 | 0.0% | 1,236.3 | 0.000 | 0.0% | 0.000 | 0.0% |
| Boot / power | 76 | 0 | 0 | 3,493.1 | 0.000 | 0.0% | 0.000 | 0.0% | 759.6 | 0.000 | 0.0% | 0.000 | 0.0% |
| Disk space / storage | 164 | 0 | 0 | 7,920.7 | 0.000 | 0.0% | 0.000 | 0.0% | 2,444.2 | 0.000 | 0.0% | 0.000 | 0.0% |
| Driver reinstall | 224 | 224 | 0 | 2,581.2 | 2,581.2 | 100.0% | 0.000 | 0.0% | 582.8 | 582.8 | 100.0% | 0.000 | 0.0% |
| Wi-Fi | 57 | 57 | 0 | 2,977.4 | 2,977.4 | 100.0% | 0.000 | 0.0% | 816.6 | 816.6 | 100.0% | 0.000 | 0.0% |
| Battery / charger | 21 | 0 | 0 | 450.0 | 0.000 | 0.0% | 0.000 | 0.0% | 84.8 | 0.000 | 0.0% | 0.000 | 0.0% |
| TOTAL | 1,335 | 899 | 618 | 51,675.8 | 24,936.5 | 48.3% | 19,378.0 | 37.5% | 12,383.8 | 6,019.5 | 48.6% | 4,620.1 | 37.3% |

**rule b (own last 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 618 | 579 | 19,378.0 | 19,378.0 | 100.0% | 18,418.9 | 95.1% | 4,620.1 | 4,620.1 | 100.0% | 4,309.5 | 93.3% |
| Freezing / hanging | 101 | 6 | 6 | 7,988.5 | 102.1 | 1.3% | 102.1 | 1.3% | 1,839.4 | 61.1 | 3.3% | 61.1 | 3.3% |
| Crash / blue screen / restart | 74 | 5 | 3 | 6,886.8 | 671.5 | 9.8% | 336.0 | 4.9% | 1,236.3 | 96.0 | 7.8% | 48.0 | 3.9% |
| Boot / power | 76 | 5 | 5 | 3,493.1 | 168.1 | 4.8% | 168.1 | 4.8% | 759.6 | 24.1 | 3.2% | 24.1 | 3.2% |
| Disk space / storage | 164 | 67 | 65 | 7,920.7 | 2,381.7 | 30.1% | 2,087.5 | 26.4% | 2,444.2 | 1,046.8 | 42.8% | 998.8 | 40.9% |
| Driver reinstall | 224 | 223 | 37 | 2,581.2 | 2,581.0 | 100.0% | 298.0 | 11.5% | 582.8 | 582.5 | 100.0% | 61.9 | 10.6% |
| Wi-Fi | 57 | 55 | 6 | 2,977.4 | 2,901.3 | 97.4% | 419.9 | 14.1% | 816.6 | 791.6 | 96.9% | 114.3 | 14.0% |
| Battery / charger | 21 | 1 | 1 | 450.0 | 1.287 | 0.3% | 1.287 | 0.3% | 84.8 | 1.287 | 1.5% | 1.287 | 1.5% |
| TOTAL | 1,335 | 980 | 702 | 51,675.8 | 28,184.9 | 54.5% | 21,831.9 | 42.2% | 12,383.8 | 7,223.6 | 58.3% | 5,619.0 | 45.4% |

**rule c (random 3)** (shares = hours of the named tickets / hours of all scorable tickets, same cap; the column after each hours column)

| issue | scorable | named top-3 | named top-1 | hours scorable, 7 days | hours top-3, 7 days | share | hours top-1, 7 days | share  | hours scorable, 1 day | hours top-3, 1 day | share   | hours top-1, 1 day | share    |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 618 | 266 | 88 | 19,378.0 | 8,160.4 | 42.1% | 3,461.0 | 17.9% | 4,620.1 | 1,997.4 | 43.2% | 747.7 | 16.2% |
| Freezing / hanging | 101 | 44 | 13 | 7,988.5 | 3,811.0 | 47.7% | 1,307.6 | 16.4% | 1,839.4 | 850.8 | 46.3% | 281.7 | 15.3% |
| Crash / blue screen / restart | 74 | 34 | 8 | 6,886.8 | 2,974.1 | 43.2% | 816.6 | 11.9% | 1,236.3 | 532.6 | 43.1% | 141.2 | 11.4% |
| Boot / power | 76 | 27 | 12 | 3,493.1 | 1,145.3 | 32.8% | 372.0 | 10.6% | 759.6 | 313.2 | 41.2% | 118.0 | 15.5% |
| Disk space / storage | 164 | 60 | 19 | 7,920.7 | 2,734.6 | 34.5% | 722.5 | 9.1% | 2,444.2 | 881.1 | 36.0% | 292.5 | 12.0% |
| Driver reinstall | 224 | 86 | 34 | 2,581.2 | 740.3 | 28.7% | 385.1 | 14.9% | 582.8 | 194.9 | 33.4% | 127.7 | 21.9% |
| Wi-Fi | 57 | 23 | 7 | 2,977.4 | 1,419.7 | 47.7% | 411.4 | 13.8% | 816.6 | 353.5 | 43.3% | 117.7 | 14.4% |
| Battery / charger | 21 | 9 | 1 | 450.0 | 174.3 | 38.7% | 4.334 | 1.0% | 84.8 | 30.3 | 35.7% | 4.334 | 5.1% |
| TOTAL | 1,335 | 549 | 182 | 51,675.8 | 21,159.7 | 40.9% | 7,480.5 | 14.5% | 12,383.8 | 5,153.7 | 41.6% | 1,831.0 | 14.8% |

Totals under the four caps, every model and rule (hours of the 1,345 scorable tickets and of those named correctly):

| rule | cap | scorable hours | top-3 named: hours | top-3 share | top-1 named: hours | top-1 share |
|---|---|---|---|---|---|---|
| random forest | uncapped | 102,310.0 | 79,047.6 | 77.3% | 47,170.8 | 46.1% |
| random forest | 7 days | 51,675.8 | 39,878.0 | 77.2% | 23,412.7 | 45.3% |
| random forest | 2 days | 21,253.0 | 16,849.1 | 79.3% | 10,529.7 | 49.5% |
| random forest | 1 day | 12,383.8 | 9,890.3 | 79.9% | 6,322.4 | 51.1% |
| XGBoost | uncapped | 102,310.0 | 74,302.9 | 72.6% | 41,641.7 | 40.7% |
| XGBoost | 7 days | 51,675.8 | 38,072.1 | 73.7% | 23,265.6 | 45.0% |
| XGBoost | 2 days | 21,253.0 | 16,358.0 | 77.0% | 10,292.0 | 48.4% |
| XGBoost | 1 day | 12,383.8 | 9,672.3 | 78.1% | 6,138.7 | 49.6% |
| logistic regression | uncapped | 102,310.0 | 71,552.4 | 69.9% | 36,150.9 | 35.3% |
| logistic regression | 7 days | 51,675.8 | 36,442.2 | 70.5% | 17,427.5 | 33.7% |
| logistic regression | 2 days | 21,253.0 | 15,505.0 | 73.0% | 7,975.4 | 37.5% |
| logistic regression | 1 day | 12,383.8 | 9,152.4 | 73.9% | 4,795.9 | 38.7% |
| rule a (training top 3) | uncapped | 102,310.0 | 40,932.0 | 40.0% | 30,822.1 | 30.1% |
| rule a (training top 3) | 7 days | 51,675.8 | 24,936.5 | 48.3% | 19,378.0 | 37.5% |
| rule a (training top 3) | 2 days | 21,253.0 | 10,259.4 | 48.3% | 7,986.3 | 37.6% |
| rule a (training top 3) | 1 day | 12,383.8 | 6,019.5 | 48.6% | 4,620.1 | 37.3% |
| rule b (own last 3) | uncapped | 102,310.0 | 44,736.9 | 43.7% | 34,446.7 | 33.7% |
| rule b (own last 3) | 7 days | 51,675.8 | 28,184.9 | 54.5% | 21,831.9 | 42.2% |
| rule b (own last 3) | 2 days | 21,253.0 | 12,135.4 | 57.1% | 9,513.1 | 44.8% |
| rule b (own last 3) | 1 day | 12,383.8 | 7,223.6 | 58.3% | 5,619.0 | 45.4% |
| rule c (random 3) | uncapped | 102,310.0 | 42,375.4 | 41.4% | 13,078.2 | 12.8% |
| rule c (random 3) | 7 days | 51,675.8 | 21,159.7 | 40.9% | 7,480.5 | 14.5% |
| rule c (random 3) | 2 days | 21,253.0 | 8,745.1 | 41.1% | 3,088.4 | 14.5% |
| rule c (random 3) | 1 day | 12,383.8 | 5,153.7 | 41.6% | 1,831.0 | 14.8% |

## Table 3. Reconciliation with T4_issue_counts_by_block.csv

T4 counts by the **ISO calendar week the ticket opened** (Monday to Sunday), this document by the **Saturday window** (Saturday to the next Friday). The population P (tickets tied to a PC with a prior reading, rule conflicts removed) and the 8 issue rules are the same; so the two differ only by which block a ticket is put in. A Saturday window W_k covers Saturday and Sunday of ISO week k and Monday-Friday of week k+1, so every block boundary moves by five days: the calendar block holds the Monday-Friday before its first Saturday and misses the Monday-Friday after its last Saturday.

Tickets of the 8 issues, calendar block (rows, T4's rule) against window block (columns, this document):

| calendar block (T4) \ Saturday-window block (here) | before W22 | train W22-W31 | validation W32-W36 | test W37-W41 | live W42-W43 |
|---|---|---|---|---|---|
| before W22 | 6,215 | 0 | 0 | 0 | 0 |
| train W22-W31 | 312 | 4,297 | 0 | 0 | 0 |
| validation W32-W36 | 0 | 389 | 1,504 | 0 | 0 |
| test W37-W41 | 0 | 0 | 294 | 1,383 | 0 |
| live W42-W43 | 0 | 0 | 0 | 326 | 312 |
| after W43 | 0 | 0 | 0 | 0 | 132 |

| block | T4 tickets | rebuilt from P by ISO week | this document (Saturday windows) | difference | in window, not in calendar block | in calendar block, not in window | T4 hours (usable) | hours, this document | hours of tickets moved in | hours of tickets moved out | hours difference |
|---|---|---|---|---|---|---|---|---|---|---|---|
| train W22-W31 | 4,609 | 4,609 | 4,686 | 77 | 389 | 312 | 345,959.9 | 338,571.7 | 30,700.8 | 38,089.0 | -7,388.2 |
| validation W32-W36 | 1,890 | 1,893 | 1,798 | -92 | 294 | 389 | 134,030.5 | 131,373.7 | 14,528.9 | 30,700.8 | -2,656.8 |
| test W37-W41 | 1,662 | 1,677 | 1,709 | 47 | 326 | 294 | 58,027.9 | 81,717.3 | 12,347.1 | 14,528.9 | 23,689.4 |
| live W42-W43 | 608 | 638 | 444 | -164 | 132 | 326 | 10,771.2 | 5,824.6 | 144.7 | 12,347.1 | -4,946.5 |

'Rebuilt from P by ISO week' reproduces T4 exactly for every block, so every difference is a boundary effect: difference = tickets moved in - tickets moved out, and the hours difference = hours moved in - hours moved out.

The four strips that move (Monday-Friday of the first ISO week of a block: T4 puts them in that block, the Saturday windows in the previous block):

| strip | tickets | hours (uncapped) | what happens |
|---|---|---|---|
| Mon 25 May - Fri 29 May (Mon-Fri of W22) | 312 | 38,089.0 | T4 train (ISO W22), before the first Saturday window |
| Mon 3 Aug - Fri 7 Aug (Mon-Fri of W32) | 389 | 30,700.8 | T4 validation (ISO W32), but in the W31 Saturday window = train here |
| Mon 7 Sep - Fri 11 Sep (Mon-Fri of W37) | 294 | 14,528.9 | T4 test (ISO W37), but in the W36 Saturday window = validation here |
| Mon 12 Oct - Fri 16 Oct (Mon-Fri of W42) | 326 | 12,347.1 | T4 live (ISO W42), but in the W41 Saturday window = test here |

**Live W42-W43.** The W43 window runs to 30 Oct, but the latest ticket in P opened 2026-10-28 09:34, so the live block is cut at the end of the pull: it holds Sat 17 Oct to 2026-10-28 here and Mon 12 Oct to Sun 25 Oct in T4 (the 326 tickets of Mon-Fri W42 are in the test block here); the W43 window holds only 151 tickets (Saturday 24 Oct). **Test W37-W41** here = Sat 12 Sep to Fri 16 Oct. The **tickets before the first W22 window** (Mon-Fri 25-29 May) are T4 train but in no block here.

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
| validation W32-W36 | Slow / unresponsive | 836 | 840 | 799 | -37 | 157 | 198 | 27 | 16 |
| validation W32-W36 | Freezing / hanging | 247 | 244 | 222 | -25 | 27 | 49 | 16 | 4 |
| validation W32-W36 | Crash / blue screen / restart | 150 | 152 | 143 | -7 | 26 | 35 | 8 | 7 |
| validation W32-W36 | Boot / power | 187 | 185 | 178 | -9 | 24 | 31 | 13 | 10 |
| validation W32-W36 | Disk space / storage | 216 | 216 | 207 | -9 | 31 | 40 | 6 | 4 |
| validation W32-W36 | Driver reinstall | 268 | 267 | 260 | -8 | 39 | 46 | 16 | 15 |
| validation W32-W36 | Wi-Fi | 111 | 111 | 112 | 1 | 17 | 16 | 6 | 5 |
| validation W32-W36 | Battery / charger | 43 | 43 | 39 | -4 | 4 | 8 | 2 | 1 |
| test W37-W41 | Slow / unresponsive | 918 | 932 | 935 | 17 | 160 | 157 | 63 | 51 |
| test W37-W41 | Freezing / hanging | 221 | 218 | 244 | 23 | 53 | 27 | 36 | 30 |
| test W37-W41 | Crash / blue screen / restart | 132 | 131 | 127 | -5 | 22 | 26 | 26 | 12 |
| test W37-W41 | Boot / power | 146 | 145 | 148 | 2 | 27 | 24 | 17 | 9 |
| test W37-W41 | Disk space / storage | 193 | 197 | 213 | 20 | 47 | 31 | 3 | 3 |
| test W37-W41 | Driver reinstall | 150 | 150 | 150 | 0 | 39 | 39 | 11 | 3 |
| test W37-W41 | Wi-Fi | 92 | 92 | 88 | -4 | 13 | 17 | 10 | 3 |
| test W37-W41 | Battery / charger | 29 | 29 | 32 | 3 | 7 | 4 | 3 | 3 |
| live W42-W43 | Slow / unresponsive | 300 | 323 | 229 | -71 | 66 | 160 | 37 | 22 |
| live W42-W43 | Freezing / hanging | 92 | 95 | 55 | -37 | 13 | 53 | 32 | 19 |
| live W42-W43 | Crash / blue screen / restart | 41 | 41 | 24 | -17 | 5 | 22 | 10 | 6 |
| live W42-W43 | Boot / power | 57 | 61 | 54 | -3 | 20 | 27 | 12 | 11 |
| live W42-W43 | Disk space / storage | 85 | 86 | 49 | -36 | 10 | 47 | 11 | 6 |
| live W42-W43 | Driver reinstall | 68 | 71 | 46 | -22 | 14 | 39 | 4 | 5 |
| live W42-W43 | Wi-Fi | 25 | 25 | 18 | -7 | 6 | 13 | 4 | 5 |
| live W42-W43 | Battery / charger | 16 | 16 | 15 | -1 | 6 | 7 | 2 | 3 |

**Explanation of every difference.** (1) Saturday window against ISO calendar week: the five Monday-Friday days at each block boundary change block (strips above). (2) The first calendar week of train (ISO W22, Mon 25 May) starts five days before the first Saturday window, so its Monday-Friday tickets (312) are in no block here. (3) The live block ends where the ticket pull ends (24 Oct), so the W43 window is nearly empty. (4) Within a block the per-issue rows add up to more than the total in both documents because a ticket with two issues is in both; in 1a each such ticket is counted once under its first issue, so the 1a issue rows differ from T4's issue rows by the two-issue tickets (T4 TOTAL rows are each ticket once and compare directly). (5) T4's 'tickets without a resolved time' counts only an empty resolved_at, as here ('no resolved time'); an unusable resolved time (negative, outside 2026-01-01..2026-10-25) is a separate column here and joins T4's 'no usable resolution'. Nothing else differs: P, the issue rules and the hours rule are those of T4.


*Refresh note: 17 validation tickets are on a PC with enough readings under the new ticket links but have no saved model row (the saved rows belong to the old tickets); they are counted under 'readiness not computed'.*
