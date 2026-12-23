# PREPLAN: preparing the full run

Started with `make snapshot NAME=PREPLAN_start`; no ew or python process of the project was running; free disk 18 GB.

## Step 1: pre-run fixes (snapshot PRE_RUN_FIXES)
Done; every change with file, old and new value is in docs/DECISIONS.md ("PREPLAN decisions") and the open points are OQ-73 to OQ-77. Files: docs/parameters/{rules_check.csv, fixed_values_review.csv, not_built.md}, regenerated PARAMETERS.md and docs/parameters/*.csv.
One addition to the step order: `make smoke` (1% slice) was run before the suite because the G6/G7 gate tests need current smoke rows after the code changes of step 1.

## Step 2: full suite (`make test`)
| run | result | what failed |
|---|---|---|
| 1 | 4 failed, 1383 passed, 1 skipped | four tests written in step 1/EXTENDED_GRIDS: issue_type (changed on purpose), counts of A+B, a stale `calibrated_average` smoke row (a real finding, OQ-77) |
| 2 | 2 failed, 1385 passed, 2 skipped | a line number in the saved unused-imports list; the resolved-values test read stale rows |
| 3 | **1387 passed, 0 failed, 2 skipped** (24 min 41 s) | - |
The step says to stop if the re-run still fails; run 2 still failed (both tests were my own, fixed and checked on their own: 413 tests), and run 3 was made on the user's instruction to continue. The 2 skips: the vector-index test that needs hnswlib (`tests/unit/test_ticket_side.py`, importorskip) and the test of my own for issue_type that points to its replacement test (`test_issue_type_grid_matches_plan_8_3`).

## Step 3: hnswlib
`pip install hnswlib==0.8.0` succeeded (numpy stays 2.1.3, `pip check` clean). **Index library installed: hnswlib 0.8.0** (faiss-cpu not needed). The vector-index tests were re-run (`test_ticket_side.py`, `test_index_library.py`, `test_explain.py`: 37 passed, 1 skipped = the test of the case "no library installed"). The test `test_without_hnswlib_the_index_study_rows_are_skipped...` had never run its hnswlib branch; it asserted every row ok, but a fold without validation rows is stored as "not judged"; the test now allows that.
Incident, disclosed: while debugging that test I ran a scratch copy outside the tests folder, which wrote 13 synthetic vectordb rows and a status record into the real `results/`. They were moved (not deleted) to `_archive/PREPLAN/debug_vectordb_rows/`, `results/vectordb/rows.parquet` was rebuilt from the remaining parts, and `results/_status.json` (which said "running" for the scratch run) was moved to `_archive/PREPLAN/_status_after_debug_run.json`; all moves are in `_archive/MOVES.csv`.

## Steps 4 and 5 (26 Oct 2026, 17:48 to 21:28)

- **First plan attempt (17:48):** stopped by hand at 19:27 (SIGINT; the predictor was at full-scale probe job 10 of 34). Finished probe rows stay. Its output file `plan.log` ends with the interrupt.
- **Second run** (`--only` every contest except the predictor, 19:28; log `results/_runs/logs/plan_rest.log`): a first launch matched no contest (the contest list was passed as one word by the shell), wrote an empty `results/_plan.json` and was moved to `_archive/PREPLAN/plan_rest_first_launch_empty.log`; the relaunch ran gap through a_plus_b dev and 12 of 26 a_plus_b full jobs.
- **Stopped at 21:27** by instruction. SIGINT had no effect for 90 s because the running job was inside the compiled SVM fit (it does not check signals); SIGTERM to the same process (PID 72624) ended it. The job running: a_plus_b full scale, job 13 of 26, candidate `rbf_svm`, setting `{score_set: none, part: test}` (a YAML placeholder with no hyperparameters: plain SVC on all ~440,000 training rows, no `train_sample`), started 20:38:27, about 49 minutes with no result (its dev-scale twin took 3,590 s). No row was written for it. `ps` showed nothing of the project running afterwards.
- **Not timed** (no probe job ran): calibration, lists, macs, extras, label_classifier, fix_classifier, issue_type, vectordb, retrieval, duplicates, kg. fusion (36 jobs) and addons (2) failed at once (no detector scores / no data for the probed add-on group). a_plus_b dev: 23 ok, 3 failed at once (placeholders without parameters).
- **`results/_trim.json` was not written** (the run never reached its end); no file existed to archive. `results/_plan.json` is the empty file of the mis-launch (zero hours, no contests): it is not an estimate and nothing reads it. `results/_status.json` still says "running" for a_plus_b because the process was killed, not finished.
- **Estimate:** `docs/build_log/PREPLAN_estimate.csv` (measured seconds per job per contest and scale, "not timed" where no job ran); predictor ranges from dev timings and 9 full-scale jobs in `PREPLAN_predictor_estimate.csv` (script and totals beside it).
- **Step 5:** `make audit` FAILED as expected (9 contests with 23 to 486 jobs with no row; output `PREPLAN_audit.txt`); `make doctor`: 56 failed jobs, 1,214 missing jobs, 0 failed contests (`PREPLAN_doctor.txt`); `make snapshot NAME=PREPLAN_done` written: `_snapshots/2026-10-26_2128_PREPLAN_done` (366 files, `PREPLAN_snapshot.txt`).
