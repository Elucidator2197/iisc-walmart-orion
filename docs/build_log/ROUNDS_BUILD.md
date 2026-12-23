# ROUNDS build notes (steps 0 to 10; file:line)

## Step 0c. Sample caps, A+B placeholders, the two addons failures, the killed-run status

### Training-sample caps (every family and detector that has one)
**Predictor families** (a cap is a `train_sample` setting, applied by `FamilyCandidate.prepare`, `src/ew/predictor/families.py:176-185`):
| family | cap | where it is set |
|---|---|---|
| KNN | 50,000 rows (all 72 settings) | `configs/contests/predictor.yaml`, `train_sample` of every knn setting |
| RBF SVM | 5,000 to 50,000 rows, 20,000 in Tier 1 (all 93 settings) | `configs/contests/predictor.yaml`; text of the module `src/ew/predictor/more/rbf_svm.py:1-2` |
No other predictor family is capped (LightGBM, XGBoost, forests, boosting and the ensembles fit all rows); the members of the voting and stacking ensembles are forests, boosting and logistic regression only (test).

**Detectors** (`sample_rows`, healthy rows used to fit; `configs/contests/metric_detectors.yaml:30` = 20,000, `log_detectors.yaml:43` = 20,000, `seq_detectors.yaml:40` = 20,000): one-class SVM `src/ew/detectors/metric/ocsvm.py:20-23`; LOF `metric/lof.py:20-23`; kNN distance `metric/knn_distance.py:18-20`; elliptic envelope `metric/elliptic_envelope.py:21-23`; Half-Space Trees reference sample (`window` rows) `metric/half_space_trees.py:27`; count LOF `log/count_lof.py:24-26`; tf-idf count LOF `log/count_tfidf_lof.py:21-24`. The NAB threshold sample (`nab_train_sample`) is `src/ew/detectors/candidates.py:110-113` and `src/ew/predictor/families.py:129-135`. The extras take `train_sample` per setting (`src/ew/predictor/extras.py:95`).

**Contests that reuse a capped family or detector:**
| contest | uses | cap applied before | after this step |
|---|---|---|---|
| a_plus_b | all 26 families, including KNN and RBF SVM | **none** for the YAML placeholders (they carry no `train_sample`); the real settings copy the winner's, with its cap | the family default applies to any setting without its own cap |
| macs | random forest, extra trees, XGBoost | none needed (not capped families) | unchanged |
| addons | one forest | none needed | unchanged |
| issue_type | forest, logistic regression | none needed | unchanged |
| extras | its own models | per-setting `train_sample` | unchanged |
| fusion, a_plus_b, variants | read detector scores; do not build detectors | n/a | unchanged |
**Fix** (`src/ew/predictor/families.py:41-69`, `:176-185`): `family_sample_caps()` reads the cap of each capped family from the predictor contest YAML (its first setting's `train_sample`: KNN 50,000, RBF SVM 20,000) and `effective_sample_cap(family, params)` returns the setting's own `train_sample`, else the family's cap; `prepare` uses it. The predictor contest is unchanged (every one of its settings carries the parameter), so its job keys do not change except through the code hash, which this step changes on purpose. The row now also stores `train_rows_fitted` in the resolved parameters (`families.py:200`). Test: `tests/unit/test_sample_caps.py` (no contest builds an uncapped instance of a capped family; the A+B candidate caps; a setting's own cap wins; ensembles hold no capped member).

### A+B placeholders
The 26 entries of `configs/contests/a_plus_b.yaml` carry only `{score_set: none, part: test}`; they exist so the candidates can be built. The contest's real settings are B's winning setting with each score set (part 1, `part1_settings`, `src/ew/predictor/a_plus_b.py:122-128`) and B's finalists with the chosen set (part 2, `part2_settings`, `:150-158`). `APlusBCandidate.fit_score` (`a_plus_b.py:91-96`) now raises "a placeholder" for a setting with no model parameter, so a YAML entry can never be fitted. The three dev failures of the stopped timing run (stacking_ensemble and voting_ensemble: `KeyError 'members'`; mlp: `KeyError 'hidden'`) were exactly that. Test: `tests/unit/test_sample_caps.py` (placeholder refused; real part 1 and part 2 settings carry B's parameters).

### The two failed addons jobs (stored rows of run `addons_plan_probe_20261026_192847`, fold 2026-W36, setting `category_scores`, `with_group: false`)
**Dev (stored as `skipped`, not failed):** `not judged: group category_scores: 103777 training rows and 0 validation rows with data; cannot be judged`. Cause (read, not guessed): `configs/frame.yaml:91` `category_gap_where: NOT (t.date BETWEEN '2026-05-02' AND '2026-09-20')` ("Windows PCs have no category rows then"); the W36 window ends in the first days of September, entirely inside that gap, so no validation row has data, and `AddonCandidate.fit_score` (`src/ew/predictor/addon_contest.py:80-84`) raises `Skip` as designed. It is a property of the data, not a bug; the group can only be judged on folds whose window reaches past 20 Sep (W39). Test: `tests/unit/test_addons_gap.py`.

**Full (stored as `failed`)** traceback, as stored:
```
File "<root>/src/ew/predictor/addon_contest.py", line 82, in fit_score  X_tr, names = attach_group(train, g, int(a["span"]), pool)
File "<root>/src/ew/predictor/addon_contest.py", line 61, in attach_group  gf = group_frame(fp, g, span)
File "<root>/src/ew/predictor/addon_contest.py", line 39, in group_frame  X, names = AD.build_group(fr, span, group)
File "<root>/src/ew/cases/addons.py", line 117, in window  out = con.execute(f"""SELECT Q.i, {agg} FROM Q JOIN {T} T ON T.pc_key = Q.host AND T.d BETWEEN ... GROUP BY Q.i""").df()
_duckdb.OutOfMemoryException: Out of Memory Error: could not allocate block of size 256.0 KiB (5.5 GiB/5.5 GiB used)
```
Cause: `group_frame` builds a group for **every row of the frame file at once** (485,056 rows at full scale) in one DuckDB join, on a connection limited to 6 GB (`src/ew/cases/addons.py:35`, `connect(None, memory="6GB")`). Fix: `window` queries the frame rows 50,000 at a time (`CHUNK_ROWS`, `src/ew/cases/addons.py`, new `window` and `_window`), concatenating the matrices; every row is independent, so the result is the same; a chunk in which no row has data keeps all columns. The file is not one of the five files the frame hash covers (`frame.py:310-312`). Test: `tests/unit/test_cases_addons.py::test_chunked_queries_give_the_same_matrix_and_a_chunk_without_data_has_every_column`.

### The killed-run status
`results/_status.json` said "running" for the plan run killed on 26 Oct. The old record is in `_archive/ROUNDS/_status_killed_plan_run.json` (logged in `_archive/MOVES.csv`); the file now says "idle". `python -m ew status` (`src/ew/orchestrate/status.py`, `effective_job`, `live_runs`) shows a "running" record as "stopped (killed or crashed ...)" when no `ew run/plan/smoke/screen/round*` process is alive. Test: `tests/unit/test_status_killed.py`.

## Where the engine stops a job because of time (step 2)
- `ContestRunner.run_jobs(max_seconds=...)`: `src/ew/contest/runner.py:294`, `:299`, `:352-355`: jobs that would start after the budget are stored as `trimmed`. It stops no running job.
- `run_stage` (`:399-403`) and `run_two_stages(stage1_seconds, stage2_seconds)` (`:411-455`) pass the budgets on.
- The same parameter is passed along by `steps.py` recipes (`max_seconds`), `detectors/run.py`, `explain/kg/run.py` and `predictor/studies.py`. `run_all.run` (`src/ew/orchestrate/run_all.py:56`) and `plan.probe_contest` (`plan.py:190`) pass none, so no time limit is active in any command today.
- The disk watchdog (`runner.py:325-331`) stops a run below the free-disk floor; that is not a time limit.
- **The round targets pass no `max_seconds`**, and `tests/unit/test_rounds_no_time_limit.py` checks it.

## Step 1. The hash baseline
`docs/build_log/scripts/hash_snapshot.py` wrote `results/_runs/hash_before.json` (22 contests; per contest the config hash, the code hash of every candidate, and the job key of every setting x scale x fold x seed, computed with `ContestRunner._code_hash`, `._config_hash`, `ew.core.hashing.job_key` and `provider.frame_hash`). The contests `calibration` and `lists` read the predictor winner's saved rows, so their frame hash (and with it their job keys) cannot be computed before the predictor has run; their code and config hashes are recorded. `docs/build_log/scripts/plain_plan.py` pinned what a plain `make run` plans (`results/_runs/plain_plan_before.json`: the schedule of tier steps, `steps.expected_settings` for every contest, scale and tier, and the sha256 of `run_all.py` and `plan.py`). Snapshot `ROUNDS_start`.

## Where the round code lives, and why (a conflict in the instructions)
The code hash of a stored row covers the candidate's source file, **every file in `src/ew/core/` and `src/ew/contest/`** (so `runner.py`, `selector.py`, `store.py`, `paths.py`, `hashing.py`) and the contest YAML (`src/ew/core/hashing.py:67-110`). The task allows edits to "the runner" and "the selector" and also requires step 7 (the hashes after must equal the hashes before). Both cannot hold: an edit of `runner.py` or `selector.py` changes the code hash of every setting of every contest. So **no file of `ew/core`, `ew/contest`, any candidate source file or any contest YAML was edited after step 1.** The round machinery is a new package, `src/ew/rounds/`, that wraps the engine:
- `rounds/runner.py` `RoundRunner(ContestRunner)` overrides `run_jobs` and `_base_row` and calls the base class for the work;
- `rounds/context.py` redirects the files of a screening round by replacing `ew.core.paths.get_results_dir` for the length of a `with` block and setting the existing `EW_SCORES_SCOPE` hook;
- `rounds/provider.py` wraps the contest's provider to cut the training rows to K weeks (the frame hash, data hash and files are the inner provider's);
- `rounds/guard.py` is the selector guard, applied in `steps.decide` and in the R3/R4 recipes (`ew/contest/selector.py` itself is untouched, so its results on existing fixtures are the same);
- the CLI (`__main__.py`), `Makefile`, `orchestrate/steps.py` (`decide` only) and `report/command.py` (the call that builds the rounds report) are not in the hash.
Test `tests/unit/test_rounds_hashes.py` recomputes every hash and job key and compares with `hash_before.json`; it passes.

## Step 2. The flags
`ew run --stage R0..R4 [--scale dev|full] [--folds W37,W39] [--train-weeks K] [--survivors FILE] [--only C ...]`. Without `--stage` the flags `--scale --folds --train-weeks --survivors` are refused (a partial run must never write into the tables the selector reads); with no flag `ew run` is what it was. The engine's `folds=` parameter of `run_jobs` is wired through the round runner (the folds of the round); the plain `run_all` path is unchanged.
- **Stage in every row, and in the key for R0-R2:** every row of a round carries `{"round": ..., "train_weeks": K}` in `params_json`. A screening round adds `_round` and `_train_weeks` to the variant, so they are part of the job key and of `variant_json`; the provider takes them out before the frame is read. R3 and R4 rows have the plain key (an R3 job is the plain dev job).
- **K** (`--train-weeks`): `RoundProvider` keeps the rows of the K most recent distinct weeks of the training table, counted after the purge, exactly as the learning curve contest does (`studies.py` `StudyCandidate`); validation rows are untouched; it does not touch the frame, so the frame hash is unchanged (test). A contest whose provider has no training rows (duplicates) is marked in `configs/rounds.yaml no_training_weeks` and K does not apply to it.
- **No time limit:** `RoundRunner.run_jobs` refuses `max_seconds`; no round module passes one; the Makefile targets have no timeout (`tests/unit/test_rounds_no_time_limit.py`). The places where the engine could stop a job on time are listed above ("Where the engine stops a job because of time").

## Step 3. One pool
`recipes.py` passes `plan.all_settings(contest_cfg)` (every setting whatever its Tier) to the runner. Test `tests/unit/test_rounds_plan.py`: R1 plans a number of settings equal to the rows of `docs/parameters/settings.csv` for every contest that uses R1, and the recipe hands all of them to the runner (predictor 2,410; issue_type; label_classifier). The round report never splits by tier.

## Step 4. `ew screen`
`src/ew/rounds/screen.py`; per family the top `keep_fraction` of the settings that entered (at least one), plus every setting within `margin` of the family's best, plus the reference; failed, skipped, NaN and settings with a missing fold are dropped with the stored reason (the reference still moves on). `results/<contest>/survivors_<stage>.json` lists every setting that entered with score, per-fold scores, rank in its family, rank overall, decision and reason (and a .csv). R3 writes `finalists_R3.json` with the plan's finalist rule (`project.yaml finalists`); for add-ons every survivor moves on because the add-on decision compares the two settings of a group.

## Step 5. The selector guard
`ew/rounds/guard.py`: `selectable_rows` removes a row that carries a screening tag and every setting that lacks an ok row for a fold the scale requires (a fold on which no setting could be judged is required of nobody). Used by `steps.decide` and by the R3 and R4 recipes. Tests: a screening row, or a one-fold row, with a higher score is never chosen; the tie, finalist and switching rules give the same results as before on complete rows (`tests/unit/test_rounds_screen.py`).

## Step 6. The report
`src/ew/rounds/report.py`, called by `ew report` (after the normal report): `reports/rounds/<R0..R4, between>/` with `report.md`, `tables/*.csv` (`settings_<contest>.csv` with the parameters, score, rank in the family and decision; `counts.csv` with in the grid / entered / advanced / dropped; `rows_behind_<contest>.csv`; `scores_side_by_side.csv` and `rank_agreement.csv` (Spearman between consecutive rounds); `winners.csv` with the number of settings that entered each round beside each winner; for R0 `learning_curve.csv`, `reference_reproduction.csv`, `gap_*.csv`, `window_*.csv`), `figures/*.png` (per contest and family: score against each main hyperparameter, advanced against dropped; the learning curve with K), and a "Rounds" section in `docs/RESULTS.md`. Every R0-R2 table has a `label` column "screening: <training weeks>, <folds>, <scale>".

## Step 8. Make targets
`make round0`, `make round1 K=..`, `make screen1`, `make round2 K=..` (passes 2K), `make screen2`, `make round3`, `make round4`; `make run` is unchanged. Each target prints the plan first (round, training weeks, folds, scale, "time limit: none", the contests in order with the number of settings in the grid and entering the round).

## Step 9. The time table
`docs/build_log/ROUNDS_BUDGET.csv` (`src/ew/rounds/budget.py`): per contest and round, settings entering (low, high), jobs, hours (low, high) and a `basis` column, for K = 8, 12 and all weeks, with totals per round and per scenario. Measured: the stored probe rows of the stopped timing run. Estimated: those times moved to the K weeks by rows (capped families by the capped rows; L1 logistic regression by rows^1.3, a guess) and, for the predictor, the dev timings plus 9 full-scale jobs ("estimated from dev timings and 9 full-scale jobs, not probed"). Guessed: the share of settings that moves on (low = the top share only, high = a third more for the margin) and the dev-to-full factors outside the 7 measured families. Not timed: 11 contests and A+B (counted in jobs, left out of the hours: every total is a lower bound).

## Step 10. Tests, privacy scan, snapshot
- Full suite (`make test`, run alone at 22:56): **1,498 passed, 2 skipped, 5 failed** in 26 min 30 s. The 5 failures were the freeze-gate tests (`tests/gates/test_gate_g6_freeze.py`), which read the stored smoke rows; those rows were stale because step 0 changed the code and the window YAML (expected). `make smoke` was run again (the first attempt was stopped by the disk watchdog at 14.95 GB free, below the 15.5 GB floor, right after the suite's temporary files; no row written; the second attempt: 22 contests done, failed: none, 208 s) and `tests/gates` then passed (59 passed). So the suite is 1,503 passed, 2 skipped, 0 failed.
- New tests: window limit 4, fusion scaling 18, sample caps 7, killed-run status 4, add-on gap 2, chunked add-ons 1, round engine 8, screen and guard 7, plan 8, CLI 5, R0 5, end to end 2, hashes 4 (1 skipped until the after file exists; it now exists), no time limit 3. Changed tests: orchestrate (window 90 instead of 180), extended grids (window first settings without 180), code rules (`src/ew/rounds/` is in the clean scope; the list of unused imports of older modules regenerated).
- Privacy scan (`ew privacy-scan --only-paths` on all new and changed files): no name, serial, address or token; the only findings are plain numbers 100000 and 200000 in docs/PLAN.md and docs/OPEN_QUESTIONS.md (grid values equal to a store column value, OQ-72) and the salted keys `pc_...` and counts in docs/build_log/DATA_EXPLAINED.md (the previous task's file, which shows salted keys on purpose).
- `results/_runs/hash_after.json` written by `docs/build_log/scripts/hash_snapshot.py`: 22 contests, 39,508 job keys, identical to `hash_before.json`.
- Snapshot `ROUNDS_BUILT`.
