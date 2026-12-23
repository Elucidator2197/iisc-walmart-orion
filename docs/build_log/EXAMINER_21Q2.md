# EXAMINER_21Q2: examiner checks, part 2 (step 21-Q2, 5 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file or in `reports/examiner_21q2/`. Off VPN, no pulls, no tests, no gate, no `make audit`, no git commit, push or checkout. Validation Saturdays W32-W36 (weeks 11-15, 8 Aug to 5 Sep) and training weeks W22-W31 (weeks 1-10) only; the ticket tables on disk also hold later rows and are cut at 12 Sep on load, as in 21-Q; test and live weeks were not read. One worker at `nice -n 19`, one thread (21-W was still running). New files only; the frozen design was not touched.

Same frame and definitions as 21-Q (`EXAMINER_21Q.md`, `RECONCILE_V1.md`): **base 1,346** scorable tickets of the 8 issues opened Sunday to the next Saturday, cut before 12 Sep; a ticket is **predicted** when its PC is on that Saturday's list and an issue of the ticket is in the PC's top 3; direct weekly A4 predicts **341** at 1% and **561** at 5% (right issue in the top 3: 1,143). Where an item uses the sampled-rows frame of the thesis tables 4.11/4.12 the base is **1,359** and the model is BASE of `IMPROVE_V1.md` (1,158 named). Intervals: 95%, 1,000 PC resamples (Poisson(1) weights), paired for every difference.

Week numbers: week k is the Saturday window of W(21+k): week 1 = W22 (30 May), week 9 = W30 (25 Jul), week 10 = W31, week 15 = W36.

Scripts: `docs/build_log/EXAMINER_21Q2_scripts/` (`q9_q13_repeats_and_rules.py`, `q9b_checks.py`, `q11_core_source.py`, `q11b_switch_day.py`, `q14_gap.py`, `q14_table.py`; the shared code is `EXAMINER_21Q_scripts/q_common.py`). Tables: `reports/examiner_21q2/*.csv`. Fitted gap models: `results/examiner_21q2/`.

## Answers in short

| item | answer |
|---|---|
| 9 repeat tickets | 46 of the 341 (13.5%) predicted at 1% and 51 of the 561 (9.1%) at 5% follow a same-issue ticket opened or resolved in the 14 days before (32 and 35 within 7 days); in the base 4.6%. Without them: 295 of 1,284 (23.0%) at 1% against 341 of 1,346 (25.3%), -2.4 points [-3.4, -1.5]. Removing the repeat PCs from the list and refilling from below catches no new ticket: 299 against 341 (-42 [-64, -25]) and 295 against 295 on the base without repeats. 9 of the 79 tower-model tickets are repeats. |
| 10 XGBoost setting | From Issue B round 1 and 2 (28-29 Oct), chosen by tickets named on the **validation** weeks W32-W36; the step-16 run only fixed it. The grid was 8 combinations; the spread between the four best was 3 tickets of 1,345. A search on the training weeks alone (compare_v1) did not beat it. |
| 11 core table | Weeks 1-9 of the store come from the back-filled history pulls, weeks 10-15 from the daily whole-fleet pull. CPU, memory, disk readings have the same median and 90th percentile before and after; the event and crash readings do not (app-crash events 90th percentile 149.5 -> 2.5, crash count 129 -> 3, event total median 12 -> 7), and the step happens on 16-23 July, before the switch of source on 27 July. |
| 12 daily scoring | At 1%: weekly A4 210, best daily A4 (7-day) 207 (-3 [-22, +15]) of 1,127; median warning 3 days for both, mean 3.25 against 2.79, same-day alerts 5% against 20%. The paired interval of the warning could not be made: the daily scores are not saved (see item). |
| 13 0.1% list | Model 71 [52, 94] of 1,346. The "29" is the rule "most tickets in the last 90 days" counted over all population tickets; counted over the 8 issues only the same rule gets 56, and with its own naming 59: model minus best rule +12 [-8, +31], not distinguishable. At 0.25% the model leads (+49 [+25, +75]). Hours at 0.1%: 566 h [228, 1,048] = 0.5% of 107,866 h. |
| 14 setting studies | 1,160 is issue_b2 (frame_v3 inputs, calibration on all ten weeks); 1,158 is BASE (frame_v3b inputs, calibration on weeks 7-10); the registered step-16 run gives 1,168. Every setting study, out of 1,359, in the table below; the 3-day gap names 1,158 against 1,153 for the 1-day gap on the same kernel inputs (+5 [-13, +21]). |
| 15 sequence models | Direct + GRU against Direct: 1% 264 against 240, +24 [+6, +42]; 5% 425 against 423, +2 [-23, +25]. Direct + TCN: 236 (-4 [-23, +15]) and 409 (-14 [-38, +10]). One of four early-warning intervals excludes 0; a refit of the same model with another seed moves the 1% catch by up to 17. |
| 16 readings window | Friday. The direct inputs use the 43 days ending the day before the Saturday; the detectors' current reading is the day before the Saturday too; ticket history uses tickets opened before the Saturday. |

## 9. Repeat tickets

Repeat = another ticket of the 8 issues on the same PC that shares an issue with the predicted ticket and was opened (or opened or resolved) in the 7 or 14 days before the list Saturday S (strictly before S). Code: `q9_q13_repeats_and_rules.py`. Tables `q9_repeat_counts.csv`, `q9_results_without_repeats.csv`, `q9_lists_with_repeat_pcs_removed.csv`, `q9_tower_model_repeats.csv`, `q9b_repeats_by_issue.csv`, `q9b_open_at_s.csv`.

**Counts** (out of the set named; interval in the CSV, e.g. 46 [31, 65] at 1%, 14 days):

| set | tickets | opened in the last 7 days | opened or resolved, 7 days | opened, 14 days | opened or resolved, 14 days |
|---|---|---|---|---|---|
| base (scorable) | 1,346 | 42 (3.1%) | 45 (3.3%) | 56 (4.2%) | 62 (4.6%) |
| predicted, 1% list | 341 | 30 (8.8%) | 32 (9.4%) | 42 (12.3%) | 46 (13.5%) |
| predicted, 5% list | 561 | 32 (5.7%) | 35 (6.2%) | 45 (8.0%) | 51 (9.1%) |

The lists are enriched in repeats (13.5% against 4.6%). At 1% the repeats are Slow 24 of 178 predicted, Disk 15 of 76 (20%), Driver 7 of 82, Boot 0 of 5, and none for Freezing, Crash, Wi-Fi and Battery (nothing predicted). A same-issue ticket still open at S: 9 of the base, 0 of the predicted (an open issue is never offered).

**Results with the repeats excluded** (taken out of the numerator and of the base; difference in the rate against the current list, paired):

| repeat definition | list | current | without repeats | change in the rate |
|---|---|---|---|---|
| opened or resolved, 14 days | 1% | 341 of 1,346 = 25.3% | 295 of 1,284 = 23.0% | -2.4 points [-3.4, -1.5] |
| | 5% | 561 of 1,346 = 41.7% | 510 of 1,284 = 39.7% | -2.0 [-2.8, -1.2] |
| opened or resolved, 7 days | 1% | 341 of 1,346 | 309 of 1,301 = 23.8% | -1.6 [-2.4, -0.9] |
| | 5% | 561 of 1,346 | 526 of 1,301 = 40.4% | -1.2 [-1.9, -0.7] |
| opened, 14 days | 1% | 341 of 1,346 | 299 of 1,290 = 23.2% | -2.2 [-3.1, -1.3] |
| | 5% | 561 of 1,346 | 516 of 1,290 = 40.0% | -1.7 [-2.4, -1.0] |

**Lists with the repeat PCs removed and refilled from below** (a PC is dropped when the issue the list would name for it had a ticket in the window; the list keeps its size; all against the current list, base 1,346; "without repeats" counts only tickets that are not repeats, base 1,284):

| rule | list | alerts dropped of 14,460 / 72,305 | predicted, new against current | difference | on tickets that are not repeats |
|---|---|---|---|---|---|
| named issue, opened or resolved in 14 days | 1% | 966 | 299 against 341 | -42 [-64, -25] | 295 against 295: 0 [-7, +7] |
| | 5% | 1,456 | 507 against 561 | -54 [-75, -37] | 502 against 510: -8 [-14, -3] |
| named issue, opened or resolved in 7 days | 1% | 466 | 307 against 341 | -34 [-51, -19] | -5 [-11, 0] |
| | 5% | 695 | 522 against 561 | -39 [-57, -24] | -7 [-13, -2] |
| any of the 8 issues, 14 days | 1% | 1,182 | 292 against 341 | -49 [-72, -30] | -3 [-11, +6] |
| | 5% | 2,162 | 499 against 561 | -62 [-85, -43] | -11 [-20, -3] |

Plain reading: the repeats are tickets the list gets right; dropping their PCs loses exactly those and the slots refilled from below catch nothing extra (0 at 1%, -8 at 5%). The hours fall with them: 6,039 h to 4,622 h at 1% (14-day rule), a fall of 23%.

**Tower model** (`q9_tower_model_repeats.csv`): of the 87 Driver tickets of the base on the tower model, 9 are repeats (7 or 14 days alike); of the 79 predicted at 1% 9 (11%) and of the 86 at 5% 9; of the 147 Driver tickets on other models, 0. So 70 of the 79 are first tickets: the tower cluster of 21-Q item 8 is not a repeat effect.

## 10. The XGBoost setting (learning rate 0.03, depth 3, 200 trees)

| step | what | weeks looked at | file |
|---|---|---|---|
| Issue B round 1 (28 Oct) | XGBoost grid learning rate {0.03, 0.1} x depth {3, 6} x trees {200, 500} (the brief's grid names), 32 settings with the input variants; each scored by right issue in the top 3 | **validation W32-W36** (1,345 tickets) | `docs/build_log/ISSUE_B.md`, `reports/issue_b/settings_ranked_with_reference_rules.csv` |
| Issue B round 2 (29 Oct) | the 4 best round-1 XGBoost settings (all learning rate 0.03; depth 3 or 6, 200 or 500 rounds); per arm the three best by mean ROC-AUC, then the one with most top-3 tickets after calibration; A4: depth 3, 200 rounds, 1,160 | **validation W32-W36** | `docs/build_log/ISSUE_B2.md` (section "Selection of the best setting"), `reports/issue_b2/selection_best_settings.csv` |
| Step 16 (direct_v1) | fixed that setting, no search | none | `docs/build_log/DIRECT_V1.md` line 60: "selected in round 2 on these same validation weeks ... not independent" |

Yes, validation was used. How much it can matter: in round 1 the best top-3 count over the input variants was 1,125 (0.03, depth 3, 500), 1,123 (0.03, depth 3, 200), 1,123 (0.03, depth 6, 200), 1,122 (0.03, depth 6, 500) against 1,107 and 1,106 at best for learning rate 0.1 (depth 3, 200 or 500) and 1,099 for depth 6, 500: the whole spread is 26 tickets of 1,345 and the four chosen are within 3. A training-weeks-only check exists: compare_v1 searched 8 random XGBoost settings (early stopping, 5-fold by week on W22-W31) and its choice (learning rate 0.1, depth 3, subsample 0.9, column share 0.8, lambda 10) names 1,137 on validation, **-21 [-40, -3]** against the built setting (`COMPARE_V1.md`, `reports/compare_v1/clf_direct_paired_naming_vs_built.csv`), so the validation-chosen setting was not beaten by a setting chosen without validation; logistic regression is +8 [-11, +27] and random forest -2 [-19, +15] there. The tuned-on-validation advantage is therefore at most a few tickets, smaller than the seed noise (about 10 for the top 3).

## 11. The core table before and after week 9

What the store says (`q11_pull_source_by_week.csv`, `q11_core_by_week.csv`; stored daily tables W22-W36, all PCs). The `pulls` column of every stored row names its source:

| weeks | source of the rows | PC-days a week | PCs a week |
|---|---|---|---|
| 1-9 (W22-W30) | `fleet_history` (the back-filled history pulls; a few thousand rows from `retired_pcs` and `retired_mac_other`) | 2.30 to 2.36 million | 332,000 to 344,500 |
| 10-15 (W31-W36) | `fleet_uniform` (the daily whole-fleet core pull, from 27 July) | 2.36 to 2.39 million | 341,700 to 345,000 |

Median and 90th percentile of the daily values of each reading, weeks 6-9 (W27-W30, 9.36 million PC-days) against weeks 10-13 (W31-W34, 9.53 million) (`q11_core_weeks6_9_vs_10_13.csv`; the same on the 9.17 / 9.36 million PC-days of the PCs present in both periods is in the same file and gives the same picture):

| reading | median 6-9 | median 10-13 | 90th pct 6-9 | 90th pct 10-13 | same? |
|---|---|---|---|---|---|
| CPU used % | 10 | 10 | 29 | 29 | yes |
| CPU kernel % | 5 | 5 | 15 | 15 | yes |
| memory used % | 61 | 61 | 81 | 81 | yes |
| disk used % | 39 | 38 | 79 | 80 | yes |
| free disk GB | 152 | 154 | 397 | 395 | yes |
| uptime days | 5 | 4 | 19 | 18 | about |
| performance score | 90 | 93 | 100 | 100 | median +3 |
| memory pressure (89% empty) | 52 | 57 | 262 | 266 | median +10% |
| network-latency events | 2.5 | 2.5 | 149.5 | 149.5 | yes |
| **all events** | 12 | 7 | 252 | 154.5 | **no, -42% / -39%** |
| **app-crash events** | 0 | 0 | 149.5 | 2.5 | **no, 90th pct -98%** |
| **app crash count** | 0 | 0 | 129 | 3 | **no, 90th pct -98%** |
| memory events, outage events | 0 | 0 | 2.5 | 2.5 | yes |
| CPU queue length | empty (100%) | 64% empty | | 4 | filled from W33 on |

The change is not at the boundary of the sources (27 July). Per day (`q11b_daily_around_the_switch.csv`): up to 15 July the 90th percentile of app-crash events is 249.5 and of the crash count 240; on 17 July they fall to 74.5 and 53; on 22 July to 12 and 11; from 23 July they are 2.5 and 3, and stay there; the share of PC-days with an app-crash event falls from 32-37% (early July) to 20-27% in August. The performance score median rises from 88 to 93 over the same days (16-23 July). The app-crash events take only 11 distinct values in both periods (0, 2.5, 7, 22, 39.5, 74.5, 249.5 ... up to 500: they look like mid-points of count bands, not counts), and the top bin (249.5, 9.8% of the PC-days of W29) is absent in W32. So the change is in what the source reports on those days (inside the back-filled period, weeks 8-9), not an artefact of joining two pulls.

Consequence for the model, not measured here: the training windows of weeks 1-8 lie wholly in the old regime of the event and crash counts, those of weeks 11-15 wholly or mostly in the new one (the 43-day window of the list of 8 Aug still reaches back to 27 June). The CORE readings for CPU, memory and disk are unaffected; the EVENTS group (146 inputs) and the crash counts are not stationary across the train/validation boundary.

## 12. Daily scoring against weekly

From `DIRECT_DAILY_V1.md` (21-D definitions: tickets opened 9 Aug-6 Sep, **1,127** scorable tickets, 97,586 h; a ticket is caught when an alert of the PC for one of its issues is open the day it is opened; fleet list of 1% = 14,460 alerts; warning in days from the alert to the ticket; `reports/direct_daily_v1/table1_tickets_caught.csv`, `table2_days_of_warning.csv`):

| 1% list | tickets caught | difference to weekly A4 (paired) | median days | mean days | same day | 1-2 days | 3-6 days |
|---|---|---|---|---|---|---|---|
| weekly A4 | 210 [177, 244] | | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) |
| daily A4, 7-day window (best daily) | 207 [174, 239] | -3 [-22, +15] | 3.0 | 2.79 | 41 (20%) | 61 (29%) | 105 (51%) |
| daily A4, soonest of 1/3/7 | 205 [173, 239] | -5 [-23, +13] | 3.0 | 2.74 | 42 (21%) | 54 (26%) | 108 (53%) |
| daily A4, 3-day window | 190 [160, 221] | -20 [-38, -4] | | | | | |
| daily A4, 1-day window | 199 [166, 233] | -11 [-31, +7] | | | | | |

At 5% (338 weekly): daily A4 7-day 348 (+10 [-14, +35]), A4 + recent-change soonest 358 (+20 [-5, +43]); median 3.0 for both, mean 3.43 against 2.72, same day 5% against 20%.

So the statement is right in its two parts: the same number of tickets (no daily setup differs from weekly with an interval that excludes 0 except the 3-day window, which is lower), and less warning (the median is the same, 3 days; the mean is 0.5 days shorter and four times as many catches are on the day the ticket opens). **What is missing: a paired interval for the warning.** The per-ticket daily results were not saved (the raw daily scores were deleted after the report, `finalize.remove_raw_scores`), and the intervals of that step cover counts only. Re-scoring 35 days of the whole fleet is about seven times the scoring of 21-Q (about 6 hours at the present load), so I did not make it; say if you want it. These numbers are on the 21-D base, not the 21-R base of 1,346 used in the rest of this file.

## 13. The 0.1% list

Direct weekly A4, 1,447 alerts (0.1% of the scored PCs of the five Saturdays), base 1,346, 21-R definition (`q13_lists_model_vs_rules.csv`, `q13_rule_all_population_tickets.csv`, `q13_hours_at_0.1pct.csv`):

| list | tickets predicted [95%] | difference model minus rule (paired) | hours [95%] |
|---|---|---|---|
| model | **71** [52, 94] | | 566 h [228, 1,048] |
| rule from RECONCILE_V1: PCs with most tickets in the last 90 days, counted over **all** population tickets (the 8 issues and the 7 hardware issues), the model names the issue | 29 | +42 [+21, +66] | 957 h |
| the same rule counted over the **8 issues only**, the model names the issue | 56 [39, 75] | +15 [-4, +33] | 1,056 h [470, 1,884] |
| the same rule (8 issues), the issue named by the rule "the PC's last 3 issues" | **59** [42, 79] | **+12 [-8, +31]** | 1,244 h [542, 2,074] |
| the same rule (8 issues), the issue named by the 3 most common issues | 39 [25, 56] | +32 [+13, +51] | 471 h |
| the 8-issue rule list, any issue (no naming) | 63 [45, 84] | | 1,661 h |

The 71 against 29 reproduces (+42 [+21, +66], the interval of `RECONCILE_V1.md`). It is against a rule that counts hardware-issue tickets too. The better simple rule (the 8 issues only, its own naming) gets 59 and the model's lead is +12 [-8, +31]: at 0.1% the model is not shown better than a one-line rule. At 0.25% it is (145 against 96: +49 [+25, +75]; with the model's naming 93: +52 [+28, +78]); at 1% and 5% see `RECONCILE_V1.md` 2.4 (rule against all-population counts; the 8-issue rule is in the CSV).

**Hours at 0.1% for Table 4.13:** 71 predicted tickets, all with a resolved time, **566 h** [228, 1,048] = 0.52% of the 107,866 h of the base; median 0.48 h, mean 8.0 h (no ticket over 30 days, so the capped total is the same); by first issue Slow 30, Disk 20, Driver 21. The rules' lists catch more hours (1,056 to 1,244 h) with fewer tickets: -490 h [-1,131, -18] for the model against the 8-issue rule with the model's naming, because the model's 71 are short tickets.

## 14. Setting studies

**Why 1,160 and 1,158.** Both are right issue in the top 3 of the same 1,359 scorable tickets, from three different fits of A4:

| number | file | inputs | calibration |
|---|---|---|---|
| **1,160** (thesis 4.6, gap study) | `reports/issue_b2/gap1_vs_gap3.csv` (A4, XGBoost, raw, "scorable at the gap"), `table2_named_correctly.csv` | issue_b2 / frame_v3: 14 of 30 Wi-Fi inputs kept, battery limits not yet applied | isotonic on the out-of-fold scores of all ten weeks |
| **1,168** | registered run `direct_v1_A4` (`docs/build_log/DIRECT_V1.md`; `results/direct_v1/scores/validation_scores_A4.parquet`) | frame_v3b (Wi-Fi from wireless rows only: all 30 dropped; battery limits) | all ten weeks |
| **1,158** (tables 4.11/4.12) | `results/improve_v1/variants/BASE/result.json`; `COMPARE_V1.md` "Built" | frame_v3b | isotonic on W28-W31 (step 0(b) of `DIRECT_DAILY_V1.md`) |

1,160 -> 1,168 is the frame change (+8, `DIRECT_V1.md`), 1,168 -> 1,158 is the calibration window (-10). So the two tables compare different fits, and the gap result of 4.6 (`gap1_vs_gap3.csv`: A4 gap 1 1,160 of 1,359, gap 3 1,151 of 1,352; on the 1,352 scorable at both 1,154 against 1,151) has no interval and is on the older frame. The gap row below is a new run on the BASE frame.

**Every setting study**, right issue in the top 3 out of **1,359**, compared with **BASE** (direct A4 XGBoost, 43-day window, gap 1, 20 healthy rows per case, isotonic on W28-W31, all 10 training weeks, seed 0: 1,158 [1,084, 1,235]); difference = option minus BASE, paired (`q14_setting_studies.csv`; catch at 1% / 5% in the same file). BASE catches 240 at 1% and 423 at 5%.

| study | option | named right in the top 3, out of 1,359 [95%] | difference to BASE (paired) | caught at 1% (difference) | caught at 5% (difference) | training rows |
|---|---|---|---|---|---|---|
| reading window | 43 days (BASE) | **1,158** [1,084, 1,235] | BASE | 240 | 423 | 71,631 |
|  | 28 days, same training weeks | **1,144** [1,072, 1,220] | -14 [-33, +4] | 256 (+16 [-4, +35]) | 400 (-23 [-51, +2]) | 71,631 |
|  | 14 days, same training weeks | **1,157** [1,084, 1,234] | -1 [-21, +21] | 250 (+11 [-9, +32]) | 407 (-16 [-43, +11]) | 71,631 |
|  | 28 days + 2 extra training weeks | **1,154** [1,081, 1,234] | -4 [-23, +14] | 265 (+25 [+4, +45]) | 422 (-1 [-27, +22]) | 81,333 |
|  | 14 days + 4 extra training weeks | **1,158** [1,084, 1,238] | +0 [-19, +19] | 269 (+29 [+8, +51]) | 426 (+3 [-25, +32]) | 91,266 |
| gap before the Saturday | 1 day (BASE, frame inputs) | **1,158** [1,084, 1,235] | BASE | 240 | 423 | 71,631 |
|  | 1 day, kernel inputs (control) | **1,153** [1,079, 1,231] | -5 [-17, +7] | 246 (+6 [-9, +21]) | 412 (-11 [-32, +8]) | 71,631 |
|  | 3 days, kernel inputs | **1,158** [1,083, 1,237] | +0 [-18, +17] | 262 (+22 [+3, +43]) | 439 (+16 [-9, +40]) | 71,631 |
| healthy rows per case | 20 (BASE) | **1,158** [1,084, 1,235] | BASE | 240 | 423 | 71,631 |
|  | 10 | **1,149** [1,075, 1,227] | -9 [-25, +8] | 254 (+14 [-5, +33]) | 429 (+6 [-16, +28]) | 37,521 |
|  | 40 | **1,162** [1,087, 1,242] | +4 [-11, +20] | 259 (+19 [+1, +38]) | 428 (+5 [-17, +26]) | 139,851 |
| calibration | isotonic on W28-W31 (BASE) | **1,158** [1,084, 1,235] | BASE | 240 | 423 | 71,631 |
|  | none (raw score) | **1,115** [1,045, 1,191] | -43 [-64, -23] | 218 (-22 [-40, -2]) | 369 (-54 [-81, -26]) | 71,631 |
|  | isotonic on W26-W31 | **1,150** [1,077, 1,228] | -8 [-18, +2] | 256 (+16 [-2, +34]) | 438 (+15 [-3, +33]) | 71,631 |
|  | Platt on W28-W31 | **1,154** [1,080, 1,231] | -4 [-19, +11] | 228 (-12 [-30, +8]) | 417 (-6 [-29, +15]) | 71,631 |
| training weeks | 10 weeks W22-W31 (BASE) | **1,158** [1,084, 1,235] | BASE | 240 | 423 | 71,631 |
|  | last 8 | **1,147** [1,073, 1,226] | -11 [-27, +5] | 258 (+18 [-3, +38]) | 416 (-7 [-31, +19]) | 59,430 |
|  | last 6 | **1,152** [1,078, 1,233] | -6 [-26, +11] | 255 (+15 [-5, +36]) | 409 (-14 [-39, +12]) | 40,173 |
|  | last 4 | **1,122** [1,049, 1,197] | -36 [-58, -16] | 205 (-35 [-62, -8]) | 388 (-35 [-63, -8]) | 27,342 |
|  | last 2 | **1,111** [1,038, 1,188] | -47 [-72, -25] | 200 (-40 [-66, -13]) | 328 (-95 [-128, -61]) | 13,335 |

Rows come from `results/improve_v1/variants/*/result.json` (windows, healthy rows, calibration, training weeks; run in step 22) and, for the gap, `results/examiner_21q2/variants/*/result.json` (this step). "Last 6/8" etc. refit BASE on the last weeks only. The model is a single seed: BASE refitted with other seeds differs by -10 and +7 in the top 3 and by +5 and +17 at 1% (`IMPROVE_V1.md`, noise rows), so differences of that size are noise. Reading: no window, gap, healthy-row or calibration option beats BASE in the top 3 with an interval that excludes 0; no calibration (-43 [-64, -23]) and fewer than 6 training weeks (last 4 -36 [-58, -16], last 2 -47 [-72, -25]) are worse; 10 training weeks against 6 or 8 is inside the noise. At 1% four intervals exclude 0 (14 days + 4 extra weeks +29, 28 days + 2 extra weeks +25, 3-day gap +22, 40 healthy rows +19), all of the size of the seed noise (up to +17) and none at the top 3; none is adopted.

**The gap, the one study that was not in the earlier tables with an interval.** Run in this step: the same 71,631 training and 65,943 validation rows, the reading window ending 1 day or 3 days before the Saturday, inputs built with the same kernels for both (`q14_gap.py`), XGBoost step-16 setting, seed 0, isotonic on W28-W31. With the kernel inputs the 1-day gap names 1,153 (BASE with the frame builder's inputs 1,158: the kernels alone move the count by -5 [-17, +7]); the 3-day gap names **1,158**. Three days minus one day: **+5 [-13, +21]** in the top 3, top 1 +13 [-13, +38], catch at 1% +16 [-3, +35], catch at 5% +27 [+0, +53]. So the loss of the 3-day gap shown in 4.6 (1,160 to 1,151, no interval, older frame) is not reproduced: on this frame a window ending two days earlier names as many tickets and catches as many or more. The data do not show that the 1-day gap is better; what they show is that it is not worse by more than about 20 tickets of 1,359 (the lower end of the interval is -13). Single seed; file `q14_gap3_minus_gap1_kernel.json`.

## 15. Sequence models

From `SEQ_V1.md` (`reports/seq_v1/early_warning.csv`, `early_warning_paired.csv`; sampled-rows frame, base **1,359**, 1,000 PC resamples, paired):

| list | method | tickets caught [95%] | difference to Direct (paired) | hours | difference in hours |
|---|---|---|---|---|---|
| 1% | Direct A4 | 240 [203, 280] | | 4,240 | |
| 1% | Direct + GRU | **264** [228, 303] | **+24 [+6, +42]** | 5,228 | +988 [-111, +2,597] |
| 1% | Direct + TCN | 236 [202, 272] | -4 [-23, +15] | 4,802 | +562 [-1,328, +2,429] |
| 5% | Direct A4 | 423 [377, 473] | | 13,318 | |
| 5% | Direct + GRU | 425 [382, 475] | **+2 [-23, +25]** | 13,406 | +87 [-1,998, +1,936] |
| 5% | Direct + TCN | 409 [366, 455] | **-14 [-38, +10]** | 14,261 | +943 [-1,362, +3,548] |

Naming in the top 3 (same file family): Direct + GRU -11 [-28, +4], Direct + TCN +6 [-10, +23] against Direct. One of the four early-warning intervals excludes 0, the GRU at 1%. With four contrasts, one such result happens by chance about one time in five; and the +24 is just above what a new seed gives (BASE refitted with seeds 1 and 2: +5 [-11, +21] and +17 [-2, +35] at 1%). The intervals resample PCs; they do not include the seed of the networks (3 seeds averaged) or of XGBoost. Read: no evidence that a sequence model improves the direct model, a possible gain at 1% from the GRU.

## 16. The last day of readings

For the list Saturday S the last day of readings is **Friday, the day before S**.

| part | rule | code |
|---|---|---|
| direct inputs (frame builder, the training and validation rows) | the 43 days ending `S - gap` days, gap 1: first day `S - 43`, last day `S - 1` (Friday) | `src/ew/frame_v3b/settings.py:87-90` `window(S, gap)`: "gap 1 = the window ends the day before S"; used at `frame_v3b/features.py:315` |
| direct inputs (whole-fleet scoring, kernels) | the window of a pair (p, e) is `A[p, e-43 : e]`, "the 43 days ending the day before the alert day"; for a list on day d, `end = (d - first).days` | `src/ew/direct_daily/kernels.py:3-4`; `direct_daily/score.py:190` (first = 3 Aug - 43 days, `score.py:160`) |
| detectors (mixed_v2 family scores) | the current reading is the one of the day before the alert day: `GAP = 1`; alert day index a is scored at table index `a + OWN_DAYS` where index 0 is 26 Apr = the first alert day (25 May) minus `GAP + OWN_DAYS` | `src/ew/mixed/settings.py:28-31` ("the current reading is the one of the day before the alert day (window end of the frame)"); `mixed/scores_v2.py:71` `tcs = np.arange(N_AD) + OWN_DAYS` |
| reading cut-off | no reading dated after 6 Sep is read (W36 Sunday); for the last list (5 Sep) the last reading is 4 Sep | `frame_v3b/settings.py:24` `LAST_READ_DAY`, `mixed/settings.py:31` |
| ticket history inputs | tickets opened before S (up to Friday 23:59) | `src/ew/frame_v3b/static.py:183` `before = L[L["opened"] < S]` |
| PRESENCE inputs | the flag of the last full ISO week before the window end | `frame_v3b/static.py:260` |

A reading of day D is stored under D and is complete in the afternoon of D (collected about 11:16 UTC; `DATA_DESCRIPTION_V1.md` 1.4), so Friday's reading exists when the Saturday list is made. A PC that did not report on Friday has an earlier "last" value. The 3-day gap of the gap study ends on Wednesday.

## What I did not do or could not check

- Item 12: no paired interval for the warning (daily scores not saved); the numbers are on the 21-D base of 1,127 tickets.
- Item 11: the cause of the change on 16-23 July is not known from the data (not tested whether the source changed what it reports); its effect on the model was not tested.
- Item 14: BASE and the option fits are single-seed; the gap rows use kernel-built inputs (a control with the same kernels at gap 1 is in the table).
- Item 9: "same issue" is any shared issue of the two tickets; a ticket of a different issue on the same PC is not counted as a repeat (the 14-day any-issue rule is in the list table).
