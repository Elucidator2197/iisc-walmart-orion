# FINAL_V1: step 22-W, final score on test (part 1: direct model, lists, ROC, figure data)

> **STATUS 5 Nov, found while building Block 2: the TEST numbers of part 1 are not valid and must not be used.** The frozen feature code caps what it reads at 6 Sep 2026 (`LAST_READ_DAY` in `frame_v3b/settings.py`, applied in `direct_daily/features.load_arrays`; the driver-presence table is cut at W36 in `frame_v3b/static.presence`). The code was written for the validation weeks, and no test Saturday was checked against it before scoring. On the test Saturdays the readings after 6 Sep were therefore not read (12 Sep misses 5 days of its 43-day window, 10 Oct misses 34) and the driver-presence inputs are missing for every PC from 19 Sep (apps presence is present). The mean chance for the Driver issue falls from 0.0009 to 0.0001 at 19 Sep. The validation numbers (W32-W36) are unaffected (reproduced exactly). Nothing was changed or re-scored after this was found; the decision is the owner's.

> **SUPERSEDED 5 Nov: every TEST table in this file (part 1) comes from the run with the 6 Sep read caps and is kept only as a record of that run. The corrected test tables (caps lifted, validation re-score identical, test scored once) are in `FINAL_V1_V2.md`; audit and completeness in `FINAL_V1_READ_CAPS.md`. The validation tables here are unchanged and equal the corrected ones.**
>
> **DECLARATION 5 Nov, written before the re-score and before any corrected test number exists (owner decision).**
> 1. The read caps are lifted (audit and completeness in `FINAL_V1_READ_CAPS.md`). The tables below this note are the SUPERSEDED, invalid run (kept, scores in `results/final_v1/scores/test`); the corrected run goes into new files (`results/final_v1/scores/validation_v2`, `.../test_v2`, `reports/final_v1/v2/`, `FINAL_V1_V2.md`).
> 2. **Primary test = the Saturdays 12, 19 and 26 Sep (W37-W39), with the same metrics as validation.** Headline numbers use only these three.
> 3. **3 Oct and 10 Oct are reported separately, by issue, as a stale-data check, and excluded from every headline number.** Reason: the hygiene and battery tables in the store end on 27 Sep (W39), so those two windows are short (10 Oct: no hygiene or battery value in the last 7 days).
> 4. Nothing else changes: same boosters, isotonic maps, settings, list rule. The validation Saturdays are re-scored first with the lifted caps and must equal the saved scores (maximum difference 0); if not, stop. Test is scored once. Battery and hygiene tables of W40-W41 are not pulled. Family links in the graph for the test Saturdays: left out (no family scores after 6 Sep; ablation on validation 0.0).

Written 5 Nov 2026. Off VPN, no new pulls, no git, no tests, no gate, no `make audit`. Company data only: no PC name, serial, user name, ticket number or ticket text; PCs are written "PCs". Contest `final_v1`; frozen setup `configs/final_setup.yaml` (written before any test row was read). Live weeks W42-W43 were not scored.

**What was scored.** The saved direct A4 boosters and the last-4-weeks isotonic functions (`results/direct_daily_v1/models/weekly_A4/`), no refit. The same code path scored the five validation Saturdays first: all 1,446,092 PC-Saturday scores equal the saved ones (largest difference 0.0, `reports/final_v1/part0_direct_reproduction.json`). Then the five test Saturdays (12, 19, 26 Sep, 3, 10 Oct: 289,583 / 290,291 / 290,694 / 291,952 / 293,197 PCs) were scored once. The list rule decided on validation in Part 0(c): one fleet list ranked by each PC's highest calibrated chance.

**Definition (RECONCILE_V1, reproduced exactly in Part 0(b)).** Base = scorable tickets of the 8 issues (the PC was scored on that Saturday) opened day 1 to day 7 after a Saturday; predicted = the PC is on that Saturday's list AND one of the ticket's issues is in the PC's top 3 (issues already open are never offered). Hours = resolved minus opened, no cap; a ticket with no resolved time counts as a ticket with no hours (their count is given). Intervals: 95%, 1,000 PC resamples, paired for differences. Validation keeps the RECONCILE cut (tickets opened before 12 Sep, so W36 has days 1-6); test has full days 1-7 for all five Saturdays (tickets opened up to 17 Oct; the ticket table was pulled up to 28 Oct, so recent tickets may still be open).

**The scorer and ticket set of every number:** direct A4 weekly scores (isotonic last 4 training weeks), first-round PCs, tickets of the 8 issues opened day 1-7 after each Saturday. Comparable only within this file.

## Headline: validation against test

| period | base tickets | right issue in top 3 | right issue first | predicted 0.25% list | predicted 1% list | predicted 5% list |
|---|---|---|---|---|---|---|
| Validation W32-W36 (reference) | 1,346 | 1,143 (84.9%) | 773 (57.4%) | 145 (10.8%) | 341 (25.3%) | 561 (41.7%) |
| Test W37-W41 | 1,289 | 1,053 (81.7%) | 730 (56.6%) | 78 (6.1%) | 185 (14.4%) | 373 (28.9%) |
| Test W38-W41 alone | 1,035 | 837 (80.9%) | 570 (55.1%) | 58 (5.6%) | 139 (13.4%) | 282 (27.2%) |

## Item 1: naming, the right issue in the PC's top 3 and first (direct and the best simple rule: the PC's last 3 issues)

### Validation W32-W36 (reference)

| method | scope | tickets | hours | no resolved time | top 3: tickets [95%] | top 3 % | top 3 hours | first: tickets [95%] | first % | first hours |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1,346 | 107,866 | 38 | 1,143 [1,075, 1,219] | 84.9 | 86,772 | 773 [716, 834] | 57.4 | 49,545 |
| direct | outside Slow | 713 | 72,250 | 28 | 516 [471, 564] | 72.4 | 51,812 | 254 [222, 290] | 35.6 | 22,539 |
| best simple rule: the PC's last 3 issues | all | 1,346 | 107,866 | 38 | 981 [917, 1,048] | 72.9 | 48,604 | 708 [652, 765] | 52.6 | 38,399 |
| best simple rule: the PC's last 3 issues | outside Slow | 713 | 72,250 | 28 | 353 [314, 395] | 49.5 | 13,626 | 117 [95, 144] | 16.4 | 4,223 |

Per issue (each ticket once, under its first issue in training order):

| issue | tickets | hours | direct top 3 | hours of correct | direct first | hours of correct (first) | rule top 3 | rule hours | rule first |
|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 633 | 35,616 | 627 | 34,960 | 519 | 27,006 | 628 | 34,978 | 591 |
| Freezing / hanging | 99 | 28,951 | 78 | 26,690 | 42 | 13,469 | 5 | 102 | 5 |
| Crash / blue screen / restart | 75 | 16,066 | 47 | 10,791 | 3 | 2,323 | 4 | 581 | 3 |
| Boot / power | 76 | 6,407 | 33 | 2,796 | 2 | 145 | 3 | 0 | 3 |
| Disk space / storage | 163 | 9,638 | 132 | 6,094 | 121 | 4,773 | 65 | 2,636 | 63 |
| Driver reinstall | 225 | 5,580 | 205 | 4,685 | 86 | 1,828 | 224 | 5,580 | 37 |
| Wi-Fi | 54 | 4,802 | 8 | 535 | 0 | 0 | 51 | 4,726 | 5 |
| Battery / charger | 21 | 807 | 13 | 220 | 0 | 0 | 1 | 1 | 1 |

### Test W37-W41

| method | scope | tickets | hours | no resolved time | top 3: tickets [95%] | top 3 % | top 3 hours | first: tickets [95%] | first % | first hours |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1,289 | 67,268 | 58 | 1,053 [986, 1,120] | 81.7 | 49,828 | 730 [673, 788] | 56.6 | 32,879 |
| direct | outside Slow | 563 | 33,125 | 18 | 336 [299, 375] | 59.7 | 16,561 | 144 [120, 171] | 25.6 | 5,141 |
| best simple rule: the PC's last 3 issues | all | 1,289 | 67,268 | 58 | 974 [910, 1,043] | 75.6 | 44,748 | 763 [708, 824] | 59.2 | 36,612 |
| best simple rule: the PC's last 3 issues | outside Slow | 563 | 33,125 | 18 | 253 [219, 291] | 44.9 | 11,203 | 88 [68, 112] | 15.6 | 3,988 |

Per issue (each ticket once, under its first issue in training order):

| issue | tickets | hours | direct top 3 | hours of correct | direct first | hours of correct (first) | rule top 3 | rule hours | rule first |
|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 726 | 34,144 | 717 | 33,267 | 586 | 27,738 | 721 | 33,546 | 675 |
| Freezing / hanging | 76 | 4,523 | 54 | 3,476 | 21 | 1,050 | 2 | 193 | 1 |
| Crash / blue screen / restart | 47 | 6,467 | 16 | 877 | 2 | 26 | 2 | 217 | 2 |
| Boot / power | 67 | 3,928 | 27 | 1,598 | 2 | 23 | 4 | 217 | 2 |
| Disk space / storage | 181 | 9,873 | 133 | 5,799 | 100 | 3,292 | 73 | 2,602 | 72 |
| Driver reinstall | 133 | 5,000 | 92 | 2,730 | 17 | 212 | 131 | 4,844 | 8 |
| Wi-Fi | 40 | 3,295 | 14 | 2,082 | 2 | 539 | 39 | 3,128 | 1 |
| Battery / charger | 19 | 37 | 0 | 0 | 0 | 0 | 2 | 1 | 2 |

### Test W38-W41 alone

| method | scope | tickets | hours | no resolved time | top 3: tickets [95%] | top 3 % | top 3 hours | first: tickets [95%] | first % | first hours |
|---|---|---|---|---|---|---|---|---|---|---|
| direct | all | 1,035 | 50,475 | 55 | 837 [777, 900] | 80.9 | 35,917 | 570 [521, 620] | 55.1 | 23,097 |
| direct | outside Slow | 464 | 25,731 | 17 | 272 [241, 310] | 58.6 | 11,809 | 114 [94, 139] | 24.6 | 3,914 |
| best simple rule: the PC's last 3 issues | all | 1,035 | 50,475 | 55 | 769 [713, 829] | 74.3 | 31,308 | 607 [559, 658] | 58.6 | 25,671 |
| best simple rule: the PC's last 3 issues | outside Slow | 464 | 25,731 | 17 | 201 [175, 231] | 43.3 | 7,162 | 72 [55, 93] | 15.5 | 2,227 |

Per issue (each ticket once, under its first issue in training order):

| issue | tickets | hours | direct top 3 | hours of correct | direct first | hours of correct (first) | rule top 3 | rule hours | rule first |
|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 571 | 24,743 | 565 | 24,108 | 456 | 19,182 | 568 | 24,146 | 535 |
| Freezing / hanging | 64 | 3,806 | 46 | 2,876 | 17 | 774 | 1 | 100 | 0 |
| Crash / blue screen / restart | 42 | 6,195 | 13 | 800 | 2 | 26 | 2 | 217 | 2 |
| Boot / power | 53 | 3,271 | 24 | 1,598 | 2 | 23 | 4 | 217 | 2 |
| Disk space / storage | 152 | 7,312 | 110 | 4,334 | 81 | 2,829 | 60 | 1,840 | 59 |
| Driver reinstall | 109 | 3,615 | 70 | 1,381 | 11 | 87 | 107 | 3,458 | 7 |
| Wi-Fi | 26 | 1,496 | 9 | 819 | 1 | 175 | 25 | 1,328 | 0 |
| Battery / charger | 18 | 37 | 0 | 0 | 0 | 0 | 2 | 1 | 2 |

## Item 3: alerts, every PC scored each Saturday

Rule lists: "most tickets" = PCs ranked by the number of tickets of the 8 issues in the last 90 days, "lowest free disk" = highest used disk share in the 7 days before; each list names the issues by its own rule (the PC's last 3 issues; the disk list names Disk space / storage first, then the PC's last issues). Ties: random (seed 0). Random = random PCs naming 3 random issues (expected value). Precision = share of alerts (PC-Saturdays on the list) that were followed by a ticket whose issue was in the PC's top 3; the last column counts any ticket of the 8 issues.

### Validation W32-W36 (reference)

| list | method | alerts a week | tickets predicted [95%] | % of tickets | hours | median days of warning | precision | any-ticket share | direct minus this [95%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1% | frozen list (direct model) | 289 | 71 [52, 94] | 5.3 | 566 | 3 | 4.22% | 4.35% |  |
| 0.1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 289 | 59 [42, 79] | 4.4 | 1,244 | 3 | 3.73% | 4.01% | +12 [-8, +31] |
| 0.1% | rule list: lowest free disk share, own naming | 289 | 3 [0, 7] | 0.2 | 656 | 2 | 0.21% | 0.21% | +68 [+49, +92] |
| 0.1% | random list (expected value) | 289 | 0.5 | 0.0 | 43 |  | 0.04% |  |  |
| 0.25% | frozen list (direct model) | 723 | 145 [117, 176] | 10.8 | 1,370 | 3 | 3.57% | 3.73% |  |
| 0.25% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 723 | 96 [74, 120] | 7.1 | 1,873 | 4 | 2.49% | 2.65% | +49 [+25, +75] |
| 0.25% | rule list: lowest free disk share, own naming | 723 | 7 [2, 13] | 0.5 | 934 | 3 | 0.19% | 0.19% | +138 [+110, +168] |
| 0.25% | random list (expected value) | 723 | 1.3 | 0.1 | 108 |  | 0.04% |  |  |
| 1% | frozen list (direct model) | 2,892 | 341 [300, 387] | 25.3 | 6,039 | 3 | 2.12% | 2.25% |  |
| 1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2,892 | 210 [178, 244] | 15.6 | 6,533 | 3 | 1.33% | 1.47% | +131 [+95, +166] |
| 1% | rule list: lowest free disk share, own naming | 2,892 | 25 [16, 36] | 1.9 | 1,781 | 4 | 0.17% | 0.18% | +316 [+273, +361] |
| 1% | random list (expected value) | 2,892 | 5.4 | 0.4 | 433 |  | 0.04% |  |  |
| 5% | frozen list (direct model) | 14,461 | 561 [512, 620] | 41.7 | 19,404 | 4 | 0.72% | 0.80% |  |
| 5% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14,461 | 298 [262, 339] | 22.1 | 9,720 | 3 | 0.38% | 0.43% | +263 [+221, +303] |
| 5% | rule list: lowest free disk share, own naming | 14,461 | 95 [76, 118] | 7.1 | 5,302 | 4 | 0.12% | 0.14% | +466 [+417, +519] |
| 5% | random list (expected value) | 14,461 | 27.0 | 2.0 | 2,167 |  | 0.04% |  |  |

Per issue (frozen list, each ticket once under its first issue):

| issue | base tickets | base hours | 0.1%: predicted (hours) | 0.25%: predicted (hours) | 1%: predicted (hours) | 5%: predicted (hours) |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 633 | 35,616 | 30 (17) | 65 (39) | 178 (3,308) | 307 (11,052) |
| Freezing / hanging | 99 | 28,951 | 0 (0) | 0 (0) | 0 (0) | 2 (1,133) |
| Crash / blue screen / restart | 75 | 16,066 | 0 (0) | 0 (0) | 0 (0) | 7 (1,221) |
| Boot / power | 76 | 6,407 | 0 (0) | 0 (0) | 5 (147) | 12 (477) |
| Disk space / storage | 163 | 9,638 | 20 (540) | 48 (1,318) | 76 (2,550) | 103 (4,459) |
| Driver reinstall | 225 | 5,580 | 21 (8) | 32 (12) | 82 (34) | 126 (1,060) |
| Wi-Fi | 54 | 4,802 | 0 (0) | 0 (0) | 0 (0) | 1 (1) |
| Battery / charger | 21 | 807 | 0 (0) | 0 (0) | 0 (0) | 3 (0) |

Without the tower model's PCs and without repeat tickets (tickets removed from the base and the predicted; the list is not refilled):

| list | scope | base tickets | predicted [95%] | % of base | hours predicted |
|---|---|---|---|---|---|
| 1% | all scorable tickets | 1346 | 341 [300, 387] | 25.3 | 6,039 |
| 1% | without the tower model's PCs | 1175 | 184 [155, 218] | 15.7 | 5,976 |
| 1% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1290 | 299 [262, 341] | 23.2 | 4,699 |
| 1% | without both | 1135 | 158 [131, 188] | 13.9 | 4,642 |
| 5% | all scorable tickets | 1346 | 561 [512, 620] | 41.7 | 19,404 |
| 5% | without the tower model's PCs | 1175 | 393 [352, 441] | 33.4 | 19,337 |
| 5% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1290 | 516 [472, 568] | 40.0 | 18,044 |
| 5% | without both | 1135 | 364 [323, 407] | 32.1 | 17,983 |

### Test W37-W41

| list | method | alerts a week | tickets predicted [95%] | % of tickets | hours | median days of warning | precision | any-ticket share | direct minus this [95%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1% | frozen list (direct model) | 291 | 44 [32, 60] | 3.4 | 637 | 4 | 2.95% | 3.02% |  |
| 0.1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 291 | 53 [38, 70] | 4.1 | 1,731 | 4 | 3.37% | 3.57% | -9 [-26, +10] |
| 0.1% | rule list: lowest free disk share, own naming | 291 | 0 [0, 0] | 0.0 | 0 |  | 0.00% | 0.00% | +44 [+32, +60] |
| 0.1% | random list (expected value) | 291 | 0.5 | 0.0 | 28 |  | 0.04% |  |  |
| 0.25% | frozen list (direct model) | 728 | 78 [61, 99] | 6.1 | 1,074 | 4 | 2.09% | 2.12% |  |
| 0.25% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 728 | 83 [63, 106] | 6.4 | 2,717 | 4 | 2.17% | 2.34% | -5 [-27, +17] |
| 0.25% | rule list: lowest free disk share, own naming | 728 | 1 [0, 3] | 0.1 | 3 | 5 | 0.03% | 0.05% | +77 [+59, +98] |
| 0.25% | random list (expected value) | 728 | 1.3 | 0.1 | 71 |  | 0.04% |  |  |
| 1% | frozen list (direct model) | 2,911 | 185 [157, 215] | 14.4 | 5,018 | 4 | 1.22% | 1.31% |  |
| 1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2,911 | 194 [164, 226] | 15.1 | 7,089 | 4 | 1.28% | 1.43% | -9 [-38, +18] |
| 1% | rule list: lowest free disk share, own naming | 2,911 | 10 [4, 17] | 0.8 | 103 | 3.5 | 0.07% | 0.08% | +175 [+147, +207] |
| 1% | random list (expected value) | 2,911 | 5.3 | 0.4 | 283 |  | 0.04% |  |  |
| 5% | frozen list (direct model) | 14,557 | 373 [333, 416] | 28.9 | 10,363 | 4 | 0.49% | 0.55% |  |
| 5% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14,557 | 254 [221, 288] | 19.7 | 9,766 | 4 | 0.34% | 0.39% | +119 [+84, +153] |
| 5% | rule list: lowest free disk share, own naming | 14,557 | 55 [41, 72] | 4.3 | 1,738 | 4 | 0.07% | 0.09% | +318 [+280, +362] |
| 5% | random list (expected value) | 14,557 | 26.7 | 2.1 | 1,417 |  | 0.04% |  |  |

Per issue (frozen list, each ticket once under its first issue):

| issue | base tickets | base hours | 0.1%: predicted (hours) | 0.25%: predicted (hours) | 1%: predicted (hours) | 5%: predicted (hours) |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 726 | 34,144 | 19 (53) | 44 (340) | 119 (2,750) | 246 (6,138) |
| Freezing / hanging | 76 | 4,523 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Crash / blue screen / restart | 47 | 6,467 | 0 (0) | 0 (0) | 0 (0) | 5 (477) |
| Boot / power | 67 | 3,928 | 0 (0) | 0 (0) | 4 (220) | 12 (300) |
| Disk space / storage | 181 | 9,873 | 19 (580) | 24 (707) | 46 (2,015) | 67 (2,507) |
| Driver reinstall | 133 | 5,000 | 6 (4) | 10 (26) | 16 (32) | 43 (941) |
| Wi-Fi | 40 | 3,295 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Battery / charger | 19 | 37 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |

Without the tower model's PCs and without repeat tickets (tickets removed from the base and the predicted; the list is not refilled):

| list | scope | base tickets | predicted [95%] | % of base | hours predicted |
|---|---|---|---|---|---|
| 1% | all scorable tickets | 1289 | 185 [157, 215] | 14.4 | 5,018 |
| 1% | without the tower model's PCs | 1170 | 138 [113, 164] | 11.8 | 4,982 |
| 1% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1246 | 163 [136, 190] | 13.1 | 4,524 |
| 1% | without both | 1131 | 120 [98, 144] | 10.6 | 4,490 |
| 5% | all scorable tickets | 1289 | 373 [333, 416] | 28.9 | 10,363 |
| 5% | without the tower model's PCs | 1170 | 297 [258, 335] | 25.4 | 10,307 |
| 5% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1246 | 343 [305, 383] | 27.5 | 9,553 |
| 5% | without both | 1131 | 271 [235, 306] | 24.0 | 9,499 |

### Test W38-W41 alone

| list | method | alerts a week | tickets predicted [95%] | % of tickets | hours | median days of warning | precision | any-ticket share | direct minus this [95%] |
|---|---|---|---|---|---|---|---|---|---|
| 0.1% | frozen list (direct model) | 292 | 29 [19, 40] | 2.8 | 519 | 4 | 2.40% | 2.49% |  |
| 0.1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 292 | 41 [26, 58] | 4.0 | 997 | 4 | 3.26% | 3.60% | -12 [-29, +3] |
| 0.1% | rule list: lowest free disk share, own naming | 292 | 0 [0, 0] | 0.0 | 0 |  | 0.00% | 0.00% | +29 [+19, +40] |
| 0.1% | random list (expected value) | 292 | 0.4 | 0.0 | 22 |  | 0.04% |  |  |
| 0.25% | frozen list (direct model) | 729 | 58 [43, 75] | 5.6 | 953 | 4 | 1.92% | 1.95% |  |
| 0.25% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 729 | 72 [54, 93] | 7.0 | 1,722 | 4 | 2.33% | 2.50% | -14 [-32, +5] |
| 0.25% | rule list: lowest free disk share, own naming | 729 | 1 [0, 3] | 0.1 | 23 | 3 | 0.03% | 0.03% | +57 [+42, +74] |
| 0.25% | random list (expected value) | 729 | 1.1 | 0.1 | 54 |  | 0.04% |  |  |
| 1% | frozen list (direct model) | 2,915 | 139 [116, 165] | 13.4 | 3,190 | 4 | 1.14% | 1.23% |  |
| 1% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 2,915 | 158 [134, 187] | 15.3 | 4,297 | 4 | 1.29% | 1.42% | -19 [-43, +3] |
| 1% | rule list: lowest free disk share, own naming | 2,915 | 4 [1, 9] | 0.4 | 24 | 3 | 0.03% | 0.04% | +135 [+111, +161] |
| 1% | random list (expected value) | 2,915 | 4.3 | 0.4 | 215 |  | 0.04% |  |  |
| 5% | frozen list (direct model) | 14,577 | 282 [249, 320] | 27.2 | 6,392 | 4 | 0.46% | 0.51% |  |
| 5% | rule list: most tickets of the 8 issues in the last 90 days, own naming | 14,577 | 192 [164, 222] | 18.6 | 4,841 | 4 | 0.32% | 0.37% | +90 [+61, +121] |
| 5% | rule list: lowest free disk share, own naming | 14,577 | 36 [25, 49] | 3.5 | 997 | 4 | 0.06% | 0.08% | +246 [+212, +287] |
| 5% | random list (expected value) | 14,577 | 21.5 | 2.1 | 1,077 |  | 0.04% |  |  |

Per issue (frozen list, each ticket once under its first issue):

| issue | base tickets | base hours | 0.1%: predicted (hours) | 0.25%: predicted (hours) | 1%: predicted (hours) | 5%: predicted (hours) |
|---|---|---|---|---|---|---|
| Slow / unresponsive | 571 | 24,743 | 12 (49) | 32 (333) | 86 (1,678) | 186 (3,653) |
| Freezing / hanging | 64 | 3,806 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Crash / blue screen / restart | 42 | 6,195 | 0 (0) | 0 (0) | 0 (0) | 4 (454) |
| Boot / power | 53 | 3,271 | 0 (0) | 0 (0) | 4 (220) | 10 (300) |
| Disk space / storage | 152 | 7,312 | 12 (467) | 17 (594) | 34 (1,260) | 49 (1,563) |
| Driver reinstall | 109 | 3,615 | 5 (3) | 9 (26) | 15 (32) | 33 (422) |
| Wi-Fi | 26 | 1,496 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| Battery / charger | 18 | 37 | 0 (0) | 0 (0) | 0 (0) | 0 (0) |

Without the tower model's PCs and without repeat tickets (tickets removed from the base and the predicted; the list is not refilled):

| list | scope | base tickets | predicted [95%] | % of base | hours predicted |
|---|---|---|---|---|---|
| 1% | all scorable tickets | 1035 | 139 [116, 165] | 13.4 | 3,190 |
| 1% | without the tower model's PCs | 940 | 110 [89, 134] | 11.7 | 3,161 |
| 1% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1001 | 124 [103, 146] | 12.4 | 3,085 |
| 1% | without both | 907 | 96 [78, 116] | 10.6 | 3,057 |
| 5% | all scorable tickets | 1035 | 282 [249, 320] | 27.2 | 6,392 |
| 5% | without the tower model's PCs | 940 | 225 [196, 258] | 23.9 | 6,345 |
| 5% | without repeat tickets (same-issue ticket opened in the 14 days before the Saturday) | 1001 | 259 [228, 293] | 25.9 | 5,971 |
| 5% | without both | 907 | 203 [176, 235] | 22.4 | 5,924 |

## Item 5: ROC-AUC and average precision per issue

Rows = PC-Saturdays where the issue is not already open; label = the PC had a ticket with that issue day 1-7 after the Saturday; score = the calibrated chance.

| issue | Validation W32-W36 (reference): tickets | Validation W32-W36 (reference): ROC-AUC | Validation W32-W36 (reference): AP | Test W37-W41: tickets | Test W37-W41: ROC-AUC | Test W37-W41: AP | Test W38-W41 alone: tickets | Test W38-W41 alone: ROC-AUC | Test W38-W41 alone: AP |
|---|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 606 | 0.898 | 0.0094 | 707 | 0.761 | 0.0043 | 556 | 0.750 | 0.0044 |
| Freezing / hanging | 146 | 0.724 | 0.0003 | 180 | 0.638 | 0.0002 | 155 | 0.622 | 0.0002 |
| Crash / blue screen / restart | 104 | 0.831 | 0.0004 | 95 | 0.709 | 0.0002 | 80 | 0.698 | 0.0002 |
| Boot / power | 91 | 0.847 | 0.0003 | 78 | 0.672 | 0.0001 | 62 | 0.681 | 0.0002 |
| Disk space / storage | 166 | 0.906 | 0.0165 | 179 | 0.825 | 0.0073 | 150 | 0.819 | 0.0045 |
| Driver reinstall | 215 | 0.931 | 0.0081 | 139 | 0.815 | 0.0006 | 113 | 0.794 | 0.0006 |
| Wi-Fi | 63 | 0.839 | 0.0002 | 46 | 0.798 | 0.0001 | 30 | 0.764 | 0.0001 |
| Battery / charger | 24 | 0.929 | 0.0004 | 18 | 0.826 | 0.0001 | 16 | 0.812 | 0.0001 |

## Item 6: figure data (aggregates only)

`reports/figures_data/final_v1/<period>/` with `gain_curve.csv` (direct, the two rule lists, random; 0.1% steps to 10%, then 1% steps), `warning_days.csv` (days 1-7 at 1% and 5%), `calibration.csv` (10 equal-count bins by calibrated chance per issue and pooled) and `missed_tickets.csv` (all -> scorable -> on the list -> predicted -> first choice at 1% and 5%), for `validation`, `test` and `test_w38_w41`.

### Funnel, Validation W32-W36 (reference)

| list | stage | tickets | % of all | hours | no resolved time |
|---|---|---|---|---|---|
| 1% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1784 | 100.0 | 131,059 | 56 |
| 1% | 2 scorable: the PC was scored that Saturday (the base) | 1346 | 75.4 | 107,866 | 38 |
| 1% | 3 the PC is on the list | 360 | 20.2 | 7,719 | 2 |
| 1% | 4 predicted: on the list and the issue is in the PC's top 3 | 341 | 19.1 | 6,039 | 2 |
| 1% | 5 of those, the issue is the first choice | 259 | 14.5 | 4,871 | 1 |
| 5% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1784 | 100.0 | 131,059 | 56 |
| 5% | 2 scorable: the PC was scored that Saturday (the base) | 1346 | 75.4 | 107,866 | 38 |
| 5% | 3 the PC is on the list | 618 | 34.6 | 24,751 | 9 |
| 5% | 4 predicted: on the list and the issue is in the PC's top 3 | 561 | 31.4 | 19,404 | 7 |
| 5% | 5 of those, the issue is the first choice | 405 | 22.7 | 13,086 | 5 |

Days of warning (tickets predicted by day after the Saturday), Validation W32-W36 (reference):

| days of warning | 1% list | 5% list |
|---|---|---|
| 1 | 24 | 28 |
| 2 | 67 | 102 |
| 3 | 87 | 138 |
| 4 | 59 | 105 |
| 5 | 40 | 82 |
| 6 | 43 | 81 |
| 7 | 21 | 25 |

Calibration, pooled over issues (10 equal-count bins), Validation W32-W36 (reference):

| bin | rows | mean chance | observed rate | rows with a ticket |
|---|---|---|---|---|
| 1 | 1,156,762 | 0.0000% | 0.0001% | 1 |
| 2 | 1,156,762 | 0.0003% | 0.0001% | 1 |
| 3 | 1,156,762 | 0.0006% | 0.0008% | 9 |
| 4 | 1,156,762 | 0.0011% | 0.0009% | 10 |
| 5 | 1,156,762 | 0.0028% | 0.0016% | 19 |
| 6 | 1,156,762 | 0.0037% | 0.0037% | 43 |
| 7 | 1,156,761 | 0.0059% | 0.0061% | 70 |
| 8 | 1,156,761 | 0.0132% | 0.0090% | 104 |
| 9 | 1,156,761 | 0.0229% | 0.0146% | 169 |
| 10 | 1,156,761 | 0.1861% | 0.0855% | 989 |

### Funnel, Test W37-W41

| list | stage | tickets | % of all | hours | no resolved time |
|---|---|---|---|---|---|
| 1% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1709 | 100.0 | 81,041 | 83 |
| 1% | 2 scorable: the PC was scored that Saturday (the base) | 1289 | 75.4 | 67,268 | 58 |
| 1% | 3 the PC is on the list | 199 | 11.6 | 5,071 | 3 |
| 1% | 4 predicted: on the list and the issue is in the PC's top 3 | 185 | 10.8 | 5,018 | 1 |
| 1% | 5 of those, the issue is the first choice | 153 | 9.0 | 3,656 | 1 |
| 5% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1709 | 100.0 | 81,041 | 83 |
| 5% | 2 scorable: the PC was scored that Saturday (the base) | 1289 | 75.4 | 67,268 | 58 |
| 5% | 3 the PC is on the list | 418 | 24.5 | 12,448 | 5 |
| 5% | 4 predicted: on the list and the issue is in the PC's top 3 | 373 | 21.8 | 10,363 | 3 |
| 5% | 5 of those, the issue is the first choice | 291 | 17.0 | 7,188 | 3 |

Days of warning (tickets predicted by day after the Saturday), Test W37-W41:

| days of warning | 1% list | 5% list |
|---|---|---|
| 1 | 10 | 13 |
| 2 | 36 | 73 |
| 3 | 31 | 61 |
| 4 | 32 | 72 |
| 5 | 35 | 78 |
| 6 | 24 | 53 |
| 7 | 17 | 23 |

Calibration, pooled over issues (10 equal-count bins), Test W37-W41:

| bin | rows | mean chance | observed rate | rows with a ticket |
|---|---|---|---|---|
| 1 | 1,164,481 | 0.0000% | 0.0008% | 9 |
| 2 | 1,164,481 | 0.0004% | 0.0012% | 14 |
| 3 | 1,164,481 | 0.0007% | 0.0015% | 18 |
| 4 | 1,164,481 | 0.0019% | 0.0033% | 39 |
| 5 | 1,164,481 | 0.0035% | 0.0063% | 73 |
| 6 | 1,164,481 | 0.0039% | 0.0080% | 93 |
| 7 | 1,164,481 | 0.0060% | 0.0074% | 86 |
| 8 | 1,164,480 | 0.0117% | 0.0131% | 152 |
| 9 | 1,164,480 | 0.0185% | 0.0158% | 184 |
| 10 | 1,164,480 | 0.0696% | 0.0665% | 774 |

### Funnel, Test W38-W41 alone

| list | stage | tickets | % of all | hours | no resolved time |
|---|---|---|---|---|---|
| 1% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1367 | 100.0 | 61,507 | 76 |
| 1% | 2 scorable: the PC was scored that Saturday (the base) | 1035 | 75.7 | 50,475 | 55 |
| 1% | 3 the PC is on the list | 150 | 11.0 | 3,241 | 3 |
| 1% | 4 predicted: on the list and the issue is in the PC's top 3 | 139 | 10.2 | 3,190 | 1 |
| 1% | 5 of those, the issue is the first choice | 109 | 8.0 | 2,430 | 1 |
| 5% | 1 all tickets of the 8 issues (day 1-7 after the Saturday) | 1367 | 100.0 | 61,507 | 76 |
| 5% | 2 scorable: the PC was scored that Saturday (the base) | 1035 | 75.7 | 50,475 | 55 |
| 5% | 3 the PC is on the list | 317 | 23.2 | 8,212 | 4 |
| 5% | 4 predicted: on the list and the issue is in the PC's top 3 | 282 | 20.6 | 6,392 | 2 |
| 5% | 5 of those, the issue is the first choice | 214 | 15.7 | 4,362 | 2 |

Days of warning (tickets predicted by day after the Saturday), Test W38-W41 alone:

| days of warning | 1% list | 5% list |
|---|---|---|
| 1 | 8 | 11 |
| 2 | 30 | 59 |
| 3 | 24 | 45 |
| 4 | 28 | 60 |
| 5 | 21 | 53 |
| 6 | 17 | 38 |
| 7 | 11 | 16 |

Calibration, pooled over issues (10 equal-count bins), Test W38-W41 alone:

| bin | rows | mean chance | observed rate | rows with a ticket |
|---|---|---|---|---|
| 1 | 932,833 | 0.0000% | 0.0005% | 5 |
| 2 | 932,833 | 0.0004% | 0.0014% | 13 |
| 3 | 932,832 | 0.0007% | 0.0019% | 18 |
| 4 | 932,832 | 0.0019% | 0.0039% | 36 |
| 5 | 932,832 | 0.0035% | 0.0066% | 62 |
| 6 | 932,832 | 0.0039% | 0.0093% | 87 |
| 7 | 932,832 | 0.0058% | 0.0081% | 76 |
| 8 | 932,832 | 0.0112% | 0.0106% | 99 |
| 9 | 932,832 | 0.0178% | 0.0176% | 164 |
| 10 | 932,832 | 0.0557% | 0.0645% | 602 |
