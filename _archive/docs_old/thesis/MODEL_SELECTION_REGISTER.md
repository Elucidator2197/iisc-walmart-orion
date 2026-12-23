# Model selection register



Built by `scripts/build_selection_register.py` from saved files only (no retraining, retuning or BigQuery). Runs compared: **10 Oct** = `outputs/tuning/runs/2026-10-10/` (final retune of 10 Oct, production until v4) and **v4** = `outputs/tuning/runs/2026-10-12/`. Two earlier runs are archived but not compared here: `runs/2026-10-10_120250/` (before the Orion top-up) and `runs/2026-10-09/`. Research methods compare `outputs/thesis/results_pre_v4/` (before v4) with `outputs/thesis/results/` (v4). 'W37' = the locked week; it is never used to choose. NOT FOUND = not saved anywhere read.



**Rows used by studies 2, 8, 9, 10 in the v4 run** (saved training set, per week and class):



| week | clean control | device health | other ticket | total |
|---|---|---|---|---|
| 2026-W35 | 2,063 | 93 | 1,020 | 3,176 |
| 2026-W36 | 3,838 | 129 | 1,973 | 5,940 |
| 2026-W37 | 2,961 | 131 | 1,445 | 4,537 |



**Rows used by studies 2, 8, 9, 10 in the 10 Oct run** (the 10 Oct training set was overwritten by v4; counts as recorded on 11 Oct in `docs/full_report/A01_architecture_and_data.md` section 5.7, which cross-checks them against the model card, `rq1_core.md` and study 1's 21d / 14d row: 8,522 selection-week devices, 615 positives, the totals in the 10 Oct protocol lines):



| week | device health | other ticket | clean control | total | device-health rate |
|---|---|---|---|---|---|
| 2026-W35 | 230 | 796 | 1,994 | 3,020 | 7.6% |
| 2026-W36 | 385 | 1,584 | 3,533 | 5,502 | 7.0% |
| 2026-W37 (locked) | 334 | 1,153 | 2,710 | 4,197 | 8.0% |
| Total | 949 | 3,533 | 8,237 | 12,719 | 7.5% |



# Part A - Tuned tasks

## 1. Predictor window (study 1)
### 10 Oct run
- **Question:** How many days of history should each device window use, and how many days of data must a device have to be scored?
- **Protocol (as saved):** Device-health target. Blocked-by-week CV on the development weeks (latest week untouched). Model fixed to the pre-tuning default (Random Forest) so only the window varies.
- **Candidate family:** one (the untuned default predictor, fixed; only the window varies). Grid: `lookback` = [14, 21, 30] days x `min_coverage` = [3, 7, 14] days = **8 combinations** (skipped: 14d/14d; min coverage above the window length).
- **Folds and metric:** 2 week-blocked folds over the selection weeks; mean ROC-AUC.
- **Selection rule:** highest mean CV ROC-AUC (`windows.py`: `rows.sort(key=-cv_auc)`).
- **Locked-week score:** not computed by study 1 (the window is judged on CV only).

Rows used and leaderboard (every combination; devices and positives are the selection-week rows):

| lookback | min coverage | devices | positives | fold: test W35 / test W36 | mean CV AUC | sd | CV AP |
|---|---|---|---|---|---|---|---|
| 21 | 14 | 8,522 | 615 | 0.6331 / 0.6470 | 0.6401 | 0.0070 | 0.1366 |
| 21 | 3 | 8,940 | 635 | 0.6320 / 0.6433 | 0.6377 | 0.0057 | 0.1386 |
| 21 | 7 | 8,765 | 627 | 0.6247 / 0.6418 | 0.6333 | 0.0086 | 0.1366 |
| 14 | 7 | 8,676 | 624 | 0.6181 / 0.6465 | 0.6323 | 0.0142 | 0.1348 |
| 14 | 3 | 8,860 | 633 | 0.6152 / 0.6430 | 0.6291 | 0.0139 | 0.1324 |
| 30 | 14 | 8,644 | 618 | 0.6195 / 0.6373 | 0.6284 | 0.0089 | 0.1338 |
| 30 | 7 | 8,868 | 630 | 0.6128 / 0.6377 | 0.6252 | 0.0124 | 0.1337 |
| 30 | 3 | 9,028 | 641 | 0.6062 / 0.6347 | 0.6204 | 0.0143 | 0.1315 |

- **Winner:** lookback 21d, min coverage 14d (CV AUC 0.6401). **Runner-up:** 21d / 3d (CV AUC 0.6377).
- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds.
- **Study-11 ties:**

*ROC-AUC (on the devices every window keeps); tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| 21d lookback, >=14d data | 0.6401 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| 21d lookback, >=3d data | 0.6407 | 0.0006 | -0.0099 | 0.0108 | 0.9320 | tied |
| 21d lookback, >=7d data | 0.6341 | -0.0060 | -0.0162 | 0.0039 | 0.2540 | tied |
| 14d lookback, >=7d data | 0.6359 | -0.0042 | -0.0234 | 0.0136 | 0.6300 | tied |
| 14d lookback, >=3d data | 0.6320 | -0.0080 | -0.0262 | 0.0092 | 0.3920 | tied |

### v4 run
- **Question:** How many days of history should each device window use, and how many days of data must a device have to be scored?
- **Protocol (as saved):** Device-health target. Blocked-by-week CV on the development weeks (latest week untouched). Model fixed to the pre-tuning default (Random Forest) so only the window varies.
- **Candidate family:** one (the untuned default predictor, fixed; only the window varies). Grid: `lookback` = [14, 21, 30] days x `min_coverage` = [3, 7, 14] days = **8 combinations** (skipped: 14d/14d; min coverage above the window length).
- **Folds and metric:** 2 week-blocked folds over the selection weeks; mean ROC-AUC.
- **Selection rule:** highest mean CV ROC-AUC (`windows.py`: `rows.sort(key=-cv_auc)`).
- **Locked-week score:** not computed by study 1 (the window is judged on CV only).

Rows used and leaderboard (every combination; devices and positives are the selection-week rows):

| lookback | min coverage | devices | positives | fold: test W35 / test W36 | mean CV AUC | sd | CV AP |
|---|---|---|---|---|---|---|---|
| 30 | 3 | 9,116 | 222 | 0.7084 / 0.6881 | 0.6982 | 0.0101 | 0.0454 |
| 30 | 14 | 8,748 | 216 | 0.7093 / 0.6783 | 0.6938 | 0.0155 | 0.0458 |
| 30 | 7 | 8,961 | 221 | 0.6892 / 0.6844 | 0.6868 | 0.0024 | 0.0453 |
| 21 | 14 | 8,618 | 216 | 0.6925 / 0.6682 | 0.6804 | 0.0121 | 0.0478 |
| 21 | 7 | 8,862 | 221 | 0.6858 / 0.6668 | 0.6763 | 0.0095 | 0.0461 |
| 21 | 3 | 9,029 | 222 | 0.6758 / 0.6628 | 0.6693 | 0.0065 | 0.0455 |
| 14 | 7 | 8,770 | 221 | 0.6796 / 0.6488 | 0.6642 | 0.0154 | 0.0450 |
| 14 | 3 | 8,945 | 222 | 0.6856 / 0.6378 | 0.6617 | 0.0239 | 0.0458 |

- **Winner:** lookback 30d, min coverage 3d (CV AUC 0.6982). **Runner-up:** 30d / 14d (CV AUC 0.6938).
- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds.
- **Study-11 ties:**

*ROC-AUC (on the devices every window keeps); tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| 30d lookback, >=3d data | 0.6970 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| 30d lookback, >=14d data | 0.6923 | -0.0048 | -0.0171 | 0.0071 | 0.4280 | tied |
| 30d lookback, >=7d data | 0.6846 | -0.0125 | -0.0249 | -0.0011 | 0.0360 | worse |
| 21d lookback, >=14d data | 0.6804 | -0.0167 | -0.0394 | 0.0066 | 0.1900 | tied |
| 21d lookback, >=7d data | 0.6753 | -0.0217 | -0.0439 | 0.0021 | 0.0760 | tied |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| winner | {'lookback': 21, 'min_coverage': 14} | {'lookback': 30, 'min_coverage': 3} | changed |
| winner CV AUC | 0.6401 | 0.6982 | changed |
| combinations | 8 | 8 | same |
Changed because the labels (V1), the window rule (V5) and the data cut-off (V3) changed the rows; the grid and the rule are the same.

## 2. Predictor algorithm (study 2)
### 10 Oct run
- **Question:** Which algorithm and settings best rank devices that will file a device-health ticket?
- **Protocol (as saved):** Window 21d / min coverage 14d. Blocked-by-week CV over 2026-W35, 2026-W36 (8,522 devices, 615 positives). Selection by mean CV ROC-AUC. Week 2026-W37 (4,197 devices, 334 positives) is reported but never used to choose.
- **Candidates:** 10 families, **297 combinations** (grid per family below, exactly as saved in `all_combos`).
- **Folds and metric:** 2 week-blocked folds (train one selection week, score the other); mean ROC-AUC; the locked week is scored only for each family's CV winner.
- **Selection rule:** highest mean CV ROC-AUC among the built-in families; an optional library (LightGBM / XGBoost) would replace it only with >= +0.02 on every selection week (`predictor.py`).

Grids and leaderboard (best combination per family):

| family | grid | combinations | best combination | fold: test W35 / test W36 | mean CV AUC | sd | W37 AUC | W37 AP | seconds |
|---|---|---|---|---|---|---|---|---|---|
| Extra Trees | `class_weight` = ['balanced', 'balanced_subsample']; `max_depth` = [10, 20, None]; `min_samples_leaf` = [1, 5]; `n_estimators` = [200, 400] | 24 | class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | 0.6529 / 0.6544 | 0.6537 | 0.0007 | 0.6835 | 0.2368 | 6.1000 |
| Random Forest | `class_weight` = ['balanced', 'balanced_subsample']; `max_depth` = [10, 20, None]; `max_features` = [0.3, 'sqrt']; `min_samples_leaf` = [1, 5]; `n_estimators` = [200, 400] | 48 | class_weight=balanced_subsample, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.6343 / 0.6543 | 0.6443 | 0.0100 | 0.6738 | 0.2388 | 63.9000 |
| Hist Gradient Boosting | `l2_regularization` = [0.0, 1.0]; `learning_rate` = [0.03, 0.1, 0.3]; `max_depth` = [6, 12, None]; `max_iter` = [200, 400] | 36 | l2_regularization=1.0, learning_rate=0.03, max_depth=12, max_iter=400 | 0.6170 / 0.6327 | 0.6248 | 0.0078 | 0.6537 | 0.2185 | 20.3000 |
| K-Nearest Neighbors | `metric` = ['euclidean', 'manhattan']; `n_neighbors` = [5, 15, 25, 45]; `weights` = ['distance', 'uniform'] | 16 | metric=manhattan, n_neighbors=25, weights=distance | 0.5854 / 0.6344 | 0.6099 | 0.0245 | 0.6534 | 0.2095 | 5.6000 |
| SGD | `alpha` = [1e-05, 0.0001, 0.001, 0.01]; `class_weight` = ['balanced', None]; `loss` = ['hinge', 'log_loss', 'modified_huber']; `penalty` = ['elasticnet', 'l1', 'l2'] | 72 | alpha=0.01, class_weight=balanced, loss=log_loss, penalty=elasticnet | 0.5639 / 0.5805 | 0.5722 | 0.0083 | 0.6009 | 0.1117 | 7.7000 |
| Logistic Regression | `C` = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]; `class_weight` = ['balanced', None]; `penalty` = ['l1', 'l2'] | 32 | C=0.03, class_weight=balanced, penalty=l1 | 0.5677 / 0.5681 | 0.5679 | 0.0002 | 0.6022 | 0.1110 | 94.1000 |
| Linear SVM | `C` = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]; `class_weight` = ['balanced', None] | 16 | C=0.1, class_weight=None | 0.5600 / 0.5756 | 0.5678 | 0.0078 | 0.3992 | 0.0649 | 5.8000 |
| Decision Tree | `class_weight` = ['balanced', None]; `criterion` = ['entropy', 'gini']; `max_depth` = [5, 10, 20, None]; `min_samples_leaf` = [1, 5, 20] | 48 | class_weight=None, criterion=gini, max_depth=5, min_samples_leaf=20 | 0.5709 / 0.5556 | 0.5633 | 0.0076 | 0.6005 | 0.1688 | 2.7000 |
| Gaussian NB | `var_smoothing` = [1e-09, 1e-08, 1e-07, 1e-06] | 4 | var_smoothing=1e-06 | 0.4844 / 0.5442 | 0.5143 | 0.0299 | 0.5596 | 0.0978 | 1.5000 |
| Baseline (most frequent) | (no hyperparameters) | 1 | (no hyperparameters) | 0.5000 / 0.5000 | 0.5000 | 0.0000 | 0.5000 | 0.0796 | 1.7000 |

Top 10 combinations overall (W37 is scored only for each family's best, so it is not available for the others):

| family | combination | fold: test W35 / test W36 | mean CV AUC | sd | CV AP |
|---|---|---|---|---|---|
| Extra Trees | class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | 0.6529 / 0.6544 | 0.6537 | 0.0007 | 0.1415 |
| Extra Trees | class_weight=balanced_subsample, max_depth=None, min_samples_leaf=5, n_estimators=400 | 0.6529 / 0.6544 | 0.6537 | 0.0007 | 0.1415 |
| Extra Trees | class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=200 | 0.6410 / 0.6559 | 0.6485 | 0.0075 | 0.1419 |
| Extra Trees | class_weight=balanced_subsample, max_depth=None, min_samples_leaf=5, n_estimators=200 | 0.6410 / 0.6559 | 0.6485 | 0.0075 | 0.1419 |
| Random Forest | class_weight=balanced_subsample, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.6343 / 0.6543 | 0.6443 | 0.0100 | 0.1408 |
| Random Forest | class_weight=balanced_subsample, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6404 / 0.6461 | 0.6432 | 0.0028 | 0.1383 |
| Random Forest | class_weight=balanced, max_depth=None, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6365 / 0.6484 | 0.6424 | 0.0059 | 0.1388 |
| Random Forest | class_weight=balanced, max_depth=None, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.6356 / 0.6458 | 0.6407 | 0.0051 | 0.1391 |
| Random Forest | class_weight=balanced, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6331 / 0.6470 | 0.6401 | 0.0070 | 0.1366 |
| Random Forest | class_weight=balanced_subsample, max_depth=None, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6350 / 0.6444 | 0.6397 | 0.0047 | 0.1382 |

- **Winner:** Extra Trees (class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400), CV AUC 0.6537, W37 0.6835.
- **Runner-up combination:** Extra Trees (class_weight=balanced_subsample, max_depth=None, min_samples_leaf=5, n_estimators=400), CV AUC 0.6537. **Best other family:** Random Forest (CV AUC 0.6443).
- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds; the top options are statistically tied (below), so the tie-break (highest mean) decides.
- **Considered but not run:** LightGBM: not installed (pip install lightgbm); XGBoost: not installed (pip install xgboost).
- **Study-11 ties:**

*ROC-AUC; tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Extra Trees: class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | 0.6537 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Extra Trees: class_weight=balanced_subsample, max_depth=None, min_samples_leaf=5, n_estimators=400 | 0.6537 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | tied |
| Extra Trees: class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=200 | 0.6485 | -0.0052 | -0.0104 | 0.0002 | 0.0560 | tied |
| Extra Trees: class_weight=balanced_subsample, max_depth=None, min_samples_leaf=5, n_estimators=200 | 0.6485 | -0.0052 | -0.0104 | 0.0002 | 0.0560 | tied |
| Random Forest: class_weight=balanced_subsample, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.6443 | -0.0093 | -0.0239 | 0.0055 | 0.2420 | tied |

### v4 run
- **Question:** Which algorithm and settings best rank devices that will file a device-health ticket?
- **Protocol (as saved):** Window 30d / min coverage 3d. Blocked-by-week CV over 2026-W35, 2026-W36 (9,116 devices, 222 positives). Selection by mean CV ROC-AUC. Week 2026-W37 (4,537 devices, 131 positives) is reported but never used to choose.
- **Candidates:** 10 families, **297 combinations** (grid per family below, exactly as saved in `all_combos`).
- **Folds and metric:** 2 week-blocked folds (train one selection week, score the other); mean ROC-AUC; the locked week is scored only for each family's CV winner.
- **Selection rule:** highest mean CV ROC-AUC among the built-in families; an optional library (LightGBM / XGBoost) would replace it only with >= +0.02 on every selection week (`predictor.py`).

Grids and leaderboard (best combination per family):

| family | grid | combinations | best combination | fold: test W35 / test W36 | mean CV AUC | sd | W37 AUC | W37 AP | seconds |
|---|---|---|---|---|---|---|---|---|---|
| Random Forest | `class_weight` = ['balanced', 'balanced_subsample']; `max_depth` = [10, 20, None]; `max_features` = [0.3, 'sqrt']; `min_samples_leaf` = [1, 5]; `n_estimators` = [200, 400] | 48 | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.7074 / 0.6923 | 0.6999 | 0.0076 | 0.6838 | 0.0674 | 60.2000 |
| Extra Trees | `class_weight` = ['balanced', 'balanced_subsample']; `max_depth` = [10, 20, None]; `min_samples_leaf` = [1, 5]; `n_estimators` = [200, 400] | 24 | class_weight=balanced, max_depth=20, min_samples_leaf=5, n_estimators=400 | 0.6946 / 0.6761 | 0.6853 | 0.0093 | 0.6514 | 0.0528 | 6.1000 |
| Hist Gradient Boosting | `l2_regularization` = [0.0, 1.0]; `learning_rate` = [0.03, 0.1, 0.3]; `max_depth` = [6, 12, None]; `max_iter` = [200, 400] | 36 | l2_regularization=0.0, learning_rate=0.03, max_depth=12, max_iter=200 | 0.6719 / 0.6794 | 0.6757 | 0.0038 | 0.6549 | 0.0630 | 22.0000 |
| Logistic Regression | `C` = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]; `class_weight` = ['balanced', None]; `penalty` = ['l1', 'l2'] | 32 | C=0.1, class_weight=None, penalty=l1 | 0.6721 / 0.6429 | 0.6575 | 0.0146 | 0.6499 | 0.0524 | 472.4000 |
| SGD | `alpha` = [1e-05, 0.0001, 0.001, 0.01]; `class_weight` = ['balanced', None]; `loss` = ['hinge', 'log_loss', 'modified_huber']; `penalty` = ['elasticnet', 'l1', 'l2'] | 72 | alpha=0.01, class_weight=None, loss=log_loss, penalty=elasticnet | 0.6460 / 0.6634 | 0.6547 | 0.0087 | 0.6419 | 0.0505 | 19.4000 |
| Decision Tree | `class_weight` = ['balanced', None]; `criterion` = ['entropy', 'gini']; `max_depth` = [5, 10, 20, None]; `min_samples_leaf` = [1, 5, 20] | 48 | class_weight=None, criterion=gini, max_depth=5, min_samples_leaf=5 | 0.6478 / 0.6597 | 0.6538 | 0.0060 | 0.6597 | 0.0463 | 2.7000 |
| K-Nearest Neighbors | `metric` = ['euclidean', 'manhattan']; `n_neighbors` = [5, 15, 25, 45]; `weights` = ['distance', 'uniform'] | 16 | metric=manhattan, n_neighbors=45, weights=uniform | 0.6239 / 0.6330 | 0.6285 | 0.0045 | 0.6147 | 0.0438 | 6.7000 |
| Linear SVM | `C` = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]; `class_weight` = ['balanced', None] | 16 | C=0.03, class_weight=balanced | 0.6148 / 0.5694 | 0.5921 | 0.0227 | 0.4308 | 0.0267 | 64.3000 |
| Gaussian NB | `var_smoothing` = [1e-09, 1e-08, 1e-07, 1e-06] | 4 | var_smoothing=1e-09 | 0.6204 / 0.5168 | 0.5686 | 0.0518 | 0.5937 | 0.0420 | 2.0000 |
| Baseline (most frequent) | (no hyperparameters) | 1 | (no hyperparameters) | 0.5000 / 0.5000 | 0.5000 | 0.0000 | 0.5000 | 0.0289 | 2.0000 |

Top 10 combinations overall (W37 is scored only for each family's best, so it is not available for the others):

| family | combination | fold: test W35 / test W36 | mean CV AUC | sd | CV AP |
|---|---|---|---|---|---|
| Random Forest | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.7074 / 0.6923 | 0.6999 | 0.0076 | 0.0472 |
| Random Forest | class_weight=balanced_subsample, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=400 | 0.7072 / 0.6912 | 0.6992 | 0.0080 | 0.0477 |
| Random Forest | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.7063 / 0.6906 | 0.6984 | 0.0078 | 0.0471 |
| Random Forest | class_weight=balanced_subsample, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=200 | 0.7087 / 0.6879 | 0.6983 | 0.0104 | 0.0491 |
| Random Forest | class_weight=balanced, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.7084 / 0.6881 | 0.6982 | 0.0101 | 0.0454 |
| Random Forest | class_weight=balanced_subsample, max_depth=10, max_features=sqrt, min_samples_leaf=1, n_estimators=400 | 0.7104 / 0.6814 | 0.6959 | 0.0145 | 0.0478 |
| Random Forest | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=1, n_estimators=400 | 0.7035 / 0.6878 | 0.6957 | 0.0078 | 0.0464 |
| Random Forest | class_weight=balanced_subsample, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.7012 / 0.6898 | 0.6955 | 0.0057 | 0.0458 |
| Random Forest | class_weight=balanced, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=400 | 0.7055 / 0.6840 | 0.6948 | 0.0108 | 0.0467 |
| Random Forest | class_weight=balanced, max_depth=10, max_features=0.3, min_samples_leaf=1, n_estimators=400 | 0.7027 / 0.6865 | 0.6946 | 0.0081 | 0.0465 |

- **Winner:** Random Forest (class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400), CV AUC 0.6999, W37 0.6838.
- **Runner-up combination:** Random Forest (class_weight=balanced_subsample, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=400), CV AUC 0.6992. **Best other family:** Extra Trees (CV AUC 0.6853).
- **Reason:** it had the highest mean ROC-AUC over the two selection-week folds; the top options are statistically tied (below), so the tie-break (highest mean) decides.
- **Considered but not run:** LightGBM: not installed (pip install lightgbm); XGBoost: not installed (pip install xgboost).
- **Study-11 ties:**

*ROC-AUC; tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Random Forest: class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6999 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Random Forest: class_weight=balanced_subsample, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=400 | 0.6992 | -0.0007 | -0.0093 | 0.0068 | 0.8600 | tied |
| Random Forest: class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=200 | 0.6984 | -0.0014 | -0.0058 | 0.0034 | 0.5800 | tied |
| Random Forest: class_weight=balanced_subsample, max_depth=10, max_features=0.3, min_samples_leaf=5, n_estimators=200 | 0.6983 | -0.0015 | -0.0107 | 0.0078 | 0.7620 | tied |
| Random Forest: class_weight=balanced, max_depth=20, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 0.6982 | -0.0017 | -0.0137 | 0.0105 | 0.7620 | tied |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| winner | Extra Trees | Random Forest | changed |
| winner hyperparameters | class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | changed |
| winner CV AUC | 0.6537 | 0.6999 | changed |
Same grid and rule; different rows (V1-V5) and window (study 1).

## 9. Onset features (study 9)
### 10 Oct run
- **Question:** Does adding 'last 3 days vs the device's own earlier days' help predict device-health tickets?
- **Protocol (as saved):** 9,186 devices (949 positives). Selection: train on one of 2026-W35, 2026-W36, test on the other, both ways. Adopt only if mean AUC gain >= +0.02 AND better on both weeks. 2026-W37 untouched, reported once.
- **Candidates:** 3 feature sets, same predictor and window as production at that point (no hyperparameter grid).
- **Folds and metric:** W35 -> W36 and W36 -> W35; ROC-AUC (AP and P@25 also saved); W37 scored once.
- **Selection rule:** adopt only if the mean gain is >= +0.02 ROC-AUC AND the set wins on both folds.

| feature set | W35 -> W36 AUC | W36 -> W35 AUC | mean | W37 AUC | W37 AP | W37 P@25 |
|---|---|---|---|---|---|---|
| Base (135) | 0.7255 | 0.7233 | 0.7244 | 0.7609 | 0.3707 | 0.9200 |
| Base + onset (150) | 0.7245 | 0.7234 | 0.7240 | 0.7565 | 0.3640 | 0.9200 |
| Onset only (15) | 0.5444 | 0.5379 | 0.5411 | 0.5351 | 0.1476 | 0.4000 |

- **Gain:** -0.0005; wins both folds: False; W37 difference 95% CI ['-0.0115', '0.0029'].
- **Decision:** {'onset': False}. **Reason:** the gain (-0.0005) is below the +0.02 bar and it did not win both folds.
- **Study-11 ties:**

*ROC-AUC; tie-break: adoption rule: +0.02 mean AUC and better on both weeks*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Base telemetry (135) | 0.6537 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Base + onset (150) | 0.6575 | 0.0038 | -0.0051 | 0.0130 | 0.3640 | tied |

### v4 run
- **Question:** Does adding 'last 3 days vs the device's own earlier days' help predict device-health tickets?
- **Protocol (as saved):** 9,215 devices (353 positives). Selection: train on one of 2026-W35, 2026-W36, test on the other, both ways. Adopt only if mean AUC gain >= +0.02 AND better on both weeks. 2026-W37 untouched, reported once.
- **Candidates:** 3 feature sets, same predictor and window as production at that point (no hyperparameter grid).
- **Folds and metric:** W35 -> W36 and W36 -> W35; ROC-AUC (AP and P@25 also saved); W37 scored once.
- **Selection rule:** adopt only if the mean gain is >= +0.02 ROC-AUC AND the set wins on both folds.

| feature set | W35 -> W36 AUC | W36 -> W35 AUC | mean | W37 AUC | W37 AP | W37 P@25 |
|---|---|---|---|---|---|---|
| Base (135) | 0.7634 | 0.7627 | 0.7630 | 0.7652 | 0.1541 | 0.2800 |
| Base + onset (150) | 0.7587 | 0.7614 | 0.7601 | 0.7680 | 0.1564 | 0.2800 |
| Onset only (15) | 0.5928 | 0.5841 | 0.5884 | 0.6392 | 0.0762 | 0.1200 |

- **Gain:** -0.0030; wins both folds: False; W37 difference 95% CI ['-0.0047', '0.0114'].
- **Decision:** {'onset': False}. **Reason:** the gain (-0.0030) is below the +0.02 bar and it did not win both folds.
- **Study-11 ties:**

*ROC-AUC; tie-break: adoption rule: +0.02 mean AUC and better on both weeks*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Base telemetry (135) | 0.6999 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Base + onset (150) | 0.6962 | -0.0037 | -0.0112 | 0.0039 | 0.3540 | tied |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| decision | {'onset': False} | {'onset': False} | same |
| gain | -0.0005 | -0.0030 | changed |
| wins both folds | False | False | same |

## 10. Device profile (study 10)
### 10 Oct run
- **Question:** Does adding the device's static profile to its telemetry improve the prediction?
- **Protocol (as saved):** 12,719 devices (949 positives). Profile = 4 attributes, target-encoded inside the predictor (cross-fitted). Selection: train on one of 2026-W35, 2026-W36, test on the other, both ways. Adopt only if mean AUC gain >= +0.02 AND better on both weeks. 2026-W37 untouched.
- **Candidates:** 4 feature sets, same predictor and window as production at that point (no hyperparameter grid).
- **Folds and metric:** W35 -> W36 and W36 -> W35; ROC-AUC (AP and P@25 also saved); W37 scored once.
- **Selection rule:** adopt only if the mean gain is >= +0.02 ROC-AUC AND the set wins on both folds.

| feature set | W35 -> W36 AUC | W36 -> W35 AUC | mean | W37 AUC | W37 AP | W37 P@25 |
|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6544 | 0.6529 | 0.6537 | 0.6835 | 0.2368 | 0.6800 |
| Telemetry + profile (139) | 0.6965 | 0.6865 | 0.6915 | 0.7084 | 0.2577 | 0.7200 |
| Profile only (4) | 0.6539 | 0.6465 | 0.6502 | 0.6744 | 0.2099 | 0.8000 |
| Baseline: hardware-model ticket rate | 0.6731 | 0.6775 | 0.6753 | 0.7098 | 0.2390 | 0.6000 |

- **Gain:** 0.0379; wins both folds: True; W37 difference 95% CI ['0.0116', '0.0395'].
- **Decision:** {'profile': True}. **Reason:** the gain met +0.02 and won both folds.
- **Study-11 ties:**

*ROC-AUC; tie-break: adoption rule: +0.02 mean AUC and better on both weeks*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6537 | -0.0379 | -0.0480 | -0.0275 | 0.0000 | worse |
| Telemetry + profile (139) | 0.6915 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |

### v4 run
- **Question:** Does adding the device's static profile to its telemetry improve the prediction?
- **Protocol (as saved):** 13,653 devices (353 positives). Profile = 4 attributes, target-encoded inside the predictor (cross-fitted). Selection: train on one of 2026-W35, 2026-W36, test on the other, both ways. Adopt only if mean AUC gain >= +0.02 AND better on both weeks. 2026-W37 untouched.
- **Candidates:** 4 feature sets, same predictor and window as production at that point (no hyperparameter grid).
- **Folds and metric:** W35 -> W36 and W36 -> W35; ROC-AUC (AP and P@25 also saved); W37 scored once.
- **Selection rule:** adopt only if the mean gain is >= +0.02 ROC-AUC AND the set wins on both folds.

| feature set | W35 -> W36 AUC | W36 -> W35 AUC | mean | W37 AUC | W37 AP | W37 P@25 |
|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6923 | 0.7074 | 0.6999 | 0.6838 | 0.0674 | 0.1600 |
| Telemetry + profile (139) | 0.7013 | 0.7126 | 0.7070 | 0.7104 | 0.0823 | 0.1200 |
| Profile only (4) | 0.6359 | 0.7137 | 0.6748 | 0.6964 | 0.0600 | 0.0800 |
| Baseline: hardware-model ticket rate | 0.6745 | 0.6973 | 0.6859 | 0.6983 | 0.0638 | 0.0800 |

- **Gain:** 0.0071; wins both folds: True; W37 difference 95% CI ['0.0138', '0.0384'].
- **Decision:** {'profile': False}. **Reason:** the gain (0.0071) is below the +0.02 bar.
- **Study-11 ties:**

*ROC-AUC; tie-break: adoption rule: +0.02 mean AUC and better on both weeks*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6999 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Telemetry + profile (139) | 0.7070 | 0.0071 | -0.0033 | 0.0159 | 0.1440 | tied |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| decision | {'profile': True} | {'profile': False} | changed |
| gain | 0.0379 | 0.0071 | changed |
| wins both folds | True | True | same |

## 8. Calibration and tier rule (study 8)
### 10 Oct run
- **Question:** Does a risk of 0.7 really mean ~70%? And where should Critical / High / Elevated start so each tier keeps its promised precision on a new week?
- **Protocol (as saved):** 12,719 devices (949 device-health positives). Outer folds: each of 2026-W35, 2026-W36 predicted by a model trained on the other; inside the training part, 5-fold out-of-fold scores fit the calibrator and learn the cut-offs. Chosen on development folds only; untouched 2026-W37 reported once.
- **Candidates:** 8 calibration methods x 5 cut-off rules = **40 pairs** (no further hyperparameters).
- **Folds and metric:** outer folds = each selection week predicted by a model trained on the other; inner 5-fold OOF fits the calibrator. Q1 Brier score; Q2 mean precision shortfall of the tiers.
- **Selection rule:** Q1 lowest mean Brier, methods within 1% of the best count as tied and the simplest wins (order none, platt, logit, beta, histogram, isotonic, cv_sigmoid, cv_isotonic). Q2 lowest mean shortfall; ties within 0.01 broken by more devices flagged.

Q1 leaderboard:

| method | Brier: test W35 / test W36 | mean Brier | mean ECE | W37 Brier | W37 ECE |
|---|---|---|---|---|---|
| Beta calibration | 0.0680 / 0.0622 | 0.0651 | 0.0110 | 0.0672 | 0.0077 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | 0.0681 / 0.0621 | 0.0651 | 0.0116 | 0.0667 | 0.0077 |
| Logit scaling | 0.0680 / 0.0623 | 0.0652 | 0.0120 | 0.0669 | 0.0063 |
| Isotonic regression | 0.0682 / 0.0622 | 0.0652 | 0.0113 | 0.0669 | 0.0060 |
| Platt (sigmoid on score) | 0.0683 / 0.0622 | 0.0652 | 0.0130 | 0.0667 | 0.0066 |
| CV ensemble + sigmoid (sklearn CalibratedClassifierCV) | 0.0682 / 0.0623 | 0.0653 | 0.0113 | 0.0666 | 0.0064 |
| Histogram binning (10 equal-mass bins) | 0.0684 / 0.0631 | 0.0657 | 0.0083 | 0.0699 | 0.0061 |
| None (raw score) | 0.0918 / 0.0942 | 0.0930 | 0.1555 | 0.0912 | 0.1475 |

Q2 on the chosen calibration (platt):

| cut-off rule | dev shortfall | dev flagged | W37 shortfall | W37 flagged |
|---|---|---|---|---|
| Bootstrap median (200 resamples) | 0.4826 | 21.3333 | 0.4667 | 32.6667 |
| Calibrated probability >= target | 0.4849 | 5.5000 | 0.2667 | 20.0000 |
| Cumulative precision on training OOF (previous) | 0.5516 | 10.3333 | 0.4667 | 32.3333 |
| Expected precision on the scored population (label-free) | 0.5536 | 10.1667 | 0.4667 | 37.3333 |
| Wilson lower bound (90%) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |

Top 10 pairs overall:

| calibration | cut-off rule | dev shortfall | dev flagged | W37 shortfall | W37 flagged |
|---|---|---|---|---|---|
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | Cumulative precision on training OOF (previous) | 0.2445 | 35.0000 | 0.2667 | 41.6667 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | Bootstrap median (200 resamples) | 0.2670 | 30.1667 | 0.2667 | 41.6667 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | Calibrated probability >= target | 0.2828 | 10.5000 | 0.2667 | 13.3333 |
| None (raw score) | Calibrated probability >= target | 0.3449 | 116.3333 | 0.0446 | 113.6667 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | Wilson lower bound (90%) | 0.3534 | 20.1667 | 0.4667 | 23.3333 |
| None (raw score) | Expected precision on the scored population (label-free) | 0.3620 | 315.1667 | 0.1664 | 348.3333 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | Expected precision on the scored population (label-free) | 0.3967 | 21.8333 | 0.4667 | 30.6667 |
| Isotonic regression | Cumulative precision on training OOF (previous) | 0.3993 | 21.8333 | 0.0545 | 61.0000 |
| Isotonic regression | Bootstrap median (200 resamples) | 0.4309 | 32.0000 | 0.4667 | 39.0000 |
| Beta calibration | Calibrated probability >= target | 0.4667 | 3.3333 | 0.4667 | 6.6667 |

- **Winner:** calibration `platt`, tier rule `bootstrap`.
- **Reason:** lowest Brier within the 1% tie band (simplest method wins), then the tier rule with the lowest shortfall. Production tiers are now alert budgets (P2), so the tier rule only matters for reports.
- **Study-11 ties:**

*Brier score (lower is better); tie-break: lowest Brier; within 1% counts as tied and the simplest method wins*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Platt (sigmoid on score) | 0.0652 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Beta calibration | 0.0651 | -0.0001 | -0.0003 | -0.0000 | 0.0440 | better |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | 0.0651 | -0.0001 | -0.0004 | 0.0001 | 0.3500 | tied |
| Logit scaling | 0.0652 | -0.0001 | -0.0002 | 0.0001 | 0.2620 | tied |
| Isotonic regression | 0.0652 | -0.0001 | -0.0003 | 0.0002 | 0.6500 | tied |

### v4 run
- **Question:** Does a risk of 0.7 really mean ~70%? And where should Critical / High / Elevated start so each tier keeps its promised precision on a new week?
- **Protocol (as saved):** 13,653 devices (353 device-health positives). Outer folds: each of 2026-W35, 2026-W36 predicted by a model trained on the other; inside the training part, 5-fold out-of-fold scores fit the calibrator and learn the cut-offs. Chosen on development folds only; untouched 2026-W37 reported once.
- **Candidates:** 8 calibration methods x 5 cut-off rules = **40 pairs** (no further hyperparameters).
- **Folds and metric:** outer folds = each selection week predicted by a model trained on the other; inner 5-fold OOF fits the calibrator. Q1 Brier score; Q2 mean precision shortfall of the tiers.
- **Selection rule:** Q1 lowest mean Brier, methods within 1% of the best count as tied and the simplest wins (order none, platt, logit, beta, histogram, isotonic, cv_sigmoid, cv_isotonic). Q2 lowest mean shortfall; ties within 0.01 broken by more devices flagged.

Q1 leaderboard:

| method | Brier: test W35 / test W36 | mean Brier | mean ECE | W37 Brier | W37 ECE |
|---|---|---|---|---|---|
| Histogram binning (10 equal-mass bins) | 0.0281 / 0.0213 | 0.0247 | 0.0087 | 0.0277 | 0.0035 |
| Logit scaling | 0.0281 / 0.0213 | 0.0247 | 0.0087 | 0.0277 | 0.0028 |
| Beta calibration | 0.0281 / 0.0214 | 0.0247 | 0.0088 | 0.0277 | 0.0031 |
| Isotonic regression | 0.0281 / 0.0214 | 0.0248 | 0.0092 | 0.0277 | 0.0030 |
| CV ensemble + isotonic (sklearn CalibratedClassifierCV) | 0.0281 / 0.0214 | 0.0248 | 0.0088 | 0.0277 | 0.0049 |
| CV ensemble + sigmoid (sklearn CalibratedClassifierCV) | 0.0282 / 0.0214 | 0.0248 | 0.0086 | 0.0277 | 0.0046 |
| Platt (sigmoid on score) | 0.0282 / 0.0217 | 0.0249 | 0.0092 | 0.0276 | 0.0031 |
| None (raw score) | 0.0450 / 0.0405 | 0.0427 | 0.0979 | 0.0617 | 0.1368 |

Q2 on the chosen calibration (platt):

| cut-off rule | dev shortfall | dev flagged | W37 shortfall | W37 flagged |
|---|---|---|---|---|
| Cumulative precision on training OOF (previous) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Wilson lower bound (90%) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Bootstrap median (200 resamples) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Calibrated probability >= target | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Expected precision on the scored population (label-free) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |

Top 10 pairs overall:

| calibration | cut-off rule | dev shortfall | dev flagged | W37 shortfall | W37 flagged |
|---|---|---|---|---|---|
| None (raw score) | Expected precision on the scored population (label-free) | 0.5822 | 84.6667 | 0.5421 | 315.0000 |
| None (raw score) | Calibrated probability >= target | 0.5848 | 34.3333 | 0.4870 | 129.0000 |
| None (raw score) | Cumulative precision on training OOF (previous) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| None (raw score) | Wilson lower bound (90%) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| None (raw score) | Bootstrap median (200 resamples) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Platt (sigmoid on score) | Cumulative precision on training OOF (previous) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Platt (sigmoid on score) | Wilson lower bound (90%) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Platt (sigmoid on score) | Bootstrap median (200 resamples) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Platt (sigmoid on score) | Calibrated probability >= target | 0.6000 | 0.0000 | 0.6000 | 0.0000 |
| Platt (sigmoid on score) | Expected precision on the scored population (label-free) | 0.6000 | 0.0000 | 0.6000 | 0.0000 |

- **Winner:** calibration `platt`, tier rule `cumulative`.
- **Reason:** lowest Brier within the 1% tie band (simplest method wins), then the tier rule with the lowest shortfall. Production tiers are now alert budgets (P2), so the tier rule only matters for reports.
- **Study-11 ties:**

*Brier score (lower is better); tie-break: lowest Brier; within 1% counts as tied and the simplest method wins*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Platt (sigmoid on score) | 0.0249 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Histogram binning (10 equal-mass bins) | 0.0247 | -0.0002 | -0.0003 | -0.0001 | 0.0000 | better |
| Logit scaling | 0.0247 | -0.0002 | -0.0003 | -0.0001 | 0.0000 | better |
| Beta calibration | 0.0247 | -0.0002 | -0.0002 | -0.0001 | 0.0000 | better |
| Isotonic regression | 0.0248 | -0.0002 | -0.0002 | -0.0001 | 0.0000 | better |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| decision | {'method': 'platt', 'tiers': 'bootstrap'} | {'method': 'platt', 'tiers': 'cumulative'} | changed |

## 3. Text model (study 3)
### 10 Oct run
- **Question:** Which text model best predicts a hardware root cause from the ticket's words - on ticket templates it has never seen?
- **Protocol (as saved):** 84,323 tickets labeled by how they were fixed (hardware fix vs software fix). 20% of ticket TEMPLATES held out for the final test. 3-fold GroupKFold by template on a 15,000-ticket tuning sample. Selection by mean CV ROC-AUC.
- **Rows:** selection tickets NOT FOUND; templates 28,211; held-out tickets NOT FOUND.

- **Candidates:** 7 families, **264 combinations** (TF-IDF grid x classifier grid, as saved).
- **Folds and metric:** see protocol; mean ROC-AUC on unseen templates. Per-fold scores were not saved (only mean and sd): fold scores NOT FOUND. Held-out score = the 20% of templates held out (all weeks; pre-V3 protocol).
- **Selection rule:** highest mean CV ROC-AUC.

| family | grid | combinations | best combination | mean CV AUC | sd | CV macro-F1 | held-out AUC | held-out F1 | seconds |
|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | `C` = [0.3, 1, 3, 10, 30]; `class_weight` = ['balanced', None]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 80 | C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9800 | 0.0001 | 0.9300 | 0.9871 | 0.9527 | 22.9000 |
| SGD | `alpha` = [1e-05, 0.0001, 0.001]; `loss` = ['log_loss', 'modified_huber']; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 48 | alpha=1e-05, loss=log_loss, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9796 | 0.0003 | 0.9304 | 0.9859 | 0.9481 | 14.0000 |
| Linear SVM | `C` = [0.1, 0.3, 1, 3]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 32 | C=0.3, min_df=3, ngram_range=[1, 2], sublinear_tf=False | 0.9794 | 0.0001 | 0.9310 | 0.9859 | 0.9513 | 16.1000 |
| Ridge | `alpha` = [0.3, 1.0, 3.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | alpha=3.0, min_df=3, ngram_range=[1, 2], sublinear_tf=False | 0.9788 | 0.0003 | 0.9289 | 0.9846 | 0.9495 | 15.3000 |
| Passive Aggressive | `C` = [0.01, 0.03, 0.1]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | C=0.01, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9775 | 0.0008 | 0.9319 | 0.9813 | 0.9424 | 9.6000 |
| Multinomial NB | `alpha` = [0.01, 0.1, 0.3, 1.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 32 | alpha=0.01, min_df=1, ngram_range=[1, 1], sublinear_tf=False | 0.9743 | 0.0009 | 0.9132 | 0.9749 | 0.9082 | 8.3000 |
| Complement NB | `alpha` = [0.1, 0.3, 1.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | alpha=0.1, min_df=1, ngram_range=[1, 1], sublinear_tf=False | 0.9739 | 0.0008 | 0.9065 | 0.9746 | 0.9008 | 6.6000 |

Top 10 combinations overall:

| family | combination | mean CV AUC | sd | CV macro-F1 |
|---|---|---|---|---|
| Logistic Regression | C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9800 | 0.0001 | 0.9300 |
| Logistic Regression | C=10, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9798 | 0.0004 | 0.9314 |
| Logistic Regression | C=10, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9797 | 0.0001 | 0.9306 |
| Logistic Regression | C=3, class_weight=balanced, min_df=3, ngram_range=[1, 2], sublinear_tf=False | 0.9797 | 0.0004 | 0.9270 |
| Logistic Regression | C=3, class_weight=balanced, min_df=3, ngram_range=[1, 1], sublinear_tf=True | 0.9796 | 0.0002 | 0.9269 |
| Logistic Regression | C=3, class_weight=None, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9796 | 0.0003 | 0.9298 |
| Logistic Regression | C=3, class_weight=None, min_df=3, ngram_range=[1, 2], sublinear_tf=False | 0.9796 | 0.0003 | 0.9294 |
| SGD | alpha=1e-05, loss=log_loss, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9796 | 0.0003 | 0.9304 |
| Logistic Regression | C=10, class_weight=balanced, min_df=1, ngram_range=[1, 1], sublinear_tf=False | 0.9795 | 0.0008 | 0.9295 |
| Logistic Regression | C=3, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9795 | 0.0006 | 0.9276 |

- **Winner:** Logistic Regression (C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False); random-split AUC 0.9888 (memorisation gap reference).
- **Runner-up:** Logistic Regression (C=10, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=True), CV AUC 0.9798.
- **Reason:** highest mean ROC-AUC on templates the training fold never saw.
- **Study-11 ties:**

*ROC-AUC on unseen ticket templates; tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Logistic Regression: C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9800 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Logistic Regression: C=10, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9798 | -0.0002 | -0.0005 | 0.0001 | 0.1580 | tied |
| Logistic Regression: C=10, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9797 | -0.0002 | -0.0005 | -0.0000 | 0.0460 | worse |
| Logistic Regression: C=3, class_weight=balanced, min_df=3, ngram_range=[1, 2], sublinear_tf=False | 0.9797 | -0.0003 | -0.0006 | 0.0001 | 0.1840 | tied |
| Logistic Regression: C=3, class_weight=balanced, min_df=3, ngram_range=[1, 1], sublinear_tf=True | 0.9796 | -0.0004 | -0.0009 | 0.0002 | 0.1740 | tied |

### v4 run
- **Question:** Which text model best predicts a hardware root cause from the ticket's words - on ticket templates it has never seen?
- **Protocol (as saved):** 24,682 selection-week tickets labeled by how they were fixed (hardware fix vs software fix). Folds: 2026-W35 -> 2026-W36 and back, each validated on templates the training week did not contain (15,000-ticket tuning sample). Locked week 2026-W37: 4,372 tickets on unseen templates, scored once. Selection by mean CV ROC-AUC.
- **Rows:** selection tickets 24,682; templates 9,738; held-out tickets 4,372. Per week and class (recomputed from the saved incidents with the study's own dataset function; nothing fitted):
| week | hardware fix | software fix |
|---|---|---|
| 2026-W35 | 6,503 | 2,464 |
| 2026-W36 | 11,302 | 4,413 |
| 2026-W37 | 6,059 | 4,567 |
| 2026-W38 | 9,377 | 4,608 |
| 2026-W39 | 8,872 | 5,425 |
| 2026-W40 | 8,669 | 3,599 |
| 2026-W41 | 5,662 | 2,803 |
- **Candidates:** 7 families, **264 combinations** (TF-IDF grid x classifier grid, as saved).
- **Folds and metric:** see protocol; mean ROC-AUC on unseen templates. Per-fold scores were not saved (only mean and sd): fold scores NOT FOUND. Held-out score = W37 tickets on templates unseen in the selection weeks.
- **Selection rule:** highest mean CV ROC-AUC.

| family | grid | combinations | best combination | mean CV AUC | sd | CV macro-F1 | held-out AUC | held-out F1 | seconds |
|---|---|---|---|---|---|---|---|---|---|
| Logistic Regression | `C` = [0.3, 1, 3, 10, 30]; `class_weight` = ['balanced', None]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 80 | C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9752 | 0.0016 | 0.9260 | 0.9784 | 0.9145 | 11.7000 |
| Ridge | `alpha` = [0.3, 1.0, 3.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | alpha=3.0, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9751 | 0.0015 | 0.9274 | 0.9773 | 0.9250 | 4.3000 |
| Linear SVM | `C` = [0.1, 0.3, 1, 3]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 32 | C=0.3, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9747 | 0.0021 | 0.9279 | 0.9780 | 0.9149 | 8.0000 |
| SGD | `alpha` = [1e-05, 0.0001, 0.001]; `loss` = ['log_loss', 'modified_huber']; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 48 | alpha=0.0001, loss=log_loss, min_df=3, ngram_range=[1, 2], sublinear_tf=True | 0.9747 | 0.0004 | 0.9231 | 0.9762 | 0.9044 | 6.5000 |
| Multinomial NB | `alpha` = [0.01, 0.1, 0.3, 1.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 32 | alpha=0.01, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 0.9744 | 0.0029 | 0.9147 | 0.9765 | 0.9211 | 4.6000 |
| Complement NB | `alpha` = [0.1, 0.3, 1.0]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | alpha=0.1, min_df=1, ngram_range=[1, 1], sublinear_tf=False | 0.9742 | 0.0016 | 0.8987 | 0.9769 | 0.9148 | 3.5000 |
| Passive Aggressive | `C` = [0.01, 0.03, 0.1]; `min_df` = [1, 3]; `ngram_range` = [[1, 1], [1, 2]]; `sublinear_tf` = [False, True] | 24 | C=0.01, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9732 | 0.0023 | 0.9290 | 0.9754 | 0.9135 | 6.0000 |

Top 10 combinations overall:

| family | combination | mean CV AUC | sd | CV macro-F1 |
|---|---|---|---|---|
| Logistic Regression | C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9752 | 0.0016 | 0.9260 |
| Logistic Regression | C=3, class_weight=None, min_df=3, ngram_range=[1, 2], sublinear_tf=True | 0.9751 | 0.0011 | 0.9238 |
| Ridge | alpha=3.0, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9751 | 0.0015 | 0.9274 |
| Logistic Regression | C=3, class_weight=None, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9750 | 0.0009 | 0.9247 |
| Logistic Regression | C=3, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9749 | 0.0018 | 0.9131 |
| Ridge | alpha=3.0, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9747 | 0.0017 | 0.9261 |
| Logistic Regression | C=1, class_weight=None, min_df=3, ngram_range=[1, 1], sublinear_tf=True | 0.9747 | 0.0003 | 0.9212 |
| Linear SVM | C=0.3, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9747 | 0.0021 | 0.9279 |
| SGD | alpha=0.0001, loss=log_loss, min_df=3, ngram_range=[1, 2], sublinear_tf=True | 0.9747 | 0.0004 | 0.9231 |
| SGD | alpha=0.0001, loss=log_loss, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9746 | 0.0003 | 0.9249 |

- **Winner:** Logistic Regression (C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True); random-split AUC 0.9893 (memorisation gap reference).
- **Runner-up:** Logistic Regression (C=3, class_weight=None, min_df=3, ngram_range=[1, 2], sublinear_tf=True), CV AUC 0.9751.
- **Reason:** highest mean ROC-AUC on templates the training fold never saw.
- **Study-11 ties:**

*ROC-AUC on unseen ticket templates; tie-break: highest mean CV ROC-AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Logistic Regression: C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9752 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Logistic Regression: C=3, class_weight=None, min_df=3, ngram_range=[1, 2], sublinear_tf=True | 0.9751 | -0.0001 | -0.0005 | 0.0003 | 0.6540 | tied |
| Ridge: alpha=3.0, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9749 | -0.0003 | -0.0011 | 0.0006 | 0.5760 | tied |
| Logistic Regression: C=3, class_weight=None, min_df=1, ngram_range=[1, 1], sublinear_tf=True | 0.9750 | -0.0002 | -0.0009 | 0.0005 | 0.6520 | tied |
| Logistic Regression: C=3, class_weight=balanced, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 0.9749 | -0.0003 | -0.0005 | -0.0001 | 0.0000 | worse |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| winner | Logistic Regression (C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False) | Logistic Regression (C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True) | changed |
| held-out AUC of winner | 0.9871 | 0.9784 | changed |
The protocol changed (V3): 10 Oct used 3-fold GroupKFold by template over all weeks; v4 uses W35 <-> W36 folds and scores W37 unseen templates once.

## 5. Text + telemetry fusion (study 5)
### 10 Oct run
- **Question:** How should Signal A (ticket text) and the telemetry risk be combined into one triage score - and on what basis do we choose the weights?
- **Protocol (as saved):** 5,176 tickets on 4,302 monitored devices with a known fix type (33% hardware). Both signals out-of-fold. 5x5 repeated CV grouped by device (25 folds). One-standard-error rule for selection.
- **Rows:** 5,176 tickets on 4,302 devices, hardware share 0.333. Per week and class: NOT FOUND (not saved).
- **Candidates:** 16 fusion methods (no grid except the weight sweep: `w_text` = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0]; sensitivity ±[-0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15]).
- **Folds and metric:** 5 x 5 repeated CV grouped by device (25 folds); ROC-AUC. No locked-week score (the study is CV only); a template-held-out stress test is reported separately.
- **Selection rule:** one-standard-error: among methods within one SE of the best mean AUC, the simplest (lowest complexity) wins.

| method | complexity | folds (min/max AUC) | mean AUC | SE | sd | AP | Brier |
|---|---|---|---|---|---|---|---|
| Rank average (Borda) | 1 | 25 folds, min 0.9526, max 0.9722 | 0.9635 | 0.0009 | 0.0047 | 0.9347 | 0.1272 |
| Text only (Signal A) | 0 | 25 folds, min 0.9526, max 0.9722 | 0.9635 | 0.0009 | 0.0047 | 0.9348 | 0.0674 |
| Tuned weight (grid search) | 1 | 25 folds, min 0.9526, max 0.9722 | 0.9635 | 0.0009 | 0.0047 | 0.9348 | 0.0674 |
| Stacking (logistic + interaction) | 4 | 25 folds, min 0.9521, max 0.9730 | 0.9635 | 0.0010 | 0.0048 | 0.9349 | 0.0675 |
| Stacking (logistic) | 3 | 25 folds, min 0.9524, max 0.9724 | 0.9634 | 0.0009 | 0.0047 | 0.9346 | 0.0675 |
| LogReg-coefficient weights | 1 | 25 folds, min 0.9519, max 0.9721 | 0.9630 | 0.0009 | 0.0047 | 0.9349 | 0.0674 |
| Plan average (A+B)/2 | 1 | 25 folds, min 0.9517, max 0.9720 | 0.9629 | 0.0009 | 0.0047 | 0.9349 | 0.0674 |
| AUC-proportional weights | 1 | 25 folds, min 0.9516, max 0.9720 | 0.9628 | 0.0009 | 0.0047 | 0.9348 | 0.0675 |
| Stacking (gradient boosting) | 10 | 25 folds, min 0.9517, max 0.9715 | 0.9624 | 0.0010 | 0.0048 | 0.9314 | 0.0682 |
| Calibrated average (Platt) | 4 | 25 folds, min 0.9508, max 0.9715 | 0.9623 | 0.0009 | 0.0047 | 0.9335 | 0.1069 |
| Calibrated average (isotonic) | 6 | 25 folds, min 0.9469, max 0.9664 | 0.9584 | 0.0011 | 0.0054 | 0.9235 | 0.1057 |
| Noisy-OR | 0 | 25 folds, min 0.9376, max 0.9590 | 0.9468 | 0.0011 | 0.0056 | 0.9166 | 0.1229 |
| Equal weights (0.5 / 0.5) | 0 | 25 folds, min 0.9326, max 0.9566 | 0.9438 | 0.0012 | 0.0058 | 0.8878 | 0.1097 |
| Geometric mean (AND logic) | 0 | 25 folds, min 0.9234, max 0.9567 | 0.9409 | 0.0015 | 0.0074 | 0.8582 | 0.1273 |
| Max (OR logic) | 0 | 25 folds, min 0.9182, max 0.9460 | 0.9315 | 0.0016 | 0.0078 | 0.9058 | 0.1125 |
| Telemetry only | 0 | 25 folds, min 0.4723, max 0.5351 | 0.5116 | 0.0033 | 0.0165 | 0.3619 | 0.2406 |

- **Winner:** Text only (Signal A). Stress-test choice: Text only (Signal A).
- **Signals alone:** text AUC 0.9636, telemetry AUC 0.5120 (Spearman 0.078).
- **Reason:** the simplest method within one standard error of the best is text only; adding telemetry does not beat text by more than the noise.
- **Study-11 ties:**

*ROC-AUC over 25 device-grouped folds (corrected resampled t-test); tie-break: one-standard-error rule: simplest method within one SE of the best*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Text only (Signal A) | 0.9635 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Rank average (Borda) | 0.9635 | 0.0000 | -0.0000 | 0.0000 | 0.6319 | tied |
| Tuned weight (grid search) | 0.9635 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | tied |
| Stacking (logistic + interaction) | 0.9635 | -0.0001 | -0.0006 | 0.0005 | 0.8544 | tied |
| Stacking (logistic) | 0.9634 | -0.0001 | -0.0005 | 0.0002 | 0.4441 | tied |

### v4 run
- **Question:** How should Signal A (ticket text) and the telemetry risk be combined into one triage score - and on what basis do we choose the weights?
- **Protocol (as saved):** 1,556 tickets on 1,290 monitored devices with a known fix type (33% hardware). Both signals out-of-fold. 5x5 repeated CV grouped by device (25 folds). One-standard-error rule for selection.
- **Rows:** 1,556 tickets on 1,290 devices, hardware share 0.330. Per week and class: NOT FOUND (not saved).
- **Candidates:** 16 fusion methods (no grid except the weight sweep: `w_text` = [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0]; sensitivity ±[-0.15, -0.1, -0.05, 0.0, 0.05, 0.1, 0.15]).
- **Folds and metric:** 5 x 5 repeated CV grouped by device (25 folds); ROC-AUC. No locked-week score (the study is CV only); a template-held-out stress test is reported separately.
- **Selection rule:** one-standard-error: among methods within one SE of the best mean AUC, the simplest (lowest complexity) wins.

| method | complexity | folds (min/max AUC) | mean AUC | SE | sd | AP | Brier |
|---|---|---|---|---|---|---|---|
| LogReg-coefficient weights | 1 | 25 folds, min 0.9401, max 0.9811 | 0.9671 | 0.0020 | 0.0102 | 0.9344 | 0.0639 |
| Plan average (A+B)/2 | 1 | 25 folds, min 0.9401, max 0.9810 | 0.9671 | 0.0020 | 0.0101 | 0.9343 | 0.0636 |
| Text only (Signal A) | 0 | 25 folds, min 0.9410, max 0.9810 | 0.9670 | 0.0020 | 0.0100 | 0.9343 | 0.0630 |
| AUC-proportional weights | 1 | 25 folds, min 0.9404, max 0.9810 | 0.9670 | 0.0020 | 0.0101 | 0.9342 | 0.0634 |
| Stacking (logistic) | 3 | 25 folds, min 0.9402, max 0.9809 | 0.9668 | 0.0020 | 0.0101 | 0.9337 | 0.0620 |
| Tuned weight (grid search) | 1 | 25 folds, min 0.9410, max 0.9810 | 0.9668 | 0.0020 | 0.0101 | 0.9338 | 0.0635 |
| Rank average (Borda) | 1 | 25 folds, min 0.9407, max 0.9803 | 0.9666 | 0.0020 | 0.0098 | 0.9321 | 0.1271 |
| Stacking (logistic + interaction) | 4 | 25 folds, min 0.9393, max 0.9808 | 0.9665 | 0.0020 | 0.0102 | 0.9334 | 0.0621 |
| Calibrated average (isotonic) | 6 | 25 folds, min 0.9354, max 0.9801 | 0.9651 | 0.0023 | 0.0113 | 0.9216 | 0.1001 |
| Stacking (gradient boosting) | 10 | 25 folds, min 0.9331, max 0.9798 | 0.9634 | 0.0023 | 0.0114 | 0.9315 | 0.0622 |
| Calibrated average (Platt) | 4 | 25 folds, min 0.9150, max 0.9787 | 0.9536 | 0.0033 | 0.0163 | 0.9125 | 0.0991 |
| Noisy-OR | 0 | 25 folds, min 0.9258, max 0.9762 | 0.9522 | 0.0028 | 0.0142 | 0.9201 | 0.1025 |
| Equal weights (0.5 / 0.5) | 0 | 25 folds, min 0.9197, max 0.9729 | 0.9484 | 0.0030 | 0.0148 | 0.8945 | 0.1225 |
| Max (OR logic) | 0 | 25 folds, min 0.9158, max 0.9717 | 0.9451 | 0.0030 | 0.0151 | 0.9145 | 0.0942 |
| Geometric mean (AND logic) | 0 | 25 folds, min 0.8657, max 0.9018 | 0.8840 | 0.0024 | 0.0118 | 0.7560 | 0.1846 |
| Telemetry only | 0 | 25 folds, min 0.2605, max 0.4147 | 0.3437 | 0.0096 | 0.0478 | 0.2715 | 0.2851 |

- **Winner:** Text only (Signal A). Stress-test choice: Text only (Signal A).
- **Signals alone:** text AUC 0.9690, telemetry AUC 0.3330 (Spearman -0.339).
- **Reason:** the simplest method within one standard error of the best is text only; adding telemetry does not beat text by more than the noise.
- **Study-11 ties:**

*ROC-AUC over 25 device-grouped folds (corrected resampled t-test); tie-break: one-standard-error rule: simplest method within one SE of the best*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Text only (Signal A) | 0.9670 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| LogReg-coefficient weights | 0.9671 | 0.0000 | -0.0006 | 0.0006 | 0.9790 | tied |
| Plan average (A+B)/2 | 0.9671 | 0.0000 | -0.0005 | 0.0005 | 0.9914 | tied |
| AUC-proportional weights | 0.9670 | -0.0000 | -0.0004 | 0.0004 | 0.8736 | tied |
| Stacking (logistic) | 0.9668 | -0.0003 | -0.0009 | 0.0003 | 0.3787 | tied |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| decision | Text only (Signal A) | Text only (Signal A) | same |
| tickets | 5,176 | 1,556 | changed |
v4 (V3) uses selection-week tickets only and a selection-week telemetry predictor.

## 7. Root-cause memory, modes B and C, incl. extra tables (study 7)
### 10 Oct run
- **Question:** When a ticket opens (mode B: text + telemetry) or a device is predicted to fail (mode C: telemetry only), which method best names the root cause and finds the past incidents to refer to?
- **Protocol (as saved):** 2,745 past incidents on monitored devices with a root cause read from the close notes. Memory = earlier incidents, queries = later incidents. Selection: highest mean macro-F1 over week-blocked folds on 2026-W35, 2026-W36 among configurations whose dev acc@1 and acc@3 are at least the baseline's; untouched 2026-W37 reported once. Mode C uses telemetry ending 3 days before the ticket (what a prediction would see).
- **Rows (class counts, as saved):** {'Access / account fix': 1124, 'User guidance / no fault': 533, 'Hardware replaced / repaired': 369, 'Software fix / reinstall': 294, 'Restart / power cycle': 143, 'Network fix': 127, 'Known problem / workaround': 71, 'Driver / patch update': 49, 'Disk cleanup': 17, 'Auto-cleared / monitoring': 16, 'Other fix': 2}. Per week: NOT FOUND (not saved).
- **Folds and metric:** 2 week-blocked selection folds; mean macro-F1 (acc@1, acc@3 also saved); W37 scored once.
- **Selection rule:** max mean macro-F1 among configurations whose acc@1 AND acc@3 are at least the class-prior baseline's (floor); if none, the top-3 floor only; else max acc@3. Extra tables adopted only if they win every selection fold AND gain >= +0.02 macro-F1.
#### Mode C: predicted incident, all causes (telemetry): 813 configurations in 23 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1876 / 0.1637 | 0.1757 | 0.4462 | 0.7629 | 0.1593 | 0.4193 | 0.7447 |
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1856 / 0.1627 | 0.1742 | 0.4079 | 0.6138 | 0.1532 | 0.3755 | 0.5770 |
| Learned similarity (random-forest proximity) + prior blend | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.2 | 0.1760 / 0.1634 | 0.1697 | 0.4190 | 0.7369 | 0.1601 | 0.3892 | 0.7046 |
| Telemetry classifier: Extra Trees + prior blend | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.1758 / 0.1591 | 0.1674 | 0.4530 | 0.7660 | 0.1437 | 0.4193 | 0.7497 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.1598 / 0.1550 | 0.1574 | 0.3757 | 0.7224 | 0.1603 | 0.3830 | 0.7171 |
| Telemetry classifier: Random Forest + prior blend | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 24 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} / prior λ=0.2 | 0.1453 / 0.1657 | 0.1555 | 0.4714 | 0.7772 | 0.1302 | 0.4318 | 0.7547 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (10 comps) / k=3 / uniform | 0.1872 / 0.1238 | 0.1555 | 0.4315 | 0.6394 | 0.1103 | 0.3667 | 0.5907 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=5 / similarity | 0.1424 / 0.1560 | 0.1492 | 0.3907 | 0.6590 | 0.1110 | 0.3730 | 0.6533 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) + prior blend | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | PCA-whitened Euclidean (10 comps) / k=3 / similarity / prior λ=0.4 | 0.1648 / 0.1328 | 0.1488 | 0.4373 | 0.7223 | 0.1109 | 0.3742 | 0.6884 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Manhattan (z-scored) / k=5 / similarity | 0.1371 / 0.1559 | 0.1465 | 0.4003 | 0.6659 | 0.1279 | 0.3767 | 0.6658 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (10 dims) / k=3 / similarity | 0.1430 / 0.1497 | 0.1463 | 0.3536 | 0.6120 | 0.1343 | 0.3542 | 0.6158 |
| Supervised feature weighting + prior blend | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 36 | Importance-weighted Euclidean / k=5 / similarity / prior λ=0.2 | 0.1397 / 0.1510 | 0.1454 | 0.4197 | 0.7164 | 0.1084 | 0.3905 | 0.7184 |
| Distance on standardised telemetry + prior blend | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Euclidean (z-scored) / k=5 / similarity / prior λ=0.2 | 0.1418 / 0.1458 | 0.1438 | 0.4225 | 0.7215 | 0.1138 | 0.3955 | 0.7109 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.05, 'max_depth': None} | 0.1314 / 0.1500 | 0.1407 | 0.4417 | 0.7617 | 0.1076 | 0.4243 | 0.7434 |
| Learned metric (NCA) + prior blend | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 72 | NCA learned metric (10 dims) / k=3 / similarity / prior λ=0.2 | 0.1415 / 0.1368 | 0.1391 | 0.3896 | 0.7012 | 0.1368 | 0.3880 | 0.7171 |
| Telemetry classifier: Hist Gradient Boosting + prior blend | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Hist Gradient Boosting {'learning_rate': 0.05, 'max_depth': None} / prior λ=0.2 | 0.1267 / 0.1492 | 0.1380 | 0.4432 | 0.7629 | 0.1069 | 0.4280 | 0.7284 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 10, 'class_weight': None} | 0.1223 / 0.1479 | 0.1351 | 0.3363 | 0.6920 | 0.1305 | 0.3892 | 0.6846 |
| Telemetry classifier: Logistic Regression + prior blend | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 18 | Logistic Regression {'C': 10, 'class_weight': 'balanced'} / prior λ=0.4 | 0.1244 / 0.1375 | 0.1310 | 0.2647 | 0.6845 | 0.1176 | 0.3016 | 0.6758 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=5 / uniform | 0.1037 / 0.1182 | 0.1109 | 0.3708 | 0.6183 | 0.1202 | 0.3792 | 0.6183 |
| Symptom overlap (Jaccard) + prior blend | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Jaccard on symptoms (p80) / k=5 / similarity / prior λ=0.2 | 0.1102 / 0.1092 | 0.1097 | 0.3733 | 0.6889 | 0.1184 | 0.3767 | 0.6859 |
| Telemetry classifier: Gaussian NB + prior blend | `family` = ['Gaussian NB']; `params` = [{}]; `prior_blend` = [0.2, 0.4, 0.6] | 3 | Gaussian NB / prior λ=0.4 | 0.0715 / 0.0576 | 0.0646 | 0.0919 | 0.6606 | 0.0607 | 0.1151 | 0.6408 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.0706 / 0.0576 | 0.0641 | 0.0911 | 0.3407 | 0.0603 | 0.1139 | 0.3229 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.0498 / 0.0536 | 0.0517 | 0.3975 | 0.7575 | 0.0539 | 0.4218 | 0.6959 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1876 / 0.1637 | 0.1757 | 0.4462 | 0.7629 | 0.1593 |
| Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1856 / 0.1627 | 0.1742 | 0.4079 | 0.6138 | 0.1532 |
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.2 | 0.1760 / 0.1634 | 0.1697 | 0.4190 | 0.7369 | 0.1601 |
| Random-forest proximity (min leaf 1) / k=3 / uniform | 0.1789 / 0.1569 | 0.1679 | 0.4261 | 0.6138 | 0.1153 |
| Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.1758 / 0.1591 | 0.1674 | 0.4530 | 0.7660 | 0.1437 |
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | 0.1711 / 0.1631 | 0.1671 | 0.4263 | 0.7369 | 0.1521 |
| Random-forest proximity (min leaf 1) / k=5 / similarity / prior λ=0.2 | 0.1633 / 0.1629 | 0.1631 | 0.4372 | 0.7381 | 0.1540 |
| Random-forest proximity (min leaf 1) / k=5 / uniform / prior λ=0.2 | 0.1634 / 0.1624 | 0.1629 | 0.4453 | 0.7432 | 0.1387 |
| Random-forest proximity (min leaf 1) / k=5 / similarity | 0.1631 / 0.1621 | 0.1626 | 0.4283 | 0.6428 | 0.1658 |
| Random-forest proximity (min leaf 1) / k=3 / uniform / prior λ=0.2 | 0.1678 / 0.1572 | 0.1625 | 0.4326 | 0.7369 | 0.1287 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1757 | 0.4462 | 0.7629 | 0.1593 | 0.4193 | 0.7447 |
| chosen | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1757 | 0.4462 | 0.7629 | 0.1593 | 0.4193 | 0.7447 |
| acc3 | Random Forest {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10} | 0.1314 | 0.4780 | 0.7830 | 0.1029 | 0.4406 | 0.7660 |
| acc1 | Random Forest {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10} | 0.1285 | 0.4850 | 0.7830 | 0.0996 | 0.4393 | 0.7584 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}**.

#### Mode Cd: predicted incident, device causes (telemetry; production mode C): 813 configurations in 23 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 5) / k=1 / uniform | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.4627 | 0.2089 | 0.2904 | 0.3663 |
| Learned similarity (random-forest proximity) + prior blend | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Random-forest proximity (min leaf 5) / k=1 / uniform / prior λ=0.2 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 | 0.2904 | 0.7987 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (10 comps) / k=3 / similarity | 0.2472 / 0.2151 | 0.2312 | 0.3884 | 0.6327 | 0.1864 | 0.2805 | 0.6238 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) + prior blend | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | PCA-whitened Euclidean (10 comps) / k=1 / uniform / prior λ=0.2 | 0.2492 / 0.2129 | 0.2310 | 0.3680 | 0.8138 | 0.2025 | 0.2772 | 0.7888 |
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10} | 0.2394 / 0.2091 | 0.2242 | 0.4060 | 0.8120 | 0.2067 | 0.3300 | 0.8284 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Manhattan (z-scored) / k=3 / similarity | 0.2175 / 0.2272 | 0.2224 | 0.3818 | 0.6312 | 0.2188 | 0.3135 | 0.6634 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.2202 / 0.2183 | 0.2192 | 0.3433 | 0.7860 | 0.2185 | 0.3069 | 0.7888 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=5 / similarity | 0.2204 / 0.2074 | 0.2139 | 0.3950 | 0.7083 | 0.2309 | 0.3432 | 0.7426 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (30 dims) / k=5 / similarity | 0.2178 / 0.2092 | 0.2135 | 0.3921 | 0.6879 | 0.1907 | 0.2937 | 0.7096 |
| Learned metric (NCA) + prior blend | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 72 | NCA learned metric (30 dims) / k=5 / similarity / prior λ=0.2 | 0.2176 / 0.2071 | 0.2123 | 0.4113 | 0.7724 | 0.1947 | 0.3234 | 0.7756 |
| Distance on standardised telemetry + prior blend | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Manhattan (z-scored) / k=3 / similarity / prior λ=0.2 | 0.1949 / 0.2278 | 0.2114 | 0.4195 | 0.7879 | 0.2396 | 0.3498 | 0.7888 |
| Supervised feature weighting + prior blend | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 36 | Importance-weighted Euclidean / k=1 / uniform / prior λ=0.2 | 0.1842 / 0.2240 | 0.2041 | 0.3440 | 0.8098 | 0.2453 | 0.2904 | 0.8218 |
| Telemetry classifier: Logistic Regression + prior blend | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 18 | Logistic Regression {'C': 10, 'class_weight': 'balanced'} / prior λ=0.2 | 0.1747 / 0.2271 | 0.2009 | 0.2703 | 0.7971 | 0.1792 | 0.2343 | 0.7558 |
| Telemetry classifier: Extra Trees + prior blend | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.2118 / 0.1871 | 0.1994 | 0.4033 | 0.8129 | 0.2230 | 0.3564 | 0.8053 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 10, 'class_weight': None} | 0.1583 / 0.2285 | 0.1934 | 0.2884 | 0.7591 | 0.1642 | 0.2607 | 0.7690 |
| Telemetry classifier: Hist Gradient Boosting + prior blend | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Hist Gradient Boosting {'learning_rate': 0.1, 'max_depth': None} / prior λ=0.2 | 0.1967 / 0.1862 | 0.1915 | 0.4191 | 0.7998 | 0.2164 | 0.3432 | 0.8086 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.1, 'max_depth': None} | 0.1954 / 0.1869 | 0.1911 | 0.4137 | 0.7902 | 0.2153 | 0.3432 | 0.8020 |
| Telemetry classifier: Random Forest + prior blend | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 24 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10} / prior λ=0.2 | 0.1765 / 0.1885 | 0.1825 | 0.4482 | 0.8276 | 0.2098 | 0.3795 | 0.8152 |
| Symptom overlap (Jaccard) + prior blend | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Jaccard on symptoms (p90) / k=1 / similarity / prior λ=0.2 | 0.1578 / 0.1747 | 0.1663 | 0.3405 | 0.8032 | 0.2012 | 0.2838 | 0.7888 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=5 / uniform | 0.1695 / 0.1580 | 0.1638 | 0.3064 | 0.6866 | 0.1856 | 0.3036 | 0.7228 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.1352 / 0.1286 | 0.1319 | 0.1623 | 0.5344 | 0.1117 | 0.1188 | 0.4686 |
| Telemetry classifier: Gaussian NB + prior blend | `family` = ['Gaussian NB']; `params` = [{}]; `prior_blend` = [0.2, 0.4, 0.6] | 3 | Gaussian NB / prior λ=0.2 | 0.1352 / 0.1286 | 0.1319 | 0.1623 | 0.7757 | 0.1117 | 0.1188 | 0.7063 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.1080 / 0.0921 | 0.1000 | 0.4304 | 0.8053 | 0.0696 | 0.2640 | 0.7888 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Random-forest proximity (min leaf 5) / k=1 / uniform | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.4627 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / uniform / prior λ=0.2 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / uniform / prior λ=0.4 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / uniform / prior λ=0.6 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / similarity | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.4627 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / similarity / prior λ=0.2 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / similarity / prior λ=0.4 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 5) / k=1 / similarity / prior λ=0.6 | 0.2279 / 0.2613 | 0.2446 | 0.3889 | 0.8279 | 0.2089 |
| Random-forest proximity (min leaf 1) / k=1 / uniform | 0.2347 / 0.2430 | 0.2389 | 0.3969 | 0.4674 | 0.2283 |
| Random-forest proximity (min leaf 1) / k=1 / uniform / prior λ=0.2 | 0.2347 / 0.2430 | 0.2389 | 0.3969 | 0.8183 | 0.2283 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Random-forest proximity (min leaf 5) / k=1 / uniform | 0.2446 | 0.3889 | 0.4627 | 0.2089 | 0.2904 | 0.3663 |
| chosen | Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | 0.2281 | 0.4317 | 0.8121 | 0.2190 | 0.3399 | 0.7723 |
| acc3 | Jaccard on symptoms (p80) / k=10 / similarity / prior λ=0.6 | 0.1207 | 0.4114 | 0.8431 | 0.1346 | 0.3366 | 0.7888 |
| acc1 | Cosine (z-scored) / k=20 / uniform | 0.1741 | 0.4720 | 0.7954 | 0.1837 | 0.3960 | 0.8218 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Random-forest proximity (min leaf 1) | k=3 | similarity | prior λ=0.4**.

#### Mode B: new ticket (text + telemetry): 307 configurations in 19 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Text classifier: Text Logistic Regression | `family` = ['Text Logistic Regression']; `params` = [{'C': 0.3, 'class_weight': 'balanced'}, {'C': 0.3, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}, {'C': 3, 'class_weight': 'balanced'}, {'C': 3, 'class_weight': None}] | 8 | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3789 / 0.3233 | 0.3511 | 0.6279 | 0.8712 | 0.3785 | 0.6370 | 0.8974 |
| Text similarity (TF-IDF cosine) | `spec` = [{'sim': 'text'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | TF-IDF cosine on ticket text / k=5 / similarity | 0.3589 / 0.2940 | 0.3264 | 0.5975 | 0.8148 | 0.3407 | 0.6220 | 0.8123 |
| Late fusion (probability average) | `w` = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]; `text` = [{'family': 'Text Logistic Regression', 'params': {'C': 3, 'class_weight': None}}]; `tel` = [{'family': 'Random Forest', 'params': {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}}] | 9 | Late fusion w_text=0.9 | 0.3254 / 0.2564 | 0.2909 | 0.6334 | 0.8670 | 0.3405 | 0.6233 | 0.8899 |
| Early fusion (joint features) | `dims` = [50, 100]; `model` = ['HistGB', 'LogReg'] | 4 | Early fusion: text SVD 100 + telemetry -> HistGB | 0.2946 / 0.2811 | 0.2878 | 0.6252 | 0.8519 | 0.2931 | 0.6083 | 0.8536 |
| Hybrid text + telemetry similarity | `alpha` = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]; `tel_spec` = [{'sim': 'cosine'}, {'sim': 'importance'}, {'sim': 'rf', 'leaf': 5}]; `k` = [10, 20]; `weighting` = ['similarity'] | 66 | Hybrid α_text=0.9 + Cosine (z-scored) / k=10 | 0.3049 / 0.2672 | 0.2860 | 0.6031 | 0.8341 | 0.3116 | 0.5870 | 0.8335 |
| Text classifier: Text Complement NB | `family` = ['Text Complement NB']; `params` = [{'alpha': 0.1}, {'alpha': 0.3}, {'alpha': 1.0}] | 3 | Text Complement NB {'alpha': 0.1} | 0.3151 / 0.2558 | 0.2854 | 0.6197 | 0.8339 | 0.3243 | 0.6345 | 0.8511 |
| Stacking | `text` = [{'family': 'Text Logistic Regression', 'params': {'C': 3, 'class_weight': None}}]; `tel` = [{'family': 'Random Forest', 'params': {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}}] | 1 | Stacking (logistic over text + telemetry probabilities) | 0.2832 / 0.2249 | 0.2540 | 0.6205 | 0.8624 | 0.3154 | 0.6270 | 0.8798 |
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1479 / 0.1691 | 0.1585 | 0.4336 | 0.7595 | 0.1377 | 0.4280 | 0.7409 |
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 5) / k=10 / uniform | 0.1512 / 0.1584 | 0.1548 | 0.4486 | 0.7063 | 0.1172 | 0.4255 | 0.6671 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.1469 / 0.1472 | 0.1470 | 0.3729 | 0.7180 | 0.1647 | 0.3992 | 0.7284 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Cosine (z-scored) / k=3 / uniform | 0.1391 / 0.1533 | 0.1462 | 0.3945 | 0.6359 | 0.1096 | 0.3605 | 0.6183 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (20 comps) / k=10 / similarity | 0.1310 / 0.1461 | 0.1385 | 0.4298 | 0.7303 | 0.1077 | 0.3980 | 0.7134 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=3 / uniform | 0.1190 / 0.1560 | 0.1375 | 0.3960 | 0.6285 | 0.1353 | 0.3755 | 0.6220 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (30 dims) / k=10 / similarity | 0.1346 / 0.1398 | 0.1372 | 0.4201 | 0.7132 | 0.1262 | 0.3967 | 0.6934 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.05, 'max_depth': None} | 0.1386 / 0.1345 | 0.1365 | 0.4285 | 0.7597 | 0.1036 | 0.4218 | 0.7534 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 1, 'class_weight': None} | 0.1235 / 0.1440 | 0.1338 | 0.3471 | 0.7028 | 0.1051 | 0.3967 | 0.7159 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=3 / similarity | 0.1300 / 0.1164 | 0.1232 | 0.3378 | 0.5916 | 0.1149 | 0.3191 | 0.6020 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.0614 / 0.0658 | 0.0636 | 0.0957 | 0.3457 | 0.0796 | 0.1327 | 0.3592 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.0498 / 0.0536 | 0.0517 | 0.3975 | 0.7575 | 0.0539 | 0.4218 | 0.6959 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3789 / 0.3233 | 0.3511 | 0.6279 | 0.8712 | 0.3785 |
| Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.3773 / 0.3093 | 0.3433 | 0.6152 | 0.8660 | 0.3883 |
| Text Logistic Regression {'C': 1, 'class_weight': 'balanced'} | 0.3629 / 0.3102 | 0.3365 | 0.5936 | 0.8493 | 0.3727 |
| TF-IDF cosine on ticket text / k=5 / similarity | 0.3589 / 0.2940 | 0.3264 | 0.5975 | 0.8148 | 0.3407 |
| TF-IDF cosine on ticket text / k=3 / similarity | 0.3312 / 0.2975 | 0.3143 | 0.5908 | 0.7839 | 0.3343 |
| TF-IDF cosine on ticket text / k=1 / uniform | 0.3269 / 0.2956 | 0.3113 | 0.5773 | 0.6717 | 0.3313 |
| TF-IDF cosine on ticket text / k=1 / similarity | 0.3269 / 0.2956 | 0.3113 | 0.5773 | 0.6717 | 0.3313 |
| Text Logistic Regression {'C': 0.3, 'class_weight': 'balanced'} | 0.3393 / 0.2783 | 0.3088 | 0.5569 | 0.8295 | 0.3290 |
| Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3220 / 0.2913 | 0.3067 | 0.6360 | 0.8743 | 0.3654 |
| TF-IDF cosine on ticket text / k=5 / uniform | 0.3096 / 0.2969 | 0.3032 | 0.5928 | 0.8100 | 0.3568 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3511 | 0.6279 | 0.8712 | 0.3785 | 0.6370 | 0.8974 |
| chosen | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3511 | 0.6279 | 0.8712 | 0.3785 | 0.6370 | 0.8974 |
| acc3 | Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3067 | 0.6360 | 0.8743 | 0.3654 | 0.6383 | 0.8874 |
| acc1 | Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3067 | 0.6360 | 0.8743 | 0.3654 | 0.6383 | 0.8874 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Text Logistic Regression {'C': 10, 'class_weight': 'balanced'}**.

#### Extra Orion tables (mode Cd, identical incident rows)
644 cases with every table (999 in scope).

| feature set | best method | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|---|
| Base (15 metrics, current) | Random Forest / prior λ=0.6 | 0.1236 / 0.1036 | 0.1136 | 0.4841 | 0.8491 | 0.0886 |
| Base + all extra tables | Random Forest / prior λ=0.4 | 0.1740 / 0.1384 | 0.1562 | 0.5051 | 0.8510 | 0.1714 |
| Extra tables only | Random Forest / prior λ=0.6 | 0.1128 / 0.1036 | 0.1082 | 0.4812 | 0.8499 | 0.0772 |
| Base + Performance categories | NCA learned metric (10 dims) / k=3 / uniform / prior λ=0.6 | 0.1764 / 0.1789 | 0.1777 | 0.4429 | 0.8447 | 0.1254 |
| Base + System event log | Random Forest / prior λ=0.2 | 0.1932 / 0.1916 | 0.1924 | 0.4905 | 0.8483 | 0.2181 |
| Base + Disk hygiene / SMART | NCA learned metric (10 dims) / k=3 / uniform / prior λ=0.6 | 0.1753 / 0.1694 | 0.1723 | 0.4526 | 0.8562 | 0.1396 |
| Base + Battery | Random Forest / prior λ=0.6 | 0.1236 / 0.1036 | 0.1136 | 0.4841 | 0.8602 | 0.0899 |
| Base + Driver errors | Random Forest / prior λ=0.4 | 0.1781 / 0.1624 | 0.1702 | 0.5089 | 0.8538 | 0.1623 |
| Base + Application performance | Random Forest / prior λ=0.6 | 0.1236 / 0.1036 | 0.1136 | 0.4841 | 0.8481 | 0.0900 |
| Base + Top processes | Random Forest / prior λ=0.4 | 0.1760 / 0.1396 | 0.1578 | 0.5053 | 0.8502 | 0.1600 |
| Base + Wi-Fi | Random Forest / prior λ=0.4 | 0.1787 / 0.1574 | 0.1680 | 0.5154 | 0.8538 | 0.1653 |

Baseline (class prior): mean macro-F1 0.1082. Winner: Base + System event log | Random Forest | prior λ=0.2; wins every fold: True; gain 0.0788; adopted: ['System event log'].

- **Production decision (as saved):** {"mode_c": {"kind": "tel_classifier", "family": "Random Forest", "params": {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": null}, "prior_blend": 0.2, "scope": "device", "extra_groups": ["System event log"]}, "mode_b": {"kind": "text_classifier", "family": "Text Logistic Regression", "params": {"C": 10, "class_weight": "balanced"}, "ref_spec": {"sim": "text"}}}
- **Reason:** highest macro-F1 among configurations that are at least as good as always listing the commonest causes (top-1 and top-3).
- **Study-11 ties:**

*macro-F1 (mode B); tie-break: top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3511 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.3433 | -0.0078 | -0.0210 | 0.0046 | 0.2400 | tied |
| Text Logistic Regression {'C': 1, 'class_weight': 'balanced'} | 0.3365 | -0.0146 | -0.0337 | 0.0055 | 0.1880 | tied |
| TF-IDF cosine on ticket text / k=5 / similarity | 0.3264 | -0.0246 | -0.0512 | 0.0004 | 0.0580 | tied |
| TF-IDF cosine on ticket text / k=3 / similarity | 0.3143 | -0.0368 | -0.0589 | -0.0149 | 0.0020 | worse |

*macro-F1 (mode Cd); tie-break: top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | 0.2281 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.6 | 0.2019 | -0.0263 | -0.0491 | -0.0063 | 0.0020 | worse |
| Extra Trees {'min_samples_leaf': 1, 'class_weight': None} | 0.1897 | -0.0384 | -0.0701 | -0.0081 | 0.0100 | worse |
| Manhattan (z-scored) / k=10 / uniform / prior λ=0.2 | 0.1897 | -0.0385 | -0.0727 | -0.0054 | 0.0280 | worse |
| Random-forest proximity (min leaf 5) / k=10 / uniform / prior λ=0.4 | 0.1873 | -0.0409 | -0.0739 | -0.0093 | 0.0060 | worse |

### v4 run
- **Question:** When a ticket opens (mode B: text + telemetry) or a device is predicted to fail (mode C: telemetry only), which method best names the root cause and finds the past incidents to refer to?
- **Protocol (as saved):** 3,013 past incidents on monitored devices with a root cause read from the close notes. Memory = earlier incidents, queries = later incidents. Selection: highest mean macro-F1 over week-blocked folds on 2026-W35, 2026-W36 among configurations whose dev acc@1 and acc@3 are at least the baseline's; untouched 2026-W37 reported once. Mode C uses telemetry ending 3 days before the ticket (what a prediction would see).
- **Rows (class counts, as saved):** {'Access / account fix': 1199, 'User guidance / no fault': 565, 'Hardware replaced / repaired': 456, 'Software fix / reinstall': 303, 'Restart / power cycle': 154, 'Network fix': 141, 'Known problem / workaround': 71, 'Auto-cleared / monitoring': 56, 'Driver / patch update': 49, 'Disk cleanup': 17, 'Other fix': 2}. Per week: NOT FOUND (not saved).
- **Folds and metric:** 2 week-blocked selection folds; mean macro-F1 (acc@1, acc@3 also saved); W37 scored once.
- **Selection rule:** max mean macro-F1 among configurations whose acc@1 AND acc@3 are at least the class-prior baseline's (floor); if none, the top-3 floor only; else max acc@3. Extra tables adopted only if they win every selection fold AND gain >= +0.02 macro-F1.
#### Mode C: predicted incident, all causes (telemetry): 813 configurations in 23 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1730 / 0.2070 | 0.1900 | 0.3956 | 0.6188 | 0.1489 | 0.3980 | 0.5876 |
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1771 / 0.1863 | 0.1817 | 0.4246 | 0.7591 | 0.1921 | 0.4379 | 0.7705 |
| Telemetry classifier: Extra Trees + prior blend | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.1631 / 0.1816 | 0.1724 | 0.4269 | 0.7649 | 0.2127 | 0.4534 | 0.7661 |
| Telemetry classifier: Random Forest + prior blend | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 24 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10} / prior λ=0.2 | 0.1675 / 0.1760 | 0.1718 | 0.4492 | 0.7716 | 0.1974 | 0.4601 | 0.7772 |
| Learned similarity (random-forest proximity) + prior blend | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.2 | 0.1611 / 0.1773 | 0.1692 | 0.4129 | 0.7423 | 0.1472 | 0.4002 | 0.7095 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.1667 / 0.1678 | 0.1672 | 0.3653 | 0.7266 | 0.2033 | 0.4146 | 0.7517 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Manhattan (z-scored) / k=5 / uniform | 0.1496 / 0.1514 | 0.1505 | 0.4310 | 0.6698 | 0.1457 | 0.4346 | 0.6519 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (40 comps) / k=3 / uniform | 0.1396 / 0.1605 | 0.1501 | 0.3899 | 0.6095 | 0.1371 | 0.3947 | 0.6197 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=5 / similarity | 0.1474 / 0.1467 | 0.1470 | 0.3854 | 0.6698 | 0.1855 | 0.3991 | 0.6696 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.05, 'max_depth': 3} | 0.1424 / 0.1488 | 0.1456 | 0.4600 | 0.7667 | 0.1413 | 0.4590 | 0.7639 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (10 dims) / k=10 / similarity | 0.1527 / 0.1363 | 0.1445 | 0.4191 | 0.6934 | 0.1579 | 0.4512 | 0.7073 |
| Telemetry classifier: Hist Gradient Boosting + prior blend | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Hist Gradient Boosting {'learning_rate': 0.1, 'max_depth': 3} / prior λ=0.2 | 0.1426 / 0.1462 | 0.1444 | 0.4459 | 0.7771 | 0.1359 | 0.4545 | 0.7528 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 10, 'class_weight': None} | 0.1492 / 0.1367 | 0.1429 | 0.3354 | 0.7012 | 0.1298 | 0.4080 | 0.7106 |
| Distance on standardised telemetry + prior blend | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Manhattan (z-scored) / k=10 / uniform / prior λ=0.2 | 0.1468 / 0.1388 | 0.1428 | 0.4606 | 0.7514 | 0.1246 | 0.4523 | 0.7206 |
| Telemetry classifier: Logistic Regression + prior blend | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 18 | Logistic Regression {'C': 0.1, 'class_weight': 'balanced'} / prior λ=0.4 | 0.1362 / 0.1473 | 0.1417 | 0.3289 | 0.6844 | 0.1644 | 0.3958 | 0.7118 |
| Learned metric (NCA) + prior blend | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 72 | NCA learned metric (10 dims) / k=10 / uniform / prior λ=0.2 | 0.1506 / 0.1291 | 0.1398 | 0.4303 | 0.7250 | 0.1241 | 0.4268 | 0.7140 |
| Supervised feature weighting + prior blend | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 36 | Importance-weighted Euclidean / k=5 / uniform / prior λ=0.2 | 0.1339 / 0.1419 | 0.1379 | 0.4184 | 0.7277 | 0.1608 | 0.4180 | 0.7173 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=10 / uniform | 0.1562 / 0.1188 | 0.1375 | 0.4114 | 0.6944 | 0.1319 | 0.3758 | 0.6896 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) + prior blend | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | PCA-whitened Euclidean (20 comps) / k=5 / similarity / prior λ=0.2 | 0.1283 / 0.1430 | 0.1357 | 0.4197 | 0.7228 | 0.1645 | 0.4180 | 0.7506 |
| Symptom overlap (Jaccard) + prior blend | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Jaccard on symptoms (p80) / k=10 / similarity / prior λ=0.2 | 0.1537 / 0.1165 | 0.1351 | 0.4115 | 0.7338 | 0.1220 | 0.4091 | 0.7284 |
| Telemetry classifier: Gaussian NB + prior blend | `family` = ['Gaussian NB']; `params` = [{}]; `prior_blend` = [0.2, 0.4, 0.6] | 3 | Gaussian NB / prior λ=0.6 | 0.0777 / 0.0672 | 0.0724 | 0.0934 | 0.6535 | 0.1029 | 0.1319 | 0.6475 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.0764 / 0.0669 | 0.0717 | 0.0908 | 0.3227 | 0.1022 | 0.1297 | 0.3581 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.0498 / 0.0518 | 0.0508 | 0.3875 | 0.7568 | 0.0532 | 0.4135 | 0.6962 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1730 / 0.2070 | 0.1900 | 0.3956 | 0.6188 | 0.1489 |
| Random-forest proximity (min leaf 1) / k=3 / uniform | 0.1624 / 0.2149 | 0.1886 | 0.4143 | 0.6188 | 0.1384 |
| Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1771 / 0.1863 | 0.1817 | 0.4246 | 0.7591 | 0.1921 |
| Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10} | 0.1653 / 0.1824 | 0.1738 | 0.4014 | 0.7527 | 0.1945 |
| Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.1631 / 0.1816 | 0.1724 | 0.4269 | 0.7649 | 0.2127 |
| Random Forest {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10} | 0.1662 / 0.1775 | 0.1719 | 0.4601 | 0.7770 | 0.1972 |
| Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10} / prior λ=0.2 | 0.1675 / 0.1760 | 0.1718 | 0.4492 | 0.7716 | 0.1974 |
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.2 | 0.1611 / 0.1773 | 0.1692 | 0.4129 | 0.7423 | 0.1472 |
| Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | 0.1589 / 0.1775 | 0.1682 | 0.4256 | 0.7427 | 0.1508 |
| Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.1667 / 0.1678 | 0.1672 | 0.3653 | 0.7266 | 0.2033 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1900 | 0.3956 | 0.6188 | 0.1489 | 0.3980 | 0.5876 |
| chosen | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1817 | 0.4246 | 0.7591 | 0.1921 | 0.4379 | 0.7705 |
| acc3 | Random Forest {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10} | 0.1344 | 0.4811 | 0.7873 | 0.1231 | 0.4634 | 0.7772 |
| acc1 | Extra Trees {'min_samples_leaf': 5, 'class_weight': None} | 0.1296 | 0.4880 | 0.7867 | 0.1152 | 0.4590 | 0.7816 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}**.

#### Mode Cd: predicted incident, device causes (telemetry; production mode C): 813 configurations in 23 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 5) / k=3 / similarity | 0.2567 / 0.2314 | 0.2440 | 0.4197 | 0.6395 | 0.2182 | 0.3918 | 0.6784 |
| Learned similarity (random-forest proximity) + prior blend | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Random-forest proximity (min leaf 5) / k=3 / similarity / prior λ=0.2 | 0.2621 / 0.2230 | 0.2426 | 0.4323 | 0.8109 | 0.2215 | 0.4123 | 0.8246 |
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.2383 / 0.2321 | 0.2352 | 0.4058 | 0.8170 | 0.2643 | 0.4269 | 0.8099 |
| Telemetry classifier: Extra Trees + prior blend | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} / prior λ=0.2 | 0.2399 / 0.2213 | 0.2306 | 0.4429 | 0.8363 | 0.2323 | 0.4064 | 0.8275 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (20 comps) / k=3 / similarity | 0.2312 / 0.2288 | 0.2300 | 0.4011 | 0.6319 | 0.2202 | 0.3860 | 0.6813 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 5, 'class_weight': 'balanced'} | 0.2108 / 0.2489 | 0.2299 | 0.3630 | 0.8005 | 0.2598 | 0.3860 | 0.8187 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) + prior blend | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | PCA-whitened Euclidean (10 comps) / k=1 / uniform / prior λ=0.2 | 0.2133 / 0.2405 | 0.2269 | 0.3865 | 0.8226 | 0.2318 | 0.3480 | 0.8099 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Manhattan (z-scored) / k=1 / uniform | 0.2005 / 0.2393 | 0.2199 | 0.3537 | 0.4080 | 0.1950 | 0.2865 | 0.3626 |
| Distance on standardised telemetry + prior blend | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Manhattan (z-scored) / k=1 / uniform / prior λ=0.2 | 0.2005 / 0.2393 | 0.2199 | 0.3537 | 0.8344 | 0.1950 | 0.2865 | 0.7924 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (10 dims) / k=1 / uniform | 0.1978 / 0.2352 | 0.2165 | 0.3250 | 0.4024 | 0.1908 | 0.2749 | 0.3450 |
| Learned metric (NCA) + prior blend | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 72 | NCA learned metric (10 dims) / k=1 / uniform / prior λ=0.2 | 0.1978 / 0.2352 | 0.2165 | 0.3250 | 0.8226 | 0.1908 | 0.2749 | 0.8158 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=3 / similarity | 0.1923 / 0.2262 | 0.2092 | 0.3988 | 0.6628 | 0.2468 | 0.3918 | 0.6345 |
| Supervised feature weighting + prior blend | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 36 | Importance-weighted Euclidean / k=1 / uniform / prior λ=0.2 | 0.1849 / 0.2291 | 0.2070 | 0.3391 | 0.8286 | 0.2195 | 0.2895 | 0.8012 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.1, 'max_depth': 3} | 0.2246 / 0.1829 | 0.2038 | 0.4343 | 0.8241 | 0.1847 | 0.3860 | 0.8041 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=3 / uniform | 0.1887 / 0.2163 | 0.2025 | 0.3661 | 0.6142 | 0.1649 | 0.2515 | 0.5965 |
| Telemetry classifier: Logistic Regression + prior blend | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 18 | Logistic Regression {'C': 1, 'class_weight': 'balanced'} / prior λ=0.2 | 0.2139 / 0.1898 | 0.2019 | 0.2983 | 0.7799 | 0.2221 | 0.3246 | 0.7895 |
| Symptom overlap (Jaccard) + prior blend | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform']; `prior_blend` = [0.2, 0.4, 0.6] | 108 | Jaccard on symptoms (p80) / k=1 / uniform / prior λ=0.2 | 0.2068 / 0.1900 | 0.1984 | 0.3302 | 0.8226 | 0.2031 | 0.2661 | 0.8275 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.1975 / 0.1991 | 0.1983 | 0.2767 | 0.7527 | 0.2378 | 0.3275 | 0.7836 |
| Telemetry classifier: Random Forest + prior blend | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 24 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} / prior λ=0.2 | 0.1930 / 0.1827 | 0.1879 | 0.4330 | 0.8422 | 0.2166 | 0.4415 | 0.8304 |
| Telemetry classifier: Hist Gradient Boosting + prior blend | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}]; `prior_blend` = [0.2, 0.4, 0.6] | 12 | Hist Gradient Boosting {'learning_rate': 0.1, 'max_depth': None} / prior λ=0.4 | 0.1804 / 0.1869 | 0.1836 | 0.4537 | 0.8324 | 0.1913 | 0.4181 | 0.8012 |
| Telemetry classifier: Gaussian NB + prior blend | `family` = ['Gaussian NB']; `params` = [{}]; `prior_blend` = [0.2, 0.4, 0.6] | 3 | Gaussian NB / prior λ=0.6 | 0.1454 / 0.1338 | 0.1396 | 0.1687 | 0.7897 | 0.1151 | 0.1111 | 0.7368 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.1369 / 0.1327 | 0.1348 | 0.1618 | 0.5617 | 0.1150 | 0.1111 | 0.5702 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.1088 / 0.0998 | 0.1043 | 0.4559 | 0.8150 | 0.0806 | 0.3187 | 0.8012 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Random-forest proximity (min leaf 5) / k=3 / similarity | 0.2567 / 0.2314 | 0.2440 | 0.4197 | 0.6395 | 0.2182 |
| Random-forest proximity (min leaf 5) / k=3 / similarity / prior λ=0.2 | 0.2621 / 0.2230 | 0.2426 | 0.4323 | 0.8109 | 0.2215 |
| Random-forest proximity (min leaf 5) / k=10 / similarity / prior λ=0.2 | 0.2532 / 0.2248 | 0.2390 | 0.4565 | 0.8227 | 0.2232 |
| Random-forest proximity (min leaf 5) / k=3 / uniform | 0.2234 / 0.2529 | 0.2382 | 0.4148 | 0.6395 | 0.2360 |
| Random-forest proximity (min leaf 5) / k=10 / similarity | 0.2461 / 0.2270 | 0.2366 | 0.4448 | 0.7744 | 0.2539 |
| Random-forest proximity (min leaf 20) / k=3 / similarity | 0.2266 / 0.2446 | 0.2356 | 0.4281 | 0.6756 | 0.2245 |
| Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.2383 / 0.2321 | 0.2352 | 0.4058 | 0.8170 | 0.2643 |
| Random-forest proximity (min leaf 5) / k=3 / similarity / prior λ=0.4 | 0.2670 / 0.1997 | 0.2333 | 0.4460 | 0.8109 | 0.2192 |
| Random-forest proximity (min leaf 5) / k=20 / similarity | 0.2530 / 0.2128 | 0.2329 | 0.4653 | 0.8239 | 0.2432 |
| Random-forest proximity (min leaf 1) / k=1 / uniform | 0.2359 / 0.2289 | 0.2324 | 0.3764 | 0.4374 | 0.2037 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Random-forest proximity (min leaf 5) / k=3 / similarity | 0.2440 | 0.4197 | 0.6395 | 0.2182 | 0.3918 | 0.6784 |
| chosen | Random-forest proximity (min leaf 5) / k=10 / similarity / prior λ=0.2 | 0.2390 | 0.4565 | 0.8227 | 0.2232 | 0.4211 | 0.8187 |
| acc3 | Random-forest proximity (min leaf 20) / k=40 / uniform / prior λ=0.6 | 0.1301 | 0.4696 | 0.8569 | 0.1501 | 0.3889 | 0.8158 |
| acc1 | Random-forest proximity (min leaf 1) / k=40 / uniform / prior λ=0.4 | 0.1860 | 0.4956 | 0.8461 | 0.2069 | 0.4532 | 0.8099 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Random-forest proximity (min leaf 5) | k=10 | similarity | prior λ=0.2**.

#### Mode B: new ticket (text + telemetry): 307 configurations in 19 families

| family | grid | configs | best | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| Text classifier: Text Logistic Regression | `family` = ['Text Logistic Regression']; `params` = [{'C': 0.3, 'class_weight': 'balanced'}, {'C': 0.3, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}, {'C': 3, 'class_weight': 'balanced'}, {'C': 3, 'class_weight': None}] | 8 | Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.4200 / 0.3342 | 0.3771 | 0.6208 | 0.8694 | 0.4697 | 0.6475 | 0.8902 |
| Text similarity (TF-IDF cosine) | `spec` = [{'sim': 'text'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | TF-IDF cosine on ticket text / k=5 / similarity | 0.3975 / 0.3215 | 0.3595 | 0.6017 | 0.8199 | 0.4172 | 0.6308 | 0.8259 |
| Hybrid text + telemetry similarity | `alpha` = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]; `tel_spec` = [{'sim': 'cosine'}, {'sim': 'importance'}, {'sim': 'rf', 'leaf': 5}]; `k` = [10, 20]; `weighting` = ['similarity'] | 66 | Hybrid α_text=1.0 + Random-forest proximity (min leaf 5) / k=10 | 0.3591 / 0.3188 | 0.3389 | 0.6057 | 0.8453 | 0.4010 | 0.6142 | 0.8514 |
| Text classifier: Text Complement NB | `family` = ['Text Complement NB']; `params` = [{'alpha': 0.1}, {'alpha': 0.3}, {'alpha': 1.0}] | 3 | Text Complement NB {'alpha': 0.1} | 0.3772 / 0.2926 | 0.3349 | 0.6185 | 0.8424 | 0.4040 | 0.6508 | 0.8592 |
| Late fusion (probability average) | `w` = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]; `text` = [{'family': 'Text Logistic Regression', 'params': {'C': 3, 'class_weight': None}}]; `tel` = [{'family': 'Random Forest', 'params': {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}}] | 9 | Late fusion w_text=0.9 | 0.3703 / 0.2917 | 0.3310 | 0.6325 | 0.8729 | 0.4168 | 0.6486 | 0.8925 |
| Early fusion (joint features) | `dims` = [50, 100]; `model` = ['HistGB', 'LogReg'] | 4 | Early fusion: text SVD 50 + telemetry -> HistGB | 0.3428 / 0.2869 | 0.3148 | 0.5924 | 0.8510 | 0.3919 | 0.6253 | 0.8614 |
| Stacking | `text` = [{'family': 'Text Logistic Regression', 'params': {'C': 3, 'class_weight': None}}]; `tel` = [{'family': 'Random Forest', 'params': {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}}] | 1 | Stacking (logistic over text + telemetry probabilities) | 0.3441 / 0.2271 | 0.2856 | 0.6262 | 0.8668 | 0.4008 | 0.6519 | 0.8736 |
| Learned similarity (random-forest proximity) | `spec` = [{'sim': 'rf', 'leaf': 1}, {'sim': 'rf', 'leaf': 20}, {'sim': 'rf', 'leaf': 5}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Random-forest proximity (min leaf 1) / k=3 / similarity | 0.1723 / 0.1887 | 0.1805 | 0.4130 | 0.6177 | 0.1798 | 0.4213 | 0.5831 |
| Telemetry classifier: Random Forest | `family` = ['Random Forest']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 1, 'class_weight': None, 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': 10}, {'min_samples_leaf': 5, 'class_weight': None, 'max_depth': None}] | 8 | Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None} | 0.1611 / 0.1868 | 0.1739 | 0.4157 | 0.7711 | 0.2061 | 0.4457 | 0.7639 |
| Telemetry classifier: Extra Trees | `family` = ['Extra Trees']; `params` = [{'min_samples_leaf': 1, 'class_weight': 'balanced'}, {'min_samples_leaf': 1, 'class_weight': None}, {'min_samples_leaf': 5, 'class_weight': 'balanced'}, {'min_samples_leaf': 5, 'class_weight': None}] | 4 | Extra Trees {'min_samples_leaf': 1, 'class_weight': 'balanced'} | 0.1703 / 0.1761 | 0.1732 | 0.4618 | 0.7725 | 0.1533 | 0.4479 | 0.7761 |
| Learned metric (NCA) | `spec` = [{'sim': 'nca', 'n': 10}, {'sim': 'nca', 'n': 30}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 24 | NCA learned metric (10 dims) / k=3 / similarity | 0.1556 / 0.1751 | 0.1654 | 0.3367 | 0.6150 | 0.1747 | 0.3814 | 0.5909 |
| Decorrelated distance (PCA-whitened ≈ Mahalanobis) | `spec` = [{'sim': 'pca', 'n': 10}, {'sim': 'pca', 'n': 20}, {'sim': 'pca', 'n': 40}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | PCA-whitened Euclidean (20 comps) / k=5 / similarity | 0.1561 / 0.1664 | 0.1612 | 0.3786 | 0.6550 | 0.1311 | 0.3902 | 0.6364 |
| Distance on standardised telemetry | `spec` = [{'sim': 'cosine'}, {'sim': 'euclidean'}, {'sim': 'manhattan'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Cosine (z-scored) / k=3 / uniform | 0.1645 / 0.1532 | 0.1588 | 0.3841 | 0.6319 | 0.1155 | 0.3769 | 0.6220 |
| Supervised feature weighting | `spec` = [{'sim': 'importance'}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 12 | Importance-weighted Euclidean / k=3 / uniform | 0.1178 / 0.1704 | 0.1441 | 0.3883 | 0.6148 | 0.1747 | 0.4135 | 0.6009 |
| Telemetry classifier: Hist Gradient Boosting | `family` = ['Hist Gradient Boosting']; `params` = [{'learning_rate': 0.05, 'max_depth': 3}, {'learning_rate': 0.05, 'max_depth': None}, {'learning_rate': 0.1, 'max_depth': 3}, {'learning_rate': 0.1, 'max_depth': None}] | 4 | Hist Gradient Boosting {'learning_rate': 0.05, 'max_depth': 3} | 0.1426 / 0.1450 | 0.1438 | 0.4469 | 0.7697 | 0.1279 | 0.4446 | 0.7572 |
| Symptom overlap (Jaccard) | `spec` = [{'sim': 'jaccard', 'pct': 80}, {'sim': 'jaccard', 'pct': 90}, {'sim': 'jaccard', 'pct': 95}]; `k` = [1, 3, 5, 10, 20, 40]; `weighting` = ['similarity', 'uniform'] | 36 | Jaccard on symptoms (p80) / k=3 / uniform | 0.1170 / 0.1472 | 0.1321 | 0.3748 | 0.6180 | 0.1115 | 0.3559 | 0.6053 |
| Telemetry classifier: Logistic Regression | `family` = ['Logistic Regression']; `params` = [{'C': 0.1, 'class_weight': 'balanced'}, {'C': 0.1, 'class_weight': None}, {'C': 1, 'class_weight': 'balanced'}, {'C': 1, 'class_weight': None}, {'C': 10, 'class_weight': 'balanced'}, {'C': 10, 'class_weight': None}] | 6 | Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.1097 / 0.1520 | 0.1308 | 0.2133 | 0.6185 | 0.1390 | 0.2384 | 0.6308 |
| Telemetry classifier: Gaussian NB | `family` = ['Gaussian NB']; `params` = [{}] | 1 | Gaussian NB | 0.0917 / 0.0677 | 0.0797 | 0.1044 | 0.3491 | 0.1189 | 0.1519 | 0.3969 |
| Telemetry classifier: Baseline (class prior) | `family` = ['Baseline (class prior)']; `params` = [{}] | 1 | Baseline (class prior) | 0.0498 / 0.0518 | 0.0508 | 0.3875 | 0.7568 | 0.0532 | 0.4135 | 0.6962 |

Top 10 by mean macro-F1 (before the floor):

| configuration | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|
| Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.4200 / 0.3342 | 0.3771 | 0.6208 | 0.8694 | 0.4697 |
| Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.4181 / 0.3307 | 0.3744 | 0.6301 | 0.8714 | 0.4625 |
| Text Logistic Regression {'C': 1, 'class_weight': 'balanced'} | 0.4066 / 0.3155 | 0.3611 | 0.5948 | 0.8538 | 0.4482 |
| TF-IDF cosine on ticket text / k=5 / similarity | 0.3975 / 0.3215 | 0.3595 | 0.6017 | 0.8199 | 0.4172 |
| Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3734 / 0.3229 | 0.3482 | 0.6341 | 0.8774 | 0.4422 |
| TF-IDF cosine on ticket text / k=3 / similarity | 0.3752 / 0.3162 | 0.3457 | 0.5927 | 0.7899 | 0.4127 |
| TF-IDF cosine on ticket text / k=5 / uniform | 0.3675 / 0.3191 | 0.3433 | 0.5972 | 0.8179 | 0.4373 |
| TF-IDF cosine on ticket text / k=1 / uniform | 0.3651 / 0.3202 | 0.3426 | 0.5799 | 0.6681 | 0.4044 |
| TF-IDF cosine on ticket text / k=1 / similarity | 0.3651 / 0.3202 | 0.3426 | 0.5799 | 0.6681 | 0.4044 |
| TF-IDF cosine on ticket text / k=10 / similarity | 0.3591 / 0.3188 | 0.3389 | 0.6057 | 0.8453 | 0.4010 |

Choice under each rule (the chosen rule is 'chosen'):

| rule | configuration | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 | W37 acc@1 | W37 acc@3 |
|---|---|---|---|---|---|---|---|
| previous | Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.3771 | 0.6208 | 0.8694 | 0.4697 | 0.6475 | 0.8902 |
| chosen | Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.3771 | 0.6208 | 0.8694 | 0.4697 | 0.6475 | 0.8902 |
| acc3 | Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3482 | 0.6341 | 0.8774 | 0.4422 | 0.6563 | 0.8902 |
| acc1 | Text Logistic Regression {'C': 3, 'class_weight': None} | 0.3333 | 0.6347 | 0.8714 | 0.4395 | 0.6530 | 0.8925 |

Floor met: top-1 and top-3 >= baseline. Chosen: **Text Logistic Regression {'C': 3, 'class_weight': 'balanced'}**.

#### Extra Orion tables (mode Cd, identical incident rows)
756 cases with every table (1,120 in scope).

| feature set | best method | fold macro-F1 | mean macro-F1 | acc@1 | acc@3 | W37 macro-F1 |
|---|---|---|---|---|---|---|
| Base (15 metrics, current) | Random Forest / prior λ=0.4 | 0.1904 / 0.1740 | 0.1822 | 0.5540 | 0.8720 | 0.1856 |
| Base + all extra tables | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.2 | 0.1995 / 0.2029 | 0.2012 | 0.5334 | 0.8621 | 0.2232 |
| Extra tables only | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.4 | 0.1747 / 0.1334 | 0.1541 | 0.5220 | 0.8677 | 0.1509 |
| Base + Performance categories | Hist Gradient Boosting / prior λ=0.4 | 0.1994 / 0.1973 | 0.1983 | 0.5211 | 0.8597 | 0.1772 |
| Base + System event log | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.2 | 0.2328 / 0.1939 | 0.2133 | 0.5453 | 0.8623 | 0.2125 |
| Base + Disk hygiene / SMART | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.2 | 0.2130 / 0.2008 | 0.2069 | 0.5293 | 0.8647 | 0.2400 |
| Base + Battery | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.4 | 0.1899 / 0.1909 | 0.1904 | 0.5446 | 0.8703 | 0.1877 |
| Base + Driver errors | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.2 | 0.1903 / 0.1950 | 0.1927 | 0.5140 | 0.8713 | 0.2281 |
| Base + Application performance | Hist Gradient Boosting / prior λ=0.2 | 0.2175 / 0.2096 | 0.2135 | 0.5145 | 0.8609 | 0.2415 |
| Base + Top processes | Random Forest / prior λ=0.2 | 0.2062 / 0.1878 | 0.1970 | 0.5155 | 0.8618 | 0.2222 |
| Base + Wi-Fi | Random-forest proximity (min leaf 5) / k=20 / similarity / prior λ=0.2 | 0.1959 / 0.2042 | 0.2000 | 0.5310 | 0.8596 | 0.2438 |

Baseline (class prior): mean macro-F1 0.1130. Winner: Base + Application performance | Hist Gradient Boosting | prior λ=0.2; wins every fold: True; gain 0.0313; adopted: ['Application performance'].

- **Production decision (as saved):** {"mode_c": {"kind": "tel_classifier", "family": "Hist Gradient Boosting", "params": {"learning_rate": 0.05, "max_depth": 3}, "prior_blend": 0.2, "scope": "device", "extra_groups": ["Application performance"]}, "mode_b": {"kind": "text_classifier", "family": "Text Logistic Regression", "params": {"C": 3, "class_weight": "balanced"}, "ref_hybrid": {"alpha": 0.9, "tel_spec": {"sim": "cosine"}}}}
- **Reason:** highest macro-F1 among configurations that are at least as good as always listing the commonest causes (top-1 and top-3).
- **Study-11 ties:**

*macro-F1 (mode B); tie-break: top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 0.3771 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 0.3744 | -0.0027 | -0.0136 | 0.0065 | 0.5800 | tied |
| Text Logistic Regression {'C': 1, 'class_weight': 'balanced'} | 0.3611 | -0.0160 | -0.0334 | 0.0056 | 0.1180 | tied |
| TF-IDF cosine on ticket text / k=5 / similarity | 0.3595 | -0.0176 | -0.0426 | 0.0132 | 0.2260 | tied |
| Text Logistic Regression {'C': 10, 'class_weight': None} | 0.3482 | -0.0290 | -0.0583 | -0.0063 | 0.0160 | worse |

*macro-F1 (mode Cd); tie-break: top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| Random-forest proximity (min leaf 5) / k=10 / similarity / prior λ=0.2 | 0.2390 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| Random-forest proximity (min leaf 5) / k=20 / similarity | 0.2329 | -0.0061 | -0.0345 | 0.0247 | 0.6540 | tied |
| Random-forest proximity (min leaf 5) / k=20 / uniform | 0.2238 | -0.0152 | -0.0433 | 0.0192 | 0.3280 | tied |
| Random-forest proximity (min leaf 20) / k=5 / similarity / prior λ=0.4 | 0.2169 | -0.0221 | -0.0571 | 0.0078 | 0.1500 | tied |
| Random-forest proximity (min leaf 1) / k=10 / similarity / prior λ=0.4 | 0.2162 | -0.0228 | -0.0460 | -0.0003 | 0.0480 | worse |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| mode B chosen | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | changed |
| mode Cd chosen | Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | Random-forest proximity (min leaf 5) / k=10 / similarity / prior λ=0.2 | changed |
| extra tables adopted | ['System event log'] | ['Application performance'] | changed |
Note (THESIS_GAPS_v4 E1): the deployed mode C does not use `extra_groups`; the study-7 winner is a research result until that is implemented and evaluated.

## 4. Knowledge-graph settings (study 4)
### 10 Oct run
- **Question:** Which KG settings give the most accurate 'likely issue' and 'usual fix' for a flagged device?
- **Protocol (as saved):** SELECTION: blocked folds over 2026-W35, 2026-W36 (mine patterns on one week, judge on the other). REPORT ONLY: mine on all development weeks, evaluate once on the 334 device-health tickets of untouched week 2026-W37. 'Useful accuracy' = correct answers / all tickets (abstaining counts as wrong), so a method cannot win by staying silent.
- **Rows:** 334 W37 device-health tickets. Selection-week counts: NOT FOUND.
- **Candidates:** `cases`: `symptom_pct` = [80, 90, 95]; `min_support` = [30]; `k` = [5, 15, 30] (9 settings); `pattern`: `symptom_pct` = [80, 90, 95]; `min_support` = [15, 30, 60]; `scoring` = ['lift', 'lift_log_support', 'wilson'] (27 settings) = **36 settings**.
- **Folds and metric:** patterns mined on the selection weeks, scored on held-out selection data; 'combined' = mean of likely-issue and usual-fix accuracy; W37 reported only.
- **Selection rule:** highest selection 'combined', then highest KG-only AUC.

Best per method and top 10 overall:

| method | symptom pct | min support | scoring | k | sel. issue | sel. fix | sel. combined | sel. KG AUC | W37 issue | W37 fix | W37 combined |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cases | 80 | 30 | - | 30 | 0.5392 | 0.3284 | 0.4338 | 0.5461 | 0.5120 | 0.3868 | 0.4494 |
| pattern | 80 | 30 | lift_log_support | NOT FOUND | 0.5071 | 0.2624 | 0.3848 | 0.5461 | 0.4701 | 0.3962 | 0.4331 |
| cases | 80 | 30 | - | 30 | 0.5392 | 0.3284 | 0.4338 | 0.5461 | 0.5120 | 0.3868 | 0.4494 |
| cases | 80 | 30 | - | 15 | 0.5114 | 0.3037 | 0.4075 | 0.5461 | 0.5180 | 0.4151 | 0.4665 |
| pattern | 80 | 30 | lift_log_support | NOT FOUND | 0.5071 | 0.2624 | 0.3848 | 0.5461 | 0.4701 | 0.3962 | 0.4331 |
| pattern | 80 | 60 | lift_log_support | NOT FOUND | 0.5071 | 0.2624 | 0.3848 | 0.5461 | 0.4701 | 0.3962 | 0.4331 |
| pattern | 80 | 15 | lift_log_support | NOT FOUND | 0.5071 | 0.2624 | 0.3848 | 0.5459 | 0.4701 | 0.3962 | 0.4331 |
| pattern | 80 | 30 | wilson | NOT FOUND | 0.5071 | 0.2569 | 0.3820 | 0.5478 | 0.4701 | 0.3113 | 0.3907 |
| pattern | 80 | 15 | wilson | NOT FOUND | 0.5071 | 0.2569 | 0.3820 | 0.5476 | 0.4701 | 0.3113 | 0.3907 |
| pattern | 80 | 60 | wilson | NOT FOUND | 0.5071 | 0.2569 | 0.3820 | 0.5471 | 0.4701 | 0.3113 | 0.3907 |
| pattern | 80 | 30 | lift | NOT FOUND | 0.5032 | 0.2542 | 0.3787 | 0.5509 | 0.4641 | 0.1321 | 0.2981 |
| pattern | 80 | 15 | lift | NOT FOUND | 0.5032 | 0.2542 | 0.3787 | 0.5500 | 0.4641 | 0.1321 | 0.2981 |

- **Baselines:** selection {'issue_useful': 0.568746470920384, 'fix_useful': 0.41959706959706955}; W37 {'issue_useful': 0.5479041916167665, 'fix_useful': 0.19811320754716982, 'majority_issue': 'Hardware Fault', 'majority_fix': 'Hardware replaced / repaired', 'n_hw': 334}.
- **Winner:** {'method': 'cases', 'symptom_pct': 80, 'min_support': 30, 'scoring': 'lift_log_support', 'k': 30} (the saved decision keeps the `scoring` default even for `cases`).
- **Reason:** highest combined accuracy on the selection data. On W37 the issue part is below the always-'Hardware Fault' baseline (THESIS_GAPS_v4 E3).
- **Study-11 ties:**

*combined useful accuracy (likely issue + usual fix); tie-break: highest combined accuracy, then KG-only AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| cases p80 k=30 | 0.4338 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| cases p80 k=15 | 0.4075 | -0.0263 | -0.0477 | -0.0031 | 0.0340 | worse |
| pattern p80 support 30 lift_log_support | 0.3848 | -0.0491 | -0.0817 | -0.0208 | 0.0000 | worse |
| pattern p80 support 60 lift_log_support | 0.3848 | -0.0491 | -0.0817 | -0.0208 | 0.0000 | worse |
| pattern p80 support 15 lift_log_support | 0.3848 | -0.0491 | -0.0817 | -0.0208 | 0.0000 | worse |

### v4 run
- **Question:** Which KG settings give the most accurate 'likely issue' and 'usual fix' for a flagged device?
- **Protocol (as saved):** SELECTION: blocked folds over 2026-W35, 2026-W36 (mine patterns on one week, judge on the other). REPORT ONLY: mine on all development weeks, evaluate once on the 131 device-health tickets of untouched week 2026-W37. 'Useful accuracy' = correct answers / all tickets (abstaining counts as wrong), so a method cannot win by staying silent.
- **Rows:** 131 W37 device-health tickets. Selection-week counts: NOT FOUND.
- **Candidates:** `cases`: `symptom_pct` = [80, 90, 95]; `min_support` = [30]; `k` = [5, 15, 30] (9 settings); `pattern`: `symptom_pct` = [80, 90, 95]; `min_support` = [15, 30, 60]; `scoring` = ['lift', 'lift_log_support', 'wilson'] (27 settings) = **36 settings**.
- **Folds and metric:** patterns mined on the selection weeks, scored on held-out selection data; 'combined' = mean of likely-issue and usual-fix accuracy; W37 reported only.
- **Selection rule:** highest selection 'combined', then highest KG-only AUC.

Best per method and top 10 overall:

| method | symptom pct | min support | scoring | k | sel. issue | sel. fix | sel. combined | sel. KG AUC | W37 issue | W37 fix | W37 combined |
|---|---|---|---|---|---|---|---|---|---|---|---|
| cases | 80 | 30 | - | 30 | 0.5819 | 0.3784 | 0.4801 | 0.6683 | 0.5496 | 0.3333 | 0.4415 |
| pattern | 80 | 15 | lift_log_support | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6697 | 0.5267 | 0.2727 | 0.3997 |
| cases | 80 | 30 | - | 30 | 0.5819 | 0.3784 | 0.4801 | 0.6683 | 0.5496 | 0.3333 | 0.4415 |
| cases | 90 | 30 | - | 30 | 0.5333 | 0.3708 | 0.4520 | 0.6509 | 0.5191 | 0.3333 | 0.4262 |
| cases | 80 | 30 | - | 15 | 0.5765 | 0.2898 | 0.4332 | 0.6683 | 0.5496 | 0.3333 | 0.4415 |
| cases | 90 | 30 | - | 15 | 0.5216 | 0.3126 | 0.4171 | 0.6509 | 0.5344 | 0.3333 | 0.4338 |
| cases | 80 | 30 | - | 5 | 0.5178 | 0.2894 | 0.4036 | 0.6683 | 0.5420 | 0.3030 | 0.4225 |
| pattern | 80 | 15 | lift_log_support | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6697 | 0.5267 | 0.2727 | 0.3997 |
| pattern | 80 | 60 | lift_log_support | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6693 | 0.5267 | 0.2727 | 0.3997 |
| pattern | 80 | 60 | wilson | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6684 | 0.5267 | 0.3333 | 0.4300 |
| pattern | 80 | 30 | lift_log_support | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6683 | 0.5267 | 0.2727 | 0.3997 |
| pattern | 80 | 15 | wilson | NOT FOUND | 0.5634 | 0.2361 | 0.3998 | 0.6675 | 0.5267 | 0.3333 | 0.4300 |

- **Baselines:** selection {'issue_useful': 0.5896474118529632, 'fix_useful': 0.49060822898032197}; W37 {'issue_useful': 0.5725190839694656, 'fix_useful': 0.3333333333333333, 'majority_issue': 'Hardware Fault', 'majority_fix': 'Hardware replaced / repaired', 'n_hw': 131}.
- **Winner:** {'method': 'cases', 'symptom_pct': 80, 'min_support': 30, 'scoring': 'lift_log_support', 'k': 30} (the saved decision keeps the `scoring` default even for `cases`).
- **Reason:** highest combined accuracy on the selection data. On W37 the issue part is below the always-'Hardware Fault' baseline (THESIS_GAPS_v4 E3).
- **Study-11 ties:**

*combined useful accuracy (likely issue + usual fix); tie-break: highest combined accuracy, then KG-only AUC*

| option | value | diff vs winner | 95% CI low | 95% CI high | p | flag |
|---|---|---|---|---|---|---|
| cases p80 k=30 | 0.4801 | 0.0000 | 0.0000 | 0.0000 | 1.0000 | WINNER |
| cases p90 k=30 | 0.4520 | -0.0281 | -0.0797 | 0.0199 | 0.2460 | tied |
| cases p80 k=15 | 0.4332 | -0.0470 | -0.0891 | -0.0100 | 0.0080 | worse |
| cases p90 k=15 | 0.4171 | -0.0630 | -0.1028 | -0.0209 | 0.0040 | worse |
| cases p80 k=5 | 0.4036 | -0.0766 | -0.1326 | -0.0196 | 0.0120 | worse |

### 10 Oct vs v4
| item | 10 Oct | v4 |  |
|---|---|---|---|
| decision | {'method': 'cases', 'symptom_pct': 80, 'min_support': 30, 'scoring': 'lift_log_support', 'k': 30} | {'method': 'cases', 'symptom_pct': 80, 'min_support': 30, 'scoring': 'lift_log_support', 'k': 30} | same |

## 6. Final check on the locked week (study 6)
### 10 Oct run
- **Question:** Does the tuned configuration beat the previous product configuration on data nobody looked at?
- **Protocol (as saved):** Both configurations trained on the development weeks, scored once on 2026-W37. Previous: raw score, cut-offs from week-blocked OOF. Tuned: calibration + cut-off rule from study 8, learned from 5-fold OOF on the development weeks, applied unchanged.

```
Configuration          AUC      AP   P@10   P@25   P@50   P@100   Brier     ECE
  Previous            0.6783  0.2361    50%    64%    64%     52%  0.0733  0.0785
  Tuned               0.7084  0.2577    80%    72%    60%     56%  0.0667  0.0066
```

Tiers on W37 (as saved):

```
Config          Tier  Target  Cut-off  Dev prec  Test prec  Flagged
  Previous    Critical     80%        -         -          -        0
  Previous        High     60%        -         -          -        0
  Previous    Elevated     40%    0.560       41%        61%       31
  Tuned       Critical     80%        -         -          -        0
  Tuned           High     60%        -         -          -        0
  Tuned       Elevated     40%    0.271       39%        55%       98
  'Test prec' is the honest number: the precision those cut-offs actually achieved on unseen data.
```

- **Selection rule:** none (study 6 reports only; nothing is chosen on W37).

### v4 run
- **Question:** Does the tuned configuration beat the previous product configuration on data nobody looked at?
- **Protocol (as saved):** Both configurations trained on the development weeks, scored once on 2026-W37. Previous: raw score, cut-offs from week-blocked OOF. Tuned: calibration + cut-off rule from study 8, learned from 5-fold OOF on the development weeks, applied unchanged.

```
Configuration          AUC      AP   P@10   P@25   P@50   P@100   Brier     ECE
  Previous            0.6845  0.0641    10%    16%    14%      9%  0.0326  0.0461
  Tuned               0.6838  0.0674    20%    16%    10%     10%  0.0276  0.0031
```

Tiers on W37 (as saved):

```
Config          Tier  Target  Cut-off  Dev prec  Test prec  Flagged
  Previous    Critical     80%        -         -          -        0
  Previous        High     60%        -         -          -        0
  Previous    Elevated     40%        -         -          -        0
  Tuned       Critical     80%        -         -          -        0
  Tuned           High     60%        -         -          -        0
  Tuned       Elevated     40%        -         -          -        0
  'Test prec' is the honest number: the precision those cut-offs actually achieved on unseen data.
```

- **Selection rule:** none (study 6 reports only; nothing is chosen on W37).


## 11. Significance and ties (study 11)
Each selection study's top options re-scored on the selection data with 95% bootstrap CIs (paired) and p-values; 'tied' = CI of the difference to the winner includes 0. Tables are under each task above.
### 10 Oct run
- **Protocol (as saved):** Top 5 options per study re-scored on the study's own selection data. Two-fold studies: paired bootstrap (1000 resamples, rows resampled within each fold). Fusion: corrected resampled t-test over 25 folds. Tied = 95% CI of the difference contains 0.
- Bootstrap resamples: 1000; options per study: 5.

| study | metric | tie rule | winner | options tied with it |
|---|---|---|---|---|
| 1_windows | ROC-AUC (on the devices every window keeps) | highest mean CV ROC-AUC | 21d lookback, >=14d data | 4 |
| 2_predictor | ROC-AUC | highest mean CV ROC-AUC | Extra Trees: class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | 4 |
| 3_text | ROC-AUC on unseen ticket templates | highest mean CV ROC-AUC | Logistic Regression: C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 3 |
| 4_kg | combined useful accuracy (likely issue + usual fix) | highest combined accuracy, then KG-only AUC | cases p80 k=30 | 0 |
| 5_fusion | ROC-AUC over 25 device-grouped folds (corrected resampled t-test) | one-standard-error rule: simplest method within one SE of the best | Text only (Signal A) | 4 |
| 7_root_cause | macro-F1 (mode B) | top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1 | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 3 |
| 7_root_cause | macro-F1 (mode Cd) | top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1 | Random-forest proximity (min leaf 1) / k=3 / similarity / prior λ=0.4 | 0 |
| 8_calibration | Brier score (lower is better) | lowest Brier; within 1% counts as tied and the simplest method wins | Platt (sigmoid on score) | 3 |
| 9_onset | ROC-AUC | adoption rule: +0.02 mean AUC and better on both weeks | Base telemetry (135) | 1 |
| 10_profile | ROC-AUC | adoption rule: +0.02 mean AUC and better on both weeks | Telemetry + profile (139) | 0 |

### v4 run
- **Protocol (as saved):** Top 5 options per study re-scored on the study's own selection data. Two-fold studies: paired bootstrap (1000 resamples, rows resampled within each fold). Fusion: corrected resampled t-test over 25 folds. Tied = 95% CI of the difference contains 0.
- Bootstrap resamples: 1000; options per study: 5.

| study | metric | tie rule | winner | options tied with it |
|---|---|---|---|---|
| 1_windows | ROC-AUC (on the devices every window keeps) | highest mean CV ROC-AUC | 30d lookback, >=3d data | 3 |
| 2_predictor | ROC-AUC | highest mean CV ROC-AUC | Random Forest: class_weight=balanced, max_depth=10, max_features=sqrt, min_samples_leaf=5, n_estimators=400 | 4 |
| 3_text | ROC-AUC on unseen ticket templates | highest mean CV ROC-AUC | Logistic Regression: C=3, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=True | 3 |
| 4_kg | combined useful accuracy (likely issue + usual fix) | highest combined accuracy, then KG-only AUC | cases p80 k=30 | 1 |
| 5_fusion | ROC-AUC over 25 device-grouped folds (corrected resampled t-test) | one-standard-error rule: simplest method within one SE of the best | Text only (Signal A) | 4 |
| 7_root_cause | macro-F1 (mode B) | top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1 | Text Logistic Regression {'C': 3, 'class_weight': 'balanced'} | 3 |
| 7_root_cause | macro-F1 (mode Cd) | top-3 floor (top-1 and top-3 >= baseline), then highest macro-F1 | Random-forest proximity (min leaf 5) / k=10 / similarity / prior λ=0.2 | 3 |
| 8_calibration | Brier score (lower is better) | lowest Brier; within 1% counts as tied and the simplest method wins | Platt (sigmoid on score) | 0 |
| 9_onset | ROC-AUC | adoption rule: +0.02 mean AUC and better on both weeks | Base telemetry (135) | 1 |
| 10_profile | ROC-AUC | adoption rule: +0.02 mean AUC and better on both weeks | Telemetry (135) | 1 |


# Part B - Research methods
## R1. Drain3 log templates (S1)
- **Settings in code:**

| file:line | setting as written |
|---|---|
| src/orion_ew/features/logs.py:152 | `cfg.drain_sim_th, cfg.drain_depth, cfg.profiling_enabled = 0.5, 4, False` |
| src/orion_ew/features/logs.py:40 | `MASKS = [(re.compile(r"\{?[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}?"), "<GUID>"),` |
| configs/features.yaml:48 | `LEVELS: !set [Critical, Error, Warning]` |
| src/orion_ew/features/logs.py:166 | `miner = TemplateMiner(config=cfg)` |

- **Selection:** Fixed settings, no grid: Drain3 similarity 0.5, depth 4, profiling off, one miner per event type over unique masked messages. Nothing selected.

**S1 - Log templates**

**10 Oct** (`outputs/thesis/results_pre_v4/s1_log_templates.md`):

*131,696,725 Critical / Error / Warning Windows events and 55,693,177 event-detail events on 16,078 devices, 27 Jul - 09 Oct 2026. Masks: GUIDs, device paths, hex codes, numbers. Drain3 similarity 0.5, depth 4, one miner per event type, over unique messages. Stored as 37,024,977 runs (same template, device and day).*

- Raw messages: **39,469** distinct -> **1,637** after masking -> **140 templates** over 19 event types (source + event ID), plus 11 event-detail categories.
- Coverage: 5,969 devices with a ticket and 9,802 clean controls (of 9,919) have at least one event.
- Orion's event feed is curated (about 21 event types), not the full Windows event log, so the log vocabulary is small by design.

**v4** (`outputs/thesis/results/s1_log_templates.md`):

*131,696,725 Critical / Error / Warning Windows events and 55,693,177 event-detail events on 16,078 devices, 27 Jul - 09 Oct 2026. Masks: GUIDs, device paths, hex codes, numbers. Drain3 similarity 0.5, depth 4, one miner per event type, over unique messages. Stored as 37,024,977 runs (same template, device and day).*

- Raw messages: **39,469** distinct -> **1,637** after masking -> **140 templates** over 19 event types (source + event ID), plus 11 event-detail categories.
- Coverage: 5,969 devices with a ticket and 9,802 clean controls (of 9,919) have at least one event.
- Orion's event feed is curated (about 21 event types), not the full Windows event log, so the log vocabulary is small by design.

## R2. S2 log detectors (PCA, Isolation Forest, LOF, Markov, LSTM + 2 rules)
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/research.yaml:7 | `WIN: 7` |
| configs/research.yaml:8 | `SEQ_CAP: 200` |
| configs/research.yaml:9 | `CTX: 10` |
| configs/research.yaml:10 | `TOPG: 5` |
| research/rq1_log_anomaly/log_anomaly.py:43 | `LSTM_CFG = {"emb": 16, "hidden": 64, "layers": 1, "epochs": 3, "lr": 3e-3, "batch": 1024, "context": CTX,` |
| research/rq1_log_anomaly/log_anomaly.py:267 | `pca = PCA(n_components=min(10, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit])` |
| research/rq1_log_anomaly/log_anomaly.py:269 | `dd["iforest"] = -IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(z[is_fit]).score_samples(z)` |
| research/rq1_log_anomaly/log_anomaly.py:272 | `dd["lof"] = -LocalOutlierFactor(n_neighbors=35, novelty=True).fit(z[sub]).score_samples(z)` |
| configs/research.yaml:12 | `SPLITS:` |
| configs/research.yaml:15 | `THRESHOLD_DAYS:` |
| configs/research.yaml:18 | `METHOD_NAMES: {pca: PCA reconstruction error (counts), iforest: Isolation Forest (counts), lof: Local Outlier Factor` |
| configs/research.yaml:25 | `GRID:` |
| configs/research.yaml:30 | `DEFAULT: {emb: 16, hidden: 64, ctx: 10, epochs: 3}` |
| research/rq1_log_anomaly/log_lstm_grid.py:43 | `N_TRAIN, BATCH, LR, HIST_CAP, TOPG = 300_000, 1024, 3e-3, 5000, LA.TOPG` |

- **Selection:** Detectors use fixed settings (no grid); F4 thresholds are chosen by max F1 on the selection days (THRESHOLD_DAYS) and applied to the test days. The LSTM was tuned only in B3 (below).

**Label: a Critical event 1-3 days later**

**10 Oct** (`outputs/thesis/results_pre_v4/s2_log_anomaly.md`):

Test 2026-09-01 - 2026-09-10: 151,550 device-days on 15,155 devices, 12,212 positive (base rate 0.081).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.700 (0.690-0.709) | 0.162 (0.152-0.173) | 0.204 |
| Isolation Forest (counts) | 0.672 (0.662-0.683) | 0.183 (0.168-0.199) | 0.265 |
| Local Outlier Factor (counts) | 0.630 (0.621-0.641) | 0.122 (0.115-0.129) | 0.139 |
| Markov chain surprise (sequence) | 0.609 (0.600-0.619) | 0.107 (0.102-0.112) | 0.123 |
| LSTM next-event surprise (sequence) | 0.585 (0.574-0.597) | 0.104 (0.100-0.110) | 0.110 |
| LSTM share outside top-5 (sequence) | 0.611 (0.602-0.622) | 0.106 (0.101-0.112) | 0.116 |
| Baseline: event volume | 0.520 (0.509-0.531) | 0.085 (0.081-0.091) | 0.111 |
| Baseline: any Critical event in window | 0.695 (0.686-0.705) | 0.180 (0.170-0.191) | 0.307 |

**v4** (`outputs/thesis/results/s2_log_anomaly.md`):

Test 2026-09-01 - 2026-09-10: 151,550 device-days on 15,155 devices, 12,212 positive (base rate 0.081).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.700 (0.690-0.709) | 0.162 (0.152-0.173) | 0.204 |
| Isolation Forest (counts) | 0.666 (0.656-0.677) | 0.179 (0.165-0.194) | 0.263 |
| Local Outlier Factor (counts) | 0.630 (0.621-0.641) | 0.122 (0.115-0.129) | 0.139 |
| Markov chain surprise (sequence) | 0.609 (0.599-0.619) | 0.107 (0.102-0.112) | 0.123 |
| LSTM next-event surprise (sequence) | 0.584 (0.573-0.596) | 0.104 (0.099-0.109) | 0.110 |
| LSTM share outside top-5 (sequence) | 0.608 (0.598-0.618) | 0.104 (0.099-0.110) | 0.113 |
| Baseline: event volume | 0.520 (0.509-0.531) | 0.085 (0.081-0.091) | 0.111 |
| Baseline: any Critical event in window | 0.695 (0.686-0.705) | 0.180 (0.170-0.191) | 0.307 |

**Label: a device-health ticket 3-9 days later**

**10 Oct** (`outputs/thesis/results_pre_v4/s2_log_anomaly.md`):

Test 2026-08-29 - 2026-09-04: 102,317 device-days on 14,815 devices, 2,628 positive (base rate 0.026).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.532 (0.509-0.555) | 0.028 (0.025-0.032) | 0.028 |
| Isolation Forest (counts) | 0.537 (0.515-0.560) | 0.032 (0.027-0.041) | 0.033 |
| Local Outlier Factor (counts) | 0.511 (0.492-0.530) | 0.025 (0.023-0.028) | 0.019 |
| Markov chain surprise (sequence) | 0.549 (0.529-0.572) | 0.029 (0.026-0.033) | 0.027 |
| LSTM next-event surprise (sequence) | 0.540 (0.519-0.562) | 0.029 (0.026-0.032) | 0.033 |
| LSTM share outside top-5 (sequence) | 0.538 (0.519-0.557) | 0.028 (0.025-0.031) | 0.030 |
| Baseline: event volume | 0.552 (0.528-0.576) | 0.031 (0.027-0.036) | 0.020 |
| Baseline: any Critical event in window | 0.521 (0.507-0.534) | 0.027 (0.025-0.030) | 0.035 |

**v4** (`outputs/thesis/results/s2_log_anomaly.md`):

Test 2026-08-29 - 2026-09-04: 104,726 device-days on 15,023 devices, 893 positive (base rate 0.009).

| method | ROC-AUC | PR-AUC | precision top 5% |
|---|---|---|---:|
| PCA reconstruction error (counts) | 0.500 (0.461-0.539) | 0.008 (0.007-0.010) | 0.008 |
| Isolation Forest (counts) | 0.555 (0.518-0.589) | 0.010 (0.008-0.011) | 0.009 |
| Local Outlier Factor (counts) | 0.524 (0.488-0.556) | 0.009 (0.007-0.010) | 0.004 |
| Markov chain surprise (sequence) | 0.513 (0.476-0.553) | 0.008 (0.007-0.010) | 0.006 |
| LSTM next-event surprise (sequence) | 0.557 (0.522-0.596) | 0.010 (0.008-0.011) | 0.008 |
| LSTM share outside top-5 (sequence) | 0.542 (0.507-0.577) | 0.009 (0.008-0.011) | 0.009 |
| Baseline: event volume | 0.547 (0.508-0.584) | 0.012 (0.008-0.020) | 0.004 |
| Baseline: any Critical event in window | 0.517 (0.495-0.541) | 0.009 (0.008-0.010) | 0.008 |

**How the one-line rule is defined**

**10 Oct** (`outputs/thesis/results_pre_v4/s2_log_anomaly.md`):

**Rule ("Baseline: any Critical event in window"):** for device *h* and day *d*, score = 1 if *h* logged at least one event of a **Critical-level template** in the 7 days *d-6 .. d* (inclusive), else 0. A Critical-level template is any S1 template that occurs with level = Critical in the data:

- `Microsoft-Windows-DriverFrameworks-UserMode:10110:1: A problem has occurred with one or more user-mode drivers and the hosting proces`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:1: The device <*> <*> <*> <*> (location <*> is offline due to a user-mode driver cr`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:10: The device PCI Data Acquisition and Signal Processing Controller (location PCI b`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:11: El dispositivo <*> <*> <*> <*> <*> <*> <*> (en ubicación <*> está sin conexión d`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:12: The device Targus USB3 DV4K DOCK w Power (location <*> is offline due to a user-`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:13: The device Intel(R) USB <NUM> eXtensible Host Controller - <NUM> (Microsoft) (lo`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:14: 由于用户模式驱动程序崩溃，设备 Intel(R) Dynamic Tuning Technology Device Extension Component (位`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:15: El dispositivo NxpNfcClientDriver (en ubicación (unknown)) está sin conexión deb`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:16: The device Intel(R) Dynamic Tuning Processor Participant (location PCI bus <NUM>`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:17: The device <*> (location <*> is offline due to a user-mode driver crash. Windows`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:18: El dispositivo <*> <*> (en ubicación <*> está sin conexión debido a un bloqueo e`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:19: El dispositivo Microsoft Remote Display Adapter (en ubicación (unknown)) está si`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:2: The device <*> <*> <*> <*> <*> (location <*> is offline due to a user-mode drive`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:20: The device Intel(R) Imaging Signal Processor (location PCI bus <NUM>, device <NU`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:3: The device Intel(R) Innovation Platform Framework Processor Participant (locatio`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:4: El dispositivo PCI Data Acquisition and Signal Processing Controller (en ubicaci`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:5: The device <*> <*> <*> <*> <*> <*> <*> <*> <*> is offline due to a user-mode dri`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:6: The device <*> <*> <*> (location <*> is offline due to a user-mode driver crash.`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:7: The device <*> <*> (location <*> is offline due to a user-mode driver crash. Win`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:8: El dispositivo Intel(R) Dynamic Tuning Processor Participant (en ubicación PCI b`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:9: El dispositivo Intel(R) Innovation Platform Framework Processor Participant (en `
- `Microsoft-Windows-Kernel-Power:41:1: The system has rebooted without cleanly shutting down first. This error could be`
- `Microsoft-Windows-Kernel-Power:41:2: 系统已在未先正常关机的情况下重新启动。如果系统停止响应、发生崩溃或意外断电，则可能会导致此错误。`
- `Microsoft-Windows-Kernel-Power:41:3: Se reinició el sistema sin apagarlo limpiamente primero. Este error puede produc`
- `Microsoft-Windows-Kernel-Power:41:4: Le système a redémarré sans s’arrêter correctement au préalable. Cette erreur pe`

Kernel-Power 41 (unexpected shutdown) is about 98% of all Critical events, so the rule is close to "the device had an unexpected shutdown in the last 7 days". The **Critical label** is: at least one event with level = Critical on days *d+1 .. d+3*. The rule is a binary score, so its ROC-AUC is the mean of its true-positive and true-negative rates. Its value on the full test period is in the table above.

**v4** (`outputs/thesis/results/s2_log_anomaly.md`):

**Rule ("Baseline: any Critical event in window"):** for device *h* and day *d*, score = 1 if *h* logged at least one event of a **Critical-level template** in the 7 days *d-6 .. d* (inclusive), else 0. A Critical-level template is any S1 template that occurs with level = Critical in the data:

- `Microsoft-Windows-DriverFrameworks-UserMode:10110:1: A problem has occurred with one or more user-mode drivers and the hosting proces`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:1: The device <*> <*> <*> <*> (location <*> is offline due to a user-mode driver cr`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:10: The device PCI Data Acquisition and Signal Processing Controller (location PCI b`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:11: El dispositivo <*> <*> <*> <*> <*> <*> <*> (en ubicación <*> está sin conexión d`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:12: The device Targus USB3 DV4K DOCK w Power (location <*> is offline due to a user-`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:13: The device Intel(R) USB <NUM> eXtensible Host Controller - <NUM> (Microsoft) (lo`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:14: 由于用户模式驱动程序崩溃，设备 Intel(R) Dynamic Tuning Technology Device Extension Component (位`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:15: El dispositivo NxpNfcClientDriver (en ubicación (unknown)) está sin conexión deb`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:16: The device Intel(R) Dynamic Tuning Processor Participant (location PCI bus <NUM>`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:17: The device <*> (location <*> is offline due to a user-mode driver crash. Windows`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:18: El dispositivo <*> <*> (en ubicación <*> está sin conexión debido a un bloqueo e`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:19: El dispositivo Microsoft Remote Display Adapter (en ubicación (unknown)) está si`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:2: The device <*> <*> <*> <*> <*> (location <*> is offline due to a user-mode drive`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:20: The device Intel(R) Imaging Signal Processor (location PCI bus <NUM>, device <NU`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:3: The device Intel(R) Innovation Platform Framework Processor Participant (locatio`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:4: El dispositivo PCI Data Acquisition and Signal Processing Controller (en ubicaci`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:5: The device <*> <*> <*> <*> <*> <*> <*> <*> <*> is offline due to a user-mode dri`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:6: The device <*> <*> <*> (location <*> is offline due to a user-mode driver crash.`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:7: The device <*> <*> (location <*> is offline due to a user-mode driver crash. Win`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:8: El dispositivo Intel(R) Dynamic Tuning Processor Participant (en ubicación PCI b`
- `Microsoft-Windows-DriverFrameworks-UserMode:10111:9: El dispositivo Intel(R) Innovation Platform Framework Processor Participant (en `
- `Microsoft-Windows-Kernel-Power:41:1: The system has rebooted without cleanly shutting down first. This error could be`
- `Microsoft-Windows-Kernel-Power:41:2: 系统已在未先正常关机的情况下重新启动。如果系统停止响应、发生崩溃或意外断电，则可能会导致此错误。`
- `Microsoft-Windows-Kernel-Power:41:3: Se reinició el sistema sin apagarlo limpiamente primero. Este error puede produc`
- `Microsoft-Windows-Kernel-Power:41:4: Le système a redémarré sans s’arrêter correctement au préalable. Cette erreur pe`

Kernel-Power 41 (unexpected shutdown) is about 98% of all Critical events, so the rule is close to "the device had an unexpected shutdown in the last 7 days". The **Critical label** is: at least one event with level = Critical on days *d+1 .. d+3*. The rule is a binary score, so its ROC-AUC is the mean of its true-positive and true-negative rates. Its value on the full test period is in the table above.

**F4b. Window-level precision**

**10 Oct** (`outputs/thesis/results_pre_v4/s2_log_anomaly.md`):

One threshold per method, chosen to maximise F1 on selection device-days only (W35-W36 days whose label window closes by 6 Sep; W37 never used to choose). The rule needs no threshold (score >= 0.5). Reported on later days that were not used to choose. CIs: bootstrap over devices (1,000).

##### Critical event 1-3 days later

Threshold chosen on 2026-08-24 - 2026-09-03 (166,705 device-days, 13,875 positive); reported on 2026-09-04 - 2026-09-10 (106,085 device-days, 8,453 positive, base rate 0.080).

| method | threshold | flagged share | precision | recall | F1 |
|---|---:|---:|---|---|---|
| PCA reconstruction error (counts) | 26.004 | 0.223 | 0.170 (0.160-0.180) | 0.475 (0.455-0.495) | 0.250 (0.237-0.263) |
| Isolation Forest (counts) | 0.374 | 0.179 | 0.184 (0.173-0.196) | 0.415 (0.396-0.438) | 0.255 (0.242-0.270) |
| Local Outlier Factor (counts) | 1.225 | 0.269 | 0.131 (0.124-0.139) | 0.444 (0.425-0.462) | 0.203 (0.192-0.213) |
| Markov chain surprise (sequence) | 1.808 | 0.491 | 0.107 (0.102-0.112) | 0.662 (0.644-0.680) | 0.185 (0.177-0.192) |
| LSTM next-event surprise (sequence) | 1.278 | 0.332 | 0.112 (0.105-0.118) | 0.467 (0.448-0.485) | 0.181 (0.171-0.189) |
| LSTM share outside top-5 (sequence) | 0.026 | 0.346 | 0.122 (0.116-0.129) | 0.532 (0.512-0.553) | 0.199 (0.189-0.208) |
| Baseline: event volume | 114.000 | 0.488 | 0.078 (0.074-0.083) | 0.480 (0.458-0.501) | 0.135 (0.127-0.142) |
| Baseline: any Critical event in window | 0.500 | 0.146 | 0.277 (0.262-0.291) | 0.510 (0.490-0.529) | 0.359 (0.343-0.375) |

##### device-health ticket 3-9 days later

Threshold chosen on 2026-08-21 - 2026-08-28 (120,313 device-days, 3,092 positive); reported on 2026-08-29 - 2026-09-04 (102,317 device-days, 2,628 positive, base rate 0.026).

| method | threshold | flagged share | precision | recall | F1 |
|---|---:|---:|---|---|---|
| PCA reconstruction error (counts) | 6.722 | 0.488 | 0.029 (0.026-0.032) | 0.546 (0.508-0.584) | 0.055 (0.049-0.061) |
| Isolation Forest (counts) | 0.339 | 0.451 | 0.029 (0.026-0.033) | 0.513 (0.477-0.550) | 0.055 (0.050-0.061) |
| Local Outlier Factor (counts) | 1.180 | 0.335 | 0.026 (0.023-0.030) | 0.341 (0.309-0.374) | 0.049 (0.043-0.055) |
| Markov chain surprise (sequence) | 2.421 | 0.261 | 0.032 (0.028-0.037) | 0.328 (0.292-0.362) | 0.059 (0.051-0.067) |
| LSTM next-event surprise (sequence) | 1.115 | 0.408 | 0.029 (0.026-0.032) | 0.466 (0.433-0.501) | 0.055 (0.049-0.061) |
| LSTM share outside top-5 (sequence) | 0.052 | 0.279 | 0.032 (0.028-0.036) | 0.344 (0.310-0.376) | 0.058 (0.051-0.065) |
| Baseline: event volume | 820.000 | 0.148 | 0.041 (0.035-0.048) | 0.239 (0.207-0.275) | 0.071 (0.060-0.082) |
| Baseline: any Critical event in window | 0.500 | 0.143 | 0.033 (0.028-0.039) | 0.184 (0.156-0.210) | 0.056 (0.047-0.065) |

**v4** (`outputs/thesis/results/s2_log_anomaly.md`):

One threshold per method, chosen to maximise F1 on selection device-days only (W35-W36 days whose label window closes by 6 Sep; W37 never used to choose). The rule needs no threshold (score >= 0.5). Reported on later days that were not used to choose. CIs: bootstrap over devices (1,000).

##### Critical event 1-3 days later

Threshold chosen on 2026-08-24 - 2026-09-03 (166,705 device-days, 13,875 positive); reported on 2026-09-04 - 2026-09-10 (106,085 device-days, 8,453 positive, base rate 0.080).

| method | threshold | flagged share | precision | recall | F1 |
|---|---:|---:|---|---|---|
| PCA reconstruction error (counts) | 26.006 | 0.223 | 0.170 (0.160-0.180) | 0.475 (0.455-0.495) | 0.250 (0.237-0.263) |
| Isolation Forest (counts) | 0.377 | 0.169 | 0.188 (0.176-0.200) | 0.398 (0.378-0.420) | 0.255 (0.241-0.270) |
| Local Outlier Factor (counts) | 1.225 | 0.269 | 0.131 (0.124-0.139) | 0.444 (0.425-0.462) | 0.203 (0.192-0.213) |
| Markov chain surprise (sequence) | 1.808 | 0.491 | 0.107 (0.102-0.112) | 0.662 (0.644-0.680) | 0.185 (0.177-0.192) |
| LSTM next-event surprise (sequence) | 1.244 | 0.350 | 0.110 (0.104-0.116) | 0.482 (0.462-0.501) | 0.179 (0.170-0.187) |
| LSTM share outside top-5 (sequence) | 0.024 | 0.348 | 0.121 (0.114-0.127) | 0.527 (0.507-0.547) | 0.196 (0.187-0.205) |
| Baseline: event volume | 114.000 | 0.488 | 0.078 (0.074-0.083) | 0.480 (0.458-0.501) | 0.135 (0.127-0.142) |
| Baseline: any Critical event in window | 0.500 | 0.146 | 0.277 (0.262-0.291) | 0.510 (0.490-0.529) | 0.359 (0.343-0.375) |

##### device-health ticket 3-9 days later

Threshold chosen on 2026-08-21 - 2026-08-28 (120,847 device-days, 1,063 positive); reported on 2026-08-29 - 2026-09-04 (104,726 device-days, 893 positive, base rate 0.009).

| method | threshold | flagged share | precision | recall | F1 |
|---|---:|---:|---|---|---|
| PCA reconstruction error (counts) | 32.960 | 0.184 | 0.008 (0.006-0.011) | 0.177 (0.128-0.228) | 0.016 (0.011-0.021) |
| Isolation Forest (counts) | 0.476 | 0.007 | 0.004 (0.000-0.014) | 0.003 (0.000-0.011) | 0.004 (0.000-0.012) |
| Local Outlier Factor (counts) | 1.082 | 0.524 | 0.009 (0.008-0.011) | 0.566 (0.504-0.625) | 0.018 (0.015-0.021) |
| Markov chain surprise (sequence) | 1.790 | 0.486 | 0.009 (0.007-0.011) | 0.515 (0.449-0.588) | 0.018 (0.014-0.021) |
| LSTM next-event surprise (sequence) | 1.144 | 0.394 | 0.010 (0.008-0.012) | 0.476 (0.419-0.540) | 0.020 (0.017-0.024) |
| LSTM share outside top-5 (sequence) | 0.031 | 0.324 | 0.011 (0.009-0.013) | 0.409 (0.350-0.472) | 0.021 (0.017-0.025) |
| Baseline: event volume | 66599.981 | 0.004 | 0.008 (0.000-0.026) | 0.003 (0.000-0.011) | 0.005 (0.000-0.015) |
| Baseline: any Critical event in window | 0.500 | 0.146 | 0.011 (0.008-0.014) | 0.180 (0.135-0.227) | 0.020 (0.015-0.026) |

**B3a. LSTM tuning**

**10 Oct** (`outputs/thesis/results_pre_v4/s2_b3_sections.md`):

*Grid: embedding (16, 32), hidden (32, 64, 128), context (10, 20, 50) events, epochs (3, 10), two window scores = 72 settings x 2 folds. Same training budget for every fit: 300,000 event windows sampled (seed 42) from the fit period, Adam lr 0.003, batch 1024. Label: Critical event 1-3 days later. Fold W35 -> W36 learns from events to 30 Aug and scores 31 Aug - 3 Sep; W36 -> W35 learns from 31 Aug - 6 Sep and scores 24 - 30 Aug (label windows close by 6 Sep). ROC-AUC per fold; chosen by the mean.*

**Top 10 settings and the default** (selection folds):

| emb | hidden | ctx | epochs | W35 -> W36 | W36 -> W35 | mean | score |
|---:|---:|---:|---:|---:|---:|---:|---|
| 32 | 32 | 50 | 3 | 0.647 | 0.665 | 0.656 | share outside top 5 |
| 16 | 32 | 50 | 3 | 0.647 | 0.662 | 0.654 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.644 | 0.663 | 0.654 | share outside top 5 |
| 32 | 32 | 20 | 3 | 0.642 | 0.665 | 0.653 | share outside top 5 |
| 16 | 32 | 20 | 3 | 0.650 | 0.657 | 0.653 | share outside top 5 |
| 16 | 64 | 20 | 3 | 0.641 | 0.665 | 0.653 | share outside top 5 |
| 16 | 32 | 10 | 3 | 0.642 | 0.664 | 0.653 | share outside top 5 |
| 16 | 64 | 50 | 3 | 0.642 | 0.662 | 0.652 | share outside top 5 |
| 32 | 32 | 10 | 3 | 0.640 | 0.663 | 0.652 | share outside top 5 |
| 16 | 32 | 10 | 10 | 0.644 | 0.659 | 0.651 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.619 | 0.628 | 0.623 | mean next-event surprise |

**Winner:** embedding 32, hidden 32, context 50, 3 epochs, score = share outside top 5: mean 0.656 vs default 0.654 (fold gains +0.002, +0.002). Adoption rule (+0.02 mean and better on both): **not adopted**.

**Reported once (winner vs default, same budget; Markov for reference):**

- W37 (locked, report only): 106,085 device-days on 15,155 devices, 8,495 positive.
- W38-W41 (prospective): 348,565 device-days on 15,155 devices, 24,125 positive.

| period | method | all | with Critical in window | without Critical in window |
|---|---|---|---|---|
| W37 (locked, report only) | winner - mean next-event surprise | 0.609 (0.595-0.620) | 0.433 (0.413-0.453) | 0.594 (0.579-0.607) |
| W37 (locked, report only) | winner - share outside top 5 | 0.630 (0.620-0.641) | 0.440 (0.418-0.459) | 0.578 (0.566-0.590) |
| W37 (locked, report only) | default - mean next-event surprise | 0.602 (0.589-0.615) | 0.427 (0.408-0.447) | 0.590 (0.576-0.603) |
| W37 (locked, report only) | default - share outside top 5 | 0.631 (0.621-0.642) | 0.436 (0.416-0.457) | 0.584 (0.573-0.597) |
| W37 (locked, report only) | Markov chain | 0.611 (0.598-0.622) | 0.416 (0.395-0.435) | 0.615 (0.601-0.628) |
| W38-W41 (prospective) | winner - mean next-event surprise | 0.620 (0.611-0.629) | 0.461 (0.446-0.475) | 0.597 (0.587-0.605) |
| W38-W41 (prospective) | winner - share outside top 5 | 0.658 (0.651-0.665) | 0.469 (0.455-0.482) | 0.602 (0.594-0.610) |
| W38-W41 (prospective) | default - mean next-event surprise | 0.616 (0.607-0.625) | 0.453 (0.439-0.466) | 0.596 (0.587-0.605) |
| W38-W41 (prospective) | default - share outside top 5 | 0.650 (0.643-0.657) | 0.463 (0.450-0.477) | 0.601 (0.593-0.609) |
| W38-W41 (prospective) | Markov chain | 0.623 (0.615-0.631) | 0.446 (0.431-0.458) | 0.623 (0.616-0.632) |

The F4 rule ("any Critical event in the window") scores 0.5 inside each split by construction; its overall value is in the S2 table above.

**v4** (`outputs/thesis/results/s2_b3_sections.md`):

*Grid: embedding (16, 32), hidden (32, 64, 128), context (10, 20, 50) events, epochs (3, 10), two window scores = 72 settings x 2 folds. Same training budget for every fit: 300,000 event windows sampled (seed 42) from the fit period, Adam lr 0.003, batch 1024. Label: Critical event 1-3 days later. Fold W35 -> W36 learns from events to 30 Aug and scores 31 Aug - 3 Sep; W36 -> W35 learns from 31 Aug - 6 Sep and scores 24 - 30 Aug (label windows close by 6 Sep). ROC-AUC per fold; chosen by the mean.*

**Top 10 settings and the default** (selection folds):

| emb | hidden | ctx | epochs | W35 -> W36 | W36 -> W35 | mean | score |
|---:|---:|---:|---:|---:|---:|---:|---|
| 16 | 32 | 20 | 3 | 0.652 | 0.662 | 0.657 | share outside top 5 |
| 16 | 32 | 50 | 3 | 0.651 | 0.662 | 0.656 | share outside top 5 |
| 32 | 32 | 50 | 3 | 0.645 | 0.663 | 0.654 | share outside top 5 |
| 16 | 32 | 10 | 3 | 0.647 | 0.660 | 0.654 | share outside top 5 |
| 32 | 32 | 10 | 3 | 0.641 | 0.666 | 0.653 | share outside top 5 |
| 16 | 64 | 50 | 3 | 0.651 | 0.655 | 0.653 | share outside top 5 |
| 32 | 32 | 20 | 3 | 0.642 | 0.663 | 0.653 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.645 | 0.659 | 0.652 | share outside top 5 |
| 16 | 64 | 20 | 3 | 0.645 | 0.657 | 0.651 | share outside top 5 |
| 16 | 32 | 10 | 10 | 0.642 | 0.660 | 0.651 | share outside top 5 |
| 16 | 64 | 10 | 3 | 0.623 | 0.627 | 0.625 | mean next-event surprise |

**Winner:** embedding 16, hidden 32, context 20, 3 epochs, score = share outside top 5: mean 0.657 vs default 0.652 (fold gains +0.007, +0.003). Adoption rule (+0.02 mean and better on both): **not adopted**.

**Reported once (winner vs default, same budget; Markov for reference):**

- W37 (locked, report only): 106,085 device-days on 15,155 devices, 8,495 positive.
- W38-W41 (prospective): 348,565 device-days on 15,155 devices, 24,125 positive.

| period | method | all | with Critical in window | without Critical in window |
|---|---|---|---|---|
| W37 (locked, report only) | winner - mean next-event surprise | 0.607 (0.593-0.619) | 0.428 (0.409-0.449) | 0.595 (0.580-0.608) |
| W37 (locked, report only) | winner - share outside top 5 | 0.626 (0.614-0.637) | 0.434 (0.414-0.452) | 0.581 (0.569-0.593) |
| W37 (locked, report only) | default - mean next-event surprise | 0.602 (0.589-0.615) | 0.430 (0.411-0.450) | 0.592 (0.578-0.605) |
| W37 (locked, report only) | default - share outside top 5 | 0.629 (0.619-0.640) | 0.445 (0.424-0.463) | 0.584 (0.572-0.597) |
| W37 (locked, report only) | Markov chain | 0.611 (0.598-0.622) | 0.416 (0.395-0.435) | 0.615 (0.601-0.628) |
| W38-W41 (prospective) | winner - mean next-event surprise | 0.619 (0.610-0.627) | 0.461 (0.446-0.474) | 0.596 (0.587-0.605) |
| W38-W41 (prospective) | winner - share outside top 5 | 0.652 (0.644-0.659) | 0.477 (0.462-0.490) | 0.603 (0.596-0.611) |
| W38-W41 (prospective) | default - mean next-event surprise | 0.617 (0.609-0.626) | 0.458 (0.443-0.471) | 0.595 (0.586-0.604) |
| W38-W41 (prospective) | default - share outside top 5 | 0.650 (0.642-0.657) | 0.469 (0.456-0.482) | 0.599 (0.591-0.607) |
| W38-W41 (prospective) | Markov chain | 0.623 (0.615-0.631) | 0.446 (0.431-0.458) | 0.623 (0.616-0.632) |

The F4 rule ("any Critical event in the window") scores 0.5 inside each split by construction; its overall value is in the S2 table above.

- **B3 run dates:** the 'before v4' grid ran on 11 Oct (after the 10 Oct tuning); the v4 grid ran on 12 Oct with per-fold vocabularies (V4). Both: not adopted.

## R3. B1 telemetry detectors (Isolation Forest, PCA, unusual readings, CUSUM)
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/research.yaml:41 | `BASE_DAYS: 7` |
| configs/research.yaml:42 | `K_CUSUM: 0.5` |
| configs/research.yaml:43 | `H_CUSUM: 4.0` |
| configs/research.yaml:44 | `DETECTORS: {iforest: Isolation Forest (135 features), pca: PCA reconstruction error (135 features), symptoms: 'Unusual` |
| research/rq2_fusion/metric_anomaly.py:50 | `self.ifo = IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(Z)` |
| research/rq2_fusion/metric_anomaly.py:51 | `self.pca = PCA(n_components=0.9, random_state=C.RANDOM_STATE).fit(Z)` |
| configs/research.yaml:47 | `CRIT_SELECT: !tuple ['2026-08-24', '2026-09-03']` |
| configs/research.yaml:51 | `OPS: {max-F1 threshold: f1, top-5% threshold: top5}` |
| research/rq2_fusion/metric_anomaly.py:299 | `WEIGHTS = np.round(np.arange(0, 1.01, 0.1), 1)` |

- **Selection:** Fixed detector settings, fitted on clean controls only; thresholds (max-F1 and top-5%) chosen on the selection rows; the optional log + metric fusion weight is swept 0-1 in 0.1 steps.

**Label (a): device-health ticket**

**10 Oct** (`outputs/thesis/results_pre_v4/b1_anomaly_fusion.md`):

Reference row = the supervised production model on the same rows (cross-week out-of-fold for W35 / W36, the locked export for W37, the frozen 13 Sep model for W38-W41).

##### W35 -> W36

5,502 devices, 385 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.535 (0.506-0.562) | 0.076 (0.069-0.087) | 48% / 0.081 / 0.556 | 473 (459-487) | 5% / 0.091 / 0.060 | 45 (40-51) |
| PCA reconstruction error (135 features) | 0.536 (0.506-0.565) | 0.078 (0.071-0.091) | 48% / 0.080 / 0.556 | 478 (465-492) | 5% / 0.080 / 0.055 | 47 (42-54) |
| Unusual readings (symptom count, p80) | 0.516 (0.489-0.544) | 0.070 (0.066-0.077) | 54% / 0.075 / 0.582 | 540 (526-553) | 5% / 0.057 / 0.039 | 48 (43-54) |
| CUSUM change detector (per device) | 0.484 (0.455-0.514) | 0.067 (0.063-0.073) | 64% / 0.069 / 0.626 | 637 (624-651) | 5% / 0.047 / 0.036 | 55 (49-61) |
| Supervised model (reference) | 0.698 (0.670-0.724) | 0.177 (0.150-0.215) | 20% / 0.146 / 0.413 | 181 (171-192) | 5% / 0.253 / 0.190 | 42 (37-48) |

##### W36 -> W35

3,020 devices, 230 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.565 (0.525-0.603) | 0.112 (0.091-0.144) | 54% / 0.090 / 0.639 | 530 (512-549) | 6% / 0.110 / 0.083 | 55 (47-64) |
| PCA reconstruction error (135 features) | 0.554 (0.516-0.592) | 0.096 (0.083-0.122) | 47% / 0.086 / 0.535 | 468 (450-487) | 5% / 0.110 / 0.078 | 52 (44-61) |
| Unusual readings (symptom count, p80) | 0.530 (0.494-0.564) | 0.084 (0.076-0.097) | 62% / 0.079 / 0.639 | 615 (597-633) | 7% / 0.079 / 0.074 | 71 (62-81) |
| CUSUM change detector (per device) | 0.532 (0.494-0.570) | 0.083 (0.076-0.096) | 64% / 0.080 / 0.674 | 641 (623-659) | 5% / 0.093 / 0.065 | 52 (45-61) |
| Supervised model (reference) | 0.688 (0.654-0.723) | 0.166 (0.140-0.213) | 12% / 0.171 / 0.270 | 108 (97-120) | 5% / 0.261 / 0.157 | 37 (30-44) |

##### W35+W36 -> W37

4,197 devices, 334 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.558 (0.527-0.588) | 0.091 (0.083-0.106) | 50% / 0.095 / 0.605 | 496 (480-512) | 5% / 0.081 / 0.051 | 50 (44-57) |
| PCA reconstruction error (135 features) | 0.559 (0.528-0.589) | 0.092 (0.084-0.105) | 42% / 0.090 / 0.470 | 413 (397-428) | 5% / 0.097 / 0.057 | 46 (40-53) |
| Unusual readings (symptom count, p80) | 0.556 (0.527-0.585) | 0.087 (0.082-0.096) | 51% / 0.091 / 0.587 | 505 (490-521) | 4% / 0.059 / 0.033 | 45 (39-52) |
| CUSUM change detector (per device) | 0.557 (0.528-0.589) | 0.094 (0.086-0.106) | 45% / 0.095 / 0.536 | 443 (427-458) | 3% / 0.121 / 0.039 | 24 (20-30) |
| Supervised model (reference) | 0.714 (0.686-0.741) | 0.263 (0.223-0.311) | 15% / 0.208 / 0.386 | 127 (117-138) | 4% / 0.391 / 0.204 | 27 (23-33) |

##### W38-W41 (frozen model as reference)

15,010 devices, 1,250 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.512 (0.496-0.531) | 0.089 (0.084-0.096) | 53% / 0.088 / 0.562 | 532 (524-541) | 6% / 0.102 / 0.076 | 61 (57-65) |
| PCA reconstruction error (135 features) | 0.525 (0.509-0.543) | 0.095 (0.090-0.104) | 46% / 0.087 / 0.477 | 454 (446-463) | 5% / 0.135 / 0.078 | 45 (42-49) |
| Unusual readings (symptom count, p80) | 0.508 (0.490-0.526) | 0.084 (0.080-0.089) | 57% / 0.085 / 0.575 | 565 (556-573) | 6% / 0.078 / 0.054 | 58 (54-62) |
| CUSUM change detector (per device) | 0.508 (0.492-0.525) | 0.084 (0.081-0.089) | 55% / 0.084 / 0.558 | 553 (545-562) | 4% / 0.085 / 0.038 | 37 (34-40) |
| Supervised model (reference) | 0.656 (0.640-0.671) | 0.177 (0.162-0.196) | 17% / 0.161 / 0.328 | 156 (150-162) | 5% / 0.290 / 0.174 | 39 (36-42) |

**v4** (`outputs/thesis/results/b1_anomaly_fusion.md`):

Reference row = the supervised production model on the same rows (cross-week out-of-fold for W35 / W36, the locked export for W37, the frozen 13 Sep model for W38-W41).

##### W35 -> W36

5,940 devices, 129 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.605 (0.559-0.647) | 0.038 (0.025-0.063) | 31% / 0.030 / 0.426 | 309 (298-321) | 5% / 0.035 / 0.078 | 48 (43-54) |
| PCA reconstruction error (135 features) | 0.613 (0.569-0.655) | 0.030 (0.026-0.039) | 13% / 0.039 / 0.233 | 128 (119-136) | 5% / 0.031 / 0.070 | 48 (43-54) |
| Unusual readings (symptom count, p80) | 0.628 (0.578-0.671) | 0.032 (0.027-0.041) | 8% / 0.046 / 0.171 | 78 (71-85) | 5% / 0.042 / 0.101 | 51 (46-57) |
| CUSUM change detector (per device) | 0.553 (0.499-0.601) | 0.026 (0.023-0.033) | 22% / 0.028 / 0.287 | 218 (207-228) | 6% / 0.030 / 0.085 | 61 (55-68) |
| Supervised model (reference) | 0.695 (0.652-0.734) | 0.038 (0.033-0.046) | 15% / 0.045 / 0.310 | 146 (137-156) | 5% / 0.031 / 0.078 | 54 (48-60) |

##### W36 -> W35

3,176 devices, 93 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.557 (0.503-0.614) | 0.051 (0.031-0.095) | 31% / 0.037 / 0.387 | 304 (288-320) | 5% / 0.042 / 0.075 | 52 (45-60) |
| PCA reconstruction error (135 features) | 0.561 (0.506-0.617) | 0.038 (0.030-0.070) | 13% / 0.031 / 0.140 | 130 (119-142) | 5% / 0.036 / 0.065 | 52 (45-60) |
| Unusual readings (symptom count, p80) | 0.602 (0.545-0.657) | 0.040 (0.033-0.058) | 9% / 0.046 / 0.140 | 87 (78-98) | 6% / 0.032 / 0.065 | 59 (51-68) |
| CUSUM change detector (per device) | 0.573 (0.513-0.629) | 0.039 (0.032-0.065) | 23% / 0.044 / 0.344 | 226 (212-242) | 6% / 0.039 / 0.086 | 64 (55-73) |
| Supervised model (reference) | 0.710 (0.662-0.755) | 0.058 (0.048-0.080) | 15% / 0.063 / 0.323 | 145 (133-158) | 4% / 0.067 / 0.097 | 41 (34-48) |

##### W35+W36 -> W37

4,537 devices, 131 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.591 (0.547-0.637) | 0.037 (0.032-0.051) | 30% / 0.039 / 0.397 | 293 (279-306) | 4% / 0.039 / 0.053 | 39 (34-45) |
| PCA reconstruction error (135 features) | 0.614 (0.570-0.657) | 0.039 (0.034-0.053) | 12% / 0.040 / 0.160 | 114 (105-123) | 5% / 0.034 / 0.053 | 45 (39-51) |
| Unusual readings (symptom count, p80) | 0.605 (0.556-0.651) | 0.040 (0.034-0.050) | 7% / 0.054 / 0.130 | 67 (60-75) | 5% / 0.056 / 0.092 | 46 (40-52) |
| CUSUM change detector (per device) | 0.517 (0.471-0.564) | 0.031 (0.027-0.037) | 21% / 0.029 / 0.214 | 214 (202-226) | 6% / 0.039 / 0.076 | 55 (49-63) |
| Supervised model (reference) | 0.683 (0.637-0.725) | 0.067 (0.052-0.101) | 27% / 0.056 / 0.527 | 264 (251-277) | 13% / 0.069 / 0.321 | 129 (120-140) |

##### W38-W41 (frozen model as reference)

15,431 devices, 433 device-health.

| method | ROC-AUC | PR-AUC | max-F1 threshold: flagged / precision / recall | max-F1 threshold: false alarms per 1,000 devices per day | top-5% threshold: flagged / precision / recall | top-5% threshold: false alarms per 1,000 devices per day |
|---|---|---|---|---|---|---|
| Isolation Forest (135 features) | 0.574 (0.546-0.597) | 0.039 (0.033-0.050) | 31% / 0.032 / 0.358 | 314 (306-321) | 5% / 0.048 / 0.079 | 45 (42-49) |
| PCA reconstruction error (135 features) | 0.594 (0.568-0.617) | 0.040 (0.034-0.048) | 12% / 0.042 / 0.180 | 117 (112-123) | 4% / 0.055 / 0.088 | 44 (40-47) |
| Unusual readings (symptom count, p80) | 0.571 (0.545-0.595) | 0.033 (0.031-0.037) | 8% / 0.034 / 0.099 | 81 (77-86) | 5% / 0.036 / 0.069 | 54 (51-58) |
| CUSUM change detector (per device) | 0.554 (0.529-0.579) | 0.032 (0.030-0.035) | 20% / 0.034 / 0.238 | 195 (189-201) | 5% / 0.034 / 0.065 | 53 (49-56) |
| Supervised model (reference) | 0.561 (0.538-0.584) | 0.033 (0.030-0.037) | 15% / 0.033 / 0.178 | 149 (144-155) | 5% / 0.035 / 0.062 | 50 (46-53) |

**Reading**

**10 Oct** (`outputs/thesis/results_pre_v4/b1_anomaly_fusion.md`):

- Device-health ticket: best unsupervised detector per period W35 -> W36 0.536 vs supervised 0.698, W36 -> W35 0.565 vs supervised 0.688, W35+W36 -> W37 0.559 vs supervised 0.714, W38-W41 (frozen model as reference) 0.525 vs supervised 0.656.
- Critical event (1-3 days ahead): best unsupervised metric detector 4-10 Sep (W36 end + W37) 0.516, W38-W41 0.512; the S2 log rule (any Critical event in the last 7 days) reached 0.695. Telemetry anomalies do not anticipate Critical log events.
- With almost no signal, the max-F1 threshold flags about half of all devices (hundreds of false alarms per 1,000 devices per day): F1 is maximised by flagging nearly everyone when the score barely ranks. At the top-5% threshold the detectors' precision stays near the base rate.
- Unsupervised detectors flag what is unusual, not what leads to a ticket; with ticket labels available, a supervised model on the same features is the stronger early-warning method. This is the evidence for the project's move from anomaly detection to supervised fusion (RQ2 layer 2: `s3_fusion.md`, `s3_fusion_prospective.md`).

**v4** (`outputs/thesis/results/b1_anomaly_fusion.md`):

- Device-health ticket: best unsupervised detector per period W35 -> W36 0.628 vs supervised 0.695, W36 -> W35 0.602 vs supervised 0.710, W35+W36 -> W37 0.614 vs supervised 0.683, W38-W41 (frozen model as reference) 0.594 vs supervised 0.561.
- Critical event (1-3 days ahead): best unsupervised metric detector 4-10 Sep (W36 end + W37) 0.513, W38-W41 0.519; the S2 log rule (any Critical event in the last 7 days) reached 0.695. Telemetry anomalies do not anticipate Critical log events.
- With almost no signal, the max-F1 threshold flags about half of all devices (hundreds of false alarms per 1,000 devices per day): F1 is maximised by flagging nearly everyone when the score barely ranks. At the top-5% threshold the detectors' precision stays near the base rate.
- Unsupervised detectors flag what is unusual, not what leads to a ticket; with ticket labels available, a supervised model on the same features is the stronger early-warning method. This is the evidence for the project's move from anomaly detection to supervised fusion (RQ2 layer 2: `s3_fusion.md`, `s3_fusion_prospective.md`).

## R4. S3 early / late fusion (logs + metrics)
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/research.yaml:39 | `log_fusion: {MIN_TEMPLATE_DEVICES: 20}` |
| research/rq2_fusion/log_fusion.py:72 | `def variants(rows, feats):` |
| research/rq2_fusion/log_fusion.py:107 | `out["Late fusion (mean rank)"] = (rank(out[list(V)[0]]) + rank(out["Logs only"])) / 2` |
| research/rq2_fusion/log_fusion.py:147 | `ok = np.mean(v) >= 0.02 and min(v) > 0` |

- **Selection:** Variants: metrics only, logs only, early fusion (one model on both), late fusion (mean rank). Same algorithm and settings as production. Rule: adopt only with mean gain >= +0.02 ROC-AUC and better on both selection folds.

**Adoption (selection folds only**

**10 Oct** (`outputs/thesis/results_pre_v4/s3_fusion.md`):

- Logs only: mean gain -0.039 (-0.045, -0.033) -> not adopted
- Early fusion (metrics + logs): mean gain +0.013 (+0.017, +0.009) -> not adopted
- Late fusion (mean rank): mean gain +0.001 (-0.003, +0.005) -> not adopted

**v4** (`outputs/thesis/results/s3_fusion.md`):

- Logs only: mean gain -0.017 (-0.013, -0.021) -> not adopted
- Early fusion (metrics + logs): mean gain +0.006 (+0.006, +0.006) -> not adopted
- Late fusion (mean rank): mean gain +0.008 (+0.012, +0.004) -> not adopted

## R5. S4 / B4 statistical tests
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/research.yaml:63 | `kg_stats: {FDR: 0.05, JACCARD: 0.9, LINK_DAYS: 3, TOP_SHARE: 0.05, B4_HEAD: '## Multiple testing, device-type adjustment` |
| configs/research.yaml:63 | `kg_stats: {FDR: 0.05, JACCARD: 0.9, LINK_DAYS: 3, TOP_SHARE: 0.05, B4_HEAD: '## Multiple testing, device-type adjustment` |
| configs/research.yaml:63 | `kg_stats: {FDR: 0.05, JACCARD: 0.9, LINK_DAYS: 3, TOP_SHARE: 0.05, B4_HEAD: '## Multiple testing, device-type adjustment` |
| configs/research.yaml:63 | `kg_stats: {FDR: 0.05, JACCARD: 0.9, LINK_DAYS: 3, TOP_SHARE: 0.05, B4_HEAD: '## Multiple testing, device-type adjustment` |
| research/rq3_knowledge_graph/kg_stats.py:54 | `return stats.binom.sf(np.asarray(k) - 1, np.asarray(n), p0)` |
| research/rq3_knowledge_graph/kg_stats.py:40 | `def bh(p):` |
| research/rq3_knowledge_graph/kg_stats.py:57 | `def mantel_haenszel(tab):` |
| research/rq3_knowledge_graph/kg_stats.py:239 | `mc = EV.mcnemar_test(kg[mask], base[mask])` |
| configs/research.yaml:59 | `MIN_SUPPORT: 20` |
| configs/research.yaml:60 | `FAMILIES: [model, os, driver, app, log]` |

- **Selection:** Factor screen: one-sided binomial test of each factor's device-health rate against the base rate, Benjamini-Hochberg FDR control, bundles of co-occurring factors by Jaccard, Mantel-Haenszel adjustment by hardware model, linked-anomaly risk ratios, exact McNemar for why-chains. S4 minimum support from kg_impact.py.

**1. Factor screen**

**10 Oct** (`outputs/thesis/results_pre_v4/b4_kg_stats.md`):

43,192 factors seen on W35+W36 devices; 5,921 have >= 20 devices and are tested (one-sided binomial test: device-health rate above the base rate). The S4 rule (Wilson lower bound above the base rate, no correction) is shown for comparison. If every factor in the graph is counted as a test, 280 factors survive BH.

| factor family | tested (>= 20 devices) | S4 rule (Wilson bound > base rate) | BH 5% survivors | survivors seen on W37 | lift > 1 on W37 | replicate at BH 5% on W37 | significant after hardware-model adjustment (MH, BH 5%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hardware model | 66 | 11 | 7 | 7 | 7 | 5 | 0 |
| Operating system | 4 | 1 | 1 | 1 | 1 | 0 | 0 |
| Driver version | 1484 | 377 | 200 | 200 | 196 | 148 | 0 |
| App version | 4316 | 600 | 301 | 299 | 274 | 197 | 14 |
| Log template | 51 | 17 | 9 | 9 | 8 | 7 | 3 |
| Total | 5921 | 1006 | 518 | 516 | 486 | 357 | 17 |

518 survivors form **305 bundles** (device sets overlapping with Jaccard >= 0.9: versions installed together count once). 516 survivors appear on W37; 486 have lift > 1 there and 357 replicate at BH 5%. 9 survivors stay significant after the hardware-model adjustment AND replicate.

**v4** (`outputs/thesis/results/b4_kg_stats.md`):

44,862 factors seen on W35+W36 devices; 6,890 have >= 20 devices and are tested (one-sided binomial test: device-health rate above the base rate). The S4 rule (Wilson lower bound above the base rate, no correction) is shown for comparison. If every factor in the graph is counted as a test, 367 factors survive BH.

| factor family | tested (>= 20 devices) | S4 rule (Wilson bound > base rate) | BH 5% survivors | survivors seen on W37 | lift > 1 on W37 | replicate at BH 5% on W37 | significant after hardware-model adjustment (MH, BH 5%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hardware model | 68 | 7 | 4 | 4 | 4 | 2 | 0 |
| Operating system | 4 | 1 | 0 | 0 | 0 | 0 | 0 |
| Driver version | 1643 | 300 | 203 | 203 | 182 | 122 | 0 |
| App version | 5121 | 1081 | 481 | 480 | 382 | 277 | 14 |
| Log template | 54 | 12 | 6 | 6 | 6 | 4 | 0 |
| Total | 6890 | 1401 | 694 | 693 | 574 | 405 | 14 |

694 survivors form **383 bundles** (device sets overlapping with Jaccard >= 0.9: versions installed together count once). 693 survivors appear on W37; 574 have lift > 1 there and 405 replicate at BH 5%. 0 survivors stay significant after the hardware-model adjustment AND replicate.

**4. Why-chain accuracy**

**10 Oct** (`outputs/thesis/results_pre_v4/b4_kg_stats.md`):

Production KG setting (cases, symptom p80, support 30, k = 30) mined on 2026-W35+2026-W36 only; the majority answer is the most common issue / fix among the same weeks' device-health tickets. 'Unknown' counts as wrong. Issue types are keyword-derived from ticket text; fixes come from resolution notes.

| what | tickets | KG accuracy | majority answer accuracy | majority answer | KG right, majority wrong | majority right, KG wrong | McNemar p (exact) |
|---|---:|---|---|---|---:|---:|---:|
| Likely issue type | 334 | 0.512 (0.459-0.565) | 0.548 (0.494-0.600) | Hardware Fault | 0 | 12 | 0.000488 |
| Usual fix | 106 | 0.387 (0.300-0.482) | 0.198 (0.133-0.284) | Hardware replaced / repaired | 31 | 11 | 0.00289 |

**v4** (`outputs/thesis/results/b4_kg_stats.md`):

Production KG setting (cases, symptom p80, support 30, k = 30) mined on 2026-W35+2026-W36 only; the majority answer is the most common issue / fix among the same weeks' device-health tickets. 'Unknown' counts as wrong. Issue types are keyword-derived from ticket text; fixes come from resolution notes.

| what | tickets | KG accuracy | majority answer accuracy | majority answer | KG right, majority wrong | majority right, KG wrong | McNemar p (exact) |
|---|---:|---|---|---|---:|---:|---:|
| Likely issue type | 131 | 0.550 (0.464-0.632) | 0.573 (0.487-0.654) | Hardware Fault | 0 | 3 | 0.25 |
| Usual fix | 33 | 0.333 (0.198-0.504) | 0.333 (0.198-0.504) | Hardware replaced / repaired | 1 | 1 | 1 |

## R6. S5 embeddings vs TF-IDF retrieval
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/ticketside.yaml:14 | `COLLECTION: tickets` |
| configs/ticketside.yaml:15 | `MODEL: sentence-transformers/all-MiniLM-L6-v2` |
| configs/ticketside.yaml:17 | `KS: !tuple [1, 3, 5]` |
| configs/ticketside.yaml:18 | `TOP: 5` |
| configs/ticketside.yaml:19 | `N_QUERIES: 5000` |
| configs/ticketside.yaml:20 | `N_BOOT: 2000` |
| configs/ticketside.yaml:21 | `SELECTION_WEEKS: !tuple [2026-W35, 2026-W36]` |
| configs/ticketside.yaml:22 | `TEST_WEEK: 2026-W37` |

- **Selection:** Candidates: sentence embeddings (all-MiniLM-L6-v2) vs TF-IDF cosine; chosen on W35/W36 by MRR; the product keeps TF-IDF when the CI of the difference includes 0.

**Retrieval of prior similar incidents**

**10 Oct** (`outputs/thesis/results_pre_v4/grouping.md`):

Queries: random tickets of the week with a known root cause. Candidates: tickets with a known root cause **fixed before the query was opened**. Relevant = same root cause (close-note taxonomy). Recall@k = at least one relevant ticket in the top k; Precision@k = share of the top k that are relevant. 95% CIs: bootstrap over queries. 2026-W36 decides whether embeddings replace TF-IDF in the product (P6); 2026-W37 is locked and only reported.

**2026-W36** (selection): 5,000 queries (of 42,049), 61,146 candidates, chance precision 0.239.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.762 (0.751-0.774) | 0.861 (0.852-0.871) | 0.892 (0.883-0.900) | 0.753 (0.742-0.763) | 0.748 | 0.813 (0.804-0.823) |
| Embeddings, same-category filter | 0.768 (0.757-0.780) | 0.870 (0.861-0.880) | 0.907 (0.899-0.915) | 0.760 (0.751-0.770) | 0.759 | 0.822 (0.813-0.831) |
| TF-IDF cosine | 0.755 (0.743-0.766) | 0.861 (0.851-0.870) | 0.897 (0.888-0.905) | 0.747 (0.737-0.757) | 0.743 | 0.811 (0.801-0.820) |
| Random past ticket (baseline) | 0.211 (0.200-0.223) | 0.445 (0.431-0.458) | 0.583 (0.570-0.597) | 0.209 (0.201-0.216) | 0.211 | 0.344 (0.334-0.354) |
| Random, same category (baseline) | 0.494 (0.481-0.509) | 0.694 (0.680-0.706) | 0.770 (0.759-0.782) | 0.489 (0.478-0.501) | 0.488 | 0.600 (0.588-0.612) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.002 (-0.004 to +0.009); precision@3 +0.006 (+0.000 to +0.011); hit@3 +0.000 (-0.007 to +0.008).

**2026-W37** (locked, reporting only): 5,000 queries (of 29,671), 96,895 candidates, chance precision 0.256.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.799 (0.788-0.811) | 0.896 (0.887-0.904) | 0.927 (0.920-0.934) | 0.799 (0.789-0.808) | 0.795 | 0.850 (0.841-0.858) |
| Embeddings, same-category filter | 0.803 (0.792-0.814) | 0.897 (0.888-0.905) | 0.928 (0.921-0.935) | 0.801 (0.792-0.810) | 0.798 | 0.853 (0.844-0.861) |
| TF-IDF cosine | 0.791 (0.780-0.803) | 0.892 (0.883-0.900) | 0.923 (0.915-0.930) | 0.783 (0.773-0.793) | 0.783 | 0.843 (0.834-0.851) |
| Random past ticket (baseline) | 0.232 (0.219-0.244) | 0.495 (0.482-0.509) | 0.626 (0.614-0.640) | 0.228 (0.221-0.236) | 0.225 | 0.376 (0.366-0.386) |
| Random, same category (baseline) | 0.528 (0.514-0.542) | 0.733 (0.721-0.746) | 0.804 (0.794-0.815) | 0.527 (0.516-0.538) | 0.528 | 0.635 (0.624-0.646) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.007 (+0.001 to +0.014); precision@3 +0.015 (+0.010 to +0.021); hit@3 +0.004 (-0.003 to +0.011).

**Decision (on 2026-W36):** embeddings do not beat TF-IDF on both MRR and precision@3, so the product keeps TF-IDF text similarity.

**v4** (`outputs/thesis/results/grouping.md`):

Queries: random tickets of the week with a known root cause. Candidates: tickets with a known root cause **fixed before the query was opened**. Relevant = same root cause (close-note taxonomy). Recall@k = at least one relevant ticket in the top k; Precision@k = share of the top k that are relevant. 95% CIs: bootstrap over queries. 2026-W36 decides whether embeddings replace TF-IDF in the product (P6); 2026-W37 is locked and only reported.

**2026-W36** (selection): 5,000 queries (of 42,049), 61,146 candidates, chance precision 0.239.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.762 (0.751-0.774) | 0.861 (0.852-0.871) | 0.892 (0.883-0.900) | 0.753 (0.742-0.763) | 0.748 | 0.813 (0.804-0.823) |
| Embeddings, same-category filter | 0.768 (0.757-0.780) | 0.870 (0.861-0.880) | 0.907 (0.899-0.915) | 0.760 (0.751-0.770) | 0.759 | 0.822 (0.813-0.831) |
| TF-IDF cosine | 0.755 (0.743-0.766) | 0.861 (0.851-0.870) | 0.897 (0.888-0.905) | 0.747 (0.737-0.757) | 0.743 | 0.811 (0.801-0.820) |
| Random past ticket (baseline) | 0.211 (0.200-0.223) | 0.445 (0.431-0.458) | 0.583 (0.570-0.597) | 0.209 (0.201-0.216) | 0.211 | 0.344 (0.334-0.354) |
| Random, same category (baseline) | 0.494 (0.481-0.509) | 0.694 (0.680-0.706) | 0.770 (0.759-0.782) | 0.489 (0.478-0.501) | 0.488 | 0.600 (0.588-0.612) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.002 (-0.004 to +0.009); precision@3 +0.006 (+0.000 to +0.011); hit@3 +0.000 (-0.007 to +0.008).

**2026-W37** (locked, reporting only): 5,000 queries (of 29,672), 96,895 candidates, chance precision 0.259.

| method | Recall@1 | Recall@3 | Recall@5 | Precision@3 | Precision@5 | MRR |
|---|---|---|---|---|---|---|
| Embeddings (Qdrant) | 0.809 (0.797-0.819) | 0.900 (0.892-0.909) | 0.926 (0.918-0.933) | 0.806 (0.796-0.815) | 0.801 | 0.856 (0.847-0.864) |
| Embeddings, same-category filter | 0.813 (0.802-0.824) | 0.900 (0.892-0.909) | 0.926 (0.919-0.934) | 0.809 (0.799-0.818) | 0.803 | 0.858 (0.850-0.866) |
| TF-IDF cosine | 0.803 (0.793-0.814) | 0.897 (0.889-0.906) | 0.927 (0.920-0.934) | 0.795 (0.785-0.804) | 0.790 | 0.851 (0.842-0.860) |
| Random past ticket (baseline) | 0.228 (0.217-0.239) | 0.489 (0.475-0.502) | 0.622 (0.609-0.635) | 0.227 (0.220-0.235) | 0.226 | 0.371 (0.360-0.381) |
| Random, same category (baseline) | 0.525 (0.512-0.538) | 0.730 (0.718-0.742) | 0.803 (0.792-0.814) | 0.524 (0.512-0.535) | 0.525 | 0.634 (0.623-0.645) |

Embeddings minus TF-IDF (paired, same queries): mrr +0.005 (-0.002 to +0.011); precision@3 +0.011 (+0.006 to +0.017); hit@3 +0.003 (-0.004 to +0.010).

**Decision (on 2026-W36):** embeddings do not beat TF-IDF on both MRR and precision@3, so the product keeps TF-IDF text similarity.

**Paired comparisons**

**10 Oct** (`outputs/thesis/results_pre_v4/retrieval.md`):

| mode | method | compared with | metric | diff | ci | p |
|---|---|---|---|---|---|---|
| New ticket (all causes) | TF-IDF cosine (text) | Random past incidents (baseline) | mrr | +0.257 | +0.219 to +0.292 | < 0.0005 |
| New ticket (all causes) | TF-IDF cosine (text) | Random past incidents (baseline) | precision@3 | +0.296 | +0.265 to +0.329 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | Random past incidents (baseline) | mrr | +0.272 | +0.237 to +0.307 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | Random past incidents (baseline) | precision@3 | +0.321 | +0.291 to +0.351 | < 0.0005 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | Random past incidents (baseline) | mrr | +0.252 | +0.211 to +0.288 | < 0.0005 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | Random past incidents (baseline) | precision@3 | +0.295 | +0.264 to +0.326 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | TF-IDF cosine (text) | mrr | +0.015 | -0.007 to +0.038 | 0.179 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | TF-IDF cosine (text) | precision@3 | +0.025 | +0.005 to +0.043 | 0.014 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | TF-IDF cosine (text) | mrr | -0.005 | -0.015 to +0.006 | 0.377 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | TF-IDF cosine (text) | precision@3 | -0.001 | -0.010 to +0.007 | 0.734 |
| Alert (device causes) | Deployed telemetry retrieval (PCA-whitened, 10 comps) | Random past incidents (baseline) | mrr | +0.063 | -0.007 to +0.131 | 0.078 |
| Alert (device causes) | Deployed telemetry retrieval (PCA-whitened, 10 comps) | Random past incidents (baseline) | precision@3 | +0.070 | +0.015 to +0.122 | 0.015 |

- Hit@k = at least one of the top k has the same root cause; precision@k = share of the top k that do; MRR = 1 / rank of the first relevant incident.
- Common causes make hit@3 easy (many past incidents share them), so compare each method with the random baseline and with chance precision, not with 0.

**v4** (`outputs/thesis/results/retrieval.md`):

| mode | method | compared with | metric | diff | ci | p |
|---|---|---|---|---|---|---|
| New ticket (all causes) | TF-IDF cosine (text) | Random past incidents (baseline) | mrr | +0.304 | +0.273 to +0.336 | < 0.0005 |
| New ticket (all causes) | TF-IDF cosine (text) | Random past incidents (baseline) | precision@3 | +0.338 | +0.312 to +0.363 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | Random past incidents (baseline) | mrr | +0.322 | +0.291 to +0.354 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | Random past incidents (baseline) | precision@3 | +0.365 | +0.338 to +0.392 | < 0.0005 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | Random past incidents (baseline) | mrr | +0.294 | +0.261 to +0.326 | < 0.0005 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | Random past incidents (baseline) | precision@3 | +0.329 | +0.303 to +0.355 | < 0.0005 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | TF-IDF cosine (text) | mrr | +0.018 | -0.003 to +0.037 | 0.075 |
| New ticket (all causes) | Sentence embeddings (all-MiniLM-L6-v2) | TF-IDF cosine (text) | precision@3 | +0.027 | +0.010 to +0.046 | 0.003 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | TF-IDF cosine (text) | mrr | -0.010 | -0.019 to -0.001 | 0.021 |
| New ticket (all causes) | Deployed hybrid (0.9 text + 0.1 telemetry) | TF-IDF cosine (text) | precision@3 | -0.009 | -0.018 to -0.001 | 0.025 |
| Alert (device causes) | Deployed telemetry retrieval (PCA-whitened, 10 comps) | Random past incidents (baseline) | mrr | +0.020 | -0.034 to +0.077 | 0.445 |
| Alert (device causes) | Deployed telemetry retrieval (PCA-whitened, 10 comps) | Random past incidents (baseline) | precision@3 | +0.063 | +0.022 to +0.101 | < 0.0005 |

- Hit@k = at least one of the top k has the same root cause; precision@k = share of the top k that do; MRR = 1 / rank of the first relevant incident.
- Common causes make hit@3 easy (many past incidents share them), so compare each method with the random baseline and with chance precision, not with 0.

## R7. S5 / B5 grouping threshold and F8 curve
- **Settings in code:**

| file:line | setting as written |
|---|---|
| configs/ticketside.yaml:23 | `WINDOW_DAYS: 3` |
| configs/ticketside.yaml:24 | `THRESHOLDS: !tuple [0.8, 0.85, 0.9, 0.95]` |
| configs/ticketside.yaml:26 | `SWEEP: !tuple [0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975]` |
| configs/ticketside.yaml:27 | `CHOSEN: 0.8` |
| configs/ticketside.yaml:6 | `THRESHOLDS: !tuple [0.8, 0.85, 0.9, 0.95]` |
| configs/ticketside.yaml:7 | `TEMPLATE_N: 20` |
| configs/ticketside.yaml:8 | `DEFAULT_T: 0.85` |

- **Selection:** Leader clustering in time order within a 3-day window; threshold chosen on W35/W36 among 0.80-0.95 (B5 adds same team + same CI class and drops templated tickets); F8 sweeps 0.60-0.975 for the report only.

**Threshold choice**

**10 Oct** (`outputs/thesis/results_pre_v4/grouping_duplicates.md`):

| threshold | recall | purity | f1 |
|---:|---:|---:|---:|
| 0.800 | 0.378 | 0.911 | 0.534 |
| 0.850 | 0.308 | 0.914 | 0.461 |
| 0.900 | 0.250 | 0.924 | 0.394 |
| 0.950 | 0.173 | 0.943 | 0.293 |

Chosen: **0.8**.

**v4** (`outputs/thesis/results/grouping_duplicates.md`):

| threshold | recall | purity | f1 |
|---:|---:|---:|---:|
| 0.800 | 0.378 | 0.911 | 0.534 |
| 0.850 | 0.308 | 0.914 | 0.461 |
| 0.900 | 0.250 | 0.924 | 0.394 |
| 0.950 | 0.173 | 0.943 | 0.293 |

Chosen: **0.8**.

**Selection weeks**

**10 Oct** (`outputs/thesis/results_pre_v4/grouping_threshold.md`):

| threshold | recall | purity | F1 | chosen |
|---:|---:|---:|---:|---|
| 0.600 | 0.653 | 0.875 | 0.748 |  |
| 0.650 | 0.647 | 0.883 | 0.747 |  |
| 0.700 | 0.578 | 0.898 | 0.703 |  |
| 0.750 | 0.500 | 0.913 | 0.646 |  |
| 0.800 | 0.453 | 0.922 | 0.608 | **chosen** |
| 0.850 | 0.376 | 0.923 | 0.535 |  |
| 0.900 | 0.319 | 0.937 | 0.476 |  |
| 0.950 | 0.227 | 0.943 | 0.366 |  |
| 0.975 | 0.160 | 0.958 | 0.274 |  |

Read: lower thresholds find more linked pairs but mix more root causes; the F1 column is the same trade-off score used to choose. In the wider sweep the selection-week F1 peaks at 0.6; the product keeps 0.8 (no retuning in this task).

**v4** (`outputs/thesis/results/grouping_threshold.md`):

| threshold | recall | purity | F1 | chosen |
|---:|---:|---:|---:|---|
| 0.600 | 0.653 | 0.875 | 0.748 |  |
| 0.650 | 0.647 | 0.883 | 0.747 |  |
| 0.700 | 0.578 | 0.898 | 0.703 |  |
| 0.750 | 0.500 | 0.913 | 0.646 |  |
| 0.800 | 0.453 | 0.922 | 0.608 | **chosen** |
| 0.850 | 0.376 | 0.923 | 0.535 |  |
| 0.900 | 0.319 | 0.937 | 0.476 |  |
| 0.950 | 0.227 | 0.943 | 0.366 |  |
| 0.975 | 0.160 | 0.958 | 0.274 |  |

Read: lower thresholds find more linked pairs but mix more root causes; the F1 column is the same trade-off score used to choose. In the wider sweep the selection-week F1 peaks at 0.6; the product keeps 0.8 (no retuning in this task).

- **B5 saved choice (`artifacts/eval/b5_threshold.json`):** {"threshold": 0.8, "template_n": 20, "window_days": 3, "chosen_on": ["2026-W35", "2026-W36"]}


# Part C - Fixed settings (not tuned)
Value and location as written in the code; reason = the code comment on or above the line, else the first THESIS_STATUS.md line that names it, else NOT FOUND.

| setting | value | file:line | reason | reason source |
|---|---|---|---|---|
| GAP | `3` | configs/protocol.yaml:4 | window ends this many days before the reference date / checked: result barely moves, see sensitivity_fixed_settings.md | inline comment |
| STABLE_TREES | `2000` | configs/model.yaml:10 | P12: more trees only average away split randomness (retrain-noise SD 0.005 -> 0.002, same mean AUC). Production only; tuning studies keep their grids (they set ORION_IGNORE_TUNED and compare like with like). | comment above |
| ALERT_CAPACITY | `[!tuple [High, 10], !tuple [Elevated, 50]]` | configs/serving.yaml:6 | P2 (decision D2): product tiers are alert budgets - the top N new early warnings a day the team can review - because probability cut-offs left Critical empty and read ~100x too high for the fleet. Cumulative ranks among devices with no open or recent ticket; budgets from the T18 capacity curve (10 a day: sample precision 0.50). | comment above |
| RECENT_TICKET_DAYS | `14` | configs/serving.yaml:12 | V6 known-problem window: any ticket opened in this many calendar days up to and including the scoring day. / checked: matters, see sensitivity_fixed_settings.md | comment above |
| EXCLUDE_VIRTUAL | `true` | configs/protocol.yaml:18 | D10: virtual machines (devices.is_virtual == "Yes", ~7% of the fleet sample) have no physical hardware to fail; they are dropped from the telemetry store, so they are never trained on, scored or alerted. | comment above |
| OTHER_TICKETS_AS_NEGATIVES | `true` | configs/protocol.yaml:22 | D11: devices whose ticket is not device-health are negatives of the device-health model (with the clean controls), so it learns "device-health vs other ticket" too. A device that ever has a device-health ticket is referenced at its first device-health ticket. In fleet weighting they stand for themselves (all are included). | comment above |
| LABEL_END | `"2026-09-13"` | configs/protocol.yaml:11 | (overridden by tuned_params.json window.min_coverage) Tickets after this day are not used as labels. SNOW W38-W41 were pulled later (10 Oct); telemetry and tickets after 13 Sep are used only for scoring and for testing the frozen model on new weeks (M5). | comment above |
| RANDOM_STATE | `42` | configs/protocol.yaml:2 | Evaluation protocol: seed, telemetry window, label cut-off and the weeks used to select and to test. / checked: result barely moves, see sensitivity_fixed_settings.md | comment above |
| SEED (tie-break, bootstraps) | `from orion_ew.common.config import RANDOM_STATE as SEED` | src/orion_ew/evaluation/evaluation.py:64 | NOT FOUND | - |
| Drain3 settings | `cfg.drain_sim_th, cfg.drain_depth, cfg.profiling_enabled = 0.5, 4, False` | src/orion_ew/features/logs.py:152 | NOT FOUND / checked: result barely moves, see sensitivity_fixed_settings.md | - |
| S2 window / sequence settings | `7` | configs/research.yaml:7 | NOT FOUND | - |
| S2 PCA | `pca = PCA(n_components=min(10, z.shape[1] - 1), random_state=C.RANDOM_STATE).fit(z[is_fit]` | research/rq1_log_anomaly/log_anomaly.py:267 | NOT FOUND / checked: result barely moves, see sensitivity_fixed_settings.md | - |
| S2 Isolation Forest | `dd["iforest"] = -IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(z[is_f` | research/rq1_log_anomaly/log_anomaly.py:269 | NOT FOUND / checked: result barely moves, see sensitivity_fixed_settings.md | - |
| S2 LOF | `dd["lof"] = -LocalOutlierFactor(n_neighbors=35, novelty=True).fit(z[sub]).score_samples(z)` | research/rq1_log_anomaly/log_anomaly.py:272 | NOT FOUND / checked: result barely moves, see sensitivity_fixed_settings.md | - |
| S2 LSTM settings | `{"emb": 16, "hidden": 64, "layers": 1, "epochs": 3, "lr": 3e-3, "batch": 1024, "context": ` | research/rq1_log_anomaly/log_anomaly.py:43 | NOT FOUND | - |
| B3 LSTM grid | `` | configs/research.yaml:25 | NOT FOUND / checked: result barely moves, see sensitivity_fixed_settings.md | - |
| B3 training budget | `300_000, 1024, 3e-3, 5000, LA.TOPG` | research/rq1_log_anomaly/log_lstm_grid.py:43 | NOT FOUND | - |
| B1 CUSUM | `7` | configs/research.yaml:41 | NOT FOUND | - |
| B1 Isolation Forest | `self.ifo = IsolationForest(n_estimators=300, random_state=C.RANDOM_STATE).fit(Z)` | research/rq2_fusion/metric_anomaly.py:50 | NOT FOUND | - |
| B1 PCA | `self.pca = PCA(n_components=0.9, random_state=C.RANDOM_STATE).fit(Z)` | research/rq2_fusion/metric_anomaly.py:51 | NOT FOUND | - |
| S3 template filter | `{MIN_TEMPLATE_DEVICES: 20}` | configs/research.yaml:39 | NOT FOUND | - |
| S4 minimum support | `20` | configs/research.yaml:59 | NOT FOUND | - |
| B4 FDR / bundle / link settings | `{FDR: 0.05, JACCARD: 0.9, LINK_DAYS: 3, TOP_SHARE: 0.05, B4_HEAD: '` | configs/research.yaml:63 | # Multiple testing, device-type adjustment | inline comment |
| Embedding model (S5) | `tickets` | configs/ticketside.yaml:14 | NOT FOUND / not checked: no other embedding model available offline, see sensitivity_fixed_settings.md | - |
| Embedding model (T34) | `sentence-transformers/all-MiniLM-L6-v2` | configs/evaluation.yaml:79 | NOT FOUND | - |
| Leader-clustering window and thresholds | `3` | configs/ticketside.yaml:23 | ...o 3 days before = 28 days.** The window is 21 to 3 days before the reference date, both ends kept = **19 days** (new `C.WINDOW_DAYS`). S3/F5 log features and the KG log-template links used 18 days (left end dropped); now 19. Model card, monitoring, S3, B1, B8, Device 360 ("last 4 weeks" -> scoring w... / checked: result barely moves, see sensitivity_fixed_settings.md | THESIS_STATUS.md |
| B5 thresholds / template size | `!tuple [0.8, 0.85, 0.9, 0.95]` | configs/ticketside.yaml:6 | NOT FOUND / checked: matters, see sensitivity_fixed_settings.md | - |
| Root-cause telemetry RF (study 7 fixed) | `` | configs/selection.yaml:38 | NOT FOUND | - |
| Root-cause prior blends (study 7) | `[0.2, 0.4, 0.6]` | configs/selection.yaml:41 | NOT FOUND | - |

**Class weights.** The production predictor's `class_weight` is tuned in study 2 (now `balanced`). Fixed `balanced` class weights in code outside the study-2 grid:

| file:line | code |
|---|---|
| configs/model.yaml:7 | `clf__class_weight: balanced}` |
| configs/model.yaml:14 | `clf__class_weight: balanced}` |
| configs/selection.yaml:13 | `params: {clf__n_estimators: 400, clf__max_depth: 20, clf__max_features: sqrt, clf__min_samples_leaf: 5, clf__class_weight: balanced}` |
| configs/selection.yaml:40 | `params: {min_samples_leaf: 5, class_weight: balanced, max_depth: null}` |
| src/orion_ew/evaluation/baselines.py:24 | `LogisticRegression(max_iter=3000, class_weight="balanced"))` |
| src/orion_ew/explain/memory.py:179 | `rf = RandomForestClassifier(n_estimators=200, min_samples_leaf=5, class_weight="balanced",` |
| src/orion_ew/explain/memory.py:217 | `self.rf = RandomForestClassifier(n_estimators=200, min_samples_leaf=self.leaf, class_weight="balanced",` |
| src/orion_ew/explain/memory.py:342 | `self.m = (LogisticRegression(max_iter=3000, C=1.0, class_weight="balanced") if self.model == "LogReg"` |
| src/orion_ew/selection/root_cause.py:57 | `{"kind": "tel_classifier", "family": "Logistic Regression", "params": {"C": 0.1, "class_weight": "balanced"}},` |

# Part D - Reproducibility
- **Library versions (this machine, read when this register was built; the v4 tuning ran in this environment):**

| package | version |
|---|---|
| python | 3.13.2 |
| scikit-learn | 1.5.2 |
| numpy | 2.1.3 |
| pandas | 2.3.0 |
| scipy | 1.15.3 |
| drain3 | 0.9.11 |
| torch | 2.7.1 |
| sentence-transformers | 3.3.1 |
| qdrant-client | 1.12.1 |
- **Versions at the 10 Oct run:** NOT FOUND (not recorded). From now on every tuning run saves them in `_run.json`.
- **Seeds:** `config.RANDOM_STATE = 42` (all models, folds, bootstraps, samples); `evaluation.SEED` for random tie-breaks (see Part C); study 3 tuning sample drawn with RANDOM_STATE; the fresh-control sample (Tier 3) uses the BigQuery fingerprint seed 'orion-v4-fresh' (data, not modelling).

**Run time per tuning study (seconds):**

| study | v4 (12 Oct) | 10 Oct |
|---|---|---|
| windows | 33 | NOT FOUND |
| predictor | 658 | NOT FOUND |
| onset | 21 | NOT FOUND |
| profile | 7 | NOT FOUND |
| text | 47 | NOT FOUND |
| kg | 5 | NOT FOUND |
| fusion | 17 | NOT FOUND |
| root_cause | 531 | NOT FOUND |
| calibration | 20 | NOT FOUND |
| significance | 228 | NOT FOUND |
| final | 7 | NOT FOUND |

**Run time per family (seconds, saved in the study JSON):**

| run | study | family | seconds |
|---|---|---|---|
| 10 Oct | 2_predictor | Baseline (most frequent) | 1.7000 |
| 10 Oct | 2_predictor | Gaussian NB | 1.5000 |
| 10 Oct | 2_predictor | Logistic Regression | 94.1000 |
| 10 Oct | 2_predictor | Linear SVM | 5.8000 |
| 10 Oct | 2_predictor | SGD | 7.7000 |
| 10 Oct | 2_predictor | K-Nearest Neighbors | 5.6000 |
| 10 Oct | 2_predictor | Decision Tree | 2.7000 |
| 10 Oct | 2_predictor | Random Forest | 63.9000 |
| 10 Oct | 2_predictor | Extra Trees | 6.1000 |
| 10 Oct | 2_predictor | Hist Gradient Boosting | 20.3000 |
| 10 Oct | 3_text | Logistic Regression | 22.9000 |
| 10 Oct | 3_text | Linear SVM | 16.1000 |
| 10 Oct | 3_text | SGD | 14.0000 |
| 10 Oct | 3_text | Multinomial NB | 8.3000 |
| 10 Oct | 3_text | Complement NB | 6.6000 |
| 10 Oct | 3_text | Ridge | 15.3000 |
| 10 Oct | 3_text | Passive Aggressive | 9.6000 |
| v4 | 2_predictor | Baseline (most frequent) | 2.0000 |
| v4 | 2_predictor | Gaussian NB | 2.0000 |
| v4 | 2_predictor | Logistic Regression | 472.4000 |
| v4 | 2_predictor | Linear SVM | 64.3000 |
| v4 | 2_predictor | SGD | 19.4000 |
| v4 | 2_predictor | K-Nearest Neighbors | 6.7000 |
| v4 | 2_predictor | Decision Tree | 2.7000 |
| v4 | 2_predictor | Random Forest | 60.2000 |
| v4 | 2_predictor | Extra Trees | 6.1000 |
| v4 | 2_predictor | Hist Gradient Boosting | 22.0000 |
| v4 | 3_text | Logistic Regression | 11.7000 |
| v4 | 3_text | Linear SVM | 8.0000 |
| v4 | 3_text | SGD | 6.5000 |
| v4 | 3_text | Multinomial NB | 4.6000 |
| v4 | 3_text | Complement NB | 3.5000 |
| v4 | 3_text | Ridge | 4.3000 |
| v4 | 3_text | Passive Aggressive | 6.0000 |

**Run time per research report (v4 rerun, seconds; 10 Oct NOT FOUND):**

| step | seconds |
|---|---|
| regen_fix | 73 |
| s2_anomaly | 1,228 |
| s3_fusion | 69 |
| m5 | 149 |
| s3_prosp | 117 |
| s4_kg | 121 |
| s4_examples | 32 |
| kg_stats | 32 |
| s5_vectordb | 478 |
| s5_threshold | 139 |
| retrieval | 177 |
| m1 | 392 |
| m3 | 99 |
| f6_fleet | 35 |
| m8 | 2 |
| d10_d11 | 41 |
| b1_metric | 449 |
| b5_dup | 65 |
| b8_outcomes | 109 |
| text_eval | 136 |
| b3_lstm_full | 9,649 |

# Files read

- `artifacts/training_set.parquet`
- `docs/full_report/A01_architecture_and_data.md`
- `artifacts/incidents.parquet`
- `outputs/tuning/runs/2026-10-10/1_windows_results.json`
- `outputs/tuning/runs/2026-10-10/1_windows_summary.txt`
- `outputs/tuning/runs/2026-10-10/11_significance_results.json`
- `outputs/tuning/runs/2026-10-12/1_windows_results.json`
- `outputs/tuning/runs/2026-10-12/1_windows_summary.txt`
- `outputs/tuning/runs/2026-10-12/11_significance_results.json`
- `outputs/tuning/runs/2026-10-10/2_predictor_results.json`
- `outputs/tuning/runs/2026-10-10/2_predictor_summary.txt`
- `outputs/tuning/runs/2026-10-12/2_predictor_results.json`
- `outputs/tuning/runs/2026-10-12/2_predictor_summary.txt`
- `outputs/tuning/runs/2026-10-10/9_onset_results.json`
- `outputs/tuning/runs/2026-10-10/9_onset_summary.txt`
- `outputs/tuning/runs/2026-10-12/9_onset_results.json`
- `outputs/tuning/runs/2026-10-12/9_onset_summary.txt`
- `outputs/tuning/runs/2026-10-10/10_profile_results.json`
- `outputs/tuning/runs/2026-10-10/10_profile_summary.txt`
- `outputs/tuning/runs/2026-10-12/10_profile_results.json`
- `outputs/tuning/runs/2026-10-12/10_profile_summary.txt`
- `outputs/tuning/runs/2026-10-10/8_calibration_results.json`
- `outputs/tuning/runs/2026-10-10/8_calibration_summary.txt`
- `outputs/tuning/runs/2026-10-12/8_calibration_results.json`
- `outputs/tuning/runs/2026-10-12/8_calibration_summary.txt`
- `outputs/tuning/runs/2026-10-10/3_text_results.json`
- `outputs/tuning/runs/2026-10-10/3_text_summary.txt`
- `outputs/tuning/runs/2026-10-12/3_text_results.json`
- `outputs/tuning/runs/2026-10-12/3_text_summary.txt`
- `outputs/tuning/runs/2026-10-10/5_fusion_results.json`
- `outputs/tuning/runs/2026-10-10/5_fusion_summary.txt`
- `outputs/tuning/runs/2026-10-12/5_fusion_results.json`
- `outputs/tuning/runs/2026-10-12/5_fusion_summary.txt`
- `outputs/tuning/runs/2026-10-10/7_root_cause_results.json`
- `outputs/tuning/runs/2026-10-10/7_root_cause_summary.txt`
- `outputs/tuning/runs/2026-10-12/7_root_cause_results.json`
- `outputs/tuning/runs/2026-10-12/7_root_cause_summary.txt`
- `outputs/tuning/runs/2026-10-10/4_kg_results.json`
- `outputs/tuning/runs/2026-10-10/4_kg_summary.txt`
- `outputs/tuning/runs/2026-10-12/4_kg_results.json`
- `outputs/tuning/runs/2026-10-12/4_kg_summary.txt`
- `outputs/tuning/runs/2026-10-10/6_final_summary.txt`
- `outputs/tuning/runs/2026-10-12/6_final_summary.txt`
- `outputs/tuning/runs/2026-10-10/11_significance_summary.txt`
- `outputs/tuning/runs/2026-10-12/11_significance_summary.txt`
- `src/orion_ew/features/logs.py`
- `configs/features.yaml`
- `outputs/thesis/results_pre_v4/s1_log_templates.md`
- `outputs/thesis/results/s1_log_templates.md`
- `research/rq1_log_anomaly/log_anomaly.py`
- `configs/research.yaml`
- `research/rq1_log_anomaly/log_lstm_grid.py`
- `outputs/thesis/results_pre_v4/s2_log_anomaly.md`
- `outputs/thesis/results/s2_log_anomaly.md`
- `outputs/thesis/results_pre_v4/s2_b3_sections.md`
- `outputs/thesis/results/s2_b3_sections.md`
- `artifacts/eval/b3_lstm_grid.json`
- `research/rq2_fusion/metric_anomaly.py`
- `outputs/thesis/results_pre_v4/b1_anomaly_fusion.md`
- `outputs/thesis/results/b1_anomaly_fusion.md`
- `research/rq2_fusion/log_fusion.py`
- `outputs/thesis/results_pre_v4/s3_fusion.md`
- `outputs/thesis/results/s3_fusion.md`
- `research/rq3_knowledge_graph/kg_stats.py`
- `research/rq3_knowledge_graph/kg_impact.py`
- `outputs/thesis/results_pre_v4/b4_kg_stats.md`
- `outputs/thesis/results/b4_kg_stats.md`
- `src/orion_ew/ticketside/vectordb.py`
- `configs/ticketside.yaml`
- `outputs/thesis/results_pre_v4/grouping.md`
- `outputs/thesis/results/grouping.md`
- `outputs/thesis/results_pre_v4/retrieval.md`
- `outputs/thesis/results/retrieval.md`
- `src/orion_ew/ticketside/duplicates.py`
- `outputs/thesis/results_pre_v4/grouping_duplicates.md`
- `outputs/thesis/results/grouping_duplicates.md`
- `outputs/thesis/results_pre_v4/grouping_threshold.md`
- `outputs/thesis/results/grouping_threshold.md`
- `artifacts/eval/b5_threshold.json`
- `src/orion_ew/common/config.py`
- `configs/bigquery.yaml`
- `configs/data.yaml`
- `configs/evaluation.yaml`
- `configs/explain.yaml`
- `configs/fleet.yaml`
- `configs/labels.yaml`
- `configs/local.yaml`
- `configs/model.yaml`
- `configs/monitoring.yaml`
- `configs/paths.yaml`
- `configs/privacy.yaml`
- `configs/protocol.yaml`
- `configs/scripts.yaml`
- `configs/selection.yaml`
- `configs/servicenow.yaml`
- `configs/serving.yaml`
- `src/orion_ew/evaluation/evaluation.py`
- `THESIS_STATUS.md`
- `src/orion_ew/evaluation/retrieval_eval.py`
- `src/orion_ew/selection/root_cause.py`
- `configs/splits.yaml`
- `research/__init__.py`
- `research/rq1_log_anomaly/__init__.py`
- `research/rq2_fusion/__init__.py`
- `research/rq3_knowledge_graph/__init__.py`
- `research/rq3_knowledge_graph/kg_eval.py`
- `research/rq3_knowledge_graph/kg_examples.py`
- `src/orion_ew/__init__.py`
- `src/orion_ew/_legacy.py`
- `src/orion_ew/common/__init__.py`
- `src/orion_ew/common/anonymise.py`
- `src/orion_ew/common/privacy.py`
- `src/orion_ew/common/textmask.py`
- `src/orion_ew/data/__init__.py`
- `src/orion_ew/data/acquire.py`
- `src/orion_ew/data/ingest.py`
- `src/orion_ew/data/store.py`
- `src/orion_ew/evaluation/__init__.py`
- `src/orion_ew/evaluation/ablation.py`
- `src/orion_ew/evaluation/backtest.py`
- `src/orion_ew/evaluation/baselines.py`
- `src/orion_ew/evaluation/beyond_type.py`
- `src/orion_ew/evaluation/error_analysis.py`
- `src/orion_ew/evaluation/feedback_sim.py`
- `src/orion_ew/evaluation/fleet_new_weeks.py`
- `src/orion_ew/evaluation/frozen_eval.py`
- `src/orion_ew/evaluation/linkability.py`
- `src/orion_ew/evaluation/model_card.py`
- `src/orion_ew/evaluation/outcomes.py`
- `src/orion_ew/evaluation/reports.py`
- `src/orion_ew/evaluation/root_cause_eval.py`
- `src/orion_ew/evaluation/text_eval.py`
- `src/orion_ew/explain/__init__.py`
- `src/orion_ew/explain/graph.py`
- `src/orion_ew/explain/importance.py`
- `src/orion_ew/explain/memory.py`
- `src/orion_ew/explain/shapley.py`
- `src/orion_ew/features/__init__.py`
- `src/orion_ew/features/features.py`
- `src/orion_ew/features/groups.py`
- `src/orion_ew/features/v5_dataset.py`
- `src/orion_ew/labels/__init__.py`
- `src/orion_ew/labels/labels.py`
- `src/orion_ew/labels/labels_v5.py`
- `src/orion_ew/models/__init__.py`
- `src/orion_ew/models/calibration.py`
- `src/orion_ew/models/issue_type.py`
- `src/orion_ew/models/model.py`
- `src/orion_ew/monitoring/__init__.py`
- `src/orion_ew/monitoring/monitoring.py`
- `src/orion_ew/selection/__init__.py`
- `src/orion_ew/selection/calibration.py`
- `src/orion_ew/selection/common.py`
- `src/orion_ew/selection/final.py`
- `src/orion_ew/selection/fusion_study.py`
- `src/orion_ew/selection/kg.py`
- `src/orion_ew/selection/onset.py`
- `src/orion_ew/selection/predictor.py`
- `src/orion_ew/selection/profile.py`
- `src/orion_ew/selection/runner.py`
- `src/orion_ew/selection/significance.py`
- `src/orion_ew/selection/splits.py`
- `src/orion_ew/selection/text.py`
- `src/orion_ew/selection/windows.py`
- `src/orion_ew/serving/__init__.py`
- `src/orion_ew/serving/api.py`
- `src/orion_ew/serving/feedback.py`
- `src/orion_ew/serving/pipeline.py`
- `src/orion_ew/serving/predict.py`
- `src/orion_ew/serving/version.py`
- `src/orion_ew/ticketside/__init__.py`
- `src/orion_ew/ticketside/fusion.py`
- `src/orion_ew/ticketside/triage.py`
- `outputs/logs/v4_tuning.log`
- `outputs/logs/v4_reports/_summary.txt`

Privacy scan of this file: 0 hostname matches, 0 serial matches, 0 ticket-number matches.
