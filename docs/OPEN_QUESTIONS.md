# Open Questions

This file is updated by every agent prompt. Questions are never removed, only answered.

## AG1 — Move and Skeleton

### OQ-1: psutil not installed
`psutil` is not in requirements.lock.txt and does not import. It is needed by the runner disk watchdog (disk free check below 15.5 GB) and by `ew/core/timing.py`. Left out of the new code until installed. **Next prompt: AG2 should note this and mock the check in unit tests.**

### OQ-2: shap not installed
`shap` is not in requirements.lock.txt and does not import. It is needed by `ew/explain/shapley.py` (AG6). Left out until installed. **Next prompt: AG6 must guard the import.**

### OQ-3: pytest not installed
`pytest` is not in requirements.lock.txt and does not import. `make setup` runs pytest. Left out until installed. **Workaround: AG1 unit tests are run directly with `python -m pytest` — if that fails, tests are run with the stdlib `unittest` runner instead.**

### OQ-4: .git not moved to _archive/old_git
`os.rename` on `.git` is refused by the macOS sandbox, and the unsandboxed move was declined by the user (instruction: leave .git). The `.git` folder remains at the project root. The plan says "the new project does not use git" and the old `.git` moves to `_archive/old_git`. Status: **not done**. The `.git` folder is noted in AG1.md as an item left in place.

### OQ-5: THESIS_BUILD_GAPS.md in docs/
There is a file `docs/thesis/ASSUMPTIONS.md` but no file named `THESIS_BUILD_GAPS.md` under docs/. The prompt says to find `THESIS_BUILD_GAPS.md` anywhere under docs/ and move it to docs/reference/. The root `THESIS_BUILD_GAPS.md` was moved to `_archive/old_root/`. No docs/ copy was found. If one is added later it should go to `docs/reference/`.


## AG2 — Contest engine (resumed run)

### OQ-6: psutil and shap installed (answers OQ-1 and OQ-2)
pip worked in this environment. psutil 7.2.2 and shap 0.54.1 were installed into `.venv` and pinned in `requirements.txt` (AG1 decision). `core/disk.py` still uses `shutil.disk_usage` and takes an injected free-space function in tests, so it does not need psutil; `core/timing.py` uses `resource` and `tracemalloc`. Neither package is imported by AG2 code. AG6 may still guard the shap import.

### OQ-7: real pytest installed (answers OQ-3) — needs the user's OK
The offline shim in `.venv` site-packages has no fixtures, conftest, `monkeypatch.setenv` or `-x`, so the AG2 tests could not run on it. `pip install pytest` (9.1.1) was run and pinned in `requirements.txt`. This goes beyond the AG1 decision (psutil and shap only). The shim file `pytest.py` is left in place; the real package directory takes precedence. If you want the shim back, uninstall pytest.

### OQ-8: `make test` does not exist
The resume message says to run `make test`. The Makefile is outside the files AG2 may change, so no target was added. Tests are run with `PYTHONPATH=src:. .venv/bin/python -m pytest -q tests`. Suggested one-line target for the next prompt that owns the Makefile: `test: ; PYTHONPATH=src:. $(PY) -m pytest -q tests`.

### OQ-9: rule 11 against the AG2 text "predictions are kept only for the winner and the top 3"
Item 9 says predictions are kept only for the winner and the top 3; rule 11 and test k say the validation predictions of every job are saved. Rule 11 was followed: every ok job has `predictions/<key>.parquet` (small). Nothing is deleted. If disk becomes a problem at full scale, a later prompt can move the non-top-3 files into `_archive/` with a log.

### OQ-10: finalist cap and the reference setting
"At most 4 per family" is applied to the top-2 plus the settings within 0.006 of the second. The reference setting is added on top of that (so a family can have 5). If the cap should include the reference, change `select_finalists` and test `test_finalist_rule_hand_worked`.

### OQ-11: tie rule over more than two settings
The tie group is every setting whose mean is less than the margin (0.006) below the best; the lowest simplicity rank in the group wins. A difference of exactly 0.006 is not a tie. The switching rule is then applied against the setting marked reference.

### OQ-12: params_json layout
`params_json` is `{"setting": <grid values>, "resolved": <get_params(deep=True) or equivalent>, "reference": bool, "simplicity_rank": int}`. The grid values identify the setting for the selector; the resolved block holds every library default. A failed, skipped or trimmed job has an empty `resolved` block (the model was never built).

### OQ-13: placeholder rows (trimmed, skipped)
They are stored under key `<job key>.<status>` so that a later real run of the same job is not blocked and no stored row is ever overwritten. A rerun adds the real row next to the placeholder.

### OQ-14: other contest YAMLs are empty stubs
`configs/contests/*.yaml` other than `toy.yaml` contain only comments, so `load_contest_config` rejects them ("expected a dictionary root"). Each owning prompt (AG3 to AG8) must fill its YAML. New optional contest keys accepted by the loader: `scales`, `provider`, `thresholds`.

### OQ-15: derived tables are regenerated
`report.md`, `rows.parquet` and `tables/*.csv` are rebuilt from the stored row parts on every run (they are views of the rows, not results). Row parts and prediction files are never overwritten.

### OQ-16: git
Rule 3 says no git commands. One read-only `git ls-files` was run by mistake, and a `git rm --cached` was attempted in the same step and refused by the permission system (nothing changed). No commit and no index change were made.

## AG3 — Data and cases

### OQ-17: build_store / build_tickets are ported but cannot be shown to rebuild the real stores
The 25 Oct stores must not be rebuilt, so `ew/data/build_store.py` and `build_tickets.py` are tested on tiny raw fixtures only (`tests/unit/test_data_build.py`). Two parts of the 25 Oct build are NOT ported because their inputs are outside the AG3 folders: (a) the W43 telemetry week also held the newest core readings of 22-23 Oct (`data/fleet/telemetry/2026-W43` of the old layout); (b) the v4 link columns (`linked_host`, `ci_host`, `link_match`, `pc_key_v4`) of the old ticket store came from the old devices table (`artifacts/`), the port derives them from the registry. Neither affects frame R1 (it reads the v5 labels and the fleet link only). The real-data commands refuse to run without `--rebuild`, and `--rebuild` is refused by `ew run data`.

### OQ-18: the 135 inputs plus profile codes
PLAN 2.7 says "135 core inputs ... plus profile codes". The reference result (0.7832) and frame R1 use the 135 inputs only. The frame file carries the four profile codes as separate columns (`profile_*`, crc32 of model, manufacturer, chassis, operating system as of the window end); gate G3 does not use them. The old as-of code compared a datetime history with integer days, so it had no checked reference; the new code converts both to dates and is unit-tested (a reimage after the window cannot leak in).

### OQ-19: PLAN says "window of 45 days", the old code reads 43 calendar days
The feature window is days [end - 42, end] (43 days; `window_days - gap_days` = 42), and the Saturday-design eligibility counts days with readings in [end - 45, end] (46 days). Both are what built the 485,056 rows, and both follow from `window_days` and `gap_days` in `configs/frame.yaml`. The plan text "45 days ending 3 days before the reference day" reads as the first of these; the numbers are unchanged.

### OQ-20: all_saturday and the label cut-off
In the `all_saturday` design the Saturdays of W35 to W39 have label windows that run past the 27 Sep label cut-off; the old code cuts them at the cut-off (labels only as known on 27 Sep). The port does the same, so the labels of those weeks are right-censored. Reported, not changed.

### OQ-21: smoke scale weights
Smoke keeps the weights of the full frame (a fixed 1% of PCs by hash, same weeks). Weights are not recomputed for the slice. The plan does not say; change `provider.smoke_view` if a recomputed rate is wanted.

### OQ-22: frame hash includes the cases code
`frame_hash` covers the settings, the scale, the store build records, the five cases source files and the configuration values that decide rows. Editing `frame.py`, `folds.py`, `features.py`, `labels.py` or `link.py` therefore changes every frame hash and invalidates stored result rows (as intended: the engine rejects them). `data/cases/frame_hashes.json` was written after the last edit of those files.

### OQ-23: unit tests need the data gate
`FrameProvider.get` and `build_frame` raise `GateError` when `data/_build/data_gate.json` is missing or failed. Fixture tests write a passing gate into their temporary data folder. The real gate passed on 25 Oct data (D1 to D6).

### OQ-24: pytest.main in `ew setup`
`cmd_setup` called the offline shim's `pytest.run_tests`; with real pytest installed (OQ-7) it now calls `pytest.main`. AG1 code, one line changed.

### OQ-25: two writes outside the intended folders, both moved
`data/store/cleaning_log.csv` was written by mistake into the read-only store during development; it was moved to `_archive/AG3_misplaced/` (logged) and `cleaning_log.csv` now lives in `data/_build/`. A stray `raw.py.bak` from a `sed -i.bak` is also in `_archive/AG3_misplaced/`.

## AG4 — Predictor and evaluation

### OQ-26: the profile columns are still in the frame file (decision AG4-3)
The AG3 frame file carries four `profile_*` columns. Removing them would change the frame hash, which the user asked not to do, so they stay in the file. `FrameProvider.get` now drops them from every table it returns; the codes reach a candidate only through the side file `data/cases/profile_<frame>.parquet` (`ew.predictor.profile`). B's grid carries `profile_codes: false` in all 393 settings; the add-on contest tests `profile_codes` with the add-on rule.

### OQ-27: NAB constants and choices (nab.py, configs/evaluation.yaml)
Written from the published method without network. Stated with less than full confidence and to be checked against the paper before a thesis table uses them: sigmoid slope 5; weights standard (A_TP 1, A_FP 0.11, A_FN 1), reward low FP (1, 0.22, 1), reward low FN (1, 0.11, 2); normalisation null = -A_FN per window, perfect = A_TP * sigma(-1) per window. Choices of this project, not of the paper: the anomaly window is the 14 days ENDING ON the ticket day (so that v6-design cases, referenced on their ticket day, can be detected; "14 days before" read literally would exclude that day); streams are the rows of a fold (one row per PC, so a stream has one point), not daily series; a false positive on a healthy-sample row is weighted by the row's weight; the alert threshold is the weighted top 5% of scores on a 20,000-row sample of the TRAINING rows scored by the fitted model (those scores are in-sample, so for a deep forest the threshold sits lower than it would on out-of-fold scores). A daily score series per PC would need the model to score every day, which no contest does yet.

### OQ-28: calibration needs earlier predictions
The calibration contest trains nothing, so it can only learn from saved validation predictions. A fold is calibrated on the predictions of the earlier validation weeks; W36 has none, so the contest scores W37, W38 and W39 (`scales.fold_list` in calibration.yaml, a new optional key of the engine). Calibration rows are therefore few (a week or two of validation rows) and noisy. The plan's rule "the simpler method wins within 0.01" uses a margin as large as the Brier scores themselves (about 0.02), so on real data every method will tie and `none` will win; the contest reports all eight so the user can see it.

### OQ-29: list designs on validation rows
Validation rows are one row per PC and reference day, and in the v6 design every case is referenced on its ticket day. Consequences: (a) horizons 7 and 14 give the same cases (lead time is 0 for every case), and a horizon above 14 gives the same cases as 14 (rows carry only the 14-day label); the metrics say so (`share_of_cases_with_lead_over_horizon`, `horizon_beyond_label_horizon`); (b) the daily cadence makes one list per reference day among that day's rows, not a list per calendar day over the whole fleet. Distinguishing horizons properly needs rows from the Saturday design, which the validation weeks do not have.

### OQ-30: add-on groups with no table in the 25 Oct store
The plan's Tier 1 add-on groups are event-ID counts, drivers and apps, the top 25 of the 1,033 extra inputs, performance categories, disk and SMART, and battery. The store has no disk-health/SMART or battery table (its 21 extra tables are listed in `data/store/fleet/extra/`). Tier 1 therefore holds event-ID counts (ledger_system_events), drivers and apps (driver_app_presence), the top 25 of the pool, performance categories and the profile codes; disk and SMART and battery are left out. All other groups of `ew.cases.addons` (14) are Tier 2.

### OQ-31: values the plan does not state (extras, deep models, samples)
Epochs 6, batch size 1024, learning rate 0.001 for the CNN and GRU; two convolution layers with max pooling; GRU last state; class-weighted cross entropy; a mask channel per reading. Training samples for the slow candidates: 50,000 rows for the random survival forest, 20,000 for tsfresh. tsfresh feature set `efficient` with missing days filled by the training mean. One model per group needs at least 2,000 rows and 20 cases per group value, otherwise the global model scores that group. KNN: the 50,000-row training sample is applied to ALL 16 KNN settings (the plan names it for Tier 1). Survival durations: days from the reference day plus 1; rows without a ticket are censored at 15.

### OQ-32: issue-type head has no data path yet
The frame carries only a salted ticket key; the issue type is joined from the ticket store (`ew.predictor.issue_type.issue_types_by_ticket_key`). The contest and candidates are written and tested on synthetic cases; it was not run on the real frame in AG4 (not in the AG4 list).

### OQ-33: detector-score file format for AG5 and the A+B no-log flag
A+B reads `data/features/detector_scores/ranking.json` and `<contest>/<detector id>/<fold>.parquet` (pc_key, ref_day, score, role train/valid), defined in `ew/predictor/a_plus_b.py`. AG5 must write exactly this. The "missing-score flag" of the plan is one column `ab_no_log` (1 when any log-detector score of the row is missing); a missing metric-detector score stays NaN and is median-filled. The test of part 1 and the finalist rerun of part 2 are tested on synthetic scores only; the real run waits for AG5.

### OQ-34: two engine changes made in AG4
`selector.setting_table` now skips a fold whose metric is NaN (a validation week with no cases cannot be scored; before, one NaN made the whole mean NaN and broke the tie rule). `scales.<scale>.fold_list` (optional) lets a contest name its folds (calibration, lists). Both are AG2 code; their tests are in the AG4 test files and the AG2 tests still pass.

### OQ-35: Macs
The Mac frame is built by the unchanged frame builder with the two population entries temporarily set to the Mac registry group (`ew.predictor.macs.population_override`); it has its own hash (Windows hash plus group) and is cached under `data/cases/variants/`. It was tested on a synthetic store with Macs; the real Mac frame (39,996 Macs) was not built in AG4. The Mac contest uses the settings the Windows predictor contest chose when its rows exist, else the defaults in macs.yaml.

### OQ-36: size of the add-on pool
`pool_top<k>` joins all 18 groups (about 1,000 columns); at full scale that matrix is several GB and every group is cached once under `data/features/addons/`. Not run in AG4.

## AG5 — Detectors and fusion

### OQ-37: raw message text covers more PCs than the plan says, and part of it is selected by tickets (step L0)
The plan says raw event messages exist for 16,078 PCs from 27 Jul to 9 Oct. The raw tree (`data/raw/orion/system_events_daily_log`, six text pulls) holds text for 28,426 PCs from 25 Jul to 21 Oct; no union of pulls gives 16,078 (details in `docs/build_log/L0.md`). Three pulls (`new_pcs`, `text_pcs`, `sep_incident_pull`) were chosen because the PCs had tickets (old `store.py`), so the sequence detectors use only `option_a`, `backfill_extra` and `oct_extend` (25,389 PCs). Text starts in W31, so training rows before W31 have no text. The plan's number is not matched; the detectors use what the raw tree holds.

### OQ-38: parameter values and definitions the plan leaves open (detectors)
Isolation Forest: Tier 1 keeps `max_features` at 1.0 and varies the other two parameters; the other values are Tier 2. PCA: either a number of components or a share of variance (6 settings). Z-score: the score is the number of rest days beyond k robust deviations, combined over readings by max or by the mean of the top three. EWMA: the score is the number of (reading, day) alarms. CUSUM: score = number of alarming readings + 1/(1 + days since the last alarm). Autoencoder: learning rate 0.001 and batch size 512 (not in the plan). Unusual-readings count: a reading is unusual when it is beyond the stated percentile of the healthy rows, in the worse direction. Markov: a window with no event scores 0; a PC with no text has no score (NaN, declared missing). All are set in `configs/contests/metric_detectors.yaml` / `log_detectors.yaml`.

### OQ-39: 43 or 45 daily values
The AG5 prompt says the day-by-day detectors read 45 daily values; the frame window holds 43 (end−42 … end, see the AG4 correction of the PLAN wording). The detectors read the 43 values of the window (`detectors.span: 42`).

### OQ-40: out-of-fold scores only for the top 3 settings; healthy training rows
Only the top 3 settings of a detector contest get out-of-fold training scores (decision 8). "Healthy" means label 0 after the purge, unweighted. A fusion run before the detector contests are run at full scale has no score files and stops with an error that names the missing file.

### OQ-41: score-file naming
The plan text names `<detector>/<setting>/fold_<k>`; the A+B loader (AG4) reads `<contest>/<detector id>/<fold>.parquet`. The files follow the loader (decision 4); the detector id is `<candidate>__<8 hex of the setting>` and `index.json` maps it back to the setting.

### OQ-42: log detectors on Macs and the smoke template events
Mac log detectors (event details, performance events, crashes) were built as count sources (Tier 2) but not run. The Drain/Markov/LSTM runs use template events built for `events_tag` (smoke: the PCs of the 1% slice, 56 with text); a full run needs `events_tag: full` and a one-time build over all text PCs (about 25,000), which AG5 did not run.

## AG6 — Ticket side and knowledge graph

### OQ-43: STOP. Having log data is not independent of the label (AG6 decision 2)
`results/eda/log_availability_by_label.csv` (built by `ew/detectors/log/availability.py` on the full R1 frame, 485,056 rows) gives the share of rows with log data by week and label. The limit was 2 points in any week; **22 of the 35 weeks exceed it**, so AG6 stopped before building anything else, as the decision says.
- **Raw message text (sequence detectors: Drain3, Markov, LSTM).** From W31 on, label-1 rows have text far more often than label-0 rows; in W36 to W39 the gap is about 50 to 55 points (cases roughly 57 to 64%, healthy rows 9 to 10%). Cause found in `docs/build_log/AG6_counts/log_availability_pull_diagnosis.csv`: even the pulls not selected by tickets (`option_a`, `backfill_extra`, `oct_extend`) cover case PCs about twice as often as the frame as a whole (case PCs are 17.9% of the in-frame PCs with text in those pulls, against 8.7% of all frame PCs). The pulls were therefore chosen with ticket or incident information in some way the pull names do not show. The three pulls already excluded are worse (26 to 78%). OQ-37 and AG6 decision 1 assumed the other three were neutral; they are not.
- **Event-ID counts (count-based detectors, whole fleet).** Label-1 rows have counts 0.7 to 4.0 points more often than label-0 rows in every week from W13 (cases about 97 to 100%, healthy rows about 95 to 97%). Smaller, but over the limit in most weeks; it probably follows from the telemetry-coverage rule that cases must meet (a case PC reports every day), and has not been separated from a label effect.
- **Consequence.** The `ab_no_log` flag of A+B and the no-log flag of the learning fusion methods would be a label proxy for the text detectors (a PC with no text is almost surely healthy). Any sequence-detector score is only defined for PCs that have text, so the fusion "log population" is mostly cases. The AG5 detector and fusion winners must not be trusted or frozen until this is settled, and the log templates must not enter the knowledge graph or its blast-radius test as they are.
- **Options for the user** (none taken): (a) use raw text only for PCs and days where text was pulled without regard to tickets, if the pull logs can show which; (b) restrict every log comparison to PCs that have text and sample healthy rows from the same PCs; (c) drop the sequence detectors and the template nodes and keep the event-ID counts; (d) test the counts gap by matching on telemetry coverage.
- **Not built in AG6** because of this stop: K0, the embedding speed check, the label/fix/issue-type contests, the vector database, retrieval, duplicates, the knowledge graph and the ticket helper. None depends on log availability except the log-template nodes, but the decision says to stop.

### OQ-44: the sequence detectors fail the restricted-population check (AG6 decision 3)
`results/eda/log_text_restricted_checks.csv` (built by `ew/detectors/log/text_days.py` from a scan of the three pulls option_a, backfill_extra and oct_extend: 24,249 PCs, 580,704 PC-days with text on or before the cut-off) gives, inside the restricted population, the mean share of the 43 window days with text by label and week. With no minimum, the label-1 minus label-0 difference exceeds 2 points in 7 weeks (largest 18 points, W33 to W37: cases have more days with text, for example W36 0.468 against 0.307). Requiring the same minimum number of text days for both labels (1, 2, 3, 5, 7, 10, 14, 21 were tried) never brings every week under 2 points (still 3 to 5 weeks over, largest difference 6.5 to 13.5 points). By the decision, the sequence detectors (Markov, LSTM) are **not run**. They are in their own contest, `configs/contests/seq_detectors.yaml` (restricted provider `ew/detectors/log/restricted.py`), marked "restricted population, not served", ready to run if the user lifts the stop.

### OQ-45: event-ID counts still differ by label after matching on telemetry coverage (AG6 decision 4)
`results/eda/log_counts_matched.csv`: rows are matched on coverage (days with readings in the window; case-weighted over coverage groups that have both labels; every case row found a comparable group). The unmatched gap of 0.7 to 4.0 points falls to 0.1 to 2.8 points. **9 of 35 weeks stay over the 2-point limit** (W18, W19, W21, W27, W28, W29, W35, W36, W38; largest 2.8 points in W29 and W36). By the decision this is a stop: the counts are not confirmed as normal inputs. Nothing was changed in the AG5 count detectors or in the A+B/fusion configuration, and no served run happens in AG6; the user decides whether the counts stay (the remaining difference is small and in the direction cases are likely to have: a case PC reports every day), are used only in matched form, or are dropped, which would leave the metric detectors as the only served detectors. The check matched on coverage only; other differences between case and healthy PCs (model, age, group) were not tested.

### OQ-46: what the pull logs show (AG6 decision 5)
The raw tree keeps only `.done` markers per pull and table (`data/raw/orion/_pulls/<pull>/`), no PC list. Three pull records exist: `_archive/outputs/s0_pull_plan.json` and `s0_pull_plan_with_message.json` (S0 pull, 27 Jul to 9 Oct 2026: 12,781 monitored devices; 23,499 ServiceNow ticket hosts; 16,211 devices to pull in the later plan, 12,781 in the earlier one; the plan has a query `resolve_ticket_devices`), `data/raw/orion/_pulls/option_a_topup/resolved_ticket_devices.csv` (devices first seen in W38 to W41 tickets) and `fresh_controls/fresh_hosts.csv`, `sep_controls/control_hosts.json` (never-ticketed controls). So the S0 pull (`option_a`) was built from monitored devices **plus devices resolved from tickets**, not from monitored devices alone as `store.py` says; this fits the 16,211 devices of the plan window (close to the 16,078 of the PLAN) and the finding in OQ-43. The files do not say which of the 16,211 devices came from tickets, so the PCs pulled without regard to tickets cannot be separated. Reported only; the plan was not changed because of it (apart from the corrections already made in decision 1).

### OQ-47: values and choices AG6 had to make (ticket side)
Fix classifier: the top-3 floor is "at least the top-3 accuracy of always the most common fix" (the plan names a floor, not its value); the TF-IDF of the text models is fixed to the earlier winner of the label contest (n-gram (1,1), min_df 3, sublinear), the hybrid candidate uses k 10 and similarity weights; classes under 15 training tickets are merged into `Other fix`. Nearest-ticket candidates use the linked device-health tickets as their pool (their embeddings are the saved ones plus the missing ones, embedded on demand); the hybrid candidate uses the training tickets that have a case row (its 135 inputs). The 1% PC slice of the smoke scale holds no case ticket with a known fix in a fold, so the smoke scale of the fix and knowledge-graph contests reads the dev frame with at most 20 validation tickets (`smoke_max_valid_tickets`, `kg.smoke.max_valid_tickets`). K0 (docs/build_log/K0.md): per fold only 33 to 43 validation case tickets have a known fix (about 21 to 31% of the validation case tickets), against about 1,760 to 1,870 in training: every fix-suggestion result rests on a few dozen tickets, so differences between methods will rarely reach McNemar p < 0.05.

### OQ-48: the vector-database index study cannot tell settings apart in embedded mode
qdrant-client's embedded (local) mode stores `hnsw_config` and `quantization_config` but answers every query by exact search (no HNSW code runs; no index library such as hnswlib or faiss is installed and there is no network). So Recall@10 is 1.0 for every one of the 55 settings, and p95 query time and build time differ by noise only; the disk size is not measured (a persisted collection per setting and fold would be tens of GB). `winner.json` of the contest carries this warning. A real index study needs a Qdrant server; the contest code is unchanged for that (swap the client).

### OQ-49: driver and app data are not fully label-neutral either
`docs/build_log/AG6_counts/kg_factor_availability_by_label.csv`: the share of rows with at least one driver (app) seen in the window is 0 before W31 (the weekly snapshots start then) and 94 to 100% from W31 on; label-1 rows are 0.3 to 3.7 points (drivers) and up to 3.0 points (apps) more often covered than label-0 rows in W31 to W34 and W36 to W37, the same small pattern as the event-ID counts (OQ-45). The knowledge graph keeps the driver and app nodes (the relations are defined by what was seen on the PC), but the blast-radius test is run only on PCs that have both driver and app data in the window (`blast_counts_<fold>.json` has the numbers left out), so the missing data cannot act as a factor. Cases before W31 have no driver or app edges.

### OQ-50: the knowledge graph without log templates
LOGGED and the log-template nodes are not built (decision 2), so the graph has 10 of the 11 relations of plan 9.2 and the blast-radius factor set `+ log templates` of plan 9.8 is absent. The "all" set has model, OS, drivers, apps and symptoms.

## AG7 — Commands, smoke chain, serving

### OQ-51: hnswlib is not installed
AG6 decision 3 asks for the HNSW study in process with hnswlib, pinned in requirements.txt. The package is not in the environment and nothing can be installed (rule 4), so `hnswlib==0.8.0` is pinned but the study rows are written as skipped ("package 'hnswlib' is not installed"). The candidate code (`ew/explain/hnsw_index.py`) is written against the hnswlib API and its unit test is skipped until the package exists. Install it, then `make run` fills the gap.

### OQ-52: the matched text check passes by construction (AG7, AG6 decision 1)
`results/eda/log_text_matched.csv`: inside the restricted population, in every week and for every exact number of text days, the same number of case and healthy rows is kept (the smaller count), so the label gap of the mean share of window days with text is 0.0 in every week by construction; at least 98.7% of the case rows were kept in every week (`share_of_cases_kept`). The check therefore only shows that matching is possible, not that text availability stopped carrying information: the matched healthy rows are still rows of PCs that were pulled for some reason, and nothing here tests which PCs they are. By the decision the sequence detectors may now run on these rows, labelled "restricted, matched, not served"; they are never served. Not run in AG7 (full scale is the user's run).

### OQ-53: the 1% slice is too small for meaningful metrics (AG7)
The 1% smoke slice holds 4,341 frame rows and 101 cases; the validation weeks have 85 (W36), 73 (W37), 58 (W38) and 59 (W39) rows with 0, 0, 1 and 1 cases. Every smoke ROC-AUC (and every smoke winner) therefore rests on at most one case; a smoke number is a check that the code runs, never a result. G4 only asks that all stages finish and write their files. The smoke chain scores W39 (W38 and W39 for the predictor, so calibration has an earlier week).

### OQ-54: `make plan` was not run (AG7)
The prompt says the user runs `make plan` and `make run`. The code is written and tested on a toy contest (probe, fitted line, estimate, trim order, `results/_trim.json`), but there is no measurement of the real time yet, so the plan's own time table (dev-scale cost, text-classifier grid, embedding speed beyond the 156 tickets per second of AG6) is still unmeasured. The trim order only moves settings to Tier 2; nothing is dropped.

### OQ-55: variant frames and the smoke chain (AG7)
A frame variant (gap, window, Mac group) is a full build of about 3 to 4 minutes even on the smoke PCs, because the coverage table of the telemetry is computed for the whole fleet (data/cases/sat_coverage_*.parquet, 140 to 170 MB each). The smoke chain therefore builds one new variant per study (the first setting; its reference is the cached R1 frame). A cold chain adds about 5 to 6 minutes; every later smoke run finds the frames and the coverage tables on disk. (Found and fixed on the way: variant frames were saved under one name and looked up under another, so they were rebuilt on every run.)

### OQ-56: LSTM and Markov on the smoke slice (AG7)
The restricted, matched population has too few PCs with text on the smoke slice to fit the LSTM in every training group; those fits are skipped and the rows of the group have no score (`skipped_fits` in the score index). The Markov chain runs. Nothing is claimed from them.

### OQ-57: an accidental timing probe ran on the real data during AG7 (rule 6)
`tests/unit/test_cli.py` still had the AG1 test that ran `python -m ew smoke`, `plan`, ... and expected "not built yet". Once those commands became real, the full-suite run I started started `ew plan` (the full-data timing probe) and `ew smoke` as subprocesses; the test then waited on them. I found it when the suite stalled, and stopped the three processes (the plan had run about 35 minutes of real probe jobs). What it left in the real `results/`, all stored as ordinary rows (nothing deleted): stage-0 jobs at dev and full scale for gap (2), window (2), metric_detectors (6, full), log_detectors (5, full), seq_detectors (2, full), fusion (16, all failed: there were no detector score files at dev or full scale), predictor (15 at dev, 2 at full), and `results/_runs/*_plan_probe_*.json`. `results/_plan.json` was not written (the probe did not finish). Consequences: (a) `make audit` reports the dev and full scales of these contests as incomplete, which is true (`make run` fills the gaps; the probe rows have the keys of the real jobs and are reused); (b) the 16 failed fusion rows will stay in the list of stale failures; (c) `make plan` can reuse the stored probe jobs. Fix: the CLI test now checks `--help` only for the AG7 commands and never runs them; nothing else in the test suite starts a runner command.

## AG8 — Freeze, locked test, report, documents

### OQ-58: the list of the 15 figures and 12 tables is not in docs/reference/THESIS_BUILD_GAPS.md
The prompt says the thesis plan lists them as deferred in `docs/reference/THESIS_BUILD_GAPS.md`. That file does not exist (OQ-5), and the archived copy has no such list either. The list is in `_archive/old_root/THESIS_GAPS.md` (items T42 for the 15 figures and T43 for the 12 tables; the counts are repeated in `_archive/old_root/THESIS_STATUS.md`). AG8 uses that list as the manifest of `configs/report.yaml`. Items whose numbers do not exist in results/ (for example a table about the live-check weeks before they are scored, or a figure from a method that was not built) are written as "not built: <reason>", never filled by hand. `docs/reference/` was not touched.

### OQ-59: one scratch capture has a versioned name (AG8)
`docs/build_log/AG8_counts/console/v5_defs.txt` is a console listing I saved while reading the code; its name breaks the layout rule (no v4, v5 or v6 in file names). Rule 3 forbids deleting or moving it (the prompt names no move), so `tests/unit/test_layout.py` lists exactly this one path as allowed. Move it into `_archive/` (with a line in `_archive/MOVES.csv`) and drop the exception when you want the tree clean.

### OQ-60: the privacy scan has no system dictionary
The old scan (`_archive/scripts/privacy_scan.py`) dropped plain words from its list of device names and serial numbers with `/usr/share/dict/words`. That file is outside the project root (rule 1), so the port does not read it. Instead a value made of letters only (for example a device name such as `orionpc`) is not counted as an identifier (`alphabetic_needs_digit: true` in `configs/privacy.yaml`), and the ordinary words that still have a digit or a dot are listed in `ignore_words`. Consequence: a device name or serial number written with letters only would not be found. Setting `alphabetic_needs_digit: false` finds it but also flags every ordinary word of five letters or more that the stores hold as a host or serial value, which gives many false findings. If you want the dictionary filter back, put a word list inside the project (for example `configs/words.txt`) and tell me; the scan is one function (`ew.evaluation.privacy_scan._identifier`).

### OQ-61: two uses of the banned word that are not words of the project
Rule 8 bans the word that names a comparison point. It still occurs in `app/dashboard/common.py` (a CSS keyword, `align-items`) and in `src/ew/cases/addons.py` (the value `'…'` of a column `kind` in a table of the store: a label written by the data source, used in an SQL filter, not a word of the project). Neither can be renamed without breaking a stylesheet or a query on data I may not change (rule 7). `tests/unit/test_code_rules.py` allows exactly those two files and fails if either use changes or a third file uses the word. The older record in `docs/reference/` and the build logs of earlier prompts also contain it; they were left alone.

### OQ-62: unused imports in older modules
`tests/unit/test_code_rules.py` fails if a module written or changed in AG7 or AG8 imports a name it never uses (the check found and fixed four in `ew/orchestrate/` and `ew/report/`). The modules of AG2 to AG6 hold 63 unused imports in 44 files; they are listed with file, line and name in `docs/build_log/AG8_counts/unused_imports_older_modules.csv` (a test keeps the list true) and were not touched: a name that looks unused may be re-exported to another module or imported for its side effect, so each removal needs a check, and every module of `ew/core/` and `ew/contest/` that changes also changes every code hash. Say if you want them removed.

### OQ-63: files made outside the project root, and three slips (rule 1, rule 5, rule 3)
(a) The tests need a temporary root; pytest makes it in the system temporary folder, outside the project, and removes old ones itself. No test writes outside it. (b) Two console captures were written to the system temporary folder by mistake (`/tmp/ag8_probe_checks.txt` and `/tmp/_ls_console.txt`: file names of the project, one per line, nothing else). They were not deleted (rule 3). All later captures went to `docs/build_log/AG8_counts/console/`. (c) One console capture (`ls_docs_now.txt`) was first written with the owner column of `ls -l`, which holds the login name of this machine (rule 5). It was overwritten at once with a text that has no such column; no other copy was made. (d) One read-only `git diff --stat` was run once by mistake (rule 3 says no git commands); it changed nothing.

### OQ-64: privacy scan of reports/ and docs/ finds identifiers and the login name in older files (AG8)
`python -m ew privacy-scan` (counts only) found 20 file/kind pairs. (a) `reports/eda/` (6 pairs, from AG2/AG3): hostnames in `device_health_rate_per_week.csv`, `event_table_rows_per_day.csv`, `tickets_per_week_by_issue_type.csv`; serial numbers in `hardware_models_top.csv`, `reading_coverage_by_day.csv`; personal values in `reading_coverage_by_day.csv`. (b) `docs/build_log/`: the login name and absolute paths in `AG1_env.md`, `AG1_moves.csv`, `AG8_counts/console/import_check2.txt`, `AG8_counts/console/make_smoke_final.txt`; hostnames in `AG8_counts/console/row_samples.txt` and `L0_counts/l0_store_by_group.csv`. Nothing was deleted or edited (rule 3). Decision for the user: move these files into `_archive/` (logged in MOVES.csv) before anything in reports/ or docs/ is shared, or approve the specific files. The documents AG8 generated (RESULTS, STUDIES, DATA_CATALOG, report outputs on smoke results) are clean.

### OQ-65: the privacy scan rule for plain words changed (AG8 resume)
A value with no digit (letters, underscore, hyphen) is a plain word, not an identifier (before: letters only). The report text contains the figure id `lead_time`, which equals a stored value of the hostname column. Effect: a hostname with no digit at all is no longer found. Digits are in every real device name and serial of the stores checked, but this is weaker than the old dictionary rule (OQ-60); say if you want a stricter rule.

### OQ-66: parameter inventory (PARAM_INVENTORY): what is weaker than it looks
(a) `fixed_values.csv` column `why` is a lookup for 379 of its 1,260 rows (the cited line of PLAN, DECISIONS or OPEN_QUESTIONS holds the value and a word of the name); it is not a verified reason, and `why_basis` says so. 103 rows were read by hand; 696 have no recorded reason. (b) `resolved_defaults` is "not buildable" for 606 of 1,542 settings: rules written in code with no library object, the LSTM (vocabulary known only at fit), the HNSW index (hnswlib not installed) and similar; each row says why. (c) The A+B contest has 12 placeholder settings in its YAML; the settings that run are made in code (see mismatches.md). (d) The privacy scan finds three coincidences in the new files, all plain numbers (a 6-digit and a 5-digit setting value equal to a value of a store column: `detectors.lstm.windows`, `retrieval.tfidf.max_features`, a LightGBM default); no name, address or serial. Nothing was changed to hide them.

## EXTENDED_GRIDS
### OQ-67: River (streaming Half-Space Trees) is not used
River 0.26.1 needs numpy 2.2.5 or newer; the lock holds numpy 2.1.3 and every result so far was produced with it. River was installed, found to break `pip check`, and removed. Half-Space Trees are implemented in this project in batch form (`half_space_trees.py`). Say if you want the numpy lock raised (then every result would need a reproduction check) and River used instead.
### OQ-68: no second sentence-embedding model
The only sentence model on the machine is all-MiniLM-L6-v2 (offline). A second small model (for example all-MiniLM-L12-v2) can be downloaded, but the 669,597 saved embeddings, the embedding store and the HNSW study are keyed to one model, so a second model needs its own store and about 700,000 tickets embedded on the CPU. Not added; the code path (`embeddings.model`) is single-model.
### OQ-69: `make plan` and the reproduction of 0.78317 were not run on the extended grids
No training on the real frame was allowed. The reference random forest, its parameters and the code path of its fit are unchanged, but the code hash of every candidate changed (the contest YAML is hashed), so gate G3 has to be run again by the user. The Tier 1 count grew (see PLAN section 10), so `make plan` must be run before `make run`; the trim order of project.yaml will apply if the estimate is over the budget.
### OQ-70: packages installed with pip
CatBoost, imbalanced-learn and PyOD were installed with pip because the task said so; earlier prompts said no network. The versions are pinned in `requirements.txt` and `requirements.lock.txt`. Hnswlib (OQ-51) and River (OQ-67) are not installed.
### OQ-71: values that exist in the grid but cannot be fitted on the 1% slice or on synthetic data
Frame variants for gap 2 to 28 and windows 14 to 365 days, the add-on pool of 500 columns, the Deep SVDD and LSTM settings at full width, and the sequence detectors with a new Drain similarity or depth are accepted by the code and by the library (checked on synthetic tables, `docs/parameters/fit_check.csv`) but their frames and template files can only be built from the real data. The first run of each may fail on data (memory, no window with enough days) and will be stored as failed or skipped with the reason.

### OQ-72: privacy scan on the EXTENDED_GRIDS files
The scan finds plain numbers only in docs/PARAMETERS.md, docs/PLAN.md and docs/parameters/*.csv (grid values such as 100000 or 200000 that equal a value of a store column, as in OQ-66); no name, address or serial. Nothing was changed to hide them.

## PREPLAN
### OQ-73: tie margins the plan does not state
The plan states the 0.006 tie margin for ROC-AUC contests (4.2, 5.5) and 0.01 for calibration (7.1). Ten contests use 0.006 on another metric or on ROC-AUC without a plan line: lists (precision), extras, label_classifier (ROC-AUC on unseen templates), fix_classifier (macro-F1), issue_type (macro-F1), vectordb (Recall@10), retrieval (MRR), duplicates (pair F1), kg (top-1), variants. `rules_check.csv` marks them `not stated`. Not changed. Say if a different margin should apply (macro-F1 and top-1 accuracy have a different noise level from ROC-AUC).
### OQ-74: calibration with the switching rule at 0.008
The calibration metric is the negative Brier score (values near 0.02), the reference setting is `none`, and the switching rule now needs +0.008 over it. The plan's evidence (Brier 0.0192 for logit against 0.0211 raw) is a gain of 0.0019, so no method can pass and `none` would always win, while PLAN 7.1 says "in use: logit". Either the switching rule should not apply to calibration (PLAN 7.1 states only the 0.01 margin) or the reference should be logit. Applied as the step said (0.008); the question is open.
### OQ-75: A+B at the dev scale, and the finalist cap
`run_order` marks A+B `dev: true` (PLAN 12), but the recipe (`ew/orchestrate/steps.py`, `a_plus_b`) runs at the full scale only: part 1 needs B's winner, and winner files exist only at full scale. `make plan` will probe A+B at both scales and cannot time it (no detector-score files exist yet), so A+B is not in the estimate. Part 2 takes the first `max_per_family x 12` = 48 finalists of the predictor ranking: the 12 is the first plan's number of families; with 26 families the cap cuts finalists. Not changed.
### OQ-76: the NAB weights label
`nab_constants.json` says "verified (otsad GetDetectorScore table)" on the user's instruction; no network was available to check it here. The normalisation stays "recalled, unverified".
### OQ-77: the code hash does not cover the algorithm modules a candidate imports
`ew.core.hashing.code_hash` hashes the candidate's own file, `ew/core/*.py`, `ew/contest/*.py` and the contest YAML. The fusion combiners (`ew/fusion/*.py`), the metric and log detectors (`ew/detectors/metric|log/*.py`) and the extra model families (`ew/predictor/more/*.py`) are imported modules, so editing one does not make its stored rows stale: `calibrated_average` kept an old row after its `resolved_params` changed (fixed here by editing `ew/fusion/contest.py`). Proposed fix: hash the imported algorithm modules too; it changes every code hash, so it is not done before the full run.

### OQ-78: the two rank fusion methods rank inside the scored rows
`rank_average` and `weighted_rank_average` replace each score by its percentile rank inside the rows being scored (`src/ew/fusion/base.py:61-68`), as PLAN 5.4 defines them, not by the percentile in the training out-of-fold distribution that the other nine methods use (`base.py:38-51`). They are scale free and use no label, but a validation row's value depends on the other rows of the week, and on a single new day the ranks would come from that day's rows. ROUNDS step 0b found it (`docs/build_log/FUSION_SCALING.md`, `tests/unit/test_fusion_scaling.py`) and did not change it, because training percentiles would make `rank_average` equal to `average`. Option for the user: keep (the plan's definition) or fit the ranks on the training distribution and drop `rank_average` as a duplicate.

### OQ-79: "the runner and the selector may be edited" against "the hashes must not change"
Both are in the ROUNDS task. They cannot both hold because `ew/contest/*.py` and `ew/core/*.py` are inside every code hash. The build chose the second (DECISIONS, ROUNDS decision 1) and put the round code in new modules. If the user prefers edits inside `ew/contest`, every stored row of every contest becomes stale (none of them is a result yet).
### OQ-80: R3 for Macs, calibration, lists and variants
The task says the contests that read saved predictions run all their settings in R3 and R4. They read the predictor's winner and rows at full scale, which exist only after R4; at dev scale there is no source. They are therefore run in R4 (same jobs, same inputs) and `make round3` prints that. A+B is the one with a dev scale (it reads the predictor's dev winner), so it runs in R3 as well.
### OQ-81: seq_detectors and extras in the rounds
In a plain run they are `tier_min: 2`. The rounds ignore Tier labels (one pool), so they are in R1 to R4 like every other contest, in the last places of the order. The matched sequence detectors are "restricted, matched, not served"; if the user wants them left out of the rounds, say so (`--only` already lets a round skip contests).
### OQ-82: fusion in R1 and R2
Fusion needs detector score files for the fold and weeks it is screened on. The detector contests export their top 3 in R1 and R2 into `data/features/detector_scores/_R1/` and `_R2/` (K weeks of training, one or two folds), and fusion reads them there; in R3 the detectors export to the usual place for all four folds. A fusion setting whose detector inputs were not exported (a detector outside the screening top 3) fails with the engine's usual error and is dropped with that reason.

## STEP 3B: building the missing parts

### OQ-83: "26 classifiers" of the plan against the earlier files (fix classifier)
PLAN 8.2 says the earlier study had "15 similarity measures, 26 classifiers, stacking, prior blends". The 15 archived result files hold 15 similarity measures, 24 telemetry classifier configurations and 11 text classifier configurations, one stacking and prior blends 0.2, 0.4, 0.6; no count of 26 appears. All 35 classifier configurations are built. Which 26 did the plan mean? (`docs/build_log/STEP3B_item1_notes.md`, open question 1.)

### OQ-84: the earlier feature-set rows are not built (fix classifier)
Each archived file also holds 363 "feature set" rows (11 feature sets x 33 settings: the telemetry plus extra Orion tables). They are not part of the 1,933 and need the extra tables (performance categories, event log, disk and SMART, battery, driver errors, application performance, top processes, Wi-Fi) as inputs for the case tickets; the contest's inputs are the 135 of the frame, and the store has no disk-health or battery table (AG5-3). Not built; say if they are wanted.

### OQ-85: size of the fix classifier, and what `ew docs` shows
2,010 settings now: about 2,010 jobs in R1 (one fold) and 8,040 at four folds. The heaviest are the gradient-boosting classifier on 135 inputs and 11 classes, the NCA and random-forest-proximity similarities and the stacking (5 inner folds); the round time table counts this contest in jobs only ("not timed"). The fits of one measure are cached inside the process (the four prior blends and the k and weighting variants fit it once). The device-scope board is in `winner.json` (`device_scope`) but not in `docs/STUDIES.md` (the `fix` reader in `src/ew/report/docs_readers.py` was left unchanged). The earlier scores (`FIX_GRID_UNION.csv`) come from other folds and 2,228 to 6,676 incidents with another telemetry window: orientation only.

### OQ-86: time and noise of the triage contest
`ticket_triage` is R4 only (it needs the full-scale winners of the label and predictor contests). Its cost is 16 settings x 4 folds of cheap fusion plus the first use of each fold's table (6 text-model fits and 6 telemetry-model fits per fold, the telemetry fits on the full frame: the dominant cost, not measured); the round time table lists it with 0 jobs, "not timed". The smoke chain time for this contest is measured only by the smoke run recorded in `results/_smoke.json`. Each week has a few hundred tickets, so a gain of 0.008 may be within noise; the earlier numbers (text only 0.967, best fusion 0.9671) are from random device-grouped folds. The hardware/software label comes from `labels.yaml HW_RES / SW_RES`; tickets with any other fix are left out, as in the older study.

### OQ-87: the lookup uses ticket-selected pulls for four event IDs
1010, 7026, 20003 and 504 have no message in the three pulls not selected by tickets; their source, level and template come from the pulls selected by tickets (`basis` says so). The file holds no PC and no label, but the rule of the sequence detectors was "never use a ticket-selected pull". Veto: move `data/_build/event_id_lookup.csv` to `_archive/`, set `l0.event_lookup.fallback_pulls: []` and run `python -m ew event-lookup`; those four IDs then have no meaning and their groups lose members.

### OQ-88: two event IDs cannot be named, two are only partly named
86 and 18 have no message text in any raw file (level Error, from the aggregate pull). 19 and 17 are named from their WHEA-Logger text, but the raw files hold only 0.7% and 50% of what the store columns `evid_19` and `evid_17` count (another provider writes most of them; the pulls evidently leave out some levels or providers), so they are in no group and `readable()` marks them unconfirmed. The meaning of 10111 and 20003 names the most common component (one device, one service) because the most common template does. What are 86 and 18, and what writes the rest of 19 and 17? Only the full event table or the provider list of the pull query can say.

### OQ-89: label neutrality of d3_events as a second source
The leak check of AG6 decision 2 (`ew.detectors.log.availability`) compares the share of rows with event-ID counts by label and week. With `events_source` the rows scored are unchanged, but the second source's own pattern (a PC with event-ID rows and no d3_events rows gets 0 for the 14 `ev_` columns) was not compared by label: it needs the full frame, which this step did not read. Run the availability table for d3_events before the `events_source` settings are trusted in a decision. Also open: the lookup groups are sums of event-ID counts, so they carry the same label-neutrality caveat as the counts (OQ-45).

### OQ-90: the code hash does not cover the detector modules
As OQ-77: a change in `count_pca.py` and the other count modules does not change the code hash of a log setting (it covers `candidates.py`, `ew/core`, `ew/contest` and the YAML). The STEP 3B settings are protected by the YAML and by the lookup in the frame hash; an edit of a count module alone would not make a stored row stale. Also open: a frozen log detector with `groups: true` reads `data/_build/event_id_lookup.csv` when it scores (`ew.serving.frozen.FrozenDetector` builds its row views from the data root); `models/` holds no copy of the lookup, so a lookup changed after the freeze would change the group columns of a frozen detector. If a setting with groups wins, the freeze should copy the lookup into `models/` (not done: no such winner exists yet).

### OQ-91: tests that fail without a defect of this step
(1) `tests/unit/test_layout.py::test_no_versioned_names_in_new_tree` fails on the files `docs/mentor/v6_*` and `V6_SUMMARY.md` (written on 27 Oct before this step began; not created or touched here). Say whether they should be renamed or the rule relaxed.
(2) `tests/gates/test_g2_cases.py::test_g2_the_new_frame_equals_the_one_the_old_code_built` needs `_archive/runs/2026-10-25_11g/cache/rows_R1.parquet` (`configs/frame.yaml old_frame`), and the folder `cache` is gone: `_archive/runs/2026-10-25_11g`, `_archive/AG3_prefinal` and `_archive/artifacts` all have a modification time of 27 Oct 00:40, about 10 GB of free disk appeared in the same hour, and no move is logged in `_archive/MOVES.csv`. This step did not remove it (nothing here deletes; its own moves are logged). If the old frame is put back the test passes again; if it was removed on purpose, the gate needs another source for the old frame.

## STEP 3C: readiness check

### Answers to earlier questions
- **OQ-83 (26 classifiers): closed.** A stale number in the old docstring (`root_cause.py:5`); the files hold 24 telemetry classifiers (DECISIONS 3C-5).
- **OQ-84 (363 feature-set rows): closed, built** as the board `*_device_extra` of `fix_classifier` (DECISIONS 3C-5).
- **OQ-87 (meaning text from ticket-selected pulls): accepted** (DECISIONS 3C-6).
- **OQ-89 (d3_events label neutrality): answered, it fails** (10 weeks over 2 points after matching); the `events_source` settings are report only (DECISIONS 3C-3).
- **OQ-91 (two failing tests): both fixed** (DECISIONS 3C-1, 3C-2).
- **OQ-51 (no index library): closed**, hnswlib 0.8.0 is installed (DECISIONS 3C-11).
- **OQ-30 / AG5-3 ("no disk-health or battery data"): corrected.** The data are in `data/raw/orion` from 25 Jul 2026 (DECISIONS 3C-4).

### OQ-92: disk health (SMART) and battery add-on groups are report only
(1) `health_smart` fails the label-neutrality check by 0.1 point in W31 only (2.1 points after matching on coverage; every week from W34 is under 1.3); training it from W34 on would pass every week but changes the rows the group is judged on. Serve it that way? (2) The battery reading is present for the laptops (29% of PCs), and laptops are ticketed more often (gap 10 to 23 points in every week); the missing reading is a hardware-type signal. Keep the group with the chassis added to the rule, or leave it report only? The rule as written says report only. (3) The earlier study used 38 and 20 inputs (nine summaries per metric); the add-on tables of this project use three summaries (mean, max, last) and the day count: 13 and 7 inputs. (4) `not_served` is a mark in `winner.json`; nothing stops a person reading the `with_group` rows.

### OQ-93: the locked rows are built differently from the validation rows
Eight differences, by design (PLAN 7.7, `docs/build_log/LOCKED_BUILD_CHECK.md` D1 to D8): every clean PC gets a row; a clean PC's day is drawn over the set's days; one row per PC and set; no 28 Sep ticket cutoff and telemetry to 21 Oct; W43 has 3 reference days; a lower sampling rate with higher weights. Check 10b says any difference is a FAIL; they are written down, not removed. Accept them, or change the build of the locked rows? Also: PLAN 7.7 says the label and fix classifiers are scored once on W40 to W41, and no locked scoring code exists for them.

### OQ-94: the disk
See READINESS check 11: the rounds need more disk than is free above the floor; nothing was deleted or moved.

### OQ-95: the full template build of the sequence detectors
With `events_tag: full` (DECISIONS 3C-8) the Drain template events of every PC with text are built from an estimated 150 to 200 million raw message rows (the unselected pulls, up to the cut-off), once per (similarity, depth) pair of the grid (20 pairs). `ew.detectors.log.events.read_raw_text` loads the raw rows into one pandas frame before deduplicating: at that size it will not fit in 36 GB of memory, and the old code took 30 minutes for one pair. Not run (no real run); the matched sequence detectors are "restricted, not served", so rounds may leave `seq_detectors` out (`--only`), or the reader needs a chunked version first.

### OQ-96: the knowledge graph build does not filter its training tickets by resolved time (28 Oct 2026, note only, no code changed)
`ew.explain.kg.provider` takes the training tickets of a fold from the case rows of the frame (the rows of the training weeks, label 1) and reads their text and fix from the ticket files W05-W39 (`T.week_labels(5, 39)`); it never looks at `resolved_at`. A ticket opened before a reference day but resolved after it is therefore in the graph with its fix, which the model would not have known on that day. When the knowledge graph is rebuilt for the 8 issues (DECISIONS.md, 28 Oct section, 28D) it must use only tickets **resolved before the alert day** (the Saturday S of the row it explains), and the train/validation purge of the new frame must be checked against that rule. Until then no knowledge-graph result of the old build is evidence for Issue B.
