# Issue B round 1: inventory of the current direct-model contests

Read: docs/PLAN.md (4.1, 4.1a, 2.7), docs/DECISIONS.md, docs/parameters/, docs/eda/orion/SUMMARY.md. Settings are counted with `ew.contest.grid.expand_grid` on the contest YAMLs (explicit settings plus grid blocks, duplicates left out).

## 1. Algorithms of the direct-model contest `predictor`

| algorithm (family) | settings | of which Tier 1 | Issue B |
|---|---|---|---|
| dummy_prior | 4 | 1 | not run in this study |
| gaussian_nb | 11 | 4 | not run in this study |
| logistic_regression | 92 | 12 | run in Issue B |
| linear_svm | 36 | 4 | not run in this study |
| sgd | 165 | 8 | not run in this study |
| knn | 72 | 4 | not run in this study |
| decision_tree | 150 | 6 | not run in this study |
| random_forest | 152 | 12 | run in Issue B |
| extra_trees | 135 | 4 | not run in this study |
| hist_gradient_boosting | 113 | 8 | not run in this study |
| lightgbm | 173 | 8 | not run in this study |
| xgboost | 161 | 16 | run in Issue B |
| rbf_svm | 93 | 3 | not run in this study |
| lda | 17 | 3 | not run in this study |
| qda | 11 | 3 | not run in this study |
| bernoulli_nb | 48 | 3 | not run in this study |
| complement_nb | 16 | 3 | not run in this study |
| ridge_classifier | 21 | 3 | not run in this study |
| adaboost | 211 | 3 | not run in this study |
| bagging | 41 | 3 | not run in this study |
| balanced_random_forest | 367 | 3 | not run in this study |
| easy_ensemble | 90 | 3 | not run in this study |
| catboost | 130 | 4 | not run in this study |
| mlp | 79 | 3 | not run in this study |
| voting_ensemble | 7 | 3 | not run in this study |
| stacking_ensemble | 15 | 3 | not run in this study |

Total: 2410 settings in 26 algorithms.

## 2. The other direct-model contests (B on the same frame, studies of B, and B plus detector scores)

| contest | settings | algorithms (settings) |
|---|---|---|
| macs | 3 | random_forest:1, extra_trees:1, xgboost:1 |
| a_plus_b | 26 | dummy_prior:1, gaussian_nb:1, logistic_regression:1, linear_svm:1, sgd:1, knn:1 ... |
| gap | 18 | gap_forest:18 |
| window | 34 | window_forest:34 |
| addons | 58 | addon_forest:58 |
| learning_curve | 12 | curve_forest:12 |
| extras | 21 | extras:21 |
| variants | 3 | B:1, A+B:1, A:1 |

`macs` runs random forest, extra trees and XGBoost; `gap`, `window`, `addons` and `learning_curve` run the reference random forest on varied frames; `a_plus_b` lists the 26 families once each as placeholders; `extras` and `variants` are studies. No algorithm appears there that is not in `predictor`.

## 3. Closest implementation of the three wanted algorithms

| wanted | family in the contest | settings there | implementation |
|---|---|---|---|
| logistic regression | logistic_regression | 92 | scikit-learn LogisticRegression (liblinear, C, penalty, class_weight) |
| random forest | random_forest | 152 | scikit-learn RandomForestClassifier (n_estimators, max_depth, min_samples_leaf, class_weight) |
| gradient boosting | xgboost | 161 | XGBClassifier (learning_rate, max_depth, n_estimators): the grid names of the brief; the other boosting families are hist_gradient_boosting, lightgbm and catboost |

None is missing, so the build goes on. The pipeline of the contest (median imputer, scaler for the linear family, classifier) is reused through `ew.predictor.families.make_classifier`; rule C6 (donor fill) is not used because it is written for the 135 inputs of the old frame (15 readings) and this study has 13 readings.

All other algorithms are listed as 'not run in this study' in a comment block of configs/contests/issue_b.yaml.

## 4. Input groups: availability bias in the Orion EDA

Groups the brief allows: the 13 KEEP telemetry readings, the events table (14 KEEP columns) and the system-events table (35 KEEP columns). Tables the brief excludes: the performance-category columns (all 34 DROP in docs/eda/orion/CAT_COLUMNS_CHECK.md: Windows has no rows 2 May to 20 Sep) and every raw detail table.

| group | share with data, PCs with an issue ticket | share with data, no ticket | A minus C (pp) | Issue B |
|---|---|---|---|---|
| telemetry | 96.0% | 81.6% | +14.4 | kept |
| events table | 96.0% | 81.6% | +14.4 | kept |
| system-events table | 96.2% | 81.8% | +14.3 | kept |
| event_details (raw, ticket-selected pulls) | 79.4% | 17.9% | +61.5 | dropped (not an allowed group) |
| application_performance (raw, ticket-selected pulls) | 79.4% | 17.9% | +61.5 | dropped (not an allowed group) |
| perf_category_detail (raw, ticket-selected pulls) | 53.2% | 4.9% | +48.3 | dropped (not an allowed group) |

The three allowed groups differ by about +14 pp between PCs with and without a ticket, but data is present for 82% of the PCs without a ticket: not 'present mostly for PCs with tickets'. They are kept, and the healthy PCs are matched to each case on the same Saturday and the same number of days with readings (so the difference in days cannot help the model); the gate reports the remaining difference. The three tables whose data exists mostly for ticket-selected PCs (+48 to +62 pp: event_details, application_performance, perf_category_detail) are not allowed inputs and are not used. **No allowed group is dropped.**

## 5. Not used (as the brief says)

Performance-category columns, SMART and battery add-on groups, Orion prediction and target tables (slowness, stability, storage predictions, Tanium targets, remediation), raw detail tables, profile codes, any has-data flag or days-with-readings input.

Issues: target ['Slow / unresponsive', 'Freezing / hanging', 'Crash / blue screen / restart', 'Boot / power', 'Disk space / storage', 'Driver reinstall', 'Wi-Fi', 'Battery / charger']; excluded hardware issues ['Windows OS issue', 'Component failure', 'PC offline', 'Network connectivity', 'PC whole-unit / hardware replacement', 'Monitor / display / screen', 'Memory (RAM)'].

