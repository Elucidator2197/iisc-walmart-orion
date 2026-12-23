# AG2 resume status (25 Oct 2026)

Snapshot taken: `_snapshots/2026-10-25_1706_AG2_partial` (71 files).

**Limit of this table:** the AG2 prompt text was not in the resume message, so its file list and 11 rules were not available. The table lists what exists in `src/ew/core`, `src/ew/contest` and `tests`, judged against PLAN.md section 12 (AG2 row: core/ and contest/, G5 resume test on a toy contest, code hash, dev and full scale, finalist rule). It must be checked against the real AG2 list.

| File | State |
|---|---|
| core/paths, config, disk, moves, hashing, seeds, timing, privacy, logging | present, compiles, covered by unit tests (looks complete) |
| contest/candidate, grid, provider, runner, store, selector, report | present, compiles; only NotImplementedError are abstract methods (candidate.py:62, provider.py:26,31) |
| contest/__init__, core/__init__ | present, empty (normal) |
| tests/unit: disk, moves, config, contest_rules, paths, core_utils, hashing, contest_store | present, pass |
| tests/smoke/test_toy_contest.py, tests/gates/test_gate_g5.py, tests/toy_helper.py | present, pass |
| Makefile `test` target | missing (tests run via `.venv/bin/python -m pytest`) |
| tests j to m | unknown: names not available |

## Tests
`pytest -q`: 90 passed, 0 failed (44.65 s). `make test` does not exist.

## Environment (AG1 decisions)
- psutil 7.2.2 installed, shap 0.54.1 installed; both appended to requirements.txt.
- .git left in place, no commits.
