# Issue B, round 1: build record

Direct model (B) for issue prediction: a PC on a Saturday reference day, which of 8 issues opens a ticket within 14 days. Everything below was produced by the package `ew.issue_b` (src/ew/issue_b/), the contest `configs/contests/issue_b.yaml` and the tests in tests/unit/test_issue_b.py. No existing candidate, contest YAML or stored result was edited. W37-W41 (test) and W42-W43 (live) were not scored; freeze and score-locked were not run.

## Commands run, in order

1. `python -m ew.issue_b population`
1. `python -m ew.issue_b frame`
1. `python -m ew.issue_b gate`
1. `python -m ew.issue_b run`
1. `python -m ew.issue_b measure`
1. `python -m ew.issue_b charts`
1. `python -m ew.issue_b audit`
1. `python -m ew.issue_b doc <audit text> <test text> <snapshot text>`
1. `make audit`
1. `PYTHONPATH=src .venv/bin/python -m pytest -q tests`
1. `make snapshot NAME=ISSUE_B_R1`

Log: results/_runs/logs/issue_b.log. Inventory: docs/build_log/ISSUE_B_INVENTORY.md. Inputs: docs/build_log/ISSUE_B_INPUTS.csv (and ISSUE_B_INPUTS_TABLE_COVERAGE.csv). Split and purge: ISSUE_B_SPLIT.md. Gate: ISSUE_B_GATE.md / .csv. Report tables and charts: reports/issue_b/.

## Counts

- Population P rebuilt from the stores: 3,954,917 tickets, 139,987 tied to a PC, 1,668 conflicts removed, **129,987 in P** (EDA: 129,987, equal); the weekly ticket count of each of the 8 issues for W05-W43 equals docs/eda/issues/T3a_weekly_counts.csv in all 312 cells (results/issue_b/population/population_vs_eda_T3a.csv).
- Rows per block (reference day = Saturday, W22-W41):

| block | rows | cases | purged |
|---|---|---|---|
| test | 121788 | 2388 | 0 |
| train | 138747 | 6607 | 24381 |
| validation | 126327 | 2477 | 0 |

- Positive rows per issue and block (train after purge):

| issue | train | validation | test |
|---|---|---|---|
| Battery / charger | 91.000 | 43.000 | 39.000 |
| Boot / power | 355.000 | 188.000 | 162.000 |
| Crash / blue screen / restart | 445.000 | 199.000 | 180.000 |
| Disk space / storage | 594.000 | 314.000 | 353.000 |
| Driver reinstall | 1372.000 | 422.000 | 272.000 |
| Freezing / hanging | 417.000 | 302.000 | 364.000 |
| Slow / unresponsive | 2510.000 | 1192.000 | 1335.000 |
| Wi-Fi | 1033.000 | 135.000 | 83.000 |

- Validation tickets scored once each: validation tickets 1,787, tickets with a row 1,345, tickets without a row 442, tickets without resolution time 119.

## Choices made where the brief left room (all changeable)

1. **Purge** is applied to training rows (label window reaching the first Monday of the validation block: the W30 and W31 Saturdays are dropped from training); validation and test rows that reach the next block are counted and kept, because validation rows fit nothing and the brief scores W36 tickets (W36 resolution times, stale pull), which needs the W36 Saturday row. Flag `reaches_next_block` is saved.
2. **Gradient boosting = XGBoost**: its grid names (learning rate, depth, trees) are the brief's; HistGradientBoosting, LightGBM and CatBoost are the other boosting families of the contest (not run).
3. **Matched healthy rows**: per Saturday and per number of days with readings in the 43-day window, `healthy_per_case` x the cases with that number of days (20 for training, 50 for validation and test), chosen by a salted hash; weight = healthy PCs of the stratum / rows kept. Models are fitted without row weights (as in the current frame); weights are used for the weighted AUC and Brier.
4. **Standardised variant** = every daily value (readings and event counts) divided within its own ISO week by that week's fleet mean and SD (registry-population PCs) before the window summaries.
5. **Test block**: built, counted and saved (rows and inputs) but never read by a model (`frame.load_block` refuses it). Building its inputs read telemetry days of W40-W41 and its labels used tickets opened after 28 Sep directly from the stores, not through the project's freeze-marker loaders; the brief asked for the test block to be built. The freeze marker was not created.
6. **Per-issue hit**: a ticket of issue i is a hit for issue i when i is among the 3 highest scores of its row; the overall rate counts either issue of a two-issue ticket.
7. **Classifiers** are the project's own (`ew.predictor.families.make_classifier`), median imputer, scaler for logistic regression; rule C6 is not used. Class weights: balanced (XGBoost: scale_pos_weight = healthy rows / case rows).

## What did not match

- Positive rows are not tickets. Every difference between frame positives and the EDA ticket counts is explained in ISSUE_B_GATE.md (two Saturdays per ticket, repeat tickets of a PC in one window, PCs outside the registry population or with fewer than 7 days of readings). The population and the weekly issue counts match the EDA exactly.
- The events and system-events tables cover 100% of the eligible PCs in every week W22-W41 and show no difference between cases and matched healthy rows (0.0 points): the older non-neutrality of d3_events (before 5 Feb) does not appear.
- No input column was dropped by the EDA input rules (constant, over 90% empty, duplicate, missing in a week): the KEEP list of docs/eda/orion/INPUT_COLUMNS.csv already excluded them; 264 inputs remain (117 core + 147 event inputs).

## Results on validation (W32-W36)

Best setting per algorithm against the three reference rules:

| algorithm | setting | top3_right_issue_rate | top3_ci_low | top3_ci_high | top1_right_issue_rate | hours_saved | hours_saved_share |
|---|---|---|---|---|---|---|---|
| random_forest | max_depth=8, min_samples_leaf=5, n_estimators=500 | core_events | week | 0.841 | 0.819 | 0.860 | 0.505 | 65868.642 | 0.757 |
| xgboost | learning_rate=0.03, max_depth=3, n_estimators=500 | core_events | week | 0.836 | 0.817 | 0.855 | 0.491 | 62415.895 | 0.718 |
| logistic_regression | C=1 | core_events | week | 0.776 | 0.755 | 0.800 | 0.373 | 60124.761 | 0.691 |
| reference_b_own_last3 |  | 0.734 | 0.709 | 0.758 | 0.526 | 35420.644 | 0.407 |
| reference_a_train_top3 |  | 0.674 | 0.646 | 0.699 | 0.464 | 31891.427 | 0.367 |
| reference_c_random3 |  | 0.405 | 0.379 | 0.431 | 0.129 | 39421.944 | 0.453 |

Per issue (top-3 hit rate of that issue's tickets; `overall_best_setting_top3` is the overall best setting; `best_setting_top3` picks, per issue, the setting that names that issue most often, so it can reach 1.0 by always naming the issue: read it as a ceiling, not as skill):

| issue | validation_tickets | validation_positive_rows | flag_under_30_validation_positives | overall_best_setting_top3 | best_setting_top3 | reference_a_train_top3_top3 | reference_b_own_last3_top3 | reference_c_random3_top3 |
|---|---|---|---|---|---|---|---|---|
| Slow / unresponsive | 624 | 1192 | False | 0.997 | 1.000 | 1.000 | 1.000 | 0.370 |
| Freezing / hanging | 159 | 302 | False | 0.767 | 0.811 | 0.000 | 0.082 | 0.390 |
| Crash / blue screen / restart | 106 | 199 | False | 0.434 | 0.632 | 0.000 | 0.066 | 0.406 |
| Boot / power | 95 | 188 | False | 0.389 | 0.611 | 0.000 | 0.063 | 0.326 |
| Disk space / storage | 171 | 314 | False | 0.836 | 0.883 | 0.000 | 0.404 | 0.304 |
| Driver reinstall | 234 | 422 | False | 0.919 | 0.991 | 1.000 | 0.996 | 0.406 |
| Wi-Fi | 70 | 135 | False | 0.143 | 0.829 | 1.000 | 0.971 | 0.443 |
| Battery / charger | 23 | 43 | False | 0.478 | 0.522 | 0.000 | 0.043 | 0.348 |

ROC-AUC and Brier per issue for the best setting of each algorithm are in reports/issue_b/auc_brier_per_issue_best_settings.csv (24 rows); all settings ranked in settings_ranked_with_reference_rules.csv (99 rows).

## Checks

- **Audit.** `python -m ew.issue_b audit` (the same row, prediction-file and job checks as `make audit`, applied to results/issue_b): 768 jobs expected (192 settings x 4 frame variants), 768 stored, **0 missing**, 0 not ok, 0 incomplete rows. `make audit` itself reports FAILED because 9 older contests (gap, window, metric_detectors, log_detectors, seq_detectors, fusion, predictor, addons, learning_curve) already had jobs with no row; issue_b is not in `run_order` of configs/project.yaml (not edited), so `make audit` does not check it.
- **Tests.** tests/unit: 1,451 passed, 1 failed (tests/unit/test_layout.py::test_no_versioned_names_in_new_tree: file names `_v4`/`_v6` in docs/eda/step0/dict, from step 0, not from Issue B), 129 deselected and run apart: tests/unit/test_extended_grids.py 127 passed, 2 skipped. tests/unit selected files incl. the 6 new tests of tests/unit/test_issue_b.py: 651 passed. tests/smoke and tests/toy: 13 passed. tests/gates: g1, g2, g3, g4 pass; g5 has 1 failure and g6 to g7 and the gate_g5/g6/g7 files did not complete: the gate tests write up to about 9 GB of temporary files, which took free disk under the 15 GB stop line of the brief (lowest seen 14.4 GB) and under the project's own 15.5 GB floor, so the run was stopped each time. They need more free disk than the machine has.
- **Snapshot.** `make snapshot NAME=ISSUE_B_R1` -> _snapshots/2026-10-28_0621_ISSUE_B_R1 (426 files, MANIFEST.sha256).
- **Free disk.** 13.8 GB at the end, below the 15 GB line of the brief, because of leftover temporary files of the test runs (pytest-of-<user> in the system temp folder, about 8 GB); the Issue B files themselves are 1.6 GB (results/issue_b) and 281 MB of frames. Nothing was deleted.

