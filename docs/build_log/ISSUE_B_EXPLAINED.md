# Issue B, round 1, explained and checked

Written for a reader who has not seen the code. Everything is read from the saved run (population, frame, stored job rows, predictions, report tables); the numbers of sections B and C are produced by `ISSUE_B_EXPLAINED_scripts/explain_checks.py` and the worked numbers of section A by `explain_facts_A.py` (both read only). No PC name, serial, user name, ticket number or ticket text appears: tickets are shown by the first characters of their salted id. File names are under `src/ew/issue_b/`.

**In one paragraph.** For each PC and each Saturday, the model looks at the PC's Orion readings of the 43 days that end 3 days before that Saturday and has to say which of 8 issue types will open a ticket for that PC in the next 14 days. There is one model per issue (it answers "will this issue happen?"); the 8 answers are ranked, and a prediction counts as right if the issue that really happened is among the 3 highest-ranked. It is compared on the validation weeks (Saturdays of W32-W36) with three simple rules that need no model.

## A. How the code works

### A1. Rows: reference day, input window, gap
A row is one PC on one Saturday. `frame.build_rows` (frame.py:100-170) loops over the Saturdays of W22-W41 (`ref_day`, frame.py:52). For each Saturday it sets the **window end** to the Saturday minus the gap of 3 days (frame.py:117), the **window start** 42 days earlier (frame.py:118, so the window has 43 days), and the **label window** to the Saturday and the 13 days after it (frame.py:121). A PC gets a row only if it is in the registry population and has at least 7 days with readings in the window (frame.py:119-120).
*Worked number (validation Saturday of W32):* reference day Saturday 2026-08-08; window 2026-06-24 to Wednesday 2026-08-05 (43 days); the two days 2026-08-06 and 2026-08-07 are the unseen gap; label window 2026-08-08 to 2026-08-21. On that Saturday 289,692 PCs were eligible.

### A2. Labels
`population.build` (population.py:79-120) applies the unchanged issue rules to every ticket of population P (tickets tied to a PC, rule conflicts removed, PC had a reading before the ticket): one true/false flag per target issue (`t0`..`t7`, lines 110-111) and per excluded hardware issue (`x0`..`x6`, lines 112-113). In `build_rows` the label of a row is the **OR over all P tickets of that PC opened in the label window** (frame.py:122-127): label_i = 1 if any ticket of issue i opened in those 14 days; the row is a *case* if any of the 8 labels is 1.
- A ticket that fits two issues sets both flags, so the row has two labels = 1. Worked number: 132 of the 1,345 scored validation tickets fit two issues; 51 of the 27,693 rows of the W32 Saturday carry two or more labels.
- A row whose only tickets in the window are of excluded hardware issues (and no target label) is dropped: it is neither a case nor healthy (`excl_only`, frame.py:128; not in `healthy`, frame.py:129). Worked number: 799 PCs were dropped that way on the W32 Saturday (3,665 over the validation block).
- A row with only other tickets (password, access, ...) has no flag at all and counts as healthy.

### A3. Healthy PCs: sampling, matching, weight
Healthy candidates are the eligible PCs with no case and no excluded ticket (frame.py:129). Per Saturday and **per number of days with readings in the window** (7 to 43), the code keeps `healthy_per_case` x (cases with that number of days) healthy PCs: 20 per case for training rows, 50 for validation and test (frame.py:131-142). Which PCs are kept is decided by a salted hash of the PC key (`salted_u`, frame.py:76; the PCs with the smallest hash). Each kept healthy row gets **weight = healthy candidates of that stratum / rows kept** (frame.py:142-143); cases weigh 1.
*Worked numbers (W32):* 543 cases, 288,350 healthy candidates, 27,150 healthy rows kept (50 x 543). In the stratum with 43 days of readings: 460 cases, 23,000 healthy rows kept from about 251,030 candidates, weight 10.91. Healthy weights run from 3.69 to 24.54 (mean 10.33).
*Where code differs from a plain reading:* strata that contain healthy PCs but no case (for example PCs with 7-20 days of readings) get no healthy row at all, so the healthy weights add up to 280,498, not to the 288,350 candidates: the weights restore the right balance only inside strata that contain a case. Models are fitted **without** these weights (as the current frame does); the weights are used only for the weighted AUC and Brier.

### A4. The standardised-within-week variant
For this variant every **daily value** (the 13 readings, and the event counts) is replaced by (value - fleet mean of its ISO week) / (fleet standard deviation of that week) before the window summaries are computed (`_array`, frame.py:184-198, standardisation at lines 191-195; the weekly mean and SD come from `week_stats`, frame.py:173-181, one number per column and ISO week). The mean and SD are taken **over all PCs of the registry population (in_population = true) that have a row of that table in that Monday-Sunday week**; a day whose week has SD 0 becomes 0.
*Worked number (W32, 279,173 population PCs with telemetry):* perf_score mean 90.38, SD 9.94, so a raw score of 85 becomes (85 - 90.38) / 9.94 = -0.54; uptime mean 7.09 days, SD 13.71.
*Caveat found by the check (C4):* the week is a full Monday-Sunday week, but the window ends on a Wednesday, so the mean and SD of the last window week also include Thursday-Sunday readings after the window end.

### A5. The models (src/ew/issue_b/candidate.py)
`IssueBCandidate.fit_score` (candidate.py:45-65) fits **one model per issue** on the training rows (purged rows left out; 114,366 rows; Slow / unresponsive has 2,510 positive training rows) and scores the validation rows. The pipeline (`build`, candidate.py:33-43) is a median imputer, a standard scaler for logistic regression only, and the classifier made by the project's own `make_classifier` (src/ew/predictor/families.py:74).

| Algorithm | Library class (families.py) | Settings varied | Class weight |
|---|---|---|---|
| Logistic regression | scikit-learn `LogisticRegression`, liblinear, L2 (families.py:82-83) | C in 0.01, 0.1, 1, 10 | balanced |
| Random forest | scikit-learn `RandomForestClassifier` (families.py:92-93), max features sqrt | trees 200 / 500, max depth 8 / 16 / none, min leaf 5 / 20 | balanced |
| Gradient boosting | `xgboost.XGBClassifier`, hist (families.py:101-103), subsample 0.8, min child weight 1 | learning rate 0.03 / 0.1, depth 3 / 6, trees 200 / 500 | scale_pos_weight = healthy rows / positive rows of the issue (candidate.py:36-38), e.g. 44.56 for Slow |

Each setting is also run on 4 frame variants (inputs: core 117 columns or core plus events 264; scaling: raw or within-week), so 192 settings x 4 = 768 jobs (8 issues each).

### A6. Scoring a ticket, step by step (measures.py)
A **validation ticket** is a P ticket of a target issue whose latest Saturday on or before its opening day is one of the Saturdays W32-W36 (`validation_tickets`, measures.py:34-51; `saturday_on_or_before`, measures.py:29-31).
1. The ticket's opening day is rounded down to that Saturday (a ticket opened on a Saturday uses that same Saturday).
2. The ticket's PC and that Saturday give a key; the row of the validation frame with that key is looked up (measures.py:43-45).
3. If there is no such row the ticket is counted as "without a row" and left out of every rate (measures.py:46-48): 442 of 1,787 tickets. Otherwise it is scored: **1,345 tickets from 1,222 PCs**.
4. The model scores of the 8 issue jobs for that row are gathered into a [row, issue] matrix (`score_matrix`, measures.py:157-165; the 8 stored prediction files of one setting are joined on PC and Saturday).
5. `rank_from_scores` (measures.py:168-174) sorts each ticket's 8 scores from high to low and gives each issue a rank 0-7; rank 0 is the highest score. Top 1 = rank 0, top 3 = rank below 3. Ties are broken by issue order (no tie occurred at the third place in this run: 0 tickets for each of the three algorithms).
```python
def rank_from_scores(S, rows_idx):
    sub = S[rows_idx]                                   # the ticket's row, 8 scores
    order = np.argsort(-sub, axis=1, kind="mergesort")  # issues from highest to lowest score
    rank = np.empty_like(order)
    np.put_along_axis(rank, order, np.arange(sub.shape[1])[None, :].repeat(len(sub), 0), axis=1)
    return rank                                         # rank 0 = highest score
```

### A7. Hit rule when a ticket fits two issues
`ticket_measures` (measures.py:102-109): `top3 = (ticket flags & rank < 3).any(axis=1)`: a ticket is a hit if **either** of its issues is among the 3 highest-scored; top 1 likewise with rank 0. Per-issue rates use the issue-specific version (`spec`, measures.py:108): for a ticket of issue i, hit if i itself is in the top 3. *Worked number:* the two-issue ticket in section B (Slow + Freezing) is a hit because Slow is named, although Freezing is not.

### A8. Hours saved
`summarize` (measures.py:127-141): **hours saved = the sum of the resolution hours of the hit tickets; share = that sum / the sum of the resolution hours of all 1,345 scored tickets.** Resolution hours of a ticket = `resolved_at` minus `opened_at` in hours (population.py:116); a ticket with a negative value, an opening before 2026-01-01 or a resolution after 2026-10-25 gets no value (population.py:117-118). In `validation_tickets` a ticket with no usable resolution time gets **0 hours** (measures.py:49): it stays in the ticket counts and the hit rates but adds nothing to numerator or denominator. 88 of the 1,345 scored tickets have none. *Worked number:* random forest, 65,868.6 h of 86,957.2 h = 75.7%. W36 (and W37) tickets come from a stale pull, so their hours are lower bounds.

### A9. Reference rules a, b, c (`reference_scores`, measures.py:66-99)
Each rule names three issues per ticket (rank 0, 1, 2); the rest get rank 99.
- **a** (train top 3): the three most common issues of the training block, the same for every row: Slow / unresponsive, Driver reinstall, Wi-Fi (`train_order`, measures.py:54-63; measures.py:71-72).
- **b** (own last 3): the issues of the PC's own earlier target tickets before the row's Saturday, most recent first, distinct, at most 3; if fewer than 3, filled in the order of rule a (measures.py:77-98).
- **c** (random 3): 3 of the 8 issues drawn at random for each ticket from one random stream with seed 7 (measures.py:73-76).

*Worked example (a Crash ticket whose PC had no earlier target ticket):* a = Slow, Driver reinstall, Wi-Fi; b = the same (nothing to take from history, all three filled from a); c = Slow, Crash, Boot. *A PC with history (a Disk-space ticket):* a = Slow, Driver reinstall, Wi-Fi; b = Disk space, Slow, Driver reinstall (own history first, then a); c = Crash, Driver reinstall, Slow.

### A10. Confidence intervals (`bootstrap_pcs`, measures.py:112-124; `auc_brier_ci`, measures.py:177-188)
Resampling is by **PC**, not by ticket: the 1,222 PCs are redrawn with replacement 1,000 times (seed 7; a multinomial draw gives each PC a count), every PC brings all its tickets, and each resample's top-3 rate, top-1 rate and hours share is recomputed from per-PC sums; the interval is the 2.5th and 97.5th percentile. *Worked number:* random forest top-3 0.841, interval 0.819-0.860. The AUC interval resamples PCs the same way, using each row's PC count as the sample weight.

### A11. ROC-AUC and Brier
They are computed in the job (`fit_score`, candidate.py:57-61) on **all validation rows of that issue's job**: the 126,327 validation rows (2,477 case rows plus 123,850 sampled healthy rows, all five Saturdays), with the label of that issue. ROC-AUC is unweighted (the selection metric) and also given weighted; Brier is given unweighted and **weighted with the frame weights** (which restore the population mix), and the report's Brier is the weighted one. Healthy rows are used only here; the right-issue rates use tickets only. The AUC confidence interval of the report is recomputed from the stored predictions (`auc_brier_ci`).

## B. Worked example: five validation tickets
Chosen without looking at outcomes beyond the required types: the two single-issue hits and the two single-issue misses with the smallest salted id, and the first two-issue ticket (random forest, best setting).


Scores are the random forest's (best setting) probabilities, one model per issue, in the order of the 8 issues.

| ticket (salted id) | issue(s) | opened on | Saturday row used | window end (Saturday - 3 days) | days from window end to opening | top 3 named | result | resolution hours |
|---|---|---|---|---|---|---|---|---|
| tk_0068fdc5 | Slow / unresponsive | Monday 2026-08-24 | 2026-08-22 | 2026-08-19 | 5 | Slow / unresponsive, Driver reinstall, Freezing / hanging | hit | 0.700 |
| tk_00e9d7f3 | Driver reinstall | Wednesday 2026-08-12 | 2026-08-08 | 2026-08-05 | 7 | Slow / unresponsive, Battery / charger, Driver reinstall | hit | 3.900 |
| tk_00895dc7 | Crash / blue screen / restart | Monday 2026-09-07 | 2026-09-05 | 2026-09-02 | 5 | Slow / unresponsive, Freezing / hanging, Driver reinstall | miss | 24.300 |
| tk_0183a269 | Wi-Fi | Monday 2026-08-17 | 2026-08-15 | 2026-08-12 | 5 | Freezing / hanging, Slow / unresponsive, Crash / blue screen / restart | miss | 237.500 |
| tk_008ece9b | Slow / unresponsive + Freezing / hanging | Thursday 2026-09-03 | 2026-08-29 | 2026-08-26 | 8 | Slow / unresponsive, Driver reinstall, Crash / blue screen / restart | hit | 206.300 |

**Ticket tk_0068fdc5** (Slow / unresponsive): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.673 | 0.134 | 0.097 | 0.051 | 0.059 | 0.194 | 0.012 | 0.004 |

**Ticket tk_00e9d7f3** (Driver reinstall): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.383 | 0.218 | 0.266 | 0.173 | 0.235 | 0.282 | 0.228 | 0.344 |

**Ticket tk_00895dc7** (Crash / blue screen / restart): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.433 | 0.368 | 0.350 | 0.294 | 0.159 | 0.366 | 0.218 | 0.069 |

**Ticket tk_0183a269** (Wi-Fi): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.404 | 0.424 | 0.324 | 0.283 | 0.175 | 0.181 | 0.197 | 0.034 |

**Ticket tk_008ece9b** (Slow / unresponsive + Freezing / hanging): scores in the order of the 8 issues:

| Slow / unresponsive | Freezing / hanging | Crash / blue screen / restart | Boot / power | Disk space / storage | Driver reinstall | Wi-Fi | Battery / charger |
|---|---|---|---|---|---|---|---|
| 0.462 | 0.260 | 0.388 | 0.263 | 0.151 | 0.398 | 0.172 | 0.102 |


## C. Checks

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



## D. Where the code does something different from, or beyond, the description

1. **Within-week scaling sees days after the window end** (C4): the weekly fleet mean and SD cover Monday to Sunday, so for the last window week they include 4 days after the window end (the reference Saturday among them). Effect: weekly means move by at most 0.095 of a SD, SDs by up to 24% (uptime in W35). It is fleet-level, not PC-level, and carries no ticket information, but it breaks the strict rule "no reading dated after the window end" for the 2 week-standardised variants, which are the best-scoring ones.
2. **Healthy weights do not sum to the number of healthy PCs** (A3): strata without a case get no healthy rows (W32: 280,498 of 288,350).
3. **Lead time cannot be 0-2 days** (C2): the window ends 3 days before the Saturday and a ticket is scored on the latest Saturday on or before its opening, so lead is 3-9 days. The sensitivity "hit tickets with lead >= 3 days" is therefore the same as the reported number.
4. **Tickets with no resolved time count 0 hours** and stay in ticket counts (88 scored tickets).
5. **Rule b's Wi-Fi and Driver-reinstall success is mostly rule a's fill**, not the PC's history (C7b: only 17% of Wi-Fi tickets and 20% of Driver reinstall tickets have an earlier ticket of that issue on the PC).
6. **Hours saved is dominated by a few long tickets** (C3): 154 tickets over 7 days hold 78% of all hours; the 10 longest hold 14.3%, and 9 of those 10 are Freezing / hanging tickets opened 14-19 Aug and all resolved 6-8 Oct (looks like a bulk closure). The ranking of models over rules survives capping at 7 days and removing the 10 longest tickets, but the absolute shares change.
7. **Wi-Fi is named in the top 3 for only 14% of Wi-Fi tickets by the random forest**, below the 44% of random picking (C7), although its Wi-Fi AUC is 0.816. The 8 one-versus-rest scores are not on one scale (class-balanced fits), so Wi-Fi scores are rarely among the 3 highest even when they rank Wi-Fi rows well.
8. **A row can serve two tickets** (127 tickets share a row with another ticket of the same PC and Saturday); each ticket is still counted once.
9. **Purge applies to training rows only** (as stated in ISSUE_B.md), so validation rows whose label window reaches into the test weeks are kept.
