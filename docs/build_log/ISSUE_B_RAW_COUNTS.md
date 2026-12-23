# Issue B: raw counts, hours definitions and resolution fields (validation W32-W36)

Written for the project team. Produced by `src/ew/issue_b/raw_counts.py` (read-only: local ticket store, local fleet store and the saved round 1 predictions; nothing pulled, retrained or changed; no PC names, serials, user names, ticket numbers or ticket text). Same saved predictions (best random forest, XGBoost and logistic regression settings of round 1 and reference rules a, b, c), windows (tickets opened from Saturday S up to S+7) and population as ISSUE_B_MEASURE_V3.md. Long table with every cell: docs/build_log/ISSUE_B_RAW_COUNTS.csv. The bulk-closure check counts tickets of the whole local store by closing day and group (columns assignment_group, resolved_at, closed_at only); no prediction, row or reading after W36 is used. Check: version A hours equal the population's resolution hours for every ticket that has one (largest difference 0 h).

## A. Resolution fields

The 1,787 validation tickets (population P, the 8 issues, opened from a Saturday S of W32-W36 up to S+7; 1,345 on a PC with a row). `resolved_at` and `closed_at` are the stored ticket fields (empty string = missing); a ticket is valid for hours when the end is not before the opening, the opening is in 2026 and the end is before 26 Oct 2026 (the same validity rule as the population; it dropped 0 tickets for version A and 0 for version B).

| item | value | share |
|---|---|---|
| tickets | 1,787 |  |
| with resolved_at | 1,668 | 93.3% |
| with closed_at | 1,425 | 79.7% |
| with both | 1,401 | 78.4% |
| with neither | 95 | 5.3% |
| with resolved_at only | 267 | 14.9% |
| with closed_at but no resolved_at | 24 | 1.3% |
| closed_at minus resolved_at, hours: median | 168.6 |  |
| closed_at minus resolved_at, hours: 90th percentile | 169.0 |  |
| closed_at minus resolved_at, hours: share under 0 | 0.000 |  |

closed_at minus resolved_at: median 168.6 h, 90th percentile 169.0 h (over the 1,401 tickets with both).

Missing ones by week of the Saturday (window):

| week of the Saturday | tickets | no resolved_at | closed_at but no resolved_at | neither | neither, share of the week |
|---|---|---|---|---|---|
| W32 | 378 | 16 | 8 | 8 | 2.1% |
| W33 | 385 | 12 | 5 | 7 | 1.8% |
| W34 | 331 | 10 | 3 | 7 | 2.1% |
| W35 | 380 | 28 | 5 | 23 | 6.1% |
| W36 | 313 | 53 | 3 | 50 | 16.0% |

Tickets with neither field (left out of hours, not counted as 0), per issue (a ticket is in the row of the first of its issues in training-block order, so rows add up to the total):

| issue | tickets | no resolved_at | neither (left out of hours) | neither, with a row |
|---|---|---|---|---|
| Slow / unresponsive | 787 | 41 | 37 | 29 |
| Freezing / hanging | 155 | 11 | 10 | 8 |
| Crash / blue screen / restart | 108 | 12 | 11 | 10 |
| Boot / power | 160 | 16 | 13 | 9 |
| Disk space / storage | 195 | 5 | 5 | 2 |
| Driver reinstall | 252 | 21 | 7 | 6 |
| Wi-Fi | 95 | 10 | 10 | 5 |
| Battery / charger | 35 | 3 | 2 | 1 |
| total | 1,787 | 119 | 95 | 70 |

closed_at is about 7 days after resolved_at (median 168.6 h), so version B lengthens the 24 tickets that only have closed_at by about a week: they add 1,871 h uncapped and 757 h capped at 7 days to the version B totals (24 of them have a valid value).

Two hours versions: **(A)** resolved_at minus opened_at; **(B)** resolved_at, and when that is empty closed_at, minus opened_at. Tickets with neither are left out (not 0). Capped = each ticket's hours limited to 7 days (168 h), 2 days (48 h) or 1 day (24 h).

| version | tickets | cap | tickets with hours | tickets left out | total hours | mean | median | 90th percentile | over 24 h | over 7 days |
|---|---|---|---|---|---|---|---|---|---|---|
| (A) resolved_at - opened_at | all 1,787 tickets | uncapped | 1,668 | 119 | 104,998.9 | 62.9 | 1.101 | 175.8 | 487 | 190 |
| (A) resolved_at - opened_at | all 1,787 tickets | 7 days | 1,668 | 119 | 57,784.1 | 34.6 | 1.101 | 168.0 | 487 | 190 |
| (A) resolved_at - opened_at | all 1,787 tickets | 2 days | 1,668 | 119 | 24,975.9 | 15.0 | 1.101 | 48.0 | 487 | 190 |
| (A) resolved_at - opened_at | all 1,787 tickets | 1 day | 1,668 | 119 | 14,841.9 | 8.898 | 1.101 | 24.0 | 487 | 190 |
| (A) resolved_at - opened_at | 1,345 with a row | uncapped | 1,257 | 88 | 86,957.2 | 69.2 | 1.109 | 193.0 | 372 | 154 |
| (A) resolved_at - opened_at | 1,345 with a row | 7 days | 1,257 | 88 | 44,969.1 | 35.8 | 1.109 | 168.0 | 372 | 154 |
| (A) resolved_at - opened_at | 1,345 with a row | 2 days | 1,257 | 88 | 19,172.8 | 15.3 | 1.109 | 48.0 | 372 | 154 |
| (A) resolved_at - opened_at | 1,345 with a row | 1 day | 1,257 | 88 | 11,352.6 | 9.032 | 1.109 | 24.0 | 372 | 154 |
| (B) resolved_at, else closed_at, - opened_at | all 1,787 tickets | uncapped | 1,692 | 95 | 106,870.1 | 63.2 | 1.101 | 175.5 | 493 | 193 |
| (B) resolved_at, else closed_at, - opened_at | all 1,787 tickets | 7 days | 1,692 | 95 | 58,541.1 | 34.6 | 1.101 | 168.0 | 493 | 193 |
| (B) resolved_at, else closed_at, - opened_at | all 1,787 tickets | 2 days | 1,692 | 95 | 25,336.6 | 15.0 | 1.101 | 48.0 | 493 | 193 |
| (B) resolved_at, else closed_at, - opened_at | all 1,787 tickets | 1 day | 1,692 | 95 | 15,082.5 | 8.914 | 1.101 | 24.0 | 493 | 193 |
| (B) resolved_at, else closed_at, - opened_at | 1,345 with a row | uncapped | 1,275 | 70 | 88,792.3 | 69.6 | 1.109 | 193.1 | 378 | 157 |
| (B) resolved_at, else closed_at, - opened_at | 1,345 with a row | 7 days | 1,275 | 70 | 45,690.0 | 35.8 | 1.109 | 168.0 | 378 | 157 |
| (B) resolved_at, else closed_at, - opened_at | 1,345 with a row | 2 days | 1,275 | 70 | 19,497.4 | 15.3 | 1.109 | 48.0 | 378 | 157 |
| (B) resolved_at, else closed_at, - opened_at | 1,345 with a row | 1 day | 1,275 | 70 | 11,557.0 | 9.064 | 1.109 | 24.0 | 378 | 157 |

## B. Bulk-closure check

A window ticket is flagged **bulk-closed** when it was open 7 days or more (version B hours at least 168 h) and 20 or more tickets of the whole local ticket store (3,954,917 tickets, W05-W43, each counted once) ended on the same calendar day in the same assignment group. The 'resolver group' is the ticket's `assignment_group` (there is no separate resolver-group field; `resolved_by` is a person and is not used). A ticket ends on its resolved_at, or on its closed_at when resolved_at is empty. Groups are shown by a short hashed id.

Flagged: **133** of 1,787 window tickets (112 with a row), in 73 (day, group) closing events; 60 of the flagged tickets are in a group-day with 100 or more tickets closed (large groups that close hundreds of tickets on an ordinary day), 53 in a group-day with under 50. The rule as specified therefore flags ordinary long tickets of busy groups as well as real sweeps. The 15 closing events with the most flagged window tickets (all events: CSV, table `bulk events`):

| closing day | tickets of the store ended that day by that group | group (short id) | flagged window tickets |
|---|---|---|---|
| 2026-10-06 | 221 | ga6ba | 11 |
| 2026-09-11 | 265 | g1ec2 | 7 |
| 2026-09-07 | 313 | g1ec2 | 6 |
| 2026-08-21 | 44 | g7338 | 6 |
| 2026-09-08 | 39 | gd61d | 4 |
| 2026-09-06 | 35 | g1ec2 | 4 |
| 2026-09-09 | 42 | gd61d | 4 |
| 2026-09-11 | 47 | gd61d | 4 |
| 2026-10-08 | 89 | ga6ba | 3 |
| 2026-09-10 | 368 | g6e04 | 3 |
| 2026-09-10 | 91 | ga6ba | 3 |
| 2026-09-10 | 114 | ge7d0 | 3 |
| 2026-08-26 | 330 | g1ec2 | 3 |
| 2026-08-24 | 317 | g1ec2 | 2 |
| 2026-08-19 | 44 | g7338 | 2 |

Per issue:

| issue | tickets with hours | bulk-closed tickets | of them with a row | hours of flagged, uncapped | hours of flagged, 7 days | hours of flagged, 2 days | hours of flagged, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 750 | 39 | 31 | 13,504.9 | 6,552.0 | 1,872.0 | 936.0 |
| Freezing / hanging | 145 | 27 | 26 | 22,972.0 | 4,536.0 | 1,296.0 | 648.0 |
| Crash / blue screen / restart | 97 | 31 | 25 | 11,948.4 | 5,208.0 | 1,488.0 | 744.0 |
| Boot / power | 147 | 10 | 9 | 2,829.2 | 1,680.0 | 480.0 | 240.0 |
| Disk space / storage | 190 | 10 | 9 | 2,172.3 | 1,680.0 | 480.0 | 240.0 |
| Driver reinstall | 245 | 8 | 7 | 2,790.8 | 1,344.0 | 384.0 | 192.0 |
| Wi-Fi | 85 | 8 | 5 | 2,414.4 | 1,344.0 | 384.0 | 192.0 |
| Battery / charger | 33 | 0 | 0 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,692 | 133 | 112 | 58,631.9 | 22,344.0 | 6,384.0 | 3,192.0 |

All hours totals with and without the flagged tickets (version B):

| tickets | cap | total hours with them | flagged hours | total hours without them | flagged share of hours |
|---|---|---|---|---|---|
| all 1,787 tickets | uncapped | 106,870.1 | 58,631.9 | 48,238.1 | 0.549 |
| all 1,787 tickets | 7 days | 58,541.1 | 22,344.0 | 36,197.1 | 0.382 |
| all 1,787 tickets | 2 days | 25,336.6 | 6,384.0 | 18,952.6 | 0.252 |
| all 1,787 tickets | 1 day | 15,082.5 | 3,192.0 | 11,890.5 | 0.212 |
| 1,345 with a row | uncapped | 88,792.3 | 53,166.3 | 35,626.0 | 0.599 |
| 1,345 with a row | 7 days | 45,690.0 | 18,816.0 | 26,874.0 | 0.412 |
| 1,345 with a row | 2 days | 19,497.4 | 5,376.0 | 14,121.4 | 0.276 |
| 1,345 with a row | 1 day | 11,557.0 | 2,688.0 | 8,869.0 | 0.233 |

## C. Plain counts

Each ticket is counted once, in the row of the first of its issues in training-block order (Slow / unresponsive, Driver reinstall, Wi-Fi, Disk space / storage, Freezing / hanging, Crash / blue screen / restart, Boot / power, Battery / charger); 161 of the 1,787 tickets fit two or more issues, so these rows differ from the issue-specific counts of ISSUE_B_EXPLAINED.md, which count such a ticket in each of its issues (those are in the long CSV as basis `by_flag`; the table below compares the two). **Named correctly** = one of the ticket's issues is the model's first choice (top-1) or among its three highest (top-3), the round 1 rule. Hours are version (B) (resolved_at, else closed_at, minus opened_at); tickets with neither are left out of hours and shown in the `no hours` column of the CSV. Each hours cell has the sum, median and 90th percentile of its tickets and the number over 24 h and over 7 days (uncapped hours) under the four caps in the CSV (part C, table `per issue`).

Tickets per issue, by flag (a multi-issue ticket in each of its issues; the EXPLAINED counts) and each ticket once (the rows used below):

| issue | by flag, windows | by flag, with a row | each ticket once, windows | each ticket once, with a row |
|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 787 | 624 |
| Freezing / hanging | 227 | 159 | 155 | 102 |
| Crash / blue screen / restart | 143 | 106 | 108 | 74 |
| Boot / power | 180 | 95 | 160 | 78 |
| Disk space / storage | 204 | 171 | 195 | 164 |
| Driver reinstall | 261 | 234 | 252 | 225 |
| Wi-Fi | 112 | 70 | 95 | 57 |
| Battery / charger | 39 | 23 | 35 | 21 |
| total | 1,953 | 1,482 | 1,787 | 1,345 |

Overall named-correct rates (1,345 tickets with a row, either issue counts):

| rule | top-3 named / tickets with a row | top-3 rate | top-1 rate |
|---|---|---|---|
| random forest | 1,131 / 1,345 | 0.841 | 0.505 |
| XGBoost | 1,125 / 1,345 | 0.836 | 0.491 |
| logistic regression | 1,044 / 1,345 | 0.776 | 0.373 |
| rule a (training top 3) | 906 / 1,345 | 0.674 | 0.464 |
| rule b (own last 3) | 987 / 1,345 | 0.734 | 0.526 |
| rule c (random 3) | 545 / 1,345 | 0.405 | 0.129 |

The best reference rule (highest top-3 rate) is **rule b (own last 3)**.

### C1. Per issue, all tickets

`hours all` = hours of all the issue's window tickets (1,787 base); `hours top-1` / `hours top-3` = hours of the tickets named correctly. Median / p90 and the counts over 24 h and 7 days are of the uncapped hours of the tickets in the cell. Full hours cells (four caps, median, p90, counts, no-hours tickets) for every rule: CSV.

**random forest**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 2 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 2 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 2 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 412 | 622 | 33,891.7 | 22,331.1 | 9,613.1 | 5,616.2 | 16,454.1 | 10,804.4 | 4,634.6 | 2,749.7 | 25,943.5 | 17,116.1 | 7,345.0 | 4,307.7 | 0.7 / 151.8 | 189 / 65 | 0.7 / 146.4 | 140 / 48 |
| Freezing / hanging | 155 | 102 | 62 | 84 | 27,666.0 | 7,777.6 | 3,134.9 | 1,871.8 | 20,222.3 | 4,839.4 | 2,037.3 | 1,197.8 | 25,767.2 | 6,650.1 | 2,687.3 | 1,578.4 | 19.7 / 1010.5 | 59 / 32 | 67.6 / 1199.7 | 51 / 29 |
| Crash / blue screen / restart | 108 | 74 | 3 | 33 | 16,627.8 | 7,922.6 | 2,858.8 | 1,557.1 | 235.3 | 168.9 | 48.9 | 24.9 | 3,694.7 | 2,215.9 | 754.4 | 412.5 | 53.1 / 558.0 | 61 / 37 | 71.9 / 409.6 | 17 / 11 |
| Boot / power | 160 | 78 | 4 | 30 | 7,991.6 | 5,346.4 | 2,427.3 | 1,455.2 | 0.344 | 0.344 | 0.344 | 0.344 | 2,150.0 | 837.7 | 336.6 | 191.4 | 1.9 / 147.0 | 47 / 13 | 0.3 / 137.1 | 7 / 2 |
| Disk space / storage | 195 | 164 | 126 | 138 | 9,727.0 | 8,114.1 | 4,120.9 | 2,526.3 | 5,549.2 | 5,145.3 | 2,945.0 | 1,876.1 | 7,094.5 | 6,254.0 | 3,401.3 | 2,118.1 | 16.9 / 169.8 | 80 / 22 | 23.9 / 167.9 | 66 / 14 |
| Driver reinstall | 252 | 225 | 62 | 206 | 4,729.5 | 2,572.4 | 1,101.9 | 747.5 | 578.7 | 382.9 | 244.6 | 183.5 | 2,438.6 | 1,324.1 | 606.9 | 425.7 | 0.3 / 16.2 | 17 / 10 | 0.3 / 2.8 | 9 / 5 |
| Wi-Fi | 95 | 57 | 1 | 7 | 5,670.9 | 3,957.3 | 1,805.2 | 1,131.5 | 0.378 | 0.378 | 0.378 | 0.378 | 316.0 | 316.0 | 169.7 | 117.5 | 19.4 / 191.8 | 35 / 13 | 24.5 / 116.9 | 4 / 0 |
| Battery / charger | 35 | 21 | 9 | 11 | 565.5 | 519.7 | 274.5 | 177.0 | 217.3 | 171.5 | 51.5 | 27.5 | 219.6 | 173.8 | 53.8 | 29.8 | 0.6 / 44.8 | 5 / 1 | 0.2 / 2.1 | 1 / 1 |
| total | 1,787 | 1,345 | 679 | 1,131 | 106,870.1 | 58,541.1 | 25,336.6 | 15,082.5 | 43,257.6 | 21,513.1 | 9,962.7 | 6,060.2 | 67,624.1 | 34,887.8 | 15,355.0 | 9,181.0 | 1.1 / 175.5 | 493 / 193 | 1.0 / 169.4 | 295 / 110 |

**XGBoost**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 405 | 618 | 33,891.7 | 22,331.1 | 5,616.2 | 19,069.0 | 11,998.5 | 2,873.1 | 25,573.1 | 16,745.7 | 4,230.6 | 0.7 / 151.8 | 189 / 65 | 0.7 / 144.7 | 137 / 48 |
| Freezing / hanging | 155 | 102 | 40 | 80 | 27,666.0 | 7,777.6 | 1,871.8 | 12,373.4 | 3,289.2 | 823.2 | 24,542.3 | 6,450.9 | 1,528.0 | 19.7 / 1010.5 | 59 / 32 | 70.2 / 1200.5 | 49 / 28 |
| Crash / blue screen / restart | 108 | 74 | 3 | 23 | 16,627.8 | 7,922.6 | 1,557.1 | 430.8 | 364.4 | 72.0 | 1,589.1 | 1,041.6 | 314.9 | 53.1 / 558.0 | 61 / 37 | 27.1 / 268.1 | 13 / 3 |
| Boot / power | 160 | 78 | 3 | 21 | 7,991.6 | 5,346.4 | 1,455.2 | 0.240 | 0.240 | 0.240 | 493.9 | 468.7 | 100.2 | 1.9 / 147.0 | 47 / 13 | 0.2 / 119.3 | 4 / 1 |
| Disk space / storage | 195 | 164 | 130 | 141 | 9,727.0 | 8,114.1 | 2,526.3 | 6,382.5 | 5,693.3 | 1,967.7 | 7,136.6 | 6,357.2 | 2,124.1 | 16.9 / 169.8 | 80 / 22 | 23.7 / 169.2 | 66 / 15 |
| Driver reinstall | 252 | 225 | 76 | 218 | 4,729.5 | 2,572.4 | 747.5 | 303.1 | 303.1 | 166.9 | 2,620.2 | 1,504.5 | 462.1 | 0.3 / 16.2 | 17 / 10 | 0.3 / 3.3 | 10 / 6 |
| Wi-Fi | 95 | 57 | 2 | 19 | 5,670.9 | 3,957.3 | 1,131.5 | 19.6 | 19.6 | 19.6 | 2,056.6 | 812.1 | 276.2 | 19.4 / 191.8 | 35 / 13 | 19.4 / 218.0 | 8 / 2 |
| Battery / charger | 35 | 21 | 1 | 5 | 565.5 | 519.7 | 177.0 | 0.134 | 0.134 | 0.134 | 216.2 | 170.4 | 26.4 | 0.6 / 44.8 | 5 / 1 | 0.9 / 128.8 | 1 / 1 |
| total | 1,787 | 1,345 | 660 | 1,125 | 106,870.1 | 58,541.1 | 15,082.5 | 38,578.8 | 21,668.5 | 5,922.9 | 64,227.9 | 33,551.2 | 9,062.5 | 1.1 / 175.5 | 493 / 193 | 0.9 / 165.1 | 288 / 104 |

**logistic regression**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 253 | 536 | 33,891.7 | 22,331.1 | 5,616.2 | 7,245.9 | 5,320.3 | 1,417.7 | 21,040.6 | 14,311.5 | 3,636.0 | 0.7 / 151.8 | 189 / 65 | 0.7 / 145.6 | 118 / 41 |
| Freezing / hanging | 155 | 102 | 50 | 84 | 27,666.0 | 7,777.6 | 1,871.8 | 17,115.9 | 4,390.1 | 1,034.3 | 24,808.4 | 6,549.9 | 1,501.0 | 19.7 / 1010.5 | 59 / 32 | 65.0 / 1199.5 | 50 / 28 |
| Crash / blue screen / restart | 108 | 74 | 5 | 28 | 16,627.8 | 7,922.6 | 1,557.1 | 152.1 | 152.1 | 49.7 | 3,492.3 | 2,056.2 | 437.9 | 53.1 / 558.0 | 61 / 37 | 26.7 / 367.7 | 17 / 9 |
| Boot / power | 160 | 78 | 19 | 38 | 7,991.6 | 5,346.4 | 1,455.2 | 885.0 | 698.5 | 144.0 | 1,521.2 | 1,168.9 | 289.3 | 1.9 / 147.0 | 47 / 13 | 0.4 / 196.8 | 10 / 5 |
| Disk space / storage | 195 | 164 | 112 | 142 | 9,727.0 | 8,114.1 | 2,526.3 | 5,243.4 | 4,697.0 | 1,685.0 | 7,433.4 | 6,501.6 | 2,130.8 | 16.9 / 169.8 | 80 / 22 | 23.1 / 169.8 | 66 / 16 |
| Driver reinstall | 252 | 225 | 59 | 200 | 4,729.5 | 2,572.4 | 747.5 | 171.2 | 171.2 | 129.0 | 1,751.3 | 1,014.5 | 383.2 | 0.3 / 16.2 | 17 / 10 | 0.3 / 2.8 | 7 / 4 |
| Wi-Fi | 95 | 57 | 2 | 12 | 5,670.9 | 3,957.3 | 1,131.5 | 25.0 | 25.0 | 24.5 | 485.5 | 453.6 | 163.4 | 19.4 / 191.8 | 35 / 13 | 19.6 / 133.3 | 5 / 1 |
| Battery / charger | 35 | 21 | 2 | 4 | 565.5 | 519.7 | 177.0 | 101.3 | 101.3 | 24.1 | 102.3 | 102.3 | 25.1 | 0.6 / 44.8 | 5 / 1 | 0.5 / 71.0 | 1 / 0 |
| total | 1,787 | 1,345 | 502 | 1,044 | 106,870.1 | 58,541.1 | 15,082.5 | 30,939.9 | 15,555.7 | 4,508.3 | 60,635.0 | 32,158.6 | 8,566.6 | 1.1 / 175.5 | 493 / 193 | 1.0 / 169.8 | 274 / 104 |

**rule a (training top 3)**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 624 | 624 | 33,891.7 | 22,331.1 | 5,616.2 | 25,944.3 | 17,116.9 | 4,308.4 | 25,944.3 | 17,116.9 | 4,308.4 | 0.7 / 151.8 | 189 / 65 | 0.7 / 146.0 | 140 / 48 |
| Freezing / hanging | 155 | 102 | 0 | 0 | 27,666.0 | 7,777.6 | 1,871.8 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 19.7 / 1010.5 | 59 / 32 | nan / nan | 0 / 0 |
| Crash / blue screen / restart | 108 | 74 | 0 | 0 | 16,627.8 | 7,922.6 | 1,557.1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 53.1 / 558.0 | 61 / 37 | nan / nan | 0 / 0 |
| Boot / power | 160 | 78 | 0 | 0 | 7,991.6 | 5,346.4 | 1,455.2 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.9 / 147.0 | 47 / 13 | nan / nan | 0 / 0 |
| Disk space / storage | 195 | 164 | 0 | 0 | 9,727.0 | 8,114.1 | 2,526.3 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 16.9 / 169.8 | 80 / 22 | nan / nan | 0 / 0 |
| Driver reinstall | 252 | 225 | 0 | 225 | 4,729.5 | 2,572.4 | 747.5 | 0.000 | 0.000 | 0.000 | 3,515.1 | 1,855.0 | 524.6 | 0.3 / 16.2 | 17 / 10 | 0.3 / 4.6 | 12 / 8 |
| Wi-Fi | 95 | 57 | 0 | 57 | 5,670.9 | 3,957.3 | 1,131.5 | 0.000 | 0.000 | 0.000 | 4,191.0 | 2,574.2 | 744.6 | 19.4 / 191.8 | 35 / 13 | 21.2 / 199.4 | 24 / 9 |
| Battery / charger | 35 | 21 | 0 | 0 | 565.5 | 519.7 | 177.0 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.6 / 44.8 | 5 / 1 | nan / nan | 0 / 0 |
| total | 1,787 | 1,345 | 624 | 906 | 106,870.1 | 58,541.1 | 15,082.5 | 25,944.3 | 17,116.9 | 4,308.4 | 33,650.4 | 21,546.1 | 5,577.6 | 1.1 / 175.5 | 493 / 193 | 0.6 / 122.3 | 176 / 65 |

**rule b (own last 3)**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 2 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 2 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 2 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 585 | 624 | 33,891.7 | 22,331.1 | 9,613.1 | 5,616.2 | 24,791.2 | 15,989.8 | 6,795.1 | 3,973.8 | 25,944.3 | 17,116.9 | 7,345.7 | 4,308.4 | 0.7 / 151.8 | 189 / 65 | 0.7 / 146.0 | 140 / 48 |
| Freezing / hanging | 155 | 102 | 6 | 6 | 27,666.0 | 7,777.6 | 3,134.9 | 1,871.8 | 102.1 | 102.1 | 85.1 | 61.1 | 102.1 | 102.1 | 85.1 | 61.1 | 19.7 / 1010.5 | 59 / 32 | 8.4 / 41.9 | 1 / 0 |
| Crash / blue screen / restart | 108 | 74 | 3 | 5 | 16,627.8 | 7,922.6 | 2,858.8 | 1,557.1 | 244.2 | 168.0 | 48.0 | 24.0 | 630.3 | 503.5 | 144.0 | 72.0 | 53.1 / 558.0 | 61 / 37 | 193.0 / 236.5 | 3 / 2 |
| Boot / power | 160 | 78 | 5 | 5 | 7,991.6 | 5,346.4 | 2,427.3 | 1,455.2 | 193.3 | 168.1 | 48.1 | 24.1 | 193.3 | 168.1 | 48.1 | 24.1 | 1.9 / 147.0 | 47 / 13 | 0.1 / 135.2 | 1 / 1 |
| Disk space / storage | 195 | 164 | 65 | 67 | 9,727.0 | 8,114.1 | 4,120.9 | 2,526.3 | 2,147.6 | 1,981.0 | 1,454.7 | 974.8 | 2,678.6 | 2,275.2 | 1,550.7 | 1,022.8 | 16.9 / 169.8 | 80 / 22 | 21.5 / 82.3 | 30 / 3 |
| Driver reinstall | 252 | 225 | 37 | 224 | 4,729.5 | 2,572.4 | 1,101.9 | 747.5 | 195.3 | 185.4 | 65.4 | 41.4 | 3,514.9 | 1,854.8 | 777.5 | 524.4 | 0.3 / 16.2 | 17 / 10 | 0.3 / 4.8 | 12 / 8 |
| Wi-Fi | 95 | 57 | 6 | 55 | 5,670.9 | 3,957.3 | 1,805.2 | 1,131.5 | 1,244.6 | 352.7 | 138.3 | 90.3 | 4,114.9 | 2,498.1 | 1,124.3 | 719.6 | 19.4 / 191.8 | 35 / 13 | 21.2 / 203.6 | 23 / 9 |
| Battery / charger | 35 | 21 | 1 | 1 | 565.5 | 519.7 | 274.5 | 177.0 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 0.6 / 44.8 | 5 / 1 | 1.3 / 1.3 | 0 / 0 |
| total | 1,787 | 1,345 | 708 | 987 | 106,870.1 | 58,541.1 | 25,336.6 | 15,082.5 | 28,919.5 | 18,948.5 | 8,636.0 | 5,190.8 | 37,179.6 | 24,520.0 | 11,076.7 | 6,733.7 | 1.1 / 175.5 | 493 / 193 | 0.7 / 122.3 | 210 / 71 |

**rule c (random 3)**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 84 | 266 | 33,891.7 | 22,331.1 | 5,616.2 | 3,859.2 | 2,681.8 | 600.0 | 12,545.6 | 7,835.0 | 1,945.3 | 0.7 / 151.8 | 189 / 65 | 0.8 / 155.3 | 64 / 24 |
| Freezing / hanging | 155 | 102 | 14 | 43 | 27,666.0 | 7,777.6 | 1,871.8 | 3,792.9 | 1,254.5 | 300.5 | 13,857.8 | 3,728.3 | 884.0 | 19.7 / 1010.5 | 59 / 32 | 83.2 / 1166.8 | 28 / 15 |
| Crash / blue screen / restart | 108 | 74 | 8 | 34 | 16,627.8 | 7,922.6 | 1,557.1 | 1,723.9 | 693.2 | 117.2 | 6,718.0 | 2,960.8 | 554.2 | 53.1 / 558.0 | 61 / 37 | 169.9 / 642.5 | 22 / 15 |
| Boot / power | 160 | 78 | 12 | 28 | 7,991.6 | 5,346.4 | 1,455.2 | 747.7 | 575.7 | 144.6 | 2,360.7 | 1,470.0 | 316.7 | 1.9 / 147.0 | 47 / 13 | 24.3 / 239.2 | 13 / 5 |
| Disk space / storage | 195 | 164 | 15 | 51 | 9,727.0 | 8,114.1 | 2,526.3 | 809.2 | 667.4 | 224.7 | 3,074.3 | 2,430.3 | 715.3 | 16.9 / 169.8 | 80 / 22 | 18.9 / 170.3 | 21 / 7 |
| Driver reinstall | 252 | 225 | 31 | 92 | 4,729.5 | 2,572.4 | 747.5 | 52.5 | 52.5 | 52.5 | 363.4 | 353.5 | 167.2 | 0.3 / 16.2 | 17 / 10 | 0.3 / 2.4 | 3 / 1 |
| Wi-Fi | 95 | 57 | 8 | 24 | 5,670.9 | 3,957.3 | 1,131.5 | 813.4 | 573.7 | 141.5 | 2,030.6 | 1,336.9 | 327.3 | 19.4 / 191.8 | 35 / 13 | 21.4 / 252.8 | 10 / 6 |
| Battery / charger | 35 | 21 | 1 | 7 | 565.5 | 519.7 | 177.0 | 4.334 | 4.334 | 4.334 | 8.090 | 8.090 | 8.090 | 0.6 / 44.8 | 5 / 1 | 0.5 / 3.0 | 0 / 0 |
| total | 1,787 | 1,345 | 173 | 545 | 106,870.1 | 58,541.1 | 15,082.5 | 11,803.2 | 6,503.0 | 1,585.4 | 40,958.4 | 20,122.9 | 4,918.1 | 1.1 / 175.5 | 493 / 193 | 1.3 / 229.0 | 161 / 73 |

### C2. Per issue, NEW tickets only

NEW = not a follow-up (same PC, same issue, open when it opened or opened in the previous 14 days): 1,653 tickets, 1,247 with a row.

**random forest**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 2 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 2 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 2 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 731 | 574 | 377 | 572 | 32,739.6 | 21,561.2 | 9,261.9 | 5,389.2 | 16,097.2 | 10,514.3 | 4,465.6 | 2,628.7 | 25,068.6 | 16,621.3 | 7,091.2 | 4,130.1 | 0.7 / 155.1 | 183 / 62 | 0.7 / 152.8 | 136 / 46 |
| Freezing / hanging | 147 | 98 | 59 | 81 | 27,517.3 | 7,628.9 | 3,003.2 | 1,774.2 | 20,135.6 | 4,752.7 | 1,967.6 | 1,152.1 | 25,680.5 | 6,563.4 | 2,617.6 | 1,532.7 | 19.2 / 1064.5 | 56 / 32 | 72.0 / 1200.5 | 50 / 29 |
| Crash / blue screen / restart | 106 | 73 | 3 | 32 | 16,407.3 | 7,752.7 | 2,809.0 | 1,531.2 | 235.3 | 168.9 | 48.9 | 24.9 | 3,476.1 | 2,047.9 | 706.4 | 388.5 | 53.1 / 561.5 | 60 / 36 | 68.3 / 410.7 | 16 / 10 |
| Boot / power | 137 | 76 | 4 | 28 | 7,201.7 | 4,581.5 | 1,940.3 | 1,142.7 | 0.344 | 0.344 | 0.344 | 0.344 | 1,956.9 | 669.7 | 288.6 | 167.4 | 1.5 / 156.0 | 38 / 12 | 0.2 / 127.7 | 6 / 1 |
| Disk space / storage | 182 | 152 | 114 | 126 | 9,149.5 | 7,538.9 | 3,796.8 | 2,330.4 | 4,973.7 | 4,572.2 | 2,623.0 | 1,682.1 | 6,519.0 | 5,680.9 | 3,079.3 | 1,924.2 | 15.9 / 169.9 | 73 / 21 | 23.8 / 168.6 | 59 / 13 |
| Driver reinstall | 225 | 200 | 55 | 183 | 4,672.9 | 2,515.8 | 1,045.3 | 696.1 | 575.3 | 379.6 | 241.3 | 180.2 | 2,414.5 | 1,300.1 | 582.8 | 401.7 | 0.3 / 16.3 | 16 / 10 | 0.3 / 3.5 | 9 / 5 |
| Wi-Fi | 90 | 53 | 1 | 6 | 5,493.4 | 3,779.8 | 1,722.1 | 1,082.9 | 0.378 | 0.378 | 0.378 | 0.378 | 173.6 | 173.6 | 121.7 | 93.5 | 19.4 / 194.7 | 33 / 13 | 21.9 / 63.8 | 3 / 0 |
| Battery / charger | 35 | 21 | 9 | 11 | 565.5 | 519.7 | 274.5 | 177.0 | 217.3 | 171.5 | 51.5 | 27.5 | 219.6 | 173.8 | 53.8 | 29.8 | 0.6 / 44.8 | 5 / 1 | 0.2 / 2.1 | 1 / 1 |
| total | 1,653 | 1,247 | 622 | 1,039 | 103,747.3 | 55,878.6 | 23,853.1 | 14,123.9 | 42,235.2 | 20,559.9 | 9,398.6 | 5,696.2 | 65,508.8 | 33,230.6 | 14,541.5 | 8,667.8 | 1.1 / 186.8 | 464 / 187 | 1.0 / 170.9 | 280 / 105 |

**rule b (own last 3)**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 2 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 2 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 2 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 731 | 574 | 537 | 574 | 32,739.6 | 21,561.2 | 9,261.9 | 5,389.2 | 23,917.1 | 15,495.8 | 6,542.2 | 3,797.1 | 25,069.4 | 16,622.1 | 7,092.0 | 4,130.9 | 0.7 / 155.1 | 183 / 62 | 0.7 / 152.5 | 136 / 46 |
| Freezing / hanging | 147 | 98 | 4 | 4 | 27,517.3 | 7,628.9 | 3,003.2 | 1,774.2 | 36.8 | 36.8 | 36.8 | 36.8 | 36.8 | 36.8 | 36.8 | 36.8 | 19.2 / 1064.5 | 56 / 32 | 8.4 / 17.7 | 0 / 0 |
| Crash / blue screen / restart | 106 | 73 | 3 | 4 | 16,407.3 | 7,752.7 | 2,809.0 | 1,531.2 | 244.2 | 168.0 | 48.0 | 24.0 | 411.7 | 335.5 | 96.0 | 48.0 | 53.1 / 561.5 | 60 / 36 | 167.5 / 228.8 | 2 / 1 |
| Boot / power | 137 | 76 | 3 | 3 | 7,201.7 | 4,581.5 | 1,940.3 | 1,142.7 | 0.149 | 0.149 | 0.149 | 0.149 | 0.149 | 0.149 | 0.149 | 0.149 | 1.5 / 156.0 | 38 / 12 | 0.0 / 0.1 | 0 / 0 |
| Disk space / storage | 182 | 152 | 54 | 56 | 9,149.5 | 7,538.9 | 3,796.8 | 2,330.4 | 1,572.2 | 1,408.0 | 1,132.7 | 781.0 | 2,103.2 | 1,702.1 | 1,228.7 | 829.0 | 15.9 / 169.9 | 73 / 21 | 20.0 / 74.4 | 23 / 2 |
| Driver reinstall | 225 | 200 | 25 | 199 | 4,672.9 | 2,515.8 | 1,045.3 | 696.1 | 189.4 | 179.5 | 59.5 | 35.5 | 3,487.6 | 1,827.6 | 750.3 | 497.2 | 0.3 / 16.3 | 16 / 10 | 0.3 / 5.9 | 12 / 8 |
| Wi-Fi | 90 | 53 | 5 | 51 | 5,493.4 | 3,779.8 | 1,722.1 | 1,082.9 | 1,102.2 | 210.3 | 90.3 | 66.3 | 3,937.6 | 2,320.8 | 1,041.3 | 671.3 | 19.4 / 194.7 | 33 / 13 | 19.9 / 214.9 | 21 / 9 |
| Battery / charger | 35 | 21 | 1 | 1 | 565.5 | 519.7 | 274.5 | 177.0 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 1.287 | 0.6 / 44.8 | 5 / 1 | 1.3 / 1.3 | 0 / 0 |
| total | 1,653 | 1,247 | 632 | 892 | 103,747.3 | 55,878.6 | 23,853.1 | 14,123.9 | 27,063.4 | 17,499.9 | 7,911.0 | 4,742.1 | 35,047.7 | 22,846.3 | 10,246.6 | 6,214.5 | 1.1 / 186.8 | 464 / 187 | 0.7 / 129.2 | 194 / 66 |

**XGBoost**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 731 | 574 | 368 | 568 | 32,739.6 | 21,561.2 | 5,389.2 | 18,260.0 | 11,569.6 | 2,757.2 | 24,698.2 | 16,250.9 | 4,053.1 | 0.7 / 155.1 | 183 / 62 | 0.7 / 151.8 | 133 / 46 |
| Freezing / hanging | 147 | 98 | 38 | 77 | 27,517.3 | 7,628.9 | 1,774.2 | 12,287.0 | 3,202.8 | 777.7 | 24,455.6 | 6,364.2 | 1,482.3 | 19.2 / 1064.5 | 56 / 32 | 83.2 / 1201.1 | 48 / 28 |
| Crash / blue screen / restart | 106 | 73 | 3 | 23 | 16,407.3 | 7,752.7 | 1,531.2 | 430.8 | 364.4 | 72.0 | 1,589.1 | 1,041.6 | 314.9 | 53.1 / 561.5 | 60 / 36 | 27.1 / 268.1 | 13 / 3 |
| Boot / power | 137 | 76 | 3 | 20 | 7,201.7 | 4,581.5 | 1,142.7 | 0.240 | 0.240 | 0.240 | 300.7 | 300.7 | 76.2 | 1.5 / 156.0 | 38 / 12 | 0.2 / 72.4 | 3 / 0 |
| Disk space / storage | 182 | 152 | 118 | 129 | 9,149.5 | 7,538.9 | 2,330.4 | 5,807.0 | 5,120.1 | 1,773.8 | 6,561.1 | 5,784.0 | 1,930.2 | 15.9 / 169.9 | 73 / 21 | 22.5 / 169.3 | 59 / 14 |
| Driver reinstall | 225 | 200 | 71 | 193 | 4,672.9 | 2,515.8 | 696.1 | 302.2 | 302.2 | 166.0 | 2,592.9 | 1,477.3 | 434.9 | 0.3 / 16.3 | 16 / 10 | 0.3 / 4.0 | 10 / 6 |
| Wi-Fi | 90 | 53 | 2 | 17 | 5,493.4 | 3,779.8 | 1,082.9 | 19.6 | 19.6 | 19.6 | 1,913.8 | 669.4 | 251.8 | 19.4 / 194.7 | 33 / 13 | 19.4 / 268.1 | 7 / 2 |
| Battery / charger | 35 | 21 | 1 | 5 | 565.5 | 519.7 | 177.0 | 0.134 | 0.134 | 0.134 | 216.2 | 170.4 | 26.4 | 0.6 / 44.8 | 5 / 1 | 0.9 / 128.8 | 1 / 1 |
| total | 1,653 | 1,247 | 604 | 1,032 | 103,747.3 | 55,878.6 | 14,123.9 | 37,106.9 | 20,579.1 | 5,566.7 | 62,327.7 | 32,058.6 | 8,569.8 | 1.1 / 186.8 | 464 / 187 | 1.0 / 168.8 | 274 / 100 |

**logistic regression**

| issue | tickets in windows | with a row | named top-1 | named top-3 | hours all, uncapped | hours all, 7 days | hours all, 1 day | hours top-1, uncapped | hours top-1, 7 days | hours top-1, 1 day | hours top-3, uncapped | hours top-3, 7 days | hours top-3, 1 day | median / p90 h, all | over 24 h / over 7 d, all | median / p90 h, top-3 | over 24 h / over 7 d, top-3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 731 | 574 | 226 | 488 | 32,739.6 | 21,561.2 | 5,389.2 | 7,222.8 | 5,297.3 | 1,394.7 | 20,189.0 | 13,840.1 | 3,481.7 | 0.7 / 155.1 | 183 / 62 | 0.7 / 153.3 | 114 / 39 |
| Freezing / hanging | 147 | 98 | 48 | 81 | 27,517.3 | 7,628.9 | 1,774.2 | 17,029.5 | 4,303.7 | 988.9 | 24,721.7 | 6,463.2 | 1,455.3 | 19.2 / 1064.5 | 56 / 32 | 71.1 / 1200.3 | 49 / 28 |
| Crash / blue screen / restart | 106 | 73 | 5 | 28 | 16,407.3 | 7,752.7 | 1,531.2 | 152.1 | 152.1 | 49.7 | 3,492.3 | 2,056.2 | 437.9 | 53.1 / 561.5 | 60 / 36 | 26.7 / 367.7 | 17 / 9 |
| Boot / power | 137 | 76 | 19 | 37 | 7,201.7 | 4,581.5 | 1,142.7 | 885.0 | 698.5 | 144.0 | 1,328.1 | 1,000.9 | 265.3 | 1.5 / 156.0 | 38 / 12 | 0.4 / 174.8 | 9 / 4 |
| Disk space / storage | 182 | 152 | 102 | 130 | 9,149.5 | 7,538.9 | 2,330.4 | 4,839.9 | 4,293.5 | 1,516.8 | 6,857.9 | 5,928.5 | 1,936.9 | 15.9 / 169.9 | 73 / 21 | 22.2 / 169.9 | 59 / 15 |
| Driver reinstall | 225 | 200 | 55 | 176 | 4,672.9 | 2,515.8 | 696.1 | 170.4 | 170.4 | 128.1 | 1,724.3 | 987.5 | 356.1 | 0.3 / 16.3 | 16 / 10 | 0.3 / 3.4 | 7 / 4 |
| Wi-Fi | 90 | 53 | 2 | 11 | 5,493.4 | 3,779.8 | 1,082.9 | 25.0 | 25.0 | 24.5 | 343.1 | 311.2 | 139.4 | 19.4 / 194.7 | 33 / 13 | 19.4 / 51.2 | 4 / 1 |
| Battery / charger | 35 | 21 | 2 | 4 | 565.5 | 519.7 | 177.0 | 101.3 | 101.3 | 24.1 | 102.3 | 102.3 | 25.1 | 0.6 / 44.8 | 5 / 1 | 0.5 / 71.0 | 1 / 0 |
| total | 1,653 | 1,247 | 459 | 955 | 103,747.3 | 55,878.6 | 14,123.9 | 30,426.1 | 15,041.9 | 4,270.8 | 58,758.7 | 30,689.8 | 8,097.7 | 1.1 / 186.8 | 464 / 187 | 1.1 / 172.5 | 260 / 100 |

The NEW tables of the other rules are in the CSV (subset `NEW tickets only`).

### C3. Tickets with a row the model could not name, and tickets without a row

Tickets without a row by reason (same for every model): the PC is not a Windows registry PC (not in the population of the registry: virtual machine, Mac, retired, no profile), or it has under 7 days of readings in the 43-day window ending 3 days before S; 'other' = in the registry with 7+ days but no row (would need a case row; none expected).

| issue | tickets | with a row | no row: not a Windows registry PC | no row: under 7 days of readings | no row: other (in registry, 7+ days, no row) |
|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 135 | 28 | 0 |
| Freezing / hanging | 155 | 102 | 52 | 1 | 0 |
| Crash / blue screen / restart | 108 | 74 | 27 | 7 | 0 |
| Boot / power | 160 | 78 | 78 | 4 | 0 |
| Disk space / storage | 195 | 164 | 28 | 3 | 0 |
| Driver reinstall | 252 | 225 | 5 | 22 | 0 |
| Wi-Fi | 95 | 57 | 31 | 7 | 0 |
| Battery / charger | 35 | 21 | 13 | 1 | 0 |
| total | 1,787 | 1,345 | 369 | 73 | 0 |

**random forest**: tickets with a row not named

| issue | with a row | not named in top-3 | not named at top-1 |
|---|---|---|---|
| Slow / unresponsive | 624 | 2 | 212 |
| Freezing / hanging | 102 | 18 | 40 |
| Crash / blue screen / restart | 74 | 41 | 71 |
| Boot / power | 78 | 48 | 74 |
| Disk space / storage | 164 | 26 | 38 |
| Driver reinstall | 225 | 19 | 163 |
| Wi-Fi | 57 | 50 | 56 |
| Battery / charger | 21 | 10 | 12 |
| total | 1,345 | 214 | 666 |

**rule b (own last 3)**: tickets with a row not named

| issue | with a row | not named in top-3 | not named at top-1 |
|---|---|---|---|
| Slow / unresponsive | 624 | 0 | 39 |
| Freezing / hanging | 102 | 96 | 96 |
| Crash / blue screen / restart | 74 | 69 | 71 |
| Boot / power | 78 | 73 | 73 |
| Disk space / storage | 164 | 97 | 99 |
| Driver reinstall | 225 | 1 | 188 |
| Wi-Fi | 57 | 2 | 51 |
| Battery / charger | 21 | 20 | 20 |
| total | 1,345 | 358 | 637 |

The same counts for the other models and rules are in the CSV (table `with row not named`).

## C4. Fleet flag counts (ranking by the raw score; r1 = the ticket-history rule: PCs with a ticket of the 8 issues in the previous 28 days, most recent first)

Denominators: **fleet** = weight total of the saved rows of that Saturday (about 280,500 eligible PCs, about 3% below the full eligible fleet), tickets = 1,787 in the windows (1,345 with a row), hours = version (B) of the tickets with hours: uncapped 106,870.1 h (with a row 88,792.3 h); 7 days 58,541.1 h (with a row 45,690.0 h); 2 days 25,336.6 h (with a row 19,497.4 h); 1 day 15,082.5 h (with a row 11,557.0 h). Every share below is given against the all-tickets denominator and, for hours, also against the with-a-row denominator.

**best XGBoost, top 1% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 2,810 of fleet 281,041, 2026-08-15 2,810 of fleet 280,995, 2026-08-22 2,808 of fleet 280,778, 2026-08-29 2,803 of fleet 280,278, 2026-09-05 2,807 of fleet 280,686; in total **14,038** weighted PCs (fleet 1,403,778), **1,660** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 104.0 | 206.2 | 206.2 | 113.3 | 89.3 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Disk space / storage | 195 | 164 | 75.0 | 3,029.7 | 2,999.4 | 1,910.7 | 1,178.2 |
| Driver reinstall | 252 | 225 | 10.0 | 3.405 | 3.405 | 3.405 | 3.405 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 189.0 | 3,239.2 | 3,209.0 | 2,027.4 | 1,270.9 |

Shares: tickets caught / 1,787 10.58%; tickets caught / 1,345 14.05%; hours caught / all hours, uncapped 3.03%; hours caught / hours with a row, uncapped 3.65%; hours caught / all hours, 7 days 5.48%; hours caught / hours with a row, 7 days 7.02%; hours caught / all hours, 2 days 8.00%; hours caught / hours with a row, 2 days 10.40%; hours caught / all hours, 1 day 8.43%; hours caught / hours with a row, 1 day 11.00%

**best XGBoost, top 5% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 14,052 of fleet 281,041, 2026-08-15 14,050 of fleet 280,995, 2026-08-22 14,039 of fleet 280,778, 2026-08-29 14,014 of fleet 280,278, 2026-09-05 14,034 of fleet 280,686; in total **70,189** weighted PCs (fleet 1,403,778), **7,189** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 168.0 | 3,793.9 | 2,161.3 | 985.4 | 610.8 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 1.000 | 0.111 | 0.111 | 0.111 | 0.111 |
| Disk space / storage | 195 | 164 | 96.0 | 4,031.3 | 3,759.3 | 2,330.8 | 1,479.9 |
| Driver reinstall | 252 | 225 | 31.0 | 161.0 | 161.0 | 62.0 | 38.0 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 296.0 | 7,986.2 | 6,081.7 | 3,378.3 | 2,128.8 |

Shares: tickets caught / 1,787 16.56%; tickets caught / 1,345 22.01%; hours caught / all hours, uncapped 7.47%; hours caught / hours with a row, uncapped 8.99%; hours caught / all hours, 7 days 10.39%; hours caught / hours with a row, 7 days 13.31%; hours caught / all hours, 2 days 13.33%; hours caught / hours with a row, 2 days 17.33%; hours caught / all hours, 1 day 14.11%; hours caught / hours with a row, 1 day 18.42%

**best XGBoost, top 10% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 28,104 of fleet 281,041, 2026-08-15 28,100 of fleet 280,995, 2026-08-22 28,078 of fleet 280,778, 2026-08-29 28,028 of fleet 280,278, 2026-09-05 28,069 of fleet 280,686; in total **140,378** weighted PCs (fleet 1,403,778), **13,815** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 228.0 | 8,448.0 | 4,557.6 | 1,947.6 | 1,164.8 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 2.000 | 0.184 | 0.184 | 0.184 | 0.184 |
| Disk space / storage | 195 | 164 | 101.0 | 4,736.6 | 4,275.1 | 2,486.6 | 1,563.8 |
| Driver reinstall | 252 | 225 | 53.0 | 223.4 | 223.4 | 124.4 | 100.3 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 384.0 | 13,408.2 | 9,056.3 | 4,558.7 | 2,829.1 |

Shares: tickets caught / 1,787 21.49%; tickets caught / 1,345 28.55%; hours caught / all hours, uncapped 12.55%; hours caught / hours with a row, uncapped 15.10%; hours caught / all hours, 7 days 15.47%; hours caught / hours with a row, 7 days 19.82%; hours caught / all hours, 2 days 17.99%; hours caught / hours with a row, 2 days 23.38%; hours caught / all hours, 1 day 18.76%; hours caught / hours with a row, 1 day 24.48%

**best random forest, top 1% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 2,810 of fleet 281,041, 2026-08-15 2,810 of fleet 280,995, 2026-08-22 2,808 of fleet 280,778, 2026-08-29 2,803 of fleet 280,278, 2026-09-05 2,807 of fleet 280,686; in total **14,038** weighted PCs (fleet 1,403,778), **1,594** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 83.0 | 52.6 | 52.6 | 52.6 | 52.6 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Disk space / storage | 195 | 164 | 62.0 | 2,666.5 | 2,650.0 | 1,726.5 | 1,024.6 |
| Driver reinstall | 252 | 225 | 7.000 | 4.006 | 4.006 | 4.006 | 4.006 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 152.0 | 2,723.1 | 2,706.6 | 1,783.1 | 1,081.2 |

Shares: tickets caught / 1,787 8.51%; tickets caught / 1,345 11.30%; hours caught / all hours, uncapped 2.55%; hours caught / hours with a row, uncapped 3.07%; hours caught / all hours, 7 days 4.62%; hours caught / hours with a row, 7 days 5.92%; hours caught / all hours, 2 days 7.04%; hours caught / hours with a row, 2 days 9.15%; hours caught / all hours, 1 day 7.17%; hours caught / hours with a row, 1 day 9.36%

**best random forest, top 5% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 14,052 of fleet 281,041, 2026-08-15 14,050 of fleet 280,995, 2026-08-22 14,039 of fleet 280,778, 2026-08-29 14,014 of fleet 280,278, 2026-09-05 14,034 of fleet 280,686; in total **70,189** weighted PCs (fleet 1,403,778), **7,029** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 164.0 | 3,385.2 | 2,084.4 | 920.4 | 570.1 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Disk space / storage | 195 | 164 | 78.0 | 3,382.6 | 3,115.5 | 1,952.1 | 1,189.5 |
| Driver reinstall | 252 | 225 | 18.0 | 16.1 | 16.1 | 16.1 | 16.1 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 3.000 | 1.211 | 1.211 | 1.211 | 1.211 |
| total | 1,787 | 1,345 | 263.0 | 6,785.1 | 5,217.1 | 2,889.7 | 1,776.9 |

Shares: tickets caught / 1,787 14.72%; tickets caught / 1,345 19.55%; hours caught / all hours, uncapped 6.35%; hours caught / hours with a row, uncapped 7.64%; hours caught / all hours, 7 days 8.91%; hours caught / hours with a row, 7 days 11.42%; hours caught / all hours, 2 days 11.41%; hours caught / hours with a row, 2 days 14.82%; hours caught / all hours, 1 day 11.78%; hours caught / hours with a row, 1 day 15.37%

**best random forest, top 10% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 28,104 of fleet 281,041, 2026-08-15 28,100 of fleet 280,995, 2026-08-22 28,078 of fleet 280,778, 2026-08-29 28,028 of fleet 280,278, 2026-09-05 28,069 of fleet 280,686; in total **140,378** weighted PCs (fleet 1,403,778), **13,669** sample rows.

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 236.0 | 6,334.9 | 4,175.8 | 1,835.1 | 1,136.1 |
| Freezing / hanging | 155 | 102 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Disk space / storage | 195 | 164 | 90.0 | 3,791.8 | 3,519.8 | 2,169.4 | 1,349.5 |
| Driver reinstall | 252 | 225 | 24.0 | 39.5 | 39.5 | 39.5 | 39.5 |
| Wi-Fi | 95 | 57 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Battery / charger | 35 | 21 | 3.000 | 1.211 | 1.211 | 1.211 | 1.211 |
| total | 1,787 | 1,345 | 353.0 | 10,167.5 | 7,736.4 | 4,045.3 | 2,526.3 |

Shares: tickets caught / 1,787 19.75%; tickets caught / 1,345 26.25%; hours caught / all hours, uncapped 9.51%; hours caught / hours with a row, uncapped 11.45%; hours caught / all hours, 7 days 13.22%; hours caught / hours with a row, 7 days 16.93%; hours caught / all hours, 2 days 15.97%; hours caught / hours with a row, 2 days 20.75%; hours caught / all hours, 1 day 16.75%; hours caught / hours with a row, 1 day 21.86%

**ticket-history rule r1, top 1% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 1,293 of fleet 281,041, 2026-08-15 1,218 of fleet 280,995, 2026-08-22 1,199 of fleet 280,778, 2026-08-29 1,081 of fleet 280,278, 2026-09-05 1,051 of fleet 280,686; in total **5,842** weighted PCs (fleet 1,403,778), **5,842** sample rows (only 5,842 candidates exist).

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 57.0 | 1,775.8 | 639.8 | 278.7 | 182.7 |
| Freezing / hanging | 155 | 102 | 2.000 | 65.2 | 65.2 | 48.2 | 24.2 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 1.000 | 193.1 | 168.0 | 48.0 | 24.0 |
| Disk space / storage | 195 | 164 | 21.0 | 796.7 | 794.4 | 531.3 | 332.3 |
| Driver reinstall | 252 | 225 | 12.0 | 5.555 | 5.555 | 5.555 | 5.555 |
| Wi-Fi | 95 | 57 | 3.000 | 161.2 | 161.2 | 66.8 | 42.8 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 96.0 | 2,997.7 | 1,834.2 | 978.6 | 611.6 |

Shares: tickets caught / 1,787 5.37%; tickets caught / 1,345 7.14%; hours caught / all hours, uncapped 2.80%; hours caught / hours with a row, uncapped 3.38%; hours caught / all hours, 7 days 3.13%; hours caught / hours with a row, 7 days 4.01%; hours caught / all hours, 2 days 3.86%; hours caught / hours with a row, 2 days 5.02%; hours caught / all hours, 1 day 4.05%; hours caught / hours with a row, 1 day 5.29%

**ticket-history rule r1, top 5% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 1,293 of fleet 281,041, 2026-08-15 1,218 of fleet 280,995, 2026-08-22 1,199 of fleet 280,778, 2026-08-29 1,081 of fleet 280,278, 2026-09-05 1,051 of fleet 280,686; in total **5,842** weighted PCs (fleet 1,403,778), **5,842** sample rows (only 5,842 candidates exist).

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 57.0 | 1,775.8 | 639.8 | 278.7 | 182.7 |
| Freezing / hanging | 155 | 102 | 2.000 | 65.2 | 65.2 | 48.2 | 24.2 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 1.000 | 193.1 | 168.0 | 48.0 | 24.0 |
| Disk space / storage | 195 | 164 | 21.0 | 796.7 | 794.4 | 531.3 | 332.3 |
| Driver reinstall | 252 | 225 | 12.0 | 5.555 | 5.555 | 5.555 | 5.555 |
| Wi-Fi | 95 | 57 | 3.000 | 161.2 | 161.2 | 66.8 | 42.8 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 96.0 | 2,997.7 | 1,834.2 | 978.6 | 611.6 |

Shares: tickets caught / 1,787 5.37%; tickets caught / 1,345 7.14%; hours caught / all hours, uncapped 2.80%; hours caught / hours with a row, uncapped 3.38%; hours caught / all hours, 7 days 3.13%; hours caught / hours with a row, 7 days 4.01%; hours caught / all hours, 2 days 3.86%; hours caught / hours with a row, 2 days 5.02%; hours caught / all hours, 1 day 4.05%; hours caught / hours with a row, 1 day 5.29%

**ticket-history rule r1, top 10% of the fleet each Saturday.** PCs flagged per week: 2026-08-08 1,293 of fleet 281,041, 2026-08-15 1,218 of fleet 280,995, 2026-08-22 1,199 of fleet 280,778, 2026-08-29 1,081 of fleet 280,278, 2026-09-05 1,051 of fleet 280,686; in total **5,842** weighted PCs (fleet 1,403,778), **5,842** sample rows (only 5,842 candidates exist).

| issue | tickets in windows | with a row | tickets caught | hours caught, uncapped | hours caught, 7 days | hours caught, 2 days | hours caught, 1 day |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 787 | 624 | 57.0 | 1,775.8 | 639.8 | 278.7 | 182.7 |
| Freezing / hanging | 155 | 102 | 2.000 | 65.2 | 65.2 | 48.2 | 24.2 |
| Crash / blue screen / restart | 108 | 74 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| Boot / power | 160 | 78 | 1.000 | 193.1 | 168.0 | 48.0 | 24.0 |
| Disk space / storage | 195 | 164 | 21.0 | 796.7 | 794.4 | 531.3 | 332.3 |
| Driver reinstall | 252 | 225 | 12.0 | 5.555 | 5.555 | 5.555 | 5.555 |
| Wi-Fi | 95 | 57 | 3.000 | 161.2 | 161.2 | 66.8 | 42.8 |
| Battery / charger | 35 | 21 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| total | 1,787 | 1,345 | 96.0 | 2,997.7 | 1,834.2 | 978.6 | 611.6 |

Shares: tickets caught / 1,787 5.37%; tickets caught / 1,345 7.14%; hours caught / all hours, uncapped 2.80%; hours caught / hours with a row, uncapped 3.38%; hours caught / all hours, 7 days 3.13%; hours caught / hours with a row, 7 days 4.01%; hours caught / all hours, 2 days 3.86%; hours caught / hours with a row, 2 days 5.02%; hours caught / all hours, 1 day 4.05%; hours caught / hours with a row, 1 day 5.29%

## C5. The hours-share denominator of ISSUE_B_MEASURE_V3.md

The V3 hours share divides by **57,784.1 h** = the capped (7 days) hours of **all 1,787** window tickets, a ticket with no resolved time counting 0 h (not the 44,969.1 h of the 1,345 tickets with a row). The numerator is the capped hours of the tickets caught. Because caught tickets are all on PCs with a row, the share against the 1,345-ticket total would be higher by 57,784 / 44,969 = 1.285. The V3 figures in absolute hours:

| rule | flag share | hours caught (v3, capped 7 d, missing = 0) | share of all hours (v3 figure) | share of hours of the 1,345 with a row |
|---|---|---|---|---|
| RF raw | 1% | 2,706.6 | 4.68% | 6.02% |
| RF raw | 5% | 4,969.8 | 8.60% | 11.05% |
| RF raw | 10% | 7,489.1 | 12.96% | 16.65% |
| RF value | 1% | 25.1 | 0.04% | 0.06% |
| RF value | 5% | 434.0 | 0.75% | 0.97% |
| RF value | 10% | 2,680.5 | 4.64% | 5.96% |
| XGB raw | 1% | 3,209.0 | 5.55% | 7.14% |
| XGB raw | 5% | 5,745.7 | 9.94% | 12.78% |
| XGB raw | 10% | 8,616.9 | 14.91% | 19.16% |
| XGB value | 1% | 199.4 | 0.35% | 0.44% |
| XGB value | 5% | 3,320.7 | 5.75% | 7.38% |
| XGB value | 10% | 6,911.5 | 11.96% | 15.37% |
| r1 | 1% | 1,834.2 | 3.17% | 4.08% |
| r1 | 5% | 1,834.2 | 3.17% | 4.08% |
| r1 | 10% | 1,834.2 | 3.17% | 4.08% |
| r1-new | 1% | 1,661.1 | 2.87% | 3.69% |
| r1-new | 5% | 1,661.1 | 2.87% | 3.69% |
| r1-new | 10% | 1,661.1 | 2.87% | 3.69% |

## C6. Check against ISSUE_B_EXPLAINED.md and ISSUE_B_MEASURE_V3.md

Same ticket counts, rates and caught figures rebuilt here; `same` = identical as printed.

| item | other document | this run | other document is | same |
|---|---|---|---|---|
| tickets in the windows | 1,787 | 1,787 | EXPLAINED | yes |
| tickets with a row | 1,345 | 1,345 | EXPLAINED | yes |
| tickets without a row | 442 | 442 | EXPLAINED | yes |
| distinct PCs among the 1,345 | 1,222 | 1,222 | EXPLAINED | yes |
| tickets with two or more issues among the 1,345 | 132 | 132 | EXPLAINED | yes |
| scored tickets with no resolution time (version A) | 88 | 88 | EXPLAINED | yes |
| scored tickets with a resolution time | 1,257 | 1,257 | EXPLAINED | yes |
| unscored tickets with a resolution time | 411 | 411 | EXPLAINED | yes |
| hours of the 1,345, version A uncapped | 86,957.2 | 86,957.2 | EXPLAINED | yes |
| hours of the 1,345, version A capped 7 d (missing = 0) | 44,969.1 | 44,969.1 | EXPLAINED | yes |
| hours of the 1,787, version A capped 7 d (missing = 0) | 57,784.1 | 57,784.1 | MEASURE_V3 | yes |
| follow-ups among the 1,787 | 134 | 134 | MEASURE_V3 | yes |
| follow-ups among the 1,345 | 98 | 98 | MEASURE_V3 | yes |
| top-3 rate, random forest | 0.841 | 0.841 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), random forest | 0.997 0.767 0.434 0.389 0.836 0.919 0.143 0.478 | 0.997 0.767 0.434 0.389 0.836 0.919 0.143 0.478 | EXPLAINED | yes |
| top-3 rate, XGBoost | 0.836 | 0.836 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), XGBoost | 0.989 0.742 0.292 0.242 0.860 0.970 0.357 0.217 | 0.989 0.742 0.292 0.242 0.860 0.970 0.357 0.217 | EXPLAINED | yes |
| top-3 rate, logistic regression | 0.776 | 0.776 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), logistic regression | 0.846 0.767 0.311 0.463 0.854 0.889 0.243 0.174 | 0.846 0.767 0.311 0.463 0.854 0.889 0.243 0.174 | EXPLAINED | yes |
| top-3 rate, rule a (training top 3) | 0.674 | 0.674 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), rule a (training top 3) | 1.000 0.000 0.000 0.000 0.000 1.000 1.000 0.000 | 1.000 0.000 0.000 0.000 0.000 1.000 1.000 0.000 | EXPLAINED | yes |
| top-3 rate, rule b (own last 3) | 0.734 | 0.734 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), rule b (own last 3) | 1.000 0.082 0.066 0.063 0.404 0.996 0.971 0.043 | 1.000 0.082 0.066 0.063 0.404 0.996 0.971 0.043 | EXPLAINED | yes |
| top-3 rate, rule c (random 3) | 0.405 | 0.405 | EXPLAINED | yes |
| issue-specific top-3 rates (8 issues), rule c (random 3) | 0.370 0.390 0.406 0.326 0.304 0.406 0.443 0.348 | 0.370 0.390 0.406 0.326 0.304 0.406 0.443 0.348 | EXPLAINED | yes |
| tickets caught, XGB raw at 1% | 189.0 | 189.0 | MEASURE_V3 | yes |
| hours caught (capped 7 d, missing = 0), XGB raw at 1% | 3,209.0 | 3,209.0 | MEASURE_V3 | yes |
| tickets caught, RF raw at 1% | 152.0 | 152.0 | MEASURE_V3 | yes |
| hours caught (capped 7 d, missing = 0), RF raw at 1% | 2,706.6 | 2,706.6 | MEASURE_V3 | yes |
| tickets caught, XGB raw at 5% | 296.0 | 296.0 | MEASURE_V3 | yes |
| hours caught (capped 7 d, missing = 0), XGB raw at 5% | 5,745.7 | 5,745.7 | MEASURE_V3 | yes |
| tickets caught, r1 at 1% | 96.0 | 96.0 | MEASURE_V3 | yes |
| hours caught (capped 7 d, missing = 0), r1 at 1% | 1,834.2 | 1,834.2 | MEASURE_V3 | yes |

