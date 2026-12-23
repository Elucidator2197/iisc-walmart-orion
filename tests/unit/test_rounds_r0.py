"""ROUNDS R0: the frame choice (switching rule: +0.008 and better on 3 of 4 folds), the stop when a different window or gap passes it, the order of R0 and the stop when the
reference does not reproduce. The studies and the training are replaced by recorders; the tables are crafted."""

from __future__ import annotations

import json

import pytest

from ew.core import paths
from ew.rounds import r0, spec as S

FOLDS = S.forward_folds()


def entry(setting, mean, folds, reference=False):
    return {"setting": setting, "mean_metric": mean, "fold_scores": dict(zip(FOLDS, folds)), "reference": reference, "setting_id": json.dumps(setting, sort_keys=True), "simplicity_rank": 1}


def gap_tab(gain, better):
    base = [0.78] * 4
    chall = [0.78 + (gain if i < better else -0.01) for i in range(4)]
    mean = sum(chall) / 4
    return [entry({"gap_days": 3, "design": "r1"}, 0.78, base, True), entry({"gap_days": 1, "design": "r1"}, mean, chall)]


def window_tab():
    return [entry({"window_days": 45, "min_days": 7, "model": "reference"}, 0.78, [0.78] * 4, True), entry({"window_days": 60, "min_days": 7, "model": "reference"}, 0.781, [0.781] * 4)]


def patch_tables(monkeypatch, gap):
    monkeypatch.setattr(r0, "scores_table", lambda contest, scale, metric="roc_auc": gap if contest == "gap" else window_tab())


def test_the_frame_stays_when_no_setting_passes_the_switching_rule(monkeypatch, temp_root):
    patch_tables(monkeypatch, gap_tab(0.02, 2))                         # better on only 2 folds, and the mean gain is small
    res = r0.frame_choice()
    assert res["frame_stays"] is True and res["switch"] == []
    text = (temp_root / "docs" / "build_log" / "R0_frame_choice.md").read_text()
    assert "The frame stays" in text and "margin over in use" in text and "| folds better | rule met |" in text


def test_a_gain_of_0_008_better_on_3_of_4_folds_switches_and_is_reported(monkeypatch, temp_root):
    chall = [0.80, 0.80, 0.80, 0.77]                                    # mean 0.7925: +0.0125; better on 3 folds
    patch_tables(monkeypatch, [entry({"gap_days": 3, "design": "r1"}, 0.78, [0.78] * 4, True), entry({"gap_days": 1, "design": "r1"}, sum(chall) / 4, chall)])
    res = r0.frame_choice()
    assert res["frame_stays"] is False and res["switch"][0]["folds_better"] == 3 and res["switch"][0]["margin"] == pytest.approx(0.0125)
    assert "STOP" in (temp_root / "docs" / "build_log" / "R0_frame_choice.md").read_text()
    # a gain of 0.0079 does not pass; better on only 2 folds does not pass
    patch_tables(monkeypatch, [entry({"gap_days": 3, "design": "r1"}, 0.78, [0.78] * 4, True), entry({"gap_days": 1, "design": "r1"}, 0.7879, [0.7879] * 4)])
    assert r0.frame_choice()["frame_stays"] is True


def test_r0_runs_the_studies_then_the_choice_then_stops_if_the_frame_would_change(monkeypatch, temp_root):
    order = []
    monkeypatch.setattr(r0, "run_frame_study", lambda name, spec, log: order.append(name) or {"dev": {}, "full": {}})
    monkeypatch.setattr(r0, "frame_choice", lambda log=print: order.append("choice") or {"switch": [{"x": 1}], "frame_stays": False, "file": "f"})
    monkeypatch.setattr(r0, "run_curve", lambda spec, log: order.append("curve") or {})
    monkeypatch.setattr(r0, "run_reference", lambda spec, log: order.append("reference") or {"passed": True, "folds": {}})
    out = r0.run_r0(log=lambda *_: None)
    assert order == ["gap", "window", "choice"] and out["stopped"] and out["stop_reason"] == "frame switch" and "learning_curve" not in out


def test_r0_continues_to_the_curve_and_the_reference_and_stops_if_the_reference_fails(monkeypatch, temp_root):
    order = []
    monkeypatch.setattr(r0, "run_frame_study", lambda name, spec, log: order.append(name) or {"dev": {}, "full": {}})
    monkeypatch.setattr(r0, "frame_choice", lambda log=print: order.append("choice") or {"switch": [], "frame_stays": True, "file": "f"})
    monkeypatch.setattr(r0, "run_curve", lambda spec, log: order.append("curve") or {})
    monkeypatch.setattr(r0, "choose_k", lambda *a, **k: {"K": 9, "reason": "r"})
    monkeypatch.setattr(r0, "curve_table", lambda: __import__("pandas").DataFrame())
    monkeypatch.setattr(r0, "write_choice", lambda res, t: "f")
    monkeypatch.setattr(r0, "run_reference", lambda spec, log: order.append("reference") or {"passed": False, "folds": {"2026-W36": 0.5}})
    out = r0.run_r0(log=lambda *_: None)
    assert order == ["gap", "window", "choice", "curve", "reference"] and out["stopped"] and out["stop_reason"] == "reference" and out["K"]["K"] == 9
    monkeypatch.setattr(r0, "run_reference", lambda spec, log: order.append("reference2") or {"passed": True, "folds": {}})
    assert "stopped" not in r0.run_r0(log=lambda *_: None)


def test_the_choice_file_holds_the_table_the_rule_and_k(temp_root):
    import pandas as pd
    t = pd.DataFrame({"train_weeks": [5, 13, None], "mean_roc_auc": [0.70, 0.779, 0.784], **{f"fold_{f[-3:]}": [0.7, 0.78, 0.78] for f in FOLDS}})
    res = r0.choose_k(t)
    path = r0.write_choice(res, t)
    text = open(path).read()
    assert f"**K = {res['K']}.**" in text and "within 0.006" in text and "| all |" in text and "R1 trains on K weeks, R2 on 2K weeks" in text
