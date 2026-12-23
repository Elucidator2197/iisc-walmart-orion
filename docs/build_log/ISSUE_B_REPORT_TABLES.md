# Issue B round 1: report tables with actual hours (no cap)

Written for the project team. Produced by `src/ew/issue_b/report_tables.py` (local store only; read-only; no PC names, serials, user names, ticket numbers or ticket text). CSV: docs/build_log/ISSUE_B_REPORT_TABLES.csv. Numbers that ISSUE_B_TICKET_HOURS.csv already holds (tickets, no-resolved-time, uncapped hours, scorable splits of train and validation, validation named counts and hours) are recomputed here and checked against it (end of this document).

## Definitions

- **Tickets** = population P tickets of the 8 issues, each in the Saturday window it opened in (window = Saturday S up to S+7 days), each counted once under its first issue in training-block order (Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger). Blocks by the Saturday: train W22-W31, validation W32-W36, test W37-W41, live W42-W43.
- **Ticket hours** = resolved_at minus opened_at of that ticket (a ticket with no resolved time is left out of hours and counted; none has an unusable resolved time). **A total = the sum of the hours of the tickets in the group.** No caps. Median = median hours per ticket of the tickets that have hours. **Open over 7 days** = a ticket whose hours are above 168 (its resolution took more than 7 days); the next column is the sum of those tickets' hours.
- **Scorable** = Windows registry PC with 7 or more days of readings in the 43-day window ending 3 days before S. For test and live this used only the registry and the count of days with readings (no reading values, no predictions). **Named correctly** (validation) = one of the ticket's issues is the model's first choice (top 1) or among its three highest (top 3), the round 1 rule; the saved validation predictions of the best settings of round 1 were used, and the reference rules a (training top 3), b (own last 3), c (random 3).

## Table 1. Tickets and hours per block and issue

**train W22-W31**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 4,686 | 49 | 3,550 | 923 | 213 | 338,571.7 | 1.5 | 555 | 264,195.4 |
| Slow / unresponsive | 2,129 | 14 | 1,629 | 426 | 74 | 156,639.6 | 1.2 | 278 | 124,337.6 |
| Freezing / hanging | 260 | 2 | 128 | 127 | 5 | 21,912.7 | 0.9 | 34 | 19,015.5 |
| Crash / blue screen / restart | 263 | 7 | 182 | 62 | 19 | 39,604.2 | 30.0 | 64 | 32,961.1 |
| Boot / power | 311 | 10 | 186 | 114 | 11 | 24,681.7 | 1.1 | 33 | 20,813.6 |
| Disk space / storage | 451 | 3 | 363 | 81 | 7 | 25,931.5 | 6.1 | 44 | 19,066.2 |
| Driver reinstall | 910 | 5 | 815 | 12 | 83 | 45,151.4 | 0.9 | 63 | 32,207.7 |
| Wi-Fi | 278 | 7 | 195 | 70 | 13 | 23,640.4 | 8.6 | 38 | 15,613.8 |
| Battery / charger | 84 | 1 | 52 | 31 | 1 | 1,010.3 | 0.6 | 1 | 179.9 |

**validation W32-W36**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,787 | 119 | 1,345 | 369 | 73 | 104,998.9 | 1.1 | 190 | 79,134.8 |
| Slow / unresponsive | 787 | 41 | 624 | 135 | 28 | 32,194.2 | 0.7 | 62 | 20,862.4 |
| Freezing / hanging | 155 | 11 | 102 | 52 | 1 | 27,666.0 | 19.7 | 32 | 25,264.4 |
| Crash / blue screen / restart | 108 | 12 | 74 | 27 | 7 | 16,574.7 | 56.9 | 37 | 14,921.2 |
| Boot / power | 160 | 16 | 78 | 78 | 4 | 7,945.0 | 1.9 | 13 | 4,829.3 |
| Disk space / storage | 195 | 5 | 164 | 28 | 3 | 9,727.0 | 16.9 | 22 | 5,308.9 |
| Driver reinstall | 252 | 21 | 225 | 5 | 22 | 4,655.5 | 0.3 | 10 | 3,837.1 |
| Wi-Fi | 95 | 10 | 57 | 31 | 7 | 5,670.9 | 19.4 | 13 | 3,897.7 |
| Battery / charger | 35 | 3 | 21 | 13 | 1 | 565.5 | 0.6 | 1 | 213.8 |

**test W37-W41**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,696 | 113 | 1,273 | 368 | 55 | 64,917.7 | 1.6 | 156 | 38,074.2 |
| Slow / unresponsive | 923 | 60 | 712 | 181 | 30 | 31,940.7 | 0.9 | 77 | 18,509.7 |
| Freezing / hanging | 121 | 11 | 76 | 41 | 4 | 4,875.8 | 17.5 | 7 | 1,588.1 |
| Crash / blue screen / restart | 70 | 13 | 46 | 24 | 0 | 4,396.5 | 24.5 | 15 | 3,321.5 |
| Boot / power | 132 | 12 | 69 | 57 | 6 | 5,884.5 | 3.3 | 16 | 4,036.7 |
| Disk space / storage | 204 | 6 | 180 | 19 | 5 | 8,796.9 | 10.0 | 16 | 4,264.0 |
| Driver reinstall | 140 | 5 | 131 | 2 | 7 | 4,215.1 | 0.8 | 13 | 3,169.5 |
| Wi-Fi | 77 | 3 | 40 | 35 | 2 | 4,698.9 | 4.8 | 12 | 3,184.7 |
| Battery / charger | 29 | 3 | 19 | 9 | 1 | 109.4 | 0.6 | 0 | 0.0 |

**live W42-W43**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 288 | 60 | 211 | 62 | 15 | 2,212.1 | 0.8 | 0 | 0.0 |
| Slow / unresponsive | 146 | 23 | 110 | 28 | 8 | 1,037.2 | 0.4 | 0 | 0.0 |
| Freezing / hanging | 18 | 8 | 11 | 7 | 0 | 88.1 | 4.0 | 0 | 0.0 |
| Crash / blue screen / restart | 14 | 5 | 7 | 7 | 0 | 194.5 | 20.9 | 0 | 0.0 |
| Boot / power | 29 | 9 | 17 | 11 | 1 | 85.6 | 0.8 | 0 | 0.0 |
| Disk space / storage | 38 | 7 | 33 | 3 | 2 | 543.2 | 7.5 | 0 | 0.0 |
| Driver reinstall | 25 | 4 | 22 | 1 | 2 | 218.0 | 0.5 | 0 | 0.0 |
| Wi-Fi | 10 | 4 | 4 | 4 | 2 | 33.9 | 1.7 | 0 | 0.0 |
| Battery / charger | 8 | 0 | 7 | 1 | 0 | 11.5 | 0.5 | 0 | 0.0 |

## Table 2. Validation (W32-W36): tickets named correctly and their hours

Per rule: the scorable tickets with their total hours; the tickets named correctly in the top 3 and in the top 1 (count, tickets without a resolved time, total hours, share of the scorable hours, median hours per ticket, tickets open over 7 days and their hours).

**random forest**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 1,131 | 68 | 65,868.6 | 75.7% | 0.9 | 107 | 49,598.2 | 679 | 38 | 41,534.6 | 47.8% | 1.6 | 65 | 31,550.3 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 622 | 33 | 24,246.1 | 100.0% | 0.7 | 45 | 15,273.2 | 412 | 22 | 14,756.7 | 60.9% | 0.6 | 30 | 9,575.6 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 84 | 8 | 25,767.2 | 98.1% | 67.6 | 29 | 23,989.1 | 62 | 5 | 20,222.3 | 77.0% | 47.7 | 21 | 18,910.9 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 33 | 8 | 3,694.7 | 27.1% | 71.9 | 11 | 3,326.9 | 3 | 1 | 235.3 | 1.7% | 117.6 | 1 | 234.4 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 30 | 4 | 2,150.0 | 38.6% | 0.3 | 2 | 1,648.3 | 4 | 1 | 0.3 | 0.0% | 0.1 | 0 | 0.0 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 138 | 2 | 7,094.5 | 76.6% | 23.9 | 14 | 3,192.5 | 126 | 1 | 5,549.2 | 59.9% | 21.1 | 11 | 2,251.9 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 206 | 13 | 2,380.6 | 68.9% | 0.3 | 5 | 1,954.4 | 62 | 8 | 553.1 | 16.0% | 0.3 | 1 | 363.8 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 7 | 0 | 316.0 | 7.5% | 24.5 | 0 | 0.0 | 1 | 0 | 0.4 | 0.0% | 0.4 | 0 | 0.0 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 11 | 0 | 219.6 | 67.0% | 0.2 | 1 | 213.8 | 9 | 0 | 217.3 | 66.3% | 0.2 | 1 | 213.8 |

**XGBoost**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 1,125 | 65 | 62,415.9 | 71.8% | 0.9 | 101 | 46,530.5 | 660 | 29 | 36,857.2 | 42.4% | 1.2 | 62 | 26,212.2 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 618 | 33 | 23,875.7 | 98.5% | 0.6 | 45 | 15,273.2 | 405 | 19 | 17,371.6 | 71.6% | 0.6 | 33 | 11,500.4 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 80 | 7 | 24,542.3 | 93.4% | 70.2 | 28 | 22,795.4 | 40 | 3 | 12,373.4 | 47.1% | 65.0 | 14 | 11,436.2 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 23 | 5 | 1,536.0 | 11.3% | 26.5 | 3 | 1,051.4 | 3 | 0 | 430.8 | 3.2% | 124.5 | 1 | 234.4 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 21 | 2 | 493.9 | 8.9% | 0.2 | 1 | 193.1 | 3 | 0 | 0.2 | 0.0% | 0.1 | 0 | 0.0 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 141 | 2 | 7,136.6 | 77.1% | 23.7 | 15 | 3,299.4 | 130 | 1 | 6,382.5 | 68.9% | 22.5 | 14 | 3,041.2 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 218 | 16 | 2,558.7 | 74.1% | 0.3 | 6 | 2,123.6 | 76 | 6 | 279.0 | 8.1% | 0.3 | 0 | 0.0 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 19 | 0 | 2,056.6 | 49.1% | 19.4 | 2 | 1,580.5 | 2 | 0 | 19.6 | 0.5% | 9.8 | 0 | 0.0 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 5 | 0 | 216.2 | 66.0% | 0.9 | 1 | 213.8 | 1 | 0 | 0.1 | 0.0% | 0.1 | 0 | 0.0 |

**logistic regression**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 1,044 | 60 | 60,124.8 | 69.1% | 1.0 | 102 | 45,579.0 | 502 | 24 | 30,666.5 | 35.3% | 1.8 | 44 | 22,750.2 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 536 | 32 | 20,591.8 | 84.9% | 0.6 | 39 | 13,247.6 | 253 | 16 | 6,972.6 | 28.8% | 0.6 | 13 | 4,083.6 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 84 | 7 | 24,808.4 | 94.4% | 65.0 | 28 | 22,962.5 | 50 | 3 | 17,115.9 | 65.2% | 72.0 | 19 | 15,917.8 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 28 | 0 | 3,492.3 | 25.6% | 26.7 | 9 | 2,948.1 | 5 | 0 | 152.1 | 1.1% | 1.5 | 0 | 0.0 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 38 | 3 | 1,521.2 | 27.3% | 0.4 | 5 | 1,192.3 | 19 | 1 | 885.0 | 15.9% | 0.3 | 3 | 690.5 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 142 | 2 | 7,433.4 | 80.3% | 23.1 | 16 | 3,619.8 | 112 | 1 | 5,243.4 | 56.6% | 21.8 | 9 | 2,058.4 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 200 | 16 | 1,689.8 | 48.9% | 0.3 | 4 | 1,408.8 | 59 | 3 | 171.1 | 5.0% | 0.3 | 0 | 0.0 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 12 | 0 | 485.5 | 11.6% | 19.6 | 1 | 199.9 | 2 | 0 | 25.0 | 0.6% | 12.5 | 0 | 0.0 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 4 | 0 | 102.3 | 31.2% | 0.5 | 0 | 0.0 | 2 | 0 | 101.3 | 30.9% | 50.7 | 0 | 0.0 |

**rule a (training top 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 906 | 54 | 31,891.4 | 36.7% | 0.6 | 62 | 21,406.1 | 624 | 33 | 24,246.8 | 27.9% | 0.7 | 45 | 15,273.2 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 624 | 33 | 24,246.8 | 100.0% | 0.7 | 45 | 15,273.2 | 624 | 33 | 24,246.8 | 100.0% | 0.7 | 45 | 15,273.2 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 225 | 16 | 3,453.6 | 100.0% | 0.3 | 8 | 3,004.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 57 | 5 | 4,191.0 | 100.0% | 21.2 | 9 | 3,128.8 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |

**rule b (own last 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 987 | 57 | 35,420.6 | 40.7% | 0.7 | 68 | 22,969.5 | 708 | 40 | 27,412.5 | 31.5% | 0.8 | 51 | 17,450.8 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 624 | 33 | 24,246.8 | 100.0% | 0.7 | 45 | 15,273.2 | 585 | 32 | 23,287.8 | 96.0% | 0.7 | 45 | 15,273.2 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 6 | 0 | 102.1 | 0.4% | 8.4 | 0 | 0.0 | 6 | 0 | 102.1 | 0.4% | 8.4 | 0 | 0.0 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 5 | 1 | 630.3 | 4.6% | 193.0 | 2 | 462.8 | 3 | 1 | 244.2 | 1.8% | 122.1 | 1 | 244.2 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 5 | 1 | 193.3 | 3.5% | 0.1 | 1 | 193.1 | 5 | 1 | 193.3 | 3.5% | 0.1 | 1 | 193.1 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 67 | 1 | 2,678.6 | 28.9% | 21.5 | 3 | 907.4 | 65 | 1 | 2,147.6 | 23.2% | 20.5 | 2 | 502.5 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 224 | 16 | 3,453.4 | 100.0% | 0.3 | 8 | 3,004.0 | 37 | 4 | 191.8 | 5.6% | 0.4 | 1 | 177.9 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 55 | 5 | 4,114.9 | 98.2% | 21.2 | 9 | 3,128.8 | 6 | 1 | 1,244.6 | 29.7% | 22.9 | 1 | 1,059.9 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 1 | 0 | 1.3 | 0.4% | 1.3 | 0 | 0.0 | 1 | 0 | 1.3 | 0.4% | 1.3 | 0 | 0.0 |

**rule c (random 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,345 | 88 | 86,957.2 | 1.1 | 154 | 67,860.2 | 545 | 37 | 39,421.9 | 45.3% | 1.3 | 71 | 31,656.9 | 173 | 11 | 11,609.2 | 13.4% | 1.1 | 22 | 8,970.2 |
| Slow / unresponsive | 624 | 33 | 24,246.8 | 0.7 | 45 | 15,273.2 | 266 | 19 | 11,102.9 | 45.8% | 0.8 | 22 | 7,300.0 | 84 | 8 | 3,665.2 | 15.1% | 0.6 | 8 | 2,495.5 |
| Freezing / hanging | 102 | 9 | 26,270.1 | 39.3 | 30 | 24,297.0 | 43 | 1 | 13,857.8 | 52.8% | 83.2 | 15 | 12,649.6 | 14 | 0 | 3,792.9 | 14.4% | 84.8 | 4 | 3,210.4 |
| Crash / blue screen / restart | 74 | 11 | 13,643.3 | 148.8 | 30 | 12,714.1 | 34 | 6 | 6,664.9 | 48.9% | 180.0 | 15 | 6,277.1 | 8 | 1 | 1,723.9 | 12.6% | 262.8 | 4 | 1,702.7 |
| Boot / power | 78 | 10 | 5,566.4 | 1.2 | 10 | 4,089.2 | 28 | 3 | 2,360.7 | 42.4% | 24.3 | 5 | 1,730.7 | 12 | 1 | 747.7 | 13.4% | 24.3 | 2 | 508.0 |
| Disk space / storage | 164 | 2 | 9,258.2 | 22.2 | 21 | 5,140.0 | 51 | 0 | 3,074.3 | 33.2% | 18.9 | 7 | 1,820.0 | 15 | 0 | 809.2 | 8.7% | 23.7 | 1 | 309.9 |
| Driver reinstall | 225 | 16 | 3,453.6 | 0.3 | 8 | 3,004.0 | 92 | 6 | 322.6 | 9.3% | 0.3 | 1 | 177.9 | 31 | 1 | 52.5 | 1.5% | 0.3 | 0 | 0.0 |
| Wi-Fi | 57 | 5 | 4,191.0 | 21.2 | 9 | 3,128.8 | 24 | 2 | 2,030.6 | 48.5% | 21.4 | 6 | 1,701.7 | 8 | 0 | 813.4 | 19.4% | 23.5 | 3 | 743.8 |
| Battery / charger | 21 | 2 | 327.8 | 0.5 | 1 | 213.8 | 7 | 0 | 8.1 | 2.5% | 0.5 | 0 | 0.0 | 1 | 0 | 4.3 | 1.3% | 4.3 | 0 | 0.0 |

## Table 3. Random forest minus rule b (own last 3), validation

Positive = the forest names more tickets / more hours than rule b. Scorable tickets per issue are the same for both.

| issue | top-3 tickets: forest | top-3 tickets: rule b | top-3 tickets: forest - rule b | top-3 hours: forest | top-3 hours: rule b | top-3 hours: forest - rule b | top-1 tickets: forest | top-1 tickets: rule b | top-1 tickets: forest - rule b | top-1 hours: forest | top-1 hours: rule b | top-1 hours: forest - rule b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,131 | 987 | 144 | 65,868.6 | 35,420.6 | 30,448.0 | 679 | 708 | -29 | 41,534.6 | 27,412.5 | 14,122.1 |
| Slow / unresponsive | 622 | 624 | -2 | 24,246.1 | 24,246.8 | -0.8 | 412 | 585 | -173 | 14,756.7 | 23,287.8 | -8,531.1 |
| Freezing / hanging | 84 | 6 | 78 | 25,767.2 | 102.1 | 25,665.1 | 62 | 6 | 56 | 20,222.3 | 102.1 | 20,120.2 |
| Crash / blue screen / restart | 33 | 5 | 28 | 3,694.7 | 630.3 | 3,064.4 | 3 | 3 | 0 | 235.3 | 244.2 | -8.9 |
| Boot / power | 30 | 5 | 25 | 2,150.0 | 193.3 | 1,956.7 | 4 | 5 | -1 | 0.3 | 193.3 | -192.9 |
| Disk space / storage | 138 | 67 | 71 | 7,094.5 | 2,678.6 | 4,415.9 | 126 | 65 | 61 | 5,549.2 | 2,147.6 | 3,401.7 |
| Driver reinstall | 206 | 224 | -18 | 2,380.6 | 3,453.4 | -1,072.8 | 62 | 37 | 25 | 553.1 | 191.8 | 361.3 |
| Wi-Fi | 7 | 55 | -48 | 316.0 | 4,114.9 | -3,798.9 | 1 | 6 | -5 | 0.4 | 1,244.6 | -1,244.2 |
| Battery / charger | 11 | 1 | 10 | 219.6 | 1.3 | 218.3 | 9 | 1 | 8 | 217.3 | 1.3 | 216.0 |

## Check against ISSUE_B_TICKET_HOURS.csv

20 of 20 compared totals are identical (the registry/readings split of train and validation and the test and live scorable counts are new here; the train and validation splits equal the earlier ones: train 3550 scorable, validation 1345).

| item | tickets (earlier / now) | uncapped hours (earlier / now) | same |
|---|---|---|---|
| train W22-W31 / TOTAL | 4686 / 4686 | 338,571.7 / 338,571.7 | yes |
| train W22-W31 / Slow / unresponsive | 2129 / 2129 | 156,639.6 / 156,639.6 | yes |
| train W22-W31 / Freezing / hanging | 260 / 260 | 21,912.7 / 21,912.7 | yes |
| train W22-W31 / Crash / blue screen / restart | 263 / 263 | 39,604.2 / 39,604.2 | yes |
| train W22-W31 / Boot / power | 311 / 311 | 24,681.7 / 24,681.7 | yes |
| train W22-W31 / Disk space / storage | 451 / 451 | 25,931.5 / 25,931.5 | yes |
| train W22-W31 / Driver reinstall | 910 / 910 | 45,151.4 / 45,151.4 | yes |
| train W22-W31 / Wi-Fi | 278 / 278 | 23,640.4 / 23,640.4 | yes |
| train W22-W31 / Battery / charger | 84 / 84 | 1,010.3 / 1,010.3 | yes |
| validation W32-W36 / TOTAL | 1787 / 1787 | 104,998.9 / 104,998.9 | yes |
| validation W32-W36 / Slow / unresponsive | 787 / 787 | 32,194.2 / 32,194.2 | yes |
| validation W32-W36 / Freezing / hanging | 155 / 155 | 27,666.0 / 27,666.0 | yes |
| validation W32-W36 / Crash / blue screen / restart | 108 / 108 | 16,574.7 / 16,574.7 | yes |
| validation W32-W36 / Boot / power | 160 / 160 | 7,945.0 / 7,945.0 | yes |
| validation W32-W36 / Disk space / storage | 195 / 195 | 9,727.0 / 9,727.0 | yes |
| validation W32-W36 / Driver reinstall | 252 / 252 | 4,655.5 / 4,655.5 | yes |
| validation W32-W36 / Wi-Fi | 95 / 95 | 5,670.9 / 5,670.9 | yes |
| validation W32-W36 / Battery / charger | 35 / 35 | 565.5 / 565.5 | yes |
| validation named top-3 total, random forest | 1131 / 1131 | 65,868.6 / 65,868.6 | yes |
| validation named top-3 total, rule b (own last 3) | 987 / 987 | 35,420.6 / 35,420.6 | yes |

