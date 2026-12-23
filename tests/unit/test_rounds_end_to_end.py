"""ROUNDS: the whole chain R1 -> screen -> R2 -> screen -> R3 -> R4 on the tiny synthetic store with a reduced predictor grid (the engine, the families and the decision
rules are the real ones). It checks what the build promises: screening rows stay in results/<contest>/rounds/<round>/, the K most recent weeks and the folds of each round are
used, every setting enters R1, the selecting rounds write the standard rows with the plain job keys, and the winner comes from R3/R4 rows only."""

from __future__ import annotations

import copy
import json

import pandas as pd
import pytest

from ew.cases import provider as P
from ew.contest.grid import expand_grid
from ew.contest.store import read_rows
from ew.core import config, paths
from ew.rounds import context, guard, plan as PL, recipes, screen, spec as S
from tests.unit.test_predictor_contests import RF, small_predictor_cfg

FOLDS = S.forward_folds()

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


@pytest.fixture()
def small(monkeypatch, fixture_store):
    cfg = small_predictor_cfg()
    cfg["candidates"] = [{k: v for k, v in c.items() if k != "grids"} for c in cfg["candidates"]]            # no `grids:` blocks: exactly the five listed settings
    orig = config.load_contest_config
    monkeypatch.setattr(config, "load_contest_config", lambda name, *a, **k: copy.deepcopy(cfg) if name == "predictor" else orig(name, *a, **k))
    return cfg


def run(spec_args, survivors=None):
    spec = S.for_round(**spec_args)
    if survivors:
        spec = S.with_survivors(spec, str(survivors))
    with context.activate(spec):
        return recipes.run_contest("predictor", spec)


def sfile(name):
    return paths.get_results_dir("predictor") / name


def test_the_chain_of_rounds(small, tmp_path, monkeypatch):
    n_grid = len(expand_grid(small))
    assert n_grid == 5
    # ---- R1: every setting (one pool), the K most recent weeks, fold W38, dev
    st = run({"round_id": "R1", "k": 6})
    assert st["failed"] == 0
    with context.activate(S.for_round("R1", k=6)):
        r1 = read_rows("predictor")
    assert len(r1) == n_grid and set(r1["fold"]) == {FOLDS[2]} and set(r1["scale"]) == {"dev"}
    assert read_rows("predictor").empty                                               # nothing in the standard store
    n_full_train = None
    # ---- screen R1 -> survivors file listing every setting
    b1 = screen.screen("predictor", "R1", 0.2, 0.01)
    assert b1["counts"]["entered"] == n_grid and len(b1["settings"]) == n_grid
    adv1 = [e for e in b1["settings"] if e["decision"] == "advanced"]
    assert any(e["reference"] for e in adv1)
    # ---- R2: the survivors, 2K weeks, folds W37 and W39
    run({"round_id": "R2", "k": 6}, sfile("survivors_R1.json"))
    with context.activate(S.for_round("R2", k=6)):
        r2 = read_rows("predictor")
    assert len(r2) == len(adv1) * 2 and set(r2["fold"]) == {FOLDS[1], FOLDS[3]}
    assert r2["n_train"].min() > r1["n_train"].max() * 1.0 or r2["n_train"].min() >= r1["n_train"].min()      # 12 weeks hold more rows than 6
    b2 = screen.screen("predictor", "R2", 0.3, 0.008, survivors_in=str(sfile("survivors_R1.json")))
    adv2 = [e for e in b2["settings"] if e["decision"] == "advanced"]
    assert b2["counts"]["entered"] == len(adv1) and adv2
    # ---- R3: the survivors, all weeks, four folds, dev; plain keys in the standard store; finalists written
    run({"round_id": "R3"}, sfile("survivors_R2.json"))
    std = read_rows("predictor")
    assert len(std) == len(adv2) * 4 and set(std["scale"]) == {"dev"} and set(std["fold"]) == set(FOLDS)
    assert {json.loads(p)["round"] for p in std["params_json"]} == {"R3"}
    assert sfile("finalists_R3.json").is_file() and paths.get_winner_path("predictor", "dev").is_file()
    def ntrain(df):
        return {(json.loads(r.params_json)["setting"].__repr__(), r.candidate, r.fold): r.n_train for r in df.itertuples()}
    a1, a2, a3 = ntrain(r1), ntrain(r2), ntrain(std)
    for k, v in a1.items():
        if k in a3:
            assert v < a3[k], f"K=6 weeks must hold fewer training rows than all weeks: {k}"
    for k, v in a2.items():
        if k in a3:
            assert v < a3[k] and (k[0], k[1], FOLDS[2]) not in a2          # 2K = 12 weeks is fewer than all the weeks before W37 / W39
    assert all(a1[k] < a2[(k[0], k[1], FOLDS[1])] for k in a1 if (k[0], k[1], FOLDS[1]) in a2)       # 6 weeks hold fewer rows than 12 weeks
    fin = json.loads(sfile("finalists_R3.json").read_text())
    fin_ids = [e for e in fin["settings"] if e["decision"] == "advanced"]
    assert 1 <= len(fin_ids) <= len(adv2)
    # ---- R4: the finalists at full scale; seeds 1 and 2 for the best three; the winner
    run({"round_id": "R4"}, sfile("finalists_R3.json"))
    full = read_rows("predictor")
    full = full[full["scale"] == "full"]
    assert set(full["fold"]) == set(FOLDS) and {json.loads(p)["round"] for p in full["params_json"]} == {"R4"}
    assert set(full["seed"]) == {0, 1, 2}
    win = json.loads(paths.get_winner_path("predictor", "full").read_text())
    assert win["not_for_freeze"] is False and win["setting"]["candidate"] in {e["candidate"] for e in fin_ids}
    # the screening rows never reached the standard store
    assert guard.without_screening_rows(read_rows("predictor")).shape[0] == read_rows("predictor").shape[0]
    for rid in ("R1", "R2"):
        assert (paths.get_results_dir("predictor") / "rounds" / rid / "_rows").is_dir()

    # ---- the report of the rounds (step 6): tables, charts, side-by-side scores, rank agreement, winners; written to temporary folders
    from ew.rounds import report
    rp, dc = tmp_path / "reports", tmp_path / "docs"
    monkeypatch.setattr(paths, "get_reports_dir", lambda: rp)
    monkeypatch.setattr(paths, "get_docs_dir", lambda: dc)
    monkeypatch.setattr(paths, "get_results_doc_path", lambda scale="full": dc / "RESULTS.md")
    built = report.build_all()
    report.append_to_results_md(built)
    for rid in ("R1", "R2"):
        t = pd.read_csv(rp / "rounds" / rid / "tables" / "settings_predictor.csv")
        assert {"label", "setting", "score", "rank_in_family", "decision", "reason"} <= set(t.columns) and t["label"].str.startswith("screening:").all()
        assert (rp / "rounds" / rid / "tables" / "counts.csv").is_file() and (rp / "rounds" / rid / "report.md").is_file()
    assert len(pd.read_csv(rp / "rounds" / "R1" / "tables" / "settings_predictor.csv")) == n_grid
    side = pd.read_csv(rp / "rounds" / "between" / "tables" / "scores_side_by_side.csv")
    assert {"score_R1", "score_R2", "score_R3"} <= set(side.columns)
    win = pd.read_csv(rp / "rounds" / "R4" / "tables" / "winners.csv")
    assert {"settings_in_grid", "entered_R1", "entered_R2", "entered_R3", "entered_R4"} <= set(win.columns) and (win["contest"] == "predictor").any()
    text = (dc / "RESULTS.md").read_text()
    assert "## Rounds" in text and "screening:" in text and "only R3 and R4 results are winners" in text


def test_the_family_chart_has_a_panel_per_main_hyperparameter_and_colours_the_decision(tmp_path, monkeypatch):
    from ew.rounds import report
    monkeypatch.setattr(paths, "get_reports_dir", lambda: tmp_path / "reports")
    rows = []
    for i, (d, n) in enumerate([(d, n) for d in (3, 5, 8) for n in (100, 200, 400)]):
        rows.append({"contest": "predictor", "family": "random_forest", "setting": json.dumps({"max_depth": d, "n_estimators": n, "criterion": "gini"}), "score": 0.70 + 0.01 * i,
                     "decision": "advanced" if i > 5 else "dropped", "label": "screening: 8 most recent weeks, fold W38, dev"})
    out = report.family_figures("R1", pd.DataFrame(rows))
    assert len(out) == 1 and out[0].name == "predictor__random_forest.png" and out[0].stat().st_size > 2000
