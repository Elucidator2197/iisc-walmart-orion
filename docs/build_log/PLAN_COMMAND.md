# What `make plan` does (read from the code; nothing was run or changed for this note)

The plan attempt of 26 Oct 2026 (started 17:48, process still running when this was written) was not touched. Numbers marked "measured" are the stored probe rows of that attempt.

## 1. What it runs
- `Makefile:22-23` runs `.venv/bin/python -m ew plan`; `src/ew/__main__.py:211-215` (`cmd_plan`) calls `plan.run(only=...)` and prints `plan.render(rec)`, then writes `results/_plan.json` (`plan.py:262`) and, if the budget is exceeded, `results/_trim.json` (`plan.py:266`).
- `plan.run` (`src/ew/orchestrate/plan.py:234-266`): every entry of `run_order` except `variants` (`plan.py:238`), in run order; for each one `probe_contest` (`plan.py:173-199`).
- `probe_contest`: scales = dev and full if the entry has `dev: true`, else full only (`plan.py:178`). Settings = for every candidate the **first Tier-1 setting and the most expensive Tier-1 setting** (largest `units`: trees x features, iterations or epochs, `plan.py:79`, `project.yaml:plan.units`); if a contest has no Tier-1 setting, all its settings are candidates (`plan.py:180`). One fold only: `plan.probe_fold` = 2026-W36 (`project.yaml:124`), seed 0 (`plan.py:190`). Stage 0.
- Job count now (computed from the code): 236 jobs: gap 2, window 2, metric_detectors 14, log_detectors 11, seq_detectors 2, fusion 18, predictor 68 (34 at dev, 34 at full), addons 2, learning_curve 1, a_plus_b 52, calibration 9, lists 18, macs 3, extras 1, label_classifier 10, fix_classifier 9, issue_type 2, vectordb 2, retrieval 3, duplicates 1, kg 6.
- It does NOT time the whole grid. It fits `t = a + b * units` per candidate and scale on those probes and extrapolates (`plan.py:61-70`, `82-110`).

## 2. Are the probe jobs ordinary rows? Will `make run` reuse them?
- Yes, ordinary rows: they go through `ContestRunner.run_jobs` (`src/ew/contest/runner.py:287`), same row schema, hashes, predictions, status; only `stage` = 0 and the run id `<contest>_plan_probe_<time>` (`plan.py:31`) mark them (the AG8 probe audit finds them by that).
- The job key is a hash of contest, candidate, params, fold, seed, scale, frame hash, code hash, config hash, variant (`src/ew/core/hashing.py:138-164`); the run id and the stage are NOT in it. `run_jobs` skips a job whose key has an ok row (`runner.py:334`, `store.py:124`). So `make run` reuses a probe row as finished when it asks for the same setting, W36, seed 0, scale, and the code, config and frame are unchanged (`apply_trim`, `steps.py:70-75`, changes only Tier flags, which are not hashed).
- Reuse is partial: only the probed settings and only fold W36 (of 4). Dev-scale probes of a contest with a dev scale are all in stage 1 of `make run`; at full scale only the finalists that happen to be a probed setting are reused. Any later change to code or YAML makes the rows stale (OQ-77: the hash does not cover imported algorithm modules).
- Not reusable: fusion (18 jobs) and a_plus_b (52) fail at once because no detector-score files exist (measured: fusion 18 rows, 1 s in all, none ok); calibration and lists are probed through the default saved-predictions provider (`contests.py:50`, source scale full), which `make run` does not use (`steps.py:198-206` passes the scale), so their keys differ.

## 3. Options to limit it
- Only `--only CONTEST...` (`__main__.py:278-281`: `python -m ew plan --only gap window predictor`). `make plan` itself takes no arguments (`Makefile:22`).
- No flag for a sample of settings, one scale, a time cap or another fold. Knobs in files: `plan.probe_fold`, `dev` flags in `run_order`, Tier flags in the YAMLs (`project.yaml`). `run_jobs` has `max_seconds` (`runner.py:287`) but `probe_contest` does not pass it (`plan.py:190`).
- It resumes: a rerun skips every probe job that already has an ok row (`runner.py:334`), so stopping it costs only the unfinished job.

## 4. Where the 8 hours come from
- Not measured and not an estimate of this attempt: `project.yaml:74-76` `time_budget_hours: stage1: 8, stage2: 6` is a **proposed budget** (docs/PLAN.md:1240, decision 3; the earlier plan estimated about 24 hours for full-scale Tier 1, PLAN.md:1217). `results/_plan.json` does not exist, so no estimate has been printed yet.
- What the measured rows give so far (`plan.estimate_contest` on the stored probe rows, Tier 1, hours stage 1 / stage 2): gap 0.29 / 0.56, window 0.21 / 0.52, metric_detectors 0.00 / 3.30 (no dev scale: all Tier-1 settings at full scale), log_detectors 0.00 / 0.38, seq_detectors 0.00 / 0.18. That is already 5 h for five contests; the predictor (26 families), the ticket side and the knowledge graph are not measured yet.

## 5. The current attempt (plan.log is empty: it prints only when a contest is finished and at the end)
Measured, probe fold W36, stored rows of the attempt (85 of 236 jobs, 1 h 20 min after the start):
| contest, scale | jobs | seconds | note |
|---|---|---|---|
| gap dev / full | 1 / 1 | 43 / 101 | |
| window dev / full | 1 / 1 | 39 / 94 | |
| metric_detectors full | 14 | 1,168 | longest: deep_svdd 165 s |
| log_detectors full | 11 | 142 | |
| seq_detectors full | 2 | 25 | |
| fusion dev / full | 9 / 9 | 0.3 / 0.7 | all 18 not ok: no detector scores |
| predictor dev | 34 | 1,795 | longest: logistic_regression 298 s, adaboost 278 s, rbf_svm 259 s, stacking_ensemble 209 s, bagging 179 s |
| predictor full | 2 of 34 | 12 | job 3 had run more than 20 minutes at 99% of one core, 9 GB, when last looked at |
The predictor dominates: its full scale has 440,000 training rows against 181,000 at dev (2.4 times), so its remaining 32 jobs may take about 2 to 3 hours. Remaining after it: addons, learning_curve, a_plus_b (fast failures), calibration, lists, macs, extras, label, fix, issue_type, vectordb, retrieval, duplicates, kg.

## 6. Can `make run` work without the plan file?
Yes. `run_all.run` (`src/ew/orchestrate/run_all.py:56`) calls `steps.run_one(name, "run", tier=t, log=log)`; the only plan output it reads is the optional `results/_trim.json` (`plan.apply_trim`, `plan.py:201-207`: no file, no change). Nothing reads `results/_plan.json`. But `make run` sets **no per-contest time limit** (`max_seconds` is None all the way down; the engine supports it, `runner.py:287`); the only stops are the disk floor and the resume rule (a stored ok job is skipped). So without a plan there is no budget check and no trimming; the minimum content of a plan file is none.

## Recommendation
(a) Let the plan finish. Its rows are real result rows that `make run` reuses (for the probed settings at W36), and a stop costs little, because a rerun resumes (`python -m ew plan` skips finished probe jobs). The cost is about 2 to 3 more hours, mostly the predictor at full scale. Its blind spots (fusion, A+B, calibration, lists) need a hand estimate afterwards from the detector and predictor timings.
