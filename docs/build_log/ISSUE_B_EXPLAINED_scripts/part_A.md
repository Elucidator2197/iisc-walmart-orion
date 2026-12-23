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

