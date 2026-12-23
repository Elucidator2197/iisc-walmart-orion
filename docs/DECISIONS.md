# Decisions

Every numbered decision from docs/PLAN.md section 13, with the answer used in this project.
AG1 wrote this file.  To change any answer, edit it here and update the relevant config or
code; the build prompts follow the values in this file and in configs/.

---

## Decision 1 — Move the old folders and use the new layout

**Answer used:** Yes.  All old folders have been moved to `_archive/` with `os.rename` (same
volume; instant; no extra disk space).  Every old result stays readable in `_archive/`.
The new layout matches the folder section of docs/PLAN.md section 11.

---

## Decision 2 — Work without git

**Answer used:** Yes.  Every result row carries a code hash and a data hash.  `make snapshot`
keeps dated copies of `src/`, `configs/` and `tests/` in `_snapshots/`.  The old `.git` folder
(2.2 GB) is listed for archiving to `_archive/old_git/` (see docs/OPEN_QUESTIONS.md OQ-4 for
status — the OS refused the sandboxed rename; the user did not permit the unsandboxed move).

---

## Decision 3 — Tier 1 time budget

**Answer used:** 8 hours for stage 1 (dev scale, every Tier 1 setting) and 6 hours for stage 2
(finalists at full scale), 14 hours in total.  `make plan` prints its own estimate first.  If
the estimate is higher, the trimming order in `configs/project.yaml → trim_order` applies.

---

## Decision 4 — NAB scorer (recommended answer used; the user may change it)

**Answer used:** Anomaly window = the 14 days before a linked device-health ticket.  Scorer
written from the published method (no download of the public NAB files).  The scorer lives in
`ew/evaluation/nab.py` (built in AG4).  Add the public files only if you want the scorer
validated against published numbers.

---

## Decision 5 — Second embedding model (recommended answer used; the user may change it)

**Answer used:** Skip `all-mpnet-base-v2`.  Report only `all-MiniLM-L6-v2` and TF-IDF.  The
second model needs a download and the project has no network access.

---

## Decision 6 — Macs in Tier 1 (recommended answer used; the user may change it)

**Answer used:** Yes.  Random forest, extra trees and XGBoost run on the Mac group (39,996 PCs)
at the settings the Windows contest chose.  Tier 1.  Results are reported beside the Windows
result.

---

## Decision 7 — Locked test and live check (recommended answer used; the user may change it)

**Answer used:** Score A, B and A+B once each on W40–W41 (locked test) and once on W42–W43
(live check) after the winners are frozen.  Nothing is chosen on these weeks.  The thesis says
so.  The v6 model was scored on them once on 23 Oct; that scoring is noted as prior contact.

---

## Decision 8 — Remove the banned word from the mentor documents (recommended answer used; the user may change it)

**Answer used:** Yes.  The word banned by rule 8 of the build rules (the one that names a
comparison point) has been removed from the mentor documents and replaced with "simple rules"
or "reference".  Code and comments use "reference" or "simple rules" throughout.  Two uses
remain that are not words of the project: a CSS keyword of the dashboard and a value in the
data of the store (OQ-61); `tests/unit/test_code_rules.py` lists exactly those two files.

---

## Decision 9 — Which variant is served (recommended answer used; the user may change it)

**Answer used:** B is served by default.  A+B replaces B if it passes the add-on rule (+0.02
mean ROC-AUC and better on 3 of 4 forward folds).  A replaces the current choice only if it
passes the switching rule (+0.008 and better on 3 of 4 folds).  The decision is made on mean
ROC-AUC over the 4 forward folds.  PR-AUC and Recall@50 are reported beside it.  A is
reported in full whatever the outcome.


---

## AG2 decisions (given by the user after AG2)

1. **pytest.** Real pytest 9.1.1 stays, pinned in requirements.txt. The offline shim is not restored.
2. **`make test`.** Runs `PYTHONPATH=src:. .venv/bin/python -m pytest -q tests`. Added in AG3; listed in README.md.
3. **Predictions (OQ-9).** Rule 11 wins: the validation predictions of EVERY job are saved, compressed (parquet, zstd). Item 9 of the AG2 prompt ("keep predictions only for the winner and the top 3") is replaced by this. The disk guard and `make audit` still apply.
4. **Finalists (OQ-10).** The reference setting is added on top of the cap of 4, so a family can have 5 finalists, because every finalist is compared against the reference.
5. **Snapshots.** `_snapshots/2026-10-25_1729_AG2` is SUPERSEDED (taken before the test debris was moved out of results/). `_snapshots/2026-10-25_1731_AG2` is the real AG2 snapshot. Neither is deleted.
6. **No git.** No git commands at all, not even read-only ones. Snapshots are the only versioning.
7. **results/ guard.** Tests must never write into the real `results/`; `tests/unit/test_results_guard.py` fails if `results/` holds any file after a test run.

---

## AG3 decisions (made while building; the user may change them)

1. **Frame inputs.** Frame R1 and gate G3 use the 135 inputs; the four profile codes are stored as separate columns and not used (OQ-18).
2. **Frame hash.** Settings + scale + store build records + five cases source files + the configuration values that decide rows (OQ-22). Stored in `data/cases/frame_hashes.json` for smoke, dev and full.
3. **Scales.** dev = 20 healthy per case before W36, validation weeks untouched, weights 1/new rate; smoke = fixed 1% of PCs by salted hash, weights kept (OQ-21).
4. **Data gate.** `python -m ew run data --gate` writes `data/_build/data_gate.json`; the cases layer refuses to start without a passing one.
5. **G3 runs through the contest engine** (`ew/cases/reproduce.py`), so its four fold rows and zstd predictions are saved in `data/cases/g3_reproduction/`.

---

## AG4 decisions (given by the user after AG3, and the readings of OQ-17 to OQ-25 that touch AG4)

1. **Frame untouched.** Frame R1, the window, the reference day and the 0.7832 reproduction do not change.
2. **Window wording.** The plan said "45 days ending 3 days before the reference day". The window is the days from 45 days before the reference day to 3 days before it, 43 calendar days. 45 is the look-back distance. PLAN.md corrected (copy of the old file in `_archive/AG2_partial/PLAN.md.pre_AG4`). Details in `docs/build_log/AG4.md`.
3. **Profile codes (OQ-18).** Built as a side file keyed by the row key (pc_key + reference day), not in the frame, so no frame hash changes. B's grid gets a setting `profile_codes: yes/no`; the reference stays `no`. The frame file written in AG3 still carries four `profile_*` columns; they are not read by any AG4 candidate except through the side file. (Dropping those four columns from the frame file would change its hash, so they stay.)
4. **OQ-17 (W43 newest readings, v4 link columns).** Confirmed: no code in `src/` reads the v4 link columns (`pc_key_v4`, `linked_host`, `ci_host`, `link_match`) outside `build_tickets.py`, and every reading loader refuses days from W40 on without the freeze marker, so the W43 telemetry file cannot be read. A test keeps this true. No detector reads them (detectors are AG5; their data access goes through the same guarded loader).
5. **OQ-20 (all_saturday labels censored at the 27 Sep cut-off).** The gap study runs on `all_saturday`, whose last weeks are right-censored. Kept as the old code did; the report of the gap study says so.
6. **OQ-21 (smoke weights).** Smoke keeps the weights of the full frame. The smoke scoring tests of AG4 use it as it is.
7. **OQ-22 (frame hash covers the cases code).** Every variant frame (gap, window, learning-curve slices) has its own hash; a result row carries the hash of the frame it was scored on. The profile side file is not part of the hash and its identity is recorded in the row's parameters.
8. **OQ-23 (data gate).** Contest runs on the real frame need the passing data gate; fixture tests write a passing gate into their temporary data folder.

## AG4 build decisions (made while building; the user may change them)

1. **Where the settings of B live.** `configs/contests/predictor.yaml` holds all 393 settings (machine-expanded from the plan grids, 87 Tier 1, one reference). `families.py` holds only how a setting becomes a model. The KNN 50,000-row sample is a setting (`train_sample`).
2. **Profile codes** are the setting `profile_codes: false` in every setting; the add-on contest tests `yes` (decision AG4-3, OQ-26).
3. **Frame studies** run once per frame variant; gap and window apply the switching rule against gap 3 (inside each design) and look-back 45 with 7 days; the outcome is written with `default_changed: false`.
4. **Add-on contest**: every group is judged on the rows where it has data, with and without the group on the SAME rows; Tier 1 groups in OQ-30.
5. **A+B** settings are produced at run time from the predictor contest (winner and finalists); the score-file format is fixed in `a_plus_b.py` (OQ-33).
6. **Calibration and lists** read the saved predictions of the predictor winner and train nothing; the design in use and the simpler-within-0.01 rule are applied as the plan says (OQ-28, OQ-29).
7. **NAB** choices in OQ-27.
8. **Macs** by population override of the unchanged frame builder (OQ-35).

---

## AG5 decisions (given by the user after AG4, and the readings of OQ-26 to OQ-36 that touch AG5; written before building)

1. **NAB constants (OQ-27).** Not changed. `results/nab_constants.json` holds them with `"source": "recalled, unverified"` (written by `ew.evaluation.nab.write_constants_file`; printed in the AG5 build log). The test guard that fails a run when `results/` holds a file now allows exactly this one file. The user checks the values against the NAB repository before a thesis table uses them.
2. **List horizons (OQ-29).** Frame and label unchanged. The 18 list designs stay in the contest; designs whose results cannot be told apart (same cases, same lists, equal metrics on every fold) are reported as TIED and no winner is claimed between them; the contest report says why (`post.decide_lists`).
3. **Add-on groups (OQ-30).** Disk/SMART and battery stay out; two rows added to the "Gaps" table of PLAN.md section 13 ("not built, no data in the store"). No proxy.
4. **A+B score format (OQ-33).** AG5 writes detector scores exactly as `ew/predictor/a_plus_b.py` defines: `data/features/detector_scores/<contest>/<detector id>/<fold>.parquet` with columns pc_key, ref_day, score, role (train = out-of-fold, valid) plus `ranking.json`. The AG5 prompt names the files `<detector>/<setting>/fold_<k>.parquet`; where the two differ the user's decision (the AG4 format, exactly) wins. The detector id is `<candidate>__<setting key>` (a short hash of the setting) and each contest folder has an `index.json` that maps ids to candidate and setting. A test loads a score file written by AG5 code through the A+B loader and checks keys, columns and row counts.
5. **Out-of-fold rule.** The 5 PC groups come from the salted hash (`salted_u(pc_key, "oof-group")`); an out-of-fold training row is scored by a detector fitted on the healthy training rows of the OTHER four groups; a detector never scores a PC with a model fitted on that PC's group. A test proves it before any detector runs.
6. **Deep models stay on one thread** (`torch.set_num_threads(1)`). Time and thread settings are saved in every deep model's resolved parameters and in the run record (`threads` block), so the time table of the plan can use real numbers.
7. **OQ-26** (profile codes): detectors read no profile codes; the frame tables the detectors get have none. **OQ-34** (a fold with no cases has no value and is not counted; `fold_list`): applies to detector contests as to all. **OQ-35** (Macs): the count builder has a Mac source (event details, performance events, crashes); Mac log detectors are Tier 2 and were not run on the real Mac frame. **OQ-28, 32, 36** do not touch AG5. **OQ-31** (values the plan does not state): AG5 adds its own in OPEN_QUESTIONS (autoencoder optimiser, one-class SVM sample, LSTM scoring windows).

### Choices made in AG5

8. **Out-of-fold scheme (not fixed by the plan).** For each forward fold, the PCs of the training weeks are split into 5 groups by the salted hash; group g is scored by a detector fitted on the healthy rows of the other four. Only the top 3 settings of each detector contest (by mean validation-fold ROC-AUC) get out-of-fold scores; the others are scored on validation rows only.
9. **Healthy rows** for fitting a detector: the rows with label 0 of the fold's training weeks after the purge, unweighted.
10. **Contest decisions.** Detector contests: mean ROC-AUC over the 4 forward folds on the R1 label, ties within 0.006 go to the simpler setting; log contest also reports the Critical-event label (1 to 3 days) and the device-health ticket label (3 to 9 days). Fusion: +0.02 over the best single detector and better on 3 of 4 folds.

## AG6 decisions

1. **Raw-text coverage (OQ-37).** The pulls chosen because their PCs had tickets (`new_pcs`, `text_pcs`, `sep_incident_pull`) stay excluded from every text-based input (sequence detectors, log templates in the knowledge graph). Real counts from L0: 28,426 PCs have raw text in all; 25,389 remain after the exclusion; 24,249 of those have text on or before the frame cut-off (2026-09-27). `docs/PLAN.md` now carries these numbers in place of 16,078 (copy of the old file: `_archive/AG2_partial/PLAN.md.pre_AG6`).
2. **Leak check on log availability (outcome).** The check ran on the full R1 frame. Result: 22 of 35 weeks differ by label by more than 2 points; text availability differs by about 50 points in W36 to W39 (details in OQ-43). AG6 stopped and wrote the finding in OPEN_QUESTIONS.md instead of continuing. No default and no earlier result was changed.
3. **Decisions 3 to 5 of the prompt (no full-scale contest; read OQ-38 to OQ-42; fold-bounded graph test)** were not reached. OQ-38 to OQ-42 (AG5 parameter choices, 43 vs 45 values, OOF scope, score-file names, Mac log detectors and smoke events) do not touch the work AG6 stopped at.

## AG6 decisions on OQ-43 (recorded before building)

1. **Correction of AG5 decision 1 and OQ-37.** The pulls `option_a`, `backfill_extra` and `oct_extend` are NOT neutral with respect to tickets. Diagnosis (`docs/build_log/AG6_counts/log_availability_pull_diagnosis.csv`): case PCs are 17.9% of the in-frame PCs with text in those three pulls, against 8.7% of all frame PCs; per pull 16.2% (backfill_extra), 19.8% (option_a), 17.1% (oct_extend). The three ticket-selected pulls are 25.7% (new_pcs), 27.9% (sep_incident_pull) and 78.1% (text_pcs). Text availability by label (`results/eda/log_availability_by_label.csv`): W36 to W39 about 50 to 55 points apart. `docs/PLAN.md` carries these numbers in sections 2.1 and 5.2.
2. **Served pipeline (A and A+B) uses whole-fleet sources only**: the metric detectors and the event-ID count detectors (count PCA, count IF, count LOF, simple rules). `ab_no_log` and every no-log flag built from raw-text availability are removed; a missing score is median-filled like a missing metric score. Log templates stay out of the knowledge graph and the LOGGED relation is not built. A test fails if any served feature or flag is derived from raw-text availability.
3. **Sequence detectors (Drain3, Markov, LSTM)** run only on the restricted population: PCs with raw text from the three pulls `option_a`, `backfill_extra`, `oct_extend`; healthy rows are the frame rows of the same PCs. Before anything runs, `results/eda/log_text_restricted_checks.csv` holds the share of the 43 window days with text by label and week inside that population. If the label difference is over 2 points in any week, both labels must have at least the same minimum number of text days and the check is repeated; if it still fails, stop and report. Results are labelled "restricted population, not served".
4. **Event-ID counts**: rows are matched on telemetry coverage (days with readings in the window); the availability gap is recomputed and saved as `results/eda/log_counts_matched.csv`. Over 2 points in any week: stop and report. Within 2 points: the counts stay normal inputs.
5. **Pull logs**: searched; what they show is reported in OPEN_QUESTIONS.md. The plan is not changed because of it.
6. **AG6 resumes**: K0, embedding speed, label/fix/issue-type contests, vector database, retrieval, duplicates, knowledge graph without log templates, ticket helper. Tested on the smoke slice and synthetic data only; no full-scale contest.

### Outcomes of the checks (AG6, decisions 3 and 4)
- **Decision 3 (restricted text check): failed**, see OQ-44. The sequence detectors are not run; they live in `seq_detectors.yaml` with a restricted provider and the label "restricted population, not served".
- **Decision 4 (counts matched on coverage): 9 of 35 weeks over 2 points**, see OQ-45. This is a stop for the counts: they are not confirmed as normal inputs. The AG5 count detectors and the A+B/fusion configuration are left as they are and are not run; the user decides.
- **Decision 5 (pull logs)**: see OQ-46.
- **What stays true from decision 2**: the served pipeline has no availability flag and no feature built from raw-text availability; this is tested (`tests/unit/test_no_availability_features.py`).
- **Fusion and A+B** report one population (all R1 rows); a missing score is skipped (weight-free methods) or set to the median percentile (learning methods).

## AG6 build choices (ticket side and knowledge graph)

1. **Contests and files.** label_classifier (267 settings, all Tier 1; label = hardware fix against software fix by the resolution class; unseen ticket templates), fix_classifier (30 settings, rows = the case tickets of the validation week with a known fix), issue_type (unchanged from AG4), vectordb (55 settings, 13 Tier 1), retrieval (3 methods), duplicates (324 Tier 1 + 27 Tier 2), kg (55 Tier 1 + 3 Tier 2). Code: `src/ew/classifiers/`, `src/ew/explain/` (embed, vector, retrieval, duplicates, shapley, reasons, helper, k0, `kg/`). Config: `configs/contests/<name>.yaml`, `configs/explain.yaml`.
2. **Fix classifier selection.** Macro-F1 with a top-3 floor; the floor is the top-3 accuracy of always the most common fix (the plan does not give a value; OQ-47).
3. **Knowledge graph.** Built per fold from the R1 case tickets of the training weeks only; 10 of the 11 relations (LOGGED not built, decision 2); symptoms at the 80th percentile for the graph itself; the fix methods set their own percentile. A method beats the reference only with an exact McNemar test, p < 0.05, pooled over the folds.
4. **Blast-radius test.** One unit per PC (its last label-1 row, else its last row); only PCs with both driver and app data in the window are tested (OQ-49); factors on at least 30 PCs; Fisher exact, Benjamini-Hochberg 5%, Mantel-Haenszel within hardware model, replication on the validation week.
5. **Reasons.** B and A+B: permutation Shapley (own estimator, exact additivity to the sampled reference) with the 15 readings and each detector score as players. A: the detectors that fired plus the readings beyond the healthy 80th percentile (symptom rule). The helper never changes a score.
6. **Embeddings.** The 669,597 saved vectors are looked up by ticket number; fresh vectors agree with them (cosine 0.9999 or better, `docs/build_log/embedding_speed.md`); missing tickets are embedded on demand at about 156 tickets a second and cached as shards, never overwritten.
7. **Index study.** Built and run, but embedded Qdrant has no HNSW search, so it cannot separate settings (OQ-48).
8. **Smoke scale of the ticket-side studies** is described in the gate test and OQ-47; no full-scale contest was run (decision 3 of the prompt).

## AG7 decisions (recorded before building)

1. **Start of AG7.** The full test suite was run first: 443 passed. No build started with a failing test.
2. **Sequence detectors (OQ-44, AG6 decision 1).** One more fix is tried: healthy rows are matched to case rows on the exact number of text days in the window (stratified sampling), the label gap per week is rechecked in `results/eda/log_text_matched.csv`. Gap of 2 points or less in every week: the detectors may run as "restricted, matched, not served". Otherwise they stay out and the limitation is in `docs/PLAN.md` section 13. They are never served.
3. **Event-ID counts (OQ-45, AG6 decision 2).** Kept as normal numeric inputs with no missing-flag. The count-detector contest scores only rows that have counts. A sensitivity check compares the contest on all rows (a row without counts takes the lowest score of its detector) and on rows with counts only, from the saved predictions, in `results/eda/log_counts_sensitivity.csv`; if the winner changes or any score moves by more than 0.006 (about the seed noise), AG7 stops and reports (the check runs on the smoke results in AG7 and at full scale in the user's run).
4. **Index study (OQ-48, AG6 decision 3).** The embedded Qdrant recall is not reported. The HNSW study uses hnswlib in process; `hnswlib==0.8.0` is pinned in requirements.txt but is NOT installed (no pip, rule 4), so the study rows are written as "skipped" with that reason (OQ-51). The Qdrant server result is "not measured": no server, and the embedded mode ignores the index settings. Scalar int8 quantization is emulated for hnswlib (vectors rounded to 256 levels per dimension) and said so in the row.
5. **Driver/app gap (OQ-49)** accepted and listed in PLAN section 13 with the 3.7-point figure.
6. **Knowledge-graph report** states, next to every result, that only 33 to 43 validation tickets per fold have a known fix (the n is read from the rows) and does not claim significance the data cannot support.
7. **OQ-46, OQ-47, OQ-50** read first. OQ-47 touches AG7: the smoke scale of the fix and knowledge-graph contests reads the dev frame with at most 20 validation tickets; `make smoke` uses that. OQ-46 and OQ-50 do not touch AG7 work.
8. **Serving and dashboard** are rebuilt on the new layout, not ported line by line: the old files read artifacts that no longer exist (alerts.parquet, devices.parquet, triage.parquet). `feedback.py` stays in the archive (no human-feedback stage).

### AG7 build choices (runner commands, smoke chain, serving)

1. **Order and recipes.** `run_order` in `configs/project.yaml` (gap and window first, `variants` last, `seq_detectors` and `extras` only with TIER=2). Each entry has a `kind`; the recipes are in `ew/orchestrate/steps.py`. Contests with a dev scale run stage 1 at dev, finalists and extra seeds at full (the predictor through `ContestRunner.run_two_stages`; fusion, add-ons and the studies run every setting at both scales); contests without a dev scale run every Tier-N setting at full scale.
2. **Smoke chain.** First setting of every candidate at smoke scale; the studies run their first and their reference setting (two frame variants, one of them the cached R1 smoke frame); the add-on contest runs the pair of one group with validation data (`study.smoke_group`). One fold: **W39**, because the 1% slice has no case in W36 and W37 (no ROC-AUC) and one case in W38 and W39; the predictor runs W38 and W39 so that calibration and lists have an earlier week. Detector score files go to `data/features/detector_scores/_smoke/` (env `EW_SCORES_SCOPE`), the knowledge-graph files of a smoke run to `results/kg/_smoke/`.
3. **Skipped, not failed.** `ew.contest.candidate.Skip` stores a job as `skipped` with `not judged: <reason>` when the data cannot judge it (a fold with no rows, one class in the calibration data, no case for the issue type or the concordance, no sequence for the LSTM, an add-on group with no validation rows). Used only for explicit data checks.
4. **Frame cache bug fixed.** Variant frames (and the Mac frame) were saved as `frame_frame.parquet` but looked up as `frame.parquet`, so every run rebuilt them; the lookup now matches the file. Smoke frames of variants are built directly for the smoke PCs by `ew.cases.provider.registry_of` (the frame builder itself is unchanged: its hash did not change).
5. **Results guard.** `make smoke` and `make run` write into the real `results/`; the test guard now compares the folder with its state at the start of the session instead of requiring it to be empty.
6. **Plan model.** Time inside a candidate is linear in its units (trees x features per split for forests, iterations or epochs for boosting and neural models; `plan.units` in project.yaml), fitted on the first and the most expensive Tier-1 probe; the probe jobs are ordinary jobs (stage 0) so `make run` reuses them. The trim order moves settings to Tier 2 through `results/_trim.json`.
7. **Serving and dashboard** are rebuilt on `results/` and `models/` (see decision 8 above). A frozen model must match its manifest sha256 or it is refused.
9. **No test starts a runner command.** `smoke`, `plan` and `run` are checked with `--help` only (OQ-57). *Replaced in AG8 (decision 3 below): a test may start these commands, and
   `freeze`, `score-locked`, `report`, `docs` and `privacy-scan`, only on a temporary root; on the real folders they refuse.*

---

## AG8 decisions (given by the user after AG7, and the readings of OQ-51 to OQ-57; written before building)

1. **Probe rows (OQ-57).** `results/eda/probe_rows_audit.csv` was written first (50 rows, one per stored row of the accidental probe; written by `python -m ew probe-audit`, which refuses to overwrite). Nothing was deleted or moved; the rows stay in `results/`. Decision 2 was then confirmed in `docs/build_log/AG8.md`: (a) and (d) are true from the data; (b) second half and (c) were not true in the engine (the selector only looked at `status`; a failed row was stored under the job key and blocked its own retry), so they were built and tested before anything else (decision 8).
2. **What counts as a result.** A stored row counts only if its status is ok and its code, config and frame hash are the current ones (`ew/contest/current.py`). A failed, skipped, trimmed or stale row stays in `results/` as a record, is shown only as a count by status, and never enters a mean, an order, a winner, a table or a figure. A later ok run of the same job is stored beside the old row and is the one that counts.
3. **Tests and the real folders (decision 3).** Under pytest `plan`, `smoke`, `run`, `freeze`, `score-locked`, `report`, `docs` and `privacy-scan` refuse to start (exit code 3) unless `results/`, `data/`, `models/`, `reports/` and `docs/` are redirected (`EW_ROOT` moves all five under one temporary root; the older `EW_RESULTS_ROOT` and `EW_DATA_ROOT` still work). The guard sits at the entry of each of these commands (CLI and Python), so no unit test can reach the real folders through either; a child process started by a test is refused too. The smoke and dev scales of `freeze`, `score-locked`, `report` and `docs` are refused on the real folders whoever calls them (a smoke freeze would write the marker that unlocks W40 to W43; a smoke report would put numbers that only show the code runs beside the real ones). The session guard in `tests/conftest.py` fails the whole run if the real `results/`, `models/`, `reports/`, the freeze marker or a generated document of `docs/` differs from the start of the session; a test that uses the `temp_root` fixture also fails on its own if they changed during that test. The temporary roots are made by pytest outside the project folder (OQ-63).
4. **Sequence detectors (OQ-52, decision 4).** The matched sequence detectors (Markov, LSTM) may run at scale. They run in Tier 2, after every Tier-1 contest has finished (`make run TIER=2` runs the contests with `tier_min: 2` after all the others, and `variants` last), and every result is labelled "restricted, matched, not served". They never enter A, A+B, fusion or serving (`detector_contests` of A+B and fusion list the metric and the log contests only). PLAN section 12 and the `make plan` output say so; the sentence in the plan output is built from `run_order` and `population.label` in the YAML.
5. **Index study (OQ-51, decision 5).** Checked when AG8 ran: neither hnswlib nor faiss is installed (`docs/build_log/AG8_counts/console/packages.txt`), so the study stays "not measured" and the vector-database table says so with the skip reason of the rows. The code picks the library at run time (hnswlib first, then faiss-cpu) and each row records which library it used; the report states the library and why. Nothing was installed (rule 4).
6. **Smoke numbers (OQ-53, decision 6).** Smoke rows (1% slice, W39 only) are never in a table of `reports/` or `docs/RESULTS.md`: every report table takes rows of scale full (the dev-to-full table also takes dev, as its name says). Smoke results are used by the tests (G6 and G7 run on them in a temporary root) and the report builder refuses `--scale smoke` on the real folders.
7. **Other open questions read.** OQ-54 (`make plan` not run): still the user's run; the probe rows of the accident are of an older job key (code and config hash changed), so `make plan` probes again and does not reuse them; they stay listed in the audit file. OQ-55 (variant frames) and OQ-56 (LSTM and Markov on the smoke slice): no change; nothing is claimed from smoke numbers.
8. **Engine changes for 2b and 2c** (all tested in `tests/unit/test_row_hashes.py`): the config hash is narrow (`config_hash_ignore` in `project.yaml`; Tier flags left out) and is part of the job key with the code hash and the frame hash; `ResultStore` keeps every failed attempt (`<key>.failed`, `<key>.failed.2`, ...), has `has_ok`, and `compact()` leaves rows of other hashes out of `rows.parquet`; the runner re-runs a job without an ok row, not twice in one run; `run_jobs(folds=...)` lets the probe run one fold without editing the contest settings. Changing any file in `ew/core/` or `ew/contest/` changes every code hash by design (AG2), so the AG8 engine edits make every row stored before AG8 stale: the smoke chain is run again once at the end of AG8.

### AG8 build decisions (made while building; the user may change them)

1. **Freeze (`python -m ew freeze`).** Gate G6 runs first and refuses (exit code 4, nothing fitted) when a winner file is missing, was chosen at another scale or is marked `not_for_freeze`, has no counted row, names a setting without a counted row, states per-fold scores that differ from the counted rows, or belongs to an A+B contest that was adopted without its finalist rerun. Then it fits B (the predictor winner; a forest gets the production number of trees), A+B (only if adopted) and A (the best fusion, fitted whether or not it beat the best single detector: the variants contest decides what is served) on all R1 rows of W05 to W39, each variant with its calibrator fitted on its own saved validation predictions, and writes `models/<variant>/` with sha256 manifests, `models/MANIFEST.sha256`, the freeze record and, last, `data/cases/freeze.marker`. An existing file is never replaced; a failure before the writes leaves one note in `results/freeze/`.
2. **Variants contest.** `configs/contests/variants.yaml`, `ew/contest/variants.py`, `results/variants/winner.json` (key `served`). B is served unless A+B passes the add-on rule (+0.02, better on 3 of 4 folds); A replaces the current choice only through the switching rule (+0.008, 3 of 4 folds); PR-AUC, Recall@50 and Precision@50 are reported beside ROC-AUC and, when they order the variants differently, the file says so (decision 9). It trains nothing: it reads the saved predictions of the three winners. Hand-worked examples: `tests/unit/test_variants.py`.
3. **Locked test (`python -m ew score-locked`).** Once on W40 to W41 (locked test) and once on W42 to W43 (live check). `results/locked_test/scored_<set>.marker` is created exclusively before any locked row is built, so a second call is refused (exit code 4) whatever happened in between. The rows are built like the validation rows (`ew/cases/locked.py`: one row per PC and set, healthy rows sampled like the validation rows with weight 1/rate, a PC without a ticket gets a reference day drawn by a salted hash). One stored row per model and set; a locked row counts when its status is ok whatever the code is later, because it cannot be recomputed. The generated report states that the v6 model was scored on these weeks on 23 Oct 2026, so they are not untouched, and that nothing was chosen on them.
4. **Report (`python -m ew report`).** It reads `results/` only, through the row rule of the selector (status ok and the current hashes). Every table and figure has a CSV and a sidecar `<id>.keys.csv` naming, for every numeric cell, the stored rows (or the JSON or CSV file and pointer) it was worked out from and the operation that repeats it; gate G7 recomputes every cell and fails on a number without an entry, a cited row that does not exist, a value that differs or a file no entry explains. What `results/` cannot support is listed in `reports/report_manifest.csv` as "not built: <reason>", never filled in (the manifest and `docs/RESULTS.md` say which; OQ-58). The 15 figures and 12 tables of the thesis plan are entries of `configs/report.yaml`. Number format: whole numbers as they are, others with four decimals, a non-zero value below 0.0001 in scientific form (a p-value of 7e-9 is not written 0.0000).
5. **Derived files are replaced only when their content changed** (every file of `reports/`, `docs/RESULTS.md`, `docs/STUDIES.*`, `docs/DATA_CATALOG.md` and the CSV files beside them): a rebuild on the same results leaves every file, and its modification time, as it was; the history is `make snapshot`. A file of `reports/` that no entry of the config explains is reported by G7 as an orphan and never deleted (rule 3).
6. **Scale of a report.** The report of the full scale takes rows of scale full (the dev-to-full table also takes dev, as its name says). A smoke or dev report goes to `reports/_<scale>/` and `docs/_<scale>/`, runs only on a temporary root and carries a note that its numbers only show the code runs (decision 6 above).
7. **Documents.** `docs/STUDIES.md` is generated from the contest YAMLs (the counts of the method are worked out from the grid) and the winner files (result, decision, reason) with the words in `configs/studies.yaml` (no digits); every number is in `docs/STUDIES.keys.csv` with its source and pointer, and `python -m ew docs` reads each one again and finds any number of the text that is not recorded. A contest without a winner file is listed as "not run", never filled in. `docs/DATA_CATALOG.md` is built from the footers of the parquet files of `data/store/` only (column names, types, row counts, null counts): no value of any row is read, so no device name, serial number or person can reach it, and the weekly files of the locked weeks are not opened before the freeze marker exists. Both documents are rendered from CSV files saved beside them. `make report` ends with `make docs`. `docs/reference/` was not touched.
8. **Privacy scan.** Ported to `ew/evaluation/privacy_scan.py` (settings in `configs/privacy.yaml`). It counts, per kind and per file, device names, serial numbers, ticket numbers, values of the personal columns, e-mail, IP and MAC addresses, tokens, the login name and absolute paths in `reports/` and `docs/`. The identifiers are read from the stores into memory only, and only from weeks that may be read; the outputs (`reports/privacy_scan.csv`, `reports/privacy_scan_files.csv`) hold counts, never a value. The old scan dropped plain words with the system dictionary, which is outside the project root, so a value of letters only is not an identifier (OQ-60).
9. **Test hygiene.** `tests/unit/test_cli.py` no longer adds a `cli_test_*` snapshot to the real `_snapshots/` on every run (the snapshot goes to the folder named by `EW_SNAPSHOT_DIR`). `tests/unit/test_code_rules.py` checks the docstring rule on every Python file (19 empty `__init__.py` files got a one-line docstring), the banned word, unused imports in the modules of AG7 and AG8 (the older modules are listed in `docs/build_log/AG8_counts/unused_imports_older_modules.csv`, OQ-62) and absolute paths in the configs.

## AG8 resume decisions
1. `SavedPredictions.frame_hash(scale)` reads the source rows of the scale it is asked for (before: always the full-scale winner), so the current hash of a smoke row of the calibration and lists contests can be worked out by a readonly runner. Before this, every smoke row of those contests counted as stale.
2. Gate G6 below the full scale: a contest whose rows of the current hashes are all skipped "not judged" (the 1% slice has no Mac case) passes with that reason; at the full scale it refuses (configs/freeze.yaml g6.not_judged_prefix).
3. Table `status_counts` uses the new rule `uses: record` (any status, any hashes), since it counts stale rows on purpose; G7 checks that the cited row exists.
4. Privacy scan: see OQ-65. Model A is not required to beat chance on the 1% smoke training rows (a handful of cases); B is.

## EXTENDED_GRIDS decisions (grids and algorithms widened on top of the first plan; written before the tests)
1. **Nothing existing changes.** The settings of the first plan keep their order, values, Tiers, simplicity ranks and the one reference (the random forest of gate G3). New settings are appended after them (`grids:` blocks, expanded by `ew.contest.grid.expand_grid`; a block setting equal to an earlier setting of the same candidate is dropped). `tests/fixtures/original_settings.json` is the saved list of the 1,542 first-plan settings; `tests/unit/test_extended_grids.py` compares against it.
2. **Blocks, not full cross products.** A grid block crosses the main parameters of a family and sweeps the others one at a time around the first plan's centre point; the full cross product of every widened value would be about 10^7 settings for the boosting families alone. Every numeric parameter still takes 5 to 7 values or more (rates, penalties and regularisation log-spaced). The result is 6,718 settings (918 + new).
3. **Tier rule.** New settings of an existing family: Tier 2. A family or detector with no Tier 1 entry yet gets 3 to 4 standard settings in Tier 1 (a parameter-free detector such as COPOD or ECOD has its one setting in Tier 1). The Tier 1 total therefore grows (see the counts table at the end of PLAN section 10); `make plan` has not been run on it (no run on the real frame was allowed), so the Tier 1 time budget (decision 3) is unchecked.
4. **Packages.** Installed with pip, as the task allowed: imbalanced-learn 0.14.2, CatBoost 1.2.10, PyOD 3.6.7 (pinned in `requirements.txt` and `requirements.lock.txt`). River was installed and removed again: it needs numpy 2.2.5 or newer and the lock holds 2.1.3, which every earlier result was produced with. Half-Space Trees are written here (`ew/detectors/metric/half_space_trees.py`), in batch form. Hnswlib is still not installed (not part of this task, OQ-51).
5. **No contamination setting.** The contamination of Isolation Forest, HBOS, COPOD, ECOD, Deep SVDD and the elliptic envelope only sets the library's own threshold, not the score the contest ranks; sweeping it would repeat the same ROC-AUC. It is not a setting.
6. **Top 5 for fusion.** `detectors.oof_top_n: 5` in the two detector YAMLs: the top 5 settings of each detector contest get out-of-fold scores and the winner file lists `top5` beside `top3`. Fusion inputs can be `top5`; "max and mean of the top k scores for k = 1, 3, 5" are the maximum and the average with top1, top3 and top5 inputs. The freeze reads `top5` when present, so the first `n` entries of a first-plan `top3` list are unchanged. The out-of-fold work of the detector contests grows by 5/3.
7. **Model-level rules added in code.** One-class or fewer-than-3-row training folds are stored as skipped (`not judged`), not failed (`FamilyCandidate`); the retrieval adoption rule compares the best setting of each method (before: the mean over its settings, identical while each method had one setting); the freeze fits the calibrator with the options of the winning calibration setting.
8. **New algorithm files.** One algorithm per file: `ew/predictor/more/*.py` (14 families), `ew/detectors/metric/{elliptic_envelope,knn_distance,hbos,copod,ecod,half_space_trees,deep_svdd}.py`, `ew/detectors/log/{count_tfidf*,count_rarity,daily_counts,rate_zscore,rate_cusum}.py`, `ew/fusion/mlp.py`, `ew/report/tables_edges.py`. Existing algorithm files got optional parameters with defaults equal to what they were (autoencoder depth and dropout, LOF metric, z-score combine options, EWMA base days, Isolation Forest bootstrap, count Isolation Forest and LOF options, logistic fusion penalty, gradient boosting subsample, weight step, calibration C, bins and folds, temperature scaling).
9. **Ticket side.** TF-IDF n-gram, min_df, max_df, max_features and sublinear tf became settings of the label and fix classifiers (their defaults are the first plan's fixed values); LightGBM on TF-IDF was added to both, SGD and complement naive Bayes to the fix classifier; retrieval got TF-IDF settings, `top_k` and a `min_similarity` cut-off; duplicates got thresholds 0.50 and 0.55 and the k-nearest-neighbour graph k 3 to 50. A second sentence-embedding model was not added (OQ-68).
10. **Calibration.** Temperature scaling and the options C, bins and inner folds; `SIMPLICITY` (the first plan's 8 methods) is unchanged, the rank of temperature scaling in the tie rule is 9.
11. **Report.** The table `edge_winners` (`reports/tables/edge_winners.csv`, built by `make report`) lists, for every contest and every numeric parameter of the winning setting, the winning value, the smallest and largest value tried and whether the winner sits at the lower or upper edge of the values tried or of the grid. It cites the winner file and the counted rows (gate G7 applies).
12. **Stored rows.** The contest YAML is part of every candidate's code hash, so every stored row of the contests that were extended is stale (the stored rows are probe and smoke rows only); `make smoke` has to be run again before the gate tests of G6 and G7 can pass on the copied smoke results.
13. **Tests.** `tests/fixtures/synthetic_fit.py` and `synthetic_checks.py` instantiate and fit every setting of every contest on tiny synthetic tables (training-length parameters reduced); a setting that cannot be run there is reported `partial` or `skipped` with its reason (`docs/parameters/fit_check.csv`).

## PREPLAN decisions (step 1, before the full run; each change with file, old and new value)
1. **Switching rule 0.008 in every contest** (PLAN 4.2 line 295; docs/parameters/rules_check.csv has every contest against its plan line). Changed `selection.switching.min_gain`: `configs/contests/fusion.yaml:15` 0.02 -> 0.008; `configs/contests/issue_type.yaml:12` 0.02 -> 0.008; `configs/contests/calibration.yaml:10` 0.01 -> 0.008. The add-on rule (+0.02, 3 of 4) stays: it is stated for addons (PLAN 296), fusion against the best single detector (530), A+B part 1 (541) and the variants (660). The calibration tie margin 0.01 stays: PLAN 556 states it. Ten contests have a tie margin that the plan does not state for their metric (OQ-73); not changed.
2. **issue_type** (`configs/contests/issue_type.yaml`): the profile-code variants are removed and logistic regression at C 0.1 and 10 added, as PLAN 8.3 says: 4 settings (forest; logistic C 0.1, 1 = reference, 10). Old: 4 settings = forest and logistic C 1, each with profile_codes false and true. New models `logistic_regression_c0_1`, `logistic_regression_c10` in `study.models`.
3. **A+B**: `settings.csv` lists the real settings (3 of part 1 counted; part 2, one row per family, `counted` no); the 26 YAML entries are smoke-only placeholders and are in no total (contests.csv: 3 settings, Tier 1). `configs/project.yaml` run_order: `a_plus_b` gets `dev: true` (PLAN 12 names A+B among the contests with a dev scale); it already follows fusion and the predictor. The A+B recipe still runs at full scale only (OQ-75).
4. **NAB** (`src/ew/evaluation/nab.py`, `results/nab_constants.json`): the sigmoid is the package form, 2 * sigmoid(-5x) - 1 and exactly -1.0 for x > 3 (old: no cut at 3, only z > 700); unit tests for x = -1, 0, 1, 3.5 with hand-worked values. `nab_constants.json` now reads: weights "verified (otsad GetDetectorScore table)" (the label was applied on the user's instruction; this project could not re-check it), normalisation "recalled, unverified", window "this project's adaptation, not NAB's rule". The old file was moved to `_archive/PREPLAN/nab_constants_before_PREPLAN.json` (logged in `_archive/MOVES.csv`) and the new one written.
5. **calibrated_average** now stores what its fit settled (`resolved_params`: calibrator class, columns calibrated, library parameters); found by the new test that every fitted setting stores resolved values beyond its grid values.
6. **Half-Space Trees** is called a project implementation in the plan, the parameter documents, the report note and its module text; `tests/unit/test_half_space_trees.py` checks that planted outliers rank above inliers.
7. **Documents**: `fixed_values_review.csv` (could_change_results for the 691 constants with no recorded reason; judged by rules, see `review_fixed.py`), `not_built.md`, `rules_check.csv`; `PARAMETERS.md` lists the "yes" rows. `docs/parameters/run_all.sh` rebuilds all of it.

## ROUNDS decisions (building the round targets; each change with file, old and new value)
0. **Window limit (step 0).** `docs/build_log/WINDOW_LIMIT.md` (script `docs/build_log/scripts/window_limit.py`, numbers `window_limit.json`): first reading day 2025-09-08, earliest reference day of frame R1 2026-01-31, gap 3, so the longest testable window is 142 days. `configs/contests/window.yaml`: the settings with `window_days` 150, 180, 270 and 365 (8 settings; one of them was Tier 1) are moved out of the grid into the commented list "not testable: readings start on 2025-09-08" (old 42 settings, 5 Tier 1 / 37 Tier 2; new 34, 4 / 30); the header comment no longer names 180. `gap.yaml` unchanged: every gap leaves the 7 reading days. `docs/PLAN.md` 4.3, 4.3a and the studies table say so. Stored rows of the window contest are stale (the YAML is part of the code hash); expected. `tests/unit/test_window_limit.py` checks every window and gap of the grids against the earliest reference day.
0b. **Fusion scaling (step 0b).** `docs/build_log/FUSION_SCALING.md` (file:line for all 11 methods): nine methods use training out-of-fold percentiles (`ew.fusion.base.Ecdf`), fitted on training rows only and applied unchanged to the validation week; the two rank methods rank inside the scored rows (OQ-78, not changed). No fusion code was changed. New test `tests/unit/test_fusion_scaling.py` (a detector 1,000 times larger changes nothing; 18 tests).
0c. **Problems of the stopped timing run (step 0c)**, details with file:line in `docs/build_log/ROUNDS_BUILD.md`. (a) `src/ew/predictor/families.py`: a family the predictor contest caps (KNN 50,000; RBF SVM 20,000, read from `predictor.yaml`) is held to the same cap by every contest that builds it (old: only a setting with its own `train_sample` was capped; the A+B RBF SVM had none); the resolved parameters store `train_rows_fitted`. (b) `src/ew/predictor/a_plus_b.py`: a placeholder setting (no model parameter) raises instead of running; the contest's settings are B's winner with each score set and B's finalists. (c) `src/ew/cases/addons.py`: `window` queries 50,000 frame rows at a time (the full frame in one DuckDB join ran out of memory at the 6 GB limit: the stored addons failure); the other addons job was a data-driven skip (no category rows 2 May to 20 Sep for Windows PCs, `frame.yaml:91`), not a bug. (d) `src/ew/orchestrate/status.py` shows a killed run as stopped; `results/_status.json` reset to idle (old file in `_archive/ROUNDS/`). Stored rows of the predictor, a_plus_b and addons contests are stale after (a) to (c): expected.
1. **Rounds are new modules, not edits of the engine (ROUNDS steps 2 to 8).** `ew/core/*.py` and `ew/contest/*.py` are part of the code hash of every stored row, so editing the runner, the selector or the store would change every hash and break the requirement that the hashes stay the same (step 7). The round code is `src/ew/rounds/` (a subclass of the runner, a provider wrapper, a path redirect, the guard); the CLI, the Makefile, `orchestrate/steps.py` (`decide`) and `report/command.py` carry the wiring. Hash test: `tests/unit/test_rounds_hashes.py` against `results/_runs/hash_before.json`.
2. **Where screening rows live.** R0 to R2 write to `results/<contest>/rounds/<round>/` (rows, predictions, reports, winner files) and, for the detector contests, `data/features/detector_scores/_<round>/`; R3 and R4 write to the usual places with the plain job keys. A screening row therefore cannot be read by the selector, and `rounds/guard.py` is a second line.
3. **The config of the rounds** is `configs/rounds.yaml` (fractions, margins, folds, scales, the exceptions with their reasons); it is not part of any row's hash.
4. **Exceptions.** calibration, lists, variants and Macs run in R4 only (their inputs, the predictor's full-scale winner and rows, exist only after R4); A+B runs in R3 (dev) and R4 (full) with a scale-aware recipe (the plain recipe had no dev scale, OQ-75); gap, window and the learning curve run in R0 only. Reasons with file:line in `docs/PLAN.md` section 12.
5. **Add-ons stay in pairs.** `ew screen` advances both settings of a group when one advances, and R3 passes every survivor to R4 (`plan.PAIRED`, `plan.ALL_SURVIVE`): the add-on rule compares with_group true against false.
6. **R4 and extra seeds.** R4 runs the finalists at full scale on four folds and, for the predictor, seeds 1 and 2 for its best three (as the plan says); the dev-to-full "untrusted family" queue of the plain run is not part of the rounds because every setting already went through R1 to R3 (one pool).
7. **K** is applied as the learning curve applies it: the K most recent distinct weeks of the training table after the purge; 2K covers all weeks when 2K is at least the number of weeks before the fold (34 for W39).
8. **Selector guard** in `steps.decide`: only settings with every fold the scale requires (a fold no setting could be judged on is required of nobody) and no screening tag. Stricter than before for a plain run in which one fold of a setting failed (the setting was ranked on its remaining folds, now it is left out).
9. **Report and time table** as in `docs/build_log/ROUNDS_BUILD.md` steps 6 and 9.

## STEP 3B decisions (building the missing parts; each with file, old and new value; written while building)
Rules as in the rounds step: no git, nothing deleted (files moved to `_archive/` and logged in `_archive/MOVES.csv`), nothing trained on the real frame, no `make plan`, `make run` or rounds, no locked or live data. `src/ew/core` and `src/ew/contest` were not edited.
Stored rows of `fix_classifier` and `log_detectors` are stale (their YAML and candidate code changed; expected). `ticket_triage` is new: nothing was stored.

**3B-1. Fix classifier, full grid** (`configs/contests/fix_classifier.yaml`, `src/ew/classifiers/fix_text.py`, new `src/ew/classifiers/fix_old.py`; details `docs/build_log/STEP3B_item1_notes.md`, `FIX_EARLIER_RESULTS.md`, `FIX_GRID_UNION.csv`).
1. The "1,933-setting v4 study" is Study 7 of the old code (root-cause memory, `_archive/old_src/orion_ew/selection/root_cause.py`). Fifteen `7_root_cause_results.json` files hold the same 1,933 pairs (boards B 307, C 813, Cd 813): v4 (dev W35/W36) in nine, v5 (four forward folds) in six; v6 ran no fix study; the v5/v5.3 `ticket_side/results.json` hold one result each, no grid. Every file is cited in `FIX_EARLIER_RESULTS.md` section 1.
2. Union with duplicates removed: 204 telemetry-only settings are on both board B and board C, so **1,729 distinct settings**; two equal settings the contest already had (text_logistic C 10 / none / (1,2) / min_df 1; text_complement_nb alpha 0.3), so **1,727 are new**, all Tier 2. The contest went from 283 settings (39 Tier 1) to **2,010** (39 Tier 1, 1,971 Tier 2). Every new grid block carries `origin: ["v4", "v5"]` (extra block keys are ignored by `expand_grid`, `Setting` was not touched) and `FIX_GRID_UNION.csv` lists every setting with its versions.
3. One data definition: the contest's validation tickets; telemetry-only methods and every method that needs telemetry fit on the training tickets that carry the 135 inputs (the old "memory"). The old board Cd (device-scope causes) is seven `_device` candidates with their own families (screening never compares two different sets of validation tickets); `decide_fix` never lets one win and writes the best one as `device_scope` in `winner.json` with its own top-3 floor.
4. The constants the old code fixed are in the new block `tickets.old_study` (not in settings); random choices take the job seed. Deviations from the old code (vote function, Jaccard symptoms from `ew.explain.kg.symptoms`, fit on the whole text pool for the old text classifiers) are listed in the notes file, decision 6.
5. `tests/unit/test_extended_grids.py`: candidates with an `origin` mark are exempt from "a new family has 3 to 6 Tier 1 settings"; `docs/build_log/AG8_counts/unused_imports_older_modules.csv`: one row removed (`fix_text.py` `Optional` is used now).

**3B-2. Ticket-helper triage fusions, new contest `ticket_triage`** (`configs/contests/ticket_triage.yaml`, `src/ew/triage/`; details `docs/build_log/STEP3B_item2_notes.md`).
1. The 16 ways are defined exactly by `_archive/old_src/orion_ew/ticketside/fusion.py` `candidates()` (lines 232-236) and the stored leaderboard of `5_fusion_results.json`: text only (the reference), telemetry only, equal weights, AUC-proportional, logistic-coefficient, plan average, tuned weight, rank average (Borda), calibrated average (Platt, isotonic), stacking (logistic, logistic with interaction, gradient boosting), maximum, geometric mean, noisy-OR. Each is a setting: 16 settings, 6 candidates, all Tier 2. The 21-point weight curve of the old study is not a setting.
2. Selection by the project's engine (forward weekly folds, tie rule by the simplicity rank of the family, switching rule 0.008 against text only), not the old 5 x 5 device-grouped folds and one-standard-error rule; family ranks follow the mean old complexity.
3. The two inputs are the winners of the `label_classifier` contest (text score) and the `predictor` contest (telemetry risk) at the same scale, both out of fold; a missing winner is an error naming the contest and path, never a silent default. Because of that the contest runs in R4 only (`configs/rounds.yaml r3_r4_only`, `ew.rounds.plan.R4_ONLY`) and in `make run TIER=2` (`run_order`, `tier_min: 2`, after `kg`).
4. Edits of existing files: `src/ew/predictor/contests.py` (registration appended), `src/ew/rounds/plan.py` (one tuple), `configs/project.yaml`, `configs/studies.yaml`, `configs/rounds.yaml` (one line each); tests `test_rounds_plan`, `test_parameter_inventory` (22 to 23 contests), `test_extended_grids` (skip a contest not in the first plan), `tests/fixtures/synthetic_checks.py` (`triage_check`). `core/config.py` allows only a fixed list of top-level keys, so the settings sit in the existing `tickets` block.

**3B-3. Event-ID lookup** (`data/_build/event_id_lookup.csv`, `src/ew/detectors/log/event_lookup.py`, `python -m ew event-lookup`; `docs/build_log/EVENT_LOOKUP.md`).
1. Built once from the raw message files: the three pulls not selected by tickets, days up to the cut-off 2026-09-27, 25 IDs read from the `evid_` columns of the store. For an ID with no message there (1010, 7026, 20003, 504) the three pulls selected by tickets are used as a fallback; the file's `basis` column says so. The file is a table of what an ID means (counts and one masked template per ID; no PC, no label); this was chosen so that the four IDs have a meaning at all. To veto it: move the file to `_archive/` and rebuild with `l0.event_lookup.fallback_pulls: []`; then 1010, 7026, 20003, 504 have no meaning and the groups `device_changes` and part of `driver_failures` and `storage_errors` lose members.
2. Privacy: the row's own computer name is replaced by `<host>` inside the query, GUIDs, device paths, hex codes and numbers are masked with the Drain masks of the log YAML, a template is "the most common" only if at least 20 PCs wrote it, and nothing per PC leaves the query. 86 and 18 have no message text in any raw file (level only, from the aggregate pull).
3. Coverage check (a finding): the raw rows equal the store count on the same PC-days for 17 of the 19 IDs that have text in option_a, but only 0.7% (ID 19) and 50% (ID 17) for the two WHEA IDs; most of what those two store columns count is another provider that the pulls do not carry. A `min_coverage` of 0.9 leaves such an ID out of every group (17 and 19 are `other`, with a note), and `readable()` marks them "unconfirmed". The lookup was first written without this column, then `python -m ew event-lookup --coverage` and `--refresh` added `raw_over_store`, `group_note` and recomputed `meaning` and `group`; each rewrite first copied the file before to `_archive/STEP3B/` (logged in `_archive/MOVES.csv`). Two copies written by an earlier version of the refresh test (synthetic data) were moved to `_archive/STEP3B/test_debris/`.
4. Groups (`l0.event_lookup.groups`, reason for each ID in EVENT_LOOKUP.md section 3): storage_errors [500 to 507, 510], unclean_reboots [41], driver_failures [219, 7026, 10110, 10111, 4101], update_failures [20], hardware_errors [13, 17, 19] (17 and 19 dropped by the coverage rule), power_throttling [37], device_changes [1010, 20003]. `l0.event_lookup` is under `l0` because `core/config.py` rejects unknown top-level keys.
5. The frame hash of the log contest includes the lookup file (`src/ew/detectors/log/provider.py`, registered in `ew/predictor/contests.py`), so a changed lookup makes stored rows stale. `reasons.py` prints event IDs and groups in words (`label` on Shapley reasons, `log_events` on variant A reasons when the 7-day event-ID counts are given).

**3B-4. d3_events as a second count source.** L0 approved `d3_events` as a count source (L0.md section 4: the Mac group reads it; 14 usable `ev_` count columns, rows for 358,213 of 358,733 Windows-population PCs and 47,523 Macs). Not rejected, so `detectors.count_extra_sources` (log YAML) names it for the Windows group and `events_source: true` adds its columns next to the event-ID counts (`counts.count_matrix(..., events_source=True)`). The rows scored are those with event-ID counts in every case (a PC with d3_events rows but no event-ID rows stays missing), so settings with and without the second source are scored on the same rows. A group without a second source (Mac) refuses the setting. Read-only check on the real store (400 PCs): both sources readable, same rows scored.

**3B-5. Settings added to the log contest** (`configs/contests/log_detectors.yaml`): for each of the seven count-based detectors (count_pca, count_iforest, count_lof, count_tfidf_pca, count_tfidf_iforest, count_tfidf_lof, count_rarity) the main parameter swept with `groups: true`, with `events_source: true` and with both, other parameters at the Tier 1 values, all Tier 2: 156 new settings; 399 to 555 settings, Tier 1 unchanged (26). A setting without the keys is the setting "without"; the keys are never written as `false`. Code: `counts.py` (`count_matrix`, `with_groups`, `extra_source_for`), `count_pca.py` (`counts_view(views, params)`, cached per choice) and the other six detector modules (they pass their params); the unused `import duckdb` of `counts.py` was removed and its row and one row of `reasons.py` were removed from the unused-imports list.

**3B-6. Tests and the hash check.** `tests/unit/test_rounds_hashes.py` now names the contests edited on purpose (`EDITED_IN_3B = fix_classifier, log_detectors`: config hash must have changed, Tier 1 settings of the plain run unchanged, the smoke settings of the old plan still included) and the contest added (`ADDED_IN_3B = ticket_triage`, a Tier 2 step); every other contest must still be exactly what it was. `tests/fixtures/synthetic_checks.py` `log_views` primes the three new count views. New: `tests/unit/test_event_lookup.py`, `test_fix_union.py`, `test_ticket_triage.py`.
Privacy scan (`ew privacy-scan --only-paths` on every new and changed file, and `make privacy`): no device name, serial, address or token. The only findings are plain numbers equal to a store column value: the event IDs 10110 and 10111 (equal to two numeric host names), the grid values 100000, 200000 and 300000 (as OQ-72), and a two-word fragment of code in `event_lookup.py`. `data/_build/event_id_lookup.csv` is under `never_share` in `configs/privacy.yaml` and is not scanned by the tool; it was checked by hand for e-mail and IP addresses, MAC addresses, GUIDs, user paths and company domains (none) and holds masked fleet templates only.

## STEP 3C decisions (readiness check; every fix made while checking, with file, old and new value)
Checks and evidence are in `docs/build_log/READINESS.md`. Rules as before: no git, nothing deleted (copies and moves are in `_archive/MOVES.csv`), nothing trained on the real frame, no `make plan`, `make run` or rounds, no locked or live data.

**3C-1. test_g2_cases (check 10c b).** `tests/gates/test_g2_cases.py::test_g2_the_new_frame_equals_the_one_the_old_code_built` read `_archive/runs/2026-10-25_11g/cache/rows_R1.parquet`, a cache that was deleted. It now holds the present frame (`data/cases/frame_R1.parquet`) to the comparison recorded while the cache existed (`data/cases/frame_comparison_R1.json`: 485,056 rows on both sides, every difference 0, 9,636 cases) and to the saved content hash (`data/cases/frame_hashes.json`). No test reads an archive cache now. `compare.py` and `frame.yaml old_frame` stay (unused by tests).
**3C-2. test_layout (check 10c a).** `tests/unit/test_layout.py` no longer scans `docs/mentor/` for version tokens in names (`v6_*.csv`, `V6_SUMMARY.md` describe the study they are about).
**3C-3. d3_events label neutrality (check 10d, OQ-89).** `ew.detectors.log.availability.run_events()` wrote `results/eda/d3_events_availability_by_label.csv` (25 of 35 weeks over 2 points unmatched) and `results/eda/d3_events_counts_matched.csv` (matched on telemetry coverage as AG6 decision 4: still over 2 points in 10 weeks: W10, W18, W19, W21, W27, W28, W29, W35, W36, W38; largest 2.8 points in W29). Result: the d3_events counts are not label neutral; the settings with `events_source: true` are **report only**: `detectors.report_only_params: [events_source]` in `log_detectors.yaml`; `ew.detectors.scores.report_only()` keeps them out of the winner, the top lists and the score files (so out of fusion, A and A+B); `winner.json` lists them under `report_only`. The event-ID counts themselves had the same pattern (OQ-45); that decision is still the user's.
**3C-4. Disk health (SMART) and battery (check 10e).** The data exist: the raw pulls `hygiene_checks_daily_summary` and `battery_daily_detail` (25 Jul to 21 Oct 2026, W30 to W43), never loaded into the store (AG5-3 was right about the store and wrong about the project). Built as the add-on groups `health_smart` (13 inputs) and `health_battery` (7) from daily tables in `data/features/addon_tables/` (W31 to W39; the store is read only), 4 Tier 1 settings (addons 54 to 58 settings). Label neutrality (same check, matched on coverage): health_smart passes from W34 and fails W31 by 0.1 point after matching (2.1 against 2); the battery reading fails in every week (laptops are ticketed more often; 9.8 to 22.5 points). Both are therefore judged and reported but `not_served` (`addons.yaml addons.not_served`, `decide_addons`). Details and the code in `docs/build_log/STEP3C_10e_notes.md`; `tests/unit/test_rounds_hashes.py` lists `addons` among the contests edited on purpose.
**3C-5. "26 classifiers" and "363 feature-set rows" (check 10f, OQ-83, OQ-84).** The 26 is a stale number (`root_cause.py:5` says 26; `TELEMETRY_CLASSIFIERS` and every archived board hold 24; the code audit lists it, `B02_code_tuning.md:838`); with the 11 text configurations all 35 were built in step 3B. The 363 rows are 11 sets of inputs (the 135 telemetry inputs, the 28 extra Orion metrics of 8 groups, their combinations) x 33 settings of a nine-method panel with prior blends, scored on device-scope cases that have extra data: inputs the old study compared, so they are built as the board `*_device_extra` of `fix_classifier` (353 settings, Tier 2, own families, never wins; `device_extra_scope` in `winner.json`; inputs from the raw tables by `src/ew/classifiers/fix_extra.py`, days after the cut-off never read). `fix_classifier` has 2,363 settings. Text and open points in `STEP3C_10f_notes.md`.
**3C-6. Event-ID meaning text from ticket-selected pulls (check 10g, OQ-87).** Accepted. The lookup gives one fixed name for each event ID (1010, 7026, 20003, 504), the same for every PC, taken from message templates with the computer name, numbers, hex codes, GUIDs and device paths masked; it carries no PC, no ticket and no label, so it cannot carry any PC's label. The `basis` column of `data/_build/event_id_lookup.csv` still says which pull each row came from.
**3C-7. Locked build check (checks 10, 10b).** Check 10: no row, prediction or score file of W40 to W43 exists anywhere; the freeze, score-locked and live-check commands have never run. 10b: one missing guard fixed: the data gate (`ew/data/gate.py`) and the EDA (`ew/data/eda.py`) listed and opened every week file including W40 to W43 (aggregates only, written on 25 Oct before this project's build; nothing used them in a model or a choice). They now list files through `ew.cases.folds.readable_files()`, which leaves a locked week out until the freeze marker exists (a file's footer row count is still read for the gate's totals); test in `tests/unit/test_locked_reading.py`. The eight differences between the locked rows and frame R1 (every clean PC gets a row; the day of a clean PC is drawn over the set's days; one row per PC and set; no 28 Sep ticket cutoff and telemetry to 21 Oct; W43 has 3 reference days; the larger pool of clean PCs gives a lower sampling rate and higher weights) are by design; they are now written in PLAN 7.7. Whether they are accepted is the user's decision (READINESS 10b).
**3C-8. Sequence-detector events tag (check 5, found while reading the round plans).** Both log YAMLs said `events_tag: smoke`, so a real round would have built and read the template events of the 1% slice only. Now `events_tag: full` and `ew.predictor.contests._log_candidates` reads the tag `smoke` only when `EW_SCORES_SCOPE=smoke` (set by `make smoke`).
**3C-9. Save check (check 4).** Four ticket-side providers (label, retrieval, duplicates, vectordb) stored the word `data_hash_reference` as the data hash: they now return the hash of the two store build records (`FR.data_identity()`). The triage metrics had no threshold or confusion matrix: `ticket_triage` now stores the best-F1 threshold of the training tickets, the confusion matrix, F1, rows and cases.
**3C-10. Round plans (check 5).** `make roundN DRY=1` (`ew run --stage RN --dry-run`) prints the plan of a round and runs nothing (`ew.rounds.run.plan_only`); the note "run make screen" is no longer printed for R1. `docs/build_log/ROUNDS_BUDGET.csv` was regenerated for the grids of 3B/3C (the old file is in `_archive/STEP3C/`).
**3C-11. hnswlib (check 7).** hnswlib 0.8.0 is installed and queried; the vector-index study is measurable (only the Qdrant server row stays "not measured"). OQ-51 is closed; `requirements.txt`, `not_built.md` and the mismatch text say so.

**3C-M. A decision for every line of `docs/parameters/mismatches.md` (check 1).** Each line of the "differences" sections and of the notes carries `[decision 3C-Mn]`; `tests/unit/test_mismatch_decisions.py` fails on a line without one or on a number missing here.
- **3C-M1** window 180 days (and 150, 270, 365): not testable, readings start on 2025-09-08 (ROUNDS decision 0, `WINDOW_LIMIT.md`); the plan text says so.
- **3C-M2** calibration scores W37 to W39 only: the first fold has no earlier predictions (OQ-28). Accepted.
- **3C-M3** A+B settings: the 26 YAML entries are placeholders; the real settings are built from B's winner (PREPLAN decision 3, ROUNDS 0c). Accepted.
- **3C-M4** A+B dev scale: the rounds run A+B in R3 (dev) and R4 (full) (ROUNDS decision 4); only the plain `make run` recipe stays full only, and the study is run through the rounds. Accepted.
- **3C-M5** window of 42 days of readings (45 minus the gap 3): OQ-19, OQ-39. Accepted.
- **3C-M6** finalist cap with the reference on top: OQ-10. Accepted.
- **3C-M7** tie rule on the best setting's neighbourhood: OQ-11. Accepted.
- **3C-M8** weighted rank average: the weight is an inner search, not a setting. Accepted.
- **3C-M9** stacking C: cross-validated inside the fit (0.01 to 10). Accepted.
- **3C-M10** fix classifier Tier 2 study: built (3B-1, 3C-5); 24 telemetry and 11 text classifiers, not 26.
- **3C-M11** ticket helper triage fusions: built (3B-2).
- **3C-M12** kg text classifier falls back to ridge alpha 1 until the fix contest has a winner. Accepted.
- **3C-M13** kg templates: LOGGED not built (AG6 decision 2); `drop_factor` has no template option. Accepted.
- **3C-M14** vector index study: measurable with hnswlib (3C-11); the Qdrant server row is "not measured" (no server). Accepted.
- **3C-M15** duplicate-group thresholds, template cut and flags beyond the plan: the build's values (EXTENDED_GRIDS). Accepted.
- **3C-M16** smoke uses 1 seed and fold W39 (W38 and W39 for the predictor). Accepted.
- **3C-M17** Macs take the Windows contest's chosen settings at run time (`macs.windows_chosen_settings`). Accepted.
- **3C-M18** dev scale thinning tested on the forest only; the dev-to-full check tests the rest. Accepted.
- **3C-M19** KNN 50,000-row sample for all 16 settings (OQ-31). Accepted.
- **3C-M20** isolation forest max_features 1.0 is the build's reading (OQ-38). Accepted.
- **3C-M21** extras: kinds and grids as the plan lists them; per-group names as in the registry. Accepted.
- **3C-M22** issue-type head: forest plus logistic C 0.1, 1, 10 (PREPLAN decision 2); the generated note that said "C 1.0 only" was out of date and is corrected. Accepted.

**3C-12. New reference files for the hashes.** STEP 3B and 3C changed the YAMLs and candidate code of fix_classifier, log_detectors, addons and seq_detectors, the frame code (`ew/cases/folds.py`) and added ticket_triage, so no stored row of the earlier code is current (only smoke rows exist). `results/_runs/hash_before.json`, `hash_after.json` and `plain_plan_before.json` were written again from the code as it is at the end of STEP 3C (the earlier files are in `_archive/STEP3C/`, logged in `_archive/MOVES.csv`); `tests/unit/test_rounds_hashes.py` holds every contest to them from now on (its lists of contests edited on purpose are empty).


---

## 28 Oct 2026: current plan (Issue B)

Added on 28 Oct 2026 (housekeeping before Issue B round 2). The decisions below are **new and supersede the old ones named beside them**; nothing above this line was deleted or changed. Sources: docs/build_log/PROJECT_STATE.md (section 5.2 lists the 11 conflicts), ISSUE_B.md, ISSUE_B_EXPLAINED.md, ISSUE_B_MEASURE_V3.md, ISSUE_B_RAW_COUNTS.md, ISSUE_B_TICKET_HOURS.md and the Orion prompts doc.

**28A. Target.** The 8 issues of `docs/eda/issues/scripts/issue_rules.py` (Slow / unresponsive; Freezing / hanging; Crash / blue screen / restart; Boot / power; Disk space / storage; Driver reinstall; Wi-Fi; Battery / charger), one issue per row (one model per issue, one-versus-rest); the 7 hardware issues of the same file are excluded.

**28B. Reference day.** The Saturday of every week (`reference_weekday: saturday` in configs/frame.yaml, W22 to W41); the window of a Saturday S is the tickets opened from S up to S+7 days.

**28C. Blocks.** Train W22-W31 (the W30 and W31 Saturdays are purged), validation W32-W36, test W37-W41, live W42-W43. The test block is built and never read by a model until the models are frozen; `configs/project.yaml` `weeks.locked_test` and the guard list in `configs/frame.yaml` (`folds.locked_test_weeks`) were changed to W37-W41 on 28 Oct (docs/build_log/HOUSEKEEPING_28OCT.md).

**28D. Architecture.** B first: logistic regression, random forest and XGBoost (direct model, one model per issue). Then A (detectors and fusion) and the knowledge graph are rebuilt for the 8 issues, on the same rows.

**28E. Success.** The tickets whose issue is named correctly (the top 3 is the headline, the top 1 is shown beside it) and the hours of those tickets (resolved minus opened, summed, no cap), compared with the reference rules a (training top 3), b (own last 3) and c (random 3). Alert-based and technician-review measures (ISSUE_B_MEASURE_V2.md and V3) are reported beside it.

**28F. Inputs.** 13 telemetry readings x 9 summaries (117 columns) plus the events and system-events columns (147), 264 in all; no `cat_*` columns (ISSUE_B_INPUTS.csv).

**28G. Prompts and status.** The build prompts and the status of the work are kept in the Orion prompts doc, not in this file.

**28H. The 11 conflicts of PROJECT_STATE.md section 5.2, one line each** (each says which old decision it supersedes; the old text stays above):
1. **Conflict 1 (Decision 9, B served by default; ROC-AUC and PR-AUC on one label over 4 forward folds):** superseded by 28E for B; the success measure is the named issue and its hours on the validation block, not ROC-AUC on one label.
2. **Conflict 2 (Decision 7 and AG8 decision 3, locked test W40-W41):** superseded by 28C; the test block is W37-W41 and W37-W39 are no longer validation folds.
3. **Conflict 3 (AG4 decision 1 and PLAN 1, frame R1 with Saturdays W05-W34 and ticket days W35-W39):** superseded by 28B; the frame is the Saturday of every week W22-W41.
4. **Conflict 4 (AG8 decision 1, training on all rows of W05-W39, four forward folds W36-W39):** superseded by 28C; train W22-W31 and one validation block W32-W36.
5. **Conflict 5 (AG3 decision 1, the 135 inputs):** superseded by 28F; 264 inputs.
6. **Conflict 6 (STEP 3C-3 and AG6, event counts report only):** superseded by 28F; events and system events are inputs (ISSUE_B.md: 100% coverage and 0.0 points difference between cases and matched healthy rows in W22-W41).
7. **Conflict 7 (AG5 decision 10, detectors and fusion judged by mean ROC-AUC over 4 folds):** superseded by 28D and 28E; A is rebuilt per issue and judged by the named issue and its hours.
8. **Conflict 8 (Decision 4, anomaly window before a linked device-health ticket, and PLAN 2.4):** superseded by 28A; the target is one of the 8 issues, not any device-health ticket.
9. **Conflict 9 (Decision 2 and AG2 decision 6, work without git):** the repository now has a git history (2 commits); this line records that fact and adds no rule; assistant sessions still run no git commands and `make snapshot` stays.
10. **Conflict 10 (`run_order`, B 7th as `predictor`, A and A+B on the same rows):** superseded by 28D; `issue_b` is first in `run_order` since 28 Oct (configs/project.yaml), and A and A+B follow B on the new rows.
11. **Conflict 11 (PLAN 1 and `lists.yaml`, the Monday list of 50 PCs for the next 14 days):** superseded by 28B and 28E; the day is Saturday, the window is 7 days (S up to S+7), and the use cases are the alert budget and the technician review (ISSUE_B_MEASURE_V2.md, V3).

---

The all-PC decisions of 2 Nov 2026 (2N-A to 2N-H) were moved to `docs/build_log/archive_allpc/DECISIONS_allpc.md` in step 20-D; they do not apply to the first-round population.
