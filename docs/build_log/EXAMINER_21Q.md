# EXAMINER_21Q: examiner checks (step 21-Q, 4 Nov 2026)

Company data only: no PC name, serial, user name, ticket number or ticket text in this file or in `reports/examiner_21q/`. Off VPN, no pulls, no tests, no gate, no `make audit`, no git commit, push or checkout (one read-only `git status` to confirm the new files are untracked). Validation Saturdays W32-W36 (weeks 11-15, 8 Aug to 5 Sep) and training weeks W22-W31 (weeks 1-10) only. The ticket tables on disk also hold later rows; they are cut at 12 Sep (first day of the test block) the moment they are loaded, as in 21-R, and nothing from them is used. One worker at `nice -n 19`, one thread (21-W was still running, so the limit of one worker stayed). New files only: nothing existing was edited.

Week numbers: week k is the Saturday window of W(21+k): week 1 = W22 (Sat 30 May), week 10 = W31 (Sat 1 Aug), week 11 = W32 (Sat 8 Aug), week 15 = W36 (Sat 5 Sep), week 16 = W37 (Sat 12 Sep, first test Saturday).

Definitions are those of 21-R (`RECONCILE_V1.md`), reproduced exactly before anything else (`reports/examiner_21q/q23_reproduction_check.csv`; scripts below): **base 1,346** scorable tickets of the 8 issues (the PC was scored on that Saturday) opened Sunday to the next Saturday, cut before 12 Sep; a ticket is **predicted** when its PC is on that Saturday's list and an issue of the ticket is in the PC's top 3. Direct weekly A4: right issue in the top 3 **1,143**, predicted at 1% **341**, at 5% **561** (all "of 1,346"). Intervals: 95%, 1,000 PC resamples (Poisson(1) weights, seed 7), paired for every difference.

Scripts: `docs/build_log/EXAMINER_21Q_scripts/` (`q_common.py` shared code; `q0_reproduce.py`; `q14_windows_alerts.py` items 1 and 4; `q23_train.py`, `q23_score.py`, `q23_eval.py` items 2 and 3; `q5_fix_labels.py`; `q6_definitions.py`, `q6f2_fixed_triple.py`; `q8_driver_weeks.py`, `q8b_driver_slots.py`, `q8c_driver_fixtype_by_model.py`). Tables: `reports/examiner_21q/*.csv` (named under each item). Fitted models, scores and training matrix: `results/examiner_21q/` (363 MB). Free disk 20 GB at the start, 25 GB at the end.

## Answers in short

| item | answer |
|---|---|
| 1 label window | Training labels: Saturday S to Friday S+6. Evaluation: Sunday S+1 to Saturday S+7. They differ by one day. The week-15 evaluation window would reach Sat 12 Sep, the first test day; it is cut, so **no test-block ticket is used** (window as run: Sun 6 to Fri 11 Sep, 304 tickets). By the calendar, 294 of those tickets are dated Mon 7 to Fri 11 Sep (ISO week 37); by the project's own definition of a week they belong to week 15. |
| 2 calibration | Confirmed: weeks 7-10 are training weeks, but the scores used are out-of-fold. Weeks-1-6 refit with a clean holdout is worse (naming -27 [-47, -8]), mostly because it has 38% fewer training rows. Cross-fitted calibration on all ten weeks is as good or slightly better (+17 [-2, +34]; 1%: -1; 5%: +16 [-3, +36]) and removes 613 slots at a chance of exactly 1.0 (17 of them raised a Driver ticket). **Put the cross-fitted calibration on weeks 1-10 in the frozen design.** |
| 3 history vs telemetry | History only catches 229 of 341 at 1% and 347 of 561 at 5%; history + PC profile 264 and 506; the full model 341 and 561. Right issue in the top 3: 1,031 / 1,116 / 1,143. |
| 4 precision, hours | 1% list: 14,460 alerts, 326 (2.3%) raised any ticket of the 8 issues, 241 (1.7%) a ticket of the named issue. Predicted tickets are short ones: they are 25.3% of the tickets and 5.6% of the hours. |
| 5 fix labels | Without the three Spanish-note types the ranker's right fix in the top 3 falls from 55.1% to 50.2%; without the non-fix types it rises to 60.7%; without both 55.5%. Triage: 82.0%, 79.8%, 83.1%, 80.6%. The ranker's lead over B2 and B3 stays in every set. |
| 6 definitions | All nine answered below. Two need a change in the text: the "39.0%" guess baseline depends on how "most common" is counted (the best fixed three score 54.4% outside Slow), and the three per-issue shares (41%, 50%, 78%) do not come from the 41 fix types. |
| 7 leakage | Four one-line answers; one is a residual risk (triage text), one a caveat (mixed_v2 family scores on training Saturdays). |
| 8 Driver reinstall | Not one rollout but two. Weeks 3-4 (13 and 20 Jun): 144 and 257 tickets, with Wi-Fi in step. And one tower model (0.39% of PCs) holds 21% of all Driver tickets, almost all with a Live Caption language-pack note, in weeks 7-10 and 12-14. That model gives 79 of the 341 tickets predicted at 1%. |

## 1. Label window

| | training label | evaluation (21-R) |
|---|---|---|
| days | Sat S, Sun, Mon, Tue, Wed, Thu, Fri S+6 (7 days, the date a ticket was opened) | Sun S+1 ... Sat S+7 (7 days) |
| code | `src/ew/frame_v3b/rows.py:54,61-62` (`label_end = S + 6 days`; `p["day"] >= S` and `<= label_end`); `configs/contests/frame_v3b.yaml:28` `horizon_days: 7` | `docs/build_log/RECONCILE_V1_scripts/reconcile.py:147-150` (`s = sat_of(day - 1 day)`, `d = day - s` is 1 to 7, `opened < CUT` with CUT = 12 Sep); same code in `EXAMINER_21Q_scripts/q_common.py` `ticket_table` |

They differ. Tickets by day of the window (all 5 validation lists, any PC / PC scored): day 0 (the Saturday itself) 77 / 70, days 1-6 as in both windows (1,721 / 1,289), day 7 only in the evaluation 63 / 57 (`q1_tickets_by_day_of_window.csv`). So a ticket opened on the list Saturday is a training positive but never counted in the evaluation (70 of 1,359 scorable), and a ticket on the next Saturday is counted in the evaluation (57 of 1,346) but is a training positive only of the next row.

Does week 15 reach into week 16? (`q1_week15_window.csv`)

| tickets of the 8 issues, week-15 list (Sat 5 Sep) | tickets | PC scored | right issue in top 3 | predicted 1% | predicted 5% |
|---|---|---|---|---|---|
| evaluation window as run: Sun 6 Sep to Fri 11 Sep | 304 | 225 | 191 | 57 | 93 |
| of them dated Mon 7 to Fri 11 Sep (ISO week 37 = week 16 by the calendar) | 294 | 219 | 187 | 55 | 91 |
| Sat 12 Sep (day 7, first day of the test block) | not read | | | | |

Plain answer. By the project's definition (a week is the Saturday window: week 15 = Sat 5 to Fri 11 Sep, week 16 starts Sat 12 Sep) the window does not enter week 16: the day that would, Sat 12 Sep, is cut by `CUT`, so the last list has a 6-day window and no test ticket is counted. By the calendar, 5 of its 6 days are ISO week 37: 294 tickets, 16.5% of the 1,784 tickets and 16.3% of the 1,346 base (55 of the 341 predicted at 1%). Nothing was fixed. If you want a full 7-day window for week 15 the test block would have to be read for one day.

Training side (`q1_training_side.csv`): the label window of the last training Saturday (Sat 1 Aug) is 1 to 7 Aug, which holds Mon 3 to Fri 7 Aug (ISO week 32, the first validation week by the calendar): 389 tickets. 255 of the 282 case rows of W31 are positive only through those days. This is not a leak: validation evaluation starts Sun 9 Aug, and the 14 tickets of Sat 8 Aug sit in neither window.

## 2. Calibration

**(a) Confirmed.** The isotonic functions of the current design are fitted on weeks 7-10 (W28-W31), which are training weeks of the final model (`ew/direct_daily/score.py` `weekly_models`: `S0.fit_iso(o, i, [28, 29, 30, 31])`; applied by `alerts.Calibrators.cal_weekly`, variant `last4`). The scores they use are out-of-fold: five folds of two weeks, each fitted on the other eight, so no row is scored by a model that was fitted on it. Two things to know: the models of folds W28-29 and W30-31 were fitted with later weeks included (not forward in time), and the model that scores validation is fitted on all ten weeks. The choice of "last four weeks" over "all ten" was made in step 0(b) of `DIRECT_DAILY_V1.md` by comparing predicted with observed on the validation fleet, so it is itself a choice made with validation data.

**(b) and (c)** (`q23_variants_measures.csv`; all "of 1,346"; differences against the current design, paired)

| option | classifier fitted on | isotonic fitted on | right issue in top 3 | difference | predicted, 1% list | difference | predicted, 5% list | difference |
|---|---|---|---|---|---|---|---|---|
| current | weeks 1-10 | out-of-fold scores of weeks 7-10 | 1,143 [1,075, 1,219] | | 341 [300, 387] | | 561 [512, 620] | |
| (c) cross-fitted | weeks 1-10 | out-of-fold scores of weeks 1-10 | 1,160 [1,088, 1,233] | +17 [-2, +34] | 340 [300, 388] | -1 [-15, +15] | 577 [527, 635] | +16 [-3, +36] |
| (b) clean holdout | weeks 1-6 (44,289 rows, 62% of 71,631) | their own scores of weeks 7-10 (never seen) | 1,116 [1,048, 1,192] | -27 [-47, -8] | 328 [286, 375] | -13 [-30, +4] | 538 [488, 595] | -23 [-47, +4] |

The loss of (b) is mostly the smaller training set, not the calibration: the raw ROC-AUC of the weeks-1-6 models is lower for all 8 issues (mean over issues 0.848 against 0.868; Crash 0.781 against 0.836; `q23_raw_auc_per_issue.csv`), and AUC does not depend on calibration. Raw scores of the current models reproduce the saved calibrated scores (max difference 2.7e-8, same named issue on all five Saturdays).

**(d) Slots at a calibrated chance of exactly 1.0 on the 1% list** (`q2d_slots_at_exactly_one_by_issue.csv`, `q8b_driver_slots_at_one_by_model.csv`)

| design | slots of 14,460 (5 Saturdays) at exactly 1.0 | by issue | raised the named issue | raised any of the 8 issues |
|---|---|---|---|---|
| current (weeks 7-10) | 619 (4.3%) | Driver 613, Freezing 6 | 17 (2.7%) | 25 (4.0%) |
| (c) cross-fitted | 6 | Freezing 6 | 0 | 0 |
| (b) holdout | 0 | | | |

All 619 are on the list (80 to 197 PCs a Saturday sit at 1.0, far below the 2,890 slots), so ties do not decide membership. 604 of the 613 Driver slots are on one hardware model (item 8). They are not wasted (2.7% raised the named issue against 1.7% for the whole list) but they are far from certain. Driver is also where the current calibration is furthest off on validation: predicted over observed 4.7 for the current design, 1.9 for (c), 1.2 for (b) (`q23_calibration_validation.csv`; Wi-Fi goes the other way: 1.3, 3.1, 1.1).

**Which option should go in the frozen design: (c), cross-fitted calibration on the out-of-fold scores of all ten training weeks, with the final classifier fitted on all ten weeks.** Reasons: it needs no choice of window (the current window was chosen with validation data); it uses 2.5 times as many rows; it removes the plateau at 1.0; and it does not cost anything measurable (1% list -1, naming +17 and 5% list +16, all intervals contain 0). I would not read the +17 and +16 as gains. (b) is rejected: it is worse and throws away 4 of 10 training weeks.

## 3. History against telemetry

Weekly whole-fleet lists, same scoring and same definitions as the 341; same classifier setting, same last-four-weeks calibration for all three (`q23_variants_measures.csv`; "of 1,346"; difference against the full model).

| inputs | right issue in top 3 | difference | predicted, 1% | difference | predicted, 5% | difference | mean raw ROC-AUC (8 issues) |
|---|---|---|---|---|---|---|---|
| ticket history only (49 inputs) | 1,031 [968, 1,107] | -112 [-142, -82] | 229 [195, 264] | -112 [-146, -82] | 347 [306, 389] | -214 [-253, -175] | 0.574 |
| history + PC profile (112 inputs) | 1,116 [1,048, 1,193] | -27 [-51, -3] | 264 [227, 303] | -77 [-105, -50] | 506 [461, 562] | -55 [-85, -24] | 0.833 |
| full direct model (924 inputs) | 1,143 [1,075, 1,219] | | 341 [300, 387] | | 561 [512, 620] | | 0.868 |

History alone gets 90% of the naming and 67% / 62% of the 1% / 5% catch; adding the profile (hardware model, age and other fixed facts) brings the naming to 98% and the lists to 77% / 90%; the readings add +77 [+50, +105] at 1% and +55 [+24, +85] at 5%. The same set cross-fitted on all ten weeks is in `q23_variants_measures.csv` (rows `HIST_all`, `HISTPROF_all`: 980 / 228 / 350 and 1,114 / 298 / 498). Caveat: the profile holds the hardware model, and one model carries a rollout cluster (item 8); no telemetry-only model (without history) was fitted.

## 4. Alert precision and hours

Direct weekly A4, current calibration, 21-R window (`q4_alert_precision_hours.csv`, `q4_base_rate.csv`). Base rate: 1,283 of 1,446,092 scored PC-Saturdays (0.089%) raised a ticket of the 8 issues in their window.

| | 1% list | 5% list |
|---|---|---|
| alerted PC-Saturdays | 14,460 | 72,305 |
| raised a ticket of the named issue | 241 (1.67% [1.45, 1.89]) | 383 (0.53% [0.48, 0.59]) |
| raised a ticket of an issue in the top 3 | 307 (2.12%) | 522 (0.72%) |
| raised a ticket of any of the 8 issues | 326 (2.25% [2.00, 2.52]) | 576 (0.80% [0.73, 0.87]) |
| tickets predicted (of 1,346) | 341 [300, 387] | 561 [512, 620] |
| hours of predicted tickets (of 107,866 h) | 6,039 h = 5.6% [3.8, 8.0] | 19,404 h = 18.0% [13.4, 23.5] |
| predicted tickets with a resolved time / without | 339 / 2 | 554 / 7 |
| median hours of a predicted ticket | 0.55 h | 0.58 h |
| mean hours of a predicted ticket | 17.8 h | 35.0 h |
| mean hours capped at 30 days (720 h) | 17.8 h | 34.1 h |
| share of the capped hours (97,823 h) | 6.2% | 19.3% |
| mean hours, predicted minus the other base tickets | -87.3 h [-103.4, -73.6] | -82.3 h [-100.7, -64.3] |
| same, capped at 30 days | -76.9 h [-90.1, -64.9] | -70.5 h [-85.3, -55.8] |

All base tickets: median 1.39 h, mean 82.5 h, capped 74.8 h. The predicted tickets are the short ones (Slow, Disk, Driver); the long Freezing and Crash tickets are not predicted at 1% (0 of 99 and 0 of 75, `RECONCILE_V1.md`), so the share of hours (5.6%) is about a fifth of the share of tickets (25.3%).

Mean hours per ticket by block, all tickets of the 8 issues (each once), window of the Saturday S to S+6; resolved times to the pull of 28 Oct (`q4_mean_hours_by_block.csv`, `q4_mean_hours_by_week.csv`):

| block | tickets | without a resolved time | mean hours (resolved tickets) | mean capped at 30 days | median | mean follow-up to the pull |
|---|---|---|---|---|---|---|
| train W22-W31 | 4,686 | 49 (1.0%) | 73.0 h | 62.5 h | 1.5 h | 116 days |
| validation W32-W36 | 1,798 | 57 (3.2%) | 75.5 h | 69.1 h | 1.4 h | 63 days (shortest 46) |
| test W37-W41 | not read (rule) | | | | | |

Reading: the validation mean is not lower than the training mean, so censoring does not show in the means; it shows in the share without a resolved time (1.0% against 3.2%) and, with the same 47 days of follow-up for both blocks, in the tickets still open after 47 days (2.1% against 4.1%). The test block, which has the shortest follow-up, is where it would bite; its mean is in `ISSUE_B_TICKET_HOURS_refresh.md` (written in an earlier step) and I did not use it. **Unresolved tickets**: a ticket with no resolved time counts as a ticket (and as predicted when it is) and has no hours: it is left out of every hour sum and every mean of hours, not counted as 0 and not given an hours-so-far value.

## 5. Fix labels

Ranker with the final graph = GraphH ranker (`results/kgh_v1/scores/LTRH_fixtype_V.npy`), validation tickets of the step-21 set (first issue, known 41-type label). Codes used (`q5_codes_used.csv`, by the words of `results/kg_v2/fixtypes/labels.csv`): Spanish-note types **FT02, FT33, FT39** (83, 24 and 2 validation tickets); non-fix types: duplicates **FT12**; passwords **FT14, FT24**; licences **FT03, FT22, FT28**; printers **FT29** (35, 27+23, 48+14+9, 10 tickets). FT17 (caller closed) and FT42 (parent closed) are already among the 9 generic types dropped from the 41 (FT01, FT07, FT17, FT42, FT44, FT47, FT48, FT49, FT50). FT12 is a judgement from its words ("duplicate recovery ... confirmation"); the other codes are clear. (`q5_fix_hit3_without_non_fix_types.csv`, `q5_fix_hit3_differences.csv`; right fix in the top 3, tickets removed and the choices left as they were)

| set | tickets | B2 | B3 | ranker, final graph | ranker against all tickets (points) | ranker minus B2 (points) | ranker minus B3 (points) | triage (opening text) | triage against all (points) |
|---|---|---|---|---|---|---|---|---|---|
| all with a known fix type | 970 | 50.3% | 50.7% | **55.1%** [51.6, 58.5] | | +4.7 [+2.2, +7.5] | +4.3 [+2.0, +6.7] | **82.0%** [79.5, 84.5] | |
| without Spanish-note types | 861 | 45.6% | 46.6% | 50.2% [46.7, 53.8] | -4.9 [-6.1, -3.7] | +4.5 [+1.8, +7.5] | +3.6 [+1.1, +6.1] | 79.8% [77.1, 82.6] | -2.2 [-2.7, -1.6] |
| without non-fix types | 804 | 54.9% | 55.3% | 60.7% [56.8, 64.5] | +5.6 [+4.2, +7.3] | +5.8 [+3.0, +8.8] | +5.3 [+2.7, +7.9] | 83.1% [80.4, 85.9] | +1.1 [-0.1, +2.4] |
| without both | 695 | 49.8% | 50.9% | 55.5% [51.5, 59.7] | +0.5 [-1.5, +2.7] | +5.8 [+2.7, +9.0] | +4.6 [+1.7, +7.3] | 80.6% [77.6, 83.6] | -1.4 [-2.8, +0.3] |

"Against all tickets" compares a subset with the whole set on the same PC resamples (not a paired test on identical tickets); "ranker minus B2 / B3" is paired on the same tickets. Reading: the Spanish-note types are easy to hit, so removing them lowers the rate (ranker -4.9 points, triage -2.2); the non-fix types are hard for the ranker (+5.6 when they are removed) but not for triage (+1.1, interval contains 0). With both removed the ranker is 55.5% (+0.5 [-1.5, +2.7] against 55.1%) and triage 80.6% (-1.4 [-2.8, +0.3] against 82.0%): the two headline numbers survive. The ranker's lead over B2 and B3 is +3.6 to +5.8 points in every set, intervals above 0. If the removed types are also taken out of the choices (not only out of the tickets), the ranker reaches 50.6 / 65.8 / 61.7% and triage 79.8 / 88.4 / 86.8% for the three subsets (same file, variant "tickets and types removed from the choices"; differences against all: ranker -4.4, +10.7, +6.7; triage -2.2, +6.5, +4.8). Triage is on exactly the 970 tickets of the 82.0% (it reproduces: 795 of 970); on all 1,239 validation tickets of the 8 issues with a fix type it is 81.4%. Nothing was retrained.

## 6. Definitions and counts

**(a) B3 and B2** (`q6a_b3_vs_b2_group_c.csv`). B3 = the label of the PC's most recently resolved earlier ticket **about the same issue** that has a known label (any age in the chosen setting), as first choice; the other places, and every PC without such a ticket, follow B2 with a **fixed minimum of 10** tickets (`src/ew/algos/kg/own_last_lookback.py`, `kgw.py` `_plug_params`). Published B2 uses the minimum **5** (chosen on the training weeks). Group C has no earlier ticket, so B3 is B2 with minimum 10: its top 3 is identical to that of B2 with minimum 10 for 100% of the group-C tickets (317 of 701 = 45.2%), and B2 with minimum 5 gets 325 of 701 = 46.4%. The 8-ticket difference is the minimum, not the PC's history. (Team: 658 against 670 of 993.)

**(b) Table 3.3 mean hours** (`q6b_mean_hours_by_issue.csv`). The project's hours are summed over tickets with a resolved time only. Mean over those tickets: training 73.0 h, validation 75.5 h. If a table divides the hour total by all tickets, the 49 and 57 unresolved count as 0 h: 72.3 h and 73.1 h. By issue (validation, each ticket under its first issue, resolved tickets / all tickets): Slow 57.9 / 56.7, Freezing 201.1 / 198.5, Crash 184.4 / 175.9, Boot 62.8 / 58.8, Disk 53.8 / 52.7, Driver 28.5 / 26.8, Wi-Fi 96.8 / 92.7, Battery 36.9 / 35.9. I cannot see Table 3.3 (the thesis text is outside the repository), so say which denominator it used; the resolved-only mean is the one consistent with the hours elsewhere.

**(c) Several issues per ticket: yes** (`q6c_issues_per_ticket.csv`, `q6c_graph_w36.csv`, `q6c_common_combinations.csv`). 12,304 tickets and 14,169 ticket-issue links are the past tickets of the W36 graph (resolved before 5 Sep, tickets back to February; 1.15 links per ticket).

| block | tickets | links | 1 issue | 2 issues | 3 or more |
|---|---|---|---|---|---|
| training (opened 30 May to 7 Aug) | 4,686 | 5,586 | 3,814 | 845 | 27 |
| validation (8 Aug to 11 Sep) | 1,798 | 1,960 | 1,641 | 152 | 5 |

Counting in the project's tables: `ISSUE_B_TICKET_HOURS*.md` 1a counts each ticket once under its first issue in training order (Slow, Driver, Wi-Fi, Disk, Freezing, Crash, Boot, Battery), 1b counts it in each issue (rows add to more than the total); `RECONCILE_V1.md` counts each ticket once and per-issue rows use the first issue; the knowledge-graph tables ask the first issue only (970 / 1,305 tickets). I cannot see how Tables 3.3 and 4.1 count them: if they list 1,798 tickets with the issue rows adding to 1,960, they use the by-issue version.

**(d) 1,359 and 1,346, 1,158 and 1,143** (`q6de_windows.csv`). Same fleet scores, two windows: the old window (Sat S to Fri S+6, as the sampled rows) has 1,359 scorable tickets and the direct model names 1,153 of them; the 21-R window (Sun to Sat) has 1,346 and 1,143. Third number: 1,158 comes from the sampled validation rows (65,943 weighted rows) with the frame builder's inputs, not the kernel inputs of the whole-fleet scoring (`PARALLEL_V1.md` already showed 1,158 there and 1,153 on the whole fleet for the same window). So 1,158 -> 1,153 is the input numerics (5 tickets), 1,153 -> 1,143 is the window (10 tickets; the 13 scorable tickets of Sat 8 Aug drop out, the day-7 tickets come in).

**(e) 1,798 and 1,784** (`q6e_difference.csv`, `q6e_saturday_tickets.csv`). The 14 are the tickets opened on **Sat 8 Aug** (13 with a scored PC): day 0 of the first list, which no 21-R window contains (it has no list before it). Every later Saturday's tickets move to the previous list as day 7, and nothing is added at the end because 12 Sep is cut. 1,798 - 14 = 1,784.

**(f) Guessing the three most common issues** (`q6f_*.csv`). Outside Slow (first issue not Slow), base 713: the thesis's 39.0% is 278 of 713 for Slow, Driver reinstall, Wi-Fi, "most common" counted as tickets carrying the issue in training (Slow 2,129, Driver 969, Wi-Fi 690, Disk 540). Wi-Fi is third only because 690 tickets carry it against 278 with it as first issue; counted by first issue the third is Disk (451). I reproduce 278 (279 without the rule that skips issues already open). The best fixed three, Slow, Driver, Disk, gets **388 of 713 = 54.4%** outside Slow and 75.5% of all 1,346 (the 39.0% baseline gets 67.3% overall). The model still wins: 516 of 713 = 72.4% outside Slow, **+18.0 points [+13.6, +22.6]** over Slow, Driver, Disk (+9.4 [+7.1, +11.8] on all tickets), and +33.4 [+28.1, +39.1] over Slow, Driver, Wi-Fi. The text should say how "most common" was counted or use the stronger fixed three.

**(g) Most common fix share per issue** (`q6g_top_fix_share_per_issue.csv`, `q6g_old_11_classes_top_share.csv`). On the 41 fix types, tickets with a known type, W22-W36: Slow 7.5% (FT16), Freezing 28.0% (FT35), Crash 11.5% (FT12), Boot 24.5% (FT13), **Disk 59.9% (FT02, a Spanish-note type)**, **Driver 19.9%** (FT06; 60.7% FT25 in validation alone, the Live Caption note), Wi-Fi 18.4% (FT09), **Battery 71.0%** (FT31). The text's Disk 41%, Driver 50%, Battery 78% do not come from these. They also do not reproduce from the 12 rule classes of the ticket table (top class of the tickets with a class: Disk 29.4%, Driver 23.8%, Battery 79.3%); only Battery is close. I cannot say which earlier scheme they come from; they should be replaced with the 41-type numbers, and Disk should say that its top type is the Spanish-note type.

**(h) Inputs dropped, 205 against 190** (`q6h_dropped_inputs.csv`, `q6h_dropped_by_reason_combination.csv`; `FRAME_V3B_INPUTS.csv`). Overlap. 190 columns are dropped (`FRAME_V3B.md` section 4). The four counts are not exclusive: exact copy 74, over 90% empty 55, constant 46, source empty in some weeks 30 = 205. Ten columns carry more than one of these four reasons (empty + constant + source-empty-weeks in 5 columns, empty + source-empty-weeks in 3, constant + source-empty-weeks in 1, empty + constant in 1), which adds 5 x 2 + 3 + 1 + 1 = 15 extra counts: 205 - 15 = 190. A fifth reason, "no input value for any row of some Saturday weeks", is on 13 columns and never alone. Exclusive split: exact copy 74, over 90% empty alone 41, constant alone 39, source empty in weeks alone 21, several reasons 15 (including 5 columns of "empty" plus the fifth reason) = 190.

**(i) Summaries per group** (`q6i_summaries_per_group.csv`). Ten distinct summaries exist (mean, min, max, std, first, last, delta, slope = trend, cusum, ndays; slope and trend are the same statistic in the code), but no group uses all ten:

| group | inputs kept | summaries used |
|---|---|---|
| CORE | 117 | 9: mean, min, max, std, first, last, delta, slope, cusum |
| EVENTS | 146 | 3: mean, max, last |
| NEW | 361 | 5: mean, max, last, trend, ndays |
| PRESENCE, PROFILE, HISTORY | 188, 63, 49 | none (flags, counts and facts, no summary) |

## 7. Leakage checks, one line each (from the code)

1. **Ranker training features, each training Saturday's own graph: yes.** Training queries carry the Saturday of the ticket's window (`compare_v1/kg.py:76-82`), scoring runs per day (`kgw.py:209`, `kgh.py:285` `Q.groupby("day")`) on a context of tickets resolved before that day (`kgw.py:69`, `kg_v2/context.py:20`), PageRank graph built for that day. Caveat not tested: the "unusual family" links come from mixed_v2 family scores against a percentile table of the training weeks (`ew/kg/query.py:25-34`), which on training Saturdays are in-sample; that can make the ranker over-trust them, not inflate validation.
2. **Text-neighbour baseline (B4): yes, only tickets resolved before each Saturday**: `past = inp.resolved < day` (`kg_v2/context.py:20`) and the vector search is given `before_day` (`context.py:64`); the fit refuses a ticket resolved on or after the day (`max_resolved` test, `algos/kg/popularity.py`).
3. **Triage: not guaranteed.** It reads short description + description (first 1,500 characters) from the ticket store (`improve/i1_data.py:36-45`); the store keeps one final record, so an edit made after opening cannot be seen. Closing fields (notes, code, group, cause) are excluded (`i1_data.py:1-9`). Residual risk stated in the file; a short-description-only run was not made.
4. **Normal values: display only.** The normal values come from the one-off read-only step 20-D (`DATA_DESCRIPTION_V1.md`: 50,000-PC sample, 43 days to 4 Sep, so they include validation weeks); the only code that reads them is the dashboard builder (`src/dashboard/build.py:17,787`). The "fleet value" beside a reason is a weighted median of the validation sample (`explain_v1/why.py:91`, `tiers_v1/reasons.py`). No model, graph or ranker input uses either.

## 8. Driver reinstall tickets per week

Tickets carrying the Driver issue, week of the Saturday window (`q8_driver_tickets_per_week.csv`, `q8_tickets_per_week_by_issue.csv`, `q8_top_models_driver.csv`). Total 1,229 in weeks 1-15. Hardware model from the registry. "Tower" = Dell Pro Tower Plus QBT1250, the model with most Driver tickets over the 15 weeks (261 tickets, 185 PCs, 21.2% of Driver tickets, 0.39% of fleet PCs).

| week | Saturday | Driver tickets | distinct PCs | Wi-Fi tickets | all 8 issues | top model that week (tickets) | on the tower model | share on the tower |
|---|---|---|---|---|---|---|---|---|
| 1 | 30 May | 34 | 33 | 22 | 388 | OptiPlex SFF 7020 (12) | 6 | 17.6% |
| 2 | 6 Jun | 47 | 44 | 28 | 458 | OptiPlex SFF 7020 (8) | 2 | 4.3% |
| 3 | 13 Jun | **144** | 136 | **178** | 539 | Latitude 7450 (25) | 5 | 3.5% |
| 4 | 20 Jun | **257** | 244 | **251** | 679 | Latitude 7420 (53) | 4 | 1.6% |
| 5 | 27 Jun | 81 | 79 | 66 | 367 | Latitude 7420 (21) | 6 | 7.4% |
| 6 | 4 Jul | 61 | 58 | 45 | 459 | OptiPlex SFF 7020 (7) | 6 | 9.8% |
| 7 | 11 Jul | 74 | 71 | 25 | 473 | Tower (16) | 16 | 21.6% |
| 8 | 18 Jul | 77 | 74 | 26 | 441 | Tower (20) | 20 | 26.0% |
| 9 | 25 Jul | 138 | 134 | 31 | 465 | Tower (79) | 79 | 57.2% |
| 10 | 1 Aug | 56 | 53 | 18 | 417 | Tower (28) | 28 | 50.0% |
| 11 | 8 Aug | 39 | 34 | 23 | 378 | OptiPlex SFF 7020 (9) | 3 | 7.7% |
| 12 | 15 Aug | 60 | 54 | 17 | 385 | Tower (29) | 29 | 48.3% |
| 13 | 22 Aug | 46 | 44 | 23 | 331 | Tower (16) | 16 | 34.8% |
| 14 | 29 Aug | 75 | 69 | 30 | 382 | Tower (38) | 38 | 50.7% |
| 15 | 5 Sep | 40 | 38 | 19 | 322 | ThinkPad T14s Gen 6 (6) | 3 | 7.5% |

Two separate things, so not one rollout event:
- **Weeks 3-4**: Driver 144 and 257 (most other weeks 34 to 81) and Wi-Fi 178 and 251 (other weeks 17 to 66) in the same two weeks, over many models (the top model holds 17% and 21%). Wi-Fi's 429 tickets in these two weeks are 53% of its 802 tickets of the 15 weeks, and Driver's 401 are 33% of 1,229. This looks like one fleet-wide event; it is entirely in the training weeks.
- **Tower model, weeks 7-10 and 12-14**: 22% to 57% of the week's Driver tickets on a model that is 0.39% of the fleet. Its Driver tickets carry the Live Caption language-pack notes (FT15 or FT25): 92% in training (172 tickets) and 96.5% in validation (89 tickets), against 0.5% and 6.1% on other models (`q8c_driver_fix_type_by_model.csv`). So Driver reinstall is partly one software install (Live Caption language pack) hitting one model, in both the training and the validation weeks.

What it does to the results (`q8b_driver_tickets_tower_model.csv`): of the 234 Driver tickets in the validation base, 87 are on the tower model and 79 of those are predicted at 1% (91%); the 147 on other models get 10 (6.8%). So 79 of the 341 tickets predicted at 1% (23%) and 86 of the 561 at 5% (15%) are the tower cluster; without them 262 of 1,259 (20.8%) at 1%, 475 of 1,259 (37.7%) at 5%. It is also why the current calibration puts 604 Driver slots at exactly 1.0 (item 2d): it learned the cluster from weeks 7-10. Whether a model that keys on a hardware model will still work after the rollout ends cannot be seen in these weeks.

## What I did not do or could not check

- The thesis text and tables 3.3, 4.1, 4.15 are not in the repository: I answered 6(b) and 6(c) from the project's own tables and said where a choice is yours.
- Nothing in the frozen design, the configs or the existing results was changed; item 2 only gives a recommendation.
- Item 2(b) changes both the training size and the calibration; the AUC row separates them but I did not fit a weeks-1-6 model with cross-fitted calibration.
- Item 3 has no telemetry-only model and no seed repeats; differences smaller than the seed spread of earlier steps (tens of tickets) should be read with that in mind.
- The unusual-family caveat in 7.1 and the edited-description risk in 7.3 are stated, not measured.
