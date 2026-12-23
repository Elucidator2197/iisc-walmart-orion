"""Half-Space Trees is a PROJECT IMPLEMENTATION (ew/detectors/metric/half_space_trees.py; no outside reference to compare with), so this test checks the one property that matters: planted
synthetic outliers are ranked above inliers, for several tree counts and heights, and a row far outside the healthy range scores higher than the typical healthy row."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from ew.cases import features as F
from ew.detectors.base import RowViews
from ew.detectors.metric.half_space_trees import HalfSpaceTreesDetector


def table(x, label):
    t = pd.DataFrame(x, columns=F.FEATURE_COLS)
    t["pc_key"] = [f"p{i}" for i in range(len(x))]
    t["ref_day"] = pd.Timestamp("2026-09-05")
    t["label"] = label
    return t


def planted(n_in=600, n_out=60, seed=0, shift=6.0):
    rng = np.random.RandomState(seed)
    inl = rng.randn(n_in, len(F.FEATURE_COLS))
    out = rng.randn(n_out, len(F.FEATURE_COLS))
    out[:, :20] += shift                                          # the outliers are far from the healthy cloud in 20 of the 135 inputs
    return inl, out


@pytest.mark.parametrize("params", [{"n_trees": 25, "height": 8, "window": 400, "size_limit": 0.1}, {"n_trees": 50, "height": 10, "window": 600, "size_limit": 0.1},
                                    {"n_trees": 100, "height": 12, "window": 600, "size_limit": 0.05}])
def test_planted_outliers_rank_above_inliers(params):
    train, out = planted()
    healthy = train[:500]
    det = HalfSpaceTreesDetector(params).fit(RowViews(table(healthy, 0), {}), 0)
    test_in = train[500:]
    x = np.vstack([test_in, out])
    y = np.r_[np.zeros(len(test_in)), np.ones(len(out))]
    s = det.score(RowViews(table(x, y), {}))
    assert s.shape == (len(x),) and np.isfinite(s).all()
    assert roc_auc_score(y, s) > 0.95
    assert np.median(s[y == 1]) > np.median(s[y == 0])


def test_a_stronger_outlier_scores_higher_than_a_weaker_one_and_the_fit_is_deterministic():
    train, _ = planted()
    p = {"n_trees": 50, "height": 10, "window": 500, "size_limit": 0.1}
    views = RowViews(table(train, 0), {})
    a, b = HalfSpaceTreesDetector(p).fit(views, 3), HalfSpaceTreesDetector(p).fit(views, 3)
    probe = np.zeros((3, len(F.FEATURE_COLS)))
    probe[1, :20] = 3.0
    probe[2, :20] = 8.0
    s = a.score(RowViews(table(probe, 0), {}))
    assert s[0] < s[1] < s[2]
    assert np.array_equal(s, b.score(RowViews(table(probe, 0), {})))
    assert a.resolved_params()["nodes_per_tree"] == 2 ** 11 - 1


def test_the_docs_call_it_a_project_implementation():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    assert "project implementation" in (root / "src/ew/detectors/metric/half_space_trees.py").read_text().lower()
    assert "project implementation" in (root / "docs" / "PLAN.md").read_text().lower()
    assert "project implementation" in (root / "docs" / "PARAMETERS.md").read_text().lower()
    assert "project implementation" in (root / "configs" / "report.yaml").read_text().lower()
