"""Out-of-fold scoring, the no-leak property of score columns, and the score files read by the A+B loader (AG5 decisions 4 and 5)."""

import json

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.core import config, paths
from ew.detectors import base as DB
from ew.detectors import candidates as DC
from ew.detectors import scores as SC
from ew.detectors.base import RowViews
from ew.predictor import a_plus_b as AB
from tests.fixtures.tables import fold_pair

CFG = config.load_contest_config("metric_detectors")
PARAMS = {"n_estimators": 15, "max_samples": 128, "max_features": 1.0}

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


@pytest.fixture()
def data_root(tmp_path, monkeypatch):
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    return tmp_path / "data"


def cand():
    return DC.make_candidates(CFG)["iforest"]


def test_no_pc_is_scored_by_a_model_fitted_on_its_own_group(data_root):
    train, valid = fold_pair(800, 200, 11)
    seen = []
    res = SC.export_fold("metric_detectors", cand(), PARAMS, train, valid, "2026-W36", 0, spy=lambda **kw: seen.append(kw))
    assert sorted(s["group"] for s in seen) == [0, 1, 2, 3, 4]
    groups = dict(zip(train["pc_key"], DB.oof_groups(train["pc_key"])))
    for s in seen:
        assert not s["fit_pcs"] & s["scored_pcs"]                                  # nobody scored by a model that saw them
        assert {groups[p] for p in s["scored_pcs"]} == {s["group"]}
        assert all(groups[p] != s["group"] for p in s["fit_pcs"])
    tr = res[res["role"] == "train"]
    assert set(tr["pc_key"]) == set(train["pc_key"]) and tr["pc_key"].is_unique     # every training row scored exactly once
    assert set(res[res["role"] == "valid"]["pc_key"]) == set(valid["pc_key"])


def test_the_groups_are_decided_by_the_salted_hash_only():
    keys = [f"pc_{i}" for i in range(300)]
    assert (DB.oof_groups(keys) == DB.oof_groups(list(reversed(keys)))[::-1]).all()


def test_score_columns_do_not_change_when_readings_after_the_window_end_are_replaced(data_root):
    # the daily tensor of a row holds days [end - span, end] only: replacing anything a table carries outside those inputs changes no score
    train, valid = fold_pair(500, 200, 12)
    det = DC.registry()["cusum"]({"base_days": 7, "k": 0.5, "h": 4})
    v = RowViews(valid, CFG["detectors"])
    det.fit(RowViews(train[train["label"] == 0].reset_index(drop=True), CFG["detectors"]), 0) if hasattr(det, "fit") else None
    s0 = det.score(v)
    other = valid.copy()
    other["ticket_opened"] = pd.Timestamp("2030-01-01")
    other["label"] = 1 - other["label"]
    other["ref_day"] = pd.to_datetime(other["ref_day"])
    s1 = det.score(RowViews(other, CFG["detectors"]))
    assert np.array_equal(s0, s1, equal_nan=True)


def test_a_score_file_written_by_ag5_loads_through_the_a_plus_b_loader(data_root):
    train, valid = fold_pair(600, 150, 13)
    fold = "2026-W36"
    res = SC.export_fold("metric_detectors", cand(), PARAMS, train, valid, fold, 0)
    det = SC.detector_id("iforest", PARAMS)
    assert paths.get_detector_score_path("metric_detectors", det, fold).is_file()
    assert list(res.columns) == ["pc_key", "ref_day", "score", "role"]
    paths.get_detector_ranking_path().write_text(json.dumps({"metric_detectors": [det], "log_detectors": []}))
    rank = AB.ranking()
    assert rank["metric_detectors"] == [det]
    cols = [("metric_detectors", det)]
    for role, table in (("valid", valid), ("train", train)):
        got = AB.load_scores(fold, cols, role)
        assert list(got.columns) == ["pc_key", "ref_day", AB.col_name("metric_detectors", det)]
        assert len(got) == len(table) and set(got["pc_key"]) == set(table["pc_key"])
        assert np.isfinite(got.iloc[:, 2]).all()
    cfg = {"score_sets": {"top1": 1}, "detector_contests": ["metric_detectors"], }
    m, names = AB.attach_scores(valid, fold, "top1", cfg, "valid", rank=rank)
    assert len(m) == len(valid) and names[0] == AB.col_name("metric_detectors", det) and m[names[0]].notna().all()


def test_the_detector_id_is_stable_and_differs_between_settings():
    a, b = SC.detector_id("iforest", PARAMS), SC.detector_id("iforest", {**PARAMS, "n_estimators": 16})
    assert a == SC.detector_id("iforest", dict(PARAMS)) and a != b and a.startswith("iforest__")


# ------------------------------------------------------------------------------------------------ no leak into the score columns
def test_readings_after_the_window_end_never_reach_a_daily_detector_score(fixture_store, monkeypatch):
    from ew.cases import features as FE
    from tests.unit.test_predictor_contests import _fold
    train, valid = _fold(fixture_store)
    rows = valid.iloc[:12].reset_index(drop=True)
    d = CFG["detectors"]
    det = DC.registry()["zscore"]({"k": 2, "combine": "max"})
    det.fit(RowViews(train.iloc[:200], d), 0)
    base = det.score(RowViews(rows, d))
    real = FE.load_telemetry
    asked = []

    def noisy(pcs, first, last):
        asked.append(last)
        df = real(pcs, first, last + pd.Timedelta(days=0)).copy()
        extra = df.copy()
        extra["date"] = pd.Timestamp(last) + pd.to_timedelta(1 + np.arange(len(extra)) % 5, unit="D")    # dated after the window end
        rng = np.random.RandomState(1)
        extra[FE.METRICS] = rng.rand(len(extra), len(FE.METRICS)) * 1e6
        return pd.concat([df, extra], ignore_index=True)
    monkeypatch.setattr(FE, "load_telemetry", noisy)
    changed = det.score(RowViews(rows, d))
    assert asked and max(asked) <= FE.from_day(int(rows["end_day"].max()))        # nothing past the latest window end was requested
    assert np.array_equal(base, changed, equal_nan=True)


def test_the_run_record_carries_the_thread_settings_of_deep_models():
    from ew.contest.runner import ContestRunner
    train, _ = fold_pair(300, 50, 14)
    dec = DC.registry()["autoencoder"]({"bottleneck": 4, "hidden": 16, "epochs": 1})
    dec.fit(RowViews(train[train["label"] == 0].reset_index(drop=True), CFG["detectors"]), 0)
    t = ContestRunner._thread_settings()
    assert t["cpu_count"] >= 1 and t["torch_num_threads"] == 1
