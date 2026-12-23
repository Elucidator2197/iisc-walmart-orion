# AG2 resume status (25 Oct 2026)

Snapshot of the partial state: `_snapshots/2026-10-25_1706_AG2_partial`.
Audit method: every file read in full. `make test` does not exist (no Makefile target); `pytest -q` gave 90 passed / 0 failed on the partial code.
The earlier provisional version of this file is in `_archive/AG2_partial/AG2_resume_provisional.md`.

## Files and state (against the AG2 prompt)

| File | State | Finding |
|---|---|---|
| core/config.py | present, incomplete | no contest `scales`/`provider` keys, no check of settings, `selection` block unchecked |
| core/paths.py | present, incomplete | cannot be redirected for tests/subprocesses except by monkeypatching functions |
| core/hashing.py | present, complete | keep |
| core/seeds.py, logging.py | present, complete | keep |
| core/timing.py | present, complete | keep |
| core/privacy.py | present, incomplete | no scrubber for user name / home path (tracebacks would save them, rule 5) |
| core/disk.py | present, complete | keep |
| contest/candidate.py | present, incomplete | no way to declare required packages (needed for `skipped`, test l) |
| contest/provider.py | present, complete | keep |
| contest/grid.py | present, complete | keep |
| contest/store.py | present, incomplete | `*.tmp.json` leftovers are read as parts; frame-hash check optional; no null/JSON/prediction checks; trimmed/skipped rows would block a later real run |
| contest/runner.py | present, incomplete | one stage only; no two-stage flow, finalists, extra seeds or Tier 2 queue; missing candidates silently dropped (no skipped/trimmed rows); disk breach raises instead of stopping cleanly; saves host name (`platform.node()`); reference flag guessed from params; tracebacks unscrubbed; run record has no YAML copies |
| contest/selector.py | present, incomplete | thresholds typed in code (rule 8); reference detection broken; tie rule only compares top two; winner.json not guarded against dev rows |
| contest/report.py | present, incomplete | shows only first place, not dev order next to full order; tables not saved as CSV; no Tier 2 queue |
| configs/contests/toy.yaml | present, incomplete | no scales, provider sizes, metric thresholds |
| tests/toy_helper.py | present, incomplete | three candidates in one file (test c cannot isolate one), hard-coded confusion matrix, dataset sizes typed in code, uses function monkeypatching |
| tests/unit: config, paths, hashing, disk, moves, core_utils | present, complete | keep |
| tests/unit/test_contest_store.py | present, incomplete | covers i, j, l, k only on hand-made rows |
| tests/unit/test_contest_rules.py | present, incomplete | f too weak (no reference/cap case), h only top two |
| tests/smoke/test_toy_contest.py, tests/gates/test_gate_g5.py | present, incomplete | G5 uses multiprocessing not a subprocess; uses the word "baseline"; no stage-flow, trim/skip or rows-hash-of-kept-rows checks |
| tests conftest.py | missing | |
| Makefile `test` target | missing; Makefile is outside the AG2 change list, so not added (see OQ-8) | |

## Tests (partial code)
`pytest -q`: 90 passed, 0 failed. By AG2 letter: a, b, d, e, i partly covered; c weak; f weak; g partly; h partly; j, k, l covered only on hand-made rows; m partly (host name saved, YAML text not copied).

## Environment
psutil 7.2.2 and shap 0.54.1 installed (pip allowed it) and added to requirements.txt. `.git` untouched.
