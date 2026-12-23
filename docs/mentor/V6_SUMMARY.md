# The v6 model: setup, tests and results (for the mentor)

Written for: the thesis mentor, who knows the project aim but not the model files. Every number below is copied from a saved file; the file path stands beside each table, and the same tables are in `docs/mentor/*.csv` with the source path on each row where rows come from different files. Where a number was not saved, the cell says "not found". Nothing was retrained or rescored for this note.

**Two things carry the name v6, so every table says which one it is.**
- **Frozen v6** (23 Oct): the model that was tuned, frozen and scored on the locked test. It was built on a 5-week frame (W35-W39; 38,588 rows). Files: `_archive/models_old/v6/2026-10-23/`, `_archive/reports_old/v6/`, `_archive/outputs/tuning_v6/`.
- **The reference forest on frame R1** (25 Oct): the *same settings* (45-day window, same forest) trained on the larger frame R1 (W05-W39; 485,056 rows). The new plan starts from it (mean validation AUC 0.7832), and the new code reproduces it (section 7). Files: `_archive/runs/2026-10-25_11g/`, `docs/PLAN.md`.

## 1. What v6 is

Source for the facts in this table is named in the last column.

| item | frozen v6 | reference forest on frame R1 | source |
|---|---|---|---|
| population | uniform fleet download: 303,299 Windows desktops and laptops of 373,884 PCs (Macs 39,996, virtual machines 29,380, other chassis 1,086, not Windows 113, ambiguous names 10 left out) | same population, plus the weeks W05-W30 | `_archive/reports_old/v6/population.json`; `docs/PLAN.md` section 2 |
| rows | **38,588** (W35-W39) after 2,324 rows with fewer than 7 days of data were dropped from 40,912 sampled rows | **485,056** (W05-W39) | `_archive/models_old/v6/2026-10-23/model_card.json` (`build`); `_archive/runs/2026-10-25_11g/step0f_frame.json` |
| cases (label 1) | **776** | **9,636** | same two files |
| healthy rows per case | 50 requested per case and week, picked by a salted hash, never by outcome; kept 37,812 healthy rows = 48.7 per case (derived: 38,588 - 776) | 50 requested; 475,420 healthy rows = 49.3 per case (derived: 485,056 - 9,636) | `model_card.json`; `docs/PLAN.md` section 2.5 |
| weights | sample_weight = 1 / sampling rate (rates 0.2565-0.2604 per week) | weight 1/rate | `model_card.json` (`build.sampling`); `docs/PLAN.md` |
| weeks | 5: 2026-W35 to W39 | 35: W05 to W39 | `model_card.json` (`training_weeks`); `docs/PLAN.md` |
| reference-day design | **ticket day** (the v6 design): each case is referenced on its ticket day | Saturday for W05-W34, ticket day for W35-W39 | `docs/OPEN_QUESTIONS.md` line 99; `docs/PLAN.md` section 2.5 |
| label | a linked Orion-related ticket (the old files call it a device-health ticket, label rules v5) opened within **14 days** after the reference day; physical damage left out; known problems left out of scoring | same | `docs/PLAN.md` section 2.3-2.5; `_archive/docs_old/MODELS.md` |
| ticket links | full name, text name, serial (cases by link: text name 325, serial 284, full name 173 in the 5 weeks) | full name, short name, serial, text name | `_archive/reports_old/v6/population.json`; `docs/PLAN.md` section 2.3 |
| window and gap | look-back **45 days**, ending **3 days** before the reference day (43 calendar days); at least **7 days** with data | same | `_archive/models_old/v6/2026-10-23/tuned_params.json`; `_archive/docs_old/MODELS.md` line 18; `docs/PLAN.md` section 2.5 |
| inputs | **135** = 15 daily readings x 9 summaries (cpu_kernel, cpu_queue, cpu_util, crash_count, disk_free, disk_pct, event_appcrash, event_mem, event_netlat, event_netoutage, event_total, mem_pressure, mem_util, perf_score, uptime; summaries mean, min, max, std, first, last, slope, delta, cusum). No input group added (14 tested, none kept; `input_groups` is empty) | same 135 | feature list read from the frozen forest `model.joblib` (`feature_cols`); `model_card.json`; `_archive/models_old/v6/2026-10-23/addons.json` |
| model | Random Forest | Random Forest, same settings, 400 trees | `tuned_params.json`; `_archive/runs/2026-10-25_11g/variants/11g_step_0f_frame_R1/R1__s0.json` |
| hyperparameters | n_estimators **400 in the tuning runs, 2,000 in the frozen model**; max_depth none; max_features sqrt; min_samples_leaf 5; class_weight balanced; criterion gini; bootstrap true; min_samples_split 2; max_leaf_nodes none; random_state 42 | same parameters, 400 trees | `tuned_params.json`, `model_card.json` (`predictor`), parameters read from the frozen forest in `model.joblib` |
| missing readings | a reading missing for the whole window is filled from random training PCs that have it (setting `missing: donor`; scoring averages 5 fills), so missing is never a risk signal | same (`donor`) | `_archive/docs_old/DECISIONS.md` line 99; `model_card.json` |
| calibration | logit scaling (Brier 0.0192 against 0.0211 raw on the folds) | not applied (AUC only) | `_archive/outputs/tuning_v6/8_calibration_results.json` |
| training weeks of the frozen model | W35-W39, all five, after the settings were chosen on the forward folds | each fold trains on all weeks before the validation week (30 to 34 weeks) | `model_card.json`; `_archive/runs/2026-10-25_11g/variants/11g_step_0f_frame_R1/R1__s0.json` |

Facts that disagree between files, kept as found: `population.json` shows 38,828 rows with window 30 days / 3 days (the window before tuning); the tuned window 45 / 7 gives 38,588 rows (`model_card.json`, `1_windows_results.json`). The 2,000-tree forest is the frozen model; the tuning and the folds below use 400 trees.

## 2. How it was tested

| item | frozen v6 | frame R1 |
|---|---|---|
| folds | four forward folds: train W35 -> validate W36; W35-W36 -> W37; W35-W37 -> W38; W35-W38 -> W39. Score = mean over the 4 validation weeks | four forward folds: train W05-W35 -> W36; W05-W36 -> W37; W05-W37 -> W38; W05-W38 -> W39 |
| purge | none needed: the ticket-day design has no label window reaching into the validation week | Saturday rows whose label window reaches the validation Monday are purged: 17,065 W34 rows (338 cases) from the W36 fold, none in the others |
| validation weeks | W36, W37, W38, W39 (validation cases 156, 163, 144, 127) | W36, W37, W38, W39 (validation rows 7,527 / 7,544 / 6,928 / 5,997, cases 155 / 159 / 142 / 121) |
| label cut-off | tickets read only up to 27 Sep 2026; the W39 validation cases therefore see a shorter horizon (the fleet tier file shows 5 days) | same cut-off |
| locked test | W40-W41 (reference days 28 Sep - 11 Oct): never read by tuning | not used in the 11g runs |
| live check | W42-W43 (reference days 12 - 21 Oct) | not used |
| selection rules | add-on rule: mean gain at least +0.02 and better on 3 of 4 folds; switching a setting at +0.005, raised to +0.008 after the noise study (paired standard error about 0.006) | switching rule +0.008 and 3 of 4 folds, with a paired bootstrap interval |

Sources: `_archive/models_old/v6/2026-10-23/model_card.json` (`protocol`, `label_cutoff`); `_archive/reports_old/v6/tiers_sample_estimate.json` (validation cases); `docs/build_log/SPLIT_NUMBERS.md` (frame R1 folds and purge); `docs/PLAN.md` section 2.6; `_archive/runs/2026-10-25_11g/variants/11g_step_0f_frame_R1/R1__s0.json`; `_archive/reports_old/v6/locked_test/SCORED.json`; `_archive/reports_old/v6/fleet_tiers.json`; `_archive/docs_old/thesis/STUDIES.md` (noise study S9).

## 3. Validation results per fold

### 3a. Frozen v6 (best Random Forest setting, 400 trees)

| validation week | trained on | ROC-AUC | PR-AUC (AP) | Recall@50 | precision@25 | hits in top 25 (precision x 25) | validation examples (sample) | device-health cases |
|---|---|---|---|---|---|---|---|---|
| 2026-W36 | W35 | 0.738 | 0.0567 | not found | 0.12 | 3 | 7814 | 156 |
| 2026-W37 | W35-W36 | 0.7357 | 0.0733 | not found | 0.12 | 3 | 7983 | 163 |
| 2026-W38 | W35-W37 | 0.7772 | 0.0769 | not found | 0.16 | 4 | 7269 | 144 |
| 2026-W39 | W35-W38 | 0.8043 | 0.1043 | not found | 0.28 | 7 | 6380 | 127 |
| mean of 4 |  | 0.7638 | 0.0778 | not found | 0.17 |  |  |  |
| std of the 4 fold AUCs |  | 0.0286 |  |  |  |  |  |  |

Sources: ROC-AUC per fold `_archive/outputs/tuning_v6/2_predictor_results.json` (`families.Random Forest.all_combos[0].fold_aucs`); PR-AUC and precision@25 per fold `_archive/outputs/tuning_v6/10_profile_results.json` (row "Telemetry (135)"; the four AP values average to 0.0778, equal to `cv_ap`); validation sizes `_archive/reports_old/v6/tiers_sample_estimate.json`. PR-AUC is measured on the 50:1 sample (about 2% positives), so it is not a fleet precision. **Recall@50 per fold: not found** (only precision@25 was saved for this frame). **Confidence intervals of the validation scores: not found** (only the standard deviation of the 4 fold AUCs, 0.0286, is saved). Table: `docs/mentor/v6_validation_folds.csv`. Chart: `figures/fig1_validation_per_fold.png`.

### 3b. The reference forest on frame R1 (same settings; seeds 0, 1, 2)

| seed | validation week | train rows | train cases | validation rows | validation cases | ROC-AUC | PR-AUC (AP) | precision@50 | Recall@50 (hits in top 50 / cases) | precision@100 | fleet precision top 0.5% |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 2026-W36 | 439995 | 8721 | 7527 | 155 | 0.7736 | 0.0668 | 0.1 | 0.0323 | 0.12 | 0.0328 |
| 0 | 2026-W37 | 464587 | 9214 | 7544 | 159 | 0.767 | 0.1019 | 0.2 | 0.0629 | 0.17 | 0.0598 |
| 0 | 2026-W38 | 472131 | 9373 | 6928 | 142 | 0.7961 | 0.0886 | 0.2 | 0.0704 | 0.15 | 0.0429 |
| 0 | 2026-W39 | 479059 | 9515 | 5997 | 121 | 0.796 | 0.1333 | 0.24 | 0.0992 | 0.23 | 0.0902 |
| 0 | mean of 4 |  |  |  |  | 0.7832 | 0.0977 |  | 0.0662 |  |  |
| 1 | 2026-W36 | 439995 | 8721 | 7527 | 155 | 0.7639 | 0.0624 | 0.1 | 0.0323 | 0.13 | 0.0328 |
| 1 | 2026-W37 | 464587 | 9214 | 7544 | 159 | 0.7798 | 0.1051 | 0.18 | 0.0566 | 0.17 | 0.0598 |
| 1 | 2026-W38 | 472131 | 9373 | 6928 | 142 | 0.7908 | 0.0901 | 0.18 | 0.0634 | 0.14 | 0.0649 |
| 1 | 2026-W39 | 479059 | 9515 | 5997 | 121 | 0.8033 | 0.1331 | 0.26 | 0.1074 | 0.22 | 0.0902 |
| 1 | mean of 4 |  |  |  |  | 0.7844 | 0.0977 |  | 0.0649 |  |  |
| 2 | 2026-W36 | 439995 | 8721 | 7527 | 155 | 0.7668 | 0.0645 | 0.1 | 0.0323 | 0.13 | 0.0257 |
| 2 | 2026-W37 | 464587 | 9214 | 7544 | 159 | 0.7809 | 0.106 | 0.2 | 0.0629 | 0.17 | 0.0598 |
| 2 | 2026-W38 | 472131 | 9373 | 6928 | 142 | 0.7965 | 0.087 | 0.14 | 0.0493 | 0.14 | 0.0429 |
| 2 | 2026-W39 | 479059 | 9515 | 5997 | 121 | 0.7913 | 0.133 | 0.28 | 0.1157 | 0.21 | 0.0902 |
| 2 | mean of 4 |  |  |  |  | 0.7839 | 0.0976 |  | 0.065 |  |  |

Sources: `_archive/runs/2026-10-25_11g/variants/11g_step_0f_frame_R1/R1__s0.json`, `R1__s1.json`, `R1__s2.json` (AUC, AP, precision@50, precision@100, fleet precision in the top 0.5%); Recall@50 = hits in the top 50 / cases, computed here from the saved per-PC predictions `_archive/runs/2026-10-25_11g/predictions/11g_step_0f_frame_R1/R1__s0.parquet` (s1, s2) and equal to the saved precision@50 x 50 / cases for every fold; the AUC recomputed from the predictions equals the saved AUC to 9 digits. The mean AUCs over the four folds are 0.7832 / 0.7844 / 0.7839 for seeds 0 / 1 / 2 (`step0f_frame.json`). Confidence intervals: not saved for these scores (paired bootstrap intervals exist only for differences, section 5). Table: `docs/mentor/v6_validation_reference_forest_R1.csv`. Charts: `figures/fig1_validation_per_fold.png`, `figures/fig4_curves_reference_forest_R1_validation.png` (ROC and precision-recall curves from the saved predictions). Per-fold curves for the frozen v6 on its own frame: **not found** (its fold predictions were not saved).

![per fold](figures/fig1_validation_per_fold.png)

![curves on R1](figures/fig4_curves_reference_forest_R1_validation.png)

## 4. Locked test and live check (frozen v6, scored once on 23 Oct)

**What was scored.** The frozen model `models/v6/2026-10-23` scored every fleet PC that was not a known problem, one row per PC and week, 353,381 rows in all: locked test W40-W41 = 177,862 rows (reference days 28 Sep - 11 Oct, 156 cases); live check W42-W43 = 175,519 rows (12 - 21 Oct, 138 cases). A case is a device-health ticket within 14 days after the reference day (W43's horizon is only 2 days, tickets to 21 Oct). The model was scored once: `SCORED.json` is stamped 2026-10-23 19:39:08 and the results file was written at 19:54. Sources: `_archive/reports_old/v6/locked_test/2026-10-23/results.json`; `_archive/reports_old/v6/locked_test/SCORED.json`; row counts, dates and case counts read from `_archive/reports_old/v6/locked_test/2026-10-23/predictions.parquet` (scores and labels only; no PC names were read out).

"Unseen PCs" are PCs that were not among the training examples (column `seen` is false in `predictions.parquet`; 140,780 of the 177,862 locked-test rows). "Store PCs" are PCs that were in an earlier store pull. ROC-AUC with 95% intervals (stratified bootstrap, 200 resamples above 50,000 rows, otherwise 1,000). "v5.3" and "v4" are scored on the rows where those models have a score (175,510 of 177,862 in the locked test); "PC-model rate" is the hardware model's historic rate used as the score.

| group | rows | cases | base rate | v6 ROC-AUC (95% interval) | v5.3 | v4 | PC-model rate | v6 PR-AUC |
|---|---:|---:|---:|---|---|---|---|---:|
| locked test W40-W41, all PCs | 177,862 | 156 | 0.00088 | **0.733 (0.693-0.777)** | 0.699 (0.657-0.736) | 0.608 (0.567-0.643) | 0.715 (0.674-0.759) | 0.0049 |
| live check W42-W43, all PCs | 175,519 | 138 | 0.00079 | **0.812 (0.782-0.838)** | 0.715 (0.680-0.754) | 0.629 (0.588-0.667) | 0.751 (0.706-0.785) | 0.0039 |
| locked test, store PCs | 13,872 | 155 | 0.01117 | **0.682 (0.639-0.726)** | 0.655 (0.611-0.697) | 0.561 (0.520-0.599) | 0.662 (0.620-0.706) | 0.0380 |
| live check, store PCs | 13,251 | 135 | 0.01019 | **0.770 (0.733-0.801)** | 0.679 (0.636-0.719) | 0.594 (0.553-0.631) | 0.702 (0.658-0.742) | 0.0367 |
| locked test, PCs never in the training pulls (unseen) | 140,780 | 108 | 0.00077 | **0.731 (0.683-0.777)** | 0.706 (0.665-0.751) | 0.603 (0.548-0.649) | 0.699 (0.646-0.748) | 0.0042 |
| live check, unseen PCs | 138,559 | 105 | 0.00076 | **0.815 (0.781-0.846)** | 0.713 (0.664-0.756) | 0.613 (0.576-0.653) | 0.735 (0.690-0.779) | 0.0038 |

Source: `_archive/reports_old/v6/locked_test/2026-10-23/results.json`. All 15 groups with every model are in `docs/mentor/v6_locked_live.csv`; DeLong p-values in `docs/mentor/v6_locked_live_delong.csv`. PR-AUC is small because the base rate is under 0.1%; v6's PR-AUC is 5.6 times the base rate in the locked test (0.00494 / 0.000877) and 5.0 times in the live check. Recall@50 for these two periods is not a saved measure (the alert-list recall is below).

Paired DeLong tests (first model minus second), all PCs:

| group | comparison | difference | DeLong p |
|---|---|---:|---:|
| locked test W40-W41: all PCs | v6_vs_pc_model_rate | +0.0178 | 0.431 |
| locked test W40-W41: all PCs | v6_vs_v4 | +0.1314 | 1.99e-08 |
| locked test W40-W41: all PCs | v6_vs_v5.3 | +0.0406 | 0.0129 |
| live check W42-W43: all PCs | v6_vs_pc_model_rate | +0.0608 | 0.0011 |
| live check W42-W43: all PCs | v6_vs_v4 | +0.1825 | 3.39e-15 |
| live check W42-W43: all PCs | v6_vs_v5.3 | +0.0965 | 1.68e-07 |

Source: same file. Against the PC-model rate the locked-test difference is not significant (p 0.43); against v4 and v5.3 it is.

**Weekly alert list of 50 on the test weeks** (Monday lists; High = top 10):

| period | list day | horizon (days) | PCs scored | device-health PCs in horizon | model | hits in list of 50 | precision | recall | lift | precision (any ticket) | warning days of hits |
|---|---|---|---|---|---|---|---|---|---|---|---|
| locked test W40-W41 | 2026-09-28 | 14 | 286495 | 274 | v6 | 1 | 0.02 | 0.0036 | 20.912 | 0.02 | [6] |
| locked test W40-W41 | 2026-09-28 | 14 | 286495 | 274 | pc_model_rate | 0 | 0.0 | 0.0 | 0.0 | 0.04 | [] |
| locked test W40-W41 | 2026-10-05 | 14 | 286968 | 288 | v6 | 1 | 0.02 | 0.0035 | 19.9283 | 0.02 | [10] |
| locked test W40-W41 | 2026-10-05 | 14 | 286968 | 288 | pc_model_rate | 1 | 0.02 | 0.0035 | 19.9283 | 0.08 | [8] |
| live check W42-W43 | 2026-10-12 | 9 | 285445 | 198 | v6 | 1 | 0.02 | 0.0051 | 28.8328 | 0.02 | [3] |
| live check W42-W43 | 2026-10-12 | 9 | 285445 | 198 | pc_model_rate | 1 | 0.02 | 0.0051 | 28.8328 | 0.06 | [1] |
| live check W42-W43 | 2026-10-19 | 2 | 283426 | 45 | v6 | 0 | 0.0 | 0.0 | 0.0 | 0.0 | [] |
| live check W42-W43 | 2026-10-19 | 2 | 283426 | 45 | pc_model_rate | 0 | 0.0 | 0.0 | 0.0 | 0.0 | [] |

Source: `_archive/reports_old/v6/test_list_design.json`. Two lists per period, few hits: indicative only.

![locked and live](figures/fig3_locked_live_auc.png)

![curves locked and live](figures/fig5_curves_locked_live.png)

Curves: `figures/fig5_curves_locked_live.png` are drawn from the saved `predictions.parquet`; the AUC and PR-AUC recomputed from it equal the saved values to 9 digits for v6 in both periods. The v4, v5.3 and PC-model curves use only the rows where that model has a score. Not found: a "never looked at" estimate: PCs never in a store pull hold 1 case in the locked test and 3 in the live check (`_archive/docs_old/RESULTS.md`, "Why there is no clean 'never looked at' estimate").

## 5. Everything compared with v6 or the reference forest

One row per setting tried. Blocks: **A** frozen-v6 frame (reference: the frozen v6 settings, 0.7638); **B** the 11d, 11d2 and 11c checks of the label, gap, sampling and caller link (each study's own reference, stated in the block line); **C** 11c; **D** 11e (inputs built in other ways; reference 0.7486); **E** 11f (frame corrections; reference R0 or R1); **F** 11g on frame R1 (reference forest 0.7832). In block F, "ref" rows means the setting was scored on the same validation rows as the reference, "own" rows on its own validation rows (needed when the label itself changes). The margin is setting minus reference where both scores exist, or the gain the study saved. **Scores from different blocks are not comparable**: each block is a different frame or label set. The source file of every row is in `docs/mentor/v6_comparisons.csv`; the blocks are compiled from `_archive/outputs/tuning_v6/*.json`, `_archive/runs/2026-10-23_v6_addons/progress.json`, `_archive/reports_old/v6/baselines_folds.json`, `_archive/reports_old/v6/studies/*.json`, `_archive/runs/2026-10-24_*`, `_archive/runs/2026-10-25_11g/step1_setup.json` and `_archive/docs_old/thesis/STUDIES.md`.

| blk | what was compared | setting tested | score | reference score | margin | kept or not |
|---|---|---|---:|---:|---:|---|
| **A** | *A frozen-v6 frame (ref: Random Forest 0.7638)* | | | | | |
| A | algorithm family | Most frequent class (no skill), best of 1 settings | 0.5 | 0.7638 | -0.2638 | not kept (no-skill floor) |
| A | algorithm family | Gaussian NB, best of 4 settings | 0.6467 | 0.7638 | -0.1171 | not kept (Random Forest chosen) |
| A | algorithm family | Logistic Regression, best of 32 settings | 0.7201 | 0.7638 | -0.0437 | not kept (Random Forest chosen) |
| A | algorithm family | Linear SVM, best of 16 settings | 0.7081 | 0.7638 | -0.0557 | not kept (Random Forest chosen) |
| A | algorithm family | SGD, best of 72 settings | 0.7192 | 0.7638 | -0.0446 | not kept (Random Forest chosen) |
| A | algorithm family | K-Nearest Neighbors, best of 16 settings | 0.6782 | 0.7638 | -0.0856 | not kept (Random Forest chosen) |
| A | algorithm family | Decision Tree, best of 48 settings | 0.7012 | 0.7638 | -0.0626 | not kept (Random Forest chosen) |
| A | algorithm family | Extra Trees, best of 24 settings | 0.7635 | 0.7638 | -0.0003 | not kept (Random Forest chosen) |
| A | algorithm family | Hist Gradient Boosting, best of 36 settings | 0.756 | 0.7638 | -0.0078 | not kept (Random Forest chosen) |
| A | algorithm family | LightGBM, best of 48 settings | 0.7604 | 0.7638 | -0.0034 | not kept (Random Forest chosen) |
| A | algorithm family | XGBoost, best of 48 settings | 0.7622 | 0.7638 | -0.0016 | not kept (Random Forest chosen) |
| A | algorithm family | Random Forest, 400 trees, depth 20 (previous product setting) | 0.7622 | 0.7638 | -0.0016 | not kept (chosen no-depth-limit setting is +0.0016 better) |
| A | boosting library rule (+0.02 on every week) | LightGBM; gain per week vs Random Forest -0.0017 / +0.0062 / +0.0003 / -0.0183 | 0.7604 | 0.7638 | -0.0034 | not adopted |
| A | boosting library rule (+0.02 on every week) | XGBoost; gain per week vs Random Forest +0.0050 / +0.0053 / +0.0001 / -0.0169 | 0.7622 | 0.7638 | -0.0016 | not adopted |
| **A** | *A frozen-v6 frame, window study with Extra Trees (ref: 45 d / 7 d 0.7635)* | | | | | |
| A | window look-back / minimum days with data | 45 d / 7 d | 0.7635 | 0.7635 | +0.0000 | kept |
| A | window look-back / minimum days with data | 30 d / 7 d | 0.7607 | 0.7635 | -0.0028 | not kept |
| A | window look-back / minimum days with data | 45 d / 3 d | 0.7587 | 0.7635 | -0.0048 | not kept |
| A | window look-back / minimum days with data | 30 d / 3 d | 0.7578 | 0.7635 | -0.0057 | not kept |
| A | window look-back / minimum days with data | 14 d / 7 d | 0.7447 | 0.7635 | -0.0188 | not kept |
| A | window look-back / minimum days with data | 14 d / 3 d | 0.7427 | 0.7635 | -0.0208 | not kept |
| **A** | *A frozen-v6 frame (ref: 135 inputs 0.7638)* | | | | | |
| A | input group added | eventlog (42 inputs); better on 4/4 weeks | 0.7688 | 0.7638 | +0.0051 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_smart (38 inputs); better on 4/4 weeks | 0.7669 | 0.7638 | +0.0031 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_driver_errors (11 inputs); better on 2/4 weeks | 0.7634 | 0.7638 | -0.0004 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_top_process (11 inputs); better on 4/4 weeks | 0.7732 | 0.7638 | +0.0094 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_system_events (47 inputs); better on 1/4 weeks | 0.7608 | 0.7638 | -0.0030 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_battery (20 inputs); better on 4/4 weeks | 0.771 | 0.7638 | +0.0073 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_wifi (11 inputs); better on 1/4 weeks | 0.7612 | 0.7638 | -0.0026 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | profile (7 inputs); better on 4/4 weeks | 0.7734 | 0.7638 | +0.0096 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | network_dhcp (20 inputs); better on 2/4 weeks | 0.7651 | 0.7638 | +0.0013 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | static (5 inputs); better on 1/4 weeks | 0.7611 | 0.7638 | -0.0026 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | network_adapter (56 inputs); better on 3/4 weeks | 0.7711 | 0.7638 | +0.0073 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | versions (26 inputs); better on 2/4 weeks | 0.7715 | 0.7638 | +0.0077 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_app_perf (18 inputs); better on 3/4 weeks | 0.7147 | 0.7638 | +0.0172 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | health_event_details (18 inputs); better on 4/4 weeks | 0.7146 | 0.7638 | +0.0172 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | risk + PC-model rate (combined model) | 0.7767 | 0.7638 | +0.0129 | not kept (rule +0.02) |
| **A** | *A frozen-v6 frame (ref: 135 inputs, that study's own base run)* | | | | | |
| A | input group added | device profile (4 inputs); better on 4/4 weeks | 0.783 | 0.7638 | +0.0192 | not kept (rule +0.02 and 3 of 4) |
| A | input group added | onset features (15 inputs); better on 3/4 weeks | 0.7684 | 0.7645 | +0.0039 | not kept (rule +0.02 and 3 of 4) |
| **A** | *A frozen-v6 frame (ref: 135 inputs 0.7638)* | | | | | |
| A | input group added | own-normal z-scores; better on 1/4 weeks |  |  | -0.0000 | not kept (rule) |
| A | input group added | PC-model rate as one input; better on 4/4 weeks |  |  | +0.0092 | not kept (rule +0.02) |
| **A** | *A frozen-v6 frame (ref: v6 0.7638)* | | | | | |
| A | earlier model on the same folds | v4 settings (window 30/3, Random Forest depth 10) | 0.7573 | 0.7638 | -0.0065 | reference point only |
| A | earlier model on the same folds | v5.3 settings (window 30/3, Extra Trees) | 0.7578 | 0.7638 | -0.0060 | reference point only |
| A | earlier model on the same folds | PC-model rate only (no telemetry) | 0.7281 | 0.7638 | -0.0357 | reference point only |
| **A** | *A frozen-v6 frame (ref: classifier 0.771, W36-W39 cohort design)* | | | | | |
| A | survival models | Random survival forest 0.767; Cox 0.707 (means over 4 weeks) | 0.767 | 0.771 | -0.0040 | not kept (classifier at least as good) |
| **A** | *A frozen-v6 frame (ref: standard model 0.7638)* | | | | | |
| A | model on visible failure types only | visible-types-only model | 0.7638 | 0.7638 | +0.0000 | not kept (every type ranks above 0.60) |
| **A** | *A frozen-v6 frame (calibration: Brier score on the folds, lower is better)* | | | | | |
| A | calibration method | None (raw score) | 0.0211 | 0.0211 | +0.0000 | reference (raw score) |
| A | calibration method | Logit scaling | 0.0192 | 0.0211 | -0.0019 | kept |
| **B** | *11d frame (ref: current setting of that study, mean AUC 0.753)* | | | | | |
| B | label horizon | 7 days | 0.757 | 0.753 | +0.0040 | not kept (within noise; keep 14 d) |
| B | label horizon | 30 days | 0.747 | 0.753 | -0.0060 | not kept (within noise; keep 14 d) |
| B | warning gap | 1 day | 0.754 | 0.753 | +0.0010 | not kept (keep 3 d) |
| B | warning gap | 7 days | 0.52 | 0.753 | -0.2330 | not kept (keep 3 d) |
| B | warning gap | 14 days | 0.657 | 0.753 | -0.0960 | not kept (keep 3 d) |
| B | healthy examples per case | 20:1 | 0.757 | 0.754 | +0.0030 | not kept (keep 50:1) |
| B | healthy examples per case | 100:1 | 0.755 | 0.754 | +0.0010 | not kept (keep 50:1) |
| **B** | *11d2 frame (caller-link labels; ref: 3 d / 14 d / 50:1, mean AUC 0.747)* | | | | | |
| B | label horizon | 7 days | 0.749 | 0.747 | +0.0020 | not kept (keep 14 d) |
| B | label horizon | 30 days | 0.749 | 0.747 | +0.0020 | not kept (keep 14 d) |
| B | warning gap | 1 day | 0.751 | 0.747 | +0.0040 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 2 days | 0.748 | 0.747 | +0.0010 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 4 days | 0.716 | 0.747 | -0.0310 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 5 days | 0.726 | 0.747 | -0.0210 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 6 days | 0.705 | 0.747 | -0.0420 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 7 days | 0.704 | 0.747 | -0.0430 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 10 days | 0.717 | 0.747 | -0.0300 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | warning gap | 14 days | 0.734 | 0.747 | -0.0130 | not kept (keep 3 d; at 4 d the cases fall from 661 to 91) |
| B | healthy examples per case | 20:1 | 0.754 | 0.747 | +0.0070 | not kept (keep 50:1) |
| B | healthy examples per case | 100:1 | 0.747 | 0.747 | +0.0000 | not kept (keep 50:1) |
| B | healthy examples per case | all (167:1) | 0.746 | 0.747 | -0.0010 | not kept (keep 50:1) |
| B | label source | caller-linked tickets as extra cases, best of 36 variants (bare id, 14 d, any number of users) | 0.712 | 0.7005 | +0.0115 | adopted at the time (+0.0116 > +0.008), dropped later by the 11c check below |
| **B** | *11c frame (full v6 settings, paired bootstrap)* | | | | | |
| B | label source | caller link, 4 folds (+0.0174 / -0.0050 / +0.0117 / +0.0023); 95% interval [-0.0006, +0.0147]; better on 3/4 |  |  | +0.0066 | dropped (interval includes 0) |
| **B** | *11d frame (ref: current setting of that study, mean AUC 0.753)* | | | | | |
| B | caller link as a way to find the PC | email local part 86.6% / bare id 84.4% linking precision |  |  |  | not adopted (< 90% bar); later decided by training, see the two rows above |
| B | selection metric | rank by average precision instead of AUC: Extra Trees 0.0782 vs Random Forest 0.0778 | 0.0782 | 0.0778 | +0.0004 | not kept (keep AUC; 0.0004 apart) |
| B | simple rule instead of the model (reference here is the v6 model, 0.740) | disk >= 90% rule | 0.604 | 0.74 | -0.1360 | reference point only |
| B | simple rule instead of the model (reference here is the v6 model, 0.740) | crash > 0 rule | 0.525 | 0.74 | -0.2150 | reference point only |
| B | simple rule instead of the model (reference here is the v6 model, 0.740) | low uptime rule | 0.524 | 0.74 | -0.2160 | reference point only |
| B | simple rule instead of the model (reference here is the v6 model, 0.740) | hardware-model rate | 0.723 | 0.74 | -0.0170 | reference point only |
| B | simple rule instead of the model (reference here is the v6 model, 0.740) | any ticket in the horizon (upper bound, unknowable at scoring time) | 0.972 | 0.74 | +0.2320 | reference point only |
| B | one model or several (reference: one model, desktop 0.764) | separate desktop model | 0.756 | 0.764 | -0.0080 | not kept (one model) |
| B | one model or several (reference: one model, laptop 0.680) | separate laptop model | 0.665 | 0.68 | -0.0150 | not kept (one model) |
| B | segment inputs | segment features added (profile features +0.005) |  |  | -0.0005 | not kept |
| **B** | *11d2 frame (caller-link labels; ref: 3 d / 14 d / 50:1, mean AUC 0.747)* | | | | | |
| B | profile gain re-measured | device profile on the updated data; 95% interval [0.001, 0.009] |  |  | +0.0050 | not kept (< +0.02) |
| **B** | *11d frame (ref: current setting of that study, mean AUC 0.753)* | | | | | |
| B | summary types | remove slope / cusum: AUC drops 0.005 / 0.004; remove delta: -0.006 (better without) |  |  |  | kept all 9 |
| **C** | *11c frame (ref: v6 0.7638)* | | | | | |
| C | training weeks (learning curve) | 5 weeks | 0.7639 | 0.7639 | +0.0000 | flat on this frame (reversed on R1, block F) |
| C | training weeks (learning curve) | 9 weeks | 0.7614 | 0.7639 | -0.0025 | flat on this frame (reversed on R1, block F) |
| C | training weeks (learning curve) | 13 weeks | 0.7602 | 0.7639 | -0.0037 | flat on this frame (reversed on R1, block F) |
| C | training weeks (learning curve) | all weeks | 0.7641 | 0.7639 | +0.0002 | flat on this frame (reversed on R1, block F) |
| C | window look-back / minimum days / algorithm | 90 d / 7 d / Extra Trees (best of 50) | 0.7859 | 0.7638 | +0.0221 | not kept: +0.0221 not reproduced on the corrected frame (11f) |
| C | algorithm contest on the 11c data (45 d window, 11e extras); reference = the same family in v6 | XGBoost | 0.7818 | 0.7622 | +0.0196 | not adopted (frame corrected later) |
| C | algorithm contest on the 11c data (45 d window, 11e extras); reference = the same family in v6 | Extra Trees | 0.7805 | 0.7635 | +0.0170 | not adopted (frame corrected later) |
| C | algorithm contest on the 11c data (45 d window, 11e extras); reference = the same family in v6 | Random Forest | 0.7768 | 0.7638 | +0.0130 | not adopted (frame corrected later) |
| C | input group added to XGBoost on the 11c frame (rule +0.02, 3 of 4) | driver + app flags, top 100 each (200 inputs); better on 4/4 |  |  | +0.0217 | kept |
| C | input group added to XGBoost on the 11c frame (rule +0.02, 3 of 4) | 7C pool, top 100 of 475; better on 4/4 |  |  | +0.0257 | kept |
| C | input group added to XGBoost on the 11c frame (rule +0.02, 3 of 4) | fleet versions group; better on 4/4 |  |  | +0.0198 | not kept |
| **D** | *11e frame (data/examples_v6_11d2: 38,410 examples, 870 cases; ref: 135 inputs 0.7486)* | | | | | |
| D | last 3 / 7 / 14 days beside the full window | last 3 days (best of 3); better on 3/4 |  |  | +0.0051 | not kept |
| D | compared with similar PCs (z against hardware model) | minimum 20 rows (best of 3); better on 4/4 |  |  | +0.0089 | not kept |
| D | ratios (per uptime day, disk share, memory) | system errors per uptime day (best of 6); better on 3/4 |  |  | +0.0012 | not kept |
| D | tsfresh automatic summaries | false discovery rate 0.05 (best of 3); better on 3/4 |  |  | +0.0058 | not kept |
| D | names as inputs | ticket rates, cut-off 20, m 0, cross-fitted (best of 10 settings); better on 4/4 |  |  | +0.0148 | not kept |
| D | names as inputs | OS-build flags top 20; better on 1/4 |  |  | -0.0045 | not kept |
| D | names as inputs | ticket rates by leave-one-out (failed approach), cut 20 m 0; better on 0/4 |  |  | -0.1146 | not kept |
| D | near misses together | A: profile + versions + names; better on 4/4 |  |  | +0.0293 | kept at the time |
| D | near misses together | B: event-log templates + detail categories (15% sample); better on 4/4 |  |  | +0.0158 | not kept |
| D | near misses together | D: untested columns (the AD domain carries the gain; flagged as a business-unit prior); better on 4/4 |  |  | +0.0232 | kept at the time |
| D | near misses together | C top 25 of 1,033 extras, by forest importance; better on 4/4 |  |  | +0.0334 | kept at the time |
| D | near misses together | C top 200 of 1,033 extras; better on 4/4 |  |  | +0.0399 | kept at the time |
| D | near misses together | C without the AD domain, top 25; better on 4/4 |  |  | +0.0254 | kept |
| D | neural networks on the 42 x 15 raw days | best CNN combined with the tree model (the CNN alone is -0.0174 against the tree); better on 4/4 |  |  | +0.0064 | not kept |
| D | neural networks on the 42 x 15 raw days | best GRU combined with the tree model (the GRU alone is -0.0257 against the tree); better on 4/4 |  |  | +0.0028 | not kept |
| D | memory pressure inputs | drop the 9 memory-pressure inputs; better on - |  |  | +0.0000 | no change (identical predictions) |
| **D** | *11e frame vs v6 frame* | | | | | |
| D | the frame itself | 11e frame (38,410 examples, 870 cases, caller-link labels) | 0.7486 | 0.7638 | -0.0152 | different frame and labels, not a candidate |
| **E** | *11f frame (R0 = 11c frame rebuilt, mean 0.7597)* | | | | | |
| E | correction of the 11c frame | R1 = all four corrections (v5 labels, serial links, physical damage out, purge); 95% interval [+0.0088, +0.0342]; better on 3/4 |  |  | +0.0204 | R1 adopted as the reference frame |
| E | correction of the 11c frame | serial links in W23-W34; interval [+0.027, +0.051]; better on 4/4 |  |  | +0.0393 | kept (an error corrected) |
| E | correction of the 11c frame | v5 labels in W23-W34; better on - |  |  | +0.0046 | kept (inside noise) |
| E | correction of the 11c frame | physical-damage PCs left out in W23-W34; better on - |  |  | +0.0006 | kept (inside noise) |
| E | correction of the 11c frame | W34 tickets restored; interval [-0.0082, +0.0106]; better on 2/4 |  |  | +0.0016 | kept (inside noise) |
| **E** | *R1 (11f, from W23; ref: Random Forest 45 d 0.7801)* | | | | | |
| E | window / algorithm re-run on the corrected frame | Random Forest depth 10, 45 d | 0.7773 | 0.7801 | -0.0029 | not kept |
| E | window / algorithm re-run on the corrected frame | Extra Trees 45 d | 0.7824 | 0.7801 | +0.0022 | not kept |
| E | window / algorithm re-run on the corrected frame | Random Forest 90 d; interval [-0.0071, +0.0159] | 0.7843 | 0.7801 | +0.0041 | not kept |
| E | window / algorithm re-run on the corrected frame | Extra Trees 90 d; interval [-0.0013, +0.0184], 3/4 | 0.7885 | 0.7801 | +0.0083 | not kept |
| **E** | *R1 (11f; switching rule +0.008 and 3 of 4)* | | | | | |
| E | judgement call tested against R1 | virtual machines in the population |  |  | -0.0010 | kept out of the Windows score (candidate segment) |
| E | judgement call tested against R1 | other chassis / OS unknown in |  |  | -0.0026 | kept out |
| E | judgement call tested against R1 | retired PCs out |  |  | -0.0034 | kept in |
| E | judgement call tested against R1 | clean-PC hold-out 0 |  |  | +0.0009 | kept |
| E | judgement call tested against R1 | every device-health ticket a positive |  |  | +0.0030 | keep the current rule |
| E | judgement call tested against R1 | physical-damage PCs kept |  |  | -0.0013 | kept out |
| E | judgement call tested against R1 | tickets from 1 Jun |  |  | -0.0010 | kept |
| E | judgement call tested against R1 | healthy sample salted by week |  |  | -0.0065 | kept |
| E | judgement call tested against R1 | known-problem rows out of training |  |  | -0.0032 | kept |
| E | judgement call tested against R1 | no W23-W34 rows (5 training weeks); interval [-0.038, -0.015] |  |  | -0.0260 | kept (the Saturday weeks help) |
| E | judgement call tested against R1 | no text-name links; 0/4 folds |  |  | -0.0754 | kept |
| **F** | *R1 from W05 (11g; ref: reference forest 0.7832, seed 0)* | | | | | |
| F | label horizon (days) | 7; better on 0/4; interval [-0.0128, +0.0026]; scored on 'ref' rows | 0.7781 | 0.7832 | -0.0051 | keep the current setting |
| F | label horizon (days) | 30; better on 2/4; interval [-0.0096, +0.0042]; scored on 'ref' rows | 0.7808 | 0.7832 | -0.0024 | keep the current setting |
| F | warning gap (days) | 1; better on 4/4; interval [+0.0011, +0.0195]; scored on 'own' rows | 0.7921 | 0.7832 | +0.0102 | switch |
| F | warning gap (days) | 2; better on 2/4; interval [-0.0029, +0.0115]; scored on 'own' rows | 0.7867 | 0.7832 | +0.0037 | keep the current setting |
| F | warning gap (days) | 4; better on 3/4; interval [-0.0050, +0.0102]; scored on 'own' rows | 0.7848 | 0.7832 | +0.0025 | keep the current setting |
| F | warning gap (days) | 5; better on 2/4; interval [-0.0097, +0.0065]; scored on 'own' rows | 0.7809 | 0.7832 | -0.0019 | keep the current setting |
| F | warning gap (days) | 6; better on 1/4; interval [-0.0154, +0.0011]; scored on 'own' rows | 0.776 | 0.7832 | -0.0069 | keep the current setting |
| F | warning gap (days) | 7; better on 0/4; interval [-0.0153, +0.0023]; scored on 'own' rows | 0.7752 | 0.7832 | -0.0063 | keep the current setting |
| F | warning gap (days) | 10; better on 0/4; interval [-0.0242, -0.0058]; scored on 'own' rows | 0.7681 | 0.7832 | -0.0146 | keep the current setting |
| F | warning gap (days) | 14; better on 0/4; interval [-0.0251, -0.0049]; scored on 'own' rows | 0.7685 | 0.7832 | -0.0145 | keep the current setting |
| F | healthy PCs per case | 20; better on 3/4; interval [-0.0029, +0.0087]; scored on 'ref' rows | 0.7861 | 0.7832 | +0.0029 | keep the current setting |
| F | healthy PCs per case | 100; better on 2/4; interval [-0.0171, -0.0004]; scored on 'ref' rows | 0.7747 | 0.7832 | -0.0085 | keep the current setting |
| F | reference weekday (Saturday design) | Wednesday; better on 1/4; interval [-0.0075, +0.0063]; scored on 'ref' rows | 0.7823 | 0.7832 | -0.0008 | keep the current setting |
| F | reference weekday (Saturday design) | Monday; better on 2/4; interval [-0.0085, +0.0066]; scored on 'ref' rows | 0.782 | 0.7832 | -0.0012 | keep the current setting |
| F | training weeks before each fold (learning curve; the run stopped: only these three sizes exist) | last 5 weeks; 3 seed(s): 0.7677, 0.7726, 0.7621; reference (all weeks) 0.7838 mean of 3 seeds | 0.7675 | 0.7838 | -0.0163 | reference uses all weeks before the fold; more weeks help here |
| F | training weeks before each fold (learning curve; the run stopped: only these three sizes exist) | last 9 weeks; 3 seed(s): 0.7749, 0.7756, 0.7735; reference (all weeks) 0.7838 mean of 3 seeds | 0.7747 | 0.7838 | -0.0091 | reference uses all weeks before the fold; more weeks help here |
| F | training weeks before each fold (learning curve; the run stopped: only these three sizes exist) | last 13 weeks; 1 seed(s): 0.7756; reference (all weeks) 0.7832, seed 0 | 0.7756 | 0.7832 | -0.0076 | reference uses all weeks before the fold; more weeks help here |

Chart: `figures/fig7_comparison_margins.png` (selected rows); `figures/fig2_algorithm_families.png` (the 12 families). Per-family fold values: `docs/mentor/v6_algorithm_families.csv`; the 12 windows x 2 algorithms: `docs/mentor/v6_window_grid.csv`; every add-on group by fold: `docs/mentor/v6_addon_groups.csv`; frame R1 rechecks by fold: `docs/mentor/v6_R1_setup_rechecks.csv`; R1 learning curve: `docs/mentor/v6_R1_learning_curve.csv`. The 11g studies G2 to G10 in `_archive/runs/2026-10-25_11g/STUDIES_prompt_11g.md` (learning curve, windows, algorithm contest, Orion's scores, add-ons, download settings, links, virtual machines, final settings) are marked "Not run yet" there: **not found**.

![families](figures/fig2_algorithm_families.png)

![margins](figures/fig7_comparison_margins.png)

## 6. Earlier results of other parts (older data)

**Older data: v4 era (11 Oct), different splits and a different frame from v6.** They are kept as found and must not be compared number to number with sections 3 to 5. The knowledge-graph rows from the v5 and v5.3 runs (22-23 Oct) are included.

| part | what was measured | method | result | note |
|---|---|---|---|---|
| metric detectors (v4 era, 11 Oct) | device-health ticket 3-9 days ahead, ROC-AUC: W35->W36 / W36->W35 / W35+W36->W37 / W38-W41 | Isolation Forest | 0.535 / 0.565 / 0.558 / 0.512 | unsupervised; thresholds from the selection weeks |
| metric detectors (v4 era, 11 Oct) | same | PCA reconstruction error | 0.536 / 0.554 / 0.559 / 0.525 |  |
| metric detectors (v4 era, 11 Oct) | same | Unusual readings (symptom count) | 0.516 / 0.530 / 0.556 / 0.508 |  |
| metric detectors (v4 era, 11 Oct) | same | CUSUM change detector | 0.484 / 0.532 / 0.557 / 0.508 |  |
| metric detectors (v4 era, 11 Oct) | same | supervised model of the time (v4 production), reference row | 0.698 / 0.688 / 0.714 / 0.656 |  |
| log detectors (v4 era, 11 Oct) | device-health ticket 3-9 days ahead, ROC-AUC (test 29 Aug-4 Sep, 102,317 device-days) | PCA reconstruction error / Isolation Forest / Local Outlier Factor | 0.532 / 0.537 / 0.511 |  |
| log detectors (v4 era, 11 Oct) | same | Markov chain / LSTM next-event / LSTM share outside top 5 | 0.549 / 0.540 / 0.538 |  |
| log detectors (v4 era, 11 Oct) | same | event volume rule / any Critical event rule | 0.552 / 0.521 |  |
| log detectors (v4 era, 11 Oct) | Critical event 1-3 days ahead (test 1-10 Sep), ROC-AUC | PCA / Isolation Forest / any Critical event rule | 0.700 / 0.672 / 0.695 | a different label: not a ticket |
| fusion, unsupervised (v4 era) | ticket 3-9 days ahead, ROC-AUC on 1-10 Sep | log PCA 0.530; telemetry Isolation Forest 0.541; rank average of the two | 0.553 (+0.012 over the better single score, p 0.038) |  |
| fusion, unsupervised (v4 era) | same | log Markov 0.546; telemetry 0.541; rank average | 0.575 (+0.029 over the better single score, p 6.1e-06) |  |
| fusion, supervised (v4 era) | device health vs everyone, ROC-AUC: W35->W36 / W36->W35 / W35+W36->W37 | metrics only / logs only / early fusion / late fusion | 0.698 / 0.688 / 0.714; 0.653 / 0.655 / 0.713; 0.714 / 0.698 / 0.734; 0.695 / 0.693 / 0.732 | early fusion +0.013 on the selection folds: not adopted (rule +0.02) |
| fusion, supervised (v4 era) | prospective W38-W41 (230 device-health cases, 9,453 rows), ROC-AUC vs everyone | metrics only / logs only / early fusion / late fusion | 0.745 / 0.726 / 0.765 (+0.020, p 0.000114) / 0.754 | product rule: not adopted |
| knowledge graph, fix suggestion (v4, W37) | usual fix right, 106 tickets | graph vs always the most common fix | 0.387 (0.300-0.482) vs 0.198 (0.133-0.284); McNemar p 0.00289 | the 38.7% vs 19.8% result |
| knowledge graph, issue type (v4, W37) | likely issue type right, 334 tickets | graph vs always Hardware Fault | 0.512 (0.459-0.565) vs 0.548 (0.494-0.600); p 0.000488 (the majority answer is better) |  |
| knowledge graph, fix suggestion (v5.3 run) | locked test W40-W41, 65 tickets | graph vs always 'Hardware replaced / repaired' | 0.369 (0.262-0.491) vs 0.462 (0.346-0.581); McNemar p 0.0703 | 175 training cases, 997 factor nodes, 4535 edges |
| knowledge graph, fix suggestion (v5.3 run) | live check W42-W43, 14 tickets | graph vs always 'Hardware replaced / repaired' | 0.429 (0.214-0.674) vs 0.357 (0.163-0.612); McNemar p 1 | 175 training cases, 997 factor nodes, 4535 edges |
| knowledge graph, fix suggestion (v5 run) | locked test W40-W41 (76 tickets) / live check W42-W43 (34 tickets) | graph vs always 'Hardware replaced / repaired' | 0.382 (0.281-0.494) vs 0.421, p 0.508 / 0.235 (0.124-0.400) vs 0.412, p 0.0703 | 237 training cases |
| blast radius (v4, W37) | devices sharing an implicated factor vs the rest: hardware model only (device-type reference) | 745 devices (17.8%) | health rate 0.197 inside, 0.054 outside; risk ratio 3.64 (2.98-4.45); within-model AUC 0.500 |  |
| blast radius (v4, W37) | all factor families | 3,938 devices (93.8%) | rate 0.081 inside, 0.058 outside; risk ratio 1.40 (0.85-2.31); AUC of the largest lift 0.650; within-model AUC 0.532 (0.492-0.574) | inside is almost the whole fleet: not selective |
| blast radius (v4, W37) | factor screen after hardware-model adjustment | 518 Benjamini-Hochberg survivors | 357 replicate on W37; 17 stay significant after the hardware-model adjustment (14 app versions, 3 log templates) |  |

Sources (per row in `docs/mentor/v6_older_results.csv`): `_archive/docs_old/full_report/A04_research_and_ticket_side.md` sections 10.2-10.5; `_archive/reports_old/v5.3/kg/results.json`; `_archive/docs_old/RESULTS_v5.md` section 9. `docs/PLAN.md` section 1 quotes the same detectors as "0.52 to 0.61 (metrics) and 0.50 to 0.56 (logs) against ticket labels". The LSTM grid of the log study was not finished when the report was written: **B3 results not found**.

## 7. Reproduction in the new code

The reference forest on frame R1 (earlier result: 0.7832) was rebuilt with the new code and scored again.

| validation week | earlier result as quoted in the plan (4 digits) | earlier result, full digits (11g file, old code) | new code, run G3 | new minus earlier (full digits) | new code, run G4 (predictor contest) | seconds per fold (G3) |
|---|---|---|---|---|---|---|
| 2026-W36 | 0.7736 | 0.7735931948261076 | 0.7735931948261076 | 0.0 | 0.7735931948261076 | 95.9 |
| 2026-W37 | 0.767 | 0.7669702737573613 | 0.7669702737573613 | 0.0 | 0.7669702737573613 | 99.9 |
| 2026-W38 | 0.7961 | 0.7960942786100629 | 0.7960942786100629 | 0.0 | 0.7960942786100629 | 101.2 |
| 2026-W39 | 0.796 | 0.7960206527181587 | 0.7960206527181587 | 0.0 | 0.7960206527181587 | 103.1 |
| mean of 4 | 0.7832 | 0.7831695999779226 | 0.7831695999779226 | 0.0 | 0.7831695999779226 |  |

Sources: `data/cases/g3_reproduction_summary.json` (run G3, written 25 Oct; `docs/build_log/AG3.md`), `data/cases/g4_reproduction_summary.json` (run G4 through the predictor contest; `docs/build_log/AG4.md`), earlier values from `_archive/runs/2026-10-25_11g/variants/11g_step_0f_frame_R1/R1__s0.json`. Mean 0.78317 against 0.7832: difference -0.00003, tolerance 0.006, **passed**. The earlier file holds the four fold AUCs to 16 digits and the new run equals them in every digit (0.7735931948261076, 0.7669702737573613, 0.7960942786100629, 0.7960206527181587), so the new code reproduces the earlier run exactly, not only within the tolerance. The new frame equals the old frame (485,056 keys in both, 0 label, weight, week or input differences; `data/cases/frame_comparison_R1.csv`, `docs/build_log/AG3.md`).

## 8. Top inputs of frozen v6

Not saved as a file of its own. Computed here from the frozen forest `_archive/models_old/v6/2026-10-23/model.joblib` (2,000 trees, 135 inputs; impurity importance read from the forest, which sums to 1) and from the saved Shapley values of the 50 alerts of 21 Oct. Impurity importance favours inputs with many distinct values, so read the ranking as a guide.

Top 25 of 135 inputs:

| rank | input | reading | summary | impurity importance (share of 1) |
|---|---|---|---|---|
| 1 | disk_free_std | disk_free | std | 0.02712 |
| 2 | perf_score_mean | perf_score | mean | 0.02618 |
| 3 | uptime_mean | uptime | mean | 0.02122 |
| 4 | cpu_util_std | cpu_util | std | 0.02018 |
| 5 | event_total_mean | event_total | mean | 0.01754 |
| 6 | event_netoutage_mean | event_netoutage | mean | 0.01617 |
| 7 | cpu_kernel_std | cpu_kernel | std | 0.01612 |
| 8 | event_netoutage_std | event_netoutage | std | 0.01562 |
| 9 | perf_score_min | perf_score | min | 0.01556 |
| 10 | event_netlat_mean | event_netlat | mean | 0.01545 |
| 11 | disk_free_max | disk_free | max | 0.01446 |
| 12 | disk_free_min | disk_free | min | 0.01411 |
| 13 | disk_pct_max | disk_pct | max | 0.01364 |
| 14 | event_netlat_std | event_netlat | std | 0.01301 |
| 15 | cpu_util_cusum | cpu_util | cusum | 0.01255 |
| 16 | mem_util_std | mem_util | std | 0.01222 |
| 17 | uptime_std | uptime | std | 0.01219 |
| 18 | disk_pct_mean | disk_pct | mean | 0.01216 |
| 19 | disk_free_cusum | disk_free | cusum | 0.0117 |
| 20 | disk_pct_last | disk_pct | last | 0.0115 |
| 21 | disk_free_slope | disk_free | slope | 0.01107 |
| 22 | perf_score_std | perf_score | std | 0.01103 |
| 23 | disk_free_mean | disk_free | mean | 0.01091 |
| 24 | disk_free_last | disk_free | last | 0.0109 |
| 25 | event_netlat_cusum | event_netlat | cusum | 0.01084 |

Sum over the 9 summaries of one reading, and over the 15 readings:

| summary | summed impurity importance |
|---|---|
| std | 0.1779 |
| mean | 0.1778 |
| slope | 0.1291 |
| cusum | 0.1235 |
| max | 0.0959 |
| last | 0.0783 |
| delta | 0.077 |
| first | 0.0732 |
| min | 0.0675 |

| reading | summed impurity importance |
|---|---|
| disk_free | 0.1205 |
| perf_score | 0.1 |
| disk_pct | 0.0906 |
| uptime | 0.0893 |
| cpu_util | 0.0857 |
| mem_util | 0.0825 |
| event_total | 0.0758 |
| event_netlat | 0.0722 |
| cpu_kernel | 0.0689 |
| cpu_queue | 0.055 |
| event_netoutage | 0.0547 |
| crash_count | 0.0456 |
| event_appcrash | 0.0378 |
| event_mem | 0.0214 |
| mem_pressure | 0.0 |

Shapley values (the saved `_archive/reports_old/v6/shap_alerts.parquet`: one column per reading for the 50 alerts of 21 Oct): mean absolute value per reading, largest first. This describes why the 50 alerts of one day were raised, not the model in general. The most common top reason in those alerts was disk used (30 alerts) and disk free (17) (`_archive/reports_old/v6/alert_explanations_summary.json`).

| reading (column of shap_alerts.parquet) | mean absolute Shapley value over the 50 alerts of 21 Oct |
|---|---|
| disk_pct | 0.0648 |
| disk_free | 0.05875 |
| perf_score | 0.04859 |
| uptime | 0.03821 |
| cpu_util | 0.02413 |
| event_total | 0.01911 |
| event_netlat | 0.0178 |
| cpu_queue | 0.01728 |
| mem_util | 0.017 |
| cpu_kernel | 0.01429 |
| event_netoutage | 0.01194 |
| crash_count | 0.01039 |
| event_appcrash | 0.00823 |
| event_mem | 0.00477 |
| mem_pressure | 0.00015 |

Sources and charts: `docs/mentor/v6_top_inputs.csv`, `v6_importance_by_reading.csv`, `v6_importance_by_summary.csv`, `v6_shapley_alerts_by_reading.csv`; `figures/fig6_top_inputs.png`. Study S10 in `_archive/docs_old/thesis/STUDIES.md` (ablation on the 11d frame) found slope and cusum the summaries whose removal costs most (0.005 and 0.004 AUC).

![top inputs](figures/fig6_top_inputs.png)

## 9. Charts

All PNG files are in `docs/mentor/figures/`; each is drawn from the CSV tables or saved files named in the section above.

| file | what it shows | data |
|---|---|---|
| `fig1_validation_per_fold.png` | validation ROC-AUC per forward fold, frozen v6 and the reference forest on R1 | section 3 |
| `fig2_algorithm_families.png` | the 12 algorithm families, mean AUC with the fold standard deviation | `v6_algorithm_families.csv` |
| `fig3_locked_live_auc.png` | locked test and live check AUC with 95% intervals, four models | `v6_locked_live.csv` |
| `fig4_curves_reference_forest_R1_validation.png` | ROC and precision-recall curves, four validation weeks, frame R1 | saved predictions of seed 0 |
| `fig5_curves_locked_live.png` | ROC and precision-recall curves of the locked test and live check | saved `predictions.parquet` |
| `fig6_top_inputs.png` | the 15 most important of the 135 inputs | `v6_top_inputs.csv` |
| `fig7_comparison_margins.png` | selected comparisons: margin over each study's reference | `v6_comparisons.csv` |

Not drawn because the data was not saved: ROC and precision-recall curves for the frozen v6 on its own validation folds.

## 10. Not found

- Recall@50 per validation fold for the frozen v6 (only precision@25 and PR-AUC per fold were saved); for the reference forest on R1 it is computed from the saved predictions (section 3b).
- Confidence intervals of the validation scores (frozen v6 and R1); the saved intervals are for the locked test and live check, and for differences between settings.
- ROC and precision-recall curves of the frozen v6 on its validation folds (no saved fold predictions).
- A feature-importance file for v6 (computed from `model.joblib` instead, section 8).
- Frame-R1 studies 11g G2 to G10 (the learning curve stopped after the last 5, 9 and 13 week configurations; windows, algorithm contest, Orion scores, add-ons, download settings, links, virtual machines and final settings are marked "Not run yet").
- The B3 LSTM grid of the log study.
