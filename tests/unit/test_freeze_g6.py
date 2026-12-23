"""Gate G6 on toy winners: the freeze refuses when a winner file is missing or was chosen from a dev row, and passes when every winner is backed by counted rows.

Everything runs on a temporary results folder (the autouse fixture); the stored rows are replaced by small tables (what `ew.contest.results` would return), so no contest
is run and nothing real is read. The check on the smoke results of a temporary root (`--scale smoke`) is in tests/gates/test_gate_g6_freeze.py."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from ew.contest import results
from ew.core import config, paths
from ew.freeze import g6

FCFG = config.load_section("freeze")["freeze"]
G6 = FCFG["g6"]
SETTING = {"C": 0.1, "penalty": "l1", "profile_codes": False}
FULL = {"2026-W36": 0.80, "2026-W37": 0.82, "2026-W38": 0.84, "2026-W39": 0.86}
DEV = {"2026-W36": 0.70, "2026-W37": 0.72, "2026-W38": 0.74, "2026-W39": 0.76}


def rows_of(scale, scores, setting=SETTING, candidate="logistic_regression"):
    return pd.DataFrame([{"scale": scale, "status": "ok", "candidate": candidate, "fold": f, "seed": 0, "key": f"{candidate}-{f}-{scale}",
                          "params_json": json.dumps({"setting": setting}), "metrics_json": json.dumps({"roc_auc": v})} for f, v in scores.items()])


def selector_winner(scale="full", scores=FULL, **extra):
    return {"contest": "predictor", "scale": scale, "not_for_freeze": scale != "full",
            "setting": {"candidate": "logistic_regression", "family": "logistic_regression", "params": SETTING, "reference": False},
            "numbers": {"mean_metric": sum(scores.values()) / len(scores), "fold_scores": scores, "seeds": [0]}, **extra}


def put(contest, body, scale="full"):
    p = paths.get_winner_path(contest, scale)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(body))


@pytest.fixture()
def stored(monkeypatch):
    """Counted rows per scale; the test sets stored['full'] and stored['dev'] (a DataFrame each)."""
    held = {}
    monkeypatch.setattr(results, "counted_rows", lambda contest, scale=None, hashes=True, current=None: held.get(scale, pd.DataFrame()))
    monkeypatch.setattr(results, "status_counts", lambda contest, scale=None, hashes=True, current=None: {
        "ok": len(held.get(scale, [])), "failed": 0, "skipped": 0, "trimmed": 0, "stale": 3 if not len(held.get(scale, [])) else 0, "counted": len(held.get(scale, []))})
    return held


def test_a_winner_backed_by_counted_full_rows_passes(stored):
    put("predictor", selector_winner())
    stored["full"] = rows_of("full", FULL)
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "pass" and row["reason"] == "" and row["exists"] and row["claimed_folds"] == 4 and row["backed_folds"] == 4
    assert row["max_abs_difference"] == pytest.approx(0.0) and row["counted_rows"] == 4


def test_a_missing_winner_file_refuses(stored):
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and row["exists"] is False and "winner.json does not exist" in row["reason"]


def test_a_winner_chosen_from_dev_rows_refuses_and_says_so(stored):
    """The file states the dev scores; the counted full rows give other numbers: it was chosen from a dev row."""
    put("predictor", selector_winner(scores=DEV))
    stored["full"], stored["dev"] = rows_of("full", FULL), rows_of("dev", DEV)
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and row["backed_folds"] == 0 and "chosen from a dev row" in row["reason"]


def test_a_full_winner_file_that_says_dev_refuses(stored):
    put("predictor", selector_winner(scale="dev", scores=DEV))                         # a dev file under the name winner.json
    stored["full"] = rows_of("full", DEV)
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and "chosen from dev rows" in row["reason"] and "not_for_freeze" in row["reason"]


def test_a_full_winner_file_marked_not_for_freeze_refuses(stored):
    put("predictor", selector_winner(not_for_freeze=True))
    stored["full"] = rows_of("full", FULL)
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and "not_for_freeze" in row["reason"]


def test_a_winner_with_no_counted_row_refuses_and_counts_the_stale_ones(stored):
    put("predictor", selector_winner())
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and "no stored row of scale full counts" in row["reason"] and row["stale_rows"] == 3


def test_a_named_setting_without_a_counted_row_refuses(stored):
    put("predictor", selector_winner())
    stored["full"] = rows_of("full", FULL, setting={"C": 1.0, "penalty": "l2", "profile_codes": False})
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and "has no counted row at scale full" in row["reason"]


def test_one_wrong_fold_score_refuses(stored):
    put("predictor", selector_winner())
    wrong = dict(FULL, **{"2026-W38": 0.99})
    stored["full"] = rows_of("full", wrong)
    row = g6.check_contest("predictor", "full", G6)
    assert row["status"] == "refuse" and row["backed_folds"] == 3 and row["claimed_folds"] == 4 and row["max_abs_difference"] == pytest.approx(0.15)


def test_a_plus_b_not_adopted_passes_and_adopted_without_a_finalist_winner_refuses(stored):
    stored["full"] = rows_of("full", FULL, candidate="logistic_regression")
    put("a_plus_b", {"contest": "a_plus_b", "scale": "full", "not_for_freeze": False, "adopted": False, "part1": {"best": None}, "note": "not adopted"})
    assert g6.check_contest("a_plus_b", "full", G6)["status"] == "pass"
    paths.get_winner_path("a_plus_b", "full").unlink()
    put("a_plus_b", {"contest": "a_plus_b", "scale": "full", "not_for_freeze": False, "adopted": True, "part1": {"best": "top1"}})
    row = g6.check_contest("a_plus_b", "full", G6)
    assert row["status"] == "refuse" and "adopted but its finalist rerun has no winner" in row["reason"]


def test_a_study_that_could_not_be_measured_needs_no_counted_row(stored):
    put("vectordb", {"contest": "vectordb", "scale": "full", "not_for_freeze": False, "status": "not measured", "reason": "no index library"})
    row = g6.check_contest("vectordb", "full", G6)
    assert row["status"] == "pass" and "not measured" in row["reason"]


def test_smoke_winners_are_checked_at_smoke_scale_and_never_pass_for_a_full_freeze(stored):
    put("predictor", selector_winner(scale="smoke", scores={"2026-W39": 0.9}), scale="smoke")
    stored["smoke"] = rows_of("smoke", {"2026-W39": 0.9})
    assert g6.check_contest("predictor", "smoke", G6)["status"] == "pass"
    assert g6.check_contest("predictor", "full", G6)["status"] == "refuse"            # the full gate does not read winner_smoke.json: winner.json is missing


def test_run_checks_every_contest_and_writes_one_new_csv_per_attempt(stored, monkeypatch):
    monkeypatch.setattr(g6, "contests_to_check", lambda cfg: ["predictor", "gap"])
    put("predictor", selector_winner())
    stored["full"] = rows_of("full", FULL)
    one = g6.run("full", FCFG)
    assert one["refused"] and [c["contest"] for c in one["checks"]] == ["predictor", "gap"] and one["reasons"][0].startswith("gap: the winner file winner.json does not exist")
    first = g6.write_csv(one, FCFG)
    second = g6.write_csv(one, FCFG)
    assert first != second and first.is_file() and second.is_file() and first.parent == paths.get_freeze_dir("full")
    table = pd.read_csv(first)
    assert list(table.columns) == g6.COLUMNS and table["status"].tolist() == ["pass", "refuse"]


def test_the_checked_contests_are_the_ones_of_run_order():
    assert g6.contests_to_check(G6) == [e["contest"] for e in config.load_project_config()["run_order"]]
    with pytest.raises(ValueError):
        g6.contests_to_check({"contests_from": "somewhere else"})


def test_the_check_file_of_another_scale_goes_to_its_own_folder():
    assert paths.get_freeze_dir("smoke") == paths.get_freeze_dir("full") / "_smoke"
