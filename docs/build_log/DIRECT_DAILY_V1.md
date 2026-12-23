# direct_daily_v1: the direct architecture scored every day (build log)

Written 30 Oct 2026. Company data only: no PC names, serials, user names, ticket numbers or ticket text in this file, in `reports/direct_daily_v1/` or in the run index. Test weeks W37-W41 and live weeks W42-W43 were never scored and no reading dated after 6 Sep 2026 was opened; no freeze, no score-locked, no git, no tests, no gate, no `make audit`; no new data pulls; one heavy process at a time; free disk never under 32 GB (floor 20 GB).

Companions: `DIRECT_V1.md`, `FRAME_V3B.md`, `ALGORITHMS.md/.csv`, `PLUGIN_GUIDE.md`, `reports/direct_daily_v1/*.csv` (every table; the same tables for the all-weeks calibration are in `sensitivity_calibration_all_weeks/`), `reports/direct_daily_v1/tables.md`, `results/runs/index.csv` (6 new runs), `results/direct_daily_v1/recommended/` (validation scores of the recommended setup).

## 1. Answer in short

At the same number of alerts, scoring every day does **not** catch more tickets than the Saturday list.
- 1% of the scorable PCs per week: weekly A4 catches 210 tickets (177-244) of 1,127; the best daily setup (A4, 7-day window, no recent-change inputs) 207 (change -3, -22 to +15).
- 5%: the best daily setup (A4 + recent-change inputs, "soonest of 1/3/7") catches 358 (316-403) against 338 (297-380) weekly: +20 (-5 to +43). No daily setup differs from weekly with an interval that excludes zero at 5% in tickets; at 1% one (A4, 3-day) is lower (-20, -38 to -4); with the split budget every A3r daily setup is lower (-27 to -45, intervals below zero).
- Split budget: weekly A4 188, daily A4 7-day 188.
- By issue, daily gains Slow / unresponsive (+20 at 1%, +29 to +41 at 5%, intervals above zero) and loses Driver reinstall (-24 at 1%, -22 to -30 at 5%, intervals below zero): the two cancel.
- The recent-change inputs add nothing (daily with against without: -13 to +7 tickets over 24 comparisons, every interval contains zero; the out-of-fold ROC-AUC of the 7-day models is 0.891 / 0.889 with them against 0.892 / 0.891 without).
- Warning: weekly lists warn earlier on average (mean 3.25 days for A4 at 1%, 3.43 at 5%) than daily lists (2.5 to 3.0), because a daily list raises alerts nearer the ticket (30 to 70 tickets are caught the same day, against 11 to 17 weekly); the median is 3 days for all.
**Recommendation: keep the weekly Saturday list with the A4 inputs, a fleet list (one issue per PC), the 7-day horizon, calibration on the last four training weeks; do not take daily scoring, the 1- and 3-day windows, the split budget or the recent-change inputs into the following steps.** Section 7 gives the reasons and one alternative.

## 2. Step 0: the two additions from step 16

**(a) Wi-Fi inputs and the wireless flag.** Built for the weekly rows of frame_v3b (`src/ew/direct_daily/weekly_extra.py`): the 30 Wi-Fi inputs of `wireless_rows_daily` as an exception to the 90%-empty rule (5 of the 30 were dropped by the other rules: 1 constant, 4 exact copies, so 25 were kept; 96.4% empty in training rows, 96.9% in validation) and the PROFILE flag `pf_has_wireless_reading` (1 when the 43-day window holds a wireless day: 3.6% of training rows, 3.1% of validation rows). XGBoost keeps their missing values (`native_missing_prefixes: [nw_wifi__]`; the median imputer would have filled "no wireless day" with a typical wireless value). Step 16's weekly A3r and A4 were run once with them (runs `direct_daily_v1_weekly_A3r_wifi`, `_A4_wifi`). Decision rule, fixed before the runs were looked at: keep the inputs only if, for both sets, the tickets of Wi-Fi named in the top 3 go up and no other issue loses more than 2 tickets in the top 3 or the top 1. Result: Wi-Fi top 3 went from 41 to 40 (A3r) and from 35 to 29 (A4); in A3r Slow / unresponsive lost 4 in the top 1 (565 to 561). **Not kept.** The daily models do not use them. Table:

#### Step 0(a): weekly A3r and A4 with the 25 Wi-Fi inputs and the wireless flag (Wi-Fi) against step 16 (step16): tickets named correctly (each ticket once, under its first issue)

| input set | issue | scorable | top-3 step16 | top-3 Wi-Fi | change | top-1 step16 | top-1 Wi-Fi | change  | top-3 hours step16 | top-3 hours Wi-Fi |
|---|---|---|---|---|---|---|---|---|---|---|
| A3r | TOTAL | 1359 | 1162 | 1163 | +1 | 792 | 785 | -7 | 88,215 | 89,544 |
| A3r | Slow / unresponsive | 637 | 632 | 632 | +0 | 565 | 561 | -4 | 35,416 | 35,416 |
| A3r | Freezing / hanging | 101 | 74 | 75 | +1 | 42 | 41 | -1 | 26,495 | 27,696 |
| A3r | Crash / blue screen / restart | 75 | 35 | 37 | +2 | 1 | 0 | -1 | 9,364 | 9,554 |
| A3r | Boot / power | 77 | 17 | 15 | -2 | 2 | 2 | +0 | 1,680 | 1,398 |
| A3r | Disk space / storage | 166 | 137 | 137 | +0 | 126 | 125 | -1 | 6,616 | 6,616 |
| A3r | Driver reinstall | 225 | 214 | 215 | +1 | 51 | 51 | +0 | 4,354 | 4,666 |
| A3r | Wi-Fi | 57 | 41 | 40 | -1 | 3 | 3 | +0 | 4,071 | 3,978 |
| A3r | Battery / charger | 21 | 12 | 12 | +0 | 2 | 2 | +0 | 220 | 220 |
| A4 | TOTAL | 1359 | 1168 | 1165 | -3 | 781 | 779 | -2 | 87,718 | 87,762 |
| A4 | Slow / unresponsive | 637 | 632 | 632 | +0 | 557 | 557 | +0 | 35,416 | 35,416 |
| A4 | Freezing / hanging | 101 | 72 | 74 | +2 | 38 | 38 | +0 | 25,183 | 25,430 |
| A4 | Crash / blue screen / restart | 75 | 42 | 48 | +6 | 4 | 2 | -2 | 10,432 | 11,308 |
| A4 | Boot / power | 77 | 20 | 19 | -1 | 0 | 0 | +0 | 2,150 | 2,021 |
| A4 | Disk space / storage | 166 | 136 | 136 | +0 | 124 | 124 | +0 | 6,318 | 6,318 |
| A4 | Driver reinstall | 225 | 219 | 217 | -2 | 54 | 52 | -2 | 4,689 | 4,378 |
| A4 | Wi-Fi | 57 | 35 | 29 | -6 | 3 | 3 | +0 | 3,311 | 2,674 |
| A4 | Battery / charger | 21 | 12 | 10 | -2 | 1 | 3 | +2 | 220 | 218 |

Fleet flag, tickets caught / hours caught (the sampled validation frame of step 16):

| flag share | A3r step16 | A3r wifi | A4 step16 | A4 wifi |
|---|---|---|---|---|
| 0.1% | 61 / 606 h | 55 / 602 h | 52 / 216 h | 48 / 291 h |
| 0.5% | 174 / 1,997 h | 173 / 2,002 h | 181 / 2,672 h | 173 / 2,442 h |
| 1% | 235 / 4,267 h | 240 / 4,269 h | 257 / 5,455 h | 257 / 5,356 h |
| 2% | 282 / 6,802 h | 281 / 6,700 h | 337 / 10,998 h | 335 / 10,988 h |
| 5% | 391 / 11,110 h | 391 / 11,421 h | 427 / 16,094 h | 431 / 15,786 h |


**(b) Calibration.** The isotonic calibration was fitted on the out-of-fold training scores of all five folds (as in step 16) and on those of the last four training weeks (W28-W31), for the step-16 weekly A3r and A4 runs; applied to the validation scores. The last four weeks are closer to 1.0 overall (mean |ln(predicted / observed)| 0.374 against 0.460), mainly because of Wi-Fi (3.12 to 1.14 in A3r, 2.64 to 1.08 in A4); two issues get worse (Driver reinstall 1.80 to 2.00 in A3r and 1.80 to 4.13 in A4; Boot 1.36 to 1.62). **Used for the rest of the step: the last four training weeks.** Two consequences to keep in mind: the choice changes the order of issues within a PC, and with it the naming results (weekly A4: 1,168 tickets named in the top 3 with the calibration of step 16, 1,153 with this one; with the all-weeks calibration on the refitted models 1,169), and the tickets caught by the lists move by up to about 10 either way (sensitivity tables in `sensitivity_calibration_all_weeks/`; the conclusions do not change).

#### Step 0(b): mean predicted over observed, validation fleet (weights restore the whole-fleet rate)

| issue | A3r: all training weeks | A3r: last four weeks | A4: all training weeks | A4: last four weeks |
|---|---|---|---|---|
| Battery / charger | 1.72 | 1.34 | 1.58 | 1.38 |
| Boot / power | 1.36 | 1.62 | 1.34 | 1.57 |
| Crash / blue screen / restart | 1.52 | 1.46 | 1.53 | 1.48 |
| Disk space / storage | 1.43 | 1.28 | 1.42 | 1.30 |
| Driver reinstall | 1.80 | 2.00 | 1.80 | 4.13 |
| Freezing / hanging | 0.98 | 0.98 | 0.98 | 1.11 |
| Slow / unresponsive | 1.50 | 1.42 | 1.61 | 1.44 |
| Wi-Fi | 3.12 | 1.14 | 2.64 | 1.08 |

Mean |ln(predicted/observed)| over issues and the two input sets: all training weeks (W22-W31): 0.460; last four training weeks (W28-W31): 0.374. Chosen: last four training weeks (W28-W31).


10-bin reliability, A3r, calibration on all training weeks (W22-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | 0.03 | 0.37 | 0.66 | n/a | n/a | 1.63 | n/a |
| 2 | n/a | n/a | n/a | n/a | n/a | n/a | 1.30 | 0.69 |
| 3 | n/a | n/a | n/a | 1.27 | n/a | 0.87 | 1.49 | n/a |
| 4 | n/a | n/a | 1.42 | 1.35 | 1.30 | 0.66 | 2.71 | 0.69 |
| 5 | n/a | 0.87 | 1.12 | 1.26 | 2.93 | 0.92 | 1.59 | 0.34 |
| 6 | 0.31 | 1.54 | 0.81 | 1.68 | 1.32 | 1.00 | 1.36 | n/a |
| 7 | 0.25 | 2.07 | 1.03 | 0.78 | 4.31 | 0.66 | 2.51 | 1.60 |
| 8 | n/a | 1.09 | 2.72 | 0.48 | 2.63 | 0.80 | 2.11 | 2.35 |
| 9 | 1.97 | 2.30 | 1.77 | 1.34 | 3.68 | 1.40 | 1.53 | 3.30 |
| 10 | 1.72 | 1.09 | 1.47 | 1.56 | 1.37 | 1.19 | 1.39 | 3.65 |

10-bin reliability, A3r, calibration on last four training weeks (W28-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | 0.00 | 0.85 | 0.62 | n/a | n/a | 1.30 | n/a |
| 2 | n/a | n/a | n/a | n/a | n/a | n/a | 1.04 | 0.59 |
| 3 | n/a | n/a | n/a | 1.85 | n/a | 0.90 | 1.16 | n/a |
| 4 | n/a | n/a | 1.02 | 2.28 | n/a | 0.71 | 2.10 | 0.59 |
| 5 | n/a | 0.89 | 0.87 | 2.50 | 1.07 | 0.60 | 1.82 | 0.30 |
| 6 | 0.14 | 2.10 | 1.38 | 1.00 | 1.35 | 1.12 | 1.16 | n/a |
| 7 | 0.32 | 2.55 | 0.83 | 0.75 | 1.67 | 0.61 | 2.48 | 0.73 |
| 8 | 1.10 | 1.31 | 3.19 | 0.68 | 1.65 | 0.73 | 2.35 | 1.42 |
| 9 | 1.77 | 1.94 | 1.43 | 1.16 | 1.64 | 1.51 | 1.51 | 1.05 |
| 10 | 1.49 | 1.45 | 1.47 | 1.33 | 2.11 | 1.38 | 1.28 | 1.19 |

10-bin reliability, A4, calibration on all training weeks (W22-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | n/a | 0.29 | 0.90 | n/a | n/a | 1.60 | n/a |
| 2 | n/a | 0.01 | n/a | n/a | n/a | n/a | 1.39 | 0.71 |
| 3 | n/a | n/a | n/a | 1.56 | n/a | 0.81 | 1.29 | 0.71 |
| 4 | n/a | 1.66 | 2.57 | 1.17 | 2.08 | 0.61 | 2.60 | n/a |
| 5 | n/a | n/a | 0.70 | 2.24 | 2.39 | 0.88 | 1.68 | n/a |
| 6 | n/a | 1.57 | 0.64 | 0.67 | 1.24 | 0.49 | 1.59 | 0.65 |
| 7 | 0.32 | 1.50 | 1.50 | 0.84 | 2.15 | 1.02 | 2.57 | 1.20 |
| 8 | 3.44 | 1.25 | 2.51 | 0.85 | 2.98 | 0.96 | 1.82 | 1.83 |
| 9 | 1.89 | 1.60 | 1.79 | 0.94 | 4.60 | 1.19 | 1.79 | 3.11 |
| 10 | 1.60 | 1.17 | 1.55 | 1.56 | 1.33 | 1.34 | 1.51 | 2.88 |

10-bin reliability, A4, calibration on last four training weeks (W28-W31): predicted / observed in each decile of the predicted probability (bin 1 lowest). Predicted and observed rates per bin: step0_calibration_reliability.csv

| bin | Battery / charger | Boot / power | Crash / blue screen / restart | Disk space / storage | Driver reinstall | Freezing / hanging | Slow / unresponsive | Wi-Fi |
|---|---|---|---|---|---|---|---|---|
| 1 | n/a | n/a | 0.70 | 0.62 | n/a | n/a | 4.22 | n/a |
| 2 | n/a | 0.00 | n/a | n/a | n/a | 2.78 | 0.77 | 0.65 |
| 3 | n/a | n/a | n/a | 4.01 | n/a | 1.55 | 1.23 | 0.65 |
| 4 | n/a | n/a | 0.98 | 1.17 | n/a | 0.49 | 1.85 | n/a |
| 5 | n/a | 1.41 | 0.80 | 1.56 | 0.50 | 0.59 | 1.60 | n/a |
| 6 | n/a | 2.90 | 0.69 | 0.94 | n/a | 0.53 | 1.50 | 0.74 |
| 7 | 0.22 | 1.69 | 1.27 | 1.56 | 1.46 | 0.79 | 2.08 | 0.32 |
| 8 | n/a | 1.32 | 2.05 | 0.57 | 1.29 | 0.92 | 1.84 | 1.06 |
| 9 | 3.06 | 1.56 | 1.78 | 1.31 | 2.03 | 1.55 | 1.79 | 1.16 |
| 10 | 1.42 | 1.57 | 1.49 | 1.36 | 4.76 | 1.82 | 1.29 | 1.07 |

## 3. What was built

| piece | where |
|---|---|
| numba kernels: the frame's window summaries (CORE 9, EVENTS 3, NEW 5) and the recent-change inputs for any (PC, day) pair; they reproduce the 924 kept frame inputs (checked on 4,000 validation rows: 0 columns differ at a tolerance of 1e-3, and on 1,500 rows at 1e-5) | `src/ew/direct_daily/kernels.py`, `features.py` |
| scorable PC-days, labels of three windows, training rows | `eligible.py` |
| training matrix, 24 models per family, out-of-fold folds, isotonic calibration | `train_matrix.py`, `train.py`, `run.py` |
| scoring of every scorable PC on every validation day | `score.py` |
| alert simulator, measures, tables | `alerts.py`, `measures.py`, `report.py`, `render.py`, `finalize.py` |
| experiments (4 daily + 2 weekly Wi-Fi) | `configs/experiments/direct_daily_v1_*.yaml`; input sets `A3r_RC`, `A4_RC`, `A3r_wifi`, `A4_wifi` in `configs/input_sets.yaml` |
| contest registration | `configs/contests/direct_daily_v1.yaml` and the same eight registration points as step 16 (originals in `_archive/registration_2026-10-30_before_direct_daily_v1/`) |
| commands | `python -m ew.run --experiment direct_daily_v1_daily_<A3r_rc|A4_rc|A3r_base|A4_base>`, `python -m ew.direct_daily weekly|score|report` |

The XGBoost plug-in class got native missing values for named columns and a `prepare` / `booster` interface (it reproduces the stored step-16 scores exactly; the weekly refit gave a difference of 0.0).

## 4. Rows built

**Training rows** (alert days 25 May to 2 Aug = W22-W31, 70 days). Scorable PC-days (a registry PC with 7 or more days with readings in the 43 days before the alert day): 20,081,490. Cases (a ticket of any of the 8 issues opened in [d, d+7), counted only up to 2 Aug so that no validation ticket chooses a training row): **22,763 PC-days**. Healthy: 20,033,815; PC-days whose only tickets in the 7 days are of the excluded device issues are neither (24,912). Healthy rows matched on the same day and the same number of days with readings, weighted by healthy PC-days / rows kept in the stratum so that the weights restore the whole-fleet rate.

**20 healthy per case is too many here; 5 were used.** 22,763 cases x 21 = about 478,000 rows. One case PC-day is followed by near copies of itself (the same PC on the next days is another case row with nearly the same inputs), so extra healthy rows add run time and not information: a model fit takes about 10 s on 136,578 rows and 24 models x 6 fits x 4 families had to be fitted. 5 per case gave **136,578 rows** (22,763 case rows and 113,815 healthy rows representing 19.4 million PC-days).

Rows per window. The rows are the same for the three windows; a model of window w is fitted on the rows with day + w <= 3 Aug (purge: its labels never reach into the validation days), and the positives are the rows with a ticket of the issue in [d, d+w):

| window | rows fitted | rows with a ticket of any issue | Slow | Freezing | Crash | Boot | Disk | Driver | Wi-Fi | Battery |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 day | 136,578 | 3,476 | 1,598 | 276 | 277 | 223 | 379 | 856 | 581 | 59 |
| 3 days | 136,350 | 10,167 | 4,664 | 806 | 815 | 659 | 1,117 | 2,509 | 1,719 | 177 |
| 7 days | 132,390 | 22,065 | 10,134 | 1,724 | 1,771 | 1,467 | 2,443 | 5,451 | 3,846 | 380 |

**Inputs.** The 924 kept inputs of frame_v3b (CORE 117, EVENTS 146, NEW 361, PRESENCE 188, PROFILE 63, HISTORY 49) computed for every alert day, plus **294 recent-change inputs** (98 readings x 3 windows: every CORE and kept NEW reading; the mean of the last 1, 3 and 7 days of the 43-day window minus the PC's median, divided by its median absolute deviation, missing with fewer than 7 days of values). Input rules for them: 20 over 90% empty and 13 constant were dropped, **261 kept** (`results/direct_daily_v1/train/rc_decisions.csv`). Where the median absolute deviation is 0 (a flat series, common for event counts) the scale is the mean absolute deviation, and where that is 0 too the scale is 1 (raw units), so that a spike on a flat series stays visible; this goes beyond the brief. Input sets: A3r 687, A4 924, A3r + RC 948, A4 + RC 1,185.

**Validation rows scored:** every scorable PC on every day of 3 Aug to 6 Sep: **10,113,677 PC-days** (about 289,000 a day; 300,618 distinct PCs). Only the raw scores were kept, in chunks of 30,000 PCs, and the whole daily matrix was never written to disk; the score store (3.8 GB) was deleted after the report.

## 5. Method of the comparison

Weekly baseline: the step-16 weekly models (A3r, A4; the same setting, seed, training rows and labels), **refitted on inputs built by the same kernel code** as the daily models. Reason: scored on the frame builder's inputs they reproduce step 16 exactly, but on the kernel inputs 18% of the validation rows moved a little (mean absolute difference of a score 0.0009, largest 0.07) because a window mean accumulated in float64 instead of float32 can fall on the other side of a tree threshold; fitting both families on one input code keeps the comparison to cadence only. The refitted weekly models name 1,153 (A4) and 1,166 (A3r) of 1,359 tickets in the top 3 under this step's calibration, against 1,168 and 1,162 published. They score the five Saturdays of the full fleet (about 289,000 PCs each), not the sample of step 16.

Alerts: an alert is a (PC, issue, day); it stays open 7 days (the day and the six after) and is not raised again while open; a PC is never offered an issue it already has a ticket open for. Budget = new alerts per week, the same as the weekly list: 1% or 5% of the scorable PCs of the week's Saturday (fleet list: one issue per PC, the highest calibrated probability; a PC with an open alert is not a candidate), 14,460 and 72,305 alerts over the five weeks, or the split budget (1% shared by training tickets, at least 0.05% each: Slow 0.368%, Freezing 0.072%, Crash 0.067%, Boot 0.062%, Disk 0.093%, Driver 0.168%, Wi-Fi 0.119%, Battery 0.050% of the PCs; one list per issue; 14,459 alerts). The weekly list raises its alerts on Saturday; a daily list spreads the same number evenly over Monday to Sunday. Windows: a list ranked by the 1-day, 3-day or 7-day score, or "soonest": the lists of the three windows are merged in turn (1, 3, 7) so that a PC-issue is raised when it is within the budget of any window, without exceeding the budget. 54 setups: 4 families x 4 window rules x 3 budgets, and 2 weekly x 3 budgets.

Tickets: the 8 issues, each counted once under its first issue (as in Tables 1 of steps 15 and 16). A ticket is **caught** when an alert of the same PC and one of its issues is open the day it is opened. Universe: scorable tickets (the PC has a frame row on the ticket's Saturday, as in step 16) opened **9 Aug to 6 Sep** (29 days): **1,127 tickets, 97,586 hours**. Every one of them has the 7 alert days before it inside the scored range, for the daily lists and for the weekly list; alerts raised outside that range lose the same share of their window in both (17% of the alert-days for the weekly list, 17% for the daily lists), so the comparison is not tilted by the edges. Table 4 uses tickets opened 22 Aug to 6 Sep (560 tickets) so that 14 alert days precede each. Hours = resolved minus opened, no cap; a ticket with no resolved time has no hours. Intervals: 1,000 resamples of PCs, paired for differences. Naming (top 3 and top 1) is Saturday-aligned: the scores of the Saturday of the ticket's week, the 1,359 scorable tickets of step 16 (the daily models score every Saturday too).

## 6. Results

### 6.1 Which setup catches most

| budget | most tickets caught | weekly A4 | difference (interval) |
|---|---|---|---|
| 1% | weekly A4: 210 (best daily: A4 7-day without recent-change, 207) | 210 | -3 (-22 to +15) |
| 5% | daily A4 + recent-change, soonest: 358 (A4 without them, soonest: 353; A4 3-day: 349 to 350) | 338 | +20 (-5 to +43) |
| split | weekly A4 and daily A4 7-day without recent-change: 188 | 188 | 0 (-17 to +17) |

With A3r (no ticket history) the weekly list catches 187 (1%), 309 (5%) and 180 (split); the best daily setups 189, 313 and 153.



### Table 1, totals, 1% of the scorable PCs per week (fleet list)


| setup | alerts | tickets caught | share of tickets | weekly | change | hours caught | weekly hours | hours change | caught per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|---|
| daily A3r + recent-change, 1-day | 14,460 | 181 (152-213) | 16.1% | 187 | -6 (-20 to +8) | 3,973 | 3,467 | +506 (-499 to +1,731) | 12.5 |
| daily A3r + recent-change, 3-day | 14,460 | 179 (149-211) | 15.9% | 187 | -8 (-21 to +4) | 4,271 | 3,467 | +804 (+170 to +1,593) | 12.4 |
| daily A3r + recent-change, 7-day | 14,460 | 183 (153-216) | 16.2% | 187 | -4 (-18 to +9) | 3,092 | 3,467 | -375 (-1,942 to +1,777) | 12.7 |
| daily A3r + recent-change, soonest of 1/3/7 | 14,460 | 189 (157-222) | 16.8% | 187 | +2 (-11 to +14) | 4,014 | 3,467 | +547 (-485 to +1,780) | 13.1 |
| daily A4 + recent-change, 1-day | 14,460 | 202 (171-236) | 17.9% | 210 | -8 (-29 to +12) | 5,304 | 4,296 | +1,008 (-107 to +2,404) | 14.0 |
| daily A4 + recent-change, 3-day | 14,460 | 197 (165-230) | 17.5% | 210 | -13 (-33 to +6) | 5,051 | 4,296 | +755 (-233 to +1,933) | 13.6 |
| daily A4 + recent-change, 7-day | 14,460 | 199 (167-232) | 17.7% | 210 | -11 (-30 to +7) | 4,125 | 4,296 | -171 (-660 to +314) | 13.8 |
| daily A4 + recent-change, soonest of 1/3/7 | 14,460 | 204 (173-238) | 18.1% | 210 | -6 (-26 to +13) | 5,292 | 4,296 | +996 (-175 to +2,549) | 14.1 |
| daily A3r, 1-day | 14,460 | 178 (149-209) | 15.8% | 187 | -9 (-23 to +4) | 3,684 | 3,467 | +217 (-1,158 to +1,600) | 12.3 |
| daily A3r, 3-day | 14,460 | 178 (148-210) | 15.8% | 187 | -9 (-22 to +3) | 3,068 | 3,467 | -399 (-1,431 to +364) | 12.3 |
| daily A3r, 7-day | 14,460 | 184 (154-217) | 16.3% | 187 | -3 (-15 to +8) | 2,834 | 3,467 | -633 (-1,723 to +204) | 12.7 |
| daily A3r, soonest of 1/3/7 | 14,460 | 186 (156-218) | 16.5% | 187 | -1 (-14 to +12) | 2,668 | 3,467 | -799 (-1,971 to +128) | 12.9 |
| daily A4, 1-day | 14,460 | 199 (166-233) | 17.7% | 210 | -11 (-31 to +7) | 4,903 | 4,296 | +608 (-294 to +1,491) | 13.8 |
| daily A4, 3-day | 14,460 | 190 (160-221) | 16.9% | 210 | -20 (-38 to -4) | 4,882 | 4,296 | +586 (-314 to +1,812) | 13.1 |
| daily A4, 7-day | 14,460 | 207 (174-239) | 18.4% | 210 | -3 (-22 to +15) | 4,051 | 4,296 | -244 (-738 to +150) | 14.3 |
| daily A4, soonest of 1/3/7 | 14,460 | 205 (173-239) | 18.2% | 210 | -5 (-23 to +13) | 5,280 | 4,296 | +984 (+7 to +2,234) | 14.2 |
| weekly A3r | 14,460 | 187 (156-219) | 16.6% | n/a |  | 3,467 | n/a |  | 12.9 |
| weekly A4 | 14,460 | 210 (177-244) | 18.6% | n/a |  | 4,296 | n/a |  | 14.5 |

### Table 1, totals, 5% of the scorable PCs per week (fleet list)


| setup | alerts | tickets caught | share of tickets | weekly | change | hours caught | weekly hours | hours change | caught per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|---|
| daily A3r + recent-change, 1-day | 72,305 | 294 (256-333) | 26.1% | 309 | -15 (-38 to +4) | 7,685 | 9,755 | -2,070 (-4,752 to +10) | 4.1 |
| daily A3r + recent-change, 3-day | 72,305 | 304 (263-344) | 27.0% | 309 | -5 (-24 to +13) | 10,215 | 9,755 | +460 (-459 to +1,473) | 4.2 |
| daily A3r + recent-change, 7-day | 72,305 | 313 (275-354) | 27.8% | 309 | +4 (-16 to +23) | 9,077 | 9,755 | -678 (-1,936 to +383) | 4.3 |
| daily A3r + recent-change, soonest of 1/3/7 | 72,305 | 305 (266-345) | 27.1% | 309 | -4 (-26 to +16) | 9,067 | 9,755 | -688 (-1,935 to +260) | 4.2 |
| daily A4 + recent-change, 1-day | 72,305 | 331 (292-372) | 29.4% | 338 | -7 (-32 to +18) | 11,415 | 11,568 | -153 (-3,711 to +2,685) | 4.6 |
| daily A4 + recent-change, 3-day | 72,305 | 350 (309-392) | 31.1% | 338 | +12 (-15 to +35) | 11,557 | 11,568 | -12 (-3,485 to +2,698) | 4.8 |
| daily A4 + recent-change, 7-day | 72,305 | 340 (300-383) | 30.2% | 338 | +2 (-23 to +26) | 10,970 | 11,568 | -598 (-3,972 to +1,880) | 4.7 |
| daily A4 + recent-change, soonest of 1/3/7 | 72,305 | 358 (316-403) | 31.8% | 338 | +20 (-5 to +43) | 12,163 | 11,568 | +595 (-2,979 to +3,551) | 5.0 |
| daily A3r, 1-day | 72,305 | 288 (251-327) | 25.6% | 309 | -21 (-45 to +1) | 8,809 | 9,755 | -946 (-3,512 to +1,437) | 4.0 |
| daily A3r, 3-day | 72,305 | 305 (266-346) | 27.1% | 309 | -4 (-23 to +13) | 9,212 | 9,755 | -544 (-1,883 to +604) | 4.2 |
| daily A3r, 7-day | 72,305 | 309 (271-351) | 27.4% | 309 | +0 (-19 to +17) | 9,321 | 9,755 | -434 (-1,346 to +385) | 4.3 |
| daily A3r, soonest of 1/3/7 | 72,305 | 307 (268-346) | 27.2% | 309 | -2 (-23 to +17) | 9,672 | 9,755 | -83 (-1,128 to +847) | 4.2 |
| daily A4, 1-day | 72,305 | 336 (296-377) | 29.8% | 338 | -2 (-27 to +21) | 12,258 | 11,568 | +690 (-3,154 to +4,129) | 4.6 |
| daily A4, 3-day | 72,305 | 349 (308-391) | 31.0% | 338 | +11 (-12 to +35) | 13,365 | 11,568 | +1,797 (-840 to +4,265) | 4.8 |
| daily A4, 7-day | 72,305 | 348 (307-392) | 30.9% | 338 | +10 (-14 to +35) | 11,339 | 11,568 | -229 (-3,027 to +1,614) | 4.8 |
| daily A4, soonest of 1/3/7 | 72,305 | 353 (312-395) | 31.3% | 338 | +15 (-9 to +38) | 11,089 | 11,568 | -479 (-3,864 to +1,824) | 4.9 |
| weekly A3r | 72,305 | 309 (273-349) | 27.4% | n/a |  | 9,755 | n/a |  | 4.3 |
| weekly A4 | 72,305 | 338 (297-380) | 30.0% | n/a |  | 11,568 | n/a |  | 4.7 |

### Table 1, totals, split budget (1% in total, shared by issue)


| setup | alerts | tickets caught | share of tickets | weekly | change | hours caught | weekly hours | hours change | caught per 1,000 alerts |
|---|---|---|---|---|---|---|---|---|---|
| daily A3r + recent-change, 1-day | 14,459 | 135 (108-164) | 12.0% | 180 | -45 (-66 to -26) | 1,935 | 2,748 | -814 (-3,677 to +1,372) | 9.3 |
| daily A3r + recent-change, 3-day | 14,459 | 147 (118-176) | 13.0% | 180 | -33 (-53 to -14) | 1,453 | 2,748 | -1,296 (-4,118 to +362) | 10.2 |
| daily A3r + recent-change, 7-day | 14,459 | 141 (113-170) | 12.5% | 180 | -39 (-60 to -21) | 1,360 | 2,748 | -1,388 (-4,168 to +227) | 9.8 |
| daily A3r + recent-change, soonest of 1/3/7 | 14,459 | 144 (116-173) | 12.8% | 180 | -36 (-57 to -17) | 2,091 | 2,748 | -657 (-3,550 to +1,436) | 10.0 |
| daily A4 + recent-change, 1-day | 14,459 | 155 (126-185) | 13.8% | 188 | -33 (-56 to -11) | 4,910 | 2,417 | +2,493 (-427 to +6,019) | 10.7 |
| daily A4 + recent-change, 3-day | 14,459 | 184 (152-216) | 16.3% | 188 | -4 (-22 to +14) | 4,842 | 2,417 | +2,424 (+361 to +5,434) | 12.7 |
| daily A4 + recent-change, 7-day | 14,459 | 187 (154-222) | 16.6% | 188 | -1 (-17 to +17) | 3,413 | 2,417 | +996 (-667 to +2,640) | 12.9 |
| daily A4 + recent-change, soonest of 1/3/7 | 14,459 | 187 (154-221) | 16.6% | 188 | -1 (-19 to +19) | 5,411 | 2,417 | +2,994 (+231 to +6,573) | 12.9 |
| daily A3r, 1-day | 14,459 | 135 (108-164) | 12.0% | 180 | -45 (-67 to -26) | 1,640 | 2,748 | -1,108 (-3,935 to +946) | 9.3 |
| daily A3r, 3-day | 14,459 | 144 (116-173) | 12.8% | 180 | -36 (-56 to -17) | 1,519 | 2,748 | -1,229 (-4,021 to +586) | 10.0 |
| daily A3r, 7-day | 14,459 | 143 (116-174) | 12.7% | 180 | -37 (-56 to -20) | 1,499 | 2,748 | -1,249 (-4,067 to +441) | 9.9 |
| daily A3r, soonest of 1/3/7 | 14,459 | 153 (123-183) | 13.6% | 180 | -27 (-46 to -10) | 2,070 | 2,748 | -678 (-3,543 to +1,395) | 10.6 |
| daily A4, 1-day | 14,459 | 168 (138-201) | 14.9% | 188 | -20 (-37 to -2) | 3,667 | 2,417 | +1,250 (-1,271 to +4,307) | 11.6 |
| daily A4, 3-day | 14,459 | 180 (149-212) | 16.0% | 188 | -8 (-24 to +8) | 3,828 | 2,417 | +1,411 (+177 to +3,058) | 12.4 |
| daily A4, 7-day | 14,459 | 188 (157-222) | 16.7% | 188 | +0 (-17 to +17) | 2,720 | 2,417 | +302 (-1,646 to +2,132) | 13.0 |
| daily A4, soonest of 1/3/7 | 14,459 | 185 (152-218) | 16.4% | 188 | -3 (-18 to +13) | 4,351 | 2,417 | +1,933 (-382 to +5,050) | 12.8 |
| weekly A3r | 14,459 | 180 (146-216) | 16.0% | n/a |  | 2,748 | n/a |  | 12.4 |
| weekly A4 | 14,459 | 188 (153-224) | 16.7% | n/a |  | 2,417 | n/a |  | 13.0 |

### Table 1 per issue, 1% of the scorable PCs per week (fleet list)


**weekly A4**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 210 (177-244) |  |  | 4,296 |  | 14.5 |
| Slow / unresponsive | 505 | 112 (90-135) |  |  | 1,971 |  | 14.5 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  |  | 0 |  | n/a |
| Boot / power | 73 | 0 (0-0) |  |  | 0 |  | n/a |
| Disk space / storage | 143 | 66 (48-86) |  |  | 2,312 |  | 14.3 |
| Driver reinstall | 190 | 32 (20-45) |  |  | 13 |  | 15.5 |
| Wi-Fi | 45 | 0 (0-0) |  |  | 0 |  | n/a |
| Battery / charger | 19 | 0 (0-0) |  |  | 0 |  | n/a |

**daily A4, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 207 (174-239) | 210 | -3 (-22 to +15) | 4,051 | 4,296 | 14.3 |
| Slow / unresponsive | 505 | 132 (106-159) | 112 | +20 (+8 to +33) | 1,845 | 1,971 | 15.4 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 1 (0-3) | 0 | +1 (+0 to +3) | 0 | 0 | 2.2 |
| Disk space / storage | 143 | 66 (49-85) | 66 | +0 (-6 to +6) | 2,203 | 2,312 | 15.8 |
| Driver reinstall | 190 | 8 (3-15) | 32 | -24 (-37 to -12) | 3 | 13 | 11.9 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A4 + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 199 (167-232) | 210 | -11 (-30 to +7) | 4,125 | 4,296 | 13.8 |
| Slow / unresponsive | 505 | 132 (105-160) | 112 | +20 (+7 to +33) | 1,964 | 1,971 | 13.6 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 62 (46-80) | 66 | -4 (-11 to +3) | 2,159 | 2,312 | 17.5 |
| Driver reinstall | 190 | 5 (1-11) | 32 | -27 (-40 to -15) | 2 | 13 | 9.6 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A4 + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 204 (173-238) | 210 | -6 (-26 to +13) | 5,292 | 4,296 | 14.1 |
| Slow / unresponsive | 505 | 136 (108-163) | 112 | +24 (+9 to +38) | 3,038 | 1,971 | 14.6 |
| Freezing / hanging | 90 | 1 (0-3) | 0 | +1 (+0 to +3) | 15 | 0 | 1.7 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 66 (50-85) | 66 | +0 (-5 to +6) | 2,238 | 2,312 | 17.1 |
| Driver reinstall | 190 | 1 (0-3) | 32 | -31 (-44 to -20) | 0 | 13 | 3.8 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**weekly A3r**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 187 (156-219) |  |  | 3,467 |  | 12.9 |
| Slow / unresponsive | 505 | 102 (80-125) |  |  | 318 |  | 16.3 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | n/a |
| Crash / blue screen / restart | 62 | 0 (0-0) |  |  | 0 |  | n/a |
| Boot / power | 73 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Disk space / storage | 143 | 72 (54-92) |  |  | 3,143 |  | 11.3 |
| Driver reinstall | 190 | 13 (6-21) |  |  | 6 |  | 9.7 |
| Wi-Fi | 45 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  |  | 0 |  | n/a |

**daily A3r + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 183 (153-216) | 187 | -4 (-18 to +9) | 3,092 | 3,467 | 12.7 |
| Slow / unresponsive | 505 | 115 (92-141) | 102 | +13 (+4 to +22) | 990 | 318 | 14.1 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 67 (50-87) | 72 | -5 (-11 to +1) | 2,102 | 3,143 | 12.8 |
| Driver reinstall | 190 | 1 (0-3) | 13 | -12 (-20 to -5) | 0 | 6 | 2.2 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A3r + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 189 (157-222) | 187 | +2 (-11 to +14) | 4,014 | 3,467 | 13.1 |
| Slow / unresponsive | 505 | 113 (90-139) | 102 | +11 (+4 to +19) | 816 | 318 | 16.0 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 1 (0-3) | 0 | +1 (+0 to +3) | 0 | 0 | 1.7 |
| Disk space / storage | 143 | 73 (55-92) | 72 | +1 (-6 to +9) | 3,198 | 3,143 | 12.2 |
| Driver reinstall | 190 | 2 (0-5) | 13 | -11 (-19 to -4) | 0 | 6 | 15.3 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | n/a |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

### Table 1 per issue, 5% of the scorable PCs per week (fleet list)


**weekly A4**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 338 (297-380) |  |  | 11,568 |  | 4.7 |
| Slow / unresponsive | 505 | 200 (171-234) |  |  | 6,947 |  | 4.7 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  |  | 0 |  | n/a |
| Boot / power | 73 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Disk space / storage | 143 | 91 (71-114) |  |  | 3,735 |  | 6.2 |
| Driver reinstall | 190 | 47 (33-64) |  |  | 886 |  | 3.7 |
| Wi-Fi | 45 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  |  | 0 |  | 0.0 |

**daily A4, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 348 (307-392) | 338 | +10 (-14 to +35) | 11,339 | 11,568 | 4.8 |
| Slow / unresponsive | 505 | 232 (199-268) | 200 | +32 (+12 to +50) | 6,550 | 6,947 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | 0 | +2 (+0 to +5) | 80 | 0 | 1.5 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 7 (2-13) | 0 | +7 (+2 to +13) | 276 | 0 | 0.8 |
| Disk space / storage | 143 | 88 (68-110) | 91 | -3 (-8 to +2) | 3,738 | 3,735 | 7.0 |
| Driver reinstall | 190 | 17 (8-27) | 47 | -30 (-44 to -16) | 694 | 886 | 4.0 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 2 (0-5) | 0 | +2 (+0 to +5) | 1 | 0 | 1.6 |

**daily A4 + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 340 (300-383) | 338 | +2 (-23 to +26) | 10,970 | 11,568 | 4.7 |
| Slow / unresponsive | 505 | 229 (195-265) | 200 | +29 (+11 to +46) | 6,941 | 6,947 | 5.3 |
| Freezing / hanging | 90 | 2 (0-5) | 0 | +2 (+0 to +5) | 80 | 0 | 1.4 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 5 (1-10) | 0 | +5 (+1 to +10) | 276 | 0 | 0.6 |
| Disk space / storage | 143 | 87 (68-108) | 91 | -4 (-10 to +1) | 3,645 | 3,735 | 6.6 |
| Driver reinstall | 190 | 17 (9-26) | 47 | -30 (-46 to -15) | 28 | 886 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A4 + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 358 (316-403) | 338 | +20 (-5 to +43) | 12,163 | 11,568 | 5.0 |
| Slow / unresponsive | 505 | 241 (206-279) | 200 | +41 (+23 to +58) | 8,081 | 6,947 | 5.5 |
| Freezing / hanging | 90 | 1 (0-3) | 0 | +1 (+0 to +3) | 15 | 0 | 0.9 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 0 | +1 (+0 to +3) | 46 | 0 | 0.7 |
| Boot / power | 73 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 90 (70-112) | 91 | -1 (-7 to +4) | 3,808 | 3,735 | 5.3 |
| Driver reinstall | 190 | 25 (16-36) | 47 | -22 (-37 to -8) | 213 | 886 | 3.2 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**weekly A3r**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 309 (273-349) |  |  | 9,755 |  | 4.3 |
| Slow / unresponsive | 505 | 201 (172-233) |  |  | 5,644 |  | 3.8 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  |  | 0 |  | n/a |
| Boot / power | 73 | 1 (0-3) |  |  | 0 |  | 1.2 |
| Disk space / storage | 143 | 87 (68-108) |  |  | 4,100 |  | 6.4 |
| Driver reinstall | 190 | 20 (10-30) |  |  | 10 |  | 4.6 |
| Wi-Fi | 45 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  |  | 0 |  | n/a |

**daily A3r + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 313 (275-354) | 309 | +4 (-16 to +23) | 9,077 | 9,755 | 4.3 |
| Slow / unresponsive | 505 | 208 (176-243) | 201 | +7 (-8 to +21) | 4,916 | 5,644 | 4.5 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 0 | +1 (+0 to +3) | 0 | 0 | 2.3 |
| Boot / power | 73 | 7 (3-13) | 1 | +6 (+2 to +11) | 150 | 0 | 0.9 |
| Disk space / storage | 143 | 88 (68-110) | 87 | +1 (-5 to +8) | 4,009 | 4,100 | 7.0 |
| Driver reinstall | 190 | 9 (3-17) | 20 | -11 (-21 to -1) | 2 | 10 | 1.6 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A3r + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 305 (266-345) | 309 | -4 (-26 to +16) | 9,067 | 9,755 | 4.2 |
| Slow / unresponsive | 505 | 193 (162-225) | 201 | -8 (-25 to +8) | 4,739 | 5,644 | 5.5 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 0 | +1 (+0 to +3) | 0 | 0 | 2.8 |
| Boot / power | 73 | 5 (1-10) | 1 | +4 (+0 to +10) | 150 | 0 | 0.8 |
| Disk space / storage | 143 | 88 (68-110) | 87 | +1 (-6 to +9) | 4,168 | 4,100 | 5.7 |
| Driver reinstall | 190 | 16 (8-25) | 20 | -4 (-13 to +5) | 8 | 10 | 1.3 |
| Wi-Fi | 45 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Battery / charger | 19 | 2 (0-5) | 0 | +2 (+0 to +5) | 1 | 0 | 2.2 |

### Table 1 per issue, split budget (1% in total, shared by issue)


**weekly A4**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 188 (153-224) |  |  | 2,417 |  | 13.0 |
| Slow / unresponsive | 505 | 100 (76-124) |  |  | 1,086 |  | 18.8 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Crash / blue screen / restart | 62 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Boot / power | 73 | 1 (0-3) |  |  | 0 |  | 1.1 |
| Disk space / storage | 143 | 43 (28-59) |  |  | 1,314 |  | 31.8 |
| Driver reinstall | 190 | 44 (30-62) |  |  | 16 |  | 18.2 |
| Wi-Fi | 45 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Battery / charger | 19 | 0 (0-0) |  |  | 0 |  | 0.0 |

**daily A4, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 188 (157-222) | 188 | +0 (-17 to +17) | 2,720 | 2,417 | 13.0 |
| Slow / unresponsive | 505 | 101 (78-125) | 100 | +1 (-11 to +13) | 1,157 | 1,086 | 19.0 |
| Freezing / hanging | 90 | 2 (0-5) | 0 | +2 (+0 to +5) | 80 | 0 | 1.9 |
| Crash / blue screen / restart | 62 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Boot / power | 73 | 1 (0-3) | 1 | +0 (-3 to +3) | 0 | 0 | 1.1 |
| Disk space / storage | 143 | 41 (26-57) | 43 | -2 (-10 to +6) | 1,298 | 1,314 | 30.3 |
| Driver reinstall | 190 | 41 (28-57) | 44 | -3 (-12 to +6) | 18 | 16 | 16.9 |
| Wi-Fi | 45 | 2 (0-6) | 0 | +2 (+0 to +6) | 167 | 0 | 1.2 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A4 + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 187 (154-222) | 188 | -1 (-17 to +17) | 3,413 | 2,417 | 12.9 |
| Slow / unresponsive | 505 | 99 (76-122) | 100 | -1 (-12 to +10) | 1,516 | 1,086 | 18.6 |
| Freezing / hanging | 90 | 1 (0-3) | 0 | +1 (+0 to +3) | 15 | 0 | 1.0 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 0 | +1 (+0 to +3) | 283 | 0 | 1.0 |
| Boot / power | 73 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 42 (28-57) | 43 | -1 (-7 to +5) | 1,391 | 1,314 | 31.1 |
| Driver reinstall | 190 | 42 (29-58) | 44 | -2 (-12 to +8) | 42 | 16 | 17.3 |
| Wi-Fi | 45 | 2 (0-6) | 0 | +2 (+0 to +6) | 167 | 0 | 1.2 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**daily A4 + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 187 (154-221) | 188 | -1 (-19 to +19) | 5,411 | 2,417 | 12.9 |
| Slow / unresponsive | 505 | 103 (79-126) | 100 | +3 (-8 to +14) | 2,112 | 1,086 | 19.3 |
| Freezing / hanging | 90 | 1 (0-3) | 0 | +1 (+0 to +3) | 15 | 0 | 1.0 |
| Crash / blue screen / restart | 62 | 2 (0-5) | 0 | +2 (+0 to +5) | 46 | 0 | 2.1 |
| Boot / power | 73 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 41 (27-55) | 43 | -2 (-10 to +6) | 1,264 | 1,314 | 30.3 |
| Driver reinstall | 190 | 35 (23-50) | 44 | -9 (-20 to +2) | 724 | 16 | 14.4 |
| Wi-Fi | 45 | 5 (1-11) | 0 | +5 (+1 to +11) | 1,250 | 0 | 2.9 |
| Battery / charger | 19 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |

**weekly A3r**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 180 (146-216) |  |  | 2,748 |  | 12.4 |
| Slow / unresponsive | 505 | 97 (74-121) |  |  | 639 |  | 18.2 |
| Freezing / hanging | 90 | 0 (0-0) |  |  | 0 |  | 0.0 |
| Crash / blue screen / restart | 62 | 2 (0-5) |  |  | 0 |  | 2.1 |
| Boot / power | 73 | 1 (0-3) |  |  | 0 |  | 1.1 |
| Disk space / storage | 143 | 31 (19-44) |  |  | 1,029 |  | 22.9 |
| Driver reinstall | 190 | 47 (32-63) |  |  | 19 |  | 19.4 |
| Wi-Fi | 45 | 1 (0-3) |  |  | 1,060 |  | 0.6 |
| Battery / charger | 19 | 1 (0-3) |  |  | 1 |  | 1.4 |

**daily A3r + recent-change, 7-day**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 141 (113-170) | 180 | -39 (-60 to -21) | 1,360 | 2,748 | 9.8 |
| Slow / unresponsive | 505 | 101 (79-126) | 97 | +4 (-4 to +13) | 202 | 639 | 19.0 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 2 | -1 (-3 to +0) | 0 | 0 | 1.0 |
| Boot / power | 73 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 0 | 0.0 |
| Disk space / storage | 143 | 32 (20-45) | 31 | +1 (-6 to +8) | 1,156 | 1,029 | 23.7 |
| Driver reinstall | 190 | 7 (2-13) | 47 | -40 (-56 to -26) | 2 | 19 | 2.9 |
| Wi-Fi | 45 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 1,060 | 0.0 |
| Battery / charger | 19 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 1 | 0.0 |

**daily A3r + recent-change, soonest of 1/3/7**

| issue | tickets | caught | weekly | change | hours caught | weekly hours | per 1,000 alerts |
|---|---|---|---|---|---|---|---|
| TOTAL | 1,127 | 144 (116-173) | 180 | -36 (-57 to -17) | 2,091 | 2,748 | 10.0 |
| Slow / unresponsive | 505 | 101 (78-126) | 97 | +4 (-5 to +13) | 698 | 639 | 19.0 |
| Freezing / hanging | 90 | 0 (0-0) | 0 | +0 (+0 to +0) | 0 | 0 | 0.0 |
| Crash / blue screen / restart | 62 | 1 (0-3) | 2 | -1 (-3 to +0) | 0 | 0 | 1.0 |
| Boot / power | 73 | 1 (0-3) | 1 | +0 (-3 to +3) | 0 | 0 | 1.1 |
| Disk space / storage | 143 | 33 (20-47) | 31 | +2 (-7 to +10) | 1,177 | 1,029 | 24.4 |
| Driver reinstall | 190 | 7 (2-13) | 47 | -40 (-55 to -26) | 2 | 19 | 2.9 |
| Wi-Fi | 45 | 0 (0-0) | 1 | -1 (-3 to +0) | 0 | 1,060 | 0.0 |
| Battery / charger | 19 | 1 (0-3) | 1 | +0 (-3 to +3) | 214 | 1 | 1.4 |

### Table 2, days of warning, totals, 1% of the scorable PCs per week (fleet list)


| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 | 210 | 3.0 | 3.25 | 11 (5%) | 64 (30%) | 135 (64%) | 0 |
| daily A4, 7-day | 207 | 3.0 | 2.79 | 41 (20%) | 61 (29%) | 105 (51%) | 0 |
| daily A4 + recent-change, 7-day | 199 | 3.0 | 2.97 | 36 (18%) | 52 (26%) | 111 (56%) | 0 |
| daily A4 + recent-change, soonest of 1/3/7 | 204 | 3.0 | 2.74 | 42 (21%) | 54 (26%) | 108 (53%) | 0 |
| weekly A3r | 187 | 3.0 | 3.05 | 16 (9%) | 58 (31%) | 113 (60%) | 0 |
| daily A3r + recent-change, 7-day | 183 | 3.0 | 2.80 | 36 (20%) | 53 (29%) | 94 (51%) | 0 |
| daily A3r + recent-change, soonest of 1/3/7 | 189 | 3.0 | 2.80 | 34 (18%) | 60 (32%) | 95 (50%) | 0 |

### Table 2, days of warning, totals, 5% of the scorable PCs per week (fleet list)


| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 | 338 | 3.0 | 3.43 | 16 (5%) | 93 (28%) | 229 (68%) | 0 |
| daily A4, 7-day | 348 | 3.0 | 2.72 | 70 (20%) | 102 (29%) | 176 (51%) | 0 |
| daily A4 + recent-change, 7-day | 340 | 2.5 | 2.76 | 64 (19%) | 106 (31%) | 170 (50%) | 0 |
| daily A4 + recent-change, soonest of 1/3/7 | 358 | 3.0 | 2.76 | 64 (18%) | 114 (32%) | 180 (50%) | 0 |
| weekly A3r | 309 | 3.0 | 3.32 | 17 (6%) | 91 (29%) | 201 (65%) | 0 |
| daily A3r + recent-change, 7-day | 313 | 3.0 | 2.78 | 50 (16%) | 104 (33%) | 159 (51%) | 0 |
| daily A3r + recent-change, soonest of 1/3/7 | 305 | 3.0 | 2.67 | 52 (17%) | 100 (33%) | 153 (50%) | 0 |

### Table 2, days of warning, totals, split budget (1% in total, shared by issue)


| setup | tickets caught | median days | mean days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|---|
| weekly A4 | 188 | 3.0 | 3.09 | 13 (7%) | 55 (29%) | 120 (64%) | 0 |
| daily A4, 7-day | 188 | 3.0 | 2.97 | 34 (18%) | 49 (26%) | 105 (56%) | 0 |
| daily A4 + recent-change, 7-day | 187 | 3.0 | 2.78 | 39 (21%) | 46 (25%) | 102 (55%) | 0 |
| daily A4 + recent-change, soonest of 1/3/7 | 187 | 3.0 | 3.12 | 30 (16%) | 46 (25%) | 111 (59%) | 0 |
| weekly A3r | 180 | 3.0 | 3.08 | 11 (6%) | 50 (28%) | 119 (66%) | 0 |
| daily A3r + recent-change, 7-day | 141 | 3.0 | 3.21 | 23 (16%) | 29 (21%) | 89 (63%) | 0 |
| daily A3r + recent-change, soonest of 1/3/7 | 144 | 3.0 | 2.81 | 33 (23%) | 32 (22%) | 79 (55%) | 0 |

### Table 2 per issue, 1% of the scorable PCs per week (fleet list)


**weekly A4**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 210 | 3.0 | 11 | 64 | 135 | 0 |
| Slow / unresponsive | 112 | 3.0 | 3 | 37 | 72 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 66 | 3.0 | 8 | 18 | 40 | 0 |
| Driver reinstall | 32 | 3.0 | 0 | 9 | 23 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 207 | 3.0 | 41 | 61 | 105 | 0 |
| Slow / unresponsive | 132 | 3.0 | 27 | 37 | 68 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 1 | 3.0 | 0 | 0 | 1 | 0 |
| Disk space / storage | 66 | 2.0 | 12 | 22 | 32 | 0 |
| Driver reinstall | 8 | 2.0 | 2 | 2 | 4 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4 + recent-change, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 199 | 3.0 | 36 | 52 | 111 | 0 |
| Slow / unresponsive | 132 | 3.0 | 25 | 33 | 74 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 62 | 3.0 | 11 | 18 | 33 | 0 |
| Driver reinstall | 5 | 4.0 | 0 | 1 | 4 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4 + recent-change, soonest of 1/3/7**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 204 | 3.0 | 42 | 54 | 108 | 0 |
| Slow / unresponsive | 136 | 3.0 | 28 | 33 | 75 | 0 |
| Freezing / hanging | 1 | 1.0 | 0 | 1 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 66 | 2.5 | 13 | 20 | 33 | 0 |
| Driver reinstall | 1 | 0.0 | 1 | 0 | 0 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

### Table 2 per issue, 5% of the scorable PCs per week (fleet list)


**weekly A4**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 338 | 3.0 | 16 | 93 | 229 | 0 |
| Slow / unresponsive | 200 | 3.0 | 6 | 59 | 135 | 0 |
| Freezing / hanging | 0 | n/a | 0 | 0 | 0 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 91 | 3.0 | 10 | 22 | 59 | 0 |
| Driver reinstall | 47 | 3.0 | 0 | 12 | 35 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 348 | 3.0 | 70 | 102 | 176 | 0 |
| Slow / unresponsive | 232 | 3.0 | 43 | 72 | 117 | 0 |
| Freezing / hanging | 2 | 4.5 | 0 | 0 | 2 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 7 | 4.0 | 1 | 2 | 4 | 0 |
| Disk space / storage | 88 | 2.0 | 20 | 26 | 42 | 0 |
| Driver reinstall | 17 | 3.0 | 6 | 2 | 9 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 2 | 3.5 | 0 | 0 | 2 | 0 |

**daily A4 + recent-change, 7-day**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 340 | 2.5 | 64 | 106 | 170 | 0 |
| Slow / unresponsive | 229 | 2.0 | 45 | 73 | 111 | 0 |
| Freezing / hanging | 2 | 3.0 | 0 | 1 | 1 | 0 |
| Crash / blue screen / restart | 0 | n/a | 0 | 0 | 0 | 0 |
| Boot / power | 5 | 3.0 | 0 | 1 | 4 | 0 |
| Disk space / storage | 87 | 3.0 | 16 | 27 | 44 | 0 |
| Driver reinstall | 17 | 3.0 | 3 | 4 | 10 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

**daily A4 + recent-change, soonest of 1/3/7**

| issue | caught | median days | same day | 1-2 days | 3-6 days | 7+ days |
|---|---|---|---|---|---|---|
| TOTAL | 358 | 3.0 | 64 | 114 | 180 | 0 |
| Slow / unresponsive | 241 | 2.0 | 47 | 79 | 115 | 0 |
| Freezing / hanging | 1 | 0.0 | 1 | 0 | 0 | 0 |
| Crash / blue screen / restart | 1 | 2.0 | 0 | 1 | 0 | 0 |
| Boot / power | 0 | n/a | 0 | 0 | 0 | 0 |
| Disk space / storage | 90 | 2.5 | 14 | 31 | 45 | 0 |
| Driver reinstall | 25 | 4.0 | 2 | 3 | 20 | 0 |
| Wi-Fi | 0 | n/a | 0 | 0 | 0 | 0 |
| Battery / charger | 0 | n/a | 0 | 0 | 0 | 0 |

### Table 3, recent-change inputs: daily with them against daily without them (total)


| input set | window | budget | with recent-change | without | change | hours change |
|---|---|---|---|---|---|---|
| A3r | 1-day | 1% | 181 | 178 | +3 (-7 to +13) | +289 (-464 to +1,389) |
| A3r | 1-day | 5% | 294 | 288 | +6 (-12 to +24) | -1,125 (-3,585 to +633) |
| A3r | 1-day | split | 135 | 135 | +0 (-12 to +12) | +294 (-169 to +927) |
| A3r | 3-day | 1% | 179 | 178 | +1 (-9 to +11) | +1,203 (+238 to +2,398) |
| A3r | 3-day | 5% | 304 | 305 | -1 (-14 to +12) | +1,004 (+184 to +2,234) |
| A3r | 3-day | split | 147 | 144 | +3 (-8 to +15) | -66 (-691 to +400) |
| A3r | 7-day | 1% | 183 | 184 | -1 (-8 to +7) | +258 (-1,008 to +2,258) |
| A3r | 7-day | 5% | 313 | 309 | +4 (-8 to +17) | -243 (-1,243 to +607) |
| A3r | 7-day | split | 141 | 143 | -2 (-15 to +9) | -139 (-646 to +255) |
| A3r | soonest | 1% | 189 | 186 | +3 (-5 to +11) | +1,346 (+227 to +2,812) |
| A3r | soonest | 5% | 305 | 307 | -2 (-17 to +14) | -606 (-1,776 to +382) |
| A3r | soonest | split | 144 | 153 | -9 (-23 to +5) | +21 (-244 to +276) |
| A4 | 1-day | 1% | 202 | 199 | +3 (-9 to +15) | +401 (-421 to +1,622) |
| A4 | 1-day | 5% | 331 | 336 | -5 (-19 to +9) | -843 (-3,056 to +705) |
| A4 | 1-day | split | 155 | 168 | -13 (-32 to +4) | +1,243 (-82 to +3,164) |
| A4 | 3-day | 1% | 197 | 190 | +7 (-6 to +19) | +169 (-245 to +648) |
| A4 | 3-day | 5% | 350 | 349 | +1 (-12 to +15) | -1,809 (-4,965 to +331) |
| A4 | 3-day | split | 184 | 180 | +4 (-7 to +16) | +1,013 (-510 to +3,549) |
| A4 | 7-day | 1% | 199 | 207 | -8 (-18 to +1) | +73 (-222 to +480) |
| A4 | 7-day | 5% | 340 | 348 | -8 (-24 to +6) | -369 (-2,499 to +1,369) |
| A4 | 7-day | split | 187 | 188 | -1 (-13 to +11) | +694 (-442 to +2,192) |
| A4 | soonest | 1% | 204 | 205 | -1 (-13 to +10) | +12 (-947 to +1,148) |
| A4 | soonest | 5% | 358 | 353 | +5 (-10 to +21) | +1,074 (-476 to +3,031) |
| A4 | soonest | split | 187 | 185 | +2 (-11 to +16) | +1,061 (-466 to +3,138) |

### Table 4, 14-day view (tickets opened 22 Aug - 6 Sep; alerts of 3 Aug - 6 Sep)


| setup | budget | tickets | within 7 days | within 14 days | hours 7 days | hours 14 days |
|---|---|---|---|---|---|---|
| daily A3r + recent-change, 1-day | 1% | 560 | 110 | 117 | 2,068 | 2,220 |
| daily A3r + recent-change, 1-day | 5% | 560 | 152 | 176 | 2,995 | 4,874 |
| daily A3r + recent-change, 3-day | 1% | 560 | 101 | 106 | 1,857 | 1,877 |
| daily A3r + recent-change, 3-day | 5% | 560 | 166 | 187 | 4,814 | 5,728 |
| daily A3r + recent-change, 7-day | 1% | 560 | 108 | 114 | 1,386 | 1,473 |
| daily A3r + recent-change, 7-day | 5% | 560 | 166 | 184 | 3,925 | 4,914 |
| daily A3r + recent-change, soonest of 1/3/7 | 1% | 560 | 110 | 115 | 2,058 | 2,159 |
| daily A3r + recent-change, soonest of 1/3/7 | 5% | 560 | 160 | 177 | 3,658 | 4,738 |
| daily A4 + recent-change, 1-day | 1% | 560 | 122 | 128 | 3,229 | 3,311 |
| daily A4 + recent-change, 1-day | 5% | 560 | 177 | 201 | 6,134 | 7,611 |
| daily A4 + recent-change, 3-day | 1% | 560 | 115 | 123 | 3,051 | 3,250 |
| daily A4 + recent-change, 3-day | 5% | 560 | 184 | 203 | 6,969 | 8,010 |
| daily A4 + recent-change, 7-day | 1% | 560 | 119 | 129 | 2,457 | 3,248 |
| daily A4 + recent-change, 7-day | 5% | 560 | 184 | 199 | 6,620 | 7,447 |
| daily A4 + recent-change, soonest of 1/3/7 | 1% | 560 | 122 | 131 | 3,494 | 3,761 |
| daily A4 + recent-change, soonest of 1/3/7 | 5% | 560 | 198 | 209 | 6,823 | 7,611 |
| daily A3r, 1-day | 1% | 560 | 107 | 116 | 2,135 | 2,163 |
| daily A3r, 1-day | 5% | 560 | 160 | 177 | 4,249 | 4,892 |
| daily A3r, 3-day | 1% | 560 | 105 | 111 | 1,608 | 1,630 |
| daily A3r, 3-day | 5% | 560 | 161 | 178 | 3,730 | 4,810 |
| daily A3r, 7-day | 1% | 560 | 110 | 114 | 1,565 | 2,302 |
| daily A3r, 7-day | 5% | 560 | 163 | 175 | 4,075 | 4,968 |
| daily A3r, soonest of 1/3/7 | 1% | 560 | 115 | 118 | 1,611 | 1,615 |
| daily A3r, soonest of 1/3/7 | 5% | 560 | 165 | 180 | 4,077 | 5,105 |
| daily A4, 1-day | 1% | 560 | 115 | 129 | 2,604 | 3,723 |
| daily A4, 1-day | 5% | 560 | 183 | 197 | 6,065 | 7,230 |
| daily A4, 3-day | 1% | 560 | 112 | 123 | 3,002 | 3,194 |
| daily A4, 3-day | 5% | 560 | 179 | 201 | 6,429 | 7,838 |
| daily A4, 7-day | 1% | 560 | 122 | 132 | 2,260 | 3,196 |
| daily A4, 7-day | 5% | 560 | 186 | 198 | 6,585 | 6,766 |
| daily A4, soonest of 1/3/7 | 1% | 560 | 122 | 130 | 3,149 | 3,992 |
| daily A4, soonest of 1/3/7 | 5% | 560 | 190 | 207 | 6,204 | 7,474 |
| weekly A3r | 1% | 560 | 112 | 126 | 1,795 | 1,862 |
| weekly A3r | 5% | 560 | 166 | 187 | 4,310 | 5,322 |
| weekly A4 | 1% | 560 | 123 | 137 | 2,427 | 2,817 |
| weekly A4 | 5% | 560 | 183 | 205 | 5,975 | 6,643 |

### Naming the issue, Saturday-aligned (the 1,359 scorable tickets of step 16)


| method | top-3 tickets | top-1 tickets | top-3 hours | top-1 hours |
|---|---|---|---|---|
| weekly A3r, step 16 as published (all training weeks) | 1,162 | 792 | 88,215 | 50,445 |
| weekly A3r, refitted, calibration of this step | 1,166 | 795 | 89,507 | 49,712 |
| weekly A4, step 16 as published (all training weeks) | 1,168 | 781 | 87,718 | 50,991 |
| weekly A4, refitted, calibration of this step | 1,153 | 776 | 87,294 | 49,761 |
| daily A3r_rc, 1-day window, scored on the Saturday | 1,148 | 761 | 79,716 | 48,303 |
| daily A3r_rc, 3-day window, scored on the Saturday | 1,150 | 768 | 81,113 | 53,208 |
| daily A3r_rc, 7-day window, scored on the Saturday | 1,153 | 772 | 84,479 | 50,850 |
| daily A4_rc, 1-day window, scored on the Saturday | 1,138 | 781 | 78,191 | 50,176 |
| daily A4_rc, 3-day window, scored on the Saturday | 1,150 | 769 | 81,865 | 48,865 |
| daily A4_rc, 7-day window, scored on the Saturday | 1,135 | 782 | 79,179 | 50,010 |
| daily A3r_base, 1-day window, scored on the Saturday | 1,155 | 771 | 80,650 | 49,359 |
| daily A3r_base, 3-day window, scored on the Saturday | 1,163 | 775 | 85,498 | 51,080 |
| daily A3r_base, 7-day window, scored on the Saturday | 1,149 | 772 | 82,375 | 50,436 |
| daily A4_base, 1-day window, scored on the Saturday | 1,155 | 773 | 80,988 | 50,464 |
| daily A4_base, 3-day window, scored on the Saturday | 1,151 | 778 | 84,316 | 47,683 |
| daily A4_base, 7-day window, scored on the Saturday | 1,143 | 780 | 80,818 | 49,398 |

top-3 tickets per issue

| issue | weekly A3r, step 16 as published (all training weeks) | weekly A3r, refitted, calibration of this step | weekly A4, step 16 as published (all training weeks) | weekly A4, refitted, calibration of this step | daily A3r_rc, 7-day window, scored on the Saturday | daily A4_rc, 7-day window, scored on the Saturday | daily A3r_base, 7-day window, scored on the Saturday | daily A4_base, 7-day window, scored on the Saturday |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 1,162 | 1,166 | 1,168 | 1,153 | 1,153 | 1,135 | 1,149 | 1,143 |
| Slow / unresponsive | 632 | 631 | 632 | 632 | 631 | 632 | 630 | 631 |
| Freezing / hanging | 74 | 76 | 72 | 77 | 75 | 72 | 70 | 72 |
| Crash / blue screen / restart | 35 | 56 | 42 | 47 | 35 | 40 | 36 | 40 |
| Boot / power | 17 | 39 | 20 | 33 | 47 | 45 | 46 | 45 |
| Disk space / storage | 137 | 137 | 136 | 135 | 140 | 142 | 141 | 143 |
| Driver reinstall | 214 | 205 | 219 | 205 | 197 | 181 | 198 | 189 |
| Wi-Fi | 41 | 9 | 35 | 11 | 17 | 12 | 16 | 13 |
| Battery / charger | 12 | 13 | 12 | 13 | 11 | 11 | 12 | 10 |

top-1 tickets per issue

| issue | weekly A3r, step 16 as published (all training weeks) | weekly A3r, refitted, calibration of this step | weekly A4, step 16 as published (all training weeks) | weekly A4, refitted, calibration of this step | daily A3r_rc, 7-day window, scored on the Saturday | daily A4_rc, 7-day window, scored on the Saturday | daily A3r_base, 7-day window, scored on the Saturday | daily A4_base, 7-day window, scored on the Saturday |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 792 | 795 | 781 | 776 | 772 | 782 | 772 | 780 |
| Slow / unresponsive | 565 | 538 | 557 | 521 | 540 | 551 | 550 | 547 |
| Freezing / hanging | 42 | 42 | 38 | 42 | 38 | 38 | 38 | 35 |
| Crash / blue screen / restart | 1 | 3 | 4 | 3 | 0 | 1 | 0 | 0 |
| Boot / power | 2 | 5 | 0 | 2 | 9 | 9 | 9 | 12 |
| Disk space / storage | 126 | 131 | 124 | 124 | 129 | 129 | 128 | 128 |
| Driver reinstall | 51 | 75 | 54 | 84 | 50 | 46 | 44 | 50 |
| Wi-Fi | 3 | 0 | 3 | 0 | 2 | 3 | 0 | 4 |
| Battery / charger | 2 | 1 | 1 | 0 | 4 | 5 | 3 | 4 |

top-3 hours per issue

| issue | weekly A3r, step 16 as published (all training weeks) | weekly A3r, refitted, calibration of this step | weekly A4, step 16 as published (all training weeks) | weekly A4, refitted, calibration of this step | daily A3r_rc, 7-day window, scored on the Saturday | daily A4_rc, 7-day window, scored on the Saturday | daily A3r_base, 7-day window, scored on the Saturday | daily A4_base, 7-day window, scored on the Saturday |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 88,215 | 89,507 | 87,718 | 87,294 | 84,479 | 79,179 | 82,375 | 80,818 |
| Slow / unresponsive | 35,416 | 35,246 | 35,416 | 35,398 | 35,394 | 35,416 | 35,387 | 35,415 |
| Freezing / hanging | 26,495 | 26,770 | 25,183 | 26,690 | 24,877 | 23,260 | 23,181 | 23,276 |
| Crash / blue screen / restart | 9,364 | 12,730 | 10,432 | 10,791 | 7,226 | 6,211 | 7,624 | 6,992 |
| Boot / power | 1,680 | 2,899 | 2,150 | 2,606 | 5,174 | 2,586 | 4,030 | 3,233 |
| Disk space / storage | 6,616 | 6,818 | 6,318 | 6,311 | 6,891 | 7,033 | 7,147 | 7,033 |
| Driver reinstall | 4,354 | 4,351 | 4,689 | 4,685 | 4,219 | 4,206 | 4,220 | 3,903 |
| Wi-Fi | 4,071 | 473 | 3,311 | 592 | 478 | 460 | 565 | 746 |
| Battery / charger | 220 | 221 | 220 | 220 | 220 | 6 | 220 | 220 |

top-1 hours per issue

| issue | weekly A3r, step 16 as published (all training weeks) | weekly A3r, refitted, calibration of this step | weekly A4, step 16 as published (all training weeks) | weekly A4, refitted, calibration of this step | daily A3r_rc, 7-day window, scored on the Saturday | daily A4_rc, 7-day window, scored on the Saturday | daily A3r_base, 7-day window, scored on the Saturday | daily A4_base, 7-day window, scored on the Saturday |
|---|---|---|---|---|---|---|---|---|
| TOTAL | 50,445 | 49,712 | 50,991 | 49,761 | 50,850 | 50,010 | 50,436 | 49,398 |
| Slow / unresponsive | 27,453 | 26,832 | 28,967 | 27,007 | 28,692 | 29,424 | 28,586 | 29,923 |
| Freezing / hanging | 14,049 | 12,626 | 11,964 | 13,469 | 13,230 | 11,693 | 13,216 | 10,740 |
| Crash / blue screen / restart | 666 | 1,827 | 2,567 | 2,323 | 0 | 125 | 0 | 0 |
| Boot / power | 123 | 124 | 0 | 145 | 205 | 579 | 205 | 791 |
| Disk space / storage | 5,528 | 5,921 | 4,990 | 4,990 | 5,750 | 5,607 | 6,039 | 5,329 |
| Driver reinstall | 2,586 | 2,380 | 2,432 | 1,828 | 2,933 | 2,392 | 2,387 | 2,376 |
| Wi-Fi | 39 | 0 | 69 | 0 | 38 | 186 | 0 | 235 |
| Battery / charger | 2 | 1 | 1 | 0 | 2 | 5 | 2 | 4 |

## 7. Recommendation and reasons

**Weekly Saturday scoring, A4 inputs, fleet list (one issue per PC), 7-day horizon, calibration on the last four training weeks; no recent-change inputs, no 1- or 3-day windows, no split budget.**
1. No daily setup catches more tickets than weekly at the same alerts with an interval that excludes zero (Table 1). The best differences are +20 (-5 to +43) at 5% and -3 at 1%; with 54 setups looked at, a single +20 is what chance alone can give.
2. The daily lists trade issues: more Slow / unresponsive, fewer Driver reinstall (Table 1 per issue). If a later step cares about one issue, a per-issue choice could be tested; it was not tested here.
3. The recent-change inputs add nothing (Table 3).
4. The split budget catches fewer tickets than the fleet list at the same 1% (188 against 210 for weekly A4; 180 against 187 for A3r), because the rare issues get lists of 0.05% to 0.17% of the PCs, too short to hit.
5. Warning: the median is 3 days for every list; weekly lists warn earlier on average; daily lists catch more tickets on the same day, which is no warning (Table 2). The 14-day view (Table 4) shows daily lists catching about as many tickets as weekly lists within 14 days (A4 at 5%: 197 to 209 daily, 205 weekly).
6. Cost: daily scoring is 7 times the scoring and 3 times the models (24 per input set instead of 8).
If a daily cadence is wanted for operational reasons, the setup that matches weekly is A4 without the recent-change inputs, 7-day window, fleet list: 207 at 1%, 348 at 5%, 188 split.

## 8. Caveats

- Every difference between daily and weekly is inside the intervals; all models are single-seed; the XGBoost setting was chosen in round 2 on these validation weeks (not independent); 54 setups are compared.
- The ticket universe is 1,127 tickets (29 days), not the 1,359 of step 16; the weekly numbers here (210 at 1%, 338 at 5% for A4) are not step 16's numbers (257, 427 on the sampled frame): different tickets, the full fleet instead of a weighted sample, and calibration on the last four weeks.
- The calibration choice of step 0(b) lowers the naming of weekly A4 by 15 tickets (see 2(b)); the naming and list results under the all-weeks calibration are in `sensitivity_calibration_all_weeks/` and agree on the conclusion.
- The out-of-fold folds of the daily models are weeks of days; a label window of 7 days at a fold edge reaches into the neighbouring fold (not purged inside the training weeks, as in the weekly frame it does not occur).
- Ties between equal scores are broken by the position of the PC; the isotonic scores have plateaus, so this matters at the edge of a list.
- Table 2's "7+ days" column is empty by construction (an alert is open 7 days); the 14-day view is Table 4.
- Disclosure: the project's key function reads its salt when a ticket id or a PC name is matched (the bulk-closed lookup of the validation world); I did not open, list, count or copy anything in `.secrets/` myself. The first scoring chunk, run as a timing test, was deleted and scored again after the weekly models were refitted; no unit test, gate or audit was run.

## 9. Time and disk

Compute (about 2 h 10 min): Wi-Fi weekly extras 1 min and two weekly runs 5 + 6 min; training matrix 6 min; daily training 58 min (A4 + recent-change 20, A3r + recent-change 17, A4 12, A3r 9; 144 fits each); weekly refit 12 min; scoring of 10.1 million PC-days 32 min (11 chunks of about 3 min); alert simulation and tables 1.5 min (twice, the second for the all-weeks calibration). Disk: models 76 MB, training matrix 617 MB, recommended scores 15 MB, the raw score store 3.8 GB (deleted together with the DuckDB spill folder: freed 4.05 GB; the models are kept, so `python -m ew.direct_daily score` regenerates it in about 35 minutes). Free disk at the end: 36.7 GB (34.1 GiB).

