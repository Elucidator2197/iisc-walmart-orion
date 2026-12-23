# Models

*Written 2026-10-22, v5 / v5.1 added 2026-10-23, from saved files only: `artifacts/tuned_params.json`, `models/v4/MANIFEST.md`,
`outputs/thesis/FROZEN_MODEL.md`, `outputs/thesis/model_card.md` and the selection register
[docs/thesis/MODEL_SELECTION_REGISTER.md](thesis/MODEL_SELECTION_REGISTER.md), which has the evidence behind every
choice (both tuning runs, every candidate, fold scores, ties). Nothing was retrained for this page.*

**Status (23 Oct, evening).** The served model is **v6** (`SERVING_VERSION: v6`): trained on the uniform fleet download
(303,299 Windows desktops and laptops, one pull), labels v5, every device-health case and >= 50 others per case.
v5.3, v5.1, v5 and v4 are kept. Results: [RESULTS.md](RESULTS.md) (v6) and [RESULTS_v5.md](RESULTS_v5.md).

## v6 early-warning predictor (served, 23 Oct)

| | v6 |
|---|---|
| population | uniform fleet download (fleet_uniform), Windows desktops and laptops; store chassis types |
| algorithm | Random Forest: balanced, no depth limit, sqrt features, leaf 5; 400 trees tuned, 2,000 in production |
| window | 45 days back, ending 3 days before the reference day; at least 7 days of data |
| inputs | 135 telemetry inputs; a reading missing for the whole window counts as missing (`MissingAsMissing`) |
| not adopted | onset, profile (+0.019), every add-on group, own-normal z-scores, PC-model rate, survival models |
| calibration | logit scaling (Brier 0.0192 vs 0.0211 raw) |
| list | weekly list of 50 on Mondays (High = top 10, Elevated = next 40), read against 14 days (`configs/serving.yaml`) |
| folds | mean 0.7638 (v4's settings 0.7573, v5.3's 0.7578, PC-model baseline 0.7281) |
| locked test / live check (all fleet PCs) | 0.733 / 0.812 (v5.3 0.699 / 0.715, v4 0.608 / 0.629) |
| files | `models/v6/2026-10-23/` (MANIFEST.md, sha256) |

## v5.1 and v5 early-warning predictor (23 Oct)

| | v5.1 (kept; v5.3 = v5.1 + missing as missing, served) | v5 (kept, not served) |
|---|---|---|
| population | store PCs only (option_a, option_a_topup, sep_incident_pull, sep_controls + oct_extend / backfill_extra); leak check stops any row from new_pcs / text_pcs | all PCs, incl. new_pcs / text_pcs |
| algorithm | Extra Trees: balanced, no depth limit, min_samples_leaf 5; 400 trees tuned, 2,000 in production | same |
| window | 30 days, at least 3 days of data | 30 days, at least 7 days |
| inputs | 135 telemetry inputs; no add-on group (personal and network_dhcp passed the old rule but their gain was pull identification) | 135 telemetry inputs; no add-on group |
| calibration | Platt | Platt |
| labels | v5 (store-device removal, physical-damage flag), up to 27 Sep | same |
| clean fold mean (store PCs) | 0.6535 | 0.6562 (v5 settings retrained on the clean folds); 0.6935 on its own all-PC folds |
| locked test W40-W41, store PCs | 0.619 (95% CI 0.578-0.657); v4 0.613 (p 0.72); PC-model baseline 0.633 | 0.579 (p vs v5.1 < 0.001) |
| unseen store PCs | 0.633; v4 0.672 (p 0.09) | 0.556 |
| live check W42-W43, store PCs | 0.668 (35 device health); v4 0.654 | 0.634 |
| files | `models/v5.1/2026-10-23/` (MANIFEST.md, sha256) | `models/v5/2026-10-23/` |

The locked test had been looked at before v5.1 was built (DECISIONS, 23 Oct), so v5.1's test numbers are a
confirmation check, not an untouched estimate.

## v4 early-warning predictor (device-health ticket soon)

| | v4 (in use) | register |
|---|---|---|
| algorithm | Random Forest: class_weight balanced, max_depth 10, max_features sqrt, min_samples_leaf 5; 400 trees when tuned, **2,000 trees in production** (P12 `STABLE_TREES`) | [study 2](thesis/MODEL_SELECTION_REGISTER.md#2-predictor-algorithm-study-2) |
| inputs | 135 telemetry inputs: 15 daily Orion readings x 9 summaries over the window ([FEATURES.md](FEATURES.md)) | |
| window | 30 days back, ending 3 days before the reference day (28 days used); at least 3 days of telemetry | [study 1](thesis/MODEL_SELECTION_REGISTER.md#1-predictor-window-study-1) |
| onset features | not adopted (gain -0.003, below +0.02) | [study 9](thesis/MODEL_SELECTION_REGISTER.md#9-onset-features-study-9) |
| device profile | not adopted (gain +0.007, below +0.02) | [study 10](thesis/MODEL_SELECTION_REGISTER.md#10-device-profile-study-10) |
| calibration and tiers | Platt; capacity tiers: High = top 10 a day, Elevated = top 50 a day among PCs with no open or recent ticket; others at the same risk = Known problem | [study 8](thesis/MODEL_SELECTION_REGISTER.md#8-calibration-and-tier-rule-study-8) |
| target | v4 label: first device-health ticket; other-ticket PCs and clean PCs are negatives (D11); virtual machines excluded (D10) | [LABELS.md](LABELS.md) |
| locked week | W37 ROC-AUC **0.6834** (2,000 trees; 0.6838 at the tuned 400 trees) | [study 6](thesis/MODEL_SELECTION_REGISTER.md#6-final-check-on-the-locked-week-study-6) |
| files | `artifacts/model.joblib` (production, trained on W35-W37), frozen copy `models/v4/` with checksums | |

**Frozen 13 Sep model** (`artifacts/frozen/2026-09-13/`, [FROZEN_MODEL.md](../outputs/thesis/FROZEN_MODEL.md)): Extra
Trees, 2,000 trees, 21-day window, profile on, labels up to 13 Sep, frozen 9 Oct before any W38-W41 result was seen.
It is the clean out-of-time test on W38-W41 (M5: ROC-AUC 0.692; [m5_frozen_new_weeks.md](../outputs/thesis/results/m5_frozen_new_weeks.md)).
Never retrained.

## Ticket side

| model | v4 setting | register |
|---|---|---|
| text model (P(hardware root cause) from title + description) | TF-IDF (1-2 grams, min_df 1, sublinear tf) + Logistic Regression C = 3; target = how the ticket was fixed (hardware vs software fixes); headline = strict-template AUC 0.972 (D1) | [study 3](thesis/MODEL_SELECTION_REGISTER.md#3-text-model-study-3) |
| text + telemetry fusion | text only (Signal A); telemetry did not add | [study 5](thesis/MODEL_SELECTION_REGISTER.md#5-text--telemetry-fusion-study-5) |
| root cause, new ticket (mode B) | text Logistic Regression C = 3, balanced; reference blend alpha 0.9 with cosine telemetry similarity (`tuned_params.json`) | [study 7](thesis/MODEL_SELECTION_REGISTER.md#7-root-cause-memory-modes-b-and-c-incl-extra-tables-study-7) |
| root cause, alert (mode C, device causes) | Hist Gradient Boosting (learning rate 0.05, depth 3) on telemetry + application-performance table, prior blend 0.2; telemetry-only root cause is no better than the baseline (T33), so alerts do not show it (P3) | study 7 |
| similar past tickets | TF-IDF text similarity (embeddings did not beat it on both MRR and P@3) | [R6](thesis/MODEL_SELECTION_REGISTER.md#r6-s5-embeddings-vs-tf-idf-retrieval) |
| duplicate groups | similarity threshold 0.80, same team and CI class, within 3 days | [R7](thesis/MODEL_SELECTION_REGISTER.md#r7-s5--b5-grouping-threshold-and-f8-curve) |

## Explanation and research models

| model | setting | register / report |
|---|---|---|
| knowledge graph (alert why-chains, patterns) | method cases, symptom percentile 80, min support 30, lift x log(support), k = 30; only patterns that held on an unseen week are shown (P5) | [study 4](thesis/MODEL_SELECTION_REGISTER.md#4-knowledge-graph-settings-study-4), [s4_kg_impact.md](../outputs/thesis/results/s4_kg_impact.md) |
| Shapley reasons per alert | from the production model | [permutation_importance.md](../outputs/thesis/results/permutation_importance.md) |
| RQ1 log anomaly detectors | PCA, Isolation Forest, LOF, Markov chain, DeepLog-style LSTM (grid not adopted), "any Critical event" rule | [R2](thesis/MODEL_SELECTION_REGISTER.md#r2-s2-log-detectors-pca-isolation-forest-lof-markov-lstm--2-rules), [s2_log_anomaly.md](../outputs/thesis/results/s2_log_anomaly.md) |
| RQ2 log + metric fusion | early and late fusion vs metrics only; not adopted in the product (+0.017, below +0.02) | [R4](thesis/MODEL_SELECTION_REGISTER.md#r4-s3-early--late-fusion-logs--metrics), [s3_fusion.md](../outputs/thesis/results/s3_fusion.md) |
| telemetry anomaly baselines | Isolation Forest, PCA, unusual readings, CUSUM: near chance | [R3](thesis/MODEL_SELECTION_REGISTER.md#r3-b1-telemetry-detectors-isolation-forest-pca-unusual-readings-cusum) |

## How settings are chosen (v5)

Every study scores on the four forward folds of `configs/splits.yaml` (mean over W36-W39); an add-on (onset features,
profile, extra input groups, other libraries) is adopted only with a mean gain of at least +0.02 and better on at least
3 of 4 folds. The locked test W40-W41 is opened once, after freezing, through `splits.open_locked_test()`. See
[SPLITS.md](SPLITS.md) and [RUNBOOK.md](RUNBOOK.md) (stages 10-12).
