# Settings tried and chosen (for mentor review)

Copied from saved results only; nothing was rerun or recomputed. **NOT FOUND** = the value was not saved.

**Sources**
- Tuning run used by the production model: `outputs/tuning/runs/2026-10-12/` (v4 retune; `tuned_params.json` generated 2026-10-12 01:14). Every study (1-10) and the tie tests (study 11) are in this folder, so no older run was needed.
- Fixed-setting checks: `outputs/thesis/results/sensitivity_fixed_settings.md`.
- Similar-ticket search and duplicate grouping: `outputs/thesis/results/vectordb_retrieval.csv`, `grouping.md`, `grouping_threshold.md` / `.csv`, `grouping_duplicates.md` / `.csv`, `retrieval.md` / `retrieval_paired.csv`.

**How to read the tables**
- Selection weeks are 2026-W35 and 2026-W36; 2026-W37 is held back and never used to choose.
- "Score week 1" = scored on W35 (model trained on W36); "Score week 2" = scored on W36 (model trained on W35). "Mean" = the saved mean of the two.
- "Best mean score among settings with each value" = the highest saved mean score of any setting that uses that value (lowest for Brier and shortfall, where lower is better).
- Tie test (study 11): top options re-scored on the selection rows; paired bootstrap; "tied" = the 95% CI of the difference contains 0.

---

## 1. History window and minimum days of data (study 1)

**A)** Chooses how many days of history each device window uses and how many days of data a device needs. Score: mean cross-week ROC-AUC (W35 / W36). 8 valid combinations (14-day window with 14-day minimum is impossible). Run `2026-10-12`. Model fixed to the pre-tuning default (Random Forest).

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Random Forest (fixed) | History window in days (LOOKBACK) | 14, 21, 30 | 30 | 14: 0.6642; 21: 0.6804; 30: 0.6982 |
| Random Forest (fixed) | Minimum days of data (MIN_COVERAGE) | 3, 7, 14 | 3 | 3: 0.6982; 7: 0.6868; 14: 0.6938 |

**C) Best setting of each algorithm**

| Algorithm | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Random Forest | 30-day window, at least 3 days of data | 0.7084 | 0.6881 | 0.6982 | NOT FOUND (study 1 does not score W37) |

**D)** Winner: 30 days / 3 days (0.6982). Runner-up: 30 days / 14 days (0.6938). Tie-test re-score: 0.6970 vs 0.6923, difference -0.0048 (95% CI -0.0171 to +0.0071): **tied**. The previous product setting (30 / 7) was significantly worse (-0.0125, CI -0.0249 to -0.0011).

---

## 2. Prediction model: every algorithm and its full grid (study 2)

**A)** Chooses the algorithm and settings that rank devices likely to file a device-health ticket. Score: mean cross-week ROC-AUC (W35 / W36). 297 settings over 10 algorithms (LightGBM and XGBoost were not installed, so not tried). Run `2026-10-12`. Chosen with 400 trees; production refits the same settings with 2,000 trees (fixed setting STABLE_TREES).

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Baseline (most frequent) | (no settings) | - | - | 0.5000 |
| Gaussian NB | Variance smoothing (var_smoothing) | 1e-09, 1e-08, 1e-07, 1e-06 | 1e-09 | 1e-09: 0.5686; 1e-08: 0.5686; 1e-07: 0.5686; 1e-06: 0.5686 |
| Logistic Regression | Inverse regularisation strength (C) | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 | 0.1 | 0.03: 0.6518; 0.1: 0.6575; 0.3: 0.6313; 1: 0.6026; 3: 0.5916; 10: 0.5847; 30: 0.5800; 100: 0.5784 |
| Logistic Regression | Class weighting (class_weight) | none, balanced | none | none: 0.6575; balanced: 0.6316 |
| Logistic Regression | Penalty type (penalty) | l1, l2 | l1 | l1: 0.6575; l2: 0.6246 |
| Linear SVM | Inverse regularisation strength (C) | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 | 0.03 | 0.03: 0.5921; 0.1: 0.5860; 0.3: 0.5807; 1: 0.5784; 3: 0.5777; 10: 0.5777; 30: 0.5780; 100: 0.5788 |
| Linear SVM | Class weighting (class_weight) | none, balanced | balanced | none: 0.5699; balanced: 0.5921 |
| SGD | Regularisation strength (alpha) | 1e-05, 0.0001, 0.001, 0.01 | 0.01 | 1e-05: 0.5710; 0.0001: 0.5670; 0.001: 0.6012; 0.01: 0.6547 |
| SGD | Class weighting (class_weight) | none, balanced | none | none: 0.6547; balanced: 0.6119 |
| SGD | Loss function (loss) | log_loss, hinge, modified_huber | log_loss | log_loss: 0.6547; hinge: 0.6542; modified_huber: 0.6519 |
| SGD | Penalty type (penalty) | l1, l2, elasticnet | elasticnet | l1: 0.5744; l2: 0.6542; elasticnet: 0.6547 |
| K-Nearest Neighbors | Distance measure (metric) | euclidean, manhattan | manhattan | euclidean: 0.6108; manhattan: 0.6285 |
| K-Nearest Neighbors | Number of neighbours (n_neighbors) | 5, 15, 25, 45 | 45 | 5: 0.5108; 15: 0.5512; 25: 0.5714; 45: 0.6285 |
| K-Nearest Neighbors | Neighbour weighting (weights) | uniform, distance | uniform | uniform: 0.6285; distance: 0.6244 |
| Decision Tree | Class weighting (class_weight) | none, balanced | none | none: 0.6538; balanced: 0.6181 |
| Decision Tree | Split quality measure (criterion) | gini, entropy | gini | gini: 0.6538; entropy: 0.6181 |
| Decision Tree | Maximum tree depth (max_depth) | 5, 10, 20, none | 5 | 5: 0.6538; 10: 0.6149; 20: 0.5628; none: 0.5432 |
| Decision Tree | Minimum samples per leaf (min_samples_leaf) | 1, 5, 20 | 5 | 1: 0.6523; 5: 0.6538; 20: 0.6260 |
| Random Forest | Class weighting (class_weight) | balanced, balanced_subsample | balanced | balanced: 0.6999; balanced_subsample: 0.6992 |
| Random Forest | Maximum tree depth (max_depth) | 10, 20, none | 10 | 10: 0.6999; 20: 0.6982; none: 0.6921 |
| Random Forest | Features tried per split (max_features) | sqrt, 0.3 | sqrt | sqrt: 0.6999; 0.3: 0.6992 |
| Random Forest | Minimum samples per leaf (min_samples_leaf) | 1, 5 | 5 | 1: 0.6959; 5: 0.6999 |
| Random Forest | Number of trees (n_estimators) | 200, 400 | 400 | 200: 0.6984; 400: 0.6999 |
| Extra Trees | Class weighting (class_weight) | balanced, balanced_subsample | balanced | balanced: 0.6853; balanced_subsample: 0.6853 |
| Extra Trees | Maximum tree depth (max_depth) | 10, 20, none | 20 | 10: 0.6788; 20: 0.6853; none: 0.6814 |
| Extra Trees | Minimum samples per leaf (min_samples_leaf) | 1, 5 | 5 | 1: 0.6697; 5: 0.6853 |
| Extra Trees | Number of trees (n_estimators) | 200, 400 | 400 | 200: 0.6828; 400: 0.6853 |
| Hist Gradient Boosting | L2 penalty (l2_regularization) | 0.0, 1.0 | 0.0 | 0.0: 0.6757; 1.0: 0.6751 |
| Hist Gradient Boosting | Learning rate (learning_rate) | 0.03, 0.1, 0.3 | 0.03 | 0.03: 0.6757; 0.1: 0.6528; 0.3: 0.6374 |
| Hist Gradient Boosting | Maximum tree depth (max_depth) | 6, 12, none | 12 | 6: 0.6622; 12: 0.6757; none: 0.6751 |
| Hist Gradient Boosting | Boosting rounds (max_iter) | 200, 400 | 200 | 200: 0.6757; 400: 0.6666 |

"Chosen value" for algorithms other than Random Forest = the value in that algorithm's best setting.

**C) Best setting of each algorithm**

| Algorithm | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Random Forest | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.7074 | 0.6923 | 0.6999 | 0.6838 |
| Extra Trees | class_weight=balanced, max_depth=20, min_samples_leaf=5, n_estimators=400 | 0.6946 | 0.6761 | 0.6853 | 0.6514 |
| Hist Gradient Boosting | l2_regularization=0.0, learning_rate=0.03, max_depth=12, max_iter=200 | 0.6719 | 0.6794 | 0.6757 | 0.6549 |
| Logistic Regression | C=0.1, class_weight=none, penalty=l1 | 0.6721 | 0.6429 | 0.6575 | 0.6499 |
| SGD | alpha=0.01, class_weight=none, loss=log_loss, penalty=elasticnet | 0.6460 | 0.6634 | 0.6547 | 0.6419 |
| Decision Tree | class_weight=none, criterion=gini, max_depth=5, min_samples_leaf=5 | 0.6478 | 0.6597 | 0.6538 | 0.6597 |
| K-Nearest Neighbors | metric=manhattan, n_neighbors=45, weights=uniform | 0.6239 | 0.6330 | 0.6285 | 0.6147 |
| Linear SVM | C=0.03, class_weight=balanced | 0.6148 | 0.5694 | 0.5921 | 0.4308 |
| Gaussian NB | var_smoothing=1e-09 | 0.6204 | 0.5168 | 0.5686 | 0.5937 |
| Baseline (most frequent) | - | 0.5000 | 0.5000 | 0.5000 | 0.5000 |

**D)** Winner: Random Forest (balanced, depth 10, sqrt, leaf 5, 400 trees), tie-test value 0.6999. Runner-up: Random Forest with balanced_subsample, depth 10, max_features 0.3, leaf 5, 400 trees (0.6992); difference -0.0007 (CI -0.0093 to +0.0068): **tied**. All five top options were Random Forest settings and all four others were tied with the winner; the tie-break was the highest mean. Best other algorithm: Extra Trees (0.6853).

---

## 3. Extra inputs: device profile and onset features (studies 9 and 10)

**A)** Chooses whether to add onset features (last 3 days vs the device's own earlier days; study 9) and the device profile (model, make, chassis, OS; study 10). Score: mean cross-week ROC-AUC (W35 / W36). Adoption rule: gain >= +0.02 on the mean AND better on both weeks. Settings tried: 3 feature sets each (study 10 also has a hardware-model-rate baseline). Run `2026-10-12`. Study 9 uses its own device set (9,215 devices), so its numbers are not comparable with study 10 (13,653 devices).

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Predictor (study 9) | Onset features (onset) | Base (135), Base + onset (150), Onset only (15) | Base (135) (onset = false) | Base: 0.7630; Base + onset: 0.7601; Onset only: 0.5884 |
| Predictor (study 10) | Device profile (profile) | Telemetry (135), Telemetry + profile (139), Profile only (4) | Telemetry (135) (profile = false) | Telemetry: 0.6999; Telemetry + profile: 0.7070; Profile only: 0.6748 |

**C) Best setting of each feature set**

| Study | Feature set | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| 9 | Base (135) | 0.7627 | 0.7634 | 0.7630 | 0.7652 |
| 9 | Base + onset (150) | 0.7614 | 0.7587 | 0.7601 | 0.7680 |
| 9 | Onset only (15) | 0.5841 | 0.5928 | 0.5884 | 0.6392 |
| 10 | Telemetry (135) | 0.7074 | 0.6923 | 0.6999 | 0.6838 |
| 10 | Telemetry + profile (139) | 0.7126 | 0.7013 | 0.7070 | 0.7104 |
| 10 | Profile only (4) | 0.7137 | 0.6359 | 0.6748 | 0.6964 |
| 10 | Baseline: hardware-model ticket rate | 0.6973 | 0.6745 | 0.6859 | 0.6983 |

**D)**
- **Study 9:** winner Base (135). Runner-up Base + onset: mean gain -0.0030; tie-test re-score 0.6999 vs 0.6962, difference -0.0037 (CI -0.0112 to +0.0039): **tied**. Not adopted.
- **Study 10:** winner Telemetry (135), by the adoption rule. Runner-up Telemetry + profile scored higher: gain +0.0071, better on both weeks; tie-test difference +0.0071 (CI -0.0033 to +0.0159): **tied**. Not adopted because the gain is below +0.02. The saved W37 difference CI is +0.0138 to +0.0384 (report only).

---

## 4. Calibration methods (study 8, part 1)

**A)** Chooses how the Random Forest score is turned into a probability. Score: mean Brier score over W35 / W36 (lower is better); methods within 1% of the lowest count as tied and the simplest wins. 8 methods tried. Run `2026-10-12`.

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value (Brier, lower is better) |
|---|---|---|---|---|
| Calibrator on the Random Forest score | Calibration method (method) | none, platt, logit, beta, histogram (10 equal-mass bins), isotonic, cv_sigmoid (5 folds), cv_isotonic (5 folds) | platt | none: 0.0427; platt: 0.0249; logit: 0.0247; beta: 0.0247; histogram: 0.0247; isotonic: 0.0248; cv_sigmoid: 0.0248; cv_isotonic: 0.0248 |

**C) Best setting of each algorithm**

| Algorithm | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| None (raw score) | - | 0.0450 | 0.0405 | 0.0427 | 0.0617 |
| Platt (sigmoid on score) | - | 0.0282 | 0.0217 | 0.0249 | 0.0276 |
| Logit scaling | - | 0.0281 | 0.0213 | 0.0247 | 0.0277 |
| Beta calibration | - | 0.0281 | 0.0214 | 0.0247 | 0.0277 |
| Histogram binning | 10 equal-mass bins | 0.0281 | 0.0213 | 0.0247 | 0.0277 |
| Isotonic regression | - | 0.0281 | 0.0214 | 0.0248 | 0.0277 |
| CV ensemble + sigmoid | 5 folds | 0.0282 | 0.0214 | 0.0248 | 0.0277 |
| CV ensemble + isotonic | 5 folds | 0.0281 | 0.0214 | 0.0248 | 0.0277 |

**D)** Winner: Platt (0.0249). Runner-up: Histogram binning, tie-test value 0.0247; difference -0.0002 (CI -0.0003 to -0.0001): **not tied** (Histogram, Logit, Beta and Isotonic all have a significantly lower Brier). Platt was kept because it is within 1% of the lowest and is the simplest. W37 Brier: Platt 0.0276 vs raw 0.0617.

---

## 5. Probability tier rules (study 8, part 2)

**A)** Chooses the rule that sets the tier cut-offs (targets: Critical 80%, High 60%, Elevated 40% precision). Score: mean shortfall below target over the three tiers (lower is better; ties within 0.01 go to the rule that flags more devices). 5 rules x 8 calibrations = 40 pairs; the rule is chosen on the chosen calibration (Platt). Run `2026-10-12`. Fixed: Wilson bound 90%, bootstrap 200 resamples.

**B) Settings tried** (dev shortfall, with average devices flagged per tier in brackets)

| Algorithm (cut-off rule) | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value (shortfall, lower is better) |
|---|---|---|---|---|
| Cumulative precision on training OOF (cumulative) | Calibration (cal) | none, platt, logit, beta, histogram, isotonic, cv_sigmoid, cv_isotonic | platt | all 8: 0.600 [0] |
| Wilson lower bound 90% (wilson) | Calibration (cal) | same 8 | platt | all 8: 0.600 [0] |
| Bootstrap median, 200 resamples (bootstrap) | Calibration (cal) | same 8 | platt | all 8: 0.600 [0] |
| Calibrated probability >= target (probability) | Calibration (cal) | same 8 | platt | none: 0.585 [34]; other 7: 0.600 [0] |
| Expected precision on the scored population (expected) | Calibration (cal) | same 8 | platt | none: 0.582 [85]; other 7: 0.600 [0] |

**C) Best setting of each rule**

| Algorithm (cut-off rule) | Best setting | Score week 1 | Score week 2 | Mean (dev shortfall, devices flagged) | Held-back week W37 (shortfall, flagged) |
|---|---|---|---|---|---|
| Cumulative (chosen) | on Platt | NOT FOUND | NOT FOUND | 0.600, 0 | 0.600, 0 |
| Wilson lower bound | on Platt | NOT FOUND | NOT FOUND | 0.600, 0 | 0.600, 0 |
| Bootstrap median | on Platt | NOT FOUND | NOT FOUND | 0.600, 0 | 0.600, 0 |
| Calibrated probability >= target | raw score (none) | NOT FOUND | NOT FOUND | 0.585, 34 | 0.487, 129 |
| Expected precision | raw score (none) | NOT FOUND | NOT FOUND | 0.582, 85 | 0.542, 315 |

**D)** Winner: cumulative precision on Platt (0.600, 0 devices flagged). Runner-up: every other rule on Platt ties exactly at 0.600 with 0 flagged, so no tier reaches its target on either development week or on W37. Tie test: NOT FOUND (study 11 covers calibration only). The product now uses alert budgets (High = top 10, Elevated = top 50 a day; setting ALERT_CAPACITY) instead of probability tiers.

---

## 6. Knowledge graph settings (study 4)

**A)** Chooses how the knowledge graph names the likely issue and usual fix for a flagged device. Score: development combined useful accuracy = mean of issue accuracy and fix accuracy (abstaining counts as wrong); patterns mined on one week and judged on the other. 36 settings (27 pattern, 9 cases). Run `2026-10-12`.

**B) Settings tried**

| Algorithm (method) | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Pattern mining (pattern) | Symptom threshold, percentile of the healthy fleet (symptom_pct) | 80, 90, 95 | not chosen (its best: 80) | 80: 0.3998; 90: 0.3314; 95: 0.2721 |
| Pattern mining (pattern) | Minimum devices per pattern (min_support) | 15, 30, 60 | not chosen (its best: 15) | 15: 0.3998; 30: 0.3998; 60: 0.3998 |
| Pattern mining (pattern) | Pattern ranking (scoring) | lift, lift_log_support, wilson | not chosen (its best: lift_log_support) | lift: 0.3746; lift_log_support: 0.3998; wilson: 0.3998 |
| Similar past cases (cases) | Symptom threshold (symptom_pct) | 80, 90, 95 | 80 | 80: 0.4801; 90: 0.4520; 95: 0.3092 |
| Similar past cases (cases) | Similar past cases used (k) | 5, 15, 30 | 30 | 5: 0.4036; 15: 0.4332; 30: 0.4801 |

The saved decision also records min_support = 30 and scoring = lift_log_support; the cases method does not vary them.

**C) Best setting of each method**

| Algorithm (method) | Best setting | Score week 1 | Score week 2 | Mean (dev combined) | Held-back week W37 (combined) |
|---|---|---|---|---|---|
| Similar past cases | p80, k=30 | NOT FOUND | NOT FOUND | 0.4801 (issue 0.5819, fix 0.3784) | 0.4415 (issue 0.5496, fix 0.3333) |
| Pattern mining | p80, support 15, lift_log_support | NOT FOUND | NOT FOUND | 0.3998 (issue 0.5634, fix 0.2361) | 0.3997 (issue 0.5267, fix 0.2727) |
| Baseline: always the most common answer | - | NOT FOUND | NOT FOUND | issue 0.5896, fix 0.4906 (combined NOT FOUND) | issue 0.5725, fix 0.3333 |

**D)** Winner: cases, p80, k=30 (0.4801). Runner-up: cases, p90, k=30 (0.4520); difference -0.0281 (CI -0.0797 to +0.0199): **tied**. The tie-break was the highest combined accuracy, then the knowledge-graph-only AUC. Note: on issue type the knowledge graph does not beat "always the most common issue".

---

## 7. Text model: every algorithm and the word settings (study 3)

**A)** Chooses the text model that predicts a hardware root cause from ticket words. Score: mean cross-week ROC-AUC, validated on ticket templates the training week did not contain. 264 settings over 7 algorithms. Run `2026-10-12`. Held-back = W37 tickets on unseen templates (4,372 tickets).

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Logistic Regression | Inverse regularisation strength (C) | 0.3, 1, 3, 10, 30 | 3 | 0.3: 0.9728; 1: 0.9747; 3: 0.9752; 10: 0.9743; 30: 0.9726 |
| Logistic Regression | Class weighting (class_weight) | none, balanced | none | none: 0.9752; balanced: 0.9749 |
| Logistic Regression | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9752; 3: 0.9751 |
| Logistic Regression | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 2) | (1, 1): 0.9750; (1, 2): 0.9752 |
| Logistic Regression | Log-scaled word counts (sublinear_tf) | False, True | True | False: 0.9740; True: 0.9752 |
| Linear SVM | Inverse regularisation strength (C) | 0.1, 0.3, 1, 3 | 0.3 | 0.1: 0.9744; 0.3: 0.9747; 1: 0.9735; 3: 0.9714 |
| Linear SVM | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9747; 3: 0.9743 |
| Linear SVM | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 2) | (1, 1): 0.9744; (1, 2): 0.9747 |
| Linear SVM | Log-scaled word counts (sublinear_tf) | False, True | True | False: 0.9739; True: 0.9747 |
| SGD | Regularisation strength (alpha) | 1e-05, 0.0001, 0.001 | 0.0001 | 1e-05: 0.9738; 0.0001: 0.9747; 0.001: 0.9744 |
| SGD | Loss function (loss) | log_loss, modified_huber | log_loss | log_loss: 0.9747; modified_huber: 0.9744 |
| SGD | Minimum tickets per word (min_df) | 1, 3 | 3 | 1: 0.9746; 3: 0.9747 |
| SGD | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 2) | (1, 1): 0.9746; (1, 2): 0.9747 |
| SGD | Log-scaled word counts (sublinear_tf) | False, True | True | False: 0.9736; True: 0.9747 |
| Multinomial NB | Smoothing strength (alpha) | 0.01, 0.1, 0.3, 1.0 | 0.01 | 0.01: 0.9744; 0.1: 0.9742; 0.3: 0.9734; 1.0: 0.9715 |
| Multinomial NB | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9744; 3: 0.9737 |
| Multinomial NB | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 2) | (1, 1): 0.9742; (1, 2): 0.9744 |
| Multinomial NB | Log-scaled word counts (sublinear_tf) | False, True | False | False: 0.9744; True: 0.9738 |
| Complement NB | Smoothing strength (alpha) | 0.1, 0.3, 1.0 | 0.1 | 0.1: 0.9742; 0.3: 0.9734; 1.0: 0.9715 |
| Complement NB | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9742; 3: 0.9736 |
| Complement NB | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 1) | (1, 1): 0.9742; (1, 2): 0.9731 |
| Complement NB | Log-scaled word counts (sublinear_tf) | False, True | False | False: 0.9742; True: 0.9737 |
| Ridge | Regularisation strength (alpha) | 0.3, 1.0, 3.0 | 3.0 | 0.3: 0.9728; 1.0: 0.9745; 3.0: 0.9751 |
| Ridge | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9751; 3: 0.9744 |
| Ridge | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 1) | (1, 1): 0.9751; (1, 2): 0.9747 |
| Ridge | Log-scaled word counts (sublinear_tf) | False, True | True | False: 0.9742; True: 0.9751 |
| Passive Aggressive | Inverse regularisation strength (C) | 0.01, 0.03, 0.1 | 0.01 | 0.01: 0.9732; 0.03: 0.9729; 0.1: 0.9711 |
| Passive Aggressive | Minimum tickets per word (min_df) | 1, 3 | 1 | 1: 0.9732; 3: 0.9724 |
| Passive Aggressive | Word n-gram range (ngram_range) | (1, 1), (1, 2) | (1, 2) | (1, 1): 0.9724; (1, 2): 0.9732 |
| Passive Aggressive | Log-scaled word counts (sublinear_tf) | False, True | True | False: 0.9722; True: 0.9732 |

"Chosen value" for algorithms other than Logistic Regression = the value in that algorithm's best setting.

**C) Best setting of each algorithm** (per-week scores were not saved for this study)

| Algorithm | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back W37 (unseen templates) |
|---|---|---|---|---|---|
| Logistic Regression | C=3, class_weight=none, min_df=1, ngram_range=(1, 2), sublinear_tf=True | NOT FOUND | NOT FOUND | 0.9752 | 0.9784 |
| Ridge | alpha=3.0, min_df=1, ngram_range=(1, 1), sublinear_tf=True | NOT FOUND | NOT FOUND | 0.9751 | 0.9773 |
| Linear SVM | C=0.3, min_df=1, ngram_range=(1, 2), sublinear_tf=True | NOT FOUND | NOT FOUND | 0.9747 | 0.9780 |
| SGD | alpha=0.0001, loss=log_loss, min_df=3, ngram_range=(1, 2), sublinear_tf=True | NOT FOUND | NOT FOUND | 0.9747 | 0.9762 |
| Multinomial NB | alpha=0.01, min_df=1, ngram_range=(1, 2), sublinear_tf=False | NOT FOUND | NOT FOUND | 0.9744 | 0.9765 |
| Complement NB | alpha=0.1, min_df=1, ngram_range=(1, 1), sublinear_tf=False | NOT FOUND | NOT FOUND | 0.9742 | 0.9769 |
| Passive Aggressive | C=0.01, min_df=1, ngram_range=(1, 2), sublinear_tf=True | NOT FOUND | NOT FOUND | 0.9732 | 0.9754 |

**D)** Winner: Logistic Regression, C=3, min_df=1, word pairs, log-scaled counts (0.9752). Runner-up: the same with min_df=3 (0.9751); difference -0.0001 (CI -0.0005 to +0.0003): **tied**. Best other algorithm: Ridge (tie-test 0.9749, difference -0.0003, CI -0.0011 to +0.0006): tied. The tie-break was the highest mean. For reference, a random (not template-held-out) split gives 0.9893.

---

## 8. Combining text and health scores (study 5)

**A)** Chooses how the ticket-text score and the device-health (telemetry) score are combined into one triage score. Score: mean ROC-AUC over 25 device-grouped folds (5x5 repeated CV, 1,556 tickets on 1,290 devices), not over weeks; the one-standard-error rule picks the simplest method. 16 methods plus a 21-point fixed-weight curve. Run `2026-10-12`.

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Fixed weighted average | Text weight (w_text) | 0.00 to 1.00 in steps of 0.05 | 1.00 (= text only) | 0.00: 0.3437; 0.05: 0.4242; 0.10: 0.5177; 0.15: 0.6237; 0.20: 0.7221; 0.25: 0.8054; 0.30: 0.8683; 0.35: 0.9068; 0.40: 0.9276; 0.45: 0.9404; 0.50: 0.9484; 0.55: 0.9545; 0.60: 0.9583; 0.65: 0.9610; 0.70: 0.9631; 0.75: 0.9645; 0.80: 0.9653; 0.85: 0.9660; 0.90: 0.9665; 0.95: 0.9669; 1.00: 0.9670 |
| Tuned weight (grid search) | Text weight learned per fold (w_text) | 0 to 1, step 0.05 | learned (average 0.98) | 0.9668 |
| All other methods | (weights learned or none) | - | - | see C |

**C) Best setting of each method** (no week folds and no held-back week in this study)

| Method | Setting (average text weight) | Score week 1 | Score week 2 | Mean AUC (± SD over 25 folds) | Held-back week |
|---|---|---|---|---|---|
| LogReg-coefficient weights | 0.97 | n/a (folds by device) | n/a | 0.9671 (0.0102) | NOT FOUND |
| Plan average (A+B)/2 | 0.97 | n/a | n/a | 0.9671 (0.0101) | NOT FOUND |
| Text only (chosen) | - | n/a | n/a | 0.9670 (0.0100) | NOT FOUND |
| AUC-proportional weights (previous rule) | 0.98 | n/a | n/a | 0.9670 (0.0101) | NOT FOUND |
| Stacking (logistic) | - | n/a | n/a | 0.9668 (0.0101) | NOT FOUND |
| Tuned weight (grid search) | 0.98 | n/a | n/a | 0.9668 (0.0101) | NOT FOUND |
| Rank average (Borda) | 0.99 | n/a | n/a | 0.9666 (0.0098) | NOT FOUND |
| Stacking (logistic + interaction) | - | n/a | n/a | 0.9665 (0.0102) | NOT FOUND |
| Calibrated average (isotonic) | - | n/a | n/a | 0.9651 (0.0113) | NOT FOUND |
| Stacking (gradient boosting) | - | n/a | n/a | 0.9634 (0.0114) | NOT FOUND |
| Calibrated average (Platt) | - | n/a | n/a | 0.9536 (0.0163) | NOT FOUND |
| Noisy-OR | - | n/a | n/a | 0.9522 (0.0142) | NOT FOUND |
| Equal weights (0.5 / 0.5) | 0.50 | n/a | n/a | 0.9484 (0.0148) | NOT FOUND |
| Max (OR logic) | - | n/a | n/a | 0.9451 (0.0151) | NOT FOUND |
| Geometric mean (AND logic) | - | n/a | n/a | 0.8840 (0.0118) | NOT FOUND |
| Telemetry only | - | n/a | n/a | 0.3437 (0.0478) | NOT FOUND |

Stress test (text on unseen templates) also picked Text only (0.9538).

**D)** Winner: Text only (0.9670). Runner-up: LogReg-coefficient weights (0.9671); tie-test difference +0.0000 (CI -0.0006 to +0.0006): **tied** (all top 5 tied). The one-standard-error rule picks the simplest method, text only.

---

## 9. Likely fix for open tickets (study 7, open-ticket board)

**A)** Chooses the method that names the likely fix (root cause) when a ticket opens (text + telemetry). Score: mean macro-F1 over W35 / W36; the winner must also have top-1 and top-3 accuracy at least as good as the class-prior baseline. 307 settings in 7 method types. Run `2026-10-12`. "Chosen value" below = the value in that method's best setting; the chosen production method is the text classifier.

**B) Settings tried** (grouped by method type)

| Method type: method | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Text classifier: Logistic Regression | Inverse regularisation strength (C) | 0.3, 1, 3, 10 | 3 | 0.3: 0.336; 1: 0.361; 3: 0.377; 10: 0.374 |
| Text classifier: Logistic Regression | Class weighting (class_weight) | none, balanced | balanced | none: 0.348; balanced: 0.377 |
| Text classifier: Complement NB | Smoothing strength (alpha) | 0.1, 0.3, 1.0 | 0.1 | 0.1: 0.335; 0.3: 0.311; 1.0: 0.270 |
| Similar-case vote: text (TF-IDF cosine) | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 5 | 1: 0.343; 3: 0.346; 5: 0.360; 10: 0.339; 20: 0.326; 40: 0.290 |
| Similar-case vote: text (TF-IDF cosine) | Vote weighting (weighting) | similarity, uniform | similarity | similarity: 0.360; uniform: 0.343 |
| Hybrid text + telemetry similarity | Text share of similarity (alpha) | 0.0 to 1.0, step 0.1 | 1.0 | 0.0: 0.156; 0.1: 0.178; 0.2: 0.189; 0.3: 0.202; 0.4: 0.229; 0.5: 0.246; 0.6: 0.284; 0.7: 0.305; 0.8: 0.321; 0.9: 0.328; 1.0: 0.339 |
| Hybrid text + telemetry similarity | Past tickets that vote (k) | 10, 20 | 10 | 10: 0.339; 20: 0.326 |
| Hybrid text + telemetry similarity | Telemetry similarity (tel_spec.sim) | cosine, importance, rf | rf | cosine: 0.339; importance: 0.339; rf: 0.339 |
| Late fusion (probability average) | Text weight (w) | 0.1 to 0.9, step 0.1 | 0.9 | 0.1: 0.216; 0.2: 0.243; 0.3: 0.272; 0.4: 0.285; 0.5: 0.303; 0.6: 0.328; 0.7: 0.326; 0.8: 0.329; 0.9: 0.331 |
| Early fusion (joint features) | Text dimensions (dims) | 50, 100 | 50 | 50: 0.315; 100: 0.305 |
| Early fusion (joint features) | Combiner model (model) | HistGB, LogReg | HistGB | HistGB: 0.315; LogReg: 0.241 |
| Stacking | (1 setting) | - | - | 0.286 |
| Similar-case vote: random-forest proximity | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 3 | 1: 0.168; 3: 0.181; 5: 0.171; 10: 0.171; 20: 0.170; 40: 0.163 |
| Similar-case vote: random-forest proximity | Forest leaf size (leaf) | 1, 5, 20 | 1 | 1: 0.181; 5: 0.161; 20: 0.163 |
| Similar-case vote: random-forest proximity | Vote weighting (weighting) | similarity, uniform | similarity | similarity: 0.181; uniform: 0.179 |
| Similar-case vote: learned metric (NCA) | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 3 | 1: 0.143; 3: 0.165; 5: 0.143; 10: 0.148; 20: 0.131; 40: 0.122 |
| Similar-case vote: learned metric (NCA) | Dimensions kept (n) | 10, 30 | 10 | 10: 0.165; 30: 0.163 |
| Similar-case vote: learned metric (NCA) | Vote weighting (weighting) | similarity, uniform | similarity | similarity: 0.165; uniform: 0.156 |
| Similar-case vote: PCA-whitened distance | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 5 | 1: 0.138; 3: 0.156; 5: 0.161; 10: 0.143; 20: 0.130; 40: 0.126 |
| Similar-case vote: PCA-whitened distance | Dimensions kept (n) | 10, 20, 40 | 20 | 10: 0.147; 20: 0.161; 40: 0.142 |
| Similar-case vote: PCA-whitened distance | Vote weighting (weighting) | similarity, uniform | similarity | similarity: 0.161; uniform: 0.156 |
| Similar-case vote: standardised telemetry distance | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 3 | 1: 0.148; 3: 0.159; 5: 0.151; 10: 0.149; 20: 0.140; 40: 0.134 |
| Similar-case vote: standardised telemetry distance | Distance measure (sim) | cosine, euclidean, manhattan | cosine | cosine: 0.159; euclidean: 0.149; manhattan: 0.155 |
| Similar-case vote: standardised telemetry distance | Vote weighting (weighting) | similarity, uniform | uniform | similarity: 0.150; uniform: 0.159 |
| Similar-case vote: supervised feature weighting | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 3 | 1: 0.130; 3: 0.144; 5: 0.134; 10: 0.142; 20: 0.134; 40: 0.128 |
| Similar-case vote: supervised feature weighting | Vote weighting (weighting) | similarity, uniform | uniform | similarity: 0.142; uniform: 0.144 |
| Similar-case vote: symptom overlap (Jaccard) | Past tickets that vote (k) | 1, 3, 5, 10, 20, 40 | 3 | 1: 0.131; 3: 0.132; 5: 0.121; 10: 0.116; 20: 0.113; 40: 0.107 |
| Similar-case vote: symptom overlap (Jaccard) | Symptom percentile (pct) | 80, 90, 95 | 80 | 80: 0.132; 90: 0.097; 95: 0.094 |
| Similar-case vote: symptom overlap (Jaccard) | Vote weighting (weighting) | similarity, uniform | uniform | similarity: 0.131; uniform: 0.132 |
| Telemetry classifier: Random Forest | Class weighting (class_weight) | none, balanced | balanced | none: 0.146; balanced: 0.174 |
| Telemetry classifier: Random Forest | Maximum tree depth (max_depth) | 10, none | none | 10: 0.171; none: 0.174 |
| Telemetry classifier: Random Forest | Minimum samples per leaf (min_samples_leaf) | 1, 5 | 5 | 1: 0.168; 5: 0.174 |
| Telemetry classifier: Extra Trees | Class weighting (class_weight) | none, balanced | balanced | none: 0.154; balanced: 0.173 |
| Telemetry classifier: Extra Trees | Minimum samples per leaf (min_samples_leaf) | 1, 5 | 1 | 1: 0.173; 5: 0.164 |
| Telemetry classifier: Hist Gradient Boosting | Learning rate (learning_rate) | 0.05, 0.1 | 0.05 | 0.05: 0.144; 0.1: 0.141 |
| Telemetry classifier: Hist Gradient Boosting | Maximum tree depth (max_depth) | 3, none | 3 | 3: 0.144; none: 0.141 |
| Telemetry classifier: Logistic Regression | Inverse regularisation strength (C) | 0.1, 1, 10 | 10 | 0.1: 0.129; 1: 0.130; 10: 0.131 |
| Telemetry classifier: Logistic Regression | Class weighting (class_weight) | none, balanced | balanced | none: 0.130; balanced: 0.131 |
| Telemetry classifier: Gaussian NB / class-prior baseline | (1 setting each) | - | - | Gaussian NB: 0.080; baseline: 0.051 |

**C) Best setting of each method** (macro-F1)

| Method type: method (settings tried) | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Text classifier: Logistic Regression (8) | C=3, class_weight=balanced | 0.420 | 0.334 | 0.377 | 0.470 |
| Similar-case vote: TF-IDF cosine (12) | k=5, similarity | 0.398 | 0.322 | 0.360 | 0.417 |
| Hybrid text + telemetry similarity (66) | text share 1.0, random-forest proximity (leaf 5), k=10 | 0.359 | 0.319 | 0.339 | 0.401 |
| Text classifier: Complement NB (3) | alpha=0.1 | 0.377 | 0.293 | 0.335 | 0.404 |
| Late fusion (9) | text weight 0.9 | 0.370 | 0.292 | 0.331 | 0.417 |
| Early fusion (4) | text SVD 50 + telemetry, HistGB | 0.343 | 0.287 | 0.315 | 0.392 |
| Stacking (1) | logistic over text + telemetry probabilities | 0.344 | 0.227 | 0.286 | 0.401 |
| Similar-case vote: random-forest proximity (36) | leaf 1, k=3, similarity | 0.172 | 0.189 | 0.181 | 0.180 |
| Telemetry classifier: Random Forest (8) | leaf 5, balanced, no depth limit | 0.161 | 0.187 | 0.174 | 0.206 |
| Telemetry classifier: Extra Trees (4) | leaf 1, balanced | 0.170 | 0.176 | 0.173 | 0.153 |
| Similar-case vote: NCA (24) | 10 dims, k=3, similarity | 0.156 | 0.175 | 0.165 | 0.175 |
| Similar-case vote: PCA-whitened (36) | 20 components, k=5, similarity | 0.156 | 0.166 | 0.161 | 0.131 |
| Similar-case vote: standardised distance (36) | cosine, k=3, uniform | 0.164 | 0.153 | 0.159 | 0.115 |
| Similar-case vote: supervised weighting (12) | k=3, uniform | 0.118 | 0.170 | 0.144 | 0.175 |
| Telemetry classifier: Hist Gradient Boosting (4) | learning_rate 0.05, max_depth 3 | 0.143 | 0.145 | 0.144 | 0.128 |
| Similar-case vote: Jaccard (36) | p80, k=3, uniform | 0.117 | 0.147 | 0.132 | 0.112 |
| Telemetry classifier: Logistic Regression (6) | C=10, balanced | 0.110 | 0.152 | 0.131 | 0.139 |
| Telemetry classifier: Gaussian NB (1) | - | 0.092 | 0.068 | 0.080 | 0.119 |
| Class-prior baseline (1) | - | 0.050 | 0.052 | 0.051 | 0.053 |

**D)** Winner: text Logistic Regression, C=3, balanced (tie-test 0.3771). Runner-up: the same with C=10 (0.3744); difference -0.0027 (CI -0.0136 to +0.0065): **tied**. C=1 and TF-IDF cosine k=5 were also tied. The tie-break was the top-3 floor, then the highest macro-F1. The reference tickets shown with it come from hybrid similarity with text share 0.9 and cosine telemetry, k=10 (dev reference precision@5 53.9%).

---

## 10. Likely fix for alerts (study 7, alert board and extra-table sets)

**A)** Chooses the method that names the likely fix for a predicted incident (telemetry only, device root causes only). Score: mean macro-F1 over W35 / W36 with the top-3 floor. 813 settings on the alert board; then 11 feature sets x 33 settings on the 756 cases with extra-table data. Run `2026-10-12`. Only the best of each method type is shown. The all-causes board is not used for alerts.

**B) Settings tried** (the setting shared by all methods: the class-prior blend)

| Method type: method | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Similar-case vote: random-forest proximity | Class-prior blend (prior_blend, λ) | 0.0, 0.2, 0.4, 0.6 | 0.2 (board winner) | 0.0: 0.244; 0.2: 0.243; 0.4: 0.233; 0.6: 0.232 |
| Similar-case vote: PCA-whitened distance | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.0: 0.230; 0.2: 0.227; 0.4: 0.227; 0.6: 0.227 |
| Similar-case vote: standardised distance | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.220 at every value |
| Similar-case vote: NCA | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.216 at every value |
| Similar-case vote: supervised weighting | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.0: 0.209; 0.2: 0.207; 0.4: 0.207; 0.6: 0.207 |
| Similar-case vote: Jaccard | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.0: 0.202; 0.2: 0.198; 0.4: 0.198; 0.6: 0.198 |
| Telemetry classifier: Random Forest | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.0 | 0.0: 0.235; 0.2: 0.188; 0.4: 0.165; 0.6: 0.143 |
| Telemetry classifier: Extra Trees | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.2 | 0.0: 0.230; 0.2: 0.231; 0.4: 0.168; 0.6: 0.151 |
| Telemetry classifier: Hist Gradient Boosting | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | 0.2 (production, with extras) | 0.0: 0.204; 0.2: 0.182; 0.4: 0.184; 0.6: 0.179 |
| Telemetry classifier: Logistic Regression | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.2 | 0.0: 0.198; 0.2: 0.202; 0.4: 0.197; 0.6: 0.194 |
| Telemetry classifier: Gaussian NB | Class-prior blend (λ) | 0.0, 0.2, 0.4, 0.6 | its best: 0.6 | 0.0: 0.135; 0.2: 0.135; 0.4: 0.135; 0.6: 0.140 |
| Feature set (extra Orion tables) | Extra table group (extra_groups) | none, all, extras only, and 8 single groups | Application performance | see the feature-set table below |

**C) Best setting of each method type, alert board** (macro-F1)

| Method type: method (settings tried) | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Similar-case vote: random-forest proximity (144) | leaf 5, k=3, similarity | 0.257 | 0.231 | 0.244 | 0.218 |
| Telemetry classifier: Random Forest (32) | leaf 5, balanced, no depth limit | 0.238 | 0.232 | 0.235 | 0.264 |
| Telemetry classifier: Extra Trees (16) | leaf 5, balanced, λ=0.2 | 0.240 | 0.221 | 0.231 | 0.232 |
| Similar-case vote: PCA-whitened (144) | 20 components, k=3, similarity | 0.231 | 0.229 | 0.230 | 0.220 |
| Similar-case vote: standardised distance (144) | manhattan, k=1, uniform | 0.200 | 0.239 | 0.220 | 0.195 |
| Similar-case vote: NCA (96) | 10 dims, k=1, uniform | 0.198 | 0.235 | 0.216 | 0.191 |
| Similar-case vote: supervised weighting (48) | k=3, similarity | 0.192 | 0.226 | 0.209 | 0.247 |
| Telemetry classifier: Hist Gradient Boosting (16) | learning_rate 0.1, max_depth 3 | 0.225 | 0.183 | 0.204 | 0.185 |
| Similar-case vote: Jaccard (144) | p80, k=3, uniform | 0.189 | 0.216 | 0.202 | 0.165 |
| Telemetry classifier: Logistic Regression (24) | C=1, balanced, λ=0.2 | 0.214 | 0.190 | 0.202 | 0.222 |
| Telemetry classifier: Gaussian NB (4) | λ=0.6 | 0.145 | 0.134 | 0.140 | 0.115 |
| Class-prior baseline (1) | - | 0.109 | 0.100 | 0.104 | 0.081 |

These are the highest macro-F1 per type. The board winner under the top-3 floor rule is random-forest proximity, leaf 5, k=10, similarity, λ=0.2: mean 0.239, W37 0.223 (acc@1 42.1%, acc@3 81.9% vs baseline 31.9% / 80.1%).

**Extra-table feature sets** (756 cases with extra-table data; best of 33 settings per set)

| Feature set | Best setting | Score week 1 (W35) | Score week 2 (W36) | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Base + Application performance (chosen) | Hist Gradient Boosting, λ=0.2 | 0.217 | 0.210 | 0.214 | 0.242 |
| Base + System event log | random-forest proximity (leaf 5), k=20, similarity, λ=0.2 | 0.233 | 0.194 | 0.213 | 0.212 |
| Base + Disk hygiene / SMART | random-forest proximity (leaf 5), k=20, similarity, λ=0.2 | 0.213 | 0.201 | 0.207 | 0.240 |
| Base + all extra tables | random-forest proximity (leaf 5), k=20, similarity, λ=0.2 | 0.200 | 0.203 | 0.201 | 0.223 |
| Base + Wi-Fi | random-forest proximity (leaf 5), k=20, similarity, λ=0.2 | 0.196 | 0.204 | 0.200 | 0.244 |
| Base + Performance categories | Hist Gradient Boosting, λ=0.4 | 0.199 | 0.197 | 0.198 | 0.177 |
| Base + Top processes | Random Forest, λ=0.2 | 0.206 | 0.188 | 0.197 | 0.222 |
| Base + Driver errors | random-forest proximity (leaf 5), k=20, similarity, λ=0.2 | 0.190 | 0.195 | 0.193 | 0.228 |
| Base + Battery | random-forest proximity (leaf 5), k=20, similarity, λ=0.4 | 0.190 | 0.191 | 0.190 | 0.188 |
| Base (15 metrics, current) | Random Forest, λ=0.4 | 0.190 | 0.174 | 0.182 | 0.186 |
| Extra tables only | random-forest proximity (leaf 5), k=20, similarity, λ=0.4 | 0.175 | 0.133 | 0.154 | 0.151 |
| Class-prior baseline | - | 0.114 | 0.112 | 0.113 | 0.091 |

**D)**
- **Alert board:** winner random-forest proximity, leaf 5, k=10, similarity, λ=0.2 (tie-test 0.2390). Runner-up: the same with k=20 and no blend (0.2329); difference -0.0061 (CI -0.0345 to +0.0247): **tied**.
- **Extra tables:** winner Base + Application performance with Hist Gradient Boosting (learning_rate 0.05, max_depth 3), λ=0.2: mean 0.214, better on both weeks, gain +0.031 over the best base set (rule: +0.02). This is the production setting. Runner-up: Base + System event log (0.213), 0.001 lower. Tie test for feature sets: NOT FOUND.

---

## 11. Similar-ticket search methods and duplicate-grouping thresholds

**A)**
- **Search:** chooses the method that finds similar past tickets. Score: MRR on W36 (one selection week; same root cause = relevant; 5,000 queries). 3 methods plus 2 baselines.
- **Grouping:** chooses the cosine threshold for grouping near-duplicate tickets. Score: F1 of linked-pair recall and root-cause purity, mean of W35 and W36. The text-only grouping (F8 sweep) tried 9 thresholds; B5 grouping (text + same team + same CI class) tried 4.
- Sources: `vectordb_retrieval.csv`, `grouping.md`, `grouping_threshold.md`, `grouping_duplicates.md`.

**B) Settings tried**

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score among settings with each value |
|---|---|---|---|---|
| Similar-ticket search | Method | MiniLM embeddings, MiniLM embeddings + same-category filter, TF-IDF cosine | TF-IDF cosine | Embeddings: 0.8129; Embeddings + filter: 0.8220; TF-IDF: 0.8106 (W36 MRR) |
| Similar-ticket search | Embedding model (MODEL) | all-MiniLM-L6-v2 only | all-MiniLM-L6-v2 | 0.8129 |
| Text-only grouping (leader clustering, 3-day window) | Cosine threshold | 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95, 0.975 | 0.80 | 0.60: 0.748; 0.65: 0.747; 0.70: 0.703; 0.75: 0.646; 0.80: 0.608; 0.85: 0.535; 0.90: 0.476; 0.95: 0.366; 0.975: 0.274 |
| B5 grouping (text + same team + same CI class, 3-day window) | Cosine threshold (THRESHOLDS) | 0.80, 0.85, 0.90, 0.95 | 0.80 | 0.80: 0.534; 0.85: 0.461; 0.90: 0.394; 0.95: 0.293 |

The original S5 selection tried 0.80-0.95 only (F1 0.608 / 0.535 / 0.476 / 0.366) and chose 0.80. The later F8 sweep peaks at 0.60, but the product keeps 0.80 (no retuning).

**C) Best setting of each method**

| Algorithm | Best setting | Score week 1 | Score week 2 | Mean | Held-back week W37 |
|---|---|---|---|---|---|
| Search: MiniLM + same-category filter | - | NOT FOUND (W35 not scored) | W36 MRR 0.822 (0.813-0.831) | 0.822 | 0.858 (0.850-0.866) |
| Search: MiniLM embeddings | - | NOT FOUND | 0.813 (0.804-0.823) | 0.813 | 0.856 (0.847-0.864) |
| Search: TF-IDF cosine (chosen) | - | NOT FOUND | 0.811 (0.801-0.820) | 0.811 | 0.851 (0.842-0.860) |
| Search baseline: random, same category | - | NOT FOUND | 0.600 (0.588-0.612) | 0.600 | 0.634 (0.623-0.645) |
| Search baseline: random past ticket | - | NOT FOUND | 0.344 (0.334-0.354) | 0.344 | 0.371 (0.360-0.381) |
| Text-only grouping | 0.80 | recall 0.457, purity 0.898 | recall 0.450, purity 0.946 | F1 0.608 | recall 0.403, purity 0.935 |
| B5 grouping | 0.80 | recall 0.389 (0.372-0.408), purity 0.914 (0.878-0.942) | recall 0.366 (0.351-0.380), purity 0.908 (0.866-0.938) | F1 0.534 | recall 0.361 (0.343-0.380), purity 0.921 (0.886-0.950) |

Per-week F1 was not saved (NOT FOUND); per-week recall and purity are shown.

Report-only check on W37 (T34, `retrieval.md`; past incidents from W35-W36 as memory, MRR): TF-IDF 0.691 (0.665-0.716); MiniLM embeddings 0.709 (0.684-0.736); deployed hybrid (0.9 text + 0.1 telemetry) 0.681 (0.654-0.706); random 0.387 (0.362-0.411). For alerts, telemetry retrieval (PCA-whitened, 10 components) scored 0.473 (0.436-0.511) vs random 0.453 (0.409-0.496).

**D)**
- **Search:** winner TF-IDF cosine (kept). Runner-up: MiniLM embeddings. Paired test on W36: MRR +0.005 (-0.002 to +0.011), **tied**; precision@3 +0.011 (+0.006 to +0.017), better. The rule required a win on both, so TF-IDF stayed.
- **Grouping:** winner 0.80 for both methods. Runner-up: 0.85 (text-only F1 0.535; B5 F1 0.461). Tie test: NOT FOUND.

---

## 12. Fixed settings checked one value at a time

One setting changed, everything else at v4; report only, nothing was re-chosen. Source: `sensitivity_fixed_settings.md`. v4 value marked **(v4)**. 95% CIs in brackets.

| Setting | Values tried | Score for each value |
|---|---|---|
| Gap before the ticket, days (GAP) | 1, 3, 7, 14 | W37 ROC-AUC: 1: 0.685 (0.640-0.731); **3 (v4): 0.672 (0.625-0.718)**; 7: 0.669 (0.620-0.716); 14: 0.677 (0.630-0.726) |
| Known-problem window, days (RECENT_TICKET_DAYS) | 7, 14, 30 | Elevated precision (frozen model): 7: 0.000 (0.000-0.003); **14 (v4): 0.002 (0.000-0.006)**; 30: 0.034 (0.025-0.045); random baseline 0.008 / 0.012 / 0.011. High precision 0.000 (0.000-0.015) at every value. Share of High slots taken by known problems: 0.146 / **0.292** / 0.681 |
| Random seed (RANDOM_STATE) | 42 (v4), 1, 2, 3, 4, 5 | W37 ROC-AUC: **42: 0.683 (0.637-0.725)**; 1: 0.685; 2: 0.683; 3: 0.683; 4: 0.684; 5: 0.682. Selection mean: **0.702**; 0.700; 0.702; 0.699; 0.698; 0.699 |
| Grouping window, days (WINDOW_DAYS) | 1, 3, 7 | B5 F1 on W35 + W36: 1: 0.532 (0.520-0.545); **3 (v4): 0.531 (0.519-0.543)**; 7: 0.533 (0.519-0.546) |
| Mass-ticket cut, same title per day (TEMPLATE_N) | 10, 20, 50 | B5 F1 on W35 + W36: 10: 0.508 (0.493-0.522); **20 (v4): 0.531 (0.519-0.543)**; 50: 0.564 (0.553-0.575). The graded ticket set changes with the cut (113,215 / 131,827 / 152,702 tickets) |

Verdicts from the source: gap, seed and grouping window "result barely moves"; known-problem window and mass-ticket cut "matters".

---

Privacy scan of this file: **0** (hostname matches 0, serial-number matches 0, ticket-number matches 0, BigQuery project / dataset name matches 0). File size: 45,792 bytes (about 46 KB; under 60 KB, so not split).
