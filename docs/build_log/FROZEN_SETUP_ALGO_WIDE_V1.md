# FROZEN_SETUP_ALGO_WIDE_V1: frozen design for step 22-W after the wide search, first part (step 21-W, 5 Nov 2026)

New file. It does not edit `FROZEN_SETUP_KG_H_V1.md`, `reports/compare_v1/final_setup.json` or any earlier contest. Company data only; the PCs are written "PCs". Validation weeks W32-W36 only; the test weeks W37-W41 and the live weeks W42-W43 were not read.

**Scorer and ticket set of every number below.** The step-21 frame rows (`frame_v3b`, the first-round population, 924 inputs, 43-day window, 1-day gap, 7-day label, 20 healthy rows per case), training W22-W31, validation W32-W36 with the 1,359 scorable tickets (A, B), isotonic calibration on the out-of-fold scores of W28-W31 unless a row says otherwise. Fix type and team (F, T) use the 970 and 1,305 validation tickets of step 21 given the true issue. Numbers are comparable only inside this file. The reference ("current") is the registered direct A4 run (seed 0): A 1,158 tickets, B 264.

Decision rule (fixed in the brief): a challenger replaces the current choice only if it beats it on the part's main measure by more than the noise band (5-seed spread of the current), AND the paired 95% interval (1,000 PC resamples) is entirely above zero on the main measure, AND the guard measure's interval is not entirely below zero.

## Frozen-setup block for step 22-W

| line | frozen value | source |
|---|---|---|
| Inputs | `frame_v3b` readings, profile, history, presence (924 inputs, set A4); 43-day window ending the day before the Saturday, 1-day gap, 7-day label, 20 healthy rows per case | unchanged |
| Early-warning model (direct) | one XGBoost per issue (8 issues): learning rate 0.03, depth 3, 200 trees, subsample 0.8, min child weight 1, column sample 1, lambda 1, positive weight = healthy rows / case rows; trained W22-W31 | **kept** (Part 1: no challenger qualifies) |
| Calibration | isotonic regression per issue on the out-of-fold scores of W28-W31 (last 4 training weeks) | **kept** (Part 5: no challenger qualifies; see the note on Platt) |
| Weekly alert list | PCs ranked by calibrated chance; one list per budget (0.25%, 1%, 5% of the eligible PCs) with per-issue shares set by training yield per alert (the L3 allocation of improve_v1; floor 0) | **kept** (Part 6: no list rule qualifies) |
| Knowledge graph, fix type and support team | **from 21-L:** the line of `docs/build_log/FROZEN_SETUP_KG_H_V1.md` (GraphH + personalised PageRank + LambdaRank), copied here word for word below | 21-L; Part 3 of this search kept the step-21 ranker and replaced nothing |
| Triage at ticket time (switch I1) | unchanged from the earlier frozen setup | **Part 7 not run yet** (moved to "resume") |
| Fusion classifier and detectors (mixed) | unchanged: mixed_v2 F3 (robust z-score own 28 days + peers, cap 5, largest column score; XGBoost step-16 setting) | Parts 2 and 4 not run yet; validation only, they do not change this block |

Knowledge-graph line, copied from `FROZEN_SETUP_KG_H_V1.md` (from 21-L):

> Knowledge graph = GraphH (the compare_v1 graph GraphC with PC, support-team and hardware-model nodes present on an alert day d only when a ticket of the 8 issues was resolved before d; the scored PC, when it has no past ticket, is added at query time with its driver and reading-family links and removed again; 100 drivers, 12 reading families, 41 fix types, ticket links weighted 0.5^(age/90 days)) -> personalised PageRank (restart 0.5, seeds: PC 1, issue 1, two unusual families 1 each, hardware model 3, the PC's own past tickets 5) -> LightGBM LambdaRank on 9 inputs (B1, B2, B3 and PageRank shares and ranks, issue, number of B3 flags; 200 trees, seed 0; fix types 15 leaves / learning rate 0.05 / 20 rows per leaf, team 31 / 0.05 / 50) fitted on training-week queries (W22-W31) whose PageRank inputs come from GraphH. PageRank and ranker settings are those chosen on the training weeks under GraphC; they were not re-tuned.

## Settings tried so far (actual numbers)

| part | algorithm / family | settings tried | note |
|---|---|---|---|
| 1 direct | XGBoost | 16 (15 random + the current) | |
| 1 direct | LightGBM | 16 (15 random + the step-21 choice) | |
| 1 direct | CatBoost | 8 | owner's cut |
| 1 direct | random forest | 16 (15 random + the step-21 choice) | |
| 1 direct | extra trees | 15 | |
| 1 direct | MLP | 9 (8 random + the step-21 choice) | owner's cut from 15 to 8 |
| 1 direct | logistic regression | 8, the step-21 search, **not rerun** | enters the decision as "LR_step21" |
| 3 fix and team | PageRank | 64 of 192 (per target: fix type, team) | owner's cut |
| 3 fix and team | LambdaRank with PageRank | 48 of 144 (per target) | owner's cut |
| 3 fix and team | LambdaRank without PageRank | 48 of 144 (per target) | |
| 3 fix and team | references B1, B2 (min tickets 5, 10, 20), B3 (look-back 90 days, any age) | 1, 3, 2 | |
| 5 calibration | isotonic last 2/4/6 weeks, Platt last 2/4/6, none | 7 | |
| 6 alert list | share per issue by yield/count/equal x floor 0/0.05% x budgets 0.25/1/5%, one fleet list x 3 budgets | 7 list rules x 3 budgets | no model refit |
| 2, 4, 7, 8 | not run yet | 0 | Parts 2, 4, 7 and the new Part 8 wait for "resume" |

## Part 1: classifiers, direct (main A, guard B; validation W32-W36; difference to the current with the 95% interval)

Noise band (5 seeds of the current XGBoost): A 1,145 to 1,165 (20 tickets), B 254 to 270 (16 tickets).

| family | chosen setting | CV top 3 (of 3,570) | A tickets (hours) | B tickets (hours) | A diff [95%] | B diff [95%] | fit s (8 issues, full) | rule |
|---|---|---|---|---|---|---|---|---|
| current XGBoost, seed 0 | step-16 setting | | 1,158 (88,965) | 264 (6,246) | reference | reference | | |
| current XGBoost, 5-seed average | same | | 1,164 (90,897) | 265 (5,402) | +6 [-7, +19] | +1 [-11, +12] | | no |
| XGBoost (random search) | lr 0.01, depth 6, 400 trees, min child weight 20, colsample 0.4, lambda 10 | 2,977 | 1,144 (86,726) | 263 (6,166) | -14 [-30, +1] | -1 [-17, +14] | 760 | no |
| LightGBM | 7 leaves, lr 0.01, 200 trees, min child 50, colsample 0.4 | 2,976 | 1,162 (86,978) | 218 (4,057) | +4 [-12, +20] | -46 [-65, -27] | 187 | no |
| CatBoost | depth 4, lr 0.03, 400 trees, l2 1, 128 borders | 2,964 | 1,158 (89,445) | 265 (5,247) | 0 [-16, +17] | +1 [-17, +18] | 657 | no |
| random forest, seed 0 | 800 trees, depth 12, leaf 1, max features 0.3, balanced subsample | 2,992 | 1,154 (91,495) | 192 (2,578) | -4 [-20, +12] | -72 [-95, -49] | 13,459 | no |
| random forest, 5-seed average | same | | 1,158 (90,855) | 195 (2,951) | 0 [-15, +17] | -69 [-91, -47] | | no |
| extra trees, seed 0 | 800 trees, depth 8, leaf 20, max features 0.3, balanced subsample | 3,008 | 1,164 (90,048) | 253 (4,874) | +6 [-14, +28] | -11 [-30, +7] | 11,018 | no |
| extra trees, 5-seed average | same | | 1,162 (90,636) | 248 (4,737) | +4 [-16, +25] | -16 [-36, +2] | | no |
| MLP | 128-64, alpha 0.01, lr 0.001, batch 256 (the step-21 choice) | 2,944 | 1,132 (88,512) | 251 (5,248) | -26 [-50, -4] | -13 [-36, +10] | 277 | no |
| logistic regression, step 21 (8 settings, not rerun) | C 0.001, balanced, elastic net 0.2 | | 1,166 (87,895) | 240 (6,062) | +8 [-11, +27] | -24 [-48, -3] | | no |

Seeds: random forest and extra trees both lay inside the current seed range on seed 0 (1,154 and 1,164 against a range from 1,145), so both kept their 5 seeds; no challenger was skipped. Result: **no challenger beats the noise band on A, and no interval is above zero; the current XGBoost is kept.** Extra trees matches it on A (+4 on the 5-seed average) and is lower on B (-16); random forest is far lower on B.

## Part 3: fix type and team (main F or T hits at top 3; reference = the step-21 ranker with PageRank)

The current is the step-21 ranker: 524 of 970 fix types and 983 of 1,305 teams in the top 3 (the published 54.0% and 75.3%). Noise band of the current ranker: 0 for fix type (the ranker is deterministic), 9 for team.

| method | fix type hits | diff [95%] | team hits | diff [95%] | rule |
|---|---|---|---|---|---|
| PageRank alone (best of 64) | 500 | -24 [-44, -3] | 946 | -37 [-53, -20] | no |
| B2 issue + hardware model | 488 | -36 [-62, -11] | 921 | -62 [-85, -37] | no |
| B3 the PC's own last fix | 492 | -32 [-54, -9] | 934 | -49 [-71, -27] | no |
| LambdaRank with PageRank (best of 48; 15 leaves/0.02/10 rows/200 trees for fix types, 63/0.02/10/400 for team) | 518 | -6 [-22, +10] | 978 | -5 [-17, +6] | no |
| LambdaRank without PageRank (best of 48) | 500 | -24 [-46, -3] | 955 | -28 [-46, -10] | no |

Result: **nothing replaces the step-21 ranker** (nothing is above it). This line is superseded for the frozen setup by 21-L's GraphH line above.

## Part 5: calibration (main Brier score on the held-out training weeks, lower is better; guard A and B on validation)

Brier = mean over the 8 issues of the frame-weighted squared error, calibrator fitted on the last N weeks among the other training weeks, 5 folds. Differences are to the current (isotonic, last 4 weeks); 95% interval from 1,000 PC resamples.

| method | weeks | Brier (held-out training) | diff [95%] | Brier on validation, seed 0 | A tickets | B tickets | A diff [95%] | B diff [95%] |
|---|---|---|---|---|---|---|---|---|
| isotonic | last 2 | 0.000232 | +0.000020 [+0.000010, +0.000031] | 0.000219 | 1,145 | 265 | -13 [-31, +4] | +1 [-7, +9] |
| **isotonic (current)** | **last 4** | 0.000212 | reference | 0.000176 | 1,158 | 264 | reference | reference |
| isotonic | last 6 | 0.000193 | -0.000018 [-0.000030, -0.000008] | 0.000131 | 1,150 | 266 | -8 [-18, +2] | +2 [-5, +9] |
| Platt | last 2 | 0.000188 | -0.000024 [-0.000037, -0.000012] | 0.000130 | 1,151 | 259 | -7 [-27, +11] | -5 [-15, +4] |
| Platt | last 4 | 0.000186 | -0.000025 [-0.000039, -0.000014] | 0.000130 | 1,154 | 259 | -4 [-19, +11] | -5 [-15, +4] |
| Platt | last 6 | 0.000186 | -0.000025 [-0.000039, -0.000014] | 0.000130 | 1,159 | 259 | +1 [-14, +17] | -5 [-15, +4] |
| none (raw scores) | | 0.0803 | +0.0801 | | 1,115 | 259 | -43 [-64, -23] | -5 [-15, +4] |

Noise band: the 5 seeds of the current XGBoost give a validation Brier (isotonic last 4, calibrator from each seed's own W28-W31 out-of-fold scores) from 0.000150 to 0.000220, a spread of **0.000070**. This is the only seed spread that exists for the Brier score (the seed step ran folds 3 and 4 and the full fit only, so the main measure cannot be recomputed per seed), so it is used as the band.

Result by the fixed rule: **the current (isotonic, last 4 weeks) is kept.** The Platt gain on the main measure is 0.000025, which is below the band of 0.000070 and so does not pass the first test, although its interval is entirely below zero (better) and both guards pass. **Note for the owner:** Platt's validation Brier is 0.000130 on all five seeds, lower than the isotonic value on every seed (difference -0.000020 to -0.000090, mean -0.000050) and without the seed spread of isotonic; A and B do not move beyond noise (B -5 [-15, +4]). If the owner prefers Platt (last 4 or 6 weeks, they are equal) for the better-calibrated chances, that is a choice outside the fixed rule.

## Part 6: alert list (main B, tickets on the weekly whole-fleet list; guard A)

Reference: share per issue, shares by training yield (L3), floor 0: **B = 264 at 1% (6,246 hours)**, 118 at 0.25%, 462 at 5%. Differences are to this list (B tickets, 95% interval).

| list | floor | 0.25% | 1% | 5% |
|---|---|---|---|---|
| share per issue by yield (current) | 0 | 118 | 264 (reference) | 462 |
| share per issue by yield | 0.05% | 64 (-54 [-71, -38]) | 224 (-40 [-55, -24]) | 462 (0 [-6, +6]) |
| share per issue by count | 0 | 95 (-23 [-37, -9]) | 230 (-34 [-56, -11]) | 459 (-3 [-24, +19]) |
| share per issue by count | 0.05% | 64 (-54 [-71, -38]) | 205 (-59 [-83, -35]) | 455 (-7 [-29, +17]) |
| share per issue, equal | 0 or 0.05% | 64 (-54 [-71, -38]) | 165 (-99 [-125, -71]) | 372 (-90 [-119, -61]) |
| one fleet list (one issue per PC) | 0 | 123 (+5 [-9, +18]) | 240 (-24 [-45, -5]) | 423 (-39 [-61, -17]) |

Result: **no list rule beats the current at the 1% list; the current is kept.** At 0.25% the one fleet list is +5 [-9, +18], inside noise.

## Not run yet (moved to "resume", after 22-W)

- Part 7 (triage, switch I1): a winner would change only the ticket-time triage line, which feeds nothing else in the frozen alert chain; it is the most expensive part.
- Part 2 (fusion classifier), Part 4 (detectors) and Part 8 (fix-and-team ranker on GraphH): validation only, they do not change this block. Part 4 needs a detector cube that no longer exists (see the reply of 5 Nov).

Files: `reports/algo_wide_v1/decision_p1_direct.csv`, `decision_p3.csv`, `part5_calibration.csv`, `part5_extra.json`, `part5_seed_pairs.json`, `part6_lists.csv`; family records in `results/algo_wide_v1/p1/direct/<family>/_records/family.json`; code `src/ew/algo_wide_v1/`.
