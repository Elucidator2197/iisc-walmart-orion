"""ROUNDS step 4 and 5: `ew screen` keeps the top share of each family plus everything within the margin plus the reference, lists every setting with score, rank and
decision, and drops failed and NaN settings with a stored reason; the selector guard never lets a screening row or a one-fold row win. Toy contest, synthetic data."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from ew.contest import selector
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.rounds import context, guard, screen, spec as S
from tests.toy.failing import ToyFailingCandidate
from tests.toy.lr import ToyLRCandidate
from tests.toy.rf import ToyRFCandidate
from tests.unit.test_rounds_engine import WeeklyToyProvider
from ew.rounds.provider import RoundProvider
from ew.rounds.runner import RoundRunner


def run_round(spec, settings=None, tier_all=True):
    cfg = json.loads(json.dumps(config.load_contest_config("toy")))
    thr = cfg["thresholds"]["decision"]
    prov = RoundProvider(WeeklyToyProvider(cfg["provider"]), spec.train_weeks)
    with context.activate(spec):
        r = RoundRunner("toy", prov, {"toy_lr": ToyLRCandidate(thr), "toy_rf": ToyRFCandidate(thr), "toy_failing": ToyFailingCandidate()}, config.load_project_config(), cfg,
                        run_id=f"toy_{spec.round}_x", spec=spec)
        return r.run_jobs(settings or expand_grid(cfg), "dev", 1), cfg


def test_every_setting_is_listed_with_score_rank_and_decision_and_the_reference_moves_on():
    run_round(S.RoundSpec("R1", "dev", ("2026-W38",), 6))
    body = screen.screen("toy", "R1", 0.2, 0.01)
    path = paths.get_results_dir("toy") / "survivors_R1.json"
    assert path.is_file() and path.with_suffix(".csv").is_file()
    assert len(body["settings"]) == len(expand_grid(config.load_contest_config("toy"))) == 12          # one pool: every tier
    for e in body["settings"]:
        assert e["decision"] in ("advanced", "dropped") and "reason" in e and "setting_id" in e
    ref = [e for e in body["settings"] if e["reference"]]
    assert ref and all(e["decision"] == "advanced" for e in ref)
    scored = [e for e in body["settings"] if e["score"] is not None]
    assert [e["rank_overall"] for e in sorted(scored, key=lambda e: e["rank_overall"])] == list(range(1, len(scored) + 1))


def test_failed_settings_are_dropped_with_the_stored_reason():
    run_round(S.RoundSpec("R1", "dev", ("2026-W38",), 6))
    body = screen.screen("toy", "R1", 0.2, 0.01)
    failing = [e for e in body["settings"] if e["candidate"] == "toy_failing"]
    assert len(failing) == 2 and all(e["decision"] == "dropped" and e["score"] is None and e["reason"].startswith("failed") for e in failing)


def test_the_top_share_and_the_margin_decide_per_family():
    run_round(S.RoundSpec("R1", "dev", ("2026-W38",), 6))
    narrow = screen.screen("toy", "R1", 0.2, 0.0)
    wide = screen.screen("toy", "R1", 0.2, 1.0)
    fam = {}
    for e in narrow["settings"]:
        fam.setdefault(e["family"], []).append(e)
    for f in ("linear", "forest"):
        n_keep = max(1, -(-len(fam[f]) // 5))                                     # ceil(0.2 * entered)
        top = sorted([e for e in fam[f] if e["rank_in_family"]], key=lambda e: e["rank_in_family"])
        assert [e["decision"] for e in top[:n_keep]] == ["advanced"] * n_keep
    assert all(e["decision"] == "advanced" for e in wide["settings"] if e["score"] is not None)         # a margin of 1.0 keeps every scored setting
    assert wide["counts"]["advanced"] >= narrow["counts"]["advanced"]


def test_a_survivors_file_is_the_input_of_the_next_round():
    run_round(S.RoundSpec("R1", "dev", ("2026-W38",), 6))
    body = screen.screen("toy", "R1", 0.2, 0.01)
    path = str(paths.get_results_dir("toy") / "survivors_R1.json")
    adv = {e["setting_id"] for e in body["settings"] if e["decision"] == "advanced"}
    st, _ = run_round(S.RoundSpec("R2", "dev", ("2026-W37", "2026-W39"), 12, path))
    assert st["total"] == len(adv) * 2
    second = screen.screen("toy", "R2", 0.3, 0.008, survivors_in=path)
    assert {e["setting_id"] for e in second["settings"]} == adv and second["label"] == "screening: R2"


def tbl(rows):
    return pd.DataFrame(rows)


def row(cand, setting, fold, auc, scale="dev", rnd=None):
    p = {"setting": setting, "resolved": {}, "reference": False, "simplicity_rank": 1}
    if rnd:
        p["round"] = rnd
    return {"key": f"{cand}{setting}{fold}", "run_id": "r", "contest": "c", "candidate": cand, "family": cand, "params_json": json.dumps(p), "tier": 1, "stage": 1, "scale": scale,
            "variant_json": "{}", "fold": fold, "seed": 0, "n_train": 1, "n_train_cases": 1, "n_valid": 1, "n_valid_cases": 1, "metrics_json": json.dumps({"roc_auc": auc}),
            "seconds": 1.0, "peak_mb": 1.0, "status": "ok", "reason_or_traceback": "", "frame_hash": "f", "data_hash": "d", "code_hash": "c", "config_hash": "g",
            "packages_json": "{}", "started": "s", "finished": "f"}


def test_a_screening_row_or_a_one_fold_row_with_a_higher_score_is_never_chosen():
    folds = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    rows = tbl([row("a", {"x": 1}, f, 0.70) for f in folds] + [row("a", {"x": 2}, f, 0.71) for f in folds]
                + [row("a", {"x": 3}, "2026-W38", 0.99)]                                          # one fold, very high
                + [row("a", {"x": 4}, f, 0.95, rnd="R1") for f in folds])                           # screening tag, four folds
    ok = guard.selectable_rows(rows, "dev", folds)
    table = selector.setting_table(ok, "dev", "roc_auc")
    assert [e["setting"] for e in table] == [{"x": 2}, {"x": 1}]
    unguarded = selector.setting_table(rows, "dev", "roc_auc")
    assert unguarded[0]["setting"] in ({"x": 3}, {"x": 4})                                          # without the guard the wrong row wins: the guard is needed
    w, *_ = selector.pick_winner(table, 0.006, {"min_gain": 0.008, "folds_better": 3})
    assert w["setting"] == {"x": 2} or w["setting"] == {"x": 1}


def test_a_fold_that_no_setting_could_be_judged_on_is_required_of_nobody():
    folds = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    rows = tbl([row("a", {"x": 1}, f, 0.7) for f in folds[:3]])                                   # W39 had no cases: no ok row for anyone
    assert len(guard.selectable_rows(rows, "dev", folds)) == 3


def test_the_tie_finalist_and_switching_rules_are_unchanged_on_complete_rows():
    folds = ["2026-W36", "2026-W37", "2026-W38", "2026-W39"]
    rows = tbl([row(c, {"x": i}, f, 0.7 + 0.001 * i + 0.002 * (j % 2)) for c in ("a", "b") for i in range(5) for j, f in enumerate(folds)])
    a = selector.setting_table(rows, "dev", "roc_auc")
    b = selector.setting_table(guard.selectable_rows(rows, "dev", folds), "dev", "roc_auc")
    assert [e["setting_id"] for e in a] == [e["setting_id"] for e in b]
    assert selector.select_finalists(a, 2, 0.006, 4, True).keys() == selector.select_finalists(b, 2, 0.006, 4, True).keys()
    assert selector.pick_winner(a, 0.006, {"min_gain": 0.008, "folds_better": 3})[1] == selector.pick_winner(b, 0.006, {"min_gain": 0.008, "folds_better": 3})[1]
