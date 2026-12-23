# RECONCILE_V1: one set of validation numbers on the whole fleet (step 21-R, 4 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file, in `reports/reconcile_v1/`, `reports/figures_data/val/` or `reports/dashboard/`. Off VPN, no pulls, no git, no tests, no gate, no `make audit`; one worker at `nice -n 19`, no training, no re-scoring: every score is read from the two saved files below. Validation W32-W36 only; the test block (from Sat 12 Sep) is not read, so tickets of 12 Sep are left out. First-round PCs only (about 289,000 scored each Saturday). PCs are written "PCs".

Scripts: `docs/build_log/RECONCILE_V1_scripts/` (`reconcile.py` makes every CSV, `make_md.py` this file). Tables: `reports/reconcile_v1/*.csv`.

**Score set.** direct = `results/direct_daily_v1/recommended/validation_scores.parquet` (weekly A4, calibration on the last 4 training weeks); mixed = `results/mixed_v2/saturday/scores_mixed_v2_F3.parquet`. Same PCs, same Saturdays (5 Saturdays: 8, 15, 22, 29 Aug and 5 Sep; 289,815, 289,620, 289,009, 288,630, 289,018 PCs scored).

## 1. The definition (one sentence)

> **Base = the scorable tickets of the 8 issues (the PC was scored on that Saturday); a ticket is *predicted* when its PC was on that Saturday's list AND one of the ticket's issues was in the PC's top 3 AND the ticket opened in the 7-day window after the gap day (the list Saturday itself is the gap day: readings end the day before, so a ticket opened that day may have come before the list; the window is Sunday to the next Saturday, cut at 11 Sep).**

Base: **1,346 tickets, 107,866 hours** (a ticket without a resolved time counts as a ticket and has no hours; a ticket that fits several issues is one ticket, hit when any of its issues is in the top 3; in per-issue rows it sits under its first issue in training order, so the rows add up). Hours = resolved minus opened, no cap. Top 3 = the three highest calibrated chances among the issues the PC does not already have open. A list of s% is the top s% of that Saturday's scored PCs by their highest calibrated chance (ties by the order of the PC universe). "Random" = random PCs naming 3 random issues. Days of warning = calendar days from the list Saturday to the ticket (1 to 7). Intervals: 95%, 1,000 resamples of PCs (Poisson(1) weights, seed 7), paired where two methods are compared.

## 2. Part 1: why one report says 210 of 1,127 and another 259 of 1,359

Same scores and same 1% list (about 2,892 PCs a Saturday); the numbers differ only in **which tickets form the base** and **what counts as a hit**.

| step | tickets |
|---|---|
| all tickets of the 8 issues opened gap day to day 6 (W32-W36, any PC) | 1,798 |
| of them, the PC was scored on that Saturday (21-P base) | 1,359 |
| of them, opened 9 Aug-6 Sep (21-D base) | 1,127 |
| tickets opened day 1-7 after a Saturday, 9 Aug-11 Sep, any PC | 1,784 |
| of them, the PC was scored on that Saturday (21-R base) | 1,346 |


- 1,798 -> 1,359: 439 tickets belong to a PC that was not scored on that Saturday (fewer than 7 days with readings in the 43-day window), so no list could name it.
- 1,359 -> 1,127: the direct_daily report (21-D) counted the calendar days 9 Aug-6 Sep, which drops the tickets of 8 Aug and of 7-11 Sep (W36 had 2 of its 7 days).
- Old window (list day to day 6): 70 scorable tickets (8,777 h) were opened **on the list Saturday itself**, the gap day; 21-D kept that day for 4 of 5 weeks, 21-P for all 5. New window (day 1-7): 57 tickets fall on day 7 (the next Saturday); the one test-block day (12 Sep) is not read.


**The three definitions on the 1% list (same scores):**

| definition | base tickets | base hours | predicted, 1% list | % of base | hours predicted |
|---|---|---|---|---|---|
| 21-D (direct_daily_v1): tickets 9 Aug-6 Sep, list names the ticket's issue (first choice) | 1,127 | 97,586 | 210 | 18.6% | 4,296 |
| 21-D window, issue in the PC's top 3 | 1,127 | 97,586 | 284 | 25.2% | 5,120 |
| 21-P: gap day to day 6 of each week, list names the ticket's issue (first choice) | 1,359 | 108,181 | 259 | 19.1% | 5,041 |
| 21-P window, issue in the PC's top 3 | 1,359 | 108,181 | 342 | 25.2% | 6,210 |
| 21-R (new): day 1 to day 7 after the gap day, issue in the PC's top 3 | 1,346 | 107,866 | 341 | 25.3% | 6,039 |


Reading the table: 21-D (210 of 1,127) and 21-P (259 of 1,359) are both right for what they counted; they are not comparable because they use different bases (rows 1 and 3) **and** the same strict rule (the list's first choice must be the ticket's issue). The base change alone moves the 21-D count to 259 (+49); the top-3 rule adds +74 on the 21-D base (210 -> 284) and +83 on the 21-P base (259 -> 342).


**Which window is correct for "predicted before the ticket was raised":** day 1 to day 7 after the gap day. A ticket opened on the list Saturday can have been raised before the list reached anyone, so day 0 is not a prediction; 21-P counted it (all 5 weeks) and 21-D counted it for 4 weeks. 21-D's end date (6 Sep) was a data cut, not a principle, and cost W36 five days. The 21-R definition fixes both, which is why the base is a clean 34 days (5 x 7 less the test-block day).


## 3. Part 2: every number the thesis quotes (validation W32-W36, whole fleet, tickets AND hours)

### 2.1 Naming: the right issue in the PC's top 3, and first

Base 1,346 tickets, 107,866 h; outside Slow: 713 tickets, 72,250 h. Random rows are expectations.

| method | top 3: tickets [95%] | % | hours | first: tickets [95%] | % | hours | outside Slow, top 3 | outside Slow, first |
|---|---|---|---|---|---|---|---|---|
| direct | 1,143 [1,075, 1,219] | 84.9% | 86,772 | 773 [716, 834] | 57.4% | 49,545 | 516 (72.4%) / 51,812 h | 254 (35.6%) / 22,539 h |
| mixed | 1,131 [1,067, 1,208] | 84.0% | 84,332 | 754 [702, 815] | 56.0% | 47,752 | 505 (70.8%) / 49,431 h | 232 (32.5%) / 19,827 h |
| rule b: the PC's last 3 issues | 981 | 72.9% | 48,604 | 708 | 52.6% | 38,399 | 353 (49.5%) / 13,626 h | 117 (16.4%) / 4,223 h |
| most common 3 issues (Slow, Driver reinstall, Wi-Fi) | 906 | 67.3% | 45,360 | 628 | 46.7% | 34,978 | 278 (39.0%) / 10,382 h | 0 (0.0%) / 0 h |
| random 3 issues | 539 | 40.1% | 43,347 | 185 | 13.7% | 14,837 | 271 (38.0%) / 27,416 h | 91 (12.7%) / 9,181 h |


Per issue (each ticket once, under its first issue; hit = any of its issues in the top 3 / first):

| issue | tickets | hours | direct top 3 | hours | direct first | hours | mixed top 3 / first | rule b top 3 / first | common-3 top 3 / first | random top 3 / first |
|---|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 633 | 35,616 | 627 (99.1%) | 34,960 | 519 (82.0%) | 27,006 | 98.9% / 82.5% | 99.2% / 93.4% | 99.2% / 99.2% | 42.4% / 14.8% |
| Freezing / hanging | 99 | 28,951 | 78 (78.8%) | 26,690 | 42 (42.4%) | 13,469 | 80.8% / 38.4% | 5.1% / 5.1% | 0.0% / 0.0% | 38.0% / 12.8% |
| Crash / blue screen / restart | 75 | 16,066 | 47 (62.7%) | 10,791 | 3 (4.0%) | 2,323 | 52.0% / 1.3% | 5.3% / 4.0% | 0.0% / 0.0% | 38.2% / 12.8% |
| Boot / power | 76 | 6,407 | 33 (43.4%) | 2,796 | 2 (2.6%) | 145 | 59.2% / 1.3% | 3.9% / 3.9% | 0.0% / 0.0% | 37.9% / 12.7% |
| Disk space / storage | 163 | 9,638 | 132 (81.0%) | 6,094 | 121 (74.2%) | 4,773 | 79.1% / 65.0% | 39.9% / 38.7% | 0.0% / 0.0% | 37.7% / 12.6% |
| Driver reinstall | 225 | 5,580 | 205 (91.1%) | 4,685 | 86 (38.2%) | 1,828 | 90.7% / 37.8% | 99.6% / 16.4% | 100.0% / 0.0% | 38.3% / 12.9% |
| Wi-Fi | 54 | 4,802 | 8 (14.8%) | 535 | 0 (0.0%) | 0 | 13.0% / 1.9% | 94.4% / 9.3% | 98.1% / 0.0% | 37.5% / 12.5% |
| Battery / charger | 21 | 807 | 13 (61.9%) | 220 | 0 (0.0%) | 0 | 4.8% / 0.0% | 4.8% / 4.8% | 0.0% / 0.0% | 37.5% / 12.5% |


### 2.2 Lists at 0.1%, 0.25%, 1% and 5% of the PCs (direct, then mixed)

Alerts a week = share x the mean of the five Saturdays' scored PCs. Times better = predicted tickets / predicted tickets of a random list (random PCs, 3 random issues). Warning share = of the predicted tickets, the share opened 3 to 6 days after the list Saturday.

**direct**

| list | alerts a week | tickets predicted [95%] | % of base | hours predicted [95%] | % of hours | times random | median days of warning | flagged 3-6 days ahead |
|---|---|---|---|---|---|---|---|---|
| 0.1% | 289 | 71 [52, 94] | 5.3% | 566 [228, 1,048] | 0.5% | 132x | 3 | 59% |
| 0.25% | 723 | 145 [117, 176] | 10.8% | 1,370 [842, 2,063] | 1.3% | 108x | 3 | 63% |
| 1% | 2,892 | 341 [300, 387] | 25.3% | 6,039 [4,110, 8,606] | 5.6% | 63x | 3 | 67% |
| 5% | 14,461 | 561 [512, 620] | 41.7% | 19,404 [14,449, 25,331] | 18.0% | 21x | 4 | 72% |



**mixed**

| list | alerts a week | tickets predicted [95%] | % of base | hours predicted [95%] | % of hours | times random | median days of warning | flagged 3-6 days ahead |
|---|---|---|---|---|---|---|---|---|
| 0.1% | 289 | 65 [47, 87] | 4.8% | 1,102 [576, 1,776] | 1.0% | 121x | 4 | 69% |
| 0.25% | 723 | 152 [122, 183] | 11.3% | 2,166 [1,229, 3,508] | 2.0% | 113x | 3 | 65% |
| 1% | 2,892 | 270 [234, 310] | 20.1% | 7,951 [5,376, 10,922] | 7.4% | 50x | 3 | 67% |
| 5% | 14,461 | 523 [474, 577] | 38.9% | 16,298 [11,957, 21,480] | 15.1% | 19x | 4 | 70% |



**random list (expected)**

| list | tickets predicted | % of base | hours predicted | % of hours |
|---|---|---|---|---|
| 0.1% | 0.5 | 0.0% | 43 | 0.0% |
| 0.25% | 1.3 | 0.1% | 108 | 0.1% |
| 1% | 5.4 | 0.4% | 433 | 0.4% |
| 5% | 27.0 | 2.0% | 2,167 | 2.0% |


Per issue at the 1% list (each ticket once, under its first issue):

| issue | base tickets | base hours | direct predicted | hours | mixed predicted | hours |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 633 | 35,616 | 178 (28.1%) | 3,308 | 143 (22.6%) | 4,490 |
| Freezing / hanging | 99 | 28,951 | 0 (0.0%) | 0 | 1 (1.0%) | 2 |
| Crash / blue screen / restart | 75 | 16,066 | 0 (0.0%) | 0 | 3 (4.0%) | 362 |
| Boot / power | 76 | 6,407 | 5 (6.6%) | 147 | 2 (2.6%) | 145 |
| Disk space / storage | 163 | 9,638 | 76 (46.6%) | 2,550 | 68 (41.7%) | 2,452 |
| Driver reinstall | 225 | 5,580 | 82 (36.4%) | 34 | 51 (22.7%) | 222 |
| Wi-Fi | 54 | 4,802 | 0 (0.0%) | 0 | 2 (3.7%) | 277 |
| Battery / charger | 21 | 807 | 0 (0.0%) | 0 | 0 (0.0%) | 0 |
| all | 1,346 | 107,866 | 341 (25.3%) | 6,039 | 270 (20.1%) | 7,951 |


### 2.3 Simple-rule lists at the same sizes

A rule list names a PC, not an issue. Two readings: **on the list** = the ticket's PC is on the list (any issue); **predicted** = on the list and the model's top 3 holds the ticket's issue (the rule chooses the PCs, the model names the issues; for the random list: share x the model's naming hits). The direct model row is the same list as in 2.2. Ties among equal values are broken at random (seed 0); a PC with no disk reading in the 7 days before ranks last.

| list size | list | tickets on the list | % of base | hours on the list | predicted (model top 3) | hours predicted |
|---|---|---|---|---|---|---|
| 0.1% | most tickets in the last 90 days | 38.0 | 2.8% | 1,614 | 29.0 | 957 |
| 0.1% | lowest free disk share | 3.0 | 0.2% | 656 | 3.0 | 656 |
| 0.1% | direct model | 73.0 | 5.4% | 569 | 71.0 | 566 |
| 0.1% | random | 1.3 | 0.1% | 108 | 1.6 | 110 |
| 0.25% | most tickets in the last 90 days | 79.0 | 5.9% | 2,389 | 64.0 | 1,232 |
| 0.25% | lowest free disk share | 7.0 | 0.5% | 934 | 7.0 | 934 |
| 0.25% | direct model | 151.0 | 11.2% | 1,375 | 145.0 | 1,370 |
| 0.25% | random | 3.4 | 0.2% | 270 | 4.0 | 275 |
| 1% | most tickets in the last 90 days | 191.0 | 14.2% | 6,987 | 159.0 | 4,303 |
| 1% | lowest free disk share | 26.0 | 1.9% | 1,781 | 26.0 | 1,781 |
| 1% | direct model | 360.0 | 26.7% | 7,719 | 341.0 | 6,039 |
| 1% | random | 13.5 | 1.0% | 1,079 | 15.8 | 1,100 |
| 5% | most tickets in the last 90 days | 460.0 | 34.2% | 23,520 | 395.0 | 18,465 |
| 5% | lowest free disk share | 103.0 | 7.7% | 6,165 | 95.0 | 5,410 |
| 5% | direct model | 618.0 | 45.9% | 24,751 | 561.0 | 19,404 |
| 5% | random | 67.3 | 5.0% | 5,393 | 79.1 | 5,498 |


### 2.4 Direct against mixed, and against the rule lists: paired differences

Difference = direct minus the other, summed over the base; 95% interval from 1,000 paired resamples of PCs; * = the interval excludes zero.

| measure | direct tickets | mixed | difference [95%] | direct hours | mixed | difference [95%] |
|---|---|---|---|---|---|---|
| right issue in top 3 | 1,143 | 1,131 | +12 [-10, +36] | 86,772 | 84,332 | +2,439 [-1,743, +6,345] |
| right issue first | 773 | 754 | +19 [-11, +50] | 49,545 | 47,752 | +1,793 [-3,592, +7,747] |
| predicted, 0.1% list | 71 | 65 | +6 [-10, +22] | 566 | 1,102 | -536 [-1,005, -145]* |
| predicted, 0.25% list | 145 | 152 | -7 [-25, +10] | 1,370 | 2,166 | -796 [-1,980, -84]* |
| predicted, 1% list | 341 | 270 | +71 [+44, +99]* | 6,039 | 7,951 | -1,912 [-4,062, +116] |
| predicted, 5% list | 561 | 523 | +38 [+7, +69]* | 19,404 | 16,298 | +3,106 [-1,211, +7,515] |


Direct list against the rule lists (the rule picks the PCs, the model names the issues):

| list | rule | direct tickets | rule tickets | difference [95%] | direct hours | rule hours | difference [95%] |
|---|---|---|---|---|---|---|---|
| 0.1% | most tickets in the last 90 days | 71 | 29 | +42 [+21, +66]* | 566 | 957 | -391 [-1,231, +275] |
| 0.1% | lowest free disk share | 71 | 3 | +68 [+49, +92]* | 566 | 656 | -90 [-1,147, +700] |
| 0.25% | most tickets in the last 90 days | 145 | 64 | +81 [+54, +110]* | 1,370 | 1,232 | +138 [-828, +1,045] |
| 0.25% | lowest free disk share | 145 | 7 | +138 [+110, +168]* | 1,370 | 934 | +436 [-715, +1,390] |
| 1% | most tickets in the last 90 days | 341 | 159 | +182 [+145, +224]* | 6,039 | 4,303 | +1,736 [-470, +4,319] |
| 1% | lowest free disk share | 341 | 26 | +315 [+271, +360]* | 6,039 | 1,781 | +4,257 [+2,118, +7,020]* |
| 5% | most tickets in the last 90 days | 561 | 395 | +166 [+126, +210]* | 19,404 | 18,465 | +939 [-5,888, +7,538] |
| 5% | lowest free disk share | 561 | 95 | +466 [+418, +519]* | 19,404 | 5,410 | +13,994 [+8,861, +19,676]* |


### 2.5 End to end: right issue and right fix, right issue and right team (both in the top 3)

**Source of the fix and team lists: method B3 (the PC's own last fix / team for the issue, else the hardware model's most common), rebuilt for every (PC, issue, Saturday) from the saved ticket tables with the knowledge-graph rules of kg_v2 (only tickets resolved before the Saturday).** The saved learned-ranker scores (`results/compare_v1/kg/scores`) exist per validation ticket-and-issue query on the old window, **not per alert**, so they cannot be applied to this window without mixing definitions; B3 is the best simple method in `COMPARE_V1.md` (ranker minus B3: +20 [+3, +38] fix types, +23 [+7, +40] teams, given the true issue). For a predicted ticket the issue used is the PC's highest-ranked issue among the ticket's issues inside the top 3. Tickets without a recorded fix type (or team) cannot be checked: shown separately.

| list | label | predicted (2.2) | of them with a recorded label | right issue AND right label in top 3 [95%] | % of base | % of predicted with a label | hours |
|---|---|---|---|---|---|---|---|
| 0.1% | fix | 71 | 63 | 53 [37, 71] | 3.9% | 84.1% | 421 |
| 0.1% | team | 71 | 65 | 65 [47, 88] | 4.8% | 100.0% | 553 |
| 0.25% | fix | 145 | 120 | 94 [73, 116] | 7.0% | 78.3% | 1,172 |
| 0.25% | team | 145 | 123 | 122 [96, 150] | 9.1% | 99.2% | 1,314 |
| 1% | fix | 341 | 273 | 192 [163, 226] | 14.3% | 70.3% | 1,944 |
| 1% | team | 341 | 285 | 276 [236, 319] | 20.5% | 96.8% | 4,860 |
| 5% | fix | 561 | 432 | 279 [245, 319] | 20.7% | 64.6% | 3,371 |
| 5% | team | 561 | 469 | 408 [363, 459] | 30.3% | 87.0% | 13,052 |


The same with the other two simple methods (B1 = the issue's most common label; B2 = the hardware model's most common):

| list | label | B1 tickets | hours | B2 tickets | hours | B3 tickets | hours |
|---|---|---|---|---|---|---|---|
| 1% | fix | 128 (9.5%) | 1,833 | 190 (14.1%) | 1,938 | 192 (14.3%) | 1,944 |
| 1% | team | 194 (14.4%) | 3,580 | 269 (20.0%) | 4,855 | 276 (20.5%) | 4,860 |
| 5% | fix | 209 (15.5%) | 3,497 | 275 (20.4%) | 3,363 | 279 (20.7%) | 3,371 |
| 5% | team | 264 (19.6%) | 8,238 | 393 (29.2%) | 12,702 | 408 (30.3%) | 13,052 |


Given the issue is in the top 3 (all such scorable tickets with a recorded label; label in the top 3, and first):

| method | label | tickets | label in top 3 | label first |
|---|---|---|---|---|
| B1 | fix | 820 | 375 (45.7%) | 165 (20.1%) |
| B1 | team | 954 | 443 (46.4%) | 178 (18.7%) |
| B2 | fix | 820 | 464 (56.6%) | 326 (39.8%) |
| B2 | team | 954 | 709 (74.3%) | 519 (54.4%) |
| B3 | fix | 820 | 471 (57.4%) | 321 (39.1%) |
| B3 | team | 954 | 726 (76.1%) | 551 (57.8%) |


### 2.6 Per year at 52 weeks (direct)

Validation covers 34 days = 4.86 weeks; per year = validation total / 4.86 x 52.

| list | tickets (validation) | hours (validation) | tickets a year | hours a year |
|---|---|---|---|---|
| 0.25% | 145 | 1,370 | 1,552 | 14,668 |
| 1% | 341 | 6,039 | 3,651 | 64,649 |
| 5% | 561 | 19,404 | 6,006 | 207,739 |


### 2.7 Figure data rewritten under this definition (`reports/figures_data/val/`)

`gain_curve.csv` (direct, mixed, random; 0.1% steps to 10%, then 1% steps), `warning_days.csv` (days 1-7, 1% and 5%), `missed_tickets.csv` (all tickets -> scorable -> on the list -> predicted -> first choice, tickets and hours, 1% and 5%), `baselines.csv` (the rule lists of 2.3). `case_studies.md` was not changed (its three tickets stay valid cases). The 21-P versions of the four CSVs are kept in `reports/figures_data/val/superseded_21P/`. Heads:

`gain_curve.csv` (570 rows)

```
method,pct_pcs_alerted,pcs_alerted,tickets_predicted,pct_tickets_predicted,hours_predicted,pct_hours_predicted
direct,0.1,1447,71.0,5.275,565.926,0.525
direct,0.2,2892,118.0,8.767,1353.35,1.255
direct,0.3,4338,159.0,11.813,1383.068,1.282
```

`warning_days.csv` (28 rows)

```
method,pct_pcs_alerted,days_of_warning,tickets_predicted,hours_predicted
direct,1.0,1,24,149.331
direct,1.0,2,67,838.681
direct,1.0,3,87,561.617
```

`missed_tickets.csv` (24 rows)

```
method,pct_pcs_alerted,stage,tickets,pct_of_all_tickets,hours,pct_of_all_hours
direct,1.0,1 all tickets of the 8 issues (day 1-7 after the Saturday),1784,100.0,131058.612,100.0
direct,1.0,2 scorable: the PC was scored that Saturday (the base),1346,75.448,107866.31,82.304
direct,1.0,3 the PC is on the list,360,20.179,7719.49,5.89
```

`baselines.csv` (16 rows)

```
method,pct_pcs_alerted,pcs_alerted,tickets_on_list,hours_on_list,pct_tickets_on_list,pct_hours_on_list,tickets_right_issue,hours_right_issue
most tickets in the last 90 days,0.1,1447,38.0,1614.031,2.823,1.496,29.0,957.248
lowest free disk share,0.1,1447,3.0,655.91,0.223,0.608,3.0,655.91
direct model,0.1,1447,73.0,569.105,5.423,0.528,71.0,565.926
```

Funnel (direct):

| list | step | tickets | % of all | hours | % of all hours |
|---|---|---|---|---|---|
| 1% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1,784 | 100.0% | 131,059 | 100.0% |
| 1% | 2 scorable: the PC was scored that Saturday (the base) | 1,346 | 75.4% | 107,866 | 82.3% |
| 1% | 3 the PC is on the list | 360 | 20.2% | 7,719 | 5.9% |
| 1% | 4 predicted: on the list and the issue is in the PC's top 3 | 341 | 19.1% | 6,039 | 4.6% |
| 1% | 5 of those, the issue is the first choice | 259 | 14.5% | 4,871 | 3.7% |
| 1% | (reference) scorable and the issue is in the top 3, any list | 1,143 | 64.1% | 86,772 | 66.2% |
| 5% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1,784 | 100.0% | 131,059 | 100.0% |
| 5% | 2 scorable: the PC was scored that Saturday (the base) | 1,346 | 75.4% | 107,866 | 82.3% |
| 5% | 3 the PC is on the list | 618 | 34.6% | 24,751 | 18.9% |
| 5% | 4 predicted: on the list and the issue is in the PC's top 3 | 561 | 31.4% | 19,404 | 14.8% |
| 5% | 5 of those, the issue is the first choice | 405 | 22.7% | 13,086 | 10.0% |
| 5% | (reference) scorable and the issue is in the top 3, any list | 1,143 | 64.1% | 86,772 | 66.2% |


Days of warning (direct, tickets predicted by day after the list Saturday):

| list | day 1 | day 2 | day 3 | day 4 | day 5 | day 6 | day 7 |
|---|---|---|---|---|---|---|---|
| 1% | 24 | 67 | 87 | 59 | 40 | 43 | 21 |
| 5% | 28 | 102 | 138 | 105 | 82 | 81 | 25 |


### 2.8 Calibration: top decile, per issue

Rows = PC-Saturdays where the issue is not already open; label = the PC had a ticket of that issue in the 7-day window; top decile = the 10% of rows with the highest calibrated chance of that issue.

direct

| issue | PC-weeks | with a ticket | top decile: mean chance | observed rate | chance / observed | tickets in the top decile (share of the issue's) | all rows: mean chance / observed |
|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 1,445,734 | 606 | 0.375% | 0.293% | 1.3x | 423 (70%) | 0.062% / 0.042% |
| Freezing / hanging | 1,445,927 | 146 | 0.046% | 0.023% | 2.0x | 33 (23%) | 0.012% / 0.010% |
| Crash / blue screen / restart | 1,445,864 | 104 | 0.058% | 0.035% | 1.6x | 51 (49%) | 0.011% / 0.007% |
| Boot / power | 1,445,997 | 91 | 0.046% | 0.031% | 1.5x | 45 (49%) | 0.011% / 0.006% |
| Disk space / storage | 1,446,024 | 166 | 0.123% | 0.085% | 1.4x | 123 (74%) | 0.016% / 0.011% |
| Driver reinstall | 1,445,970 | 215 | 0.631% | 0.117% | 5.4x | 169 (79%) | 0.069% / 0.015% |
| Wi-Fi | 1,446,018 | 63 | 0.022% | 0.019% | 1.2x | 27 (43%) | 0.006% / 0.004% |
| Battery / charger | 1,446,082 | 24 | 0.021% | 0.014% | 1.5x | 20 (83%) | 0.002% / 0.002% |


mixed

| issue | top decile: mean chance | observed rate | chance / observed | tickets in the top decile |
|---|---|---|---|---|
| Slow / unresponsive | 0.304% | 0.232% | 1.3x | 335 (55%) |
| Freezing / hanging | 0.029% | 0.022% | 1.3x | 32 (22%) |
| Crash / blue screen / restart | 0.040% | 0.031% | 1.3x | 45 (43%) |
| Boot / power | 0.044% | 0.031% | 1.4x | 45 (49%) |
| Disk space / storage | 0.165% | 0.080% | 2.1x | 116 (70%) |
| Driver reinstall | 0.285% | 0.113% | 2.5x | 163 (76%) |
| Wi-Fi | 0.023% | 0.017% | 1.3x | 25 (40%) |
| Battery / charger | 0.016% | 0.010% | 1.5x | 15 (62%) |


**The 100% Driver reinstall chance, in one line:** the isotonic fit of the last four training weeks ends in a top block that starts at a raw score of 0.927 and is set to 1.0 (its calibration rows were all positive); 613 validation rows land in that block and 17 of them had a Driver reinstall ticket (2.8%), so the top block is an overconfident step, not a certainty (the number of calibration rows inside the block is not stored in the isotonic file). The same top step exists for Slow (raw above 0.979) and Disk (raw above 0.991) but no validation row reaches it.


## 4. Part 3: the dashboard in the agreed design

`src/dashboard/build.py` was rewritten to follow `docs/dashboard_design/` page for page: **Main** (this week's alerts), **PC** (one PC; `PC_<rank>.html` for the top 40 PCs of the week, `PC.html` = PC 1), **Fleet** (fleet health), **Results** (how well it works). Layout, colours, fonts sizes and wording are the design's (its inline styles are copied); the numbers are real: Main and PC from the week's list (`results/dashboard/lists.parquet`, W36), Results from the tables above (`reports/reconcile_v1/`), Fleet from `DATA_DESCRIPTION_V1.md` and the ticket counts of the training and validation weeks (W22-W36; the test weeks are not used). Masking is on by default: a PC is "PC " + its list position, hardware models are "Model A, B, ...", no PC key, name, serial or user is written (scan: 0 keys), no operating-system name is written (a team whose name has one is shown as "Desktop platform team"; the scan found 0). No server, no network (the design loads its font from a font server; the page uses Inter if installed, else the system font), no new dependency.

Differences from the design, all forced by the data: (1) the "Alert" status column (Fixed early / Read / Sent) needs a live system, so the column is "What happened" (Ticket followed / Other issue / No ticket) from the validation window; (2) likely fixes are shown by their fix-type code (the plain-words names of the design, e.g. "Disk cleanup", do not exist in the data; the cluster keywords come from close notes and are not copied); (3) the Results page replaces the design's placeholder numbers (1,158 / 210 of 1,127 / 54% ...) with the numbers of this file, and its fix and team stages are B1, B3 and the triage model (the learned ranker is not saved per alert); (4) the Fleet page lists tickets by issue for W22-W36 instead of the whole study period, so that no test week is used; (5) the 5% list is paged in the browser (25 rows a page, filter by issue, CSV download `alerts_W36.csv`, masked); (6) W36 outcomes use day 1-6 only (day 7 is 12 Sep, a test-block day).

Rows of the list show a real feature of the scores: the first 81 PCs of W36 are tied at a calibrated chance of 100% (the Driver reinstall top step, section 2.8); their order is the PC order. A note says so under the table.

**Screenshots** (1440 px wide, masked): `reports/dashboard/W36/shots/{Main,PC,Fleet,Results}.png`. Playwright is **not installed** (no Python or Node package); the screenshots were taken with the headless Chrome for Testing binary that sits in the Playwright browser cache (`~/Library/Caches/ms-playwright/chromium-1234`), `--headless=new --window-size=1440,H --screenshot`; no install was made. Main shows the first page of the list.

**Open it:** `open reports/dashboard/W36/Main.html` (any browser, no server). **Rebuild:** `PYTHONPATH=src nice -n 19 .venv/bin/python -m dashboard.build --week W36` (about 1 minute; reads the daily tables lightly for the 40 PC trend charts; `--cache` points it at other weeks, step 23-D: the test weeks). The 21-P pages of that folder (`index`, `list`, `evidence`, `cases`, `assets/`) were removed: the old list page named an operating system in a team name.


## 5. Open points

- The top of every list is a block of Driver reinstall PCs tied at 100% (81 in W36, 613 over the five weeks; 17 of them had a Driver ticket, 2.8%). Isotonic calibration on the last four weeks ends in a block set to 1.0; a cap or a smoother last step would fix the ranking inside the tie. Not changed here (read-only on saved scores).
- Chances are too high at the top on validation (section 2.8): the calibrated chance of the top decile is 1.2 to 5.4 times the observed rate (Driver reinstall the worst, 5.4x; mixed: 1.3 to 2.5x).
- The fix lists are B3; the learned ranker would need per-alert scores on the new window (a read-only re-run of the saved ranker is not possible without re-scoring).
- "Times random" uses random PCs naming 3 random issues, which is a very weak baseline (63x at 1%); the rule lists in 2.3 are the fair comparison.
