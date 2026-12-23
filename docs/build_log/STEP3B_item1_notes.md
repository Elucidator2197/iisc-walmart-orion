# STEP 3B item 1: the fix classifier, full grid (notes for docs/DECISIONS.md and docs/OPEN_QUESTIONS.md)

Written by the item-1 worker; the shared documents (DECISIONS, OPEN_QUESTIONS, PLAN, PARAMETERS, docs/parameters/*, project.yaml, Makefile) were not touched. Nothing was trained on the real
frame; nothing was run through `make`; the full suite and `docs/parameters/run_all.sh` were not run.

## What was found
The "1,933-setting v4 study" is Study 7 (root-cause memory). Fifteen `7_root_cause_results.json` files under `_archive/` hold the same 1,933 (board, configuration) pairs (boards B 307, C 813,
Cd 813): v4 (dev W35/W36) in 9 files (including `reports_old/v4`), v5 (four forward folds) in 6 files (v5, v5.1, v5 smoke). v6 has no fix study. Every file is cited in
`docs/build_log/FIX_EARLIER_RESULTS.md` section 1; old results per version in sections 3 and 4 (all tables marked "older data"); the union per setting in `docs/build_log/FIX_GRID_UNION.csv`
(2,010 rows = every setting of the contest, with `source`, `versions`, `old_boards`, old label, old macro-F1 of v4 and v5). Both are produced by `docs/build_log/scripts/fix_grid_union.py`.

## Counts
Before: 283 settings (39 Tier 1, 244 Tier 2). After: **2,010** (39 Tier 1, **1,971** Tier 2). New: **1,727** settings, all Tier 2.

| candidate (family) | before | after | new from the earlier study |
|---|---|---|---|
| most_common_fix, text_ridge, text_linear_svm, nearest_tickets, hybrid_text_telemetry, text_sgd, text_lightgbm | unchanged | unchanged | 0 |
| text_logistic | 41 | 48 | +7 (TF-IDF (1,2), min_df 1; the 8th = an existing setting) |
| text_complement_nb | 27 | 29 | +2 (the 3rd = an existing setting) |
| tel_similarity_knn (tel_similarity) | 0 | 720 | 15 measures x 6 k x 2 weightings x 4 prior blends |
| tel_class_prior, tel_gaussian_nb, tel_logistic, tel_random_forest, tel_extra_trees, tel_hist_gb | 0 | 1, 4, 24, 32, 16, 16 = 93 | 93 |
| the same 7 candidates with suffix `_device` (device-scope board) | 0 | 720 + 93 = 813 | 813 |
| text_cosine_knn / hybrid_tfidf_telemetry / late_fusion / early_fusion / stacking | 0 | 12 / 66 / 9 / 4 / 1 = 92 | 92 |

Union: 1,933 archived pairs -> 204 telemetry-only settings are on both board B and board C (duplicates removed) -> **1,729** distinct settings (B only 103, B and C 204, C only 609, Cd 813). Two of
them equal settings the contest already had (text_logistic C 10 / none / (1,2) / min_df 1 and text_complement_nb alpha 0.3 / (1,2) / min_df 1): they exist once, `source = both`, versions `v4,v5,current`.
1,729 - 2 = 1,727 new settings. Every one carries `origin: ["v4", "v5"]` on its grid block (`configs/contests/fix_classifier.yaml`).

## Decisions (numbered; file, old, new)
1. **One contest, one data definition.** The earlier boards B, C and Cd used other rows (3,013 incidents). Here every candidate is scored on the contest's validation tickets (the R1 case tickets of the
   fold week with a known fix, all with the 135 inputs). Telemetry-only methods (old board C) and every method that needs telemetry fit on the telemetry pool (training tickets with `has_telemetry`,
   the earlier "memory"); the text-only classifiers use the whole pool as the contest's other text candidates do. `src/ew/classifiers/fix_old.py` (new).
2. **Device-scope board (old Cd).** Seven candidates with suffix `_device` and their own families (`tel_similarity_device`, ...). `FixCandidate.fit_score` keeps only device-scope fix classes in training and
   validation (`tickets.old_study.device_scope`: the six classes of the archived JSON `device_scope`), raises `Skip` when fewer than 2 such classes or no such validation ticket exist. Own families, so
   screening (per family) and the finalist rule never compare two different sets of validation tickets. `src/ew/classifiers/fix_text.py` (`FixCandidate.__init__`, `fit_score`).
3. **`decide_fix` never lets a `_device` setting win.** The winner is chosen among the all-cause candidates (old behaviour, same keys in winner.json); the device board gets its own floor (reference top-3 of its
   rows) and winner, written as `device_scope` (None when no device row exists) with `device_scope_note`. A device board alone decides nothing (returns None). `fix_text.py` (`_fix_board`, `decide_fix`).
4. **Tier 2 for all of it** (PLAN 8.2 "T2"); no invented Tier 1 settings. `tests/unit/test_extended_grids.py` `test_new_settings_of_an_existing_candidate_are_tier_2_...`: candidates with an `origin` mark are
   exempt from "a new family has 3 to 6 Tier 1 settings" (old: no exemption; new: `earlier_study` set).
5. **Constants the old code fixed** (300 trees for forest / extra trees, 200 for the importance and proximity forests, NCA 60 iterations, TF-IDF (1,2) min_df 1 sublinear 50,000, late-fusion text model
   C 3 / no class weight, telemetry forest leaf 5 / balanced) are in `tickets.old_study` of `fix_classifier.yaml` (new block), not in settings. Random choices take the job seed (the old study used one fixed constant).
6. **Deviations from the old code (all small, deliberate):** the k-nearest vote is `fix_text.vote` (similarity weights clipped at 1e-6, `argpartition`) instead of the old raw-similarity weights and `argsort`;
   Jaccard symptoms use `ew.explain.kg.symptoms` (30 level/trend symptoms, cut-offs = the percentile of the telemetry pool) instead of the old 28-symptom `graph.symptoms_frame` with feature quantiles of the
   memory; the old text classifiers become `text_logistic` / `text_complement_nb` settings with `ngram_range [1,2], min_df 1` (same estimator, fitted on the whole pool instead of the 3,013 incidents);
   `class_weight` None is written `"none"`; the prior blend is a setting `prior_blend` (0 for none) on every telemetry-only candidate.
7. **Fit cache.** `fix_old.cached` (12 entries, least recently used, key = content hash of the pool, spec and seed): the four prior blends and the k / weighting variants of one measure fit it once. The runner's job
   order is setting-major, so the four folds of one group are consecutive. Results are identical with or without the cache (test).
8. **Provenance:** `origin` on grid blocks (ignored by `expand_grid`) + `FIX_GRID_UNION.csv`; `Setting` (src/ew/contest/grid.py) was not touched.
9. `docs/build_log/AG8_counts/unused_imports_older_modules.csv`: row `src/ew/classifiers/fix_text.py,19,Optional` removed (the name is now used by `_fix_board`); the other row (line 31, `paths`) is unchanged
   because no line above 36 of `fix_text.py` moved.
10. New fixture `tests/fixtures/fix_classifier_before_3b.json` (the 283 settings before this step, to test that none changed).

## Files
Created: `src/ew/classifiers/fix_old.py`, `tests/unit/test_fix_union.py`, `tests/fixtures/fix_classifier_before_3b.json`, `docs/build_log/scripts/fix_grid_union.py`, `docs/build_log/FIX_GRID_UNION.csv`,
`docs/build_log/FIX_EARLIER_RESULTS.md`, this file. Edited: `configs/contests/fix_classifier.yaml`, `src/ew/classifiers/fix_text.py`, `tests/unit/test_extended_grids.py` (decision 4),
`docs/build_log/AG8_counts/unused_imports_older_modules.csv` (decision 9). Not edited: src/ew/core, src/ew/contest, src/ew/rounds, src/ew/predictor/contests.py, any hash file or test of hashes.

## Stale rows
The YAML and `fix_text.py` are part of every fix_classifier code hash and config hash, so every stored fix_classifier row (smoke rows included) is stale; expected. The settings that existed keep their ids and
order (test). `tests/gates/test_g6_ticket_side.py` (`COUNTS["fix_classifier"] = 9`) and `test_resolved_values.py` read stored smoke rows: they need `make smoke` again (Tier 1 only: 9 smoke settings, unchanged).

## Tests (run: targeted files only)
- `tests/unit/test_fix_union.py`: **35 passed** (union against the 15 archived files = 1,729, by candidate; 15 x 1,933 pairs; the 204 shared; 2 overlaps; CSV = grid; every table "older data"; Tier 2 + origin;
  the 283 earlier settings unchanged; 19 candidates through `fit_score` on synthetic tickets, with the resolved block longer than the setting; prior-blend arithmetic; fit cache; seed determinism; one-class pool
  skipped; only title and description reach the text methods; device board classes / rows / floor; device board skipped when empty; `decide_fix` with and without device rows).
- `tests/unit/test_ticket_side.py`: 20 passed (unchanged tests of the fix classifier included).
- `tests/unit/test_extended_grids.py`: first-plan-unchanged, no-duplicates, tier tests and the synthetic fit of every fix_classifier setting (2,010 settings, 0 FAILED) pass for `fix_classifier`
  (22 selected tests passed). The synthetic fit of the 1,727 new settings alone takes 22 s.
- **Fail until the shared documents are regenerated (not caused by a defect):** `test_extended_grids`: `test_setting_ids_of_settings_csv_...`, `test_the_fit_check_file_...`, `test_counts_in_plan_...`;
  `test_parameter_inventory` (5 tests); `test_rounds_plan::test_r1_plans_every_setting...` (all read docs/parameters/settings.csv, fit_check.csv, PLAN counts). Also failing, from other workers' changes:
  `test_extended_grids::test_new_settings_of_an_existing_candidate_...` stops with `KeyError: 'ticket_triage'` (`tests/fixtures/original_settings.json` has no entry for the new contest; the fix_classifier
  part passes, run on its own), `test_code_rules::test_the_older_modules_with_unused_imports_are_listed...` (`src/ew/detectors/log/event_lookup.py` line 24 `Tuple`, `src/ew/predictor/studies.py` line 17 `np`;
  not in files of item 1).
- Smoke slice: `ew smoke` refuses the real root and runs Tier 1 only (`steps.run_one(..., tier=1)`), so it cannot exercise the Tier 2 candidates; they were exercised on synthetic tickets only.

## Open questions
1. **"26 classifiers" (PLAN 8.2).** The archived files hold 24 telemetry classifier configurations and 11 text classifier configurations (35); no count of 26 appears anywhere. All 35 are built. Which 26 did the plan mean?
2. **Feature-set rows (363 per file = 11 feature sets x 33 settings)** are not part of the 1,933 and are not built: they need the extra Orion tables (performance categories, event log, disk/SMART, battery, driver errors,
   app performance, top processes, Wi-Fi) as inputs for the case tickets; the contest's inputs are the 135 of the frame (and the store has no disk-health or battery table, decision AG5-3).
3. **Old data are not comparable** (6 other folds / 3,013 incidents; telemetry window ended 3 days before the ticket for board C); the old scores in `FIX_GRID_UNION.csv` are for orientation only.
4. **Run size.** 2,010 settings x 4 folds at R1 = 8,040 jobs for this contest alone (R1 uses one fold: 2,010 jobs); the heaviest are `tel_hist_gb` (11 classes, 135 inputs), the `nca` and `rf` similarities and
   `stacking` (5 inner folds); the budget table (`ROUNDS_BUDGET.csv`) counts this contest in jobs only ("not timed"). `ew docs` shows the winner only; the device board is in `winner.json` (`device_scope`) and
   not yet in `docs/STUDIES.md` (the reader `fix` in `src/ew/report/docs_readers.py` was not changed).
5. **Reference-incident quality** (`ref_p5`, `ref_hit3`) of the earlier study is not a metric here (the contest decides by macro-F1 with a top-3 floor).
6. `docs/parameters/*` generators were not run: they must be re-run for `settings.csv` (2,010 fix rows), `contests.csv`, `fit_check.csv`, the PLAN counts table and the fixed-values inventory (new `tickets.old_study` constants).
