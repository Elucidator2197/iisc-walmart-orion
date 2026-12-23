# Settings tried and chosen, v5 run (for mentor review)

Copied from saved results only; nothing was rerun. Tuning run: `outputs/tuning_v5/runs/2026-10-23` (v5 forward folds: train W35 -> validate W36, W35-W36 -> W37, W35-W37 -> W38, W35-W38 -> W39; score = mean over the 4 validation weeks; the locked test W40-W41 and the live check W42-W43 are never used to choose). The v4 page (W35 <-> W36 folds, W37 held back) is `docs/old/MENTOR_SETTINGS_v4.md`. **NOT FOUND** = not saved.

## 1. History window and minimum days of data (study 1)

| window (days) | minimum days | rows | device health | mean | folds W36 / W37 / W38 / W39 |
|---:|---:|---:|---:|---:|---|
| 30 | 7 | 15,501 | 907 | 0.6880 | 0.6846 / 0.6425 / 0.7240 / 0.7008 |
| 30 | 14 | 14,934 | 892 | 0.6874 | 0.6829 / 0.6485 / 0.7222 / 0.6962 |
| 30 | 3 | 15,978 | 917 | 0.6868 | 0.6710 / 0.6505 / 0.7221 / 0.7035 |
| 21 | 7 | 15,316 | 906 | 0.6848 | 0.6596 / 0.6578 / 0.7189 / 0.7030 |
| 14 | 3 | 15,644 | 915 | 0.6837 | 0.6713 / 0.6628 / 0.7062 / 0.6946 |
| 21 | 3 | 15,821 | 916 | 0.6833 | 0.6696 / 0.6472 / 0.7134 / 0.7029 |
| 14 | 7 | 15,137 | 903 | 0.6829 | 0.6707 / 0.6546 / 0.7181 / 0.6882 |
| 21 | 14 | 14,722 | 891 | 0.6771 | 0.6562 / 0.6431 / 0.7066 / 0.7025 |

Chosen: {'lookback': 30, 'min_coverage': 7}.

## 2. Prediction model: every algorithm and its full grid (study 2)

**Settings tried** (best mean score among settings with each value)

| Algorithm | Hyperparameter | Values tried | Chosen value | Best mean score per value |
|---|---|---|---|---|
| Baseline (most frequent) | (no settings) | - | - | 0.5000 |
| Gaussian NB | var_smoothing | 1e-06, 1e-09, 1e-08, 1e-07 | 1e-06 | 1e-06: 0.6118; 1e-09: 0.6118; 1e-08: 0.6118; 1e-07: 0.6118 |
| Logistic Regression | C | 0.1, 0.03, 0.3, 1, 3, 10, 100, 30 | 0.1 | 0.1: 0.6791; 0.03: 0.6774; 0.3: 0.6729; 1: 0.6655; 3: 0.6616; 10: 0.6615; 100: 0.6612; 30: 0.6605 |
| Logistic Regression | class_weight | None, balanced | None | None: 0.6791; balanced: 0.6774 |
| Logistic Regression | penalty | l1, l2 | l1 | l1: 0.6791; l2: 0.6748 |
| Linear SVM | C | 0.03, 100, 30, 10, 3, 0.1, 1, 0.3 | 0.03 | 0.03: 0.6646; 100: 0.6643; 30: 0.6643; 10: 0.6640; 3: 0.6634; 0.1: 0.6631; 1: 0.6630; 0.3: 0.6629 |
| Linear SVM | class_weight | balanced, None | balanced | balanced: 0.6646; None: 0.6594 |
| SGD | alpha | 0.01, 0.001, 0.0001, 1e-05 | 0.01 | 0.01: 0.6710; 0.001: 0.6580; 0.0001: 0.6127; 1e-05: 0.6003 |
| SGD | class_weight | balanced, None | balanced | balanced: 0.6710; None: 0.6637 |
| SGD | loss | hinge, log_loss, modified_huber | hinge | hinge: 0.6710; log_loss: 0.6688; modified_huber: 0.6593 |
| SGD | penalty | elasticnet, l2, l1 | elasticnet | elasticnet: 0.6710; l2: 0.6688; l1: 0.6364 |
| K-Nearest Neighbors | metric | manhattan, euclidean | manhattan | manhattan: 0.6531; euclidean: 0.6414 |
| K-Nearest Neighbors | n_neighbors | 45, 25, 15, 5 | 45 | 45: 0.6531; 25: 0.6411; 15: 0.6248; 5: 0.5782 |
| K-Nearest Neighbors | weights | distance, uniform | distance | distance: 0.6531; uniform: 0.6511 |
| Decision Tree | class_weight | balanced, None | balanced | balanced: 0.6313; None: 0.6251 |
| Decision Tree | criterion | entropy, gini | entropy | entropy: 0.6313; gini: 0.6288 |
| Decision Tree | max_depth | 5, 10, None, 20 | 5 | 5: 0.6313; 10: 0.6100; None: 0.5852; 20: 0.5828 |
| Decision Tree | min_samples_leaf | 20, 1, 5 | 20 | 20: 0.6313; 1: 0.6288; 5: 0.6288 |
| Random Forest | class_weight | balanced_subsample, balanced | balanced_subsample | balanced_subsample: 0.6904; balanced: 0.6880 |
| Random Forest | max_depth | 10, 20, None | 10 | 10: 0.6904; 20: 0.6890; None: 0.6869 |
| Random Forest | max_features | sqrt, 0.3 | sqrt | sqrt: 0.6904; 0.3: 0.6842 |
| Random Forest | min_samples_leaf | 5, 1 | 5 | 5: 0.6904; 1: 0.6863 |
| Random Forest | n_estimators | 400, 200 | 400 | 400: 0.6904; 200: 0.6881 |
| Extra Trees | class_weight | balanced, balanced_subsample | balanced | balanced: 0.6935; balanced_subsample: 0.6935 |
| Extra Trees | max_depth | None, 20, 10 | None | None: 0.6935; 20: 0.6905; 10: 0.6834 |
| Extra Trees | min_samples_leaf | 5, 1 | 5 | 5: 0.6935; 1: 0.6822 |
| Extra Trees | n_estimators | 400, 200 | 400 | 400: 0.6935; 200: 0.6885 |
| Hist Gradient Boosting | l2_regularization | 1.0, 0.0 | 1.0 | 1.0: 0.6761; 0.0: 0.6709 |
| Hist Gradient Boosting | learning_rate | 0.03, 0.1, 0.3 | 0.03 | 0.03: 0.6761; 0.1: 0.6670; 0.3: 0.6570 |
| Hist Gradient Boosting | max_depth | 12, None, 6 | 12 | 12: 0.6761; None: 0.6730; 6: 0.6709 |
| Hist Gradient Boosting | max_iter | 200, 400 | 200 | 200: 0.6761; 400: 0.6736 |

**Best setting of each algorithm**

| Algorithm | Best setting | Mean of folds | Folds |
|---|---|---:|---|
| Extra Trees | `{"clf__class_weight": "balanced", "clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.6935 | 0.6982 / 0.6453 / 0.7296 / 0.7009 |
| Random Forest | `{"clf__class_weight": "balanced_subsample", "clf__max_depth": 10, "clf__max_features": "sqrt", "clf__min_samples_leaf": 5, "clf__n_estimators": 400}` | 0.6904 | 0.6869 / 0.6596 / 0.7112 / 0.7040 |
| Logistic Regression | `{"clf__C": 0.1, "clf__class_weight": null, "clf__penalty": "l1"}` | 0.6791 | 0.6742 / 0.6593 / 0.6955 / 0.6874 |
| Hist Gradient Boosting | `{"clf__l2_regularization": 1.0, "clf__learning_rate": 0.03, "clf__max_depth": 12, "clf__max_iter": 200}` | 0.6761 | 0.6559 / 0.6479 / 0.7044 / 0.6960 |
| SGD | `{"clf__alpha": 0.01, "clf__class_weight": "balanced", "clf__loss": "hinge", "clf__penalty": "elasticnet"}` | 0.6710 | 0.6554 / 0.6550 / 0.6928 / 0.6808 |
| Linear SVM | `{"clf__C": 0.03, "clf__class_weight": "balanced"}` | 0.6646 | 0.6339 / 0.6455 / 0.6878 / 0.6910 |
| K-Nearest Neighbors | `{"clf__metric": "manhattan", "clf__n_neighbors": 45, "clf__weights": "distance"}` | 0.6531 | 0.6366 / 0.6298 / 0.6695 / 0.6765 |
| Decision Tree | `{"clf__class_weight": "balanced", "clf__criterion": "entropy", "clf__max_depth": 5, "clf__min_samples_leaf": 20}` | 0.6313 | 0.5745 / 0.6374 / 0.6652 / 0.6481 |
| Gaussian NB | `{"clf__var_smoothing": 1e-06}` | 0.6118 | 0.5974 / 0.6040 / 0.6268 / 0.6188 |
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
| Base (135) | 0.7129 | 0.2880 | 0.4800 | 0.6898 | 0.3057 | 0.5200 | 0.7554 |
| Base + onset (150) | 0.7143 | 0.2823 | 0.5200 | 0.6873 | 0.2968 | 0.4800 | 0.7596 |
| Onset only (15) | 0.5988 | 0.1785 | 0.2400 | 0.6143 | 0.1981 | 0.3200 | 0.6278 |

Full record: `outputs/tuning_v5/runs/2026-10-23/9_onset_results.json` and `9_onset_summary.txt`.

## 3b. Device profile (study 10)

Decision: `{"profile": false}`

| set | fold0_auc | fold0_ap | fold0_p25 | fold1_auc | fold1_ap | fold1_p25 | fold2_auc |
|---|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6982 | 0.1369 | 0.2400 | 0.6453 | 0.1895 | 0.5200 | 0.7296 |
| Telemetry + profile (139) | 0.6951 | 0.1542 | 0.4800 | 0.6563 | 0.1971 | 0.4400 | 0.7275 |
| Profile only (4) | 0.6265 | 0.1083 | 0.3600 | 0.6486 | 0.1371 | 0.2800 | 0.6752 |
| Baseline: hardware-model ticket rate | 0.6402 | 0.1068 | 0.3200 | 0.6552 | 0.1394 | 0.2400 | 0.7043 |

Full record: `outputs/tuning_v5/runs/2026-10-23/10_profile_results.json` and `10_profile_summary.txt`.

## 4-5. Calibration and tiers (study 8)

Decision: `{"method": "platt", "tiers": "probability"}`

Full record: `outputs/tuning_v5/runs/2026-10-23/8_calibration_results.json` and `8_calibration_summary.txt`.

## 6. Knowledge graph (study 4)

Decision: `{"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring": "lift_log_support", "k": 30}`

| method | symptom_pct | min_support | scoring | k | patterns | avg_symptoms | dev_issue |
|---|---|---|---|---|---|---|---|
| cases | 80 | 30 | - | 30 | 455 | 5.7738 | 0.5492 |
| pattern | 80 | 15 | wilson | None | 455 | 5.7738 | 0.5375 |
| pattern | 80 | 30 | wilson | None | 455 | 5.7738 | 0.5375 |
| pattern | 80 | 60 | wilson | None | 453 | 5.7738 | 0.5375 |
| pattern | 80 | 15 | lift | None | 455 | 5.7738 | 0.5346 |
| pattern | 80 | 30 | lift | None | 455 | 5.7738 | 0.5346 |
| pattern | 80 | 15 | lift_log_support | None | 455 | 5.7738 | 0.5375 |
| pattern | 80 | 30 | lift_log_support | None | 455 | 5.7738 | 0.5375 |
| pattern | 80 | 60 | lift_log_support | None | 453 | 5.7738 | 0.5375 |
| pattern | 80 | 60 | lift | None | 453 | 5.7738 | 0.5346 |
| cases | 80 | 30 | - | 15 | 455 | 5.7738 | 0.5293 |
| cases | 90 | 30 | - | 30 | 446 | 2.9616 | 0.4979 |
| cases | 90 | 30 | - | 15 | 446 | 2.9616 | 0.4769 |
| pattern | 90 | 60 | lift_log_support | None | 417 | 2.9616 | 0.4613 |
| pattern | 90 | 30 | lift_log_support | None | 446 | 2.9616 | 0.4570 |
| pattern | 90 | 15 | lift_log_support | None | 454 | 2.9616 | 0.4570 |
| pattern | 90 | 30 | wilson | None | 446 | 2.9616 | 0.4556 |
| pattern | 90 | 15 | wilson | None | 454 | 2.9616 | 0.4556 |
| pattern | 90 | 60 | wilson | None | 417 | 2.9616 | 0.4628 |
| pattern | 90 | 30 | lift | None | 446 | 2.9616 | 0.4525 |
| pattern | 90 | 60 | lift | None | 417 | 2.9616 | 0.4583 |
| pattern | 90 | 15 | lift | None | 454 | 2.9616 | 0.4511 |
| cases | 80 | 30 | - | 5 | 455 | 5.7738 | 0.4617 |
| cases | 90 | 30 | - | 5 | 446 | 2.9616 | 0.4250 |
| cases | 95 | 30 | - | 15 | 309 | 1.4362 | 0.3501 |
| cases | 95 | 30 | - | 30 | 309 | 1.4362 | 0.3630 |
| cases | 95 | 30 | - | 5 | 309 | 1.4362 | 0.3236 |
| pattern | 95 | 60 | wilson | None | 159 | 1.4362 | 0.3297 |
| pattern | 95 | 60 | lift_log_support | None | 159 | 1.4362 | 0.3297 |
| pattern | 95 | 30 | wilson | None | 309 | 1.4362 | 0.3313 |
| pattern | 95 | 15 | wilson | None | 397 | 1.4362 | 0.3313 |
| pattern | 95 | 30 | lift_log_support | None | 309 | 1.4362 | 0.3297 |
| pattern | 95 | 15 | lift_log_support | None | 397 | 1.4362 | 0.3297 |
| pattern | 95 | 60 | lift | None | 159 | 1.4362 | 0.3212 |
| pattern | 95 | 30 | lift | None | 309 | 1.4362 | 0.3212 |
| pattern | 95 | 15 | lift | None | 397 | 1.4362 | 0.3157 |

Full record: `outputs/tuning_v5/runs/2026-10-23/4_kg_results.json` and `4_kg_summary.txt`.

## 8. Text + health scores (study 5)

Decision: `{"method": "Text only (Signal A)", "description": "Text only (Signal A)"}`

Full record: `outputs/tuning_v5/runs/2026-10-23/5_fusion_results.json` and `5_fusion_summary.txt`.

## 9-10. Likely fix (study 7)

Decision: `{"mode_c": {"kind": "tel_classifier", "family": "Random Forest", "params": {"min_samples_leaf": 5, "class_weight": "balanced", "max_depth": null}, "scope": "device", "extra_groups": ["Disk hygiene / SMART"]}, "mode_b": {"kind": "text_classifier", "family": "Text Logistic Regression", "params": {"C": 10, "class_weight": "balanced"}, "ref_hybrid": {"alpha": 0.9, "tel_spec": {"sim": "cosine"}}}}`

Full record: `outputs/tuning_v5/runs/2026-10-23/7_root_cause_results.json` and `7_root_cause_summary.txt`.

## Tie tests (study 11)

Decision: `null`

Full record: `outputs/tuning_v5/runs/2026-10-23/11_significance_results.json` and `11_significance_summary.txt`.

## 13. Add-on input groups (v5, 4 forward folds; keep: mean gain >= +0.02 and better on 3 of 4)

| group | tested on | rows | baseline folds | with group folds | mean gain | better | kept |
|---|---|---:|---|---|---:|---:|---|
| health_app_perf | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6977 / 0.6562 / 0.7207 / 0.6955 | -0.0010 | 1/4 | no |
| health_battery | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6945 / 0.6703 / 0.7313 / 0.7087 | +0.0077 | 3/4 | no |
| health_driver_errors | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6984 / 0.6677 / 0.7265 / 0.7028 | +0.0054 | 3/4 | no |
| health_top_process | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6956 / 0.6555 / 0.7265 / 0.7076 | +0.0028 | 2/4 | no |
| health_smart | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6985 / 0.6603 / 0.7307 / 0.7065 | +0.0055 | 4/4 | no |
| eventlog | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.7116 / 0.6829 / 0.7113 / 0.7022 | +0.0085 | 3/4 | no |
| health_wifi | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6993 / 0.6566 / 0.7280 / 0.7060 | +0.0040 | 3/4 | no |
| health_system_events | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6964 / 0.6672 / 0.7332 / 0.7101 | +0.0082 | 3/4 | no |
| network_adapter | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6889 / 0.6694 / 0.7281 / 0.7027 | +0.0038 | 2/4 | no |
| network_dhcp | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.7149 / 0.6738 / 0.7005 / 0.7071 | +0.0056 | 3/4 | no |
| profile | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6899 / 0.6668 / 0.7338 / 0.7045 | +0.0052 | 3/4 | no |
| static | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.6958 / 0.6605 / 0.7382 / 0.7163 | +0.0092 | 3/4 | no |
| versions | all rows | 15,501 | 0.6982 / 0.6453 / 0.7296 / 0.7009 | 0.7196 / 0.6884 / 0.6268 / 0.6935 | -0.0114 | 2/4 | no |
| personal | covered rows | 14,222 | 0.6516 / 0.5830 / 0.7219 / 0.6604 | 0.6581 / 0.6126 / 0.7187 / 0.6712 | +0.0109 | 3/4 | no |

Combined risk + PC-model rate: risk 0.6982 / 0.6453 / 0.7296 / 0.7009, combined 0.7082 / 0.6623 / 0.7343 / 0.6974, PC-model baseline 0.6392 / 0.6552 / 0.7012 / 0.6449; not kept. Source `runs/2026-10-23_addons/addons.json`.

## 14. Duplicate-grouping threshold (v5, chosen on W35-W39 parent links)

| threshold | precision | recall | F1 (W35-W39) |
|---:|---:|---:|---:|
| 0.50 | 0.000 | 0.163 | 0.000 |
| 0.55 | 0.000 | 0.157 | 0.000 |
| 0.60 | 0.000 | 0.149 | 0.000 |
| 0.65 | 0.000 | 0.134 | 0.000 |
| 0.70 | 0.000 | 0.107 | 0.000 |
| 0.75 | 0.000 | 0.083 | 0.000 |
| 0.80 | 0.000 | 0.069 | 0.000 |
| 0.85 | 0.000 | 0.053 | 0.000 |
| 0.90 | 0.000 | 0.040 | 0.000 |
| 0.95 | 0.000 | 0.025 | 0.000 |

Chosen 0.95; W40-W41 at chosen: {'threshold': 0.95, 'pairs': 646707, 'parent_pairs_found': 245, 'precision': 0.0003788423505544242, 'recall': 0.038389219680350986, 'f1': 0.0007502805896286724}; at 0.80: {'threshold': 0.8, 'pairs': 2785673, 'parent_pairs_found': 712, 'precision': 0.0002555935316169558, 'recall': 0.11156377311187715, 'f1': 0.0005100186063669949}.

