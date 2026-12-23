# Settings tried and chosen, v5.1 run and v5.3 contests: store PCs only (for mentor review)

Served model: v5.3 = v5.1's tuned settings + missing readings count as missing (sections 15-17).

v5.1 = v5's protocol on PCs pulled independently of their labels (no new_pcs / text_pcs; docs/RESULTS_v5.md). The v5 (all-PC) page is `docs/old/MENTOR_SETTINGS_v5.md`.

Copied from saved results only; nothing was rerun. Tuning run: `outputs/tuning_v5.1/runs/2026-10-23` (v5 forward folds: train W35 -> validate W36, W35-W36 -> W37, W35-W37 -> W38, W35-W38 -> W39; score = mean over the 4 validation weeks; the locked test W40-W41 and the live check W42-W43 are never used to choose). The v4 page (W35 <-> W36 folds, W37 held back) is `docs/old/MENTOR_SETTINGS_v4.md`. **NOT FOUND** = not saved.

## 1. History window and minimum days of data (study 1)

| window (days) | minimum days | rows | device health | mean | folds W36 / W37 / W38 / W39 |
|---:|---:|---:|---:|---:|---|
| 30 | 3 | 14,560 | 579 | 0.6487 | 0.6373 / 0.5896 / 0.7105 / 0.6574 |
| 14 | 7 | 13,909 | 571 | 0.6479 | 0.6283 / 0.5955 / 0.7042 / 0.6637 |
| 30 | 7 | 14,233 | 573 | 0.6476 | 0.6432 / 0.5870 / 0.7037 / 0.6566 |
| 14 | 3 | 14,253 | 578 | 0.6455 | 0.6295 / 0.5952 / 0.6909 / 0.6663 |
| 30 | 14 | 13,829 | 561 | 0.6453 | 0.6375 / 0.5891 / 0.7008 / 0.6537 |
| 21 | 7 | 14,063 | 572 | 0.6399 | 0.6146 / 0.5922 / 0.6914 / 0.6616 |
| 21 | 14 | 13,641 | 561 | 0.6388 | 0.6170 / 0.5915 / 0.6898 / 0.6567 |
| 21 | 3 | 14,414 | 579 | 0.6367 | 0.6149 / 0.5862 / 0.6980 / 0.6475 |

Chosen: {'lookback': 30, 'min_coverage': 3}.

## 2. Prediction model: every algorithm and its full grid (study 2)

**Settings tried** (best mean score among settings with each value)

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |
|---|---|---|---|---|
| Baseline (most frequent) | (no settings) | - | - | 0.5000 |
| Gaussian NB | var_smoothing | 1e-06, 1e-09, 1e-08, 1e-07 | 1e-06 | 1e-06: 0.5394; 1e-09: 0.5394; 1e-08: 0.5394; 1e-07: 0.5394 |
| Logistic Regression | C | 0.1, 0.03, 0.3, 1, 100, 30, 3, 10 | 0.1 | 0.1: 0.6282; 0.03: 0.6251; 0.3: 0.6189; 1: 0.6071; 100: 0.6032; 30: 0.6023; 3: 0.6020; 10: 0.6018 |
| Logistic Regression | class_weight | None, balanced | None | None: 0.6282; balanced: 0.6251 |
| Logistic Regression | penalty | l1, l2 | l1 | l1: 0.6282; l2: 0.6208 |
| Linear SVM | C | 0.03, 0.1, 30, 100, 10, 3, 1, 0.3 | 0.03 | 0.03: 0.6041; 0.1: 0.5996; 30: 0.5984; 100: 0.5984; 10: 0.5983; 3: 0.5981; 1: 0.5979; 0.3: 0.5976 |
| Linear SVM | class_weight | balanced, None | balanced | balanced: 0.6041; None: 0.6000 |
| SGD | alpha | 0.01, 0.001, 0.0001, 1e-05 | 0.01 | 0.01: 0.6322; 0.001: 0.5940; 0.0001: 0.5776; 1e-05: 0.5669 |
| SGD | class_weight | None, balanced | None | None: 0.6322; balanced: 0.6187 |
| SGD | loss | hinge, log_loss, modified_huber | hinge | hinge: 0.6322; log_loss: 0.6309; modified_huber: 0.6029 |
| SGD | penalty | elasticnet, l2, l1 | elasticnet | elasticnet: 0.6322; l2: 0.6286; l1: 0.6013 |
| K-Nearest Neighbors | metric | euclidean, manhattan | euclidean | euclidean: 0.6136; manhattan: 0.6107 |
| K-Nearest Neighbors | n_neighbors | 45, 25, 15, 5 | 45 | 45: 0.6136; 25: 0.5881; 15: 0.5727; 5: 0.5412 |
| K-Nearest Neighbors | weights | distance, uniform | distance | distance: 0.6136; uniform: 0.6104 |
| Decision Tree | class_weight | balanced, None | balanced | balanced: 0.6027; None: 0.5839 |
| Decision Tree | criterion | entropy, gini | entropy | entropy: 0.6027; gini: 0.5839 |
| Decision Tree | max_depth | 5, 10, 20, None | 5 | 5: 0.6027; 10: 0.5722; 20: 0.5488; None: 0.5440 |
| Decision Tree | min_samples_leaf | 20, 1, 5 | 20 | 20: 0.6027; 1: 0.6014; 5: 0.6012 |
| Random Forest | class_weight | balanced_subsample, balanced | balanced_subsample | balanced_subsample: 0.6529; balanced: 0.6518 |
| Random Forest | max_depth | 10, 20, None | 10 | 10: 0.6529; 20: 0.6512; None: 0.6498 |
| Random Forest | max_features | sqrt, 0.3 | sqrt | sqrt: 0.6529; 0.3: 0.6472 |
| Random Forest | min_samples_leaf | 5, 1 | 5 | 5: 0.6529; 1: 0.6496 |
| Random Forest | n_estimators | 400, 200 | 400 | 400: 0.6529; 200: 0.6519 |
| Extra Trees | class_weight | balanced, balanced_subsample | balanced | balanced: 0.6535; balanced_subsample: 0.6535 |
| Extra Trees | max_depth | None, 20, 10 | None | None: 0.6535; 20: 0.6434; 10: 0.6392 |
| Extra Trees | min_samples_leaf | 5, 1 | 5 | 5: 0.6535; 1: 0.6351 |
| Extra Trees | n_estimators | 400, 200 | 400 | 400: 0.6535; 200: 0.6530 |
| Hist Gradient Boosting | l2_regularization | 1.0, 0.0 | 1.0 | 1.0: 0.6389; 0.0: 0.6379 |
| Hist Gradient Boosting | learning_rate | 0.03, 0.1, 0.3 | 0.03 | 0.03: 0.6389; 0.1: 0.6298; 0.3: 0.6212 |
| Hist Gradient Boosting | max_depth | 12, 6, None | 12 | 12: 0.6389; 6: 0.6379; None: 0.6376 |
| Hist Gradient Boosting | max_iter | 200, 400 | 200 | 200: 0.6389; 400: 0.6373 |

**Best setting of each algorithm**

| Algorithm | Best setting | Mean of folds | Folds |
|---|---|---:|---|
| Extra Trees | `{"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.6535 | 0.6574 / 0.5889 / 0.7192 / 0.6485 |
| Random Forest | `{"clf__class_weight": "balanced_subsample", "clf__max_depth": 10, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.6529 | 0.6518 / 0.6036 / 0.7057 / 0.6506 |
| Hist Gradient Boosting | `{"clf__l2_regularization": 1.0, "clf__learning_rate": 0.03, "clf__max_depth": 12, "clf__max_iter": 200}` | 0.6389 | 0.6459 / 0.6005 / 0.6704 / 0.6387 |
| SGD | `{"clf__alpha": 0.01, "clf__class_weight": null, "clf__loss": "hinge", "clf__penalty": "elasticnet"}` | 0.6322 | 0.6688 / 0.5803 / 0.6874 / 0.5924 |
| Logistic Regression | `{"clf__C": 0.1, "clf__class_weight": null, "clf__penalty": "l1"}` | 0.6282 | 0.6449 / 0.5782 / 0.6844 / 0.6055 |
| K-Nearest Neighbors | `{"clf__metric": "euclidean", "clf__n_neighbors": 45, "clf__weights": "distance"}` | 0.6136 | 0.6336 / 0.5563 / 0.6558 / 0.6085 |
| Linear SVM | `{"clf__C": 0.03, "clf__class_weight": "balanced"}` | 0.6041 | 0.5800 / 0.5895 / 0.6534 / 0.5935 |
| Decision Tree | `{"clf__class_weight": "balanced", "clf__criterion": "entropy", "clf__max_depth": 5, "clf__min_samples_leaf": 20}` | 0.6027 | 0.5739 / 0.5910 / 0.6152 / 0.6306 |
| Gaussian NB | `{"clf__var_smoothing": 1e-06}` | 0.5394 | 0.4806 / 0.5406 / 0.5779 / 0.5585 |
| Baseline (most frequent) | `{}` | 0.5000 | 0.5000 / 0.5000 / 0.5000 / 0.5000 |

Chosen: `{"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}`.

## 7. Text model: every algorithm and the word settings (study 3)

**Settings tried** (best mean score among settings with each value)

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |
|---|---|---|---|---|
| Logistic Regression | C | 3, 10, 30, 1, 0.3 | 3 | 3: 0.9645; 10: 0.9639; 30: 0.9632; 1: 0.9629; 0.3: 0.9599 |
| Logistic Regression | class_weight | None, balanced | None | None: 0.9645; balanced: 0.9642 |
| Logistic Regression | tfidf min_df | 3, 1 | 3 | 3: 0.9645; 1: 0.9639 |
| Logistic Regression | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9645; [1, 2]: 0.9631 |
| Logistic Regression | tfidf sublinear_tf | True, False | True | True: 0.9645; False: 0.9629 |
| Linear SVM | C | 0.3, 0.1, 1, 3 | 0.3 | 0.3: 0.9647; 0.1: 0.9642; 1: 0.9636; 3: 0.9613 |
| Linear SVM | tfidf min_df | 1, 3 | 1 | 1: 0.9647; 3: 0.9647 |
| Linear SVM | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9647; [1, 2]: 0.9632 |
| Linear SVM | tfidf sublinear_tf | True, False | True | True: 0.9647; False: 0.9632 |
| SGD | alpha | 0.001, 0.0001, 1e-05 | 0.001 | 0.001: 0.9640; 0.0001: 0.9631; 1e-05: 0.9629 |
| SGD | loss | modified_huber, log_loss | modified_huber | modified_huber: 0.9640; log_loss: 0.9631 |
| SGD | tfidf min_df | 3, 1 | 3 | 3: 0.9640; 1: 0.9633 |
| SGD | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9640; [1, 2]: 0.9624 |
| SGD | tfidf sublinear_tf | True, False | True | True: 0.9640; False: 0.9625 |
| Multinomial NB | alpha | 0.1, 0.01, 0.3, 1.0 | 0.1 | 0.1: 0.9615; 0.01: 0.9612; 0.3: 0.9606; 1.0: 0.9590 |
| Multinomial NB | tfidf min_df | 1, 3 | 1 | 1: 0.9615; 3: 0.9609 |
| Multinomial NB | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9615; [1, 2]: 0.9596 |
| Multinomial NB | tfidf sublinear_tf | False, True | False | False: 0.9615; True: 0.9607 |
| Complement NB | alpha | 0.1, 0.3, 1.0 | 0.1 | 0.1: 0.9615; 0.3: 0.9606; 1.0: 0.9590 |
| Complement NB | tfidf min_df | 1, 3 | 1 | 1: 0.9615; 3: 0.9609 |
| Complement NB | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9615; [1, 2]: 0.9593 |
| Complement NB | tfidf sublinear_tf | False, True | False | False: 0.9615; True: 0.9607 |
| Ridge | alpha | 3.0, 1.0, 0.3 | 3.0 | 3.0: 0.9651; 1.0: 0.9649; 0.3: 0.9638 |
| Ridge | tfidf min_df | 3, 1 | 3 | 3: 0.9651; 1: 0.9649 |
| Ridge | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9651; [1, 2]: 0.9628 |
| Ridge | tfidf sublinear_tf | True, False | True | True: 0.9651; False: 0.9637 |
| Passive Aggressive | C | 0.03, 0.01, 0.1 | 0.03 | 0.03: 0.9634; 0.01: 0.9628; 0.1: 0.9614 |
| Passive Aggressive | tfidf min_df | 1, 3 | 1 | 1: 0.9634; 3: 0.9623 |
| Passive Aggressive | tfidf ngram_range | [1, 1], [1, 2] | [1, 1] | [1, 1]: 0.9634; [1, 2]: 0.9619 |
| Passive Aggressive | tfidf sublinear_tf | True, False | True | True: 0.9634; False: 0.9613 |

**Best setting of each algorithm**

| Algorithm | Best setting | Mean of folds | Folds |
|---|---|---:|---|
| Ridge | `{"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}` | 0.9651 | - |
| Linear SVM | `{"clf__C": 0.3, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}` | 0.9647 | - |
| Logistic Regression | `{"clf__C": 3, "clf__class_weight": null, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}` | 0.9645 | - |
| SGD | `{"clf__alpha": 0.001, "clf__loss": "modified_huber", "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}` | 0.9640 | - |
| Passive Aggressive | `{"clf__C": 0.03, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}` | 0.9634 | - |
| Multinomial NB | `{"clf__alpha": 0.1, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": false}` | 0.9615 | - |
| Complement NB | `{"clf__alpha": 0.1, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": false}` | 0.9615 | - |

Chosen: `{"algorithm": "Ridge", "params": {"clf__alpha": 3.0, "tfidf__min_df": 3, "tfidf__ngram_range": [1, 1], "tfidf__sublinear_tf": true}}`.

## 3a. Onset features (study 9)

Decision: `{"onset": false}`

| set | fold0_auc | fold0_ap | fold0_p25 | fold1_auc | fold1_ap | fold1_p25 | fold2_auc |
|---|---|---|---|---|---|---|---|
| Base (135) | 0.7143 | 0.2030 | 0.2400 | 0.6905 | 0.1858 | 0.2400 | 0.7925 |
| Base + onset (150) | 0.7042 | 0.1915 | 0.2800 | 0.6846 | 0.1827 | 0.2800 | 0.7917 |
| Onset only (15) | 0.5662 | 0.1185 | 0.2000 | 0.5974 | 0.1267 | 0.2400 | 0.6282 |

Full record: `outputs/tuning_v5.1/runs/2026-10-23/9_onset_results.json` and `9_onset_summary.txt`.

## 3b. Device profile (study 10)

Decision: `{"profile": false}`

| set | fold0_auc | fold0_ap | fold0_p25 | fold1_auc | fold1_ap | fold1_p25 | fold2_auc |
|---|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6574 | 0.0587 | 0.0400 | 0.5889 | 0.0658 | 0.0400 | 0.7192 |
| Telemetry + profile (139) | 0.6639 | 0.0607 | 0.0400 | 0.6047 | 0.0709 | 0.0800 | 0.7242 |
| Profile only (4) | 0.6256 | 0.0551 | 0.0000 | 0.5871 | 0.0576 | 0.0000 | 0.6455 |
| Baseline: hardware-model ticket rate | 0.6190 | 0.0560 | 0.0800 | 0.6035 | 0.0680 | 0.1200 | 0.6942 |

Full record: `outputs/tuning_v5.1/runs/2026-10-23/10_profile_results.json` and `10_profile_summary.txt`.

## 4-5. Calibration and tiers (study 8)

Decision: `{"method": "platt", "tiers": "probability"}`

Full record: `outputs/tuning_v5.1/runs/2026-10-23/8_calibration_results.json` and `8_calibration_summary.txt`.

## 6. Knowledge graph (study 4)

Decision: `{"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring": "lift_log_support", "k": 30}`

| method | symptom_pct | min_support | scoring | k | patterns | avg_symptoms | dev_issue |
|---|---|---|---|---|---|---|---|
| cases | 80 | 30 | - | 30 | 455 | 5.7130 | 0.5391 |
| cases | 80 | 30 | - | 15 | 455 | 5.7130 | 0.5246 |
| pattern | 80 | 15 | wilson | None | 455 | 5.7130 | 0.5244 |
| pattern | 80 | 30 | wilson | None | 455 | 5.7130 | 0.5244 |
| pattern | 80 | 60 | wilson | None | 454 | 5.7130 | 0.5244 |
| pattern | 80 | 15 | lift_log_support | None | 455 | 5.7130 | 0.5244 |
| pattern | 80 | 30 | lift_log_support | None | 455 | 5.7130 | 0.5244 |
| pattern | 80 | 60 | lift_log_support | None | 454 | 5.7130 | 0.5244 |
| pattern | 80 | 30 | lift | None | 455 | 5.7130 | 0.5223 |
| pattern | 80 | 15 | lift | None | 455 | 5.7130 | 0.5223 |
| pattern | 80 | 60 | lift | None | 454 | 5.7130 | 0.5201 |
| cases | 90 | 30 | - | 30 | 445 | 2.9177 | 0.4803 |
| cases | 90 | 30 | - | 15 | 445 | 2.9177 | 0.4636 |
| pattern | 90 | 15 | lift_log_support | None | 454 | 2.9177 | 0.4358 |
| pattern | 90 | 30 | lift_log_support | None | 445 | 2.9177 | 0.4358 |
| pattern | 90 | 30 | wilson | None | 445 | 2.9177 | 0.4358 |
| pattern | 90 | 15 | wilson | None | 454 | 2.9177 | 0.4358 |
| pattern | 90 | 60 | wilson | None | 414 | 2.9177 | 0.4316 |
| pattern | 90 | 60 | lift_log_support | None | 414 | 2.9177 | 0.4294 |
| cases | 80 | 30 | - | 5 | 455 | 5.7130 | 0.4699 |
| pattern | 90 | 60 | lift | None | 414 | 2.9177 | 0.4294 |
| pattern | 90 | 30 | lift | None | 445 | 2.9177 | 0.4380 |
| pattern | 90 | 15 | lift | None | 454 | 2.9177 | 0.4380 |
| cases | 90 | 30 | - | 5 | 445 | 2.9177 | 0.4191 |
| cases | 95 | 30 | - | 15 | 293 | 1.4274 | 0.3336 |
| cases | 95 | 30 | - | 30 | 293 | 1.4274 | 0.3294 |
| cases | 95 | 30 | - | 5 | 293 | 1.4274 | 0.2956 |
| pattern | 95 | 60 | lift | None | 152 | 1.4274 | 0.2850 |
| pattern | 95 | 60 | wilson | None | 152 | 1.4274 | 0.2851 |
| pattern | 95 | 60 | lift_log_support | None | 152 | 1.4274 | 0.2851 |
| pattern | 95 | 15 | lift_log_support | None | 396 | 1.4274 | 0.2872 |
| pattern | 95 | 15 | wilson | None | 396 | 1.4274 | 0.2831 |
| pattern | 95 | 30 | lift_log_support | None | 293 | 1.4274 | 0.2830 |
| pattern | 95 | 30 | wilson | None | 293 | 1.4274 | 0.2810 |
| pattern | 95 | 30 | lift | None | 293 | 1.4274 | 0.2808 |
| pattern | 95 | 15 | lift | None | 396 | 1.4274 | 0.2788 |

Full record: `outputs/tuning_v5.1/runs/2026-10-23/4_kg_results.json` and `4_kg_summary.txt`.

## 8. Text + health scores (study 5)

Decision: `{"method": "Text only (Signal A)", "description": "Text only (Signal A)"}`

Full record: `outputs/tuning_v5.1/runs/2026-10-23/5_fusion_results.json` and `5_fusion_summary.txt`.

## 9-10. Likely fix (study 7)

Decision: `{"mode_c": {"kind": "tel_classifier", "family": "Random Forest", "params": {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": null}, "scope": "device", "extra_groups": ["Performance categories", "System event log", "Disk hygiene / SMART", "Battery", "Driver errors", "Application performance", "Top processes", "Wi-Fi"]}, "mode_b": {"kind": "text_classifier", "family": "Text Logistic Regression", "params": {"C": 3, "class_weight": "balanced"}, "ref_spec": {"sim": "text"}}}`

Full record: `outputs/tuning_v5.1/runs/2026-10-23/7_root_cause_results.json` and `7_root_cause_summary.txt`.

## Tie tests (study 11)

Decision: `null`

Full record: `outputs/tuning_v5.1/runs/2026-10-23/11_significance_results.json` and `11_significance_summary.txt`.

## 13. Add-on input groups (v5.1, 4 forward folds; keep: mean gain >= +0.02 and better on 3 of 4)

| group | tested on | rows | baseline folds | with group folds | mean gain | better | kept |
|---|---|---:|---|---|---:|---:|---|
| health_battery | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6632 / 0.5955 / 0.7129 / 0.6705 | +0.0070 | 3/4 | no |
| health_driver_errors | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6601 / 0.5882 / 0.7108 / 0.6588 | +0.0010 | 2/4 | no |
| health_app_perf | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6487 / 0.5900 / 0.7205 / 0.6513 | -0.0009 | 3/4 | no |
| health_top_process | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6695 / 0.5773 / 0.7246 / 0.6446 | +0.0005 | 2/4 | no |
| eventlog | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6706 / 0.6178 / 0.6440 / 0.6557 | -0.0065 | 3/4 | no |
| health_system_events | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6631 / 0.6003 / 0.7268 / 0.6683 | +0.0111 | 4/4 | no |
| health_smart | covered rows | 10,422 | 0.6500 / 0.5914 / 0.7246 / 0.6722 | 0.6467 / 0.5944 / 0.7201 / 0.6924 | +0.0039 | 2/4 | no |
| health_wifi | covered rows | 10,415 | 0.6439 / 0.5893 / 0.7212 / 0.6681 | 0.6497 / 0.5993 / 0.7139 / 0.6725 | +0.0032 | 3/4 | no |
| static | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6522 / 0.5944 / 0.7234 / 0.6607 | +0.0041 | 3/4 | no |
| profile | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6672 / 0.6082 / 0.7279 / 0.6606 | +0.0125 | 4/4 | no |
| personal | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6725 / 0.6204 / 0.7224 / 0.7017 | +0.0257 | 4/4 | no |
| versions | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6878 / 0.6143 / 0.5478 / 0.6479 | -0.0291 | 2/4 | no |
| network_adapter | all rows | 14,560 | 0.6574 / 0.5889 / 0.7192 / 0.6485 | 0.6421 / 0.5833 / 0.7005 / 0.6454 | -0.0107 | 0/4 | no |
| network_dhcp | covered rows | 10,415 | 0.6439 / 0.5893 / 0.7212 / 0.6681 | 0.6664 / 0.6383 / 0.6791 / 0.7358 | +0.0243 | 3/4 | no |

Combined risk + PC-model rate: risk 0.6574 / 0.5889 / 0.7192 / 0.6485, combined 0.6699 / 0.6041 / 0.7264 / 0.6569, PC-model baseline 0.6202 / 0.6051 / 0.6937 / 0.6383; not kept. Source `runs/2026-10-23_v5.1_addons/addons.json`.

## 14. Duplicate-grouping threshold (templated tickets left out; W35-W39 parent links)

| threshold | candidate pairs | parent pairs found | precision | recall | F1 (W35-W39) |
|---:|---:|---:|---:|---:|---:|
| 0.50 | 10,252,507 | 1269 | 0.00012 | 0.290 | 0.00025 |
| 0.55 | 7,885,352 | 1246 | 0.00016 | 0.285 | 0.00032 |
| 0.60 | 6,073,811 | 1199 | 0.00020 | 0.274 | 0.00039 |
| 0.65 | 4,653,169 | 1083 | 0.00023 | 0.247 | 0.00047 |
| 0.70 | 3,544,180 | 925 | 0.00026 | 0.211 | 0.00052 |
| 0.75 | 2,632,974 | 825 | 0.00031 | 0.188 | 0.00063 |
| 0.80 | 1,905,308 | 735 | 0.00039 | 0.168 | 0.00077 |
| 0.85 | 1,406,406 | 574 | 0.00041 | 0.131 | 0.00081 |
| 0.90 | 925,979 | 405 | 0.00044 | 0.093 | 0.00087 |
| 0.95 | 507,874 | 236 | 0.00046 | 0.054 | 0.00092 |

Best F1 at 0.95, but all F1 < 0.001: no threshold clearly wins, 0.80 kept. W40-W41 at 0.80: {'threshold': 0.8, 'pairs': 643503, 'parent_pairs_found': 308, 'precision': 0.00047863024725603457, 'recall': 0.17579908675799086, 'f1': 0.0009546613354410273}.

## 15. v5.3: window contest with Extra Trees and Random Forest (clean folds, 135 inputs)

Every setting tried; 'missing as missing' = a reading with no value in the window filled from random training PCs that have it (models.estimators.MissingAsMissing).

| window | minimum days | algorithm | missing as missing | rows | device health | mean | folds W36 / W37 / W38 / W39 |
|---:|---:|---|---|---:|---:|---:|---|
| 14 | 3 | Extra Trees | no | 14,253 | 578 | 0.6450 | 0.6317 / 0.5977 / 0.7064 / 0.6442 |
| 14 | 3 | Extra Trees | yes | 14,253 | 578 | 0.6476 | 0.6361 / 0.5985 / 0.7136 / 0.6423 |
| 14 | 3 | Random Forest | no | 14,253 | 578 | 0.6409 | 0.6336 / 0.5982 / 0.6750 / 0.6567 |
| 14 | 3 | Random Forest | yes | 14,253 | 578 | 0.6410 | 0.6312 / 0.5890 / 0.6880 / 0.6556 |
| 14 | 7 | Extra Trees | no | 13,909 | 571 | 0.6476 | 0.6350 / 0.6032 / 0.6930 / 0.6591 |
| 14 | 7 | Extra Trees | yes | 13,909 | 571 | 0.6499 | 0.6351 / 0.6031 / 0.7131 / 0.6484 |
| 14 | 7 | Random Forest | no | 13,909 | 571 | 0.6457 | 0.6325 / 0.6057 / 0.6878 / 0.6568 |
| 14 | 7 | Random Forest | yes | 13,909 | 571 | 0.6442 | 0.6420 / 0.5939 / 0.6826 / 0.6583 |
| 30 | 3 | Extra Trees | no | 14,560 | 579 | 0.6535 | 0.6574 / 0.5889 / 0.7192 / 0.6485 |
| 30 | 3 | Extra Trees | yes | 14,560 | 579 | 0.6566 | 0.6514 / 0.5917 / 0.7209 / 0.6622 |
| 30 | 3 | Random Forest | no | 14,560 | 579 | 0.6518 | 0.6447 / 0.6083 / 0.7004 / 0.6537 |
| 30 | 3 | Random Forest | yes | 14,560 | 579 | 0.6519 | 0.6492 / 0.6049 / 0.7090 / 0.6446 |
| 30 | 7 | Extra Trees | no | 14,233 | 573 | 0.6562 | 0.6592 / 0.5900 / 0.7214 / 0.6543 |
| 30 | 7 | Extra Trees | yes | 14,233 | 573 | 0.6540 | 0.6520 / 0.5869 / 0.7168 / 0.6604 |
| 30 | 7 | Random Forest | no | 14,233 | 573 | 0.6523 | 0.6550 / 0.5997 / 0.6978 / 0.6568 |
| 30 | 7 | Random Forest | yes | 14,233 | 573 | 0.6492 | 0.6529 / 0.5976 / 0.6966 / 0.6498 |
| 45 | 3 | Extra Trees | no | 14,679 | 583 | 0.6466 | 0.6641 / 0.5721 / 0.7186 / 0.6317 |
| 45 | 3 | Extra Trees | yes | 14,679 | 583 | 0.6508 | 0.6609 / 0.5741 / 0.7309 / 0.6372 |
| 45 | 3 | Random Forest | no | 14,679 | 583 | 0.6488 | 0.6480 / 0.5922 / 0.7024 / 0.6524 |
| 45 | 3 | Random Forest | yes | 14,679 | 583 | 0.6468 | 0.6445 / 0.5919 / 0.7025 / 0.6484 |
| 45 | 7 | Extra Trees | no | 14,357 | 574 | 0.6558 | 0.6688 / 0.5776 / 0.7154 / 0.6615 |
| 45 | 7 | Extra Trees | yes | 14,357 | 574 | 0.6560 | 0.6669 / 0.5821 / 0.7181 / 0.6570 |
| 45 | 7 | Random Forest | no | 14,357 | 574 | 0.6526 | 0.6522 / 0.5968 / 0.6938 / 0.6676 |
| 45 | 7 | Random Forest | yes | 14,357 | 574 | 0.6453 | 0.6469 / 0.5873 / 0.6916 / 0.6553 |

Chosen (v5.3): Extra Trees, 30 / 3, missing as missing (0.6566). Algorithm settings: v5.1's tuned Extra Trees (balanced, leaf 5) and v4's Random Forest (depth 10, sqrt, leaf 5, balanced), 400 trees.

## 16. v5.3: leave out the collection-difference readings (cpu_queue, mem_pressure)?

| inputs | mean | folds |
|---|---:|---|
| donor | 0.6566 | 0.6514 / 0.5917 / 0.7209 / 0.6622 |
| donor + drop cpu_queue, mem_pressure | 0.6495 | 0.6449 / 0.5787 / 0.7241 / 0.6501 |

Not left out (lower mean).

## 17. v5.3: unused columns as one add-on group (country, device_role_type, domain)

Baseline folds 0.6574 / 0.5889 / 0.7192 / 0.6485; with the group 0.6625 / 0.6124 / 0.7183 / 0.6718; mean gain +0.0128, better on 3/4; with the sub-pull known +0.0053. Not kept (+0.02 rule).


# Uniform population (v6): the fleet download, retuned (23 Oct, Prompt 11)

Tuning run `outputs/tuning_v6/runs/2026-10-23`. Population: Windows desktops and laptops of the uniform fleet download (one pull, fleet_uniform); every device-health case and >= 50 healthy examples per case per week (`data/examples_v6/`). Same 4 forward folds (validate W36, W37, W38, W39); every candidate with the missing-reading fix. W40-W43 never read. Not frozen or served.

## U1. Window (14 / 30 / 45 days x 3 / 7 days), Random Forest and Extra Trees

| window | minimum days | algorithm | rows | device health | mean | folds W36 / W37 / W38 / W39 |
|---:|---:|---|---:|---:|---:|---|
| 14 | 3 | Extra Trees | 37,980 | 781 | 0.7427 | 0.7071 / 0.7383 / 0.7694 / 0.7559 |
| 14 | 3 | Random Forest | 37,980 | 781 | 0.7395 | 0.6936 / 0.7285 / 0.7644 / 0.7714 |
| 14 | 7 | Extra Trees | 37,340 | 772 | 0.7447 | 0.7049 / 0.7404 / 0.7750 / 0.7585 |
| 14 | 7 | Random Forest | 37,340 | 772 | 0.7401 | 0.6937 / 0.7319 / 0.7632 / 0.7716 |
| 30 | 3 | Extra Trees | 38,828 | 782 | 0.7578 | 0.7427 / 0.7344 / 0.7756 / 0.7785 |
| 30 | 3 | Random Forest | 38,828 | 782 | 0.7558 | 0.7526 / 0.7318 / 0.7623 / 0.7763 |
| 30 | 7 | Extra Trees | 38,184 | 775 | 0.7607 | 0.7450 / 0.7429 / 0.7806 / 0.7742 |
| 30 | 7 | Random Forest | 38,184 | 775 | 0.7539 | 0.7500 / 0.7325 / 0.7610 / 0.7721 |
| 45 | 3 | Extra Trees | 39,242 | 786 | 0.7587 | 0.7427 / 0.7358 / 0.7802 / 0.7762 |
| 45 | 3 | Random Forest | 39,242 | 786 | 0.7603 | 0.7493 / 0.7426 / 0.7603 / 0.7890 |
| 45 | 7 | Extra Trees | 38,588 | 776 | 0.7635 | 0.7540 / 0.7384 / 0.7807 / 0.7810 |
| 45 | 7 | Random Forest | 38,588 | 776 | 0.7594 | 0.7473 / 0.7361 / 0.7636 / 0.7907 |

Chosen: `{"lookback": 45, "min_coverage": 7}`.

## U2. Prediction model: every algorithm and its full grid

**Settings tried** (best mean score among settings with each value)

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |
|---|---|---|---|---|
| Baseline (most frequent) | (no settings) | - | - | 0.5000 |
| Gaussian NB | var_smoothing | 1e-09, 1e-08, 1e-07, 1e-06 | 1e-09 | 1e-09: 0.6467; 1e-08: 0.6467; 1e-07: 0.6467; 1e-06: 0.6467 |
| Logistic Regression | C | 0.1, 0.03, 0.3, 1, 3, 10, 30, 100 | 0.1 | 0.1: 0.7201; 0.03: 0.7198; 0.3: 0.7136; 1: 0.7075; 3: 0.7042; 10: 0.7014; 30: 0.6999; 100: 0.6995 |
| Logistic Regression | class_weight | None, balanced | None | None: 0.7201; balanced: 0.7198 |
| Logistic Regression | penalty | l1, l2 | l1 | l1: 0.7201; l2: 0.7181 |
| Linear SVM | C | 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 | 0.03 | 0.03: 0.7081; 0.1: 0.7059; 0.3: 0.7047; 1: 0.7040; 3: 0.7037; 10: 0.7035; 30: 0.7035; 100: 0.7035 |
| Linear SVM | class_weight | balanced, None | balanced | balanced: 0.7081; None: 0.6923 |
| SGD | alpha | 0.01, 0.001, 0.0001, 1e-05 | 0.01 | 0.01: 0.7192; 0.001: 0.6953; 0.0001: 0.6543; 1e-05: 0.6437 |
| SGD | class_weight | balanced, None | balanced | balanced: 0.7192; None: 0.7132 |
| SGD | loss | log_loss, hinge, modified_huber | log_loss | log_loss: 0.7192; hinge: 0.7173; modified_huber: 0.7132 |
| SGD | penalty | elasticnet, l2, l1 | elasticnet | elasticnet: 0.7192; l2: 0.7173; l1: 0.6813 |
| K-Nearest Neighbors | metric | manhattan, euclidean | manhattan | manhattan: 0.6782; euclidean: 0.6743 |
| K-Nearest Neighbors | n_neighbors | 45, 25, 15, 5 | 45 | 45: 0.6782; 25: 0.6485; 15: 0.6223; 5: 0.5690 |
| K-Nearest Neighbors | weights | distance, uniform | distance | distance: 0.6782; uniform: 0.6770 |
| Decision Tree | class_weight | balanced, None | balanced | balanced: 0.7012; None: 0.6857 |
| Decision Tree | criterion | entropy, gini | entropy | entropy: 0.7012; gini: 0.6946 |
| Decision Tree | max_depth | 5, 10, 20, None | 5 | 5: 0.7012; 10: 0.6474; 20: 0.5902; None: 0.5841 |
| Decision Tree | min_samples_leaf | 20, 5, 1 | 20 | 20: 0.7012; 5: 0.6996; 1: 0.6985 |
| Random Forest | class_weight | balanced, balanced_subsample | balanced | balanced: 0.7638; balanced_subsample: 0.7609 |
| Random Forest | max_depth | None, 20, 10 | None | None: 0.7638; 20: 0.7622; 10: 0.7594 |
| Random Forest | max_features | sqrt, 0.3 | sqrt | sqrt: 0.7638; 0.3: 0.7576 |
| Random Forest | min_samples_leaf | 5, 1 | 5 | 5: 0.7638; 1: 0.7557 |
| Random Forest | n_estimators | 400, 200 | 400 | 400: 0.7638; 200: 0.7588 |
| Extra Trees | class_weight | balanced, balanced_subsample | balanced | balanced: 0.7635; balanced_subsample: 0.7635 |
| Extra Trees | max_depth | None, 10, 20 | None | None: 0.7635; 10: 0.7474; 20: 0.7454 |
| Extra Trees | min_samples_leaf | 5, 1 | 5 | 5: 0.7635; 1: 0.7440 |
| Extra Trees | n_estimators | 400, 200 | 400 | 400: 0.7635; 200: 0.7633 |
| Hist Gradient Boosting | l2_regularization | 0.0, 1.0 | 0.0 | 0.0: 0.7560; 1.0: 0.7558 |
| Hist Gradient Boosting | learning_rate | 0.03, 0.1, 0.3 | 0.03 | 0.03: 0.7560; 0.1: 0.7481; 0.3: 0.7246 |
| Hist Gradient Boosting | max_depth | 12, 6, None | 12 | 12: 0.7560; 6: 0.7558; None: 0.7552 |
| Hist Gradient Boosting | max_iter | 200, 400 | 200 | 200: 0.7560; 400: 0.7518 |
| LightGBM | class_weight | None, balanced | None | None: 0.7604; balanced: 0.7499 |
| LightGBM | learning_rate | 0.03, 0.1 | 0.03 | 0.03: 0.7604; 0.1: 0.7336 |
| LightGBM | min_child_samples | 50, 20 | 50 | 50: 0.7604; 20: 0.7575 |
| LightGBM | n_estimators | 200, 400 | 200 | 200: 0.7604; 400: 0.7497 |
| LightGBM | num_leaves | 15, 31, 63 | 15 | 15: 0.7604; 31: 0.7575; 63: 0.7573 |
| XGBoost | learning_rate | 0.03, 0.1 | 0.03 | 0.03: 0.7622; 0.1: 0.7510 |
| XGBoost | max_depth | 3, 6, 9 | 3 | 3: 0.7622; 6: 0.7604; 9: 0.7594 |
| XGBoost | min_child_weight | 5, 1 | 5 | 5: 0.7622; 1: 0.7604 |
| XGBoost | n_estimators | 200, 400 | 200 | 200: 0.7622; 400: 0.7589 |
| XGBoost | subsample | 0.8, 1.0 | 0.8 | 0.8: 0.7622; 1.0: 0.7604 |

**Best setting of each algorithm**

| Algorithm | settings tried | Best setting | Mean of folds | Folds |
|---|---:|---|---:|---|
| Random Forest | 48 | `{"clf__class_weight": "balanced", "clf__max_depth": null, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.7638 | 0.7380 / 0.7357 / 0.7772 / 0.8043 |
| Extra Trees | 24 | `{"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.7635 | 0.7540 / 0.7384 / 0.7807 / 0.7810 |
| XGBoost | 48 | `{"clf__learning_rate": 0.03, "clf__max_depth": 3, "clf__min_child_weight": 5, "clf__n_estimators": 200, "clf__subsample": 0.8}` | 0.7622 | 0.7430 / 0.7410 / 0.7773 / 0.7874 |
| LightGBM | 48 | `{"clf__class_weight": null, "clf__learning_rate": 0.03, "clf__min_child_samples": 50, "clf__n_estimators": 200, "clf__num_leaves": 15}` | 0.7604 | 0.7363 / 0.7419 / 0.7774 / 0.7861 |
| Hist Gradient Boosting | 36 | `{"clf__l2_regularization": 0.0, "clf__learning_rate": 0.03, "clf__max_depth": 12, "clf__max_iter": 200}` | 0.7560 | 0.7191 / 0.7354 / 0.7879 / 0.7815 |
| Logistic Regression | 32 | `{"clf__C": 0.1, "clf__class_weight": null, "clf__penalty": "l1"}` | 0.7201 | 0.6910 / 0.7034 / 0.7504 / 0.7355 |
| SGD | 72 | `{"clf__alpha": 0.01, "clf__class_weight": "balanced", "clf__loss": "log_loss", "clf__penalty": "elasticnet"}` | 0.7192 | 0.6871 / 0.7070 / 0.7526 / 0.7300 |
| Linear SVM | 16 | `{"clf__C": 0.03, "clf__class_weight": "balanced"}` | 0.7081 | 0.6739 / 0.6956 / 0.7358 / 0.7270 |
| Decision Tree | 48 | `{"clf__class_weight": "balanced", "clf__criterion": "entropy", "clf__max_depth": 5, "clf__min_samples_leaf": 20}` | 0.7012 | 0.6644 / 0.7066 / 0.7026 / 0.7312 |
| K-Nearest Neighbors | 16 | `{"clf__metric": "manhattan", "clf__n_neighbors": 45, "clf__weights": "distance"}` | 0.6782 | 0.6601 / 0.6677 / 0.6788 / 0.7063 |
| Gaussian NB | 4 | `{"clf__var_smoothing": 1e-09}` | 0.6467 | 0.5999 / 0.6461 / 0.6718 / 0.6690 |
| Baseline (most frequent) | 1 | `{}` | 0.5000 | 0.5000 / 0.5000 / 0.5000 / 0.5000 |

Chosen: `{"algorithm": "Random Forest", "params": {"clf__class_weight": "balanced", "clf__max_depth": null, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}, "missing": "donor"}`. Every setting with its fold scores: `outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json`.

## U3. Onset features

Decision: `{"onset": false}`

| set | fold0_auc | fold0_ap | fold0_p25 | fold1_auc | fold1_ap | fold1_p25 | fold2_auc |
|---|---|---|---|---|---|---|---|
| Base (135) | 0.7337 | 0.0556 | 0.1200 | 0.7390 | 0.0762 | 0.1200 | 0.7824 |
| Base + onset (150) | 0.7387 | 0.0580 | 0.1600 | 0.7431 | 0.0764 | 0.1200 | 0.7953 |
| Onset only (15) | 0.6399 | 0.0328 | 0.0800 | 0.6108 | 0.0431 | 0.1200 | 0.6315 |

## U4. Device profile

Decision: `{"profile": false}`

| set | fold0_auc | fold0_ap | fold0_p25 | fold1_auc | fold1_ap | fold1_p25 | fold2_auc |
|---|---|---|---|---|---|---|---|
| Telemetry (135) | 0.7380 | 0.0567 | 0.1200 | 0.7357 | 0.0733 | 0.1200 | 0.7772 |
| Telemetry + profile (139) | 0.7500 | 0.0600 | 0.1200 | 0.7612 | 0.0807 | 0.1200 | 0.8034 |
| Profile only (4) | 0.6678 | 0.0374 | 0.0000 | 0.6897 | 0.0422 | 0.0800 | 0.7504 |
| Baseline: hardware-model ticket rate | 0.6842 | 0.0451 | 0.0400 | 0.7267 | 0.0490 | 0.0400 | 0.7771 |

## U5. Calibration

Decision: `{"method": "logit", "tiers": "cumulative"}`

## U6. Add-on input groups (+0.02 on the mean and better on 3 of 4 weeks; has-data rules)

| group | tested on | rows | baseline folds | with group folds | mean gain | better | kept |
|---|---|---:|---|---|---:|---:|---|
| eventlog | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7391 / 0.7429 / 0.7793 / 0.8140 | +0.0051 | 4/4 | no |
| health_app_perf | covered rows | 5,662 | 0.7130 / 0.6901 / 0.7214 / 0.6652 | 0.7100 / 0.7086 / 0.7309 / 0.7092 | +0.0172 | 3/4 | no |
| health_battery | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7415 / 0.7389 / 0.7879 / 0.8158 | +0.0073 | 4/4 | no |
| health_driver_errors | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7479 / 0.7436 / 0.7712 / 0.7908 | -0.0004 | 2/4 | no |
| health_event_details | covered rows | 5,662 | 0.7130 / 0.6901 / 0.7214 / 0.6652 | 0.7457 / 0.7045 / 0.7336 / 0.6747 | +0.0172 | 4/4 | no |
| health_smart | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7395 / 0.7367 / 0.7821 / 0.8093 | +0.0031 | 4/4 | no |
| health_system_events | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7367 / 0.7358 / 0.7751 / 0.7957 | -0.0030 | 1/4 | no |
| health_top_process | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7487 / 0.7420 / 0.7927 / 0.8093 | +0.0094 | 4/4 | no |
| health_wifi | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7337 / 0.7386 / 0.7716 / 0.8008 | -0.0026 | 1/4 | no |
| network_adapter | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7516 / 0.7385 / 0.7962 / 0.7981 | +0.0073 | 3/4 | no |
| network_dhcp | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7421 / 0.7299 / 0.7927 / 0.7957 | +0.0013 | 2/4 | no |
| profile | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7408 / 0.7443 / 0.7978 / 0.8107 | +0.0096 | 4/4 | no |
| static | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7338 / 0.7314 / 0.7788 / 0.8007 | -0.0026 | 1/4 | no |
| versions | all rows | 38,588 | 0.7380 / 0.7357 / 0.7772 / 0.8043 | 0.7558 / 0.7274 / 0.7999 / 0.8029 | +0.0077 | 2/4 | no |

Risk + PC-model rate: mean gain +0.0129 (4/4), not kept.

## U7. Earlier settings and the PC-model baseline on the v6 folds

| settings | mean | folds |
|---|---:|---|
| v4 settings | 0.7573 | 0.7518 / 0.7343 / 0.7643 / 0.7786 |
| PC-model baseline | 0.7281 | 0.6809 / 0.7267 / 0.7770 / 0.7279 |
| v5.3 settings | 0.7578 | 0.7427 / 0.7344 / 0.7756 / 0.7785 |

## U9. Failure types (fold ROC-AUC per issue type)

| type | cases (validation) | folds | mean |
|---|---:|---|---:|
| disk or storage | 64 | 0.7587 / 0.8756 / 0.9396 / 0.8492 | 0.8558 |
| crash or freeze | 36 | 0.7209 / 0.6991 / 0.7269 / 0.5612 | 0.6771 |
| boot or power | 79 | 0.6301 / 0.5886 / 0.6836 / 0.7396 | 0.6605 |
| slow performance | 100 | 0.7607 / 0.7378 / 0.7539 / 0.8386 | 0.7727 |
| hardware fault | 311 | 0.7466 / 0.7522 / 0.7974 / 0.8319 | 0.7821 |
| PC's own network adapter | 0 | - / - / - / - | - |

Visible (> 0.60): ['Disk / Storage', 'Crash / Freeze', 'Boot / Power', 'Performance / Slowness', 'Hardware Fault']; visible-only model 0.7638 vs standard 0.7638.

## U10. Own-normal z-scores (add-on)

Baseline folds 0.7380 / 0.7357 / 0.7772 / 0.8043; with 0.7354 / 0.7332 / 0.7879 / 0.7985; mean gain -0.0000, better 1/4; not kept.

## U11. PC-model rate as one input (add-on)

Baseline folds 0.7380 / 0.7357 / 0.7772 / 0.8043; with 0.7525 / 0.7488 / 0.7789 / 0.8119; mean gain +0.0092, better 4/4; not kept.

## U12. Survival models (concordance per fold)

| validation week | events | Cox | random survival forest | classifier risk |
|---|---:|---:|---:|---:|
| 2026-W36 | 541 | 0.7106 | 0.7339 | 0.7300 |
| 2026-W37 | 399 | 0.6830 | 0.7464 | 0.7540 |
| 2026-W38 | 222 | 0.7024 | 0.7638 | 0.7713 |
| 2026-W39 | 83 | 0.7330 | 0.8240 | 0.8300 |

Settings: cohorts on the Wednesday of W35-W39: every population PC with >= min days of data, all PCs with a device-health ticket after the day (to 27 Sep) + 6,000 others (weighted); time = days to the first device-health ticket, censored at 27 Sep (21 Oct is after the cut-off: not read); training cohorts censored at the validation day; Cox (lifelines, penalizer 2.0, the standardised non-constant inputs of the 135), random survival forest (scikit-survival 0.23.1, 200 trees, leaf 20), classifier = the fold's Random Forest.

## U13. Alert-list designs (fleet-wide lists on the folds)

| cadence | horizon | size | precision | lift | recall | precision (any ticket) | median warning (days) | false alarms / day |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| daily | 7 | 50 | 0.0133 | 31.6 | 0.0061 | 0.0150 | 3.5 | 49.3 |
| daily | 7 | 100 | 0.0100 | 23.7 | 0.0093 | 0.0117 | 3.0 | 99.0 |
| daily | 7 | 500 | 0.0058 | 13.8 | 0.0325 | 0.0130 | 3.0 | 497.1 |
| daily | 14 | 50 | 0.0167 | 23.2 | 0.0054 | 0.0200 | 4.5 | 49.2 |
| daily | 14 | 100 | 0.0142 | 19.7 | 0.0090 | 0.0183 | 5.0 | 98.6 |
| daily | 14 | 500 | 0.0097 | 13.4 | 0.0352 | 0.0212 | 6.0 | 495.2 |
| daily | 30 | 50 | 0.0167 | 18.0 | 0.0050 | 0.0217 | 4.5 | 49.2 |
| daily | 30 | 100 | 0.0142 | 15.3 | 0.0084 | 0.0192 | 5.0 | 98.6 |
| daily | 30 | 500 | 0.0108 | 11.7 | 0.0340 | 0.0240 | 7.0 | 494.6 |
| weekly (Monday list, kept 7 days) | 7 | 50 | 0.0150 | 32.4 | 0.0059 | 0.0150 | 2.0 | 7.0 |
| weekly (Monday list, kept 7 days) | 7 | 100 | 0.0075 | 16.2 | 0.0059 | 0.0075 | 2.0 | 14.2 |
| weekly (Monday list, kept 7 days) | 7 | 500 | 0.0055 | 11.9 | 0.0236 | 0.0130 | 2.0 | 71.0 |
| weekly (Monday list, kept 7 days) | 14 | 50 | 0.0250 | 30.7 | 0.0062 | 0.0300 | 6.0 | 7.0 |
| weekly (Monday list, kept 7 days) | 14 | 100 | 0.0125 | 15.3 | 0.0062 | 0.0175 | 6.0 | 14.1 |
| weekly (Monday list, kept 7 days) | 14 | 500 | 0.0095 | 11.7 | 0.0274 | 0.0240 | 6.0 | 70.8 |
| weekly (Monday list, kept 7 days) | 30 | 50 | 0.0250 | 22.6 | 0.0057 | 0.0300 | 6.0 | 7.0 |
| weekly (Monday list, kept 7 days) | 30 | 100 | 0.0125 | 11.3 | 0.0057 | 0.0175 | 6.0 | 14.1 |
| weekly (Monday list, kept 7 days) | 30 | 500 | 0.0115 | 10.4 | 0.0269 | 0.0285 | 8.0 | 70.6 |

Chosen: weekly (Monday list, kept 7 days), 50, 14 days (best precision among designs whose median warning is >= 3 days).

## U8. Tiers for a fleet-wide daily list (calibrated on the folds)

Budget {'High': 10, 'Elevated': 50} (configs/serving.yaml ALERT_CAPACITY (cumulative: High = top 10, High + Elevated = top 50 new PCs a day)); calibration logit. Each fold's calibrated model scores every population PC on the Wednesday of its validation week; known problems (any ticket in the last 14 days) use no budget.

| week | day | PCs scored | known problems | High threshold | Elevated threshold | device health in top 10 / top 50 (next days) | horizon | fleet rate |
|---|---|---:|---:|---:|---:|---|---:|---:|
| 2026-W36 | 2026-09-02 | 286,753 | 3,159 | 0.3805 | 0.3122 | 0 / 1 | 14 d | 0.00098 |
| 2026-W37 | 2026-09-09 | 289,271 | 3,723 | 0.2084 | 0.1852 | 0 / 0 | 14 d | 0.00094 |
| 2026-W38 | 2026-09-16 | 289,859 | 3,741 | 0.3097 | 0.2643 | 0 / 0 | 12 d | 0.00062 |
| 2026-W39 | 2026-09-23 | 290,508 | 4,035 | 0.3787 | 0.2913 | 0 / 1 | 5 d | 0.00019 |

Mean thresholds {"High": 0.3193, "Elevated": 0.2632}; range {"High": [0.2084, 0.3805], "Elevated": [0.1852, 0.3122]}. A sample-based estimate (`reports/v6/tiers_sample_estimate.json`) was dropped: the budget is far below the sample's resolution (one sampled healthy example stands for ~100 fleet PCs a day).

