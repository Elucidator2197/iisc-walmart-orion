"""ROUNDS step 7: the round code changes no code hash, config hash or job key of any setting of any contest, and a plain `make run` plans what it planned before.
The hashes before were computed at step 1 (results/_runs/hash_before.json, results/_runs/plain_plan_before.json) with docs/build_log/scripts/hash_snapshot.py and plain_plan.py."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "results" / "_runs"
# STEP 3C: results/_runs/hash_before.json, hash_after.json and plain_plan_before.json were written again after the readiness check (the earlier files are in _archive/STEP3C/): STEP 3B and 3C
# edited the YAMLs and candidate code of fix_classifier, log_detectors and addons, the frame code (ew/cases/folds.py) and added ticket_triage, so no stored row of the earlier code is current.
# From here the reference is the state at the end of STEP 3C: every hash and job key of every contest must stay exactly as it is until the user changes them on purpose and writes the reference again.
EDITED_IN_3B: set = set()
ADDED_IN_3B: set = set()
# 28 Oct 2026 (round 2, step 0): the housekeeping edit of weeks.locked_test (W40-W41 -> W37-W41) is part of every config hash, so hash_before.json and hash_after.json were written again on purpose
# with the registered Issue B contests in them (the copies of STEP 3C are in _archive/configs_old/*_2026-10-28_before_round2_step0). From here every hash and job key must stay as it is.
OWN_PLAN = ("issue_b", "issue_b2")
# round 2, step 0 edited src/ew/orchestrate/plan.py on purpose (make plan stores no probe job for the two Issue B contests: they have their own plan); sha256 of the file after that edit
PLAN_PY_AFTER_ROUND2_STEP0 = "84599a9b25d8428cd8f0ee26b162bbb84fd1f3c516e2638ba4535fc0ff84dcac"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "docs" / "build_log" / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def before():
    p = RUNS / "hash_before.json"
    assert p.is_file(), "results/_runs/hash_before.json (ROUNDS step 1) is missing"
    return json.loads(p.read_text())


def test_every_hash_and_job_key_is_the_one_taken_before_the_round_code(before):
    now = load_script("hash_snapshot").snapshot()
    assert set(now["contests"]) == set(before["contests"]) | ADDED_IN_3B
    problems = []
    for name, b in before["contests"].items():
        n = now["contests"][name]
        if name in EDITED_IN_3B:
            assert n["config_hash"] != b["config_hash"], f"{name} was edited in STEP 3B: its config hash must have changed (stale rows)"
            continue
        if n["config_hash"] != b["config_hash"]:
            problems.append(f"{name}: config hash")
        if n["code_hash"] != b["code_hash"]:
            problems.append(f"{name}: code hash")
        if name in OWN_PLAN:                                           # their frame hash is read from results/<contest>/frame, which a test root does not have: config and code hashes only
            continue
        for scale, kb in b["job_keys"].items():
            if n["job_keys"][scale]["sha256"] != kb["sha256"] or n["job_keys"][scale]["count"] != kb["count"]:
                problems.append(f"{name} {scale}: job keys")
    assert not problems, problems


def test_the_saved_after_file_equals_the_before_file_when_it_exists(before):
    p = RUNS / "hash_after.json"
    if not p.is_file():
        pytest.skip("results/_runs/hash_after.json is written by docs/build_log/scripts/hash_snapshot.py at the end of the build")
    after = json.loads(p.read_text())
    for name, b in before["contests"].items():
        if name in EDITED_IN_3B:
            continue
        assert after["contests"][name]["config_hash"] == b["config_hash"] and after["contests"][name]["code_hash"] == b["code_hash"], name
        if name in OWN_PLAN:
            continue
        for scale, kb in b["job_keys"].items():
            assert after["contests"][name]["job_keys"][scale]["sha256"] == kb["sha256"], (name, scale)


def test_make_run_without_a_flag_plans_the_same_jobs_as_before():
    before = json.loads((RUNS / "plain_plan_before.json").read_text())
    now = json.loads(json.dumps(load_script("plain_plan").plan(), default=str))
    now["schedule"] = {t: [x for x in steps if x[0] not in OWN_PLAN] for t, steps in now["schedule"].items()}            # the two Issue B contests are new; every other step is what it was
    now["expected"] = {k: v for k, v in now["expected"].items() if k.split("|")[0] not in OWN_PLAN}
    assert now["schedule"] == before["schedule"]
    assert now["expected"] == before["expected"]
    plan_py = "src/ew/orchestrate/plan.py"
    assert now["recipe_files"].pop(plan_py) == PLAN_PY_AFTER_ROUND2_STEP0
    before["recipe_files"].pop(plan_py)
    assert now["recipe_files"] == before["recipe_files"]            # run_all.py (the plain path) is byte for byte what it was


def test_a_flag_on_run_without_a_stage_is_refused(capsys, monkeypatch):
    import sys
    from ew import __main__ as m
    monkeypatch.setattr(sys, "argv", ["ew", "run", "--folds", "W37"])
    with pytest.raises(SystemExit) as e:
        m.main()
    assert e.value.code == 2 and "need --stage" in capsys.readouterr().err
