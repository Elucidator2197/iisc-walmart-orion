# AG8 build log: freeze, locked test, report, documents

AG8 started by writing the probe-row audit (decision 1) and confirming decision 2 before anything was built. The numbers below come from the saved files named beside them
(`docs/build_log/AG8_counts/`, written by `python -m ew.orchestrate.probe_checks`; console lines in `docs/build_log/AG8_counts/console/probe_checks.txt`).

## Decision 1: the probe-row audit
`results/eda/probe_rows_audit.csv` lists every stored row the accidental full-data probe (`make plan`, run ids `<contest>_plan_probe_<time>`, stage 0, seed 0, fold W36) created:
contest, scale, fold, status, run_id, code hash, config hash, frame hash (and key, candidate, seed, stage, tier, start, finish, seconds, reason). It has 50 rows; nothing was deleted
or moved. The per-contest counts are in `docs/build_log/AG8_counts/probe_rows_summary.csv` (gap 2, window 2, metric_detectors 6, log_detectors 5, seq_detectors 2, fusion 16 (failed),
predictor 17). The file was written with `python -m ew probe-audit`, which refuses to overwrite an existing file.

## Decision 2: the four confirmations (all four hold; nothing stopped)
| | claim | result | evidence |
|---|---|---|---|
| a | no row, prediction file or score file belongs to W40-W43 | **true**: 608 stored rows in the 21 contests that have rows, none with a fold of W40-W43; every `ref_day` and `opened_at` value in every prediction file, score file, feature file and G3 reproduction file is before 2026-09-28 (the Monday of W40); the freeze marker does not exist | `AG8_counts/locked_weeks_check.csv` (0 in the column `in_locked_or_live` on every line) |
| b | every row carries the code, config and frame hash it was run with, and the selector rejects rows whose hashes do not match | **true** after this task: 0 missing hash values in 608 rows (`AG8_counts/hash_columns_check.csv`). The second half was NOT true before AG8: the selector only looked at `status`. It now rejects them (below) | `tests/unit/test_row_hashes.py` |
| c | a failed or skipped row never counts; a later ok run of the same job counts instead | **true** after this task. Before: a failed row was stored under the job key itself, so the next run took the job for done and never retried it (the 16 failed fusion rows would have blocked the real fusion jobs of the same setting, fold and seed). Now every non-ok row is stored beside the job key and only an ok row makes a job done | `tests/unit/test_row_hashes.py` |
| d | the 16 failed fusion rows (no detector score files) are listed with their error message | **listed**: 8 at dev scale and 8 at full scale, candidates average, calibrated_average, geometric_mean, logistic, maximum, noisy_or, rank_average, weighted_rank_average; fold W36. Error of all 16: `FileNotFoundError: <root>/data/features/detector_scores/ranking.json is missing: the detector contests (AG5) write the detector scores and their ranking` | `AG8_counts/probe_failed_rows.csv` |

What changed in the engine to make b and c true (all in `src/ew/contest/`, `src/ew/core/hashing.py`):
- `config_hash` is now a narrow hash (`hashing.config_hash`): `configs/project.yaml` without the keys listed in `config_hash_ignore` (paths, run order, budgets, selection rules, plan) and the contest YAML without its Tier flags. It is part of the job key, together with the code hash and the frame hash, so a job run with other code, settings or frame is another job: it is run, and its row is not taken for the old one.
- `ew/contest/current.py`: a row counts when its status is ok and its code, config and frame hash are the current ones. `ContestRunner.current()` builds them; `selector.setting_table` and `build_winner` take `current` and ignore any other row; `ResultStore.compact()` (the table of `rows.parquet` and of every status count) leaves stale rows out (they stay in `_rows/`, nothing is deleted); the contest report counts failed, skipped and trimmed rows only in the status table and states how many rows of other hashes it did not use.
- `ResultStore`: failed rows are stored as `<key>.failed` (a second failed attempt as `<key>.failed.2`, and so on); `has_ok(key)`; the runner re-runs a job without an ok row, but not twice in the same run.
- `run_jobs(..., folds=...)`: the probe passes its fold instead of editing the contest settings, so a probe job has the same key as the same job of `make run`.
- Existing test changed: `tests/smoke/test_toy_contest.py::test_c_editing_one_candidate_reruns_only_its_jobs` expected the 8 failed jobs of the toy failing candidate to be resumed; they are now tried again (and saved as new failed rows), as decision 2c requires.

Disclosure: one console capture of the probe checks was written to a file outside the project root by mistake (`/tmp/ag8_probe_checks.txt`, one line per check, no names). It was not deleted (rule 3). Later captures went to `docs/build_log/AG8_counts/console/`.

## Kept from the partial work (read in full first)
All freeze, locked-score, variants, serving, report, docs and privacy-scan modules and their configs and tests listed in `AG8_resume.md` were kept as they were.

## Finished or rewritten after the resume
- `ew/predictor/saved.py`: `frame_hash(scale)` follows the scale asked (cause: all smoke rows of calibration and lists counted as stale; fixed).
- `ew/freeze/g6.py` + `configs/freeze.yaml`: "not judged" contests pass below the full scale (macs on the 1% slice); full scale unchanged.
- `ew/report`: new table rule `record` for `status_counts`; two tests updated.
- `ew/evaluation/privacy_scan.py`: plain words with underscores no longer count as identifiers (OQ-65).
- `tests/gates/test_gate_g6_freeze.py`: A needs no better-than-chance score on 1% smoke rows.
- Generated: `docs/STUDIES.md` (22 contests, all "not run": no full run exists), `docs/DATA_CATALOG.md` (29 tables, 790 columns, 96 locked-week files not opened), their CSVs; privacy scan outputs in `reports/`.

## Results
G6 passes on smoke winners (freeze fits A, B, A+B on a temporary root, second freeze refused). G7 passes on smoke results (smoke numbers do not enter full-scale tables). Index study: neither hnswlib nor faiss is installed, so "not measured". No real freeze, no `score-locked`, no `make report`/`make plan`/`make run` was run on the real folders; `make smoke` was re-run.

## Not done / open
- `docs/RESULTS.md` and report figures/tables on real results: need the full run (user). OQ-58 lists what is missing.
- Privacy scan on reports/ and docs/ finds older files with identifiers or the login name: OQ-64 (not changed). OQ-65: weaker plain-word rule.
- Next: user runs `make plan`/`make run`, then `make report`, `python -m ew freeze`, `python -m ew score-locked`.
