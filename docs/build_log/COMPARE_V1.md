# compare_v1: the algorithms of every part, compared (step 21, 31 Oct 2026)

Final comparison before the final score, on the final pipeline: frame_v3b (924 inputs), labels unchanged (step 20 did not adopt linking), training W22-W31, validation W32-W36. No test week (W37-W41) and no live
week (W42-W43) was read or scored; nothing dated after 6 Sep was read; no freeze, no score-locked; no new data pulls. Hours = resolved minus opened, summed, no cap; tickets with no resolved time count with no hours.
Intervals: 95%, 1,000 resamples of PCs. Calibration: isotonic on the out-of-fold training predictions (5 folds by week, weighted to the whole-fleet rate). Code: `src/ew/compare_v1/`, plug-ins added to
`configs/algorithms.yaml`, pipelines unchanged. Tables: `reports/compare_v1/` (`tables.md` holds every table, the CSVs beside it). Full record: `ALGORITHMS.csv` / `ALGORITHMS.md` (rows "... (compare_v1)").

## How the search was done (the same for every algorithm)

* Random search of **8 settings** per algorithm from its grid, same seed (0), nested lists (a grid smaller than 8 is used whole). **The brief's 16 were cut to 8 for every algorithm alike**: the first estimate for the
  whole step was over 12 h. (Measured: about 16.5 h of computing in the end, not counting a 1.6 h stop at the 20 GB disk floor and a 3 h pause.)
* Chosen by 5-fold-by-week cross-validation on the TRAINING weeks only: the setting with the most tickets named correctly in the top 3 on the held-out folds (ties: top 1, then ROC-AUC, then the lower index).
  Held-out folds are calibrated from the other eight weeks. Detectors: the setting whose ranking is most stable across the 5 folds (mean Spearman).
* Validation was scored once per chosen setting. The validation numbers of ALL settings are saved and marked "not used for choosing" (`*_settings_*validation.csv`, `kg_validation_all_settings.csv`).
* Resumable: every setting's fold scores are saved as soon as finished; reruns skip saved work. Per-fold fit files are deleted once a setting is recorded.

## Part 1: knowledge graph (KG)

Targets: the fix types after dropping the generic ones, and the support team. Dropped fix types (9, 2,120 tickets = 17.6% of the tickets that have a fix type; they keep no fix-type label and stay in the team target):
FT01 (711), FT07 (474), FT17 (307), FT42 (304), FT48 (91), FT44 (84), FT49 (70), FT47 (59), FT50 (20); 41 fix types are kept. Edges kept: RAISED, ABOUT, FIXED_BY, HANDLED_BY, SEEN_IN, UNUSUAL_IN, HAS_INSTALLED (drivers only),
and the new link ticket -> hardware-model node; SIMILAR_TO, IN_GROUP and IS_MODEL as separate links dropped. B4 and node2vec dropped. PageRank seeds: extra weight on the alert PC's own past tickets and on its hardware model.

Chosen on the training weeks (tickets with the label in the top 3 of 3,606 with a fix type / 4,617 with a team): B1 popularity 1,074 / 2,094; B2 popularity by hardware model (min 5) 1,696 / 3,077; B3 own last tickets
(look-back all) 1,714 / 3,113; PageRank (alpha 0.5, half-life 90, own-history weight 5, model weight 3) 1,696 / 3,212; learned ranker (LightGBM LambdaRank) 1,757 / 3,289.

Validation, end to end with direct A4 (the tickets named in the top 3: 1,158, 88,965 h; of them, the actual label in the method's top 3), 95% interval for the paired difference to B3:

| Target | B1 | B2 | B3 | PageRank | Learned ranker | Built (kg_v2 G1) |
|---|---|---|---|---|---|---|
| Fix type, right in top 3 (tickets) | 272 | 388 | 387 | 385 | **407** | 331 |
| hours | 6,809 | 10,349 | 9,885 | 11,309 | 13,577 | 8,241 |
| Team, right in top 3 (tickets) | 407 | 645 | 656 | 652 | **679** | 469 |
| hours | 12,812 | 20,517 | 20,305 | 21,096 | 22,310 | 14,522 |

Given the true issue (hit@3, 970 / 1,305 tickets): fix types B1 36.5%, B2 50.3%, B3 50.7%, PageRank 51.6%, ranker 54.0%, built 44.4%; team 46.3%, 70.6%, 71.6%, 72.5%, 75.3%, 53.7%.

**Does the graph beat B3?** No. PageRank minus B3, tickets with the right label in the top 3: fix types -2 [-20, +16], team -4 [-22, +13]. By the rule ("keep the graph only if it beats B3 on validation; if not, say so and use the
best method") the graph is not kept as a method of its own. The best method is the learned ranker (minus B3: +20 [+3, +38] fix types, +23 [+7, +40] team; minus PageRank +22 [+7, +38] and +27 [+16, +40]). **Caveat:** the ranker takes the
PageRank score as one of its inputs (with B1, B2, B3); a ranker without that input was not run, so its gain cannot be assigned to the graph. The built choice (kg_v2 G1) is clearly behind every method that knows the hardware model (B2, B3, PageRank, ranker).

## Part 2: detectors (mixed step 1, fused with F3 XGBoost per setting)

Inputs of the ML detectors: per family, the capped (at 5) column distances from the PC's own 28-day baseline and its peers (missing = 0), fitted on 200,000 random scorable fleet PC-days of the 70 training alert days
(the whole-fleet pass of mixed_v2 was reused, checked against the stored family scores: largest difference 0.002, identical missing pattern). CUSUM per column over the 7 days before the alert, family score = largest. Stability
(Spearman) is computed on a common 10,000-row training evaluation set. **Disclosure:** the robust z-score and CUSUM are deterministic, so their stability is 1.000 for every setting; the tie goes to the first setting (index 0), which is
therefore not a real choice (validation of the four robust z-score settings, not used for choosing: 1,142 / 1,139 / 1,129 / 1,148 tickets in the top 3).

| Detector | Chosen setting | Stability | Named top 3 (tickets) | hours | Top 1 | Alerts 1% (tickets, hours, days) | Alerts 5% | ROC-AUC | Fit s |
|---|---|---|---|---|---|---|---|---|---|
| Robust z-score | own 14 d, max | 1.000 | 1,142 [1,068, 1,218] | 88,801 | 766 | 217, 6,105, 3.81 | 386, 12,001, 3.90 | 0.838 | 35 |
| Isolation Forest | 500 trees, 4096, all features | 0.996 | 1,115 [1,044, 1,189] | 82,605 | 754 | 216, 5,851, 3.81 | 363, 10,876, 3.97 | 0.835 | 41 |
| LOF (novelty) | 100 neighbours, manhattan | 0.863 | 1,119 [1,047, 1,196] | 86,722 | 742 | 214, 5,492, 3.78 | 367, 11,123, 3.93 | 0.824 | 166 |
| ECOD | none | 0.999 | 1,132 [1,060, 1,209] | 83,615 | 755 | 215, 5,644, 3.79 | 370, 10,954, 3.92 | 0.833 | 40 |
| Autoencoder | (32,8,32), lr 3e-4, dropout 0.1 | 0.961 | 1,115 [1,044, 1,192] | 85,456 | 760 | 221, 6,057, 3.79 | 372, 11,232, 3.93 | 0.837 | 48 |
| CUSUM | h 4, k 0.5 | 1.000 | 1,139 [1,062, 1,219] | 88,994 | 768 | 222, 7,083, 3.80 | 383, 12,356, 3.90 | 0.834 | 34 |
| Built (mixed_v2 F3, 28 d own+peer) | built | - | 1,139 [1,067, 1,217] | 85,477 | 766 | 232, 6,760, 3.79 | 382, 11,507, 3.91 | 0.835 | - |

Paired differences to the built choice, top 3 tickets: robust z-score +3 [-15, +21]; CUSUM 0 [-23, +23]; ECOD -7 [-26, +12]; LOF -20 [-41, +1]; Isolation Forest -24 [-44, -3]; autoencoder -24 [-42, -5]. **No detector
beats the built one; the two ML detectors Isolation Forest and the autoencoder are worse.** Final setup of the part by the rule (most tickets in the top 3): robust z-score; it is the built family of detector.

## Part 3: classifiers

Direct (inputs: all 924), validation:

| Classifier | Chosen setting (training weeks) | Named top 3 (tickets) | hours | Top 1 | Alerts 1% (tickets, hours, days) | Alerts 5% | ROC-AUC | Fit s |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | C 0.001, elastic net 0.2, balanced | **1,166** [1,091, 1,244] | 87,895 | 742 | 231, 5,730, 3.86 | 399, 12,840, 3.96 | 0.864 | 3,539 |
| Random forest | 300 trees, depth 8, leaf 5, 10% features, balanced | 1,156 [1,083, 1,232] | 88,676 | 778 | 233, 3,743, 3.84 | 374, 9,072, 3.95 | 0.862 | 198 |
| XGBoost (early stopping) | lr 0.1, depth 3, subsample 0.9, colsample 0.8, lambda 10 | 1,137 [1,064, 1,216] | 84,540 | 757 | 259, 5,513, 3.80 | 404, 11,779, 3.86 | 0.863 | 225 |
| LightGBM | 15 leaves, lr 0.03, min child 100 | 1,128 [1,057, 1,203] | 84,597 | 696 | 43, 1,655, 3.79 | 298, 10,322, 3.87 | 0.787 | 106 |
| MLP | (128,64), alpha 0.01, lr 1e-3 | 1,074 [1,003, 1,154] | 76,917 | 661 | 210, 4,990, 3.87 | 370, 13,126, 3.90 | 0.829 | 347 |
| Event-sequence net (TCN) stacked into A4 | 32 channels, dropout 0.3, lr 1e-3, frame weights | 1,157 [1,084, 1,234] | 87,269 | 783 | 266, 4,888, 3.80 | 432, 14,492, 3.90 | 0.868 | 816 |
| Built (direct_v1 A4, XGBoost) | step 16 | 1,158 [1,084, 1,235] | 88,965 | 786 | 240, 4,240, 3.80 | 423, 13,318, 3.93 | 0.868 | - |

Mixed fusion (inputs: the 12 family scores + profile + history, 124), validation:

| Classifier | Chosen setting (training weeks) | Named top 3 (tickets) | hours | Top 1 | Alerts 1% | Alerts 5% | ROC-AUC | Fit s |
|---|---|---|---|---|---|---|---|---|
| Logistic regression (saga) | C 0.001, elastic net 0.2, balanced | **1,143** [1,069, 1,220] | 85,227 | 725 | 199, 5,378, 3.90 | 361, 9,895, 3.91 | 0.839 | 1,813 |
| Random forest | 300 trees, depth 8, leaf 20, 30% features, balanced | 1,136 [1,062, 1,213] | 84,917 | 763 | 243, 5,464, 3.82 | 386, 13,339, 3.90 | 0.828 | 34 |
| XGBoost (early stopping) | lr 0.1, depth 5, subsample 0.9, colsample 0.5 | 1,065 [994, 1,138] | 63,547 | 711 | 232, 4,546, 3.80 | 360, 11,113, 3.92 | 0.825 | 25 |
| LightGBM | 31 leaves, lr 0.1, min child 100, colsample 0.5, lambda 10 | 1,067 [995, 1,138] | 68,983 | 727 | 181, 4,395, 3.87 | 285, 9,019, 3.83 | 0.761 | 9 |
| MLP | (256,128), alpha 0.01, lr 1e-3 | 1,127 [1,055, 1,203] | 87,794 | 722 | 215, 3,544, 3.84 | 350, 11,005, 3.95 | 0.798 | 74 |
| Built (mixed_v2 F3, XGBoost with native missing) | step 19 | 1,139 [1,067, 1,217] | 85,477 | 766 | 232, 6,760, 3.79 | 382, 11,507, 3.91 | 0.835 | - |

Paired differences to the built choice, top 3 tickets / top 1 tickets. Direct: logistic regression +8 [-11, +27] / -44 [-75, -12]; random forest -2 [-19, +15] / -8; XGBoost -21 [-40, -3] / -29 [-54, -1]; LightGBM -30
[-53, -7] / -90; MLP -84 [-113, -52] / -125; sequence net -1 [-16, +14] / -3 [-27, +19]. Mixed: logistic regression +4 [-16, +26] / -41 [-73, -8]; random forest -3 [-21, +16] / -3; XGBoost -74 [-101, -47] / -55; LightGBM -72 [-100, -46] /
-39; MLP -12 [-36, +12] / -44 [-76, -10]. The XGBoost of this search differs from the built one: early stopping on a random 10% of the training rows, 8 random settings, against the step-16 setting.

**The final setup by the rule** (most validation tickets named in the top 3, ties by hours): direct = logistic regression, mixed = logistic regression. **Read this with the intervals:** the margin over the built choice is +8 [-11, +27]
(direct) and +4 [-16, +26] (mixed) tickets, i.e. no difference, while the logistic regression names the top 1 less often (-44 and -41 tickets, intervals below zero), has fewer tickets at 5% alerts (399 against 423 direct) and is
the slowest to fit (3,539 s direct). No classifier is shown better than the built XGBoost on any main measure; the sequence net is level with it (as in step 19d).

## Deviations and things to know

* 8 settings instead of 16 for every algorithm (see above). Single seed (0) everywhere, including the sequence net.
* Early warning (alerts at 1% and 5%, days of warning) is measured in the frame world (`DM.fleet_flag`, frame weights restore the fleet rate), as in seq_v1 and link_v2; the whole-fleet simulation was not repeated for every algorithm.
* Logistic regression with the saga solver uses tol 1e-3 (the default tolerance took about 12 min per fit at 2000 iterations); XGBoost and LightGBM stop early on AUC of a stratified 10% of the fit rows (log-loss stopping with class weights stopped at the first tree).
* The sequence arm is the TCN (it did better than the GRU in step 19d: 1,164 against 1,147 tickets); `hidden` = channels; each fit stops early on its own last two weeks; tensors were rebuilt for this step and deleted at the end.
* Detectors: stability cannot separate deterministic detectors (tie to the first setting). The ML detectors read the capped distances of the robust z-score (not raw columns).
* The cross-validation ROC-AUC of the classifier tables is a mean over folds and issues of the calibrated held-out scores and is not comparable to the validation ROC-AUC.
* Not done: a learned ranker without the PageRank input; a second seed; the 16-setting search.

## Time

KG tuning 17 min (plus the earlier evaluation), detector inputs 5 min, detectors 0.71 h (31 settings), classifiers about 15 h (direct 5.2 h in stage 0 and 8.5 h in stage 1, most of it logistic regression, random forest and the
sequence net; mixed 1.5 h), tables 12 min. The run stopped once at the 20 GB disk floor (swap 9 GB) and once by request.
