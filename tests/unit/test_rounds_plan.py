"""ROUNDS steps 3, 4, 8: one pool (R1 plans every setting of every contest, whatever its Tier), the exceptions and their reasons, the order of the contests inside a round, K and the
rule for 2K, the learning-curve rule for K, the printed plan, and the screening step. No training."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

import pandas as pd
import pytest

from ew.core import config
from ew.rounds import plan as PL, r0, spec as S

ROOT = Path(__file__).resolve().parents[2]


def settings_csv_counts():
    with (ROOT / "docs" / "parameters" / "settings.csv").open() as f:
        return Counter(r["contest"] for r in csv.DictReader(f))


def test_r1_plans_every_setting_of_every_contest_that_uses_r1_whatever_its_tier():
    counts = settings_csv_counts()
    for c in PL.contests_for("R1"):
        if c == "a_plus_b":
            continue
        assert len(PL.grid_settings(c)) == counts[c], c
        assert PL.entering(c, "R1") == counts[c]
        tiers = {s.tier for s in PL.grid_settings(c)}
        assert len(PL.all_settings(config.load_contest_config(c))) == len(PL.grid_settings(c))
        if len(tiers) > 1:
            assert PL.entering(c, "R1") > sum(1 for s in PL.grid_settings(c) if s.tier == 1)            # Tier 2 settings are in R1 as well


def test_r1_screening_passes_every_setting_to_the_runner(monkeypatch):
    """The recipe hands all settings (not the Tier 1 ones) to the runner: recorded for the predictor and for issue_type."""
    from ew.rounds import context, recipes
    seen = {}

    class Stub:
        def __init__(self, name):
            self.contest_cfg = config.load_contest_config(name)
            self.name = name

        def run_jobs(self, settings, scale, stage, **kw):
            seen[self.name] = (len(settings), scale, stage)
            return {"stopped": False}

        def _finish(self, *a, **k):
            return pd.DataFrame()

    spec = S.for_round("R1", k=8)
    for name in ("predictor", "issue_type", "label_classifier"):
        monkeypatch.setattr(recipes, "make_round_runner", lambda n, sp, name=name: Stub(n))
        with context.activate(spec):
            recipes.run_contest(name, spec)
    counts = settings_csv_counts()
    assert seen["predictor"] == (counts["predictor"], "dev", 1) and seen["issue_type"] == (counts["issue_type"], "full", 1) and seen["label_classifier"][0] == counts["label_classifier"]


def test_contests_of_each_round_and_the_exceptions():
    r1, r3, r4 = PL.contests_for("R1"), PL.contests_for("R3"), PL.contests_for("R4")
    assert PL.contests_for("R0") == ["gap", "window", "learning_curve"]
    for c in ("gap", "window", "learning_curve", "calibration", "lists", "variants", "a_plus_b", "macs", "ticket_triage"):
        assert c not in r1
    assert "a_plus_b" in r3 and "macs" not in r3 and "calibration" not in r3 and set(r4) >= {"a_plus_b", "macs", "calibration", "lists", "variants", "predictor", "ticket_triage"}
    assert not set(r4) & set(PL.R0_ONLY)
    reasons = config.load_section("rounds")["r3_r4_only"]
    assert set(reasons) == {"calibration", "lists", "variants", "a_plus_b", "macs", "ticket_triage"} and all(len(v) > 30 for v in reasons.values())
    # every exception is justified by something in the code: the module or function the reason names exists
    from ew.predictor import a_plus_b, macs, saved, variant_candidates
    assert hasattr(saved, "SavedPredictions") and hasattr(variant_candidates, "VariantsProvider") and hasattr(a_plus_b, "winner_setting") and hasattr(macs, "windows_chosen_settings")


def test_the_contests_of_a_round_follow_the_dependency_order():
    for rid in ("R1", "R3", "R4"):
        o = PL.contests_for(rid)
        pos = {c: i for i, c in enumerate(o)}
        if "fusion" in pos:
            assert pos["metric_detectors"] < pos["fusion"] and pos["log_detectors"] < pos["fusion"]
        if "a_plus_b" in pos:
            assert pos["fusion"] < pos["a_plus_b"] and pos["predictor"] < pos["a_plus_b"] and pos["metric_detectors"] < pos["a_plus_b"]
        if "addons" in pos:
            assert pos["predictor"] < pos["addons"]
        assert o[-1] == ("variants" if rid == "R4" else o[-1])


def test_k_2k_and_all_weeks():
    r1, r2 = S.for_round("R1", k=8), S.for_round("R2", k=8)
    assert r1.train_weeks == 8 and r1.folds == ("2026-W38",) and r2.train_weeks == 16 and r2.folds == ("2026-W37", "2026-W39")
    assert S.for_round("R2", k=18).train_weeks is None                       # 2K = 36 covers all 34 weeks before W39
    assert S.for_round("R2", train_weeks=16).train_weeks == 16 and S.for_round("R1", train_weeks=40).train_weeks is None
    assert S.for_round("R3").train_weeks is None and S.for_round("R3").folds is None and S.for_round("R4").scale == "full" and S.for_round("R3").scale == "dev"
    assert S.weeks_before("2026-W37") == 32 and S.weeks_before("2026-W39") == 34
    with pytest.raises(ValueError, match="give K"):
        S.for_round("R1")
    assert all(S.for_round(r, k=8).screening for r in ("R0", "R1", "R2")) and not S.for_round("R3").screening and not S.for_round("R4").screening
    assert "screening: 8 most recent weeks, fold W38, dev" == r1.label()


def test_the_learning_curve_rule_picks_the_smallest_k_within_0_006_of_all_weeks():
    t = pd.DataFrame({"train_weeks": [5, 9, 13, 17, 25, None], "mean_roc_auc": [0.7500, 0.7700, 0.7790, 0.7821, 0.7835, 0.7840]})
    res = r0.choose_k(t)
    assert res["K"] == 13 and res["all_weeks_mean"] == 0.7840            # 0.7790 >= 0.7840 - 0.006 (= 0.7780): 13 is the smallest
    t2 = pd.DataFrame({"train_weeks": [5, 9, None], "mean_roc_auc": [0.7800, 0.7840, 0.7860]})
    assert r0.choose_k(t2)["K"] == 5                                         # exactly 0.006 below counts as within
    t3 = pd.DataFrame({"train_weeks": [5, 9, None], "mean_roc_auc": [0.70, 0.71, 0.80]})
    assert r0.choose_k(t3)["K"] is None and "all weeks" in r0.choose_k(t3)["reason"]


def test_the_printed_plan_names_contests_settings_data_folds_and_scale():
    spec = S.for_round("R1", k=8)
    text = "\n".join(PL.describe("R1", spec))
    for needle in ("R1: screening: 8 most recent weeks, fold W38, dev", "2026-W38", "scale:", "time limit: none", "predictor", "grid  2410", "metric_detectors", "full"):
        assert needle in text, needle
    assert "gap" not in text.split("contests, in order")[1] and "calibration" not in text.split("contests, in order")[1]
    t4 = "\n".join(PL.describe("R4", S.for_round("R4")))
    assert "all weeks before the fold" in t4 and "variants" in t4
    t3 = "\n".join(PL.describe("R3", S.for_round("R3")))
    assert "not in R3, run in R4" in t3 and "macs" in t3.split("not in R3")[1]


def test_the_budget_table_is_written_for_three_scenarios_and_says_what_is_measured():
    df = pd.read_csv(ROOT / "docs" / "build_log" / "ROUNDS_BUDGET.csv")
    assert set(df["scenario"]) == {"K=8", "K=12", "K=all"} and {"R0", "R1", "R2", "R3", "R4", "ALL ROUNDS"} <= set(df["round"])
    tot = df[df["contest"].str.startswith("TOTAL")]
    assert (tot["hours_low"] <= tot["hours_high"]).all() and len(tot) == 3 * 6
    assert df["basis"].str.contains("NOT TIMED").any() and df["basis"].str.contains("estimated from dev timings and 9 full-scale jobs, not probed").any()
    r1 = df[(df["round"] == "R1") & (df["scenario"] == "K=8") & (df["contest"] == "predictor")].iloc[0]
    assert r1["settings_in_grid"] == r1["settings_entering_low"] == 2410
