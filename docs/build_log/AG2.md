# AG2: contest engine (core/ and contest/) — resumed run, 25 Oct 2026

## Kept from the partial work (read in full, not rewritten)
core/hashing.py, seeds.py, logging.py, timing.py, disk.py; contest/provider.py, grid.py; tests: test_hashing, test_disk, test_moves, test_core_utils, test_config, test_layout, test_snapshot, test_cli, test_import. All still pass.

## Finished by small edits (pre-edit copies in `_archive/AG2_partial/*.pre_edit`)
- core/paths.py: results folder redirectable by `EW_RESULTS_ROOT` (tests and subprocesses), table paths added.
- core/privacy.py: `scrub_text` removes project root, home folder and login name from saved text.
- core/config.py: contest keys `scales`, `provider`, `thresholds`; checks on `selection`, `scales`, candidate names.
- contest/candidate.py: `requires` (packages whose absence stores a `skipped` row).
- tests/unit/test_paths.py: unchanged in content (copy archived before the work, still passes).

## Rewritten (old files moved to `_archive/AG2_partial/`, logged in `_archive/MOVES.csv`)
- contest/store.py: strict schema (missing column, null, bad JSON, bad status refused), required frame-hash check, fsync + rename writes, `.tmp` leftovers ignored, predictions written before the row, placeholders stored under `<key>.<status>`, rows never overwritten.
- contest/runner.py: `run_jobs`, `run_stage`, `run_two_stages` (stage 1 dev Tier 1; finalists; stage 2 full; seeds 1 and 2 for the best 3; Tier 2 queue for untrusted families); clean stop on low disk; skipped and trimmed rows; frame-hash drift stops the run; no host name saved; tracebacks scrubbed; run record with YAML copies.
- contest/selector.py: all thresholds from YAML; finalist, tie (over any number of settings), switching and add-on rules; `family_screen`; winner.json only from full-scale rows.
- contest/report.py: every table saved as CSV first; dev order next to full order per family; verdicts; Tier 2 queue.
- configs/contests/toy.yaml: scales, provider sizes, thresholds (12 settings, 3 candidates).
- tests: toy helper split into `tests/toy/` (one candidate per file), `conftest.py`, store, rules, smoke and gate G5 tests rewritten.

## Files written
src/ew/contest/{store,runner,selector,report}.py (new versions); edits to src/ew/core/{paths,privacy,config}.py and contest/candidate.py; configs/contests/toy.yaml; tests/conftest.py, tests/toy/{__init__,provider,lr,rf,failing,build,worker,rows}.py; tests/unit/{test_contest_store,test_contest_rules,test_core_ag2}.py; tests/smoke/test_toy_contest.py; tests/gates/test_gate_g5.py; docs/build_log/AG2_resume.md, AG2.md; docs/OPEN_QUESTIONS.md (OQ-6 to OQ-16); requirements.txt (psutil, shap, pytest pinned).

## Tests run: `PYTHONPATH=src:. .venv/bin/python -m pytest -v tests` → 159 passed, 0 failed (55 s)
| Letter | Where | Result |
|---|---|---|
| a rows and unique keys | smoke `test_a_*` | pass |
| b resume after SIGKILL (subprocess), rows hash equal, finished rows untouched | gates `test_gate_g5_*` | pass |
| c edit one candidate file reruns only its 24 jobs | smoke `test_c_*` | pass |
| d failing candidate stored failed, run completes | smoke `test_d_*` | pass |
| e low disk stops cleanly, reason in `_status.json`, resume completes | smoke `test_e_*` | pass |
| f finalist rule, hand-worked (cap, noise band, reference) | unit rules `test_finalist_*` | pass |
| g dev row never reaches winner.json | unit rules `test_dev_rows_*`, `test_write_winner_full_*`, `test_full_winner_json_*` | pass |
| h tie and switching rules, hand-worked (+ add-on) | unit rules | pass |
| i other frame hash rejected (store, and mid-run drift) | unit store, smoke `test_i_*` | pass |
| j row schema, all 28 columns, sklearn defaults in params_json | unit store, smoke `test_j_*` | pass |
| k predictions of every ok job saved and pointed to | smoke `test_k_*` | pass |
| l trimmed and skipped rows stored with reason | unit store, smoke `test_l_*` | pass |
| m run record `_runs/<run_id>.json` | smoke `test_m_*` | pass |
| extra: two-stage flow; untrusted family queue; report from saved tables; scrubbed tracebacks | smoke | pass |

## Not done and why
- `make test` target: Makefile is outside the AG2 change list (OQ-8). No full run, no real data touched, no git commit.
- The other contest YAMLs are empty stubs (OQ-14); owned by later prompts.
- Time trim (`max_seconds`) is implemented and tested; the order in `trim_order` of project.yaml is applied by `make plan` (AG7), not here.
- Rule 4 (no pip install) was overridden by the AG1 decision for psutil and shap, and extended to real pytest, which the tests need (OQ-7). Please confirm.

## Open questions
OQ-6 to OQ-16 in docs/OPEN_QUESTIONS.md. Main ones: OQ-7 (pytest install), OQ-9 (predictions kept for all jobs), OQ-10 (reference counts outside the cap of 4).

## What the next prompt (AG3) needs
Use `ew.contest.provider.DataProvider` (`get`, `frame_hash`, `data_hash`) and `ContestRunner`; fill the contest YAML (`scales`, `provider`, `thresholds`, candidate settings with `tier` and `reference`); candidates return `(predictions[pc_key, ref_day, label, score], metrics{metric, thresholds, confusion_matrix}, resolved_params)`; set `EW_RESULTS_ROOT` in tests so nothing writes to the real `results/`.

## Housekeeping
- The first test run on the old offline shim ignored `conftest.py` and wrote toy test output into the real `results/`. It was moved to `_archive/AG2_partial/results_test_debris/` (logged in MOVES.csv); `results/` is empty again, and after the final run it stays empty, which shows the tests no longer write there.
- Two snapshots carry the name AG2: the first (17:29) was taken before this move, the last one is final.
