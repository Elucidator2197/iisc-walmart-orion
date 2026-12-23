# STEP 3B, item 2: the ticket-helper triage fusions (contest `ticket_triage`)

Written by the item-2 worker. Nothing real was run: no training on the real frame, no `make plan/run`, no rounds, no locked or live data. Every test uses synthetic scores or a toy frame in a temporary root.

## 1. Are the 16 defined exactly? Yes.

PLAN.md:818 (8.6) names "the earlier 16 ways of fusing ticket text with telemetry risk for triage" (Tier 2, "text alone tied for first"). The earlier code defines them exactly:
`_archive/old_src/orion_ew/ticketside/fusion.py`, `candidates()` at lines 232-236 (16 instances), driven by `_archive/old_src/orion_ew/selection/fusion_study.py` (Study 5). The stored leaderboard of the same 16 (older data, 1,556 tickets on 1,290 devices, 5 x 5 device-grouped folds) is `_archive/reports_old/v4/tuning/5_fusion_results.json` (`leaderboard`, 16 rows; identical lists in `_archive/outputs/tuning*/5_fusion_results.json` and `_archive/artifacts/pre_*/tuning/5_fusion_results.json`). Text of the study: `_archive/docs_old/full_report/A03_tuning_studies.md:458`, `B02_code_tuning.md:562-606`, `thesis/MODEL_SELECTION_REGISTER.md:587`, `snapshot/PROJECT_SNAPSHOT_2026-10-25.md:2181`.

| # | Way (old display name) | Family (candidate) | Setting | Old class (fusion.py line) | Old complexity | Old mean ROC-AUC (older data) |
|---|---|---|---|---|---|---|
| 1 | Text only (Signal A) | single_signal | method: text_only (reference) | TextOnly :44 | 0 | 0.9670 |
| 2 | Telemetry only | single_signal | method: telemetry_only | TelemetryOnly :51 | 0 | 0.3437 |
| 3 | Equal weights (0.5 / 0.5) | weighted_average | weights: equal_weights | FixedWeight(0.5) :58, :233 | 0 | 0.9484 |
| 4 | AUC-proportional weights | weighted_average | weights: auc_proportional | AUCProportional :68 | 1 | 0.9670 |
| 5 | LogReg-coefficient weights | weighted_average | weights: logreg_coefficient | LRCoefficientWeights :81 | 1 | 0.9671 |
| 6 | Plan average (A+B)/2 | weighted_average | weights: plan_average | PlanAverage :94 | 1 | 0.9671 |
| 7 | Tuned weight (grid search) | weighted_average | weights: grid_search | GridWeight :106 (w on 0..1, step 0.05) | 1 | 0.9668 |
| 8 | Rank average (Borda) | rank_average | ranks: borda | RankAverage :119 | 1 | 0.9666 |
| 9 | Calibrated average (Platt) | calibrated_average | calibrator: platt | PlattAverage :141 | 4 | 0.9536 |
| 10 | Calibrated average (isotonic) | calibrated_average | calibrator: isotonic | IsotonicAverage :154 | 6 | 0.9651 |
| 11 | Stacking (logistic) | stacking | meta: logistic | LogisticStack :166 | 3 | 0.9668 |
| 12 | Stacking (logistic + interaction) | stacking | meta: logistic_interaction | LogisticStackInteraction :181 | 4 | 0.9665 |
| 13 | Stacking (gradient boosting) | stacking | meta: gradient_boosting | GBMStack :199 (depth 2, 100 iterations, rate 0.1) | 10 | 0.9634 |
| 14 | Max (OR logic) | rule | rule: maximum | MaxRule :211 | 0 | 0.9451 |
| 15 | Geometric mean (AND logic) | rule | rule: geometric_mean | GeometricMean :218 | 0 | 0.8840 |
| 16 | Noisy-OR | rule | rule: noisy_or | NoisyOr :225 | 0 | 0.9522 |

The earlier study also drew a 21-point fixed-weight curve (w_text 0 to 1, step 0.05) and a sensitivity of the chosen weight (-15% to +15%). Those are **not** settings of this contest (the plan says 16); the weight of way 7 is picked on the training tickets exactly as the old class did. Counted explicitly: settings = 16, nothing else.

Conflicts and gaps in the sources: none for the list. The 25-fold design and the one-standard-error rule of the old study are not carried over (decision 3).

## 2. What was built

| File | What |
|---|---|
| `src/ew/triage/__init__.py` | new package (docstring only) |
| `src/ew/triage/fusions.py` | the 16 ways, ported one to one from fusion.py (differences in the module text: seed from the job for the boosted stack, `resolved_params()`, ValueError on a one-class training set). `METHODS` is the exact list. Not reused from `ew/fusion/`: its combiners work on percentiles of detector columns with a missing-score rule, which would change what "maximum" or "noisy-OR" of two probabilities means |
| `src/ew/triage/data.py` | `TriageProvider`: the triage table of a fold (see 3) |
| `src/ew/triage/contest.py` | `TriageCandidate` (one per family) and `make_triage_candidates`; metrics ROC-AUC (selection), PR-AUC, Brier, precision in the top list, the ROC-AUC of each single signal |
| `configs/contests/ticket_triage.yaml` | the contest: 6 candidates, 16 settings, all Tier 2, reference `text_only`, selection margin 0.006 and switching 0.008 / 3 of 4 folds, `tickets` block, scales (smoke fold W39; dev and full folds W36-W39) |
| `tests/unit/test_ticket_triage.py` | 12 tests |

## 3. Where the two scores come from (and what fails when they are absent)

Population: frame R1 rows that carry a ticket (`label_any` 1, non-empty `ticket_key`) whose fix class is a hardware fix (1) or a software fix (0) (`ew.classifiers.label_data.label_of`). Fold of week V: validation = those tickets of V; training = those of earlier weeks without the rows the frame purges for V (`ew.cases.folds.fold_masks`).
- **Text score (Signal A)** = the winner of the `label_classifier` contest at the same scale (`results/label_classifier/winner[_scale].json`, family and settings). Validation tickets: a model fitted on the label contest's own labelled tickets of the weeks before V (`LabelProvider.sample`). Training tickets: fitted without the ticket's group (5 groups from a salted hash of the ticket key), so no ticket is scored by a model that saw it. A margin-only family goes through a sigmoid.
- **Telemetry risk** = the winner of the `predictor` contest at the same scale, fitted on the frame's training rows of the fold; training tickets are scored without their PC's group (`ew.detectors.base.oof_group`, the groups the detector scores use).
- A missing winner file raises `FileNotFoundError` naming the contest, the scale and the path ("run the X contest at that scale first"); the job is stored as `failed` with that text. `frame_hash` never raises (it records "missing"), so tools that work out hashes (status, plan) still run; once a winner is written the hash changes and the rows are stale.
- The table of a fold is saved to `data/features/triage_scores/<scale>/<fold>_<hash16>.parquet` (hash of frame, both winners, settings, and the code of `data.py` and `fusions.py`), so the 16 settings share it. Smoke scale reads the dev frame (the 1% slice holds few tickets) with at most 60 validation tickets.
- The code hash of a row covers `contest.py`, `src/ew/core`, `src/ew/contest` and the YAML; `data.py` and `fusions.py` are in the frame hash instead (a change in either makes the rows stale).

## 4. Rounds

`ticket_triage` needs the full-scale winners of two other contests, which exist only after R4. It is therefore in `configs/rounds.yaml r3_r4_only` (reason read from the code) **and** in `ew.rounds.plan.R4_ONLY`: not in R1, R2 or R3; in R4 it runs the plain recipe (every setting, 4 folds, full scale, `kind: generic`). `no_training_weeks` is not needed (K never applies; the table carries a `week` column, so `--train-weeks` would also work if asked). `make run TIER=2` runs it (`tier_min: 2`, after `kg`, before `variants`); `make smoke` runs the first setting of each candidate (6) on the dev frame, W39.

## 5. Decisions (file: old -> new)

1. New contest registered: `src/ew/predictor/contests.py` (appended `_triage_provider`, `_triage_candidates`, `FACTORIES["ticket_triage"]`, `PROVIDERS["ticket_triage"]`; nothing existing changed).
2. `configs/project.yaml run_order`: new line after `kg`: `{contest: ticket_triage, kind: generic, tier_min: 2}` (22 -> 23 contests). `configs/studies.yaml`: new entry `ticket_triage` (reader `selector`; no digits in the words). `configs/rounds.yaml r3_r4_only`: new entry. `src/ew/rounds/plan.py R4_ONLY`: `("calibration","lists","macs","variants")` -> `("calibration","lists","macs","ticket_triage","variants")`.
3. **Selection.** The earlier study used 5 x 5 device-grouped cross-validation and the one-standard-error rule with a per-method complexity. The project's engine has forward weekly folds, a tie rule by the simplicity rank of the candidate and a switching rule against the reference, so those are used (reference = text only, as the plan says "text alone tied for first"). Consequence: the old complexity (0, 1, 3, 4, 6, 10) cannot vary inside a family; the family ranks follow the mean old complexity: single_signal 1, rule 2, weighted_average 3, rank_average 4, calibrated_average 5, stacking 6. The old complexity is kept in `ew.triage.fusions.METHODS`.
4. **Config block name.** `core/config.py` (not editable) allows only a fixed list of optional top-level keys; the contest's settings are in the `tickets` block (already allowed and used by fix_classifier).
5. **Seed** of the boosted stack: the job's seed (old code fixed 42).
6. The label of the contest is "hardware fix" by resolution class (as the old Study 5), not the frame's device-health label; the frame label is only what the telemetry model is trained on.

## 6. Edits of existing files (all)

`src/ew/predictor/contests.py` (append), `src/ew/rounds/plan.py` (one tuple), `configs/project.yaml`, `configs/studies.yaml`, `configs/rounds.yaml` (one line each), tests: `tests/unit/test_rounds_plan.py` (the r3_r4_only set, the R1 exclusion list and the R4 set now include `ticket_triage`), `tests/unit/test_parameter_inventory.py` (22 -> 23 contests; renamed test), `tests/unit/test_extended_grids.py` (two places skip a contest that is not in the first plan's `original_settings.json`), `tests/fixtures/synthetic_checks.py` (`triage_check` and its branch in `dispatch`: each way is fitted on synthetic scores).

## 7. Tests (run: only targeted files; the full suite is the coordinator's)

New: `tests/unit/test_ticket_triage.py`, **12 passed** (the 16 are exactly the documented list and the YAML has one setting each; every way scores in [0, 1] from a fit on training rows only and a row's score does not depend on the other rows; hand-worked values of the rules, the equal weights and Borda; learned weights follow the informative signal; no row is scored by a model fitted on it; the contest runs end to end through the runner on synthetic scores: 16 settings x 4 folds = 64 ok rows, predictions saved, winner = text only when the telemetry is noise, a fusion wins by the switching rule when the telemetry adds a second signal; a one-class validation week is skipped, not failed; the table of a fold, its cache, the missing-winner error and the hash change; the real text and telemetry makers give probabilities on toy data; rounds, studies and registry).
Related files run: `test_rounds_plan` (1 failure, not mine: the `log_detectors` grid has 555 settings against 399 in `settings.csv`), `test_orchestrate`, `test_docs_studies`, `test_docs_command`, `test_rounds_cli`, `test_rounds_end_to_end`, `test_rounds_screen`, `test_config`, `test_rounds_no_time_limit`: pass. `test_extended_grids`: the `ticket_triage` cases pass (first-plan and fit checks); remaining failures need the documents regenerated (below) or are `log_detectors` (item 3). Failures that are not from this item: `test_layout::test_no_versioned_names_in_new_tree` (files `docs/mentor/v6_*`, present before), `test_code_rules::..unused_imports_older_modules` (`src/ew/detectors/log/counts.py`, item 3). My files have no unused import.

## 8. To do by the coordinator (not done here, by instruction)

- Regenerate `docs/PARAMETERS.md`, `docs/parameters/*.csv` (`settings.csv`, `contests.csv`, `fit_check.csv`: 16 settings, 6 candidates, all Tier 2, for `ticket_triage`), the counts table of `docs/PLAN.md` and `docs/parameters/not_built.md` (row 2 is now built). These tests fail until then: `test_parameter_inventory` (contest count 23 and the CSV tests), `test_extended_grids::test_setting_ids_..`, `::test_the_fit_check_file_..`, `::test_counts_in_plan_..`.
- `tests/unit/test_rounds_hashes.py` / `hash_before.json`: the coordinator owns it (the contest set differs).
- `docs/DECISIONS.md` and `docs/OPEN_QUESTIONS.md`: copy sections 5 and 9 of this file.
- Stale rows: none (new contest, nothing stored).

## 9. Open questions

1. **Time table.** `ew.rounds.budget` treats the contest like `lists` and `calibration` (R4 only, "same jobs as R3", 0 jobs, not timed). The real R4 work is 16 settings x 4 folds = 64 cheap fusion jobs, **plus** the first-use cost of each fold's table (6 text-model fits and 6 telemetry-model fits per fold, the telemetry fits on the full frame: the dominant cost, about the time of 6 predictor winner fits per fold). Not measured (no real run).
2. **Smoke chain time.** The same table costs (dev frame, tiny label sample) were not measured; the 30-minute smoke limit is untested for this contest.
3. **Which fix labels.** The hardware / software labelling comes from `labels.yaml HW_RES / SW_RES` (the label contest's); tickets with any other fix are left out, as in the older study.
4. **Fold design.** Earlier numbers (text only 0.967 and best fusion 0.9671) were on random device-grouped folds; forward weekly folds will give different numbers, and each week has a few hundred tickets (a gain of 0.008 may be within noise). The switching rule is the project's, not the old one-standard-error rule.
5. `test_layout::test_no_versioned_names_in_new_tree` fails on `docs/mentor/v6_*` files that predate this step.
