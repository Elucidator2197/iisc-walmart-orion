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
| TOTAL | 1,798 | 57 | 1,335 | 373 | 73 | 131,373.7 | 1.4 | 243 | 102,570.0 |
| Slow / unresponsive | 799 | 16 | 618 | 139 | 28 | 45,311.1 | 0.8 | 90 | 32,515.8 |
| Freezing / hanging | 154 | 2 | 101 | 52 | 1 | 30,564.7 | 20.6 | 37 | 27,859.7 |
| Crash / blue screen / restart | 108 | 5 | 74 | 26 | 7 | 18,997.6 | 72.0 | 41 | 16,930.4 |
| Boot / power | 158 | 10 | 76 | 78 | 4 | 9,287.6 | 2.1 | 16 | 5,927.6 |
| Disk space / storage | 198 | 4 | 164 | 29 | 3 | 10,427.8 | 18.5 | 23 | 5,677.7 |
| Driver reinstall | 251 | 15 | 224 | 5 | 22 | 6,722.3 | 0.3 | 15 | 5,788.3 |
| Wi-Fi | 95 | 4 | 57 | 31 | 7 | 8,807.4 | 21.2 | 18 | 6,967.0 |
| Battery / charger | 35 | 1 | 21 | 13 | 1 | 1,255.2 | 0.6 | 3 | 903.4 |

**test W37-W41**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,709 | 87 | 1,281 | 372 | 56 | 81,717.3 | 1.8 | 194 | 54,782.7 |
| Slow / unresponsive | 935 | 51 | 721 | 183 | 31 | 40,866.5 | 0.9 | 98 | 27,389.3 |
| Freezing / hanging | 122 | 11 | 76 | 42 | 4 | 5,567.0 | 18.5 | 8 | 2,257.8 |
| Crash / blue screen / restart | 71 | 6 | 46 | 25 | 0 | 7,557.1 | 30.0 | 22 | 6,458.6 |
| Boot / power | 130 | 7 | 67 | 57 | 6 | 7,493.6 | 3.5 | 19 | 5,645.7 |
| Disk space / storage | 205 | 3 | 181 | 19 | 5 | 10,201.9 | 12.4 | 20 | 5,669.1 |
| Driver reinstall | 140 | 3 | 131 | 2 | 7 | 5,223.0 | 0.8 | 15 | 4,177.4 |
| Wi-Fi | 77 | 3 | 40 | 35 | 2 | 4,698.9 | 4.8 | 12 | 3,184.7 |
| Battery / charger | 29 | 3 | 19 | 9 | 1 | 109.4 | 0.6 | 0 | 0.0 |

**live W42-W43**

| issue | tickets | no resolved time | scorable | not scorable: not a Windows registry PC | not scorable: under 7 days of readings | total hours | median h per ticket | tickets open over 7 days | hours of those |
|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 444 | 65 | 312 | 110 | 22 | 5,824.6 | 0.7 | 2 | 375.9 |
| Slow / unresponsive | 229 | 22 | 162 | 56 | 11 | 3,116.5 | 0.4 | 0 | 0.0 |
| Freezing / hanging | 29 | 9 | 15 | 14 | 0 | 183.6 | 1.4 | 0 | 0.0 |
| Crash / blue screen / restart | 17 | 5 | 9 | 8 | 0 | 304.1 | 22.2 | 0 | 0.0 |
| Boot / power | 51 | 11 | 26 | 21 | 4 | 723.8 | 1.5 | 2 | 375.9 |
| Disk space / storage | 49 | 6 | 44 | 3 | 2 | 969.8 | 7.7 | 0 | 0.0 |
| Driver reinstall | 40 | 5 | 37 | 1 | 2 | 298.8 | 0.3 | 0 | 0.0 |
| Wi-Fi | 15 | 5 | 8 | 4 | 3 | 214.0 | 1.8 | 0 | 0.0 |
| Battery / charger | 14 | 2 | 11 | 3 | 0 | 14.1 | 0.4 | 0 | 0.0 |

## Table 2. Validation (W32-W36): tickets named correctly and their hours

Per rule: the scorable tickets with their total hours; the tickets named correctly in the top 3 and in the top 1 (count, tickets without a resolved time, total hours, share of the scorable hours, median hours per ticket, tickets open over 7 days and their hours).

**random forest**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 1,122 | 26 | 79,047.6 | 77.3% | 1.1 | 131 | 61,177.6 | 670 | 14 | 47,170.8 | 46.1% | 1.8 | 75 | 36,358.1 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 616 | 11 | 30,821.3 | 100.0% | 0.7 | 58 | 21,188.1 | 404 | 8 | 17,826.1 | 57.8% | 0.6 | 36 | 12,361.6 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 83 | 0 | 28,468.5 | 98.3% | 91.6 | 33 | 26,387.0 | 61 | 0 | 21,541.9 | 74.4% | 70.2 | 23 | 20,048.5 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 33 | 3 | 5,324.6 | 34.5% | 144.7 | 13 | 4,543.1 | 3 | 0 | 375.8 | 2.4% | 140.5 | 1 | 234.4 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 29 | 4 | 2,149.9 | 33.5% | 0.3 | 2 | 1,648.3 | 4 | 1 | 0.3 | 0.0% | 0.1 | 0 | 0.0 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 138 | 0 | 7,569.8 | 77.8% | 23.9 | 15 | 3,561.3 | 126 | 0 | 5,655.7 | 58.1% | 21.5 | 11 | 2,251.9 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 205 | 8 | 4,177.8 | 79.6% | 0.3 | 9 | 3,636.0 | 62 | 5 | 1,553.2 | 29.6% | 0.3 | 3 | 1,247.8 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 7 | 0 | 316.0 | 6.5% | 24.5 | 0 | 0.0 | 1 | 0 | 0.4 | 0.0% | 0.4 | 0 | 0.0 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 11 | 0 | 219.6 | 27.2% | 0.2 | 1 | 213.8 | 9 | 0 | 217.3 | 26.9% | 0.2 | 1 | 213.8 |

**XGBoost**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 1,116 | 26 | 74,302.9 | 72.6% | 1.0 | 124 | 57,062.8 | 653 | 9 | 41,641.7 | 40.7% | 1.4 | 72 | 30,472.1 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 612 | 11 | 30,450.9 | 98.8% | 0.7 | 58 | 21,188.1 | 400 | 7 | 20,757.7 | 67.3% | 0.7 | 40 | 14,766.5 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 79 | 0 | 27,122.2 | 93.6% | 91.6 | 32 | 25,193.4 | 39 | 0 | 12,555.4 | 43.3% | 72.0 | 14 | 11,436.2 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 23 | 2 | 1,995.3 | 12.9% | 46.3 | 4 | 1,220.5 | 3 | 0 | 430.8 | 2.8% | 124.5 | 1 | 234.4 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 20 | 2 | 493.8 | 7.7% | 0.2 | 1 | 193.1 | 2 | 0 | 0.2 | 0.0% | 0.1 | 0 | 0.0 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 141 | 0 | 7,611.9 | 78.2% | 23.9 | 16 | 3,668.2 | 130 | 0 | 6,489.0 | 66.7% | 23.1 | 14 | 3,041.2 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 217 | 11 | 4,355.9 | 83.0% | 0.3 | 10 | 3,805.3 | 76 | 2 | 1,388.9 | 26.5% | 0.3 | 3 | 993.8 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 19 | 0 | 2,056.6 | 42.3% | 19.4 | 2 | 1,580.5 | 2 | 0 | 19.6 | 0.4% | 9.8 | 0 | 0.0 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 5 | 0 | 216.2 | 26.8% | 0.9 | 1 | 213.8 | 1 | 0 | 0.1 | 0.0% | 0.1 | 0 | 0.0 |

**logistic regression**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 1,035 | 24 | 71,552.4 | 69.9% | 1.1 | 124 | 55,942.2 | 495 | 5 | 36,150.9 | 35.3% | 2.2 | 54 | 27,795.4 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 530 | 10 | 27,167.1 | 88.1% | 0.7 | 52 | 19,162.4 | 247 | 3 | 10,804.6 | 35.1% | 0.6 | 20 | 7,764.7 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 83 | 0 | 27,388.3 | 94.5% | 90.4 | 32 | 25,360.5 | 50 | 0 | 18,124.4 | 62.6% | 91.0 | 20 | 16,744.3 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 28 | 0 | 3,492.3 | 22.6% | 26.7 | 9 | 2,948.1 | 5 | 0 | 152.1 | 1.0% | 1.5 | 0 | 0.0 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 37 | 3 | 1,521.2 | 23.7% | 0.5 | 5 | 1,192.3 | 18 | 1 | 885.0 | 13.8% | 0.4 | 3 | 690.5 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 142 | 0 | 7,908.7 | 81.3% | 23.8 | 17 | 3,988.6 | 112 | 0 | 5,349.9 | 55.0% | 22.2 | 9 | 2,058.4 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 199 | 11 | 3,487.1 | 66.4% | 0.3 | 8 | 3,090.4 | 59 | 1 | 708.7 | 13.5% | 0.3 | 2 | 537.6 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 12 | 0 | 485.5 | 10.0% | 19.6 | 1 | 199.9 | 2 | 0 | 25.0 | 0.5% | 12.5 | 0 | 0.0 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 4 | 0 | 102.3 | 12.7% | 0.5 | 0 | 0.0 | 2 | 0 | 101.3 | 12.6% | 50.7 | 0 | 0.0 |

**rule a (training top 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 899 | 24 | 40,932.0 | 40.0% | 0.6 | 81 | 29,603.5 | 618 | 11 | 30,822.1 | 30.1% | 0.7 | 58 | 21,188.1 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 618 | 11 | 30,822.1 | 100.0% | 0.7 | 58 | 21,188.1 | 618 | 11 | 30,822.1 | 100.0% | 0.7 | 58 | 21,188.1 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 224 | 11 | 5,250.8 | 100.0% | 0.3 | 12 | 4,685.7 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 57 | 2 | 4,859.1 | 100.0% | 22.9 | 11 | 3,729.7 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 | 0 | 0 | 0.0 | 0.0% |  | 0 | 0.0 |

**rule b (own last 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 980 | 25 | 44,736.9 | 43.7% | 0.7 | 88 | 31,335.9 | 702 | 14 | 34,446.7 | 33.7% | 0.9 | 65 | 23,534.8 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 618 | 11 | 30,822.1 | 100.0% | 0.7 | 58 | 21,188.1 | 579 | 10 | 29,863.0 | 96.9% | 0.7 | 58 | 21,188.1 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 6 | 0 | 102.1 | 0.4% | 8.4 | 0 | 0.0 | 6 | 0 | 102.1 | 0.4% | 8.4 | 0 | 0.0 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 5 | 0 | 799.4 | 5.2% | 169.1 | 3 | 631.9 | 3 | 0 | 413.3 | 2.7% | 169.1 | 2 | 413.3 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 5 | 1 | 193.3 | 3.0% | 0.1 | 1 | 193.1 | 5 | 1 | 193.3 | 3.0% | 0.1 | 1 | 193.1 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 67 | 0 | 2,785.1 | 28.6% | 21.8 | 3 | 907.4 | 65 | 0 | 2,254.1 | 23.2% | 21.1 | 2 | 502.5 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 223 | 11 | 5,250.6 | 100.0% | 0.3 | 12 | 4,685.7 | 37 | 3 | 307.9 | 5.9% | 0.4 | 1 | 177.9 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 55 | 2 | 4,783.0 | 98.4% | 22.9 | 11 | 3,729.7 | 6 | 0 | 1,311.8 | 27.0% | 45.1 | 1 | 1,059.9 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 1 | 0 | 1.3 | 0.2% | 1.3 | 0 | 0.0 | 1 | 0 | 1.3 | 0.2% | 1.3 | 0 | 0.0 |

**rule c (random 3)**

| issue | scorable | no time | scorable hours | median h | over 7 d | over 7 d hours | top-3 named | top-3 no time | top-3 hours | top-3 share of scorable hours | top-3 median h | top-3 over 7 d | top-3 over 7 d hours | top-1 named | top-1 no time | top-1 hours | top-1 share of scorable hours | top-1 median h | top-1 over 7 d | top-1 over 7 d hours |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,335 | 38 | 102,310.0 | 1.3 | 184 | 81,546.2 | 549 | 22 | 42,375.4 | 41.4% | 1.6 | 73 | 33,479.7 | 182 | 4 | 13,078.2 | 12.8% | 1.9 | 22 | 9,293.8 |
| Slow / unresponsive | 618 | 11 | 30,822.1 | 0.7 | 58 | 21,188.1 | 266 | 6 | 12,856.1 | 41.7% | 0.8 | 23 | 8,559.7 | 88 | 1 | 5,095.7 | 16.5% | 0.9 | 10 | 3,314.7 |
| Freezing / hanging | 101 | 1 | 28,971.5 | 45.0 | 34 | 26,694.9 | 44 | 1 | 13,247.7 | 45.7% | 90.4 | 16 | 12,124.6 | 13 | 0 | 3,984.9 | 13.8% | 115.2 | 5 | 3,517.3 |
| Crash / blue screen / restart | 74 | 5 | 15,442.3 | 149.8 | 33 | 14,099.5 | 34 | 3 | 7,500.8 | 48.6% | 140.5 | 15 | 7,046.8 | 8 | 0 | 1,847.3 | 12.0% | 193.1 | 4 | 1,702.7 |
| Boot / power | 76 | 7 | 6,423.9 | 1.5 | 12 | 4,946.7 | 27 | 3 | 1,803.4 | 28.1% | 22.8 | 2 | 994.1 | 12 | 1 | 372.0 | 5.8% | 0.2 | 0 | 0.0 |
| Disk space / storage | 164 | 0 | 9,733.5 | 23.1 | 22 | 5,508.8 | 60 | 0 | 3,468.9 | 35.6% | 20.5 | 8 | 2,078.3 | 19 | 0 | 864.4 | 8.9% | 23.7 | 1 | 309.9 |
| Driver reinstall | 224 | 11 | 5,250.8 | 0.3 | 12 | 4,685.7 | 86 | 7 | 923.5 | 17.6% | 0.3 | 2 | 519.2 | 34 | 2 | 385.1 | 7.3% | 0.3 | 0 | 0.0 |
| Wi-Fi | 57 | 2 | 4,859.1 | 22.9 | 11 | 3,729.7 | 23 | 1 | 2,089.7 | 43.0% | 25.3 | 6 | 1,678.0 | 7 | 0 | 524.6 | 10.8% | 26.0 | 2 | 449.2 |
| Battery / charger | 21 | 1 | 806.9 | 0.6 | 2 | 692.8 | 9 | 1 | 485.4 | 60.2% | 0.4 | 1 | 479.0 | 1 | 0 | 4.3 | 0.5% | 4.3 | 0 | 0.0 |

## Table 3. Random forest minus rule b (own last 3), validation

Positive = the forest names more tickets / more hours than rule b. Scorable tickets per issue are the same for both.

| issue | top-3 tickets: forest | top-3 tickets: rule b | top-3 tickets: forest - rule b | top-3 hours: forest | top-3 hours: rule b | top-3 hours: forest - rule b | top-1 tickets: forest | top-1 tickets: rule b | top-1 tickets: forest - rule b | top-1 hours: forest | top-1 hours: rule b | top-1 hours: forest - rule b |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,122 | 980 | 142 | 79,047.6 | 44,736.9 | 34,310.8 | 670 | 702 | -32 | 47,170.8 | 34,446.7 | 12,724.1 |
| Slow / unresponsive | 616 | 618 | -2 | 30,821.3 | 30,822.1 | -0.8 | 404 | 579 | -175 | 17,826.1 | 29,863.0 | -12,036.9 |
| Freezing / hanging | 83 | 6 | 77 | 28,468.5 | 102.1 | 28,366.5 | 61 | 6 | 55 | 21,541.9 | 102.1 | 21,439.9 |
| Crash / blue screen / restart | 33 | 5 | 28 | 5,324.6 | 799.4 | 4,525.2 | 3 | 3 | 0 | 375.8 | 413.3 | -37.5 |
| Boot / power | 29 | 5 | 24 | 2,149.9 | 193.3 | 1,956.7 | 4 | 5 | -1 | 0.3 | 193.3 | -192.9 |
| Disk space / storage | 138 | 67 | 71 | 7,569.8 | 2,785.1 | 4,784.7 | 126 | 65 | 61 | 5,655.7 | 2,254.1 | 3,401.7 |
| Driver reinstall | 205 | 223 | -18 | 4,177.8 | 5,250.6 | -1,072.8 | 62 | 37 | 25 | 1,553.2 | 307.9 | 1,245.3 |
| Wi-Fi | 7 | 55 | -48 | 316.0 | 4,783.0 | -4,467.0 | 1 | 6 | -5 | 0.4 | 1,311.8 | -1,311.4 |
| Battery / charger | 11 | 1 | 10 | 219.6 | 1.3 | 218.3 | 9 | 1 | 8 | 217.3 | 1.3 | 216.0 |

## Check against ISSUE_B_TICKET_HOURS.csv

20 of 20 compared totals are identical (the registry/readings split of train and validation and the test and live scorable counts are new here; the train and validation splits equal the earlier ones: train 3550 scorable, validation 1335).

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
| validation W32-W36 / TOTAL | 1798 / 1798 | 131,373.7 / 131,373.7 | yes |
| validation W32-W36 / Slow / unresponsive | 799 / 799 | 45,311.1 / 45,311.1 | yes |
| validation W32-W36 / Freezing / hanging | 154 / 154 | 30,564.7 / 30,564.7 | yes |
| validation W32-W36 / Crash / blue screen / restart | 108 / 108 | 18,997.6 / 18,997.6 | yes |
| validation W32-W36 / Boot / power | 158 / 158 | 9,287.6 / 9,287.6 | yes |
| validation W32-W36 / Disk space / storage | 198 / 198 | 10,427.8 / 10,427.8 | yes |
| validation W32-W36 / Driver reinstall | 251 / 251 | 6,722.3 / 6,722.3 | yes |
| validation W32-W36 / Wi-Fi | 95 / 95 | 8,807.4 / 8,807.4 | yes |
| validation W32-W36 / Battery / charger | 35 / 35 | 1,255.2 / 1,255.2 | yes |
| validation named top-3 total, random forest | 1122 / 1122 | 79,047.6 / 79,047.6 | yes |
| validation named top-3 total, rule b (own last 3) | 980 / 980 | 44,736.9 / 44,736.9 | yes |


*Refresh note: 17 validation tickets are on a PC with enough readings under the new ticket links but have no saved model row (the saved rows belong to the old tickets); they are counted under 'readiness not computed'.*
