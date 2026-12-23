"""Unit tests: the first plan's 12 families, their 393 settings and 87 Tier 1 settings (counts per family; since EXTENDED_GRIDS they are the first settings of their families, followed
by Tier 2 extensions and 14 more families: tests/unit/test_extended_grids.py), the reference setting, and one fit per family through the candidate on a synthetic fold."""

import json

import numpy as np
import pytest

from ew.contest.grid import expand_grid
from ew.core import config
from ew.predictor import families
from tests.fixtures.tables import fold_pair

FAMILIES = ["dummy_prior", "gaussian_nb", "logistic_regression", "linear_svm", "sgd", "knn", "decision_tree", "random_forest",
            "extra_trees", "hist_gradient_boosting", "lightgbm", "xgboost"]
ALL = [1, 4, 32, 16, 72, 16, 48, 48, 24, 36, 48, 48]
TIER1 = [1, 4, 12, 4, 8, 4, 6, 12, 4, 8, 8, 16]


@pytest.fixture(scope="module")
def cfg():
    return config.load_contest_config("predictor")


def first_plan(cfg):
    """The first plan's settings: the first ALL[i] settings of family i (new settings are appended after them)."""
    settings = expand_grid(cfg)
    return {f: [s for s in settings if s.candidate_name == f][:n] for f, n in zip(FAMILIES, ALL)}


def test_family_order_and_counts_per_family(cfg):
    assert [c["name"] for c in cfg["candidates"]][:12] == FAMILIES
    first = first_plan(cfg)
    got = [len(first[f]) for f in FAMILIES]
    assert got == ALL and sum(got) == 393
    assert len(expand_grid(cfg)) > 393 and len(cfg["candidates"]) == 26


def test_tier_1_counts_per_family(cfg):
    first = first_plan(cfg)
    got = [sum(s.tier == 1 for s in first[f]) for f in FAMILIES]
    assert got == TIER1 and sum(got) == 87
    assert {s.tier for s in expand_grid(cfg)} == {1, 2}
    # the settings added after the first plan's are Tier 2 for these 12 families
    settings = expand_grid(cfg)
    assert all(s.tier == 2 for f in FAMILIES for s in [x for x in settings if x.candidate_name == f][ALL[FAMILIES.index(f)]:])


def test_exactly_one_reference_the_random_forest_of_gate_g3(cfg):
    refs = [s for s in expand_grid(cfg) if s.reference]
    assert len(refs) == 1 and refs[0].candidate_name == "random_forest" and refs[0].tier == 1
    p = refs[0].params
    assert (p["n_estimators"], p["max_depth"], p["min_samples_leaf"], p["max_features"], p["class_weight"]) == (400, None, 5, "sqrt", "balanced")
    assert p["profile_codes"] is False


def test_every_setting_has_profile_codes_no_and_settings_are_unique(cfg):
    settings = expand_grid(cfg)
    assert all(s.params["profile_codes"] is False for s in settings)
    keys = {(s.candidate_name, json.dumps(s.params, sort_keys=True)) for s in settings}
    assert len(keys) == len(settings) > 393


def test_tier_1_subsets_match_the_plan_table(cfg):
    by = {}
    for s in expand_grid(cfg):
        by.setdefault(s.candidate_name, []).append(s)
    lr = [s.params for s in by["logistic_regression"] if s.tier == 1]
    assert {p["C"] for p in lr} == {0.1, 1, 10} and {p["penalty"] for p in lr} == {"l1", "l2"}
    assert {p["class_weight"] for p in lr} == {"balanced", None}
    sgd = [s.params for s in by["sgd"] if s.tier == 1]
    assert {p["loss"] for p in sgd} == {"log_loss"} and {p["penalty"] for p in sgd} == {"l2", "elasticnet"}
    knn = [s.params for s in by["knn"] if s.tier == 1]
    assert {p["n_neighbors"] for p in knn} == {15, 45} and {p["weights"] for p in knn} == {"distance"}
    assert all(p["train_sample"] == 50000 for p in knn)
    xgb = [s.params for s in by["xgboost"] if s.tier == 1]
    assert {p["learning_rate"] for p in xgb} == {0.03} and {p["max_depth"] for p in xgb} == {3, 6}
    lgb = [s.params for s in by["lightgbm"] if s.tier == 1]
    assert {p["class_weight"] for p in lgb} == {None} and {p["num_leaves"] for p in lgb} == {15, 31}
    assert {s.params["var_smoothing"] for s in by["gaussian_nb"][:4]} == {1e-9, 1e-8, 1e-7, 1e-6}


@pytest.mark.parametrize("family", FAMILIES)
def test_first_setting_of_every_family_fits_and_scores_a_synthetic_fold(cfg, family):
    cand = families.make_family_candidates(cfg)[family]
    params = next(s.params for s in expand_grid(cfg) if s.candidate_name == family)
    train, valid = fold_pair()
    preds, metrics, resolved = cand.fit_score(train, valid, params, seed=0)
    assert list(preds.columns) == ["pc_key", "ref_day", "label", "score"] and len(preds) == len(valid)
    assert {"roc_auc", "pr_auc", "threshold", "confusion_matrix", "tier_high", "recall_at_50", "brier"} <= set(metrics)
    assert isinstance(resolved, dict) and len(resolved) > 3
    json.dumps(resolved)                                              # a row can hold it
    if family in ("knn", "sgd"):                                       # 135 inputs, one informative: weak learners
        assert metrics["roc_auc"] > 0.5
    elif family != "dummy_prior":
        assert metrics["roc_auc"] > 0.65
    else:
        assert metrics["roc_auc"] == pytest.approx(0.5)


def test_resolved_parameters_hold_library_defaults_not_in_the_grid(cfg):
    cand = families.make_family_candidates(cfg)["random_forest"]
    params = next(s.params for s in expand_grid(cfg) if s.candidate_name == "random_forest" and s.reference)
    train, valid = fold_pair(300, 150)
    _, _, resolved = cand.fit_score(train, valid, params, seed=0)
    assert resolved["base__clf__n_estimators"] == 400 and resolved["base__clf__bootstrap"] is True
    assert "base__clf__criterion" in resolved and "base__clf__min_samples_split" in resolved and resolved["base__clf__random_state"] == 0


def test_margin_only_models_are_platt_calibrated_and_give_probabilities(cfg):
    m = families.build_model("linear_svm", {"C": 0.1, "class_weight": "balanced", "profile_codes": False}, 0)
    train, valid = fold_pair(400, 100)
    m.fit(families.matrix(train, False), train["label"].to_numpy(int))
    p = m.predict_proba(families.matrix(valid, False))[:, 1]
    assert ((p >= 0) & (p <= 1)).all() and "base__estimator__clf__C" in m.get_params(deep=True)


def test_donor_fill_wraps_every_model():
    from ew.cases.features import DonorFill
    for fam in ("random_forest", "logistic_regression", "xgboost"):
        assert isinstance(families.build_model(fam, {"profile_codes": False}, 0), DonorFill)


def test_knn_trains_on_the_sample_only(cfg):
    cand = families.make_family_candidates(cfg)["knn"]
    train, valid = fold_pair(800, 100)
    t2, _ = cand.prepare(train, valid, {"train_sample": 300, "profile_codes": False}, seed=1)
    assert len(t2) == 300 and len(set(t2["pc_key"]) - set(train["pc_key"])) == 0
