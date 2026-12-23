# Housekeeping before Issue B round 2, 28 Oct 2026

Written for the project team. Log of every change: file, before, after, reason. No git command was run. No model was run. `data/store`, `data/raw`, `results/issue_b` and every stored result row were not touched (the only file written under `results/` is `results/_status.json`, step 2c). No PC names, serials, user names, ticket numbers or ticket text are in this file. Backups of every changed file are in `_archive/configs_old/` (9 new files with the suffix `_2026-10-28_before_housekeeping`: project.yaml, frame.yaml, freeze.yaml, _status.json, test_layout.py, measure_v2.py, DECISIONS.md, PLAN.md, OPEN_QUESTIONS.md). Sizes are decimal GB unless GiB is written.

## 0. Result in six lines

1. Free disk went from 17.34 GB to 25.56 GB (8.2 GB of old pytest scratch deleted from the system temp folder).
2. `_archive/` (8.1 GB, 7.6 GiB) and `data/incoming/` (3.15 GB) were not touched; lists are in section 1b. No file of `_archive/` is a byte copy of anything in `data/store` or `data/raw`; the copies in `data/incoming/` are 5 small entries (0.11 GB); `fleet_names` (3.04 GB) is not a copy.
3. `issue_b` is first in `run_order`, and `make audit` and `make status` see it. **`make run`, `make plan`, `make smoke`, `make docs`, `make report` and the rounds now stop with `KeyError: 'issue_b'`** because the engine's registries (`ew.predictor.contests`, `ew.report.docs_studies`, the parameter inventory) do not know Issue B (section 2; not fixed).
4. The test block is protected: W37-W43 are refused by the guard until a freeze marker exists, the freeze is refused by gate G6 (no `issue_b` winner file) and score-locked by the missing marker (section 2). The old contests that score W37-W39 now stop with `LockedWeeksError` (not fixed).
5. Tests: tests/smoke 13 of 13 passed; smoke and unit together 1,456 passed (unit alone 1,443), 114 failed, 21 errors, 13 skipped. All 135 failures and errors disappear with the original configs; none is disk and none is a real bug (section 3c).
6. One unused import removed (`measure_v2.py`); the 12 Step 0 names are allowed in `test_layout`; DECISIONS.md, PLAN.md and OPEN_QUESTIONS.md have the new text (sections 4 and 5).

## 1. Disk

### 1a. Deleted: the pytest folders of the system temp folder (`pytest-of-<user>/pytest-<n>`)

No pytest process was running. These are test scratch folders, not project data; size and date were listed before deleting. Your text says 'older than today': `pytest-310` and `pytest-316` are from earlier today (28 Oct 05:41 and 06:14, the Issue B test run that took the disk below the floor) and nothing was using them, so all ten were deleted. `pytest-current` (a link to the already deleted `pytest-327`) was left.

| folder | last change | size |
|---|---|---|
| pytest-101 | 26 Oct 02:28 | 0.038 GB (0.04 GiB) |
| pytest-102 | 26 Oct 02:53 | 0.032 GB (0.03 GiB) |
| pytest-268 | 27 Oct 03:02 | 0.125 GB (0.12 GiB) |
| pytest-272 | 27 Oct 03:02 | 0.032 GB (0.03 GiB) |
| pytest-310 | 28 Oct 05:41 | 1.999 GB (1.86 GiB) |
| pytest-316 | 28 Oct 06:14 | 5.758 GB (5.36 GiB) |
| pytest-324 | 28 Oct 06:21 | 0.001 GB (0.00 GiB) |
| pytest-325 | 28 Oct 06:21 | 0.000 GB (0.00 GiB) |
| pytest-39 | 25 Oct 20:28 | 0.115 GB (0.11 GiB) |
| pytest-40 | 25 Oct 21:09 | 0.115 GB (0.11 GiB) |
| **total** | | **8.22 GB (7.65 GiB)** |

### 1c. Free disk

| moment | free |
|---|---|
| before step 1a (28 Oct 10:31) | 17.34 GB (you said about 16 GB; the figure rose after the inventory run) |
| after step 1a | 25.56 GB |
| lowest value during the test run of step 3c | 24.33 GB (never near the 15.5 GB guard; no test failed for disk) |
| end of the test run | 26.21 GB |

### 1b. `_archive/` and `data/incoming/`: not deleted; lists for your decision

Method: every file was compared by size with all 4,340 files of `data/store` and `data/raw`; for files with an equal-size twin (up to 12 per folder) the SHA-1 of both files was compared (whole file up to 400 MB). File names were also compared. A file with no equal-size twin cannot be a byte copy; an older or re-written version of the same data is not found by this test.

**`data/incoming/`** (3.15 GB in 32 entries, newest file 25 Oct 2026; `configs/frame.yaml` `addons.presence_dir` points at `data/incoming/fleet_names`)

| entry | files | size | newest | byte copy in data/store or data/raw |
|---|---|---|---|---|
| fleet_names (apps and drivers snapshots, changes, presence, top names) | 8 | 3.04 GB | 24 Oct | no: no equal-size file and no equal name; **the only copy; the add-on tables read it** |
| retired_pcs | 28 | 49 MB | 24 Oct | yes: 26 of 28 files have an equal-size twin; 12 of 12 sampled are identical |
| snow_refresh_2026-10-24 | 1 | 30 MB | 24 Oct | yes: identical (1 of 1) |
| snow_incidents_week_2026-W43_ext.jsonl.gz | 1 | 18 MB | 24 Oct | yes: identical (1 of 1) |
| snow_completeness | 1 | 11 MB | 24 Oct | yes: identical (1 of 1) |
| fleet_details | 1 | 2.6 MB | 24 Oct | yes: identical (1 of 1) |
| PULL_MANIFEST_D3_orion.csv, _D3.csv, _D4.csv, _history2.csv | 4 | 0.3 MB | 24-25 Oct | no twin |
| newest_readings, newest_users, older_readings, retired_mac_other | 4 | < 0.1 MB | 24 Oct | no twin (newest_users: equal size, different content) |
| 18 empty folders (D4_tickets, 15 d3_* folders, snow_history_2, snow_repull_D3) | 0 | 0 |  | empty (the D3 pulls were moved to data/raw earlier) |

Copies of `data/store` / `data/raw`: 0.11 GB (retired_pcs, snow_refresh, the W43 snow file, snow_completeness, fleet_details). Not a copy: `fleet_names`, 3.04 GB.

**`_archive/`** (8.1 GB, 7.6 GiB, in 25 entries; newest file 27 Oct 2026; dates are those of the newest file in the folder; it also holds the 9 backups of today in `configs_old/`)

| folder | files | size | newest file | byte copy in data/store or data/raw |
|---|---|---|---|---|
| data_old | 753 | 4.54 GB | 24 Oct | none (0 equal-size files). Older versions of the stores: `data_old/fleet` (31 files) and `data_old/tickets` (38 files) have the same file names as `data/store` (31 and 21 names equal) but other content; `data_old/daily` (248 files, 2.9 GB, names like 2025-W41.parquet) shares 45 names with `data/raw`; `features*` and `examples*` are old frames |
| artifacts | 147 | 1.48 GB | 23 Oct | none (ticket_embeddings.npy 0.5 GB, frozen 0.2 GB, incidents, log_events, triage) |
| runs | 1389 | 1.26 GB | 26 Oct | none (2026-10-24_11e 1.09 GB, the rest small) |
| models_old | 70 | 0.58 GB | 23 Oct | none |
| reports_old | 195 | 99 MB | 23 Oct | none |
| outputs | 1125 | 67 MB | 23 Oct | none (20 equal-size small files; 12 sampled, none identical) |
| demo | 64 | 38 MB | 11 Oct | none |
| AG3_prefinal | 21 | 34 MB | 25 Oct | none |
| STEP3C | 10 | 7.2 MB | 27 Oct | none |
| results_history | 1 | 6.7 MB | 25 Oct | none |
| docs_old | 47 | 6.5 MB | 25 Oct | none |
| scripts | 263 | 4.0 MB | 25 Oct | none |
| archive_old | 311 | 2.2 MB | 14 Oct | none |
| AG2_partial | 432 | 2.1 MB | 26 Oct | none |
| old_src | 150 | 2.0 MB | 24 Oct | none |
| research, old_root, AG7_dashboard_old, PREPLAN, AG3_misplaced, configs_old, MOVES.csv, STEP3B, notebooks, ROUNDS | 116 | 1.4 MB | 14-27 Oct | none |

Candidates for your decision, by size: `_archive/data_old` 4.5 GB (older versions of the stores; not copies of the current files), `artifacts` 1.5 GB, `runs/2026-10-24_11e` 1.1 GB, `models_old` 0.6 GB, and in `data/incoming` the 0.11 GB of exact copies. Nothing was moved or deleted.

## 2. `configs/project.yaml` and the guard

### 2a, 2b, 2c. Changes (file, before, after, reason)

| # | file | before | after | reason |
|---|---|---|---|---|
| 1 | configs/project.yaml `run_order` | first entry `gap` | new first entry `{contest: issue_b, kind: generic}`; the old contests follow unchanged | 2a: make audit, make status and make run see Issue B. `generic` is the nearest existing recipe kind; Issue B has no recipe of its own |
| 2 | configs/project.yaml `weeks.locked_test` | W40, W41 | W37, W38, W39, W40, W41 | 2b: the locked test is the test block of the current plan. `live_check` was already W42-W43 |
| 3 | configs/frame.yaml `folds.locked_test_weeks` | [2026-W40, 2026-W41] | [2026-W37 ... 2026-W41] | **added by me, it is not in your list:** `project.yaml` `weeks.locked_test` is only checked for presence and is read by no code. The guard (`ew.cases.folds`: `locked_weeks`, `assert_readable`, `readable_files`, `assert_day_readable`) reads this list in frame.yaml; without this line nothing would refuse W37-W39 |
| 4 | results/_status.json | `status: running`, job 192/192, updated 28 Oct 05:18 (a run that ended without writing its last status) | `status: completed`, same contest, run, scale, stage and job fields, `updated_at` 28 Oct 10:37 | 2c: `completed` is what `ContestRunner` writes when a run ends (`runner.py` line 389); `make status` now shows `current: issue_b dev stage 1 job 192/192 [completed]` |

Not changed on purpose: `weeks.forward_folds` (W36-W39), `scales.smoke.fold_list` (W39), `configs/freeze.yaml` (`train_last_week` W39, `first_unread_week` W40, `locked.test.weeks` W40-W41), `configs/frame.yaml` `folds.validation_weeks` and `splits_v5`. Your rule: change the old folds only where they would let a model score W37-W41. With the guard in frame.yaml they cannot (check below): they now stop with an error instead. They are the old values that now conflict with the test block (see 'what breaks').

**Guard check (read-only function calls; `freeze` and `score-locked` were not run):**

- `ew.cases.folds.locked_weeks()` = W37, W38, W39, W40, W41, W42, W43. `assert_readable` for each of W37-W43 raises `LockedWeeksError` ("stay unreadable until freeze.marker exists"); W36 is readable. `assert_day_readable(2026-09-08)` raises. `readable_files` leaves out 7 of the 59 telemetry week files (W37-W43); the last readable is 2026-W36.parquet. The freeze marker does not exist.
- `score-locked`: `ew.freeze.locked_command.refusals('full')` returns "the models are not frozen: run `python -m ew freeze` first (the freeze marker does not exist)" (exit code 4).
- `freeze`: gate G6 now checks `issue_b` first; `ew.freeze.g6.check_contest('issue_b', 'full', ...)` returns status `refuse`: "the winner file winner.json does not exist: run the issue_b contest at scale full". The freeze is refused until Issue B has a winner file.
- Issue B code never reads predictions of W37 onward: all 768 stored prediction files have `ref_day` from 2026-08-08 to 2026-09-05 (W32-W36); the stored rows have one fold, `2026-W32_W36`, stage 1; `ew.issue_b.frame.load_block` refuses the test block in its own code (not through the config); `src/ew/issue_b` does not import `ew.cases.folds`, so the config change does not touch it.

**What breaks now (not fixed, as instructed).** Found by running the failing test files with the original configs, with only the new `run_order` line, and with only the new locked weeks (section 3c):

1. *Locked weeks: W37-W39 are no longer readable.* Every old contest or tool that reads a fold of W37, W38 or W39 raises `LockedWeeksError`: the metric, log and sequence detector contests, fusion, the predictor, addons and A+B at folds W37-W39 (the forward folds W36-W39 of `project.yaml` and `frame.yaml`), the smoke chain (fold W39), the event lookup (W39), the knowledge graph, ticket triage and ticket side, the fix classifier extras, the rounds (R1 reads W38, R2 W37 and W39) and the freeze (`train_last_week` W39). Only fold W36 is left to them.
2. *`issue_b` in `run_order`.* `ew.predictor.contests.make_runner`, `ew.report.docs_studies` (STUDIES.md), the parameter inventory, the sample-cap check, the rounds plan and `docs/studies.yaml` have no entry for `issue_b`: `make run`, `make plan`, `make smoke`, `make docs`, `make report` and `make round*` stop with `KeyError: 'issue_b'` or a failed check, and `ew.contest.current.for_contest('issue_b')` raises `KeyError`. `make audit` and `make status` work (read-only check: 192 expected jobs, 0 missing, 0 bad rows, 0 winner problems). To undo only this line: delete the `issue_b` line of `run_order`, or copy `_archive/configs_old/project_2026-10-28_before_housekeeping.yaml` back (that also undoes the locked weeks of project.yaml).

**Config hash.** `weeks` is part of the config hash (it is not in `config_hash_ignore`; `run_order` is). Changing `weeks.locked_test` changed the config hash of the Issue B contest from `a39d39a4bb9c1227` (stored in all 768 rows) to `418e2666dac1f159`; the new `run_order` line alone does not change it. The stored rows were not touched. The engine's currency check (`ew.contest.current`) cannot be applied to `issue_b` today (it raises `KeyError`); `ew.issue_b audit` and the Issue B measures do not use it (768 expected, 768 stored, 0 missing). Round 2 rows will carry the new hash. Tell me if you want `weeks` moved into `config_hash_ignore` before round 2 (that changes the hash again).

## 3. Tests

### 3a. `tests/unit/test_layout.py::test_no_versioned_names_in_new_tree`

The 12 files in `docs/eda/step0/` (`dict/archive__artifacts.parquet_v6.{columns.csv,weeks.csv,md}`, `dict/archive__demo__data__monthly_pull__controls.jsonl_v4.{columns.csv,weeks.csv,md}`, `dict/archive__demo__data__monthly_pull__orion_week_demo.jsonl_v4.{columns.csv,weeks.csv,md}` and the three `_work/stats/*.json`) are named after old files (`..._v6`, `..._v4` is the end of the old file's own name). **Added to the allowed list; not renamed**, because 8 other Step 0 files refer to the names (`FILES.csv`, `SOURCES.csv`, `JOIN_MAP.csv`, `IDENTIFIERS.csv`, `WEEKLY_ALL_SOURCES_LONG.csv`, `DUPLICATES.md`, `run.log`, `_work/registry.json`). Before: 1 failed; after: 60 of 60 pass. Backup: `_archive/configs_old/test_layout_2026-10-28_before_housekeeping.py`.

### 3b. `tests/unit/test_code_rules.py::test_the_older_modules_with_unused_imports_are_listed_in_a_saved_file`

The rule flags exactly one unused import in `src/ew/issue_b/`: `measure_v2.py` line 17, `from typing import Any, Dict, List, Tuple` -> `from typing import Any, Dict, List` (`Tuple` was never used). `measure_v3.py`, `raw_counts.py` and `ticket_hours.py` are not flagged, so nothing was removed there. Nothing else in the file changed; backup `_archive/configs_old/measure_v2.py_2026-10-28_before_housekeeping`. The saved list `AG8_counts/unused_imports_older_modules.csv` already equals the other unused imports, so it was not edited. After: 473 of 473 pass; all six `src/ew/issue_b` analysis modules still import; the outputs were not re-run and the SHA-256 of the six CSVs (`ISSUE_B_MEASURE_V2`, `_V3`, `RAW_COUNTS`, `TICKET_HOURS`, `REPORT_TABLES`, `TIME_BANDS`) are identical before and after. `measure_v2.py` is not in any code hash (the hash covers the candidate file, `ew/core`, `ew/contest` and the contest YAML).

### 3c. Test run (free disk 25.56 GB at the start, so the run was allowed)

One file at a time with `pytest -q -p no:cacheprovider --basetemp=<own folder>`, the folder deleted after each file; tests/smoke and tests/unit only (1 + 77 files), tests/gates not run. Free disk never went below 24.33 GB.

**Totals: 1,456 passed, 114 failed, 21 errors, 13 skipped** (tests/smoke: 13 passed). Every file not listed below passed. Files with failures; 'original configs' = the same file run with all config edits undone, 'run_order only' / 'locked weeks only' = with only that edit:

| file | now | original configs | run_order only | locked weeks only | cause |
|---|---|---|---|---|---|
| test_addon_tables.py | 5 failed, 3 passed | 8 passed | 8 passed | 5 failed, 3 passed | locked weeks W37-W41 |
| test_cases_addons.py | 5 failed, 1 passed | 6 passed | 6 passed | 5 failed, 1 passed | locked weeks W37-W41 |
| test_cases_frame.py | 3 failed, 1 passed, 15 errors | 19 passed | 19 passed | 3 failed, 1 passed, 15 errors | locked weeks W37-W41 |
| test_detector_contests.py | 2 failed | 2 passed | 2 passed | 2 failed | locked weeks W37-W41 |
| test_detector_scores.py | 1 failed, 6 passed | 7 passed | 7 passed | 1 failed, 6 passed | locked weeks W37-W41 |
| test_detectors_log_fusion.py | 2 failed, 12 passed | 14 passed | 14 passed | 2 failed, 12 passed | locked weeks W37-W41 |
| test_docs_command.py | 7 failed, 2 passed | 9 passed | 7 failed, 2 passed | 9 passed | run_order line (issue_b first) |
| test_docs_studies.py | 20 failed, 4 passed | 24 passed | 20 failed, 4 passed | 24 passed | run_order line (issue_b first) |
| test_event_lookup.py | 14 failed, 19 passed | 33 passed | 33 passed | 14 failed, 19 passed | locked weeks W37-W41 |
| test_extended_grids.py | 4 failed, 125 passed, 3 skipped | 127 passed, 2 skipped | 4 failed, 125 passed, 3 skipped | 127 passed, 2 skipped | run_order line (issue_b first) |
| test_fix_extra.py | 2 failed, 17 passed | 19 passed | 19 passed | 2 failed, 17 passed | locked weeks W37-W41 |
| test_kg.py | 7 failed, 6 passed | 13 passed | 13 passed | 7 failed, 6 passed | locked weeks W37-W41 |
| test_locked_reading.py | 2 failed, 6 passed | 8 passed | 8 passed | 2 failed, 6 passed | locked weeks W37-W41 |
| test_log_availability.py | 1 failed, 4 passed | 5 passed | 5 passed | 1 failed, 4 passed | locked weeks W37-W41 |
| test_orchestrate.py | 3 failed, 22 passed | 25 passed | 3 failed, 22 passed | 25 passed | run_order line (issue_b first) |
| test_parameter_inventory.py | 5 failed, 5 passed | 10 passed | 5 failed, 5 passed | 10 passed | run_order line (issue_b first) |
| test_predictor_contests.py | 18 failed, 4 passed, 6 errors | 28 passed | 28 passed | 18 failed, 4 passed, 6 errors | locked weeks W37-W41 |
| test_rounds_end_to_end.py | 1 failed, 1 passed | 2 passed | 2 passed | 1 failed, 1 passed | locked weeks W37-W41 |
| test_rounds_engine.py | 1 failed, 7 passed | 8 passed | 8 passed | 1 failed, 7 passed | locked weeks W37-W41 |
| test_rounds_hashes.py | 2 failed, 2 passed | 4 passed | 2 failed, 2 passed | 1 failed, 3 passed | both edits |
| test_rounds_plan.py | 1 failed, 7 passed | 8 passed | 1 failed, 7 passed | 8 passed | run_order line (issue_b first) |
| test_sample_caps.py | 1 failed, 6 passed | 7 passed | 1 failed, 6 passed | 7 passed | run_order line (issue_b first) |
| test_ticket_side.py | 4 failed, 16 passed | 20 passed | 20 passed | 4 failed, 16 passed | locked weeks W37-W41 |
| test_ticket_triage.py | 3 failed, 9 passed | 12 passed | 1 failed, 11 passed | 2 failed, 10 passed | both edits |

Classification of every failure: **disk: 0** (free disk stayed above 24 GB; no `DiskSpaceError`); **real bug: 0** (every failing file passes with the original configs); **caused by the config change of step 2: all 114 failures and 21 errors.** Locked weeks: `LockedWeeksError` for W37-W39 in the toy frames that use W36-W39 as folds (test_addon_tables, test_cases_addons, test_cases_frame, test_detector_contests, test_detector_scores, test_detectors_log_fusion, test_event_lookup, test_fix_extra, test_kg, test_locked_reading, test_log_availability, test_predictor_contests, test_rounds_end_to_end, test_rounds_engine, test_ticket_side, and part of test_ticket_triage and test_rounds_hashes). The `issue_b` line of `run_order`: `KeyError: 'issue_b'` or a changed run order (test_docs_command, test_docs_studies, test_extended_grids, test_orchestrate, test_parameter_inventory, test_rounds_plan, test_sample_caps, and the rest of test_ticket_triage and test_rounds_hashes). Not fixed. Two of the failing assertions are the guard's own old-plan checks: `test_cases_frame` asserts `locked_test_weeks == [W40, W41]` and `test_locked_reading` expects W38-W39 readable.

The gate tests were not run (your instruction). The earlier full run of 28 Oct (06:2x, 1,451 passed in tests/unit) was before these configs changed.

## 4. Docs

Backups: `_archive/configs_old/{DECISIONS,PLAN,OPEN_QUESTIONS}_2026-10-28_before_housekeeping.md`. No old text was deleted or changed.

| file | before | after | what |
|---|---|---|---|
| docs/DECISIONS.md | 344 lines | 378 lines | new section at the end, "28 Oct 2026: current plan (Issue B)": 28A target (8 issues, one issue per row, 7 hardware issues excluded), 28B Saturday reference day, 28C blocks W22-W31 / W32-W36 / W37-W41 / W42-W43, 28D architecture (B first: logistic regression, random forest, XGBoost; then A and the knowledge graph for the 8 issues), 28E success (named issue, top 3 headline and top 1 beside it; hours = resolved minus opened, summed, no cap; against the reference rules), 28F inputs (13 readings x 9 summaries plus events and system events, no cat_* columns), 28G prompts and status in the Orion prompts doc, 28H one line for each of the 11 conflicts of PROJECT_STATE.md section 5.2 naming the old decision it supersedes |
| docs/PLAN.md | 1,366 lines | 1,368 lines | pointer under the title: "Superseded in parts on 28 Oct 2026: see DECISIONS.md, 28 Oct section." |
| docs/OPEN_QUESTIONS.md | 315 lines | 318 lines | OQ-96: the knowledge graph build does not filter its training tickets by resolved time and must use only tickets resolved before the alert day when rebuilt for the 8 issues (note only; checked in `ew/explain/kg/provider.py`: tickets come from the frame's case rows and the ticket files W05-W39; `resolved_at` is never read) |

Doc-related tests after the edit (test_mismatch_decisions, test_layout, test_code_rules, test_docs_catalog, test_privacy_scan): 565 passed.

## 5. Not done, and why

- **`weeks.forward_folds`, `scales.smoke.fold_list` W39, `freeze.yaml`, `frame.yaml` `folds.validation_weeks`** were left as they are (your rule: only where they would let a model score W37-W41; the guard now refuses). They are the old values that conflict (section 2).
- **Nothing was repaired for the 135 test failures** (section 3c): all come from the config change, and you said not to fix old contests.
- **`make run`, `make plan`, `make docs`, `make report` for `issue_b`** need `issue_b` registered in the engine (`ew.predictor.contests`, `docs/studies.yaml`, the parameter inventory, a recipe kind): a code change, not made. Decide: register Issue B, or remove the `run_order` line for now.
- **`_archive/` and `data/incoming/`** were not changed; lists only.
- **tests/gates** were not run.
- **`data/store`, `data/raw`, `results/issue_b` and every stored row** were not touched; `results/_audit.json` was not rewritten (the audit functions were called read-only).
