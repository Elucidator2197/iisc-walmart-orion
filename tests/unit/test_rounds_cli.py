"""ROUNDS step 2 and 8: the flags of `ew run`, the `screen` command and what a round target prints before it starts. The recipes are replaced by a recorder: nothing trains."""

from __future__ import annotations

import json
import sys

import pytest

from ew import __main__ as m
from ew.core import config, paths
from ew.rounds import recipes, screen as SCR


def call(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["ew", *argv])
    with pytest.raises(SystemExit) as e:
        m.main()
    return e.value.code


@pytest.fixture()
def recorder(monkeypatch, temp_root):
    seen = []

    def fake(name, spec, log=print):
        seen.append((name, spec))
        return {"stopped": False}
    monkeypatch.setattr(recipes, "run_contest", fake)
    return seen


def test_round1_flags_reach_the_spec_and_the_plan_is_printed_first(monkeypatch, recorder, capsys):
    code = call(monkeypatch, "run", "--stage", "R1", "--train-weeks", "8", "--only", "predictor", "issue_type")
    out = capsys.readouterr().out
    assert code == 0 and [n for n, _ in recorder] == ["predictor", "issue_type"]
    _, spec = recorder[0]
    assert spec.round == "R1" and spec.train_weeks == 8 and spec.folds == ("2026-W38",) and spec.screening and spec.survivors is None
    assert out.index("R1: screening: 8 most recent weeks, fold W38, dev") < out.index("R1 predictor: done")           # the plan comes before the first contest runs
    assert "time limit: none" in out and "grid  2410" in out


def test_folds_scale_and_weeks_can_be_overridden_with_flags(monkeypatch, recorder):
    call(monkeypatch, "run", "--stage", "R2", "--train-weeks", "16", "--folds", "W37", "--scale", "full", "--only", "issue_type", "--survivors", "x")
    # --survivors with --only runs those contests straight away with the given file
    assert recorder and recorder[0][1].folds == ("2026-W37",) and recorder[0][1].scale == "full" and recorder[0][1].train_weeks == 16 and recorder[0][1].survivors == "x"


def test_round2_without_the_survivors_of_round1_is_refused_with_the_command_to_run(monkeypatch, recorder, capsys):
    with pytest.raises(FileNotFoundError, match="make screen1"):
        monkeypatch.setattr(sys, "argv", ["ew", "run", "--stage", "R2", "--train-weeks", "16", "--only", "issue_type"])
        m.main()


def test_round3_and_round4_need_the_previous_files(monkeypatch, recorder):
    for stage, hint in (("R3", "make screen2"), ("R4", "make round3")):
        with pytest.raises(FileNotFoundError, match=hint):
            monkeypatch.setattr(sys, "argv", ["ew", "run", "--stage", stage, "--only", "issue_type"])
            m.main()


def test_the_screen_command_writes_the_survivors_file_of_each_contest(monkeypatch, temp_root, capsys):
    seen = []
    monkeypatch.setattr(SCR, "screen", lambda c, r, kf, mg, survivors_in=None, out=None: seen.append((c, r, kf, mg, survivors_in)) or {"counts": {"entered": 1, "advanced": 1, "dropped": 0}})
    monkeypatch.setattr(sys, "argv", ["ew", "screen", "--from-stage", "R1", "--contest", "predictor", "--keep-fraction", "0.2", "--margin", "0.01"])
    m.main()
    assert seen == [("predictor", "R1", 0.2, 0.01, None)]
    monkeypatch.setattr(sys, "argv", ["ew", "screen", "--from-stage", "R2"])
    m.main()
    r2 = config.load_section("rounds")["rounds"]["R2"]
    assert any(s[1] == "R2" and s[2] == r2["keep_fraction"] and s[3] == r2["margin"] for s in seen)
    assert "screen R2" in capsys.readouterr().out
