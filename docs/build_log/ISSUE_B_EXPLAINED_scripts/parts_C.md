### C1. Every validation ticket scored once

| check | value |
|---|---|
| validation tickets (P, target issue, latest Saturday W32-W36) | 1787 |
| with a row | 1345 |
| scored (rows of the rank matrix) | 1345 |
| distinct ticket ids among scored | 1345 |
| duplicated ticket ids | 0 |
| tickets whose (PC, Saturday) row appears for 2+ tickets | 127 |
| score matrix rows with a missing score | 0 |

### C2. Lead time (days from the end of the input window to the ticket opening)

min 3, median 6, max 9, mean 6.53.

| lead band (days) | tickets | random_forest top-3 rate | xgboost top-3 rate | logistic_regression top-3 rate | rule_a top-3 rate | rule_b top-3 rate |
|---|---|---|---|---|---|---|
| 0-2 | 0 |  |  |  |  |  |
| 3-5 | 383 | 0.822 | 0.841 | 0.783 | 0.658 | 0.728 |
| 6-8 | 764 | 0.844 | 0.830 | 0.777 | 0.690 | 0.740 |
| 9+ | 198 | 0.864 | 0.854 | 0.758 | 0.641 | 0.722 |

By construction a ticket is scored on the latest Saturday on or before its opening, and the window ends 3 days before that Saturday: lead = 3 (Saturday) to 9 (Friday) days; the 0-2 band is empty.

By weekday of opening (one lead value each):

| dow | tickets | lead | random_forest top-3 |
|---|---|---|---|
| Saturday | 68 | 3 | 0.765 |
| Sunday | 62 | 4 | 0.790 |
| Monday | 253 | 5 | 0.846 |
| Tuesday | 298 | 6 | 0.872 |
| Wednesday | 235 | 7 | 0.872 |
| Thursday | 231 | 8 | 0.779 |
| Friday | 198 | 9 | 0.864 |

### C3. Hours saved: sensitivity

All hours of the 1345 scored tickets: 86,957.2 h. The 10 longest tickets hold 12,459.0 h = 14.3% of it (longest 1,455 h = 61 days; 154 tickets are over 7 days and hold 78.0% of the hours). Capped at 7 days (168 h) the total is 44,969.1 h.

| set | hours saved (as reported) | share of all hours | share with each ticket capped at 7 days | share, hit tickets with lead >= 3 days (all of them) | share, hit tickets with lead >= 6 days | share of tickets that are hits |
|---|---|---|---|---|---|---|
| random_forest | 65868.600 | 0.757 | 0.762 | 0.757 | 0.485 | 0.841 |
| xgboost | 62415.900 | 0.718 | 0.731 | 0.718 | 0.472 | 0.836 |
| logistic_regression | 60124.800 | 0.691 | 0.705 | 0.691 | 0.442 | 0.776 |
| rule_a | 31891.400 | 0.367 | 0.465 | 0.367 | 0.281 | 0.674 |
| rule_b | 35420.600 | 0.407 | 0.531 | 0.407 | 0.306 | 0.734 |
| rule_c | 39421.900 | 0.453 | 0.438 | 0.453 | 0.291 | 0.405 |

The 10 longest tickets (opened and resolved dates; 10 distinct PCs among them):

| rank by hours | hours | issue(s) | random_forest hit | rule_b hit | opened | resolved |
|---|---|---|---|---|---|---|
| 1 | 1455.200 | Boot / power | yes | no | 2026-08-09 | 2026-10-09 |
| 2 | 1266.000 | Freezing / hanging | yes | no | 2026-08-14 | 2026-10-06 |
| 3 | 1244.100 | Freezing / hanging | yes | no | 2026-08-17 | 2026-10-08 |
| 4 | 1239.500 | Freezing / hanging | yes | no | 2026-08-15 | 2026-10-06 |
| 5 | 1221.800 | Freezing / hanging | yes | no | 2026-08-16 | 2026-10-06 |
| 6 | 1217.500 | Freezing / hanging | yes | no | 2026-08-17 | 2026-10-07 |
| 7 | 1213.800 | Freezing / hanging | yes | no | 2026-08-16 | 2026-10-06 |
| 8 | 1201.700 | Freezing / hanging | yes | no | 2026-08-19 | 2026-10-08 |
| 9 | 1201.100 | Freezing / hanging | yes | no | 2026-08-17 | 2026-10-06 |
| 10 | 1198.400 | Freezing / hanging | yes | no | 2026-08-17 | 2026-10-06 |

Hours-saved share after taking the 10 longest tickets out of both the hits and the total:

| set | share of all hours without the 10 longest tickets |
|---|---|
| random_forest | 0.717 |
| xgboost | 0.690 |
| logistic_regression | 0.659 |
| rule_a | 0.428 |
| rule_b | 0.475 |
| rule_c | 0.463 |

### C4. No leakage

| check | result |
|---|---|
| stored disk_pct_mean equals the mean recomputed from days <= window end (300 validation rows) | 300 of 300 equal |
| stored uptime_last equals the last reading recomputed from days <= window end | 300 of 300 equal |
| latest reading day used by the recomputation is <= window end | True |
| training rows kept (not purged) | 114,366; last Saturday 2026-07-18; latest label-window end 2026-07-31 |
| first Monday of the validation block | 2026-08-03 |
| kept training rows whose label window reaches that Monday | 0 |
| earliest validation ticket opening day | 2026-08-08 |
| latest day any training label looks at vs earliest validation ticket | 2026-07-31 < 2026-08-08: True |

**Finding on the within-week scaling.** The fleet mean and SD of an ISO week (`frame.week_stats`, lines 173-181) are taken over the whole Monday-Sunday week, and the window ends on a Wednesday, so the last three window days (Mon-Wed) are scaled with a mean and SD that also include the Thursday-Sunday readings after the window end, the reference Saturday and the day after. These are fleet averages, not a PC's own readings, and they do not carry any ticket information; the size of the effect:

| week | reference day | window end | days of that week after the window end used by the scaling | largest shift of the weekly mean, in SDs | reading | largest relative shift of the weekly SD |
|---|---|---|---|---|---|---|
| 2026-W32 | 2026-08-08 | 2026-08-05 | 4 | 0.049 | uptime | 0.110 |
| 2026-W33 | 2026-08-15 | 2026-08-12 | 4 | 0.029 | uptime | 0.057 |
| 2026-W34 | 2026-08-22 | 2026-08-19 | 4 | 0.063 | event_appcrash | 0.116 |
| 2026-W35 | 2026-08-29 | 2026-08-26 | 4 | 0.042 | uptime | 0.242 |
| 2026-W36 | 2026-09-05 | 2026-09-02 | 4 | 0.095 | uptime | 0.074 |

### C5. The tickets without a row

442 tickets (EDA-consistent count: 442).

| reason | tickets |
|---|---|
| PC not in the registry population | 369 |
| fewer than 7 days with readings in the window | 73 |

Of those outside the population:

| os | tickets |
|---|---|
| Mac | 306 |
| other / not in registry | 5 |
| virtual machine | 58 |

By issue and reason (a two-issue ticket is counted under both issues):

| reason | Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|---|
| PC not in the registry population | 135 | 64 | 29 | 81 | 30 | 5 | 33 | 14 |
| fewer than 7 days with readings in the window | 28 | 4 | 8 | 4 | 3 | 22 | 9 | 2 |

Share without a row per issue:

| issue | scored tickets | tickets without a row | share without a row |
|---|---|---|---|
| Slow / unresponsive | 624 | 163 | 0.207 |
| Freezing / hanging | 159 | 68 | 0.300 |
| Crash / blue screen / restart | 106 | 37 | 0.259 |
| Boot / power | 95 | 85 | 0.472 |
| Disk space / storage | 171 | 33 | 0.162 |
| Driver reinstall | 234 | 27 | 0.103 |
| Wi-Fi | 70 | 42 | 0.375 |
| Battery / charger | 23 | 16 | 0.410 |

Resolution hours (opened to resolved; means and medians use only tickets that have a resolved time):

| group | tickets | tickets with a resolution time | mean hours | median hours | total hours |
|---|---|---|---|---|---|
| scored (with a row) | 1345 | 1257 | 69.200 | 1.100 | 86957.000 |
| without a row | 442 | 411 | 43.900 | 1.100 | 18042.000 |

### C6. Macro average of the top-3 rate over the 8 issues

Issue-specific rate = share of the issue's tickets for which that issue is among the 3 highest-scored (or named). Either-issue rate = share of the issue's tickets that are hits by the overall rule (either of its issues). Macro = plain mean of the 8 issue rates.

| set | micro (all tickets, either issue) | macro of issue-specific rates | macro of either-issue rates | Slow | Freezing | Crash | Boot | Disk space | Driver reinstall | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|---|---|---|
| random_forest | 0.841 | 0.620 | 0.688 | 0.997 | 0.767 | 0.434 | 0.389 | 0.836 | 0.919 | 0.143 | 0.478 |
| xgboost | 0.836 | 0.584 | 0.662 | 0.989 | 0.742 | 0.292 | 0.242 | 0.860 | 0.970 | 0.357 | 0.217 |
| logistic_regression | 0.776 | 0.568 | 0.646 | 0.846 | 0.767 | 0.311 | 0.463 | 0.854 | 0.889 | 0.243 | 0.174 |
| rule_a | 0.674 | 0.375 | 0.480 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 | 1.000 | 1.000 | 0.000 |
| rule_b | 0.734 | 0.453 | 0.548 | 1.000 | 0.082 | 0.066 | 0.063 | 0.404 | 0.996 | 0.971 | 0.043 |
| rule_c | 0.405 | 0.374 | 0.435 | 0.370 | 0.390 | 0.406 | 0.326 | 0.304 | 0.406 | 0.443 | 0.348 |

Tickets per issue used (a two-issue ticket is in both issues):

| issue | tickets of the issue | share of the 1,345 tickets |
|---|---|---|
| Slow / unresponsive | 624 | 0.464 |
| Freezing / hanging | 159 | 0.118 |
| Crash / blue screen / restart | 106 | 0.079 |
| Boot / power | 95 | 0.071 |
| Disk space / storage | 171 | 0.127 |
| Driver reinstall | 234 | 0.174 |
| Wi-Fi | 70 | 0.052 |
| Battery / charger | 23 | 0.017 |

### C7. Wi-Fi by validation week

| week of the Saturday row | Saturday | Wi-Fi tickets scored | random_forest Wi-Fi named in top 3 | xgboost Wi-Fi named in top 3 | logistic_regression Wi-Fi named in top 3 | rule_a Wi-Fi named in top 3 | rule_b Wi-Fi named in top 3 |
|---|---|---|---|---|---|---|---|
| 2026-W32 | 2026-08-08 | 15 | 0.133 | 0.467 | 0.400 | 1.000 | 1.000 |
| 2026-W33 | 2026-08-15 | 13 | 0.077 | 0.231 | 0.154 | 1.000 | 0.923 |
| 2026-W34 | 2026-08-22 | 14 | 0.286 | 0.357 | 0.286 | 1.000 | 1.000 |
| 2026-W35 | 2026-08-29 | 16 | 0.188 | 0.250 | 0.312 | 1.000 | 1.000 |
| 2026-W36 | 2026-09-05 | 12 | 0.000 | 0.500 | 0.000 | 1.000 | 0.917 |

### C7b. How much of rule b comes from the PC's own history: repeat tickets

Share of each issue's validation tickets whose PC already had a ticket of the same issue (anywhere in P) before the Saturday row. Rule b names the PC's own last issues first and fills the rest from rule a's three issues (Slow, Driver reinstall, Wi-Fi): its Wi-Fi success is mostly that fill, not history:

| issue | validation tickets | PC had an earlier ticket of the same issue before the Saturday | share |
|---|---|---|---|
| Slow / unresponsive | 624 | 146 | 0.234 |
| Freezing / hanging | 159 | 13 | 0.082 |
| Crash / blue screen / restart | 106 | 7 | 0.066 |
| Boot / power | 95 | 6 | 0.063 |
| Disk space / storage | 171 | 69 | 0.404 |
| Driver reinstall | 234 | 47 | 0.201 |
| Wi-Fi | 70 | 12 | 0.171 |
| Battery / charger | 23 | 1 | 0.043 |

