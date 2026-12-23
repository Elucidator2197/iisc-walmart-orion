"""PREPLAN step 1 tests: (a) a setting with an inner search (the weight of the weighted rank average, the C that stacking picks by cross-validation) stores the values it chose in its
row; (b) a setting whose parameters cannot be resolved before fitting (a PCA kept by variance, the vocabulary of a sequence model, the size of a network) stores the resolved values after
the fit. Each is checked on synthetic data (unit level) and on the stored rows of the smoke slice (read only; skipped with a reason if no smoke row exists)."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from ew.contest import results
from tests.fixtures import synthetic_checks as SC

INNER_SEARCH = {("fusion", "weighted_rank_average"): ("weight_on_log", "train_auc_at_weight"), ("fusion", "stacking"): ("C_chosen", "coef")}
RESOLVED_AFTER_FIT = {("metric_detectors", "pca"): ("components_kept",), ("seq_detectors", "markov"): ("templates_in_vocabulary", "training_events"),
                      ("seq_detectors", "lstm"): ("templates_in_vocabulary", "training_events"), ("metric_detectors", "autoencoder"): ("torch_parameters",),
                      ("metric_detectors", "half_space_trees"): ("nodes_per_tree", "size_limit_rows"), ("log_detectors", "count_pca"): ("model__n_components",)}


def fusion_data(k=3, n=300):
    from ew.fusion.base import FusionData
    rng = np.random.RandomState(1)
    y = (rng.rand(n) < 0.2).astype(int)
    y[:5], y[5:10] = 1, 0
    m, l = rng.rand(n, k) + 0.6 * y[:, None], rng.rand(n, k) + 0.3 * y[:, None]
    return FusionData(pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-05")}), y, m, l, [f"m{i}" for i in range(k)], [f"l{i}" for i in range(k)])


@pytest.fixture(scope="module")
def smoke_copy(tmp_path_factory):
    """A copy of the real results/ (the stored smoke rows) in a temporary folder; the real folder is only read."""
    from tests.fixtures import smoke_root
    root = tmp_path_factory.mktemp("smoke_copy")
    smoke_root.fill_root(root, with_data=False)
    return root / "results"


@pytest.fixture(autouse=True)
def _smoke_results_env(request, monkeypatch):
    if "smoke_copy" in request.fixturenames:
        from ew.core import paths
        monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(request.getfixturevalue("smoke_copy")))


def smoke_rows(contest, candidate):
    rows = results.counted_rows(contest, "smoke")                                    # the rows that count: status ok and the current code, config and frame hash
    if rows is None or rows.empty:
        pytest.skip(f"no stored row of {contest}")
    r = rows[(rows["scale"] == "smoke") & (rows["status"] == "ok") & (rows["candidate"] == candidate)]
    if r.empty:
        pytest.skip(f"no ok smoke row of {contest}/{candidate}: run `make smoke`")
    return r


# ------------------------------------------------------------------------------------------------ (a) inner searches
def test_weighted_rank_average_stores_the_weight_it_picked_inside_the_fit():
    from ew.fusion.weighted_rank_average import WeightedRankAverageFusion
    d = fusion_data()
    for step in (0.1, 0.25, 0.5):
        c = WeightedRankAverageFusion({"weight_step": step}).fit(d, 0)
        r = c.resolved_params()
        assert r["weight_on_log"] in [round(i * step, 6) for i in range(int(round(1 / step)) + 1)] and 0.5 <= r["train_auc_at_weight"] <= 1.0
        assert r["weight_step"] == step                                              # the setting's own value is kept beside the chosen weight


def test_stacking_stores_the_C_it_chose_by_cross_validation():
    from ew.fusion.stacking import StackingFusion
    d = fusion_data()
    for Cs in ([0.01, 0.1, 1.0, 10.0], [0.001, 0.01, 0.1, 1.0, 10.0, 100.0]):
        r = StackingFusion({"Cs": Cs, "cv": 3}).fit(d, 0).resolved_params()
        assert r["C_chosen"] in Cs and len(r["coef"]) == 6 and r["Cs"] == Cs and r["cv"] == 3


@pytest.mark.parametrize("key", list(INNER_SEARCH))
def test_smoke_rows_of_an_inner_search_hold_the_chosen_values(smoke_copy, key):
    contest, cand = key
    for r in smoke_rows(contest, cand).itertuples():
        resolved = json.loads(r.params_json)["resolved"]
        for k in INNER_SEARCH[key]:
            assert k in resolved and resolved[k] is not None, f"{contest}/{cand}: the row does not store {k}"
    if cand == "weighted_rank_average":
        assert all(0.0 <= json.loads(r.params_json)["resolved"]["weight_on_log"] <= 1.0 for r in smoke_rows(contest, cand).itertuples())
    else:
        assert all(json.loads(r.params_json)["resolved"]["C_chosen"] in (0.01, 0.1, 1.0, 10.0, 0.001, 100.0) for r in smoke_rows(contest, cand).itertuples())


# ------------------------------------------------------------------------------------------------ (b) resolved only after the fit
def test_pca_by_variance_resolves_the_number_of_components_only_after_the_fit():
    from ew.detectors.metric.pca import PCADetector
    views, _ = SC.detector_views()
    det = PCADetector({"mode": "variance", "value": 0.9})
    assert not hasattr(det, "model")                                                  # nothing is resolved before the fit
    det.fit(views, 0)
    r = det.resolved_params()
    assert r["model__n_components"] == 0.9 and isinstance(r["components_kept"], int) and 1 <= r["components_kept"] <= 135
    assert det.model.explained_variance_ratio_.sum() >= 0.9 - 1e-9


def test_sequence_models_store_the_vocabulary_and_the_events_they_were_fitted_on():
    from ew.detectors.candidates import registry
    views, _ = SC.log_views()
    seq = SC.seq_data()
    for name, p in (("markov", {"order": 2, "smoothing": 0.5}), ("lstm", {"embedding": 8, "hidden": 16, "context": 5, "epochs": 1, "score": "mean_surprise"})):
        det = registry()[name](p, seq)
        det.fit(views, 0)
        r = det.resolved_params()
        assert r["templates_in_vocabulary"] > 0 and r["training_events"] > 0, name


def test_a_network_stores_its_number_of_parameters_after_the_fit():
    from ew.detectors.metric.autoencoder import AutoencoderDetector
    views, _ = SC.detector_views()
    det = AutoencoderDetector({"hidden": 16, "bottleneck": 4, "epochs": 1, "depth": 2, "dropout": 0.1})
    det.fit(views, 0)
    r = det.resolved_params()
    d, h, b = 135, 16, 4
    expected = (d * h + h) + (h * h + h) + (h * b + b) + (b * h + h) + (h * h + h) + (h * d + d)          # 135->16->16->4->16->16->135
    assert r["torch_parameters"] == expected and r["device"] == "cpu"


@pytest.mark.parametrize("key", list(RESOLVED_AFTER_FIT))
def test_smoke_rows_hold_the_values_resolved_after_the_fit(smoke_copy, key):
    contest, cand = key
    for r in smoke_rows(contest, cand).itertuples():
        resolved = json.loads(r.params_json)["resolved"]
        for k in RESOLVED_AFTER_FIT[key]:
            assert k in resolved and resolved[k] is not None, f"{contest}/{cand}: the row does not store {k}"


def test_every_ok_smoke_row_of_every_contest_stores_resolved_values_beyond_its_setting(smoke_copy):
    """The row schema keeps 'the full resolved settings (every library default included)': for the contests that fit a library model the resolved block is longer than the setting."""
    checked = 0
    for contest in ("predictor", "metric_detectors", "log_detectors", "fusion", "label_classifier", "fix_classifier"):
        rows = results.counted_rows(contest, "smoke")
        if rows is None or rows.empty:
            continue
        ok = rows
        for r in ok.itertuples():
            body = json.loads(r.params_json)
            if r.candidate in ("simple_rule_volume", "simple_rule_any_critical", "average", "maximum", "geometric_mean", "noisy_or", "rank_average", "unusual_count", "cusum", "zscore", "ewma",
                               "most_common_fix", "nearest_tickets", "hybrid_text_telemetry", "rate_zscore", "rate_cusum", "count_rarity"):
                continue
            assert body.get("resolved"), f"{contest}/{r.candidate}: no resolved block"
            assert len(body["resolved"]) > len(body["setting"]) or r.candidate in ("dummy_prior",), f"{contest}/{r.candidate}: resolved block holds nothing beyond the setting"
            checked += 1
    if not checked:
        pytest.skip("no smoke rows: run `make smoke`")
