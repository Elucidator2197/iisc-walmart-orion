# ALLPC_HEADLINE_V1: the six headline tables (step 21i-H, read only)

Written for the project owner. Company data only: no PC name, serial, user name, ticket number or ticket text. No model was fitted and nothing was pulled. **Hours** = resolved minus opened, uncapped; **mean** = total hours / tickets *with* a resolved time; **median** = half of the tickets were resolved within that many hours; the tickets without a resolved time are counted and have no hours. Blocks are alert weeks (Saturday to Friday). The final test W38-W42 is shown as a ticket count only; tables 1-3 take the whole-period figures from the already reported Part 1 tables (`reports/allpc_compare_v1/part1_*.csv`, `FUNNEL_AND_HOURS_ALLPC.md`), nothing of the test weeks was opened again. Tables 4-6 use the saved per-ticket results of the current choice (XGBoost step-16, inputs A4, seed 0) on the three rolling checks W28-W37; the script is `docs/build_log/ALLPC_COMPARE_V1_scripts/headline.py`.

## Table 1. The ticket funnel (whole period), and what P is made of

| step | tickets | PCs | total hours | mean hours | median hours (half resolved within) | no resolved time |
|---|---|---|---|---|---|---|
| All tickets | 3,998,450 | not kept | 485,646,906 | 130.44 | 8.37 | 275,338 |
| Tied to one PC (full name, serial, text name) | 136,031 | not kept | 10,003,037 | 76.32 | 1.02 | 4,963 |
| Conflicting links out | 134,324 | not kept | 9,862,080 | 76.22 | 1.03 | 4,928 |
| The PC has readings before the ticket | 128,846 | not kept | 9,518,869 | 76.68 | 1.02 | 4,715 |
| PCs in use (Windows, Mac, VM) | 119,486 | 60,552 | 8,378,148 | 72.69 | 0.93 | 4,233 |
| Bulk-closed Freezing tickets out = **P** | 119,471 | 60,540 | 8,360,278 | 72.55 | 0.93 | 4,233 |

| P split | tickets | total hours | mean hours | median hours (half resolved within) | no resolved time |
|---|---|---|---|---|---|
| **P** (as above) | 119,471 | 8,360,278 | 72.55 | 0.93 | 4,233 |
| Not about the PC itself (other rules only) | 69,442 | 4,258,884 | 62.91 | 0.52 | 1,742 |
| Fit no issue | 13,326 | 1,499,834 | 119.81 | 3.93 | 808 |
| Device or hardware issues (the next two rows added) | 36,703 | 2,601,560 | 74.29 | see note | 1,683 |
| &nbsp;&nbsp;The 11 issues | 17,099 | 1,414,150 | 84.49 | 1.78 | 361 |
| &nbsp;&nbsp;Device issues we leave out (the next two lines added) | 19,604 | 1,187,410 | 64.95 | see note | 1,322 |
| &nbsp;&nbsp;&nbsp;&nbsp;of which: the 4 left-out device issues | 8,945 | 711,752 | 86.16 | 22.57 | 684 |
| &nbsp;&nbsp;&nbsp;&nbsp;of which: other hardware rules only | 10,659 | 475,658 | 47.47 | 1.47 | 638 |

Check: 69,442 + 13,326 + 17,099 + 8,945 + 10,659 = 119,471 = P (119,471). PCs: distinct PCs with a ticket opened up to W37 (the test weeks are not opened); the PC count of the first three steps was not kept (the link step keeps ticket rows of PCs in use only); for reference the largest single link rule ties tickets of 50,592 PCs (full name 34,489, serial 49,940, text name 50,592). Note on medians: the median of a union is not the median of its parts, and the whole-period median of the two combined rows would need the resolved times of the test weeks W38-W42, which this job does not open; the medians of their parts are shown.

## Table 2. The 11 issues, whole period (each ticket once, in the owner's order)

| issue (each ticket once, owner's order) | tickets | total hours | mean hours | median hours (half resolved within) | no resolved time |
|---|---|---|---|---|---|
| Slow / unresponsive | 6,356 | 498,148 | 79.69 | 1.37 | 105 |
| Driver reinstall | 1,924 | 165,607 | 88.32 | 1.03 | 49 |
| Component failure | 1,888 | 73,730 | 39.18 | 1.56 | 6 |
| Windows OS issue | 868 | 64,453 | 75.92 | 17.59 | 19 |
| Crash / blue screen / restart | 962 | 191,025 | 208.31 | 30.98 | 45 |
| Disk space / storage | 847 | 51,535 | 61.87 | 3.74 | 14 |
| Freezing / hanging | 704 | 73,849 | 108.44 | 10.61 | 23 |
| Wi-Fi | 644 | 98,034 | 159.66 | 21.19 | 30 |
| Boot / power | 588 | 70,320 | 124.68 | 0.95 | 24 |
| Battery / charger | 521 | 19,801 | 39.76 | 0.56 | 23 |
| Network connectivity | 1,797 | 107,648 | 60.68 | 1.35 | 23 |
| **TOTAL the 11** | 17,099 | 1,414,150 | 84.49 | 1.78 | 361 |

## Table 3. The 11 issues by block

| block (alert weeks, Saturday to Friday) | tickets | total hours | mean hours | median hours (half resolved within) | no resolved time |
|---|---|---|---|---|---|
| W05-W21 (history) | 6,664 | 822,552 | 125.35 | 2.96 | 102 |
| W22-W27 (learning only) | 3,303 | 231,719 | 70.73 | 1.62 | 27 |
| W28-W31 (check 1) | 2,230 | 120,805 | 54.81 | 1.18 | 26 |
| W32-W34 (check 2) | 1,379 | 92,696 | 69.28 | 1.55 | 41 |
| W35-W37 (check 3) | 1,301 | 68,855 | 54.17 | 1.11 | 30 |
| *Development total W22-W37 (= W22-W27 + the three checks; a subtotal, not added again)* | 8,213 | 514,074 | 63.55 | 1.38 | 124 |
| W43+ (dropped) | 184 | 682 | 4.35 | 0.43 | 27 |
| W38-W42 (final test, **tickets only**) | 2,038 | not read | not read | not read | not read |
| **All blocks added** (tickets) / all blocks except the test (hours) | **17,099** | 1,337,308 | 90.31 |  | 253 |

The rows W05-W21, W22-W27, the three checks, W43+ and the test add to 17,099 tickets (development W22-W37 = 8,213 = W22-W27 + the three checks).

## Table 4. The current model on the three checks, per issue

**Tickets checked.** The three checks hold 4,910 tickets of the 11 issues (by alert week). **4,650** of them had a scored PC on their alert Saturday (the PC had 7 or more reading days in the 43-day window ending the day before, and the PC-Saturday was in the check rows); only these can be correct or caught, and all percentages below are of these. 'Correct in top 3' = an issue of the ticket is among the three highest chances of the PC's row on the Saturday of the ticket's week (issues the PC had open are not offered); 'top 1' = it is the single highest. **Limit:** the saved results hold one hit per ticket, not the score of each issue, so a ticket that fits several issues is counted under its first issue in the owner's order, and 'correct' means any of its issues was in the top 3 (the saved calibrated scores were deleted in the clean-up; refitting is not allowed in this job).

**4a. Counts**

| issue (each ticket once) | tickets in the checks | with a scored PC that Saturday | correct in top 3 | % of scored | correct at top 1 | % of scored |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,728 | 1,665 | 1,610 | 96.7% | 1,268 | 76.2% |
| Driver reinstall | 607 | 550 | 455 | 82.7% | 177 | 32.2% |
| Component failure | 676 | 652 | 462 | 70.9% | 142 | 21.8% |
| Windows OS issue | 268 | 250 | 143 | 57.2% | 66 | 26.4% |
| Crash / blue screen / restart | 243 | 228 | 42 | 18.4% | 3 | 1.3% |
| Disk space / storage | 234 | 224 | 151 | 67.4% | 136 | 60.7% |
| Freezing / hanging | 201 | 186 | 82 | 44.1% | 33 | 17.7% |
| Wi-Fi | 154 | 138 | 48 | 34.8% | 10 | 7.2% |
| Boot / power | 166 | 162 | 11 | 6.8% | 1 | 0.6% |
| Battery / charger | 166 | 158 | 75 | 47.5% | 24 | 15.2% |
| Network connectivity | 467 | 437 | 228 | 52.2% | 76 | 17.4% |
| **All 11** | 4,910 | 4,650 | 3,307 | 71.1% | 1,936 | 41.6% |

**4b. Hours** (hours of the scored tickets, and of those that were correct in the top 3)

| issue | scored tickets | no resolved time | total hours | mean hours | median hours | correct (top 3): tickets | their total hours | their mean hours | their median hours | % of the hours |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,665 | 18 | 102,282 | 62.10 | 0.97 | 1,610 | 97,966 | 61.54 | 0.90 | 95.8% |
| Driver reinstall | 550 | 13 | 13,841 | 25.77 | 0.39 | 455 | 8,267 | 18.33 | 0.38 | 59.7% |
| Component failure | 652 | 2 | 18,142 | 27.91 | 1.55 | 462 | 9,196 | 19.99 | 1.60 | 50.7% |
| Windows OS issue | 250 | 7 | 15,769 | 64.89 | 2.14 | 143 | 10,323 | 73.22 | 15.94 | 65.5% |
| Crash / blue screen / restart | 228 | 10 | 37,960 | 174.13 | 48.25 | 42 | 7,993 | 194.96 | 46.67 | 21.1% |
| Disk space / storage | 224 | 4 | 8,419 | 38.27 | 3.87 | 151 | 5,884 | 39.76 | 9.50 | 69.9% |
| Freezing / hanging | 186 | 4 | 16,019 | 88.02 | 17.58 | 82 | 10,656 | 129.96 | 44.54 | 66.5% |
| Wi-Fi | 138 | 5 | 11,468 | 86.23 | 17.71 | 48 | 2,082 | 44.30 | 1.72 | 18.2% |
| Boot / power | 162 | 13 | 12,882 | 86.46 | 1.90 | 11 | 1,638 | 163.82 | 30.96 | 12.7% |
| Battery / charger | 158 | 2 | 4,577 | 29.34 | 0.69 | 75 | 320 | 4.26 | 0.43 | 7.0% |
| Network connectivity | 437 | 11 | 28,068 | 65.89 | 2.14 | 228 | 13,034 | 58.45 | 2.72 | 46.4% |
| **All 11** | 4,650 | 89 | 269,428 | 59.07 | 1.23 | 3,307 | 167,362 | 51.18 | 1.10 | 62.1% |

**4c. The same per check**

| check | tickets | scored | correct in top 3 | % of scored | correct at top 1 | % of scored |
|---|---|---|---|---|---|---|
| W28-W31 | 2,230 | 2,101 | 1,463 | 69.6% | 830 | 39.5% |
| W32-W34 | 1,379 | 1,302 | 944 | 72.5% | 551 | 42.3% |
| W35-W37 | 1,301 | 1,247 | 900 | 72.2% | 555 | 44.5% |

**4d. Hours per check**

| check | scored tickets | no resolved time | total hours | mean hours | median hours | correct (top 3): tickets | their total hours | their mean hours | their median hours | % of the hours |
|---|---|---|---|---|---|---|---|---|---|---|
| W28-W31 | 2,101 | 23 | 113,782 | 54.76 | 1.17 | 1,463 | 67,393 | 46.35 | 1.06 | 59.2% |
| W32-W34 | 1,302 | 37 | 89,255 | 70.56 | 1.56 | 944 | 55,214 | 59.50 | 1.18 | 61.9% |
| W35-W37 | 1,247 | 29 | 66,390 | 54.51 | 1.11 | 900 | 44,755 | 50.40 | 1.05 | 67.4% |

**4e. Per issue and check:** correct in top 3 / scored (%)

| issue: correct in top 3 / scored (%) | W28-W31 | W32-W34 | W35-W37 |
|---|---|---|---|
| Slow / unresponsive | 724 / 761 (95.1%) | 418 / 423 (98.8%) | 468 / 481 (97.3%) |
| Driver reinstall | 278 / 297 (93.6%) | 99 / 122 (81.1%) | 78 / 131 (59.5%) |
| Component failure | 155 / 293 (52.9%) | 171 / 195 (87.7%) | 136 / 164 (82.9%) |
| Windows OS issue | 52 / 109 (47.7%) | 54 / 80 (67.5%) | 37 / 61 (60.7%) |
| Crash / blue screen / restart | 12 / 108 (11.1%) | 20 / 66 (30.3%) | 10 / 54 (18.5%) |
| Disk space / storage | 71 / 108 (65.7%) | 45 / 63 (71.4%) | 35 / 53 (66.0%) |
| Freezing / hanging | 21 / 63 (33.3%) | 33 / 75 (44.0%) | 28 / 48 (58.3%) |
| Wi-Fi | 38 / 55 (69.1%) | 3 / 41 (7.3%) | 7 / 42 (16.7%) |
| Boot / power | 0 / 68 (0.0%) | 6 / 55 (10.9%) | 5 / 39 (12.8%) |
| Battery / charger | 25 / 60 (41.7%) | 25 / 56 (44.6%) | 25 / 42 (59.5%) |
| Network connectivity | 87 / 179 (48.6%) | 70 / 126 (55.6%) | 71 / 132 (53.8%) |

**Why C12 used 3,061 tickets.** C12 compares a weekly list with daily lists at the same number of alerts per week. A daily list needs all 7 alert days before a ticket, so its tickets are those opened from 6 days after the first alert day of each check, up to the last alert day (Sat 12 Sep at the latest, because nothing after Fri 18 Sep is read). The first 6 days of every check and the last week of check 3 (13-18 Sep) are left out for all arms, so the arms are compared on the same tickets:

| check | scored tickets (tables 4 and 5) | tickets used in C12 |
|---|---|---|
| W28-W31 | 2,101 | 1,656 |
| W32-W34 | 1,302 | 927 |
| W35-W37 | 1,247 | 478 |
| **All** | 4,650 | 3,061 |

## Table 5. Early alerts (the weekly Saturday list), three checks together

'Tickets that could be caught' = the 4,650 scored tickets of table 4. Tickets caught are summed over the folds; a PC exactly at the budget line counts as its fraction, so counts have a decimal. Hours and the median days use the same fractions as weights. **Median days of warning** = from the alert Saturday (start of the day) to the time the ticket was opened. Alerts per Saturday = flagged PCs (weighted to the whole fleet) per Saturday, averaged over the 10 check Saturdays. **Limit:** the per-issue-budget list was scored in step 21i from the fit that was deleted afterwards, so only its totals (tickets, hours, alerts) were kept, not its per-ticket results (no mean, median or days of warning).

| alert list | tickets caught | % of the tickets that could be caught | total hours of the tickets caught | mean hours | median hours (half resolved within) | caught without a resolved time | alerts per Saturday | median days of warning |
|---|---|---|---|---|---|---|---|---|
| Fleet list 0.25% | 224.0 | 4.8% | 1,803 | 8.12 | 0.53 | 2.0 | 842 | 3.91 |
| Fleet list 1% | 473.0 | 10.2% | 9,962 | 21.20 | 0.65 | 3.0 | 3,370 | 3.92 |
| Fleet list 5% | 818.0 | 17.6% | 26,908 | 33.22 | 0.68 | 8.0 | 16,848 | 4.01 |
| Per-issue budgets, 5% in total | 867.0 | 18.6% | 27,340 | not kept | not kept | not kept | 16,848 | not kept |

**5b. Per check**

| check | fleet list | tickets caught | % of those that could be caught | total hours | mean hours | median hours | alerts per Saturday | median days of warning |
|---|---|---|---|---|---|---|---|---|
| W28-W31 | 0.25% | 82.0 | 3.9% | 132 | 1.61 | 0.87 | 829 | 4.34 |
| W28-W31 | 1% | 186.0 | 8.9% | 2,089 | 11.23 | 0.91 | 3,314 | 4.32 |
| W28-W31 | 5% | 342.0 | 16.3% | 11,580 | 33.96 | 0.93 | 16,572 | 4.26 |
| W32-W34 | 0.25% | 59.0 | 4.5% | 1,158 | 20.32 | 0.38 | 846 | 3.91 |
| W32-W34 | 1% | 135.0 | 10.4% | 3,704 | 28.06 | 0.66 | 3,382 | 3.90 |
| W32-W34 | 5% | 229.0 | 17.6% | 9,252 | 41.12 | 0.66 | 16,912 | 3.90 |
| W35-W37 | 0.25% | 83.0 | 6.7% | 512 | 6.17 | 0.46 | 858 | 3.51 |
| W35-W37 | 1% | 152.0 | 12.2% | 4,168 | 27.42 | 0.54 | 3,431 | 3.75 |
| W35-W37 | 5% | 247.0 | 19.8% | 6,076 | 24.90 | 0.55 | 17,153 | 4.03 |

## Table 6. Development tickets by PC type

Development = W22-W37 (8,213 tickets); the first block W22-W27 is learning only, so the model's results (correct in top 3, caught at 1%) exist for the three checks W28-W37 only. Percentages are of the scored tickets of the checks.

| PC type | development tickets W22-W37 | total hours | mean hours | median hours | tickets in the 3 checks | scored | correct in top 3 | % of scored | caught at 1% | % of scored |
|---|---|---|---|---|---|---|---|---|---|---|
| Windows | 6,531 | 422,202 | 65.64 | 1.59 | 3,859 | 3,684 | 2,672 | 72.5% | 454.0 | 12.3% |
| Mac | 1,413 | 57,364 | 40.97 | 0.70 | 915 | 840 | 541 | 64.4% | 1.0 | 0.1% |
| VM | 269 | 34,508 | 134.27 | 4.48 | 136 | 126 | 94 | 74.6% | 18.0 | 14.3% |
| **All** | 8,213 | 514,074 | 63.55 | 1.38 | 4,910 | 4,650 | 3,307 | 71.1% | 473.0 | 10.2% |
