# A03 - Tuning studies (section 9)

Built from the code (`run_tuning.py`, `orion_ew/tuning/`) and the result files in `outputs/tuning/` (read-only,
2026-10-11).

## 9. Tuning studies

**Sources and conventions.**

* All result files in `outputs/tuning/` come from one tuning run on 2026-10-10. The "Generated" stamps go from
  13:33:22 (outputs/tuning/1_windows_summary.txt line 4) to 13:51:44 (outputs/tuning/6_final_summary.txt line 4).
  artifacts/tuned_params.json `generated_at` is `2026-10-10T13:51:44`.
* Run order is the `STUDIES` list in run_tuning.py (module level, lines 31-36): windows (1), predictor (2), onset (9),
  profile (10), text (3), kg (4), fusion (5), root_cause (7), calibration (8), significance (11), final (6). The study
  number is a file prefix, not the run order.
* run_tuning.py line 23 sets `ORION_IGNORE_TUNED=1`, so every study starts from the untuned config defaults. Later
  studies see earlier choices only through `ctx.decisions` (details: docs/full_report/B02_code_tuning.md, "Settings
  note").
* "Development weeks" are 2026-W35 and 2026-W36. The "locked week" (the code calls it "untouched") is 2026-W37
  (outputs/tuning/2_predictor_results.json `dev_weeks`, `test_week`). orion_ew/tuning/common.py:week_split
  (lines 53-57) holds out the latest week. orion_ew/tuning/common.py:blocked_folds (lines 60-63) makes one fold per
  development week (train on the other week).
* Numbers with 4 decimals are either the value printed in the summary file or the JSON value rounded for display.
  Where a decision depends on a small difference, the full JSON value is given.
* "Adoption rule" below means: +0.02 mean gain AND a win on both selection folds. Only some studies use it.
* The code walkthrough with review notes is docs/full_report/B02_code_tuning.md. This section reports the results.

### 9.0 Overview

| # | Name | Module | Decides | Configurations tried | Primary metric | Winner | Adopted? | Runtime (10 Oct run) |
|---|---|---|---|---|---|---|---|---|
| 1 | Telemetry window | orion_ew/tuning/windows.py | lookback days, minimum coverage days | 8 | mean CV ROC-AUC, 2 week folds | 21 d lookback / 14 d coverage | Yes - top score, no margin rule | NOT FOUND |
| 2 | Predictor | orion_ew/tuning/predictor.py | algorithm + hyperparameters | 297 (10 families) | mean CV ROC-AUC, 2 week folds | Extra Trees (balanced, max_depth None, min_samples_leaf 5, 400 trees) | Yes - top score; +0.02 rule exists only for LightGBM/XGBoost (not installed) | total NOT FOUND; per family 1.5 to 94.1 s |
| 3 | Signal A text model | orion_ew/tuning/text.py | text algorithm + TF-IDF settings | 264 (7 families) | mean CV ROC-AUC, 3 template folds | Logistic Regression (C 10, no class weight, min_df 1, ngram (1, 2), sublinear_tf False) | Yes - top score | total NOT FOUND; per family 6.6 to 22.9 s |
| 4 | Knowledge graph | orion_ew/tuning/kg.py | KG method, symptom threshold, support, scoring, k | 36 | mean dev "combined useful accuracy"; tie-break dev KG AUC | cases, p80, k 30 | Yes - top score, no baseline check | NOT FOUND |
| 5 | Signal fusion | orion_ew/tuning/fusion_study.py | how to combine text and telemetry scores | 16 methods (x 25 folds) | mean ROC-AUC over 25 device-grouped folds | Text only (Signal A) | Yes - one-standard-error rule | NOT FOUND |
| 6 | Final check | orion_ew/tuning/final.py | nothing; writes artifacts/tuned_params.json | 2 (previous vs tuned) | locked-week AUC (report only) | Tuned (AUC 0.7084 vs 0.6783) | n/a - no gate | NOT FOUND |
| 7 | Root-cause memory | orion_ew/tuning/root_cause.py | mode C (device causes) and mode B methods; extra tables | 813 (C) + 813 (Cd) + 307 (B); 363 feature-set rows | mean dev macro-F1 with a top-1/top-3 floor | Cd board: RF proximity (leaf 1), k 3, similarity, λ 0.4. B: Text LR C 10 balanced. Extras: Base + System event log, RF, λ 0.2 | B: yes. Cd: board winner replaced by the extra-table winner (+0.02 and every-week rule passed) | 6.0 min |
| 8 | Calibration + tier cut-offs | orion_ew/tuning/calibration.py | calibrator; tier cut-off rule | 8 calibrators; 40 calibrator x cut-off pairs | Q1 dev Brier (1% tie, simplest wins); Q2 dev precision shortfall (+0.01 tie, most flagged wins) | Platt; bootstrap median | Yes - tie rules | 0.2 min |
| 9 | Onset features | orion_ew/tuning/onset.py | onset features on/off | 3 feature sets | mean AUC of 2 directional week folds | Base (135) | Onset NOT adopted - rule failed | 0.3 min |
| 10 | Device profile | orion_ew/tuning/profile.py | profile features on/off | 3 feature sets + 1 reference baseline | mean AUC of 2 directional week folds | Telemetry + profile (139) | Adopted - rule passed | 0.1 min |
| 11 | Significance / ties | orion_ew/tuning/significance.py | nothing; marks statistical ties | top 5 options per study (2 for studies 9 and 10); 10 comparisons | paired bootstrap, 1000 resamples (fusion: corrected t-test) | n/a | n/a | 3.5 min |

Runtime sources: 7_root_cause_summary.txt line 259, 8_calibration_summary.txt line 156, 9_onset_summary.txt line 47,
10_profile_summary.txt line 32, 11_significance_summary.txt line 147; per-family seconds from
2_predictor_results.json and 3_text_results.json `families.*.seconds`. Studies 1-6 do not write a runtime. The
saved logs (outputs/tuning/run.log and outputs/tuning/run_root_cause.log, both 2026-10-04; logs/tuning_profile_run.log,
2026-10-09) belong to earlier runs with different numbers (see Discrepancies), so their times are quoted per study
only as "older run".

### 9.1 Study 1 - Telemetry window

**Question.** How many days of telemetry each device window uses (lookback), and how many days of data a device needs
to be kept (minimum coverage).

**Search space** (orion_ew/tuning/windows.py, module-level `LOOKBACKS` and `MIN_COVERAGES`, lines 10-11;
windows.py:run, lines 17-20).

| Setting | Values tried |
|---|---|
| Lookback (days) | 14, 21, 30 |
| Minimum coverage (days) | 3, 7, 14 |
| Validity rule | skip when coverage > lookback - `C.GAP` (`C.GAP = 3`, orion_ew/config.py line 50). This drops 14 d / 14 d. |
| Fixed model | `E.build_predictor()` with no config = `C.PREDICTOR` default: Random Forest, 400 trees, max_depth 20, max_features sqrt, min_samples_leaf 5, class_weight balanced (orion_ew/config.py lines 148-150; windows.py line 27) |
| Features | `C.FEATURE_COLS` only (windows.py line 24) |

Configurations: 8 (outputs/tuning/1_windows_results.json `rows` has 8 entries; 1_windows_summary.txt line 10).

**Folds and locked week.** windows.py:run lines 21-26. `week_split` removes 2026-W37 before any fit. `blocked_folds`
gives 2 folds: validate on W35 (train on W36) and validate on W36 (train on W35). The locked week is not scored at
all in this study.

**Metric and rule.** Mean ROC-AUC over the 2 folds; AP is recorded. The highest mean wins (windows.py lines 35-37). No
margin, no tie rule, no adoption rule. `cv_auc_std` is the standard deviation of the 2 fold values (line 31).

**Results - all 8 configurations** (1_windows_results.json `rows`, display rounding; same order and values as
1_windows_summary.txt lines 16-24).

| Rank | Lookback | Min cov | Devices | Positives | CV AUC | ± std | CV AP | Fold W35 | Fold W36 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 21 | 14 | 8,522 | 615 | 0.6401 | 0.0070 | 0.1366 | 0.6331 | 0.6470 |
| 2 | 21 | 3 | 8,940 | 635 | 0.6377 | 0.0057 | 0.1386 | 0.6320 | 0.6433 |
| 3 | 21 | 7 | 8,765 | 627 | 0.6333 | 0.0086 | 0.1366 | 0.6247 | 0.6418 |
| 4 | 14 | 7 | 8,676 | 624 | 0.6323 | 0.0142 | 0.1348 | 0.6181 | 0.6465 |
| 5 | 14 | 3 | 8,860 | 633 | 0.6291 | 0.0139 | 0.1324 | 0.6152 | 0.6430 |
| 6 | 30 | 14 | 8,644 | 618 | 0.6284 | 0.0089 | 0.1338 | 0.6195 | 0.6373 |
| 7 | 30 | 7 | 8,868 | 630 | 0.6252 | 0.0124 | 0.1337 | 0.6128 | 0.6377 |
| 8 | 30 | 3 | 9,028 | 641 | 0.6204 | 0.0143 | 0.1315 | 0.6062 | 0.6347 |

**Winner, runner-up, ties.**

* Winner: 21 d / 14 d, `cv_auc` 0.6400687372711668.
* Runner-up: 21 d / 3 d, `cv_auc` 0.6376625741926282.
* Previous product setting 30 d / 7 d: `cv_auc` 0.6252392727453115. The summary prints the gain as +0.0148
  (1_windows_summary.txt lines 28-29).
* Statistical ties (study 11 block, 1_windows_summary.txt lines 30-42): all 4 runners-up are tied with the winner.
  Re-scored on the devices every window keeps, 21 d / 3 d scores 0.6407 against the winner's 0.6401 (diff +0.0006,
  95% CI -0.0099 to +0.0108).
* Each window keeps a different set of devices (8,522 to 9,028), so the leaderboard compares different populations
  (B02, windows.py review note 1).

**Adoption rule.** Not used. The top mean AUC wins with no margin:

```python
    rows.sort(key=lambda r: -r["cv_auc"])
    best = rows[0]
    ctx.decisions["window"] = {"lookback": best["lookback"], "min_coverage": best["min_coverage"]}
    baseline = next(r for r in rows if r["lookback"] == 30 and r["min_coverage"] == 7)
```

(windows.py:run, lines 35-38). For reference only: the gain over 30 d / 7 d (+0.0148) is below 0.02. The winner is
higher on both folds (0.6331167212092879 / 0.6470207533330457 against 0.6128011145205092 / 0.6376774309701139).

**Decision.** 21-day lookback, at least 14 days of data. Reason: highest mean CV AUC. artifacts/tuned_params.json
`window` = `{"lookback": 21, "min_coverage": 14}`, the same as 1_windows_results.json `decision`.

**Runtime.** NOT FOUND for the 10 Oct run (no runtime line in the summary). Older runs: outputs/tuning/run.log line 10
"(windows took 28s)"; logs/tuning_profile_run.log line 10 "(windows took 26s)".

### 9.2 Study 2 - Predictor algorithm and hyperparameters

**Question.** Which algorithm and settings best rank devices that will file a device-health ticket.

**Search space** (orion_ew/estimators.py, module-level `PREDICTOR_FAMILIES`, lines 29-64; `CS` = C grid, line 26;
optional families, lines 67-86). Every value:

| Family | Grid | Combos |
|---|---|---|
| Baseline (most frequent) | none (`DummyClassifier(strategy="prior")`) | 1 |
| Gaussian NB | var_smoothing 1e-9, 1e-8, 1e-7, 1e-6 | 4 |
| Logistic Regression (liblinear) | C 0.03, 0.1, 0.3, 1, 3, 10, 30, 100 x penalty l1, l2 x class_weight balanced, None | 32 |
| Linear SVM | C (same 8) x class_weight balanced, None | 16 |
| SGD | loss log_loss, hinge, modified_huber x alpha 1e-5, 1e-4, 1e-3, 1e-2 x penalty l2, l1, elasticnet x class_weight balanced, None | 72 |
| K-Nearest Neighbors | n_neighbors 5, 15, 25, 45 x weights uniform, distance x metric euclidean, manhattan | 16 |
| Decision Tree | max_depth 5, 10, 20, None x min_samples_leaf 1, 5, 20 x criterion gini, entropy x class_weight balanced, None | 48 |
| Random Forest | n_estimators 200, 400 x max_depth 10, 20, None x min_samples_leaf 1, 5 x max_features sqrt, 0.3 x class_weight balanced, balanced_subsample | 48 |
| Extra Trees | n_estimators 200, 400 x max_depth 10, 20, None x min_samples_leaf 1, 5 x class_weight balanced, balanced_subsample | 24 |
| Hist Gradient Boosting | learning_rate 0.03, 0.1, 0.3 x max_iter 200, 400 x max_depth None, 6, 12 x l2_regularization 0.0, 1.0 | 36 |
| LightGBM (only if installed) | learning_rate 0.03, 0.1 x n_estimators 200, 400 x num_leaves 15, 31, 63 x min_child_samples 20, 50 x class_weight balanced, None | not run |
| XGBoost (only if installed) | learning_rate 0.03, 0.1 x n_estimators 200, 400 x max_depth 3, 6, 9 x min_child_weight 1, 5 x subsample 0.8, 1.0 | not run |

Configurations: 297 in 10 families (2_predictor_summary.txt line 10; 2_predictor_detailed.txt has 297 combination
lines). LightGBM and XGBoost were not installed (2_predictor_results.json `t25`). Window 21 d / 14 d from study 1
(predictor.py line 18). Features: `C.FEATURE_COLS` only, no profile columns (lines 22-23). Seeds: 42
(`RS = C.RANDOM_STATE`, estimators.py line 25).

**Folds and locked week.** The same 2 week folds (`blocked_folds`, predictor.py line 24) inside
`GridSearchCV(cv=folds, refit=False)` (line 29). Development rows: 8,522 devices, 615 positives. Locked week 2026-W37:
4,197 devices, 334 positives (2_predictor_summary.txt line 6). Each family's best combination is refit on all
development rows and scored on the locked week (lines 40-46). These locked-week numbers are reported only.

**Metric and rule.** Mean CV ROC-AUC (`mean_test_auc`); AP recorded. Champion = highest CV AUC among the built-in
families (lines 50-51).

**Top 10 combinations, all families** (2_predictor_results.json `families.*.all_combos`, sorted by `cv_auc`; display
rounding).

| Rank | Family | Settings | CV AUC | ± std | CV AP | Fold W35 | Fold W36 |
|---|---|---|---|---|---|---|---|
| 1 | Extra Trees | balanced, max_depth None, leaf 5, 400 trees | 0.6537 | 0.0007 | 0.1415 | 0.6529 | 0.6544 |
| 2 | Extra Trees | balanced_subsample, max_depth None, leaf 5, 400 trees | 0.6537 | 0.0007 | 0.1415 | 0.6529 | 0.6544 |
| 3 | Extra Trees | balanced, max_depth None, leaf 5, 200 trees | 0.6485 | 0.0075 | 0.1419 | 0.6410 | 0.6559 |
| 4 | Extra Trees | balanced_subsample, max_depth None, leaf 5, 200 trees | 0.6485 | 0.0075 | 0.1419 | 0.6410 | 0.6559 |
| 5 | Random Forest | balanced_subsample, max_depth 20, sqrt, leaf 5, 200 trees | 0.6443 | 0.0100 | 0.1408 | 0.6343 | 0.6543 |
| 6 | Random Forest | balanced_subsample, max_depth 20, sqrt, leaf 5, 400 trees | 0.6432 | 0.0028 | 0.1383 | 0.6404 | 0.6461 |
| 7 | Random Forest | balanced, max_depth None, sqrt, leaf 5, 400 trees | 0.6424 | 0.0059 | 0.1388 | 0.6365 | 0.6484 |
| 8 | Random Forest | balanced, max_depth None, sqrt, leaf 5, 200 trees | 0.6407 | 0.0051 | 0.1391 | 0.6356 | 0.6458 |
| 9 | Random Forest (previous product setting) | balanced, max_depth 20, sqrt, leaf 5, 400 trees | 0.6401 | 0.0070 | 0.1366 | 0.6331 | 0.6470 |
| 10 | Random Forest | balanced_subsample, max_depth None, sqrt, leaf 5, 400 trees | 0.6397 | 0.0047 | 0.1382 | 0.6350 | 0.6444 |

**Best combination per family** (copied from 2_predictor_summary.txt lines 15-25; "Locked" = 2026-W37, report only).

| Family | combos | CV AUC | ± std | CV AP | Locked AUC | Locked AP | Locked P@25 | sec |
|---|---|---|---|---|---|---|---|---|
| Extra Trees | 24 | 0.6537 | 0.0007 | 0.1415 | 0.6835 | 0.2368 | 68% | 6 |
| Random Forest | 48 | 0.6443 | 0.0100 | 0.1408 | 0.6738 | 0.2388 | 64% | 64 |
| Hist Gradient Boosting | 36 | 0.6248 | 0.0078 | 0.1270 | 0.6537 | 0.2185 | 72% | 20 |
| K-Nearest Neighbors | 16 | 0.6099 | 0.0245 | 0.1326 | 0.6534 | 0.2095 | 68% | 6 |
| SGD | 72 | 0.5722 | 0.0083 | 0.0989 | 0.6009 | 0.1117 | 20% | 8 |
| Logistic Regression | 32 | 0.5679 | 0.0002 | 0.0983 | 0.6022 | 0.1110 | 16% | 94 |
| Linear SVM | 16 | 0.5678 | 0.0078 | 0.0948 | 0.3992 | 0.0649 | 4% | 6 |
| Decision Tree | 48 | 0.5633 | 0.0076 | 0.0885 | 0.6005 | 0.1688 | 76% | 3 |
| Gaussian NB | 4 | 0.5143 | 0.0299 | 0.0771 | 0.5596 | 0.0978 | 12% | 2 |
| Baseline (most frequent) | 1 | 0.5000 | 0.0000 | 0.0731 | 0.5000 | 0.0796 | 4% | 2 |

**Winner, runner-up, ties.**

* Winner: Extra Trees, class_weight balanced, max_depth None, min_samples_leaf 5, 400 trees. `cv_auc`
  0.6536510449267461; locked-week AUC 0.6834702327160331 (`families["Extra Trees"].test_auc`).
* Runner-up: the same with class_weight balanced_subsample. It has exactly the same CV AUC and fold AUCs. The winner
  is first only because the sort is stable (predictor.py line 38). B02 (predictor.py note 2) explains why these two
  are the same model.
* Best other family: Random Forest, 0.644314780157838.
* Previous product setting (row 9): 0.6400687372711668. The summary prints the gain as +0.0136
  (2_predictor_summary.txt lines 63-64).
* Statistical ties (2_predictor_summary.txt lines 67-83): 4 of 4 runners-up are tied, including the best Random
  Forest (diff -0.0093, 95% CI -0.0239 to +0.0055).

**Adoption rule.** The code has a +0.02 rule only for the optional boosting libraries, and it is per fold (every fold
must gain at least 0.02), not "mean gain and a win on both folds":

```python
    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = next((n, f) for n, f in ranked if n not in E.OPTIONAL_FAMILIES)
    # Ground rule 2: a library family replaces the champion only with >= +0.02 CV AUC on EVERY selection week.
    t25 = []
    for n in E.OPTIONAL_FAMILIES:
        if n not in families:
            t25.append({"name": n, "status": f"not installed (pip install {E.MISSING_FAMILIES[n]})"})
            continue
        gains = [a - b for a, b in zip(families[n]["all_combos"][0]["fold_aucs"], champ["all_combos"][0]["fold_aucs"])]
        adopt = bool(gains) and all(g >= 0.02 for g in gains)
        t25.append({"name": n, "status": "adopted" if adopt else "not adopted", "gains": gains,
                    "cv_auc": families[n]["cv_auc"], "test_auc": families[n]["test_auc"]})
    adopted = [r for r in t25 if r["status"] == "adopted"]
    if adopted:
        champ_name = max(adopted, key=lambda r: r["cv_auc"])["name"]
        champ = families[champ_name]
    ctx.decisions["predictor"] = {"algorithm": champ_name, "params": champ["best_params"]}
```

(predictor.py:run, lines 50-66). It was not triggered: `t25` says "not installed (pip install lightgbm)" and "not
installed (pip install xgboost)". Built-in families need no margin. For reference only: the gain over the previous
setting (+0.0136) is below 0.02; the winner is higher on both folds (0.6529079008882656 / 0.6543941889652266 against
0.6331167212092879 / 0.6470207533330457).

**Decision.** Extra Trees (balanced, max_depth None, min_samples_leaf 5, 400 trees). Reason: highest mean CV AUC.
artifacts/tuned_params.json `predictor` = `{"algorithm": "Extra Trees", "params": {"clf__class_weight": "balanced",
"clf__max_depth": null, "clf__min_samples_leaf": 5, "clf__n_estimators": 400}}`, the same as
2_predictor_results.json `decision`. When tuned settings are loaded, production raises `n_estimators` to 2000
(orion_ew/config.py lines 171-175); 2000 trees were never in the grid.

**Runtime.** Total NOT FOUND for the 10 Oct run. Per family (2_predictor_results.json `families.*.seconds`, includes the
locked-week refit): Baseline 1.7, Gaussian NB 1.5, Logistic Regression 94.1, Linear SVM 5.8, SGD 7.7, K-Nearest
Neighbors 5.6, Decision Tree 2.7, Random Forest 63.9, Extra Trees 6.1, Hist Gradient Boosting 20.3 seconds. Older
runs: outputs/tuning/run.log line 22 "(predictor took 259s)"; logs/tuning_profile_run.log line 67 "(predictor took
239s)".

### 9.3 Study 3 - Signal A text model

**Question.** Which text model best predicts a hardware fix from the ticket words, on ticket templates it has never
seen.

**Data.** orion_ew/labels.py:text_dataset (lines 164-168): label from `resolution` (hardware fix = 1, software fix =
0); text = short description + description; group = ticket template. 84,323 labelled tickets
(3_text_summary.txt line 6); 28,211 distinct templates (3_text_results.json `n_templates`).

**Search space** (orion_ew/estimators.py `TFIDF_GRID`, line 88, combined with every family in `TEXT_FAMILIES`,
lines 90-104; TF-IDF `max_features=50000` is fixed, estimators.py:text_pipeline line 145).

| Part | Values | Combos |
|---|---|---|
| TF-IDF (all families) | ngram_range (1, 1), (1, 2) x min_df 1, 3 x sublinear_tf True, False | 8 per model setting |
| Logistic Regression | C 0.3, 1, 3, 10, 30 x class_weight None, balanced | 80 |
| Linear SVM | C 0.1, 0.3, 1, 3 | 32 |
| SGD | loss log_loss, modified_huber x alpha 1e-5, 1e-4, 1e-3 | 48 |
| Multinomial NB | alpha 0.01, 0.1, 0.3, 1.0 | 32 |
| Complement NB | alpha 0.1, 0.3, 1.0 | 24 |
| Ridge | alpha 0.3, 1.0, 3.0 | 24 |
| Passive Aggressive | C 0.01, 0.03, 0.1 | 24 |

Configurations: 264 (3_text_results.json `families.*.combinations`; 3_text_detailed.txt has 264 combination lines;
0_TUNING_SUMMARY.txt lines 32-34 "best of 264 combinations").

**Folds and locked week.** text.py:run lines 26-31. 20% of templates are held out as the final test
(`GroupShuffleSplit`, seed 42). 15,000 tickets are sampled from the other 80% (`TUNE_SAMPLE`, line 20). They are split
into 3 `GroupKFold` folds by template (`FOLDS`, line 21). There is no week split: tickets from every week, including
the locked week 2026-W37, can be in the tuning sample and in the test templates. The held-out templates are scored
(lines 45-51) but never used to rank.

**Metric and rule.** Mean CV ROC-AUC; macro-F1 recorded (held-out F1 at threshold 0.5, line 50). Highest CV AUC wins
(lines 55-56). No margin.

**Top 10 combinations, all families** (3_text_results.json `families.*.all_combos`, sorted by `cv_auc`; display
rounding).

| Rank | Family | C / alpha, loss | class_weight | min_df | ngram | sublinear_tf | CV AUC | ± std | CV F1 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Logistic Regression | C 10 | None | 1 | (1, 2) | False | 0.9800 | 0.0001 | 0.9300 |
| 2 | Logistic Regression | C 10 | balanced | 1 | (1, 2) | True | 0.9798 | 0.0004 | 0.9314 |
| 3 | Logistic Regression | C 10 | balanced | 1 | (1, 2) | False | 0.9797 | 0.0001 | 0.9306 |
| 4 | Logistic Regression | C 3 | balanced | 3 | (1, 2) | False | 0.9797 | 0.0004 | 0.9270 |
| 5 | Logistic Regression | C 3 | balanced | 3 | (1, 1) | True | 0.9796 | 0.0002 | 0.9269 |
| 6 | Logistic Regression | C 3 | None | 1 | (1, 1) | True | 0.9796 | 0.0003 | 0.9298 |
| 7 | Logistic Regression | C 3 | None | 3 | (1, 2) | False | 0.9796 | 0.0003 | 0.9294 |
| 8 | SGD | alpha 1e-05, log_loss | - | 1 | (1, 2) | False | 0.9796 | 0.0003 | 0.9304 |
| 9 | Logistic Regression | C 10 | balanced | 1 | (1, 1) | False | 0.9795 | 0.0008 | 0.9295 |
| 10 | Logistic Regression | C 3 | balanced | 1 | (1, 2) | False | 0.9795 | 0.0006 | 0.9276 |

**Best combination per family** (copied from 3_text_summary.txt lines 17-24).

| Family | combos | CV AUC | ± std | CV F1 | Held-out AUC | Held-out F1 | sec |
|---|---|---|---|---|---|---|---|
| Logistic Regression | 80 | 0.9800 | 0.0001 | 0.9300 | 0.9871 | 0.9527 | 23 |
| SGD | 48 | 0.9796 | 0.0003 | 0.9304 | 0.9859 | 0.9481 | 14 |
| Linear SVM | 32 | 0.9794 | 0.0001 | 0.9310 | 0.9859 | 0.9513 | 16 |
| Ridge | 24 | 0.9788 | 0.0003 | 0.9289 | 0.9846 | 0.9495 | 15 |
| Passive Aggressive | 24 | 0.9775 | 0.0008 | 0.9319 | 0.9813 | 0.9424 | 10 |
| Multinomial NB | 32 | 0.9743 | 0.0009 | 0.9132 | 0.9749 | 0.9082 | 8 |
| Complement NB | 24 | 0.9739 | 0.0008 | 0.9065 | 0.9746 | 0.9008 | 7 |

**Winner, runner-up, ties.**

* Winner: Logistic Regression, C 10, class_weight None, min_df 1, ngram (1, 2), sublinear_tf False. `cv_auc`
  0.9799721714857701; held-out (unseen templates) AUC 0.9871283178967866; random-split AUC 0.9888304793343223
  (3_text_results.json `random_split_auc`; text.py lines 58-60).
* Runner-up: Logistic Regression, C 10, balanced, min_df 1, (1, 2), sublinear_tf True: 0.9797632875495917.
* Best other family: SGD, 0.9795744626432947.
* The pre-tuning default `C.TEXT_MODEL_CFG` (Logistic Regression C 30, balanced, min_df 1, (1, 2), sublinear_tf
  True; orion_ew/config.py lines 151-153) is in the grid with `cv_auc` 0.9787330962886701 (3_text_results.json,
  Logistic Regression `all_combos`). The study does not report it.
* Statistical ties (3_text_summary.txt lines 47-62): 3 of 4 runners-up tied. The rank-3 setting (C 10, balanced,
  sublinear False) is marked "worse" (95% CI -0.0005 to -0.0000, p 0.046).

**Adoption rule.** Not used. The top CV AUC wins:

```python
    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = ranked[0]
    cfg = {"algorithm": champ_name, "params": champ["best_params"]}
    xr_tr, xr_te, yr_tr, yr_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    rs = E.build_text(cfg).fit(xr_tr, yr_tr).predict_proba(xr_te)[:, 1]
    random_auc = float(roc_auc_score(yr_te, rs))
    ctx.decisions["text_model"] = cfg
```

(text.py:run, lines 55-61). Study 11 prints the runner-up's difference as -0.0002 and marks it tied
(3_text_summary.txt line 53).

**Decision.** Logistic Regression (C 10, class_weight None, min_df 1, ngram (1, 2), sublinear_tf False). Reason:
highest mean CV AUC on unseen templates. artifacts/tuned_params.json `text_model` = `{"algorithm": "Logistic
Regression", "params": {"clf__C": 10, "clf__class_weight": null, "tfidf__min_df": 1, "tfidf__ngram_range": [1, 2],
"tfidf__sublinear_tf": false}}`, the same as 3_text_results.json `decision`.

**Runtime.** Total NOT FOUND for the 10 Oct run. Per family (3_text_results.json `families.*.seconds`): Logistic
Regression 22.9, Linear SVM 16.1, SGD 14.0, Multinomial NB 8.3, Complement NB 6.6, Ridge 15.3, Passive Aggressive 9.6
seconds. Older run: outputs/tuning/run.log line 31 "(text took 89s)".

### 9.4 Study 4 - Knowledge graph settings

**Question.** Which KG settings name the right "likely issue" and "usual fix" for a device-health ticket.

**Search space** (orion_ew/tuning/kg.py, module-level `PCTS`, `SUPPORTS`, `SCORINGS`, `KS`, lines 19-22;
kg.py:settings, lines 52-58).

| Setting | Values | Used by |
|---|---|---|
| Method | pattern (mined symptom rules), cases (vote of k nearest past cases) | both |
| Symptom threshold (percentile of the healthy fleet) | 80, 90, 95 | both |
| Pattern minimum support (devices) | 15, 30, 60 | pattern (cases fixed at 30) |
| Pattern scoring | lift, lift_log_support, wilson | pattern (cases rows show "-") |
| k | 5, 15, 30 | cases |

Pattern: 3 x 3 x 3 = 27 settings; cases: 3 x 3 = 9 settings. Configurations: 36 (4_kg_results.json `rows` has 36
entries; 4_kg_summary.txt lines 10-13). No randomness.

**Folds and locked week.** kg.py:run lines 112-121. For each development week, quantiles and patterns are mined on the
other development week and judged on this one (2 folds). Report only: mine on both development weeks and judge once
on the 334 device-health tickets of 2026-W37 (`baseline.n_hw`).

**Metric and rule.** `dev_combined` = mean over the 2 folds of (issue "useful accuracy" + fix "useful accuracy") / 2.
Useful accuracy = correct answers / all tickets, so abstaining counts as wrong (kg.py:evaluate lines 25-50;
kg.py:score_split line 84). Rows are sorted by `dev_combined`, tie-break `dev_kg_auc` (line 134). There is no check
against the majority baseline.

**Top 10 settings** (4_kg_results.json `rows`, in the stored order; display rounding; "Locked" = 2026-W37, report
only).

| Rank | Method | pct | support | scoring | k | Dev issue | Dev fix | Dev combined | Dev KG AUC (tie-break) | Locked issue | Locked fix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | cases | 80 | 30 | - | 30 | 0.5392 | 0.3284 | 0.4338 | 0.5461 | 0.5120 | 0.3868 |
| 2 | cases | 80 | 30 | - | 15 | 0.5114 | 0.3037 | 0.4075 | 0.5461 | 0.5180 | 0.4151 |
| 3 | pattern | 80 | 30 | lift_log_support | - | 0.5071 | 0.2624 | 0.3848 | 0.5461 | 0.4701 | 0.3962 |
| 4 | pattern | 80 | 60 | lift_log_support | - | 0.5071 | 0.2624 | 0.3848 | 0.5461 | 0.4701 | 0.3962 |
| 5 | pattern | 80 | 15 | lift_log_support | - | 0.5071 | 0.2624 | 0.3848 | 0.5459 | 0.4701 | 0.3962 |
| 6 | pattern | 80 | 30 | wilson | - | 0.5071 | 0.2569 | 0.3820 | 0.5478 | 0.4701 | 0.3113 |
| 7 | pattern | 80 | 15 | wilson | - | 0.5071 | 0.2569 | 0.3820 | 0.5476 | 0.4701 | 0.3113 |
| 8 | pattern | 80 | 60 | wilson | - | 0.5071 | 0.2569 | 0.3820 | 0.5471 | 0.4701 | 0.3113 |
| 9 | pattern | 80 | 30 | lift | - | 0.5032 | 0.2542 | 0.3787 | 0.5509 | 0.4641 | 0.1321 |
| 10 | pattern | 80 | 15 | lift | - | 0.5032 | 0.2542 | 0.3787 | 0.5500 | 0.4641 | 0.1321 |

Baselines without a KG (4_kg_results.json): development folds `dev_baseline.issue_useful` 0.568746470920384,
`dev_baseline.fix_useful` 0.41959706959706955. Locked week `baseline.issue_useful` 0.5479041916167665 (always
"Hardware Fault"), `baseline.fix_useful` 0.19811320754716982 (always "Hardware replaced / repaired").

**Winner, runner-up, ties.**

* Winner: cases, p80, k 30. `dev_combined` 0.43383108437456264 (dev issue 0.5392433653303219, dev fix
  0.3284188034188034). Locked week: issue 0.5119760479041916, fix 0.3867924528301887.
* Runner-up: cases, p80, k 15, `dev_combined` 0.40754861080948035.
* Exact duplicates: rows 3 and 4 (support 30 and 60) have the same scores and the same tie-break value
  (0.5460978442330382). Row 5 (support 15) differs only in the tie-break (0.5459369342030642).
* The winner is below both development baselines (issue 0.5392 vs 0.5687; fix 0.3284 vs 0.4196) and below the
  locked-week issue baseline (0.5120 vs 0.5479). It is above the locked-week fix baseline (0.3868 vs 0.1981).
* Previous product setting (pattern, p90, support 30, lift_log_support): `dev_combined` 0.3055667762189501,
  locked-week `combined` 0.4282849395548526 (4_kg_summary.txt lines 67-68 print 30.6% and 42.8%).
* Statistical ties (4_kg_summary.txt lines 72-83): 0 of 4 runners-up tied. The runner-up is "worse" (diff -0.0263,
  95% CI -0.0477 to -0.0031).

**Adoption rule.** Not used, and there is no "must beat the baseline" rule:

```python
    rows.sort(key=lambda r: (-r["dev_combined"], -r["dev_kg_auc"]))
    best = rows[0]
    ctx.decisions["kg"] = {"method": best["method"], "symptom_pct": best["symptom_pct"],
                           "min_support": best["min_support"],
                           "scoring": best["scoring"] if best["scoring"] != "-" else "lift_log_support",
                           "k": best["k"] or C.KG_K}
```

(kg.py:run, lines 134-139). The summary adds an "HONEST NOTE" only when the winner does not beat the issue baseline on
the locked week (line 174; printed at 4_kg_summary.txt lines 69-71).

**Decision.** cases method, symptom threshold p80, k 30. Reason: highest development combined accuracy.
artifacts/tuned_params.json `kg` = `{"method": "cases", "symptom_pct": 80, "min_support": 30, "scoring":
"lift_log_support", "k": 30}`, the same as 4_kg_results.json `decision`. For a cases winner the code stores scoring
`lift_log_support` (line 138), although the cases rows show "-".

**Runtime.** NOT FOUND for the 10 Oct run. Older run: outputs/tuning/run.log line 33 "(kg took 3s)".

### 9.5 Study 5 - Signal fusion (text + telemetry)

**Question.** How to combine the ticket-text score (Signal A) and the telemetry risk score into one triage score.

**Data and the two signals** (5_fusion_results.json `signals`). 5,176 tickets on 4,302 monitored devices with a known
fix type; hardware share 0.33346213292117466. Text AUC 0.9635623121231968 (random-fold out-of-fold scores,
"production-like"); text AUC on unseen templates 0.9529894033284633 (stress test); telemetry AUC 0.5119707122105228;
Spearman correlation 0.07786115714400405.

* Text out-of-fold scores: fusion_study.py:text_oof (lines 32-38), 5 folds, random stratified (seed 42) or
  grouped by template.
* Telemetry out-of-fold scores: fusion_study.py:telemetry_oof (lines 41-56), 5 folds grouped by device. The study-2
  predictor is trained on the device-health training set minus the fold's devices. A ticket is kept only if its
  coverage is at least `max(1, mc // 2)` (line 46).

**Search space** (orion_ew/fusion.py:candidates, lines 231-235; `complexity` is a class attribute, default 0 in
`Fusion`, line 28).

| Method | Family | complexity | What is learned |
|---|---|---|---|
| Text only (Signal A) | Single signal | 0 | nothing |
| Telemetry only | Single signal | 0 | nothing |
| Equal weights (0.5 / 0.5) | Weighted average | 0 | nothing |
| AUC-proportional weights (previous product rule) | Weighted average | 1 | weight from stand-alone AUCs |
| LogReg-coefficient weights | Weighted average | 1 | weight from logistic-regression coefficients |
| Plan average (A+B)/2 | Weighted average | 1 | mean of the two weights above |
| Tuned weight (grid search) | Weighted average | 1 | weight on a grid 0.00 to 1.00, step 0.05 (21 values, fusion.py line 15) |
| Rank average (Borda) | Rank-based | 1 | weight on the same grid, applied to ranks |
| Calibrated average (Platt) | Calibrated | 4 | one Platt map per signal |
| Calibrated average (isotonic) | Calibrated | 6 | one isotonic map per signal |
| Stacking (logistic) | Stacking | 3 | logistic regression on the two logits |
| Stacking (logistic + interaction) | Stacking | 4 | as above + product term |
| Stacking (gradient boosting) | Stacking | 10 | HistGradientBoosting, max_depth 2, 100 iterations |
| Max (OR logic) | Rule | 0 | nothing |
| Geometric mean (AND logic) | Rule | 0 | nothing |
| Noisy-OR | Rule | 0 | nothing |

Configurations: 16 methods (5_fusion_results.json `leaderboard` has 16 rows), each scored on 25 folds
(5_fusion_detailed.txt has 400 fold lines). Reported only: a fixed-weight curve over the 21 grid weights and a
sensitivity check of the text weight by -15% to +15% (`SENSITIVITY`, line 28).

**Folds and locked week.** fusion_study.py:repeated_group_folds (lines 59-67): 5 repeats x 5 folds = 25 folds, grouped
by device (a device is never in train and test together), seeds 42 to 46. There is no week split: the tickets and the
telemetry training set include the locked week 2026-W37.

**Metric and rule.** Mean ROC-AUC over the 25 folds; AP, Brier and P@50 recorded. SE = std / sqrt(25) (line 97).
One-standard-error rule (lines 105-108): keep the methods whose AUC is at least best AUC - best SE; pick the lowest
`complexity`, then the highest AUC. The whole study is repeated with the template-held-out text score as a stress
test (lines 131-133); that result is reported only.

**Top 10 methods** (5_fusion_results.json `leaderboard`, sorted by `auc`; AUC and SE full values, others display
rounding as in 5_fusion_summary.txt lines 38-54).

| Rank | Method | complexity | AUC | ± std | SE | AP | Brier | Δ vs previous | wins/25 vs previous | w_text |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Rank average (Borda) | 1 | 0.9635240019888904 | 0.0047 | 0.0009308418564459566 | 0.9347 | 0.1272 | +0.0007 | 24 | 1.00 |
| 2 | Text only (Signal A) | 0 | 0.9635208963299818 | 0.0047 | 0.0009303689303229443 | 0.9348 | 0.0674 | +0.0007 | 24 | - |
| 3 | Tuned weight (grid search) | 1 | 0.9635208963299818 | 0.0047 | 0.0009303689303229443 | 0.9348 | 0.0674 | +0.0007 | 24 | 1.00 |
| 4 | Stacking (logistic + interaction) | 4 | 0.9634692845166066 | 0.0048 | 0.0009548049401054183 | 0.9349 | 0.0675 | +0.0006 | 20 | - |
| 5 | Stacking (logistic) | 3 | 0.9633867013902934 | 0.0047 | 0.00093671583177661 | 0.9346 | 0.0675 | +0.0005 | 21 | - |
| 6 | LogReg-coefficient weights | 1 | 0.9630166934321269 | 0.0047 | 0.0009427300437040988 | 0.9349 | 0.0674 | +0.0002 | 18 | 0.98 |
| 7 | Plan average (A+B)/2 | 1 | 0.9628996305040259 | 0.0047 | 0.000937870533596464 | 0.9349 | 0.0674 | +0.0001 | 18 | 0.98 |
| 8 | AUC-proportional weights (previous) | 1 | 0.9628438143204309 | 0.0047 | 0.0009345753417191969 | 0.9348 | 0.0675 | +0.0000 | 0 | 0.97 |
| 9 | Stacking (gradient boosting) | 10 | 0.9623986487357543 | 0.0048 | 0.000951136560644436 | 0.9314 | 0.0682 | -0.0004 | 9 | - |
| 10 | Calibrated average (Platt) | 4 | 0.9622590450317979 | 0.0047 | 0.0009434100563070083 | 0.9335 | 0.1069 | -0.0006 | 0 | - |

**Winner, runner-up, ties.**

* Best mean AUC: Rank average (Borda), 0.9635240019888904, SE 0.0009308418564459566.
* Applying fusion_study.py:one_se_choice to these JSON values: rows 1-8 are within one SE of the best; row 9
  (0.9623986487357543) is not. Inside that band, Text only has the lowest complexity (0). Winner: Text only (Signal
  A), 0.9635208963299818.
* Runner-up (by AUC): Rank average (Borda). Tuned weight (grid search) learned w_text 1.0 on average and has the same
  AUC as Text only.
* Previous rule (AUC-proportional weights): 0.9628438143204309. The summary prints the chosen method as +0.0007 and
  better on 24/25 folds (5_fusion_summary.txt lines 118-119).
* Stress test: `stress_test_choice` = "Text only (Signal A)", the same choice (5_fusion_summary.txt lines 110-111).
* Statistical ties (5_fusion_summary.txt lines 123-136; corrected resampled t-test over 25 folds): 4 of 4 runners-up
  tied.

**Adoption rule.** Not used. The one-standard-error rule decides:

```python
def one_se_choice(rows):
    best = rows[0]
    near = [r for r in rows if r["auc"] >= best["auc"] - best["auc_se"]]
    return min(near, key=lambda r: (r["complexity"], -r["auc"]))
```

(fusion_study.py:one_se_choice, lines 105-108; called at line 130 for the main study and line 133 for the stress
test).

**Decision.** Text only (Signal A). Reason: within one SE of the best and the simplest method; on this target telemetry
alone scores AUC 0.5119707122105228, so fusion adds nothing. The study writes artifacts/fusion.joblib itself
(lines 150-152). Read back (read-only): `name` "Text only (Signal A)", `cv_auc` 0.9635208963299818, `cv_auc_std`
0.004651844651614722, `previous_cv_auc` 0.9628438143204309, `tuned` True. The fusion choice is NOT in
artifacts/tuned_params.json: final.py:run line 63 removes the `fusion` key.

**Runtime.** NOT FOUND for the 10 Oct run. Older run: outputs/tuning/run.log line 37 "(fusion took 28s)".

### 9.6 Study 6 - Final check on the locked week

**Question.** Does the tuned configuration beat the previous product configuration on the locked week?

**What is compared** (orion_ew/tuning/final.py). This study searches nothing; it scores 2 configurations.

| Part | Previous | Tuned |
|---|---|---|
| Window | 30 d / 7 d | 21 d / 14 d (`ctx.decisions["window"]`) |
| Predictor | Random Forest, 400 trees, max_depth 20, sqrt, min_samples_leaf 5, balanced (module-level `PREVIOUS`, lines 20-23) | Extra Trees from study 2 |
| Profile features | no | yes (study 10, `use_profile`) |
| Score | raw score | Platt-calibrated (study 8), calibrator fit on 5-fold inner out-of-fold scores of the development rows |
| Tier cut-offs | "cumulative", learned from week-blocked out-of-fold scores on the development weeks | "bootstrap" rule from study 8 |

Both are fit on the development rows and scored once on 2026-W37 (final.py:score_config, lines 26-51).

**Folds and locked week.** No folds for selection. The locked week is scored once per configuration. Nothing from the
locked-week scores flows into the written settings.

**Metric and rule.** Locked-week AUC, AP, P@k, Brier, ECE and tier precision, report only. There is no adoption gate:
artifacts/tuned_params.json is written whatever the result.

```python
def run(ctx):
    ctx.log("[tune final] final comparison on the untouched week")
    tuned = {"window": ctx.decisions["window"], "predictor": ctx.decisions["predictor"]}
    prev = score_config(ctx, PREVIOUS["window"], PREVIOUS["predictor"])
    new = score_config(ctx, tuned["window"], tuned["predictor"], ctx.decisions.get("calibration"), use_profile(ctx))
    ctx.log(f"    previous config AUC {prev['auc']:.4f} -> tuned config AUC {new['auc']:.4f}")

    params = {"generated_at": datetime.now().isoformat(timespec="seconds"), **ctx.decisions,
              "provenance": "run_tuning.py - see outputs/tuning/*_summary.txt for the evidence behind each choice"}
    params.pop("fusion", None)
    with open(C.TUNED, "w") as f:
        json.dump(params, f, indent=2, default=str)
```

(final.py:run, lines 54-65).

**Results - both configurations** (copied from 6_final_summary.txt lines 10-12; 0_TUNING_SUMMARY.txt has the same
table).

| Configuration | AUC | AP | P@10 | P@25 | P@50 | P@100 | Brier | ECE |
|---|---|---|---|---|---|---|---|---|
| Previous | 0.6783 | 0.2361 | 50% | 64% | 64% | 52% | 0.0733 | 0.0785 |
| Tuned | 0.7084 | 0.2577 | 80% | 72% | 60% | 56% | 0.0667 | 0.0066 |

**Risk tiers on the locked week** (copied from 6_final_summary.txt lines 16-22).

| Config | Tier | Target | Cut-off | Dev precision | Locked precision | Flagged |
|---|---|---|---|---|---|---|
| Previous | Critical | 80% | - | - | - | 0 |
| Previous | High | 60% | - | - | - | 0 |
| Previous | Elevated | 40% | 0.560 | 41% | 61% | 31 |
| Tuned | Critical | 80% | - | - | - | 0 |
| Tuned | High | 60% | - | - | - | 0 |
| Tuned | Elevated | 40% | 0.271 | 39% | 55% | 98 |

**Winner, runner-up, ties.** Tuned has the higher locked-week AUC (0.7084 vs 0.6783), AP, P@10, P@25, P@100, Brier
and ECE. Previous is higher at P@50 (64% vs 60%). Critical and High flag no devices in either configuration. The two
configurations use different windows, so they are scored on different locked-week device sets. The device counts
are computed (score_config return keys `devices`, `positives`, line 47) but not printed or saved: NOT FOUND. Study 11
does not test this comparison.

**Adoption rule.** Not applicable (no gate, by design: the locked week must not choose).

**Decision.** The tuned settings were written. artifacts/tuned_params.json `generated_at` is `2026-10-10T13:51:44`,
the same as the summary's "Generated" line. Its keys: `window`, `predictor`, `features` (`onset` false, `profile`
true), `text_model`, `kg`, `root_cause`, `calibration`, `provenance`; no `fusion`. The decision record is
0_TUNING_SUMMARY.txt lines 25-93 (see Discrepancies for its differences from 6_final_summary.txt and from the JSON
files).

**Runtime.** NOT FOUND for the 10 Oct run. Older run: outputs/tuning/run.log line 57 "(final took 4s)".

### 9.7 Study 7 - Root-cause memory

**Question.** Which method best names the root cause (a) for a new ticket, "mode B" (ticket text + telemetry), and (b)
for a predicted incident, "mode C" (telemetry only). "Mode Cd" is mode C limited to device causes; it is the one used
for alerts. Extra question: do the extra Orion tables help mode Cd?

**Data.** 2,745 past incidents with a root cause read from the close notes (7_root_cause_summary.txt line 6; class
table lines 10-21). Mode Cd keeps only causes in `MEM.DEVICE_SCOPE` (orion_ew/memory.py lines 39-40): Hardware
replaced / repaired, Restart / power cycle, Driver / patch update, Disk cleanup, Software fix / reinstall, Network fix;
999 cases (7_root_cause_results.json `extra.feature_sets.n_cases_all`). Mode C telemetry ends `C.GAP` days before the
ticket.

**Search space** (orion_ew/tuning/root_cause.py module-level constants, lines 27-59; classifier grids in
orion_ew/memory.py, `TELEMETRY_CLASSIFIERS` lines 275-292 and `TEXT_CLASSIFIERS` lines 294-298).

| Block | Values | Modes | Count |
|---|---|---|---|
| Telemetry similarity (`TEL_SPECS`, lines 27-32) | Jaccard on symptoms at pct 80, 90, 95; Euclidean; Manhattan; cosine; PCA-whitened with 10, 20, 40 components; importance-weighted; NCA with 10, 30 dims; random-forest proximity with min leaf 1, 5, 20 | all | 15 |
| k (`KS`, line 34) x vote weighting (`WEIGHTINGS`, line 35) | 1, 3, 5, 10, 20, 40 x uniform, similarity | all | 15 x 12 = 180 retrieval configs |
| Telemetry classifiers | Baseline (class prior) 1; Gaussian NB 1; Logistic Regression C 0.1, 1, 10 x class_weight None, balanced = 6; Random Forest (300 trees) min_samples_leaf 1, 5 x class_weight balanced, None x max_depth None, 10 = 8; Extra Trees (300 trees) min_samples_leaf 1, 5 x class_weight balanced, None = 4; Hist GB learning_rate 0.05, 0.1 x max_depth 3, None = 4 | all | 24 |
| Prior blend λ (`LAMBDAS`, line 42) | 0.2, 0.4, 0.6, added to every non-baseline config (root_cause.py:evaluate, inner `add`, lines 108-114) | C, Cd | x 4 (raw + 3) |
| Text retrieval (TF-IDF cosine) | k (6) x weighting (2) | B | 12 |
| Text classifiers | Text Logistic Regression C 0.3, 1, 3, 10 x class_weight None, balanced = 8; Text Complement NB alpha 0.1, 0.3, 1.0 = 3 | B | 11 |
| Hybrid text + telemetry similarity | telemetry part RF proximity leaf 5, cosine, importance (`HYBRID_TEL`, line 33) x α_text 0.0 to 1.0 step 0.1 (`ALPHAS`, line 36) x k 10, 20 (line 148) | B | 66 |
| Late fusion | w_text 0.1 to 0.9 step 0.1 (`LATE_W`, line 37), fixed Text LR C 3 + RF leaf 5 balanced (`TEXT_LR`, `TEL_RF`, lines 40-41) | B | 9 |
| Early fusion | SVD dims 50, 100 x model LogReg, HistGB (lines 158-159) | B | 4 |
| Stacking | one stack of `TEXT_LR` + `TEL_RF` | B | 1 |
| Extra-table feature sets (root_cause.py:feature_sets, lines 303-369) | 11 sets: base (15 metrics), base + all extra tables, extra tables only, base + each of the 8 groups in `C.EXTRA_GROUPS` (orion_ew/config.py lines 95-106) x 9 panel methods (`FS_PANEL`, lines 49-59; 8 methods + class-prior baseline) x λ 0, 0.2, 0.4, 0.6 | Cd | 363 rows |

Configurations (7_root_cause_results.json): `boards.C` 813, `boards.Cd` 813, `boards.B` 307, `feature_set_rows` 363.
The same counts head the sections of 7_root_cause_detailed.txt (lines 8, 824, 1640, 1950). They follow from the code:
modes C/Cd (180 + 23 non-baseline classifiers) x 4 + 1 baseline = 813; mode B 180 + 24 + 12 + 11 + 66 + 9 + 4 + 1 =
307; feature sets 11 x (8 x 4 + 1) = 363.

**Folds and locked week.** root_cause.py:run lines 226-243. `week_split(cases)` splits by ticket week. Two folds:
memory = the other development week, queries = this development week (lines 231-238). Final run: memory = both
development weeks, queries = 2026-W37 (lines 240-243); its metrics are stored as `test_*` and are report only. The
feature-set check uses the same week folds (line 320) on the 644 Cd cases that have extra-table data (`n_cases`).

**Metric and rule.**

* Main boards: highest mean development macro-F1 among configurations whose dev acc@1 AND dev acc@3 are at least the
  class-prior baseline's; two fall-back levels if none qualify (root_cause.py:floor_pick, lines 190-200). All three
  modes met the first level (`extra.C/Cd/B.constraint_met` = "top-1 and top-3 >= baseline").
* For a classifier winner the best retrieval method by dev reference P@5 is attached as `ref_spec` (lines 267-272).
* Extra tables: adopt only if the best extra-table set beats the best base set on every development week AND by at
  least `MIN_GAIN = 0.02` mean macro-F1 (line 43; lines 344-359). If adopted, `mode_c` is replaced (lines 286-287).
  This is the only place in study 7 where the adoption rule is used.

**Results - mode Cd, top 10 configurations that pass the floor** (7_root_cause_results.json `boards.Cd`, keeping
rows with dev acc@1 ≥ 0.4303728070175439 and dev acc@3 ≥ 0.8052631578947369, the baseline's values; 201 rows pass;
display rounding).

| Rank | Configuration | Dev macro-F1 | Dev acc@1 | Dev acc@3 | Fold F1 W35 | Fold F1 W36 | Locked F1 | Locked acc@1 | Locked acc@3 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | RF proximity (min leaf 1), k 3, similarity, λ 0.4 | 0.2281 | 0.4317 | 0.8121 | 0.2363 | 0.2200 | 0.2190 | 0.3399 | 0.7723 |
| 2 | RF proximity (min leaf 1), k 3, similarity, λ 0.6 | 0.2019 | 0.4360 | 0.8194 | 0.2167 | 0.1871 | 0.2014 | 0.3531 | 0.7855 |
| 3 | Extra Trees, min_samples_leaf 1, class_weight None | 0.1897 | 0.4556 | 0.8139 | 0.1843 | 0.1952 | 0.2204 | 0.3795 | 0.8416 |
| 4 | Manhattan (z-scored), k 10, uniform, λ 0.2 | 0.1897 | 0.4491 | 0.8182 | 0.1767 | 0.2027 | 0.2058 | 0.4059 | 0.8020 |
| 5 | RF proximity (min leaf 5), k 10, uniform, λ 0.4 | 0.1873 | 0.4547 | 0.8062 | 0.1947 | 0.1799 | 0.1605 | 0.3498 | 0.7756 |
| 6 | RF proximity (min leaf 1), k 40, similarity | 0.1870 | 0.4437 | 0.8128 | 0.1790 | 0.1949 | 0.1804 | 0.3432 | 0.7888 |
| 7 | RF proximity (min leaf 1), k 40, similarity, λ 0.2 | 0.1861 | 0.4583 | 0.8192 | 0.1883 | 0.1839 | 0.1834 | 0.3498 | 0.7954 |
| 8 | RF proximity (min leaf 1), k 20, uniform, λ 0.2 | 0.1854 | 0.4405 | 0.8195 | 0.1811 | 0.1897 | 0.1816 | 0.3399 | 0.7987 |
| 9 | RF proximity (min leaf 5), k 10, similarity, λ 0.4 | 0.1844 | 0.4502 | 0.8105 | 0.1980 | 0.1709 | 0.1620 | 0.3465 | 0.7855 |
| 10 | RF proximity (min leaf 1), k 20, similarity, λ 0.2 | 0.1831 | 0.4310 | 0.8322 | 0.1768 | 0.1894 | 0.1930 | 0.3432 | 0.7954 |

Mode Cd class-prior baseline: dev macro-F1 0.10002235636038453; locked acc@1 0.264026402640264, acc@3
0.7887788778877888, macro-F1 0.06962576153176675. Without the floor, the top of the board is "Random-forest proximity
(min leaf 5) | k=1 | uniform", dev macro-F1 0.2445896830544701, but its dev acc@3 is 0.46271929824561403 (the
"previous rule" row in 7_root_cause_summary.txt line 50).

**Results - mode B, top 10 by dev macro-F1** (7_root_cause_results.json `boards.B`, stored order; display rounding;
"Floor" = dev acc@1 ≥ baseline and dev acc@3 ≥ baseline; mode B baseline dev acc@1 39.7%, acc@3 75.8% per
7_root_cause_summary.txt line 54).

| Rank | Configuration | Dev macro-F1 | Dev acc@1 | Dev acc@3 | Fold F1 W35 | Fold F1 W36 | Floor | Locked F1 | Locked acc@1 | Locked acc@3 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Text LR C 10, balanced | 0.3511 | 0.6279 | 0.8712 | 0.3789 | 0.3233 | pass | 0.3785 | 0.6370 | 0.8974 |
| 2 | Text LR C 3, balanced | 0.3433 | 0.6152 | 0.8660 | 0.3773 | 0.3093 | pass | 0.3883 | 0.6320 | 0.8849 |
| 3 | Text LR C 1, balanced | 0.3365 | 0.5936 | 0.8493 | 0.3629 | 0.3102 | pass | 0.3727 | 0.6083 | 0.8548 |
| 4 | TF-IDF cosine, k 5, similarity | 0.3264 | 0.5975 | 0.8148 | 0.3589 | 0.2940 | pass | 0.3407 | 0.6220 | 0.8123 |
| 5 | TF-IDF cosine, k 3, similarity | 0.3143 | 0.5908 | 0.7839 | 0.3312 | 0.2975 | pass | 0.3343 | 0.6008 | 0.7847 |
| 6 | TF-IDF cosine, k 1, uniform | 0.3113 | 0.5773 | 0.6717 | 0.3269 | 0.2956 | fail | 0.3313 | 0.5882 | 0.6658 |
| 7 | TF-IDF cosine, k 1, similarity | 0.3113 | 0.5773 | 0.6717 | 0.3269 | 0.2956 | fail | 0.3313 | 0.5882 | 0.6658 |
| 8 | Text LR C 0.3, balanced | 0.3088 | 0.5569 | 0.8295 | 0.3393 | 0.2783 | pass | 0.3290 | 0.5645 | 0.8235 |
| 9 | Text LR C 10, class_weight None | 0.3067 | 0.6360 | 0.8743 | 0.3220 | 0.2913 | pass | 0.3654 | 0.6383 | 0.8874 |
| 10 | TF-IDF cosine, k 5, uniform | 0.3032 | 0.5928 | 0.8100 | 0.3096 | 0.2969 | pass | 0.3568 | 0.6120 | 0.8098 |

**Results - extra-table feature sets, best configuration per set** (7_root_cause_results.json
`extra.feature_sets.best_per_set`; 644 identical cases; display rounding).

| Feature set | Best method | Dev macro-F1 | Fold F1 W35 | Fold F1 W36 | Dev acc@1 | Dev acc@3 | Locked F1 | Locked acc@1 | Locked acc@3 |
|---|---|---|---|---|---|---|---|---|---|
| Base + System event log | Random Forest, λ 0.2 | 0.1924 | 0.1932 | 0.1916 | 0.4905 | 0.8483 | 0.2181 | 0.4444 | 0.8413 |
| Base + Performance categories | NCA (10 dims), k 3, uniform, λ 0.6 | 0.1777 | 0.1764 | 0.1789 | 0.4429 | 0.8447 | 0.1254 | 0.2963 | 0.7407 |
| Base + Disk hygiene / SMART | NCA (10 dims), k 3, uniform, λ 0.6 | 0.1723 | 0.1753 | 0.1694 | 0.4526 | 0.8562 | 0.1396 | 0.3175 | 0.7831 |
| Base + Driver errors | Random Forest, λ 0.4 | 0.1702 | 0.1781 | 0.1624 | 0.5089 | 0.8538 | 0.1623 | 0.3810 | 0.8201 |
| Base + Wi-Fi | Random Forest, λ 0.4 | 0.1680 | 0.1787 | 0.1574 | 0.5154 | 0.8538 | 0.1653 | 0.3862 | 0.8360 |
| Base + Top processes | Random Forest, λ 0.4 | 0.1578 | 0.1760 | 0.1396 | 0.5053 | 0.8502 | 0.1600 | 0.3757 | 0.8254 |
| Base + all extra tables | Random Forest, λ 0.4 | 0.1562 | 0.1740 | 0.1384 | 0.5051 | 0.8510 | 0.1714 | 0.3968 | 0.8307 |
| Base (15 metrics, current) | Random Forest, λ 0.6 | 0.1136 | 0.1236 | 0.1036 | 0.4841 | 0.8491 | 0.0886 | 0.3069 | 0.8307 |
| Base + Battery | Random Forest, λ 0.6 | 0.1136 | 0.1236 | 0.1036 | 0.4841 | 0.8602 | 0.0899 | 0.3122 | 0.8360 |
| Base + Application performance | Random Forest, λ 0.6 | 0.1136 | 0.1236 | 0.1036 | 0.4841 | 0.8481 | 0.0900 | 0.3122 | 0.8254 |
| Extra tables only | Random Forest, λ 0.6 | 0.1082 | 0.1128 | 0.1036 | 0.4812 | 0.8499 | 0.0772 | 0.3016 | 0.8042 |

Feature-set class-prior baseline: dev macro-F1 0.10820587274285326, dev acc@1 0.4812497464811585, dev acc@3
0.8497444530077476 (`extra.feature_sets.baseline`).

**Winner, runner-up, ties.**

* Mode Cd board: winner "Random-forest proximity (min leaf 1) | k=3 | similarity | prior λ=0.4", dev macro-F1
  0.22814915347630604. Runner-up that passes the floor: the same method with λ 0.6. Statistical ties
  (7_root_cause_summary.txt lines 274-286): 0 of 4.
* Mode B: winner "Text Logistic Regression {'C': 10, 'class_weight': 'balanced'}", dev macro-F1 0.35109761078744073;
  locked acc@1 0.6370463078848561, acc@3 0.8973717146433041. Runner-up: Text LR C 3 balanced, 0.3433030404634889.
  Statistical ties (lines 260-273): 3 of 4 (Text LR C 3, Text LR C 1, TF-IDF cosine k 5). Reference method:
  "TF-IDF cosine on ticket text | k=5 | similarity", dev ref P@5 0.538343433037227 (`extra.B.reference_method`,
  `extra.B.reference_p5`).
* Mode C (all causes): winner "Random Forest {'min_samples_leaf': 5, 'class_weight': 'balanced', 'max_depth': None}",
  dev macro-F1 0.1756623347012508. It is not stored in the decision: only Cd becomes `mode_c` and B becomes `mode_b`
  (lines 273-277). The summary says this setting is not used (line 254).
* Feature sets: winner "Base + System event log | Random Forest | prior λ=0.2", dev macro-F1 0.19241871113598863;
  best base set "Random Forest | prior λ=0.6", 0.11362458540630181. Runner-up set: Base + Performance categories.
  `gain` 0.07879412572968682, `wins_every_week` true, `adopt` ["System event log"].

**Adoption rule.** The main boards have no +0.02 rule; the floor plus highest macro-F1 decides. The extra-table check
uses the rule and it passed:

```python
    base_row = next(r for r in out if r["feature_set"].startswith("Base (") and r["label"] == BASE_LABEL)
    best = {}
    for name in sets:
        best[name] = floor_pick([r for r in out if r["feature_set"] == name], base_row)[0]
    b0 = best["Base (15 metrics, current)"]
    contenders = [r for n, r in best.items() if r and n != "Base (15 metrics, current)" and n != "Extra tables only"]
    top = max(contenders, key=lambda r: r["dev_macro_f1"]) if contenders else None
    every = (top is not None and b0 is not None
             and all(a > b for a, b in zip(top["dev_fold_f1"], b0["dev_fold_f1"])))
    gain = top["dev_macro_f1"] - b0["dev_macro_f1"] if top and b0 else None
    # Adopt extras only if they win on EVERY development week AND by a margin larger than week-to-week noise.
    wins = every and gain >= MIN_GAIN
    adopt = []
    if wins:
        name = top["feature_set"]
        adopt = list(C.EXTRA_GROUPS) if name == "Base + all extra tables" else [name.replace("Base + ", "")]
```

(root_cause.py:feature_sets, lines 344-359), then in root_cause.py:run:

```python
    fs_rows, fs_summary = feature_sets(ctx, cases, x_c, scope["Cd"], classes["Cd"], dev_weeks, test_week, lb)
    extra["feature_sets"] = fs_summary
    if fs_summary["adopt"]:
        decision["mode_c"] = {**fs_summary["winner_cfg"], "scope": "device", "extra_groups": fs_summary["adopt"]}
    ctx.decisions["root_cause"] = decision
```

(lines 284-288). Caveat: the adopted config (dev macro-F1 0.19241871113598863 on 644 cases, 9-method panel) is never
compared with the Cd board winner (0.22814915347630604 on 999 cases) on the same rows. Study 11 tests the board winner,
not the adopted config.

**Decision.** artifacts/tuned_params.json `root_cause` (the same as 7_root_cause_results.json `decision`):

* `mode_c`: kind tel_classifier, Random Forest, min_samples_leaf 5, class_weight balanced, max_depth null,
  prior_blend 0.2, scope device, extra_groups ["System event log"]. No `ref_spec`. Reason: the extra-table rule
  passed, so the board winner was replaced.
* `mode_b`: kind text_classifier, Text Logistic Regression, C 10, class_weight balanced, `ref_spec` {"sim": "text"}.
  Reason: highest dev macro-F1 that passes the floor.

**Runtime.** 6.0 min (7_root_cause_summary.txt line 259; timed from just before the folds, root_cause.py line 229, to
the report call, line 289; case building is not included). Older runs: outputs/tuning/run.log line 54 "(root_cause
took 229s)"; outputs/tuning/run_root_cause.log line 17 "(root_cause took 240s)"; both report 204 configurations for
modes C and Cd.

### 9.8 Study 8 - Risk-score calibration and tier cut-offs

**Questions.** Q1: which calibration turns the predictor score into an honest probability? Q2: which rule sets the
Critical / High / Elevated cut-offs so each tier keeps its promised precision on a new week?

**Search space.**

| Part | Values | Where |
|---|---|---|
| Q1 calibrators (in "simplicity" order) | none (raw score), platt, logit, beta, histogram (10 equal-mass bins), isotonic, cv_sigmoid, cv_isotonic | orion_ew/calibration.py module-level `SIMPLICITY`, line 107 |
| Q2 cut-off rules | cumulative (previous), wilson (90% lower bound), bootstrap (median over 200 resamples), probability (calibrated p ≥ target), expected (label-free) | orion_ew/calibration.py `CUTOFF_METHODS`, lines 192-206 |
| Tier targets | Critical 0.80, High 0.60, Elevated 0.40 | orion_ew/config.py `TIER_PRECISION`, line 118 |
| Model | study-2 predictor with profile features (study 10), 400 trees | calibration.py:run lines 65-69 |

Configurations: 8 calibrators; 8 x 5 = 40 calibrator x cut-off pairs (8_calibration_results.json `calibration` has 8
rows, `pairs` has 40). Data: 12,719 devices, 949 positives, over all three weeks (8_calibration_summary.txt line 6).

**Folds and locked week.** Outer folds: each development week is predicted by a model trained on the other
development week (`tr = dev & (wk != w)`, calibration.py:run line 73). Inside the training part, 5-fold stratified
out-of-fold scores (orion_ew/calibration.py:inner_oof, lines 110-117; `INNER_FOLDS = 5`, line 18; seed 42) fit the
calibrator and learn the cut-offs (calibration.py:run_split, lines 43-58). The locked week is scored once (line 79),
report only. The "previous product rule" reference on the locked week uses raw scores of the same tuned model (line
108).

**Metric and rules.**

* Q1: lowest mean development Brier. Methods within 1% of the best Brier count as tied; the first in simplicity
  order wins (`TIE = 0.01`, line 21; lines 90-91).
* Q2: for the chosen calibrator only, the lowest mean development precision shortfall over tiers and folds (a tier
  that flags nobody counts as a full miss, calibration.py:tier_eval lines 24-33). Pairs within +0.01 of the lowest
  count as tied; the one that flags most devices wins (lines 102-104).

```python
    best_brier = min(r["dev_brier"] for r in cal_rows)
    chosen_cal = next(r for r in cal_rows if r["dev_brier"] <= best_brier * (1 + TIE))
```

(calibration.py:run, lines 90-91)

```python
    cands = [r for r in pair_rows if r["cal"] == chosen_cal["key"]]
    min_sf = min(r["dev_shortfall"] for r in cands)
    chosen_cut = max((r for r in cands if r["dev_shortfall"] <= min_sf + 0.01), key=lambda r: r["dev_flagged"])
```

(calibration.py:run, lines 102-104)

**Results Q1 - all 8 calibrators** (8_calibration_results.json `calibration`; dev Brier full value, others display
rounding).

| Simplicity order | Method | Dev Brier | Fold Brier W35 | Fold Brier W36 | Locked Brier | Locked ECE |
|---|---|---|---|---|---|---|
| 1 | none (raw score) | 0.09302346404084283 | 0.091797 | 0.09425 | 0.0912 | 0.1475 |
| 2 | platt | 0.06523447613260502 | 0.06831 | 0.062159 | 0.0667 | 0.0066 |
| 3 | logit | 0.06516583368228715 | 0.06803 | 0.062301 | 0.0669 | 0.0063 |
| 4 | beta | 0.06510285785333797 | 0.067969 | 0.062237 | 0.0672 | 0.0077 |
| 5 | histogram | 0.06574701390189935 | 0.068411 | 0.063083 | 0.0699 | 0.0061 |
| 6 | isotonic | 0.06517889640388148 | 0.068177 | 0.06218 | 0.0669 | 0.0060 |
| 7 | cv_sigmoid | 0.06529272067700628 | 0.068243 | 0.062342 | 0.0666 | 0.0064 |
| 8 | cv_isotonic | 0.06511257569007024 | 0.068138 | 0.062087 | 0.0667 | 0.0077 |

**Results Q2 - the 5 cut-off rules on the chosen calibrator (platt)** (8_calibration_results.json `pairs` with
`cal` = platt; sorted by dev shortfall).

| Cut-off rule | Dev shortfall | Dev flagged (mean per tier) | Locked shortfall | Locked flagged |
|---|---|---|---|---|
| bootstrap | 0.48260869565217396 | 21.333333333333332 | 0.4666666666666666 | 32.666666666666664 |
| probability | 0.48494623655913977 | 5.5 | 0.26666666666666666 | 20.0 |
| cumulative | 0.5516129032258065 | 10.333333333333334 | 0.4666666666666666 | 32.333333333333336 |
| expected | 0.553551912568306 | 10.166666666666666 | 0.4666666666666666 | 37.333333333333336 |
| wilson | 0.6 | 0.0 | 0.6 | 0.0 |

The table of all 40 pairs is in 8_calibration_summary.txt lines 97-139.

**Winner, runner-up, ties.**

* Q1: the lowest dev Brier is beta, 0.06510285785333797. "none" is not within 1%; platt is, and it is first in
  simplicity order, so platt wins. Runner-up by Brier: beta (then cv_isotonic, logit, isotonic, which are also below
  platt). Statistical ties (8_calibration_summary.txt lines 157-169): beta is marked "better" than platt (diff -0.0001,
  95% CI -0.0003 to -0.0000, p 0.044); cv_isotonic, logit and isotonic are tied.
* Q2: bootstrap has the lowest dev shortfall. Probability is within the +0.01 window (0.48494623655913977 vs
  0.48260869565217396) but flags fewer devices (5.5 vs 21.333333333333332), so bootstrap wins. Runner-up: probability.
* All shortfalls are large. On the locked week Critical and High flag no devices for the chosen pair; Elevated flags
  98 at cut-off 0.271, precision 55% (8_calibration_summary.txt lines 90-92). The study has no "must meet the target"
  rule.

**Adoption rule.** Not used. The two tie rules above decide.

**Decision.** Platt calibration and the bootstrap-median cut-off rule. Reason: Q1 tie rule (within 1% of the best
Brier, simplest wins) and Q2 tie rule (within 0.01 of the lowest shortfall, most devices flagged).
artifacts/tuned_params.json `calibration` = `{"method": "platt", "tiers": "bootstrap"}`, the same as
8_calibration_results.json `decision`.

**Runtime.** 0.2 min (8_calibration_summary.txt line 156). Older run: logs/tuning_profile_run.log line 133
"(calibration took 10s)".

### 9.9 Study 9 - Onset features

**Question.** Do "onset" features (is a problem starting?) help predict device-health tickets? Onset = per metric,
(mean of the last 3 readings - mean of the earlier ones) / the device's own standard deviation (onset.py module
docstring, lines 4-5).

**Search space** (orion_ew/tuning/onset.py:run, line 50).

| Feature set | Columns |
|---|---|
| Base (135) | `C.FEATURE_COLS` |
| Base + onset (150) | base + 15 onset columns |
| Onset only (15) | onset columns only |

Onset window ends `C.GAP` days before the reference date and is `lookback - GAP` long (lines 47-48). Model: the
study-2 predictor, no profile columns (onset.py:score, lines 35-36). Configurations: 3 (9_onset_results.json `rows`).

**Rows.** `hw_rows` = device-health positives + clean controls (`label_any == 0`); devices with other tickets are left
out (line 45). 9,186 devices, 949 positives (9_onset_summary.txt line 6).

**Folds and locked week.** Exactly two directional folds: train on W35 and test on W36 ("fold0"), then train on W36
and test on W35 ("fold1") (line 55). Report only: train on both development weeks, test on 2026-W37 (line 56), plus a
paired bootstrap CI (1000 resamples, `BOOT`, line 21), a specificity check and a lead-time check on the locked week.
Note: "fold0" here is W35 -> W36, while in studies 1-2 the first fold value is the W35 validation fold.

**Metric and rule.** Mean of the two fold AUCs (line 69). Adoption rule: gain ≥ `MIN_GAIN = 0.02` (line 20) AND
better on both folds:

```python
    b, o = rows[0], rows[1]
    gain = o["dev_auc"] - b["dev_auc"]
    both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
    adopt = bool(gain >= MIN_GAIN and both)
```

(onset.py:run, lines 73-76; the decision is stored at lines 111-112).

**Results - all 3 sets** (9_onset_results.json `rows`; base and onset full values).

| Set | Fold0 AUC (W35 -> W36) | Fold1 AUC (W36 -> W35) | Dev AUC | Locked AUC | Locked AP | Locked P@25 |
|---|---|---|---|---|---|---|
| Base (135) | 0.7255450465187233 | 0.7233461253325193 | 0.7244455859256214 | 0.7608745608414167 | 0.3707 | 92% |
| Base + onset (150) | 0.7244966751335277 | 0.7234268021455671 | 0.7239617386395474 | 0.7565238526636764 | 0.3640 | 92% |
| Onset only (15) | 0.5444 | 0.5379 | 0.5411 | 0.5351 | 0.1476 | 40% |

Locked-week AUC difference (base + onset minus base), 95% CI: [-0.01152550986587723, 0.0029178359148859653]
(`test_auc_diff_ci`). Specificity and lead-time tables: 9_onset_summary.txt lines 24-41.

**Winner, runner-up, ties.**

* Winner (kept): Base (135). Runner-up: Base + onset (150).
* `gain` -0.00048384728607397953; `wins_both_weeks` false. Onset is lower on fold0 (0.7244966751335277 vs
  0.7255450465187233) and higher on fold1 (0.7234268021455671 vs 0.7233461253325193).
* Statistical ties (study 11 block, 9_onset_summary.txt lines 48-56): Base + onset is "tied". That block re-scores on
  different rows (all `hw_frame` rows, including other-ticket devices) and shows base 0.6537 vs onset 0.6575, i.e.
  onset ahead (see Discrepancies).

**Adoption rule.** Applied and failed: the gain is negative and onset does not win on both folds.

**Decision.** Onset features NOT adopted. artifacts/tuned_params.json `features.onset` = false, the same as
9_onset_results.json `decision`.

**Runtime.** 0.3 min (9_onset_summary.txt line 47). Older run: logs/tuning_profile_run.log line 77 "(onset took 17s)".

### 9.10 Study 10 - Device profile features

**Question.** Does the device's static profile (model, manufacturer, chassis, OS) add to its telemetry?

**Search space** (orion_ew/tuning/profile.py:run, lines 33-34; reference baseline lines 52-59).

| Feature set | Columns | Profile encoding |
|---|---|---|
| Telemetry (135) | `C.FEATURE_COLS` | - |
| Telemetry + profile (139) | telemetry + `C.PROFILE_COLS` | target-encoded inside the predictor |
| Profile only (4) | `C.PROFILE_COLS` | target-encoded |
| Baseline: hardware-model ticket rate (reference, not in the rule) | ticket rate of each hardware model in the training part (`BL.scores(...)["base_hw_model_rate"]`, line 54) | - |

`C.PROFILE_COLS` = profile_model, profile_manufacturer, profile_chassis, profile_os (orion_ew/config.py lines
192-194). Target encoding: orion_ew/estimators.py:with_profile (lines 165-173), a cross-fitted `TargetEncoder`.
Model: the study-2 predictor. Configurations: 3 feature sets + 1 reference (10_profile_results.json `rows` has 4
entries).

**Rows.** `hw_frame` (device-health positives against controls and other-ticket devices) (line 29). 12,719 devices,
949 positives (10_profile_summary.txt line 6). These are not the same rows as study 9.

**Folds and locked week.** The same two directional folds as study 9 (line 35). Report only: train on both
development weeks, test on 2026-W37 (line 36), plus a paired bootstrap CI.

**Metric and rule.** Mean of the two fold AUCs (line 49). Adoption rule: gain ≥ `MIN_GAIN = 0.02` (line 21) AND
better on both folds; compared with "Telemetry (135)" only:

```python
    b, o = rows[0], rows[1]
    gain = o["dev_auc"] - b["dev_auc"]
    both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
    adopt = bool(gain >= MIN_GAIN and both)
    ci = paired_diff_ci(y[test], scores[("Telemetry (135)", 2)], scores[("Telemetry + profile (139)", 2)])
    decision = {"profile": adopt}
    ctx.decisions.setdefault("features", {}).update(decision)
```

(profile.py:run, lines 61-67)

**Results - all 4 rows** (10_profile_results.json `rows`; full values).

| Set | Fold0 AUC (W35 -> W36) | Fold1 AUC (W36 -> W35) | Dev AUC | Locked AUC | Locked AP | Locked P@25 |
|---|---|---|---|---|---|---|
| Telemetry (135) | 0.6543941889652266 | 0.6529079008882656 | 0.6536510449267461 | 0.6834702327160331 | 0.2368 | 68% |
| Telemetry + profile (139) | 0.6965404343555605 | 0.6864781050335048 | 0.6915092696945326 | 0.708446167463158 | 0.2577 | 72% |
| Profile only (4) | 0.6538591758056287 | 0.646531868474365 | 0.6501955221399969 | 0.67437038943082 | 0.2099 | 80% |
| Baseline: hardware-model ticket rate | 0.6730686354880218 | 0.677540906965872 | 0.6753047712269469 | 0.7097532865927476 | 0.2390 | 60% |

Locked-week AUC difference (telemetry + profile minus telemetry), 95% CI: [0.011555371007919498,
0.03950822791383319] (`test_auc_diff_ci`).

**Winner, runner-up, ties.**

* Winner: Telemetry + profile (139). `gain` 0.03785822476778655; `wins_both_weeks` true (0.6965404343555605 >
  0.6543941889652266 and 0.6864781050335048 > 0.6529079008882656).
* Runner-up among the model rows: Telemetry (135). The reference baseline (hardware-model ticket rate) is second by
  dev AUC (0.6753047712269469) and is above the winner on the locked week (0.7097532865927476 vs 0.708446167463158);
  it is not part of the rule.
* Statistical ties (10_profile_summary.txt lines 33-41): 0 of 1; Telemetry (135) is "worse" (diff -0.0379, 95% CI
  -0.0480 to -0.0275).

**Adoption rule.** Applied and passed: the gain is above 0.02 and the winner is better on both folds.

**Decision.** Profile features adopted. artifacts/tuned_params.json `features.profile` = true, the same as
10_profile_results.json `decision`. Studies 8 and 6 (and production via `C.PROFILE`, orion_ew/config.py line 195)
then use the profile columns. Study 2 chose the predictor settings without them.

**Runtime.** 0.1 min (10_profile_summary.txt line 32). Older run: logs/tuning_profile_run.log line 83 "(profile took
4s)".

### 9.11 Study 11 - Significance and statistical ties

**Question.** Is each study's winner clearly better than its closest alternatives? This study chooses nothing.

**Search space / what is tested** (orion_ew/tuning/significance.py).

| Item | Value | Where |
|---|---|---|
| Options per study | `TOP = 5` (winner + 4 runners-up); studies 9 and 10: the 2 feature sets | line 30; s_two_sets lines 264-283 |
| Bootstrap resamples | `B = 1000`, seed 42 | lines 31, 36 |
| Two-fold studies (1, 2, 3, 4, 7, 8, 9, 10) | paired bootstrap of rows inside each development fold (stratified for binary targets), difference = mean over folds, 95% percentile CI, two-sided p | significance.py:paired, lines 34-60 |
| Fusion (study 5) | corrected resampled t-test on the 25 saved fold AUCs | significance.py:s_fusion, lines 183-204 |
| Tie rule | tied = the 95% CI of the difference contains 0 | lines 58, 201 |

Configurations: 10 comparisons (11_significance_results.json `studies` has 10 entries; `n_boot` 1000, `top` 5).

**Folds and locked week.** Every comparison uses the study's development data only (week folds, the saved fusion
folds, development memory and queries for root cause). The locked week is not used.

**Metric and rule.** Each study's own selection metric (table below). No selection is made; `run` (lines 287-313)
rewrites the "STATISTICAL TIES WITH THE WINNER (T16)" block in each study summary (significance.py:append_to_study,
lines 336-352) and writes its own files.

**Results - all 10 comparisons** (copied from 11_significance_summary.txt lines 10-20; tied counts match
11_significance_results.json).

| Study | Winner | Runners-up tied | Metric |
|---|---|---|---|
| 1_windows | 21d lookback, >=14d data | 4 of 4 | ROC-AUC (on the devices every window keeps) |
| 2_predictor | Extra Trees: class_weight=balanced, max_depth=None, min_samples_leaf=5, n_estimators=400 | 4 of 4 | ROC-AUC |
| 3_text | Logistic Regression: C=10, class_weight=None, min_df=1, ngram_range=[1, 2], sublinear_tf=False | 3 of 4 | ROC-AUC on unseen ticket templates |
| 4_kg | cases p80 k=30 | 0 of 4 | combined useful accuracy |
| 5_fusion | Text only (Signal A) | 4 of 4 | ROC-AUC over 25 device-grouped folds (corrected resampled t-test) |
| 7_root_cause (B) | Text Logistic Regression {'C': 10, 'class_weight': 'balanced'} | 3 of 4 | macro-F1 (mode B) |
| 7_root_cause (Cd) | Random-forest proximity (min leaf 1) \| k=3 \| similarity \| prior λ=0.4 | 0 of 4 | macro-F1 (mode Cd) |
| 8_calibration | Platt (sigmoid on score) | 3 of 4 (beta is "better") | Brier score (lower is better) |
| 9_onset | Base telemetry (135) | 1 of 1 | ROC-AUC |
| 10_profile | Telemetry + profile (139) | 0 of 1 | ROC-AUC |

Per-option values, differences, CIs and p-values: 11_significance_summary.txt lines 22-140 (also repeated at the end
of each study summary).

**Winner, runner-up, ties.** Not applicable (no selection). Main reading: in 7 of the 10 comparisons at least one
runner-up is tied with the winner, so those winners are "best under the study's rule", not "significantly best"
(11_significance_summary.txt lines 141-146).

**Adoption rule.** Not applicable.

**Decision.** None. Nothing from this study is written to artifacts/tuned_params.json. final.py:run (lines 143-150)
copies the tie lists into the decision record.

**Runtime.** 3.5 min (11_significance_summary.txt line 147).

### 9.12 Discrepancies (section 9)

1. **Two "identical" decision records differ.** final.py:run (lines 160-161) writes 6_final_summary.txt and
   0_TUNING_SUMMARY.txt as copies. Item 4 (lines 35-37) differs: 6_final says the KG was chosen "on the untouched
   week"; 0_TUNING says "on the development weeks; the untouched week is reported only". kg.py:run (line 134) selects
   on development folds, so the 0_TUNING wording is right. 0_TUNING_SUMMARY.txt has file time 2026-10-11 16:59 but
   "Generated: 2026-10-10 13:51:44"; `git diff` shows the wording change was made later in final.py (line 108).
2. **Item 8 of the decision record is wrong about Brier.** 0_TUNING_SUMMARY.txt lines 91-93 (text from final.py:run,
   lines 152-159) say Platt has the "lowest development Brier of 8 methods". In 8_calibration_results.json beta
   (0.06510285785333797), cv_isotonic (0.06511257569007024), logit (0.06516583368228715) and isotonic
   (0.06517889640388148) are all lower than platt (0.06523447613260502). Platt won by the 1% tie rule
   (calibration.py lines 90-91). Study 11 marks beta "better" (p 0.044).
3. **Production mode C is not the config the records describe.** Item 7a (0_TUNING_SUMMARY.txt lines 40-43) and the
   mode Cd significance test describe the board winner (RF proximity, k 3, λ 0.4; locked acc@1 34.0%, acc@3 77.2%).
   artifacts/tuned_params.json `root_cause.mode_c` is the extra-table winner (RF classifier, λ 0.2, System event log),
   set by root_cause.py:run lines 286-287. Its own locked-week numbers (644-case subset) are `test_acc1`
   0.4444444444444444 and `test_acc3` 0.8412698412698413 (7_root_cause_results.json
   `extra.feature_sets.best_per_set["Base + System event log"]`).
4. **`mode_c` has no `ref_spec`.** tuned_params.json `root_cause.mode_b` has `ref_spec` {"sim": "text"}; `mode_c` has
   none. root_cause.py lines 267-272 attach it to the board winner; the override at line 287 builds a new dict
   without it.
5. **Onset summary contradicts itself.** 9_onset_summary.txt main table (lines 17-20): base 0.7244 > onset 0.7240. The
   appended study-11 block (lines 48-56): base 0.6537 < onset 0.6575. Study 9 uses `hw_rows` (onset.py line 45);
   significance.py:s_two_sets (lines 264-283) uses all `hw_frame` rows, although its docstring (lines 3-4) promises
   "the SAME development rows".
6. **`tied` has two types in 11_significance_results.json.** For 5_fusion the values are strings ("True"); for all
   other studies they are booleans. final.py:run line 147 tests `if x["tied"]`, which is also true for the string
   "False". No wrong output in this run (all four fusion runners-up are "True").
7. **The run logs are from older runs.** outputs/tuning/run.log and outputs/tuning/run_root_cause.log (2026-10-04) and
   logs/tuning_profile_run.log (2026-10-09) do not match the 10 Oct results. Examples: run.log line 9 has 30 d / 14 d
   as best window (CV AUC 0.7211) vs 1_windows_results.json 21 d / 14 d (0.6400687372711668); run.log line 56
   "previous config AUC 0.7096 -> tuned config AUC 0.7104" vs 6_final_summary.txt 0.6783 / 0.7084; both root-cause
   logs show 204 configurations per C mode vs 813; logs/tuning_profile_run.log line 82 profile "gain +0.0408" vs
   10_profile_results.json 0.03785822476778655.
8. **Hard-coded counts in report text.** 7_root_cause_summary.txt line 225 says "13 extra Orion tables" (from
   root_cause.py line 468); orion_ew/config.py `EXTRA_GROUPS` (lines 95-106) has 8 groups. The root_cause.py docstring
   (line 5) says "26 classifier configurations"; orion_ew/memory.py `TELEMETRY_CLASSIFIERS` (lines 275-292) has 24.
9. **Two different "previous" references.** 8_calibration_summary.txt lines 82 and 93-95 ("Previous product rule":
   Elevated cut-off 0.738, locked precision 64%, 33 flagged) use raw scores of the tuned Extra Trees + profile model on
   the 21 d / 14 d window (calibration.py line 108). 6_final_summary.txt line 19 ("Previous": 0.560, 61%, 31) uses the
   old Random Forest on 30 d / 7 d (final.py lines 20-23, 57).
10. **KG summary prints the wrong AUC for the tie-break.** The "KG AUC" column of 4_kg_summary.txt (lines 25-61) is
    the locked-week `kg_auc` (winner 0.5946465856792756). The tie-break is `dev_kg_auc` (kg.py line 134; winner
    0.5460978442330382), which is not printed.
11. **KG record has no baseline caveat.** 0_TUNING_SUMMARY.txt lines 35-37 call the KG "best of 36 settings". The
    winner is below both development baselines (issue 0.5392433653303219 vs 0.568746470920384; fix
    0.3284188034188034 vs 0.41959706959706955). The "HONEST NOTE" (4_kg_summary.txt lines 69-71) covers only issue
    type on the locked week.
12. **Stale progress labels.** windows.py line 15 "[tune 1/6]", predictor.py line 16 "[tune 2/6]", text.py line 25
    "[tune 3/6]", kg.py line 105 "[tune 4/6]", fusion_study.py line 112 "[tune 5/6]", root_cause.py line 220
    "[tune 7/7]"; there are 11 studies. run_tuning.py docstring (lines 4-5) lists 8 of them.
13. **Code is newer than the results.** The results were written 2026-10-10 13:33-13:51. calibration.py, common.py,
    onset.py, predictor.py, profile.py, significance.py and run_tuning.py have file time 2026-10-10 15:31; final.py
    2026-10-11 16:58. `git status` shows 6 of these files modified since the last commit (2026-10-09) and profile.py and
    significance.py untracked. All code citations in this section are to the current files.
14. **B02 line reference.** docs/full_report/B02_code_tuning.md puts windows.py `LOOKBACKS` / `MIN_COVERAGES` at
    lines 9-10; they are at lines 10-11.

### 9.13 Could not verify (section 9)

* Runtimes of studies 1-6 and the total runtime of the 10 Oct run (no saved log; those summaries have no runtime
  line).
* The locked-week device and positive counts for the two configurations of study 6 (computed in
  final.py:score_config, not saved).
* Whether the adopted `mode_c` config beats the mode Cd board winner on the same cases (no head-to-head in the files).
* The exact code that produced the 10 Oct results (see Discrepancy 13); in particular whether profile.py and
  significance.py changed after they ran (untracked in git).
* Who changed 0_TUNING_SUMMARY.txt after the run, and whether anything besides lines 35-37 changed (only compared
  with 6_final_summary.txt).
* Whether the 10 Oct results came from one full `python run_tuning.py` call. The JSON file times follow the
  `STUDIES` order (13:33 to 13:51), which fits one run, but `--only` runs cannot be ruled out. Whether the pipeline
  re-run (`run_pipeline.py --from labels`) followed is not recorded here.
* How production builds "System event log" features for alerted devices that have no extra-table data (pipeline code
  not read for this section).


