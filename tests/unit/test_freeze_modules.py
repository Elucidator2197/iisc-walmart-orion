"""The parts of the freeze on toy inputs (all on a temporary root or a temporary results folder; nothing real is read or written): which setting each winner file names,
the production trees, the calibrator of each variant, the frozen model classes, and the model files with their manifests and the freeze marker."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from ew.cases import features as F
from ew.contest import results
from ew.core import config, paths
from ew.freeze import calibrate, manifest, model_b, winners
from ew.freeze.detector_fit import FreezeError
from ew.predictor import calibration as CAL
from ew.serving import frozen, predict

FCFG = config.load_section("freeze")["freeze"]


def put(contest, body, scale="full"):
    p = paths.get_winner_path(contest, scale)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(body))


def top(contest, ids):
    return [{"detector_id": i, "candidate": i.split("__")[0], "setting": {"k": n}} for n, i in enumerate(ids)]


def toy_winners(adopted=True, inputs="top3", method="logistic", score_set="top1"):
    put("predictor", {"setting": {"candidate": "random_forest", "family": "random_forest", "params": {"n_estimators": 300, "max_depth": 8, "profile_codes": False}}})
    put("metric_detectors", {"top3": top("m", ["iforest__aaaa1111", "pca__bbbb2222", "ocsvm__cccc3333"])})
    put("log_detectors", {"top3": top("l", ["count_pca__dddd4444", "simple_rule_volume__eeee5555", "count_lof__ffff6666"])})
    p2 = {"winner": {"setting": {"max_depth": 6, "profile_codes": False, "score_set": score_set, "part": "finalists"}}, "family": "extra_trees"}
    put("a_plus_b", {"adopted": adopted, "part1": {"best": score_set if adopted else None}, **({"part2": p2} if adopted else {"note": "not adopted: toy"})})
    put("fusion", {"best_fusion_all_rows": {"setting": {"method": method, "inputs": "top1"}}, "passed_all_rows": False})
    put("calibration", {"setting": {"candidate": "platt", "family": "platt", "params": {"method": "platt"}}})


# ---------------------------------------------------------------------------------------------------- what the winners name
def test_production_trees_apply_to_forests_only():
    prod = FCFG["production"]
    used, changed = model_b.production_params("random_forest", {"n_estimators": 300, "max_depth": 8}, prod)
    assert used == {"n_estimators": 2000, "max_depth": 8} and changed == {"n_estimators": [300, 2000]}
    used, changed = model_b.production_params("extra_trees", {"max_depth": 8}, prod)
    assert used["n_estimators"] == prod["trees"] and changed == {"n_estimators": [None, prod["trees"]]}
    for family in ("logistic_regression", "lightgbm", "hist_gradient_boosting", "knn"):
        used, changed = model_b.production_params(family, {"x": 1}, prod)
        assert used == {"x": 1} and changed == {}


def test_the_plans_follow_the_winner_files():
    toy_winners()
    plans = winners.load_plans("full", FCFG)
    b, ab, a = plans["B"], plans["A+B"], plans["A"]
    assert (b.adopted, b.family, b.params["max_depth"]) == (True, "random_forest", 8)
    assert (ab.adopted, ab.family, ab.score_set, ab.params) == (True, "extra_trees", "top1", {"max_depth": 6, "profile_codes": False})
    assert [d.detector_id for d in ab.detectors] == ["iforest__aaaa1111", "count_pca__dddd4444"]                       # top1 of each of the two contests
    assert [d.column for d in ab.detectors] == ["ab_metric_detectors__iforest__aaaa1111", "ab_log_detectors__count_pca__dddd4444"]
    assert (a.adopted, a.family, a.inputs, a.params) == (True, "logistic", "top1", {}) and [d.contest for d in a.detectors] == ["metric_detectors", "log_detectors"]
    assert a.metric_contest == "metric_detectors" and a.log_contest == "log_detectors"


def test_a_plus_b_with_the_top3_set_takes_three_detectors_of_each_contest():
    toy_winners(score_set="top3")
    ab = winners.load_plans("full", FCFG)["A+B"]
    assert [d.detector_id for d in ab.detectors] == ["iforest__aaaa1111", "pca__bbbb2222", "ocsvm__cccc3333", "count_pca__dddd4444", "simple_rule_volume__eeee5555",
                                                     "count_lof__ffff6666"]


def test_stacking_always_takes_the_top3_of_each_contest():
    toy_winners(method="stacking")
    a = winners.load_plans("full", FCFG)["A"]
    assert a.inputs == "top3" and len(a.detectors) == 6


def test_a_plus_b_not_adopted_is_not_fitted_and_keeps_the_reason():
    toy_winners(adopted=False)
    ab = winners.load_plans("full", FCFG)["A+B"]
    assert ab.adopted is False and ab.reason == "not adopted: toy" and ab.detectors == []


def test_a_missing_winner_file_gives_a_plan_that_is_not_fitted():
    toy_winners()
    paths.get_winner_path("fusion", "full").unlink()
    a = winners.load_plans("full", FCFG)["A"]
    assert a.adopted is False and "names no best fusion" in a.reason


def test_a_contest_with_fewer_detectors_than_the_set_asks_for_gives_the_columns_the_contest_used():
    """The A+B contest takes `rank[contest][:n]`: a contest that exported one detector gives one column, and the freeze uses the same columns."""
    toy_winners()
    put("log_detectors", {"top3": top("l", ["count_pca__dddd4444"])})
    put("a_plus_b", {"adopted": True, "part1": {"best": "top3"}, "part2": {"winner": {"setting": {"score_set": "top3", "part": "finalists"}}, "family": "extra_trees"}})
    ab = winners.load_plans("full", FCFG)["A+B"]
    assert [d.detector_id for d in ab.detectors] == ["iforest__aaaa1111", "pca__bbbb2222", "ocsvm__cccc3333", "count_pca__dddd4444"]


def test_a_contest_without_a_detector_list_stops_the_plan():
    toy_winners()
    put("log_detectors", {"winner": {}})
    with pytest.raises(FileNotFoundError, match="lists no top detectors"):
        winners.load_plans("full", FCFG)


# ---------------------------------------------------------------------------------------------------- calibration
def toy_predictions(contest, scale, rows, rng):
    """Saved predictions of a winner at seeds 0 and 1, two folds; returns what `results.chosen_rows` would give."""
    out = []
    for fold in ("2026-W38", "2026-W39"):
        for seed in (0, 1):
            y = (rng.rand(80) < 0.3).astype(int)
            s = np.clip(0.2 + 0.4 * y + 0.2 * rng.rand(80), 0, 1)
            key = f"{contest}-{fold}-{seed}"
            d = paths.get_prediction_path(contest, key)
            d.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame({"row_key": key, "pc_key": [f"pc{i}" for i in range(80)], "ref_day": "2026-09-19", "label": y, "score": s}).to_parquet(d, index=False)
            out.append({"key": key, "fold": fold, "seed": seed})
    return pd.DataFrame(out)


def test_the_calibrator_is_fitted_on_the_variants_own_saved_predictions_of_one_seed(monkeypatch):
    toy_winners()
    rows = toy_predictions("predictor", "full", None, np.random.RandomState(0))
    monkeypatch.setattr(results, "chosen_rows", lambda contest, scale, body=None, hashes=True: rows)
    assert calibrate.method_of("full", FCFG) == "platt"
    cal, info = calibrate.fit("B", "predictor", "full", "platt", 0)
    assert info["method"] == "platt" and info["calibrator"] == "Platt" and info["seed"] == 0 and info["folds"] == ["2026-W38", "2026-W39"] and info["rows"] == 160
    assert info["source_row_keys"] == sorted(rows[rows["seed"] == 0]["key"]) and 0 < info["cases"] < 160
    p = cal.transform(np.array([0.1, 0.5, 0.9]))
    assert p[0] < p[1] < p[2]                                                # a calibrator learns that higher scores are riskier


def test_a_calibrator_with_one_class_stops_the_freeze(monkeypatch):
    toy_winners()
    d = paths.get_prediction_path("predictor", "k1")
    d.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"row_key": "k1", "pc_key": ["a", "b"], "ref_day": "2026-09-19", "label": [0, 0], "score": [0.1, 0.2]}).to_parquet(d, index=False)
    monkeypatch.setattr(results, "chosen_rows", lambda contest, scale, body=None, hashes=True: pd.DataFrame([{"key": "k1", "fold": "2026-W39", "seed": 0}]))
    with pytest.raises(FreezeError, match="one class only"):
        calibrate.fit("B", "predictor", "full", "platt", 0)


def test_no_counted_row_of_the_seed_stops_the_freeze(monkeypatch):
    toy_winners()
    monkeypatch.setattr(results, "chosen_rows", lambda contest, scale, body=None, hashes=True: pd.DataFrame())
    with pytest.raises(FreezeError, match="no counted row of seed 0"):
        calibrate.fit("B", "predictor", "full", "platt", 0)


def test_no_calibration_winner_stops_the_freeze():
    with pytest.raises(FreezeError, match="names no calibration method"):
        calibrate.method_of("full", FCFG)


# ---------------------------------------------------------------------------------------------------- the frozen classes
def toy_risk(columns=None, detectors=None):
    cols = columns or F.FEATURE_COLS
    rng = np.random.RandomState(1)
    x = rng.rand(120, len(cols))
    y = (x[:, 0] + 0.2 * rng.rand(120) > 0.7).astype(int)
    cal = CAL.make("platt").fit(np.clip(x[:, 0], 0, 1), y)
    return frozen.FrozenRisk("B", "logistic_regression", {}, False, cols, LogisticRegression().fit(x, y), cal, detectors, {"seed": 0}), x


def test_a_frozen_risk_scores_a_table_and_calibrates_its_score():
    model, x = toy_risk()
    table = pd.DataFrame(x, columns=F.FEATURE_COLS)
    raw, risk = model.score_table(table), model.risk_table(table)
    assert raw.shape == (120,) and ((raw > 0) & (raw < 1)).all() and ((risk >= 0) & (risk <= 1)).all()
    assert model.feature_names_in_ == F.FEATURE_COLS and model.kind == "risk"
    assert np.isnan(model.calibrate(np.array([np.nan, 0.5]))[0]) and not np.isnan(model.calibrate(np.array([np.nan, 0.5]))[1])


def test_a_frozen_risk_names_the_columns_a_table_lacks():
    model, x = toy_risk()
    with pytest.raises(ValueError, match="lacks column"):
        model.score_table(pd.DataFrame(x[:, :5], columns=F.FEATURE_COLS[:5]))


class _Det:
    """A stand-in detector: the score of a row is its first input (higher = more unusual); a row with a missing first input has no score."""

    def score(self, views):
        return views.x135()[:, 0]


def test_a_frozen_risk_with_detectors_computes_the_score_columns_of_a_plus_b():
    det = frozen.FrozenDetector("metric_detectors", "iforest__aaaa1111", "iforest", {"k": 1}, {}, _Det())
    cols = F.FEATURE_COLS + [det.column]
    rng = np.random.RandomState(2)
    x = rng.rand(100, len(cols))
    y = (x[:, -1] > 0.6).astype(int)
    model = frozen.FrozenRisk("A+B", "logistic_regression", {}, False, cols, LogisticRegression().fit(x, y), CAL.make("none").fit(x[:, 0], y), [det], {})
    table = pd.DataFrame(x[:, : len(F.FEATURE_COLS)], columns=F.FEATURE_COLS)
    assert det.column == "ab_metric_detectors__iforest__aaaa1111"
    np.testing.assert_allclose(det.score(table), table[F.FEATURE_COLS[0]].to_numpy())
    assert model.score_table(table).shape == (100,)


def test_a_frozen_fusion_scores_through_its_detectors_and_combiner():
    from ew.fusion.average import AverageFusion
    from ew.fusion.base import FusionData
    d1 = frozen.FrozenDetector("metric_detectors", "iforest__aaaa1111", "iforest", {}, {}, _Det())
    rng = np.random.RandomState(3)
    x = rng.rand(60, len(F.FEATURE_COLS))
    table = pd.DataFrame(x, columns=F.FEATURE_COLS).assign(pc_key=[f"p{i}" for i in range(60)], ref_day="2026-09-19")
    keys = table[["pc_key", "ref_day"]].assign(ref_day=pd.to_datetime(table["ref_day"]))
    data = FusionData(keys, np.zeros(60, dtype=int), x[:, :1], np.zeros((60, 0)), [d1.column], [])
    comb = AverageFusion({}).fit(data, 0)
    model = frozen.FrozenFusion("A", "average", {}, "top1", [d1], 1, comb, CAL.make("none").fit(x[:, 0], (x[:, 0] > 0.5).astype(int)), {})
    s = model.score_table(table)
    assert s.shape == (60,) and np.corrcoef(s, x[:, 0])[0, 1] > 0.99          # one detector: the fused score follows it
    assert model.feature_names_in_ == [d1.column] and model.kind == "fusion"
    assert ((model.risk_table(table) >= 0) & (model.risk_table(table) <= 1)).all()


# ---------------------------------------------------------------------------------------------------- files, manifests, marker
def test_a_model_file_has_a_manifest_and_a_changed_file_is_refused(temp_root):
    model, _ = toy_risk()
    manifest.save_model("A+B", model, "full", 3)
    mp = manifest.write_model_manifest("A+B", "full", {"scale": "full"})
    assert paths.get_model_dir("A+B") == temp_root / "models" / "A_plus_B" and mp.is_file()
    body = json.loads(mp.read_text())
    assert body["variant"] == "A+B" and len(body["sha256"]) == 64 and body["bytes"] > 0 and body["scale"] == "full"
    loaded = predict.load_model("A+B")
    assert loaded.variant == "B" and loaded.feature_names_in_ == F.FEATURE_COLS            # the toy object is named B inside; the folder is the variant's
    mp.write_text(json.dumps({**body, "sha256": "0" * 64}))
    with pytest.raises(ValueError, match="does not match its manifest"):
        predict.load_model("A+B")


def test_a_stored_model_file_is_never_overwritten(temp_root):
    model, _ = toy_risk()
    manifest.save_model("B", model, "full", 3)
    with pytest.raises(FileExistsError):
        manifest.save_model("B", model, "full", 3)
    manifest.write_model_manifest("B", "full", {})
    with pytest.raises(FileExistsError):
        manifest.write_model_manifest("B", "full", {})


def test_the_manifest_lists_every_file_and_catches_a_change_a_missing_file_and_a_new_file(temp_root):
    model, _ = toy_risk()
    for v in ("B", "A"):
        manifest.save_model(v, model, "full", 3)
        manifest.write_model_manifest(v, "full", {})
    manifest.atomic_write_new(paths.get_freeze_record_path("full"), b"{}")
    manifest.save_model("B", model, "smoke", 3)                                              # another scale's folder is not part of the full manifest
    m = manifest.write_models_manifest("full")
    lines = m.read_text().splitlines()
    assert [ln.partition("  ")[2] for ln in lines] == ["A/manifest.json", "A/model.joblib", "B/manifest.json", "B/model.joblib", "freeze_record.json"]
    assert manifest.verify("full") == []
    (paths.get_model_dir("B") / "model.joblib").write_bytes(b"changed")
    assert manifest.verify("full") == ["B/model.joblib does not match its hash"]
    (paths.get_model_dir("A") / "model.joblib").unlink()
    (paths.get_models_dir("full") / "extra.txt").write_text("x")
    problems = manifest.verify("full")
    assert "A/model.joblib is listed but missing" in problems and "extra.txt is not listed" in problems
    with pytest.raises(FileExistsError):
        manifest.write_models_manifest("full")


def test_verify_says_when_there_is_no_manifest(temp_root):
    assert manifest.verify("full") == ["MANIFEST.sha256 does not exist"]


def test_the_freeze_marker_is_created_once(temp_root):
    m = manifest.write_marker({"scale": "full"})
    assert m == temp_root / "data" / "cases" / "freeze.marker" and json.loads(m.read_text()) == {"scale": "full"}
    with pytest.raises(FileExistsError):
        manifest.write_marker({"scale": "full"})


def test_the_code_hash_of_the_freeze_is_a_sha256_of_its_files():
    h = manifest.code_hash()
    assert len(h) == 64 and h == manifest.code_hash()
