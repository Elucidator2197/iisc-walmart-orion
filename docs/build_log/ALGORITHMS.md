# Algorithms used in the build steps (direct_v1, 29 Oct 2026)

Company data only. The full list, one row per parameter, is `docs/build_log/ALGORITHMS.csv` (part, algorithm, library, library version, parameter, value, source, seed). The settings live in `configs/algorithms.yaml`; the build step uses one algorithm per part with fixed settings, the five-algorithm comparison is a separate later step that only adds entries to that file.

| part | algorithm | library and version | setting | seed |
|---|---|---|---|---|
| classifier (DIRECT architecture: one binary model per issue) | XGBoost | xgboost 3.4.1, scikit-learn 1.5.2 (median imputer), numpy 2.1.3, Python 3.13.2 | the round-2 selected setting, below | 0 (project seeds[0]; `random_state`) |
| detector (MIXED architecture) | robust z-score (own past and same-model peers) | numpy, numba | own_days 28, min_values 7, mad_floor 1e-6, top_k 3; fixed, no learning | none |
| fusion classifier (MIXED architecture) | XGBoost, the step-16 setting, one model per issue on the 12 family scores (F1), + PROFILE (F2), + HISTORY (F3) | xgboost 3.4.1 | as the classifier row | 0 |
| knowledge graph (KG) | none yet | | interface only (`ew.algos.base.KGRanker`) | |
| calibration | isotonic regression (scikit-learn 1.5.2), one per issue | | fitted on the out-of-fold training predictions (5 folds of two weeks), sample weights restore the whole-fleet rate, `y_min` 0, `y_max` 1, `out_of_bounds` clip | not random |

## XGBoost, the setting used by every direct_v1 run

Read from the stored issue_b2 jobs (`results/issue_b2`, XGBoost, learning rate 0.03, depth 3, 200 rounds: the `resolved` parameters of the fitted object) and from the booster configuration of the installed version:

| parameter | value | where it comes from |
|---|---|---|
| learning_rate | 0.03 | round-2 selected setting |
| max_depth | 3 | round-2 selected setting |
| n_estimators | 200 | round-2 selected setting |
| subsample | 0.8 | round-2 fixed value |
| min_child_weight | 1 | round-2 fixed value |
| scale_pos_weight | healthy rows / case rows of each fit (for example 44.4 for Slow / unresponsive on all training rows) | round 2 (the class balance of every classifier of the project); computed in the class for each issue and each fit |
| objective | binary:logistic | library |
| eval_metric | logloss | round 2 |
| tree_method | hist | round 2 |
| n_jobs | -1 (all cores) | round 2 |
| random_state | 0 | seed |
| imputer in front | median (scikit-learn `SimpleImputer`; `keep_empty_features` so the column layout is stable) | round 2 (was `SimpleImputer(strategy="median")`) |
| input scaling | raw values, no week standardisation | the brief |
| row weights | not used in the fit (the weights are used by the calibration and the measures) | round 1 and 2 |
| every other parameter | library default of xgboost 3.4.1: reg_lambda 1, reg_alpha 0, gamma 0, colsample_bytree / bylevel / bynode 1, max_bin 256, max_delta_step 0, grow_policy depthwise, sampling_method uniform, booster gbtree, base_score estimated | `ALGORITHMS.csv` lists each |

The "median imputer" means a missing reading is replaced by the training median before XGBoost sees it. With the markers fixed (frame_v3) the missing battery readings of desktops are therefore medians; the flag `pf_has_battery_reading` carries the information that they were missing.

## The two other algorithms of the quick check (library defaults, not tuning)

| algorithm | library and version | setting |
|---|---|---|
| logistic regression | scikit-learn 1.5.2 | C 1.0 (library default), L2 penalty, L-BFGS solver, `max_iter` 3000 (the library default of 100 does not converge on the standardised inputs; round 2 used 3000), class weight balanced, median imputer and standard scaler in front, seed 0 |
| random forest | scikit-learn 1.5.2 | 100 trees, unlimited depth, minimum leaf 1, `max_features` sqrt (all library defaults), class weight balanced, `n_jobs` -1, median imputer in front, seed 0 |

Class weight balanced is the project's choice for every classifier (round 1 and 2), so it is kept for the "default" runs; without it the comparison with XGBoost's `scale_pos_weight` would not be like for like.

## Search spaces (not run in the build; the generic search runner reads them)

`configs/algorithms.yaml`: XGBoost learning rate 0.01 to 0.1, depth 2 to 8, 100 to 800 rounds, subsample, minimum child weight, column sampling, `reg_lambda`, `gamma`; logistic regression C from 0.001 to 100; random forest trees, depth, leaf, `max_features`. The search runner was exercised once on A1 with 2 settings to check that it runs (best cross-validated ROC-AUC 0.840 against 0.836 for the default on the training weeks; this is a function check, not a tuning result, and it is registered as a run of kind `search`).

## Added by direct_daily_v1 (30 Oct 2026): the daily models

Same algorithm, same setting (XGBoost 3.4.1: learning rate 0.03, depth 3, 200 rounds, subsample 0.8, minimum child weight 1, `scale_pos_weight` = healthy / case rows of each fit, hist, logloss, seed 0, rows fitted without weights). One model per issue **and per label window** (1, 3 and 7 days): 24 models per family, four families (`A3r_rc`, `A4_rc`: inputs A3r / A4 plus the recent-change inputs; `A3r_base`, `A4_base`: without them), 96 models in all, plus the 16 weekly Saturday models of step 16 refitted on the same input code (A3r, A4). Rows: 136,578 daily training rows (22,763 case PC-days and 113,815 healthy PC-days, 5 healthy per case; the brief says 20, which would give about 478,000 rows), fitted on the rows with day + window <= 3 Aug (purge). Imputer: the median of the training rows (one vector per family), except that the recent-change inputs keep their missing values (`native_missing_prefixes: [rc_]`, XGBoost handles them). Calibration: isotonic regression per (family, window, issue) on the out-of-fold scores of the last four training weeks (W28-W31; chosen in step 0(b); the all-weeks version is also stored). The 24 models of a window and fold are fitted on one shared quantised data matrix (only the label changes); a check on 4,000 rows gives probabilities identical to the plug-in class (maximum difference 0.0). Every parameter is in `ALGORITHMS.csv` (rows with part "classifier (daily, direct architecture)"). The Wi-Fi inputs of step 0(a) are not used.

<!-- mixed_v1 -->
## Added by mixed_v1 (30 Oct 2026): the MIXED architecture

One algorithm per part, fixed settings; the rows of the CSV have part "detector (MIXED architecture)", "fusion classifier (MIXED architecture)", "fusion classifier (quick check)" and "event triggers (MIXED architecture, Part 3)".

| part | algorithm | setting |
|---|---|---|
| detector | robust z-score (`src/ew/algos/detector/robust_zscore.py`, numba) | per column: distance of the current reading (the day before the alert day) from (a) the PC's own previous 28 days and (b) the median of the PCs of the same hardware model that day, in raw median-absolute-deviation units, MAD floor 1e-6, missing with fewer than 7 values; two-sided; the column distance is the larger of (a) and (b); family score = mean of the 3 largest column distances. No tickets, nothing learned, no seed. 12 families, 147 daily source columns + 2 change series |
| fusion | XGBoost (same class and setting as the DIRECT classifier) | inputs F1 = 12 family scores, F2 = F1 + PROFILE, F3 = F2 + HISTORY; log(1 + score) for the family scores; missing family scores kept missing (native); one model per issue, 7-day window; seed 0 |
| calibration | isotonic regression per issue | out-of-fold training predictions of the last four training weeks (W28-W31), weights restore the whole-fleet rate |
| quick check | logistic regression, C 1.0, L2, L-BFGS, max_iter 3000, class weight balanced, median imputer, standard scaler | on F2 and F3, beside XGBoost |
| event triggers | threshold on the day's family score | 20% of the weekly budget shared equally by the 12 families; thresholds from the 10 training weeks; the alert names the family's issue (training ROC-AUC); open 7 days |

<!-- mixed_v2 -->
## Added by mixed_v2 (30 Oct 2026): the MIXED architecture with the detector scaling fixed

Rows of the CSV have parts ending in "mixed_v2" (detector, fusion classifier, event triggers). The rows of mixed_v1 above are unchanged.

| part | algorithm | setting |
|---|---|---|
| detector | robust z-score with a sane scale (`src/ew/algos/detector/robust_zscore_capped.py`, numba) | own_days 28, min_values 7; count columns on log(1 + value); scale = largest of own MAD, peer MAD and a column minimum (25th percentile of the non-zero own MADs of the column over the training weeks); chosen setting **cap 5, top_k 1, distance own_and_peer** (rank 1 of 8 in the 5-fold-by-week cross-validation of F3 on the training weeks: 2935 of 3570 tickets in the top 3). No tickets, nothing learned except the column minimums, no seed |
| fusion | XGBoost, the step-16 setting | inputs F1, F2, F3 as mixed_v1; family scores enter as they are (0 to 10); seed 0 |
| event triggers | threshold on the day's family score | as mixed_v1 |

<!-- kg_v1 -->
## Added by kg_v1 (30 Oct 2026): the knowledge graph at the end of both architectures

One method per part, fixed settings; rows of the CSV have parts ending in "(kg_v1)". The earlier rows are unchanged.

| part | algorithm | setting |
|---|---|---|
| fix label | the store's `resolution` class (11 known classes; 'Unresolved / other' = unknown) | step 0 of `KG_V1.md` |
| embedder | all-MiniLM-L6-v2 (sentence-transformers, local, 384 numbers, normalised) | text = short description + description + close notes; 256 tokens |
| vector store | FAISS IndexFlatIP and Qdrant local embedded, both exact | same vectors; compared in `KG_V1.md` |
| grouper | agglomerative clustering, cosine, average linkage, distance threshold 0.3 | one clustering per issue on the training-week tickets; chosen from {0.3, 0.4, 0.5} on the training weeks |
| KG ranker | personalised PageRank (`src/ew/algos/kg/pagerank.py`) | restart 0.3, recency half-life 90 days, seeds PC + model + issue + top 2 unusual families, 10 edge types, vector (SIMILAR_TO) edges top 10 per ticket at cosine 0.6 or more |

<!-- explain_v1 -->
## Added by explain_v1 (30 Oct 2026): per-issue results and the "why" of the direct alerts

| part | algorithm | setting |
|---|---|---|
| explainer | TreeSHAP (`src/ew/algos/explainer/tree_shap.py`, XGBoost `pred_contribs`) | the weekly A4 models of direct_daily_v1; reasons = the 3 inputs with the largest positive contribution to the named issue; 15 groups (12 reading families, PROFILE, PRESENCE, HISTORY) |
| rules | a (training top 3), b (own last 3), c (random 3 of 8, expectation over 300 draws) | lifts with paired intervals; watchlists per issue at 0.5% and 1% |

<!-- tiers_v1 -->
## Added by tiers_v1 (30 Oct 2026): alert tiers by action and the fleet risk report

| part | algorithm | setting |
|---|---|---|
| tier policy | `issue_tiers` (`src/ew/algos/tier_policy/issue_tiers.py`) | T = top 0.1 / 0.25 / 0.5% of the fleet list; A = top-5% list PCs with an AUTO issue (Disk space, Driver reinstall) not in T; R = per issue (Crash, Boot, Freezing, Wi-Fi) the top 0.1 / 0.25% by the issue's score, not in T or A; all in `configs/alert_tiers.yaml` |
| readable reasons | TreeSHAP split in 3 reading reasons and a PC-context line | weekly A4 models |
| fleet risk | tickets per 1,000 PC-weeks by hardware model, chassis type, age band | W22-W36, at least 200 PCs |

<!-- seq_v1 -->
## Added by seq_v1 (30 Oct 2026): event-sequence models

| part | algorithm | setting |
|---|---|---|
| sequence classifier | `gru_seq` (`src/ew/algos/classifier/seq_nets.py`, PyTorch, CPU) | 1 GRU layer, hidden 64, dropout 0.2 on the last hidden state, linear layer to 8 outputs; Adam lr 0.001, batch 256, at most 30 epochs, early stopping (patience 5) on W30-W31; weighted binary cross-entropy with the frame weights; 3 seeds averaged |
| sequence classifier | `tcn_seq` (same file) | 3 dilated 1-D convolutions (kernel 3, dilations [1, 2, 4], 32 channels, ReLU), global max pool over the days, linear layer to 8 outputs; same training |
| sequence inputs | 43 days x 71 channels | log(1+count) scaled by training-week statistics; missing days 0 + a 'day present' channel per table |
| S0 | XGBoost (step-16 setting) on 269 summaries of the same channels | |
| S2 | XGBoost (step-16 setting) on the 924 inputs of A4 + 8 sequence scores | |

<!-- kg_v2 -->
## Added by kg_v2 (31 Oct 2026): improve and compare the knowledge graph

| part | algorithm | setting |
|---|---|---|
| fix types | `grouper.agglomerative_k` on the MiniLM vectors of the close notes | 50 types, ward linkage, chosen from {20, 30, 50} x {average, complete, ward} on the training weeks |
| B1 | `kg.popularity` | the labels of the past tickets about the issue, most common first |
| B2 | `kg.popularity_model` | the same on the PC's hardware model; the issue's counts below 10 known-label tickets |
| B3 | `kg.own_last` | the PC's most recently resolved ticket about the issue with a known label first, then B2 |
| B4 | `kg.vote_knn` (FAISS) | 5 nearest past tickets about the issue among the 300 nearest, weighted by cosine |
| G1 | `kg.pagerank_g1` | alpha 0.3, 100 iterations, recency half-life 90 days, 10 edge types, seeds PC + model + issue + 2 unusual families |
| G2 | `kg.pagerank_shap` | G1 with the 2 families of the largest summed SHAP push (direct A4) as seeds, for direct alerts |
| G3 | `kg.node2vec` | 64 dimensions, 10 walks of 20 nodes per node, p = q = 1, window 10, 5 epochs, negative 5; cosine to the PC + issue nodes |
| vector store | `vector_store.faiss_flat` | the only store run; Qdrant stays a plug-in |

<!-- compare_v1 -->
## Added by compare_v1 (31 Oct 2026): the algorithms of every part, searched with the same budget

The full record (searched ranges, the settings drawn, the chosen settings, every parameter of the chosen fits, seed, fit time) is in `ALGORITHMS.csv` (parts "... (compare_v1)") and, with the tables, in
`COMPARE_V1.md`. Search: 8 settings per algorithm from its grid (the brief's 16, cut to 8 for every algorithm alike), the same random permutation seed 0; chosen by 5-fold-by-week cross-validation on W22-W31 only.
