"""ROUNDS step 0b: every fusion method puts the detector scores on a common scale before it combines them, so a detector whose scores are 1,000 times larger than another's
does not dominate the fused score. The common scale is the percentile of the TRAINING out-of-fold distribution (ew.fusion.base.Ecdf) for every method except the two
rank methods, which use the rank inside the rows being scored (docs/build_log/FUSION_SCALING.md). Synthetic scores only."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from ew.core import config
from ew.contest.grid import expand_grid
from ew.fusion.base import FusionData
from ew.fusion.contest import registry

SCALE = 1000.0


def make(n, seed, scale_b=1.0, informative=True):
    """Two metric detectors on different scales (a: 0..1, b: scale_b times as large) and no log detector; the label depends on both."""
    rng = np.random.RandomState(seed)
    y = rng.randint(0, 2, n)
    a = rng.rand(n) + (0.6 * y if informative else 0.0)
    b = rng.rand(n) + (0.6 * y if informative else 0.0)
    keys = pd.DataFrame({"pc_key": [f"pc_{i}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-01")})
    return FusionData(keys, y, np.column_stack([a, b * scale_b]), np.zeros((n, 0)), ["a", "b"], [])


def first_params(name):
    s = [x for x in expand_grid(config.load_contest_config("fusion")) if x.candidate_name == name][0]
    return {k: v for k, v in s.params.items() if k != "inputs"}


def fused(name, scale_b):
    params = first_params(name)
    if "n_estimators" in params:
        params = {**params, "n_estimators": 30}
    if "hidden" in params:
        params = {**params, "hidden": [4]}
    comb = registry()[name](params)
    comb.fit(make(600, 1, scale_b), seed=0)
    return comb.score(make(300, 2, scale_b))


@pytest.mark.parametrize("name", sorted(registry()))
def test_a_detector_1000_times_larger_gives_the_same_fused_score(name):
    """The fused score may not depend on the unit of a detector: scaling one detector's scores (in the training and the validation rows alike) changes nothing."""
    same = fused(name, 1.0)
    big = fused(name, SCALE)
    assert np.allclose(same, big, atol=1e-9, equal_nan=True), name


@pytest.mark.parametrize("name", ["average", "maximum", "geometric_mean", "noisy_or", "rank_average"])
def test_the_larger_detector_does_not_dominate_the_weight_free_methods(name):
    """Without a common scale, the maximum or the average of (a, 1000 b) is b almost everywhere. After scaling, neither detector decides more than about half of the rows."""
    d = make(400, 3, SCALE)
    comb = registry()[name]({})
    comb.fit(make(600, 1, SCALE), seed=0)
    s = comb.score(d)
    ra = pd.Series(d.metric[:, 0]).rank().to_numpy()
    rb = pd.Series(d.metric[:, 1]).rank().to_numpy()
    ca, cb = np.corrcoef(s, ra)[0, 1], np.corrcoef(s, rb)[0, 1]
    assert abs(ca - cb) < 0.15, f"{name}: fused score follows one detector (corr {ca:.2f} vs {cb:.2f})"
    assert min(ca, cb) > 0.4


def test_the_validation_scale_is_the_training_distribution_for_the_percentile_methods():
    """The percentile of a validation score is read from the training out-of-fold distribution, unchanged: the same validation row gets the same percentile whatever other validation rows are scored with it."""
    comb = registry()["average"]({})
    tr = make(500, 1)
    comb.fit(tr, seed=0)
    va = make(200, 2)
    full = comb.score(va)
    half = comb.score(va.subset(np.arange(200) < 100))
    assert np.allclose(full[:100], half)


def test_the_two_rank_methods_rank_inside_the_rows_being_scored_a_documented_exception():
    """rank_average and weighted_rank_average use the rank inside the scored rows (PLAN 5.4); the same row's score changes when the other rows change. This is the documented exception (OQ-78)."""
    comb = registry()["rank_average"]({})
    comb.fit(make(500, 1), seed=0)
    va = make(200, 2)
    assert not np.allclose(comb.score(va)[:100], comb.score(va.subset(np.arange(200) < 100)))
