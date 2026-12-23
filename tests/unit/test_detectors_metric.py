"""Unit tests of the metric detectors: hand-worked CUSUM, z-score and EWMA; one finite score per row; fitting never sees validation rows."""

import copy

import numpy as np
import pandas as pd
import pytest

from ew.cases import features as F
from ew.cases import provider as P
from ew.core import config
from ew.detectors import base as DB
from ew.detectors import candidates as DC
from ew.detectors.base import RowViews
from ew.detectors.metric.cusum import cusum_score
from ew.detectors.metric.ewma import ewma_score
from ew.detectors.metric.zscore import zscore_score
from tests.fixtures.tables import fold_pair

N_READ = 15


def series(vals0, days=None):
    """[1, days, 15]: reading 0 follows vals0, the other readings are constant 0."""
    a = np.zeros((1, len(vals0), N_READ))
    a[0, :, 0] = vals0
    return a


# ------------------------------------------------------------------------------------------------ hand-worked examples
def test_cusum_hand_worked():
    # base = first 3 days = 10, 10, 10: mean 10, sd floor = 0.1 * 10 + 0.001 = 1.001. Rest: 10, 12, 14, 14, 10.
    # z = 0, 1.998, 3.996, 3.996, 0. k = 0.5. S: 0 -> 0 (max(0, -0.5)); 1.498; 4.994; 8.490; 7.990. h = 4: S > 4 on rest days 3, 4, 5 (index 2, 3, 4)
    # reading 0 alarms; the other readings are flat (z = 0, S = 0). Latest alarm = last rest day: recency 1 / (1 + 0) = 1. Score = 1 + 1 = 2.
    s = cusum_score(series([10, 10, 10, 10, 12, 14, 14, 10]), base_days=3, k=0.5, h=4)
    assert s[0] == pytest.approx(2.0)
    # the same series, alarms end earlier: rest 10, 12, 14, 10, 10 -> S: 0; 1.498; 4.994 (alarm); 4.494 (alarm); 3.994 (no). Latest alarm idx 3 of 0..4: recency 1/(1+1) = 0.5
    s2 = cusum_score(series([10, 10, 10, 10, 12, 14, 10, 10]), base_days=3, k=0.5, h=4)
    assert s2[0] == pytest.approx(1.5)
    # no movement: no alarm, score 0
    assert cusum_score(series([10] * 8), 3, 0.5, 4)[0] == 0.0


def test_cusum_stronger_threshold_and_two_readings():
    a = series([10, 10, 10, 10, 12, 14, 14, 10])
    assert cusum_score(a, 3, 0.5, 5)[0] == pytest.approx(2.0)        # S peaks at 8.49: still above h = 5
    a[0, :, 1] = [5, 5, 5, 5, 5, 5, 5, 5]
    a[0, 4:, 1] = 9                                                   # reading 1 jumps by 4 on every rest day: z = 4 / 0.501 = 7.98
    s = cusum_score(a, 3, 0.5, 4)
    assert s[0] == pytest.approx(3.0)                                 # both readings alarm (2) + recency of the latest alarm (rest day 5 -> 1.0)


def test_zscore_hand_worked():
    # base 7 days = 10 (MAD 0, scale floor 0.1 * 10 + 0.001 = 1.001); rest 36 days: five days at 20 -> z = 10 / 1.001 = 9.99 > k
    v = [10] * 7 + [10] * 20 + [20] * 5 + [10] * 11
    s = series(v)
    assert zscore_score(s, k=3, combine="max")[0] == 5.0
    assert zscore_score(s, k=3, combine="mean_top3")[0] == pytest.approx(5.0 / 3.0)       # counts 5, 0, 0, ...: top three = 5, 0, 0
    a = series(v)
    a[0, 7 + 20:7 + 22, 1] = 30                                      # reading 1: two days beyond
    a[0, 7 + 20:7 + 23, 2] = 30                                      # reading 2: three days beyond
    assert zscore_score(a, k=3, combine="mean_top3")[0] == pytest.approx((5 + 3 + 2) / 3.0)
    assert zscore_score(a, k=3, combine="max")[0] == 5.0
    assert zscore_score(series([10] * 43), 2, "max")[0] == 0.0


def test_zscore_uses_median_and_mad_so_one_odd_base_day_does_not_hide_a_shift():
    base = [10, 10, 10, 10, 10, 10, 50]                              # one wild base day: median 10, MAD 0
    s = series(base + [10] * 30 + [20] * 6)
    assert zscore_score(s, 3, "max")[0] == 6.0


def test_ewma_hand_worked():
    # lambda 0.2, L 3: limit = 3 * sqrt(0.2 / 1.8) = 1.0. Base 7 days = 10 (sd 1.001); rest: 10, 12, 12, 12, 12, 10 -> z = 0, 2, 2, 2, 2, 0 (approx)
    # e: 0, 0.4, 0.72, 0.976, 1.181, 0.945  -> only the fifth rest day is above 1.0
    v = [10] * 7 + [10] + [10 + 2 * 1.001] * 4 + [10]
    s = ewma_score(series(v), lam=0.2, limit_l=3.0)
    assert s[0] == 1.0
    assert ewma_score(series([10] * 20), 0.2, 3.0)[0] == 0.0
    # a step of 5 sd that lasts: e_t = 5 (1 - 0.8^t) crosses 1.0 at t = 2 (0.9 not yet, 1.64 yes) and stays: 10 of 12 days above
    v2 = [10] * 7 + [10 + 5 * 1.001] * 12
    assert ewma_score(series(v2), 0.2, 3.0)[0] == 11.0              # t = 1: 1.0 is not above 1.0; t = 2..12 above


def test_direction_of_inputs_and_worse_sign():
    assert DB.worse_sign("perf_score", "mean") == -1.0 and DB.worse_sign("perf_score", "std") == 1.0
    assert DB.worse_sign("cpu_util", "slope") == 1.0 and DB.worse_sign("disk_free", "delta") == -1.0
    s = DB.input_signs()
    assert len(s) == 135 and s[F.FEATURE_COLS.index("perf_score_mean")] == -1.0 and s[F.FEATURE_COLS.index("perf_score_cusum")] == 1.0


def test_oof_groups_are_five_hash_groups_stable_per_pc():
    keys = [f"pc_{i:06d}" for i in range(5000)]
    g = DB.oof_groups(keys)
    assert set(g) == {0, 1, 2, 3, 4} and (np.bincount(g) > 800).all() and (np.bincount(g) < 1200).all()
    assert (DB.oof_groups(keys) == g).all() and DB.oof_group(keys[7]) == g[7]


def test_c6_filler_fills_a_missing_reading_from_a_donor_and_never_with_zero():
    rng = np.random.RandomState(0)
    x = rng.rand(100, 135) + 5.0
    x[0, 9:18] = np.nan                                             # reading 1 missing for the whole window
    x[1, 3] = np.nan                                                # one summary missing: the median
    f = DB.C6Filler().fit(x)
    keys = pd.DataFrame({"pc_key": [f"p{i}" for i in range(100)], "ref_day": "2026-09-01"})
    z = f.transform(x, keys)
    assert not np.isnan(z).any() and (z[0, 9:18] > 4).all()         # a donor block (values around 5-6), not 0
    assert z[1, 3] == pytest.approx(np.nanmedian(x[:, 3]))
    z2 = f.transform(x[:5], keys.iloc[:5])
    assert np.array_equal(z[0], z2[0])                              # the donor depends on the row, not on the other rows


# ------------------------------------------------------------------------------------------------ the detectors on a synthetic fold
CFG = config.load_contest_config("metric_detectors")
D = CFG["detectors"]
ROW_PARAMS = {"iforest": {"n_estimators": 30, "max_samples": 256, "max_features": 1.0}, "pca": {"mode": "variance", "value": 0.9},
              "unusual_count": {"percentile": 90}, "lof": {"n_neighbors": 20}, "ocsvm": {"nu": 0.05, "gamma": "scale"},
              "autoencoder": {"bottleneck": 4, "hidden": 32, "epochs": 2}}


@pytest.mark.parametrize("name", list(ROW_PARAMS))
def test_row_detectors_give_one_finite_score_per_row_and_rank_the_cases_higher(name):
    train, valid = fold_pair(900, 400, 3)
    valid = valid.copy()
    valid.loc[valid["label"] == 1, F.FEATURE_COLS[:30]] += 5.0      # cases drift on 30 inputs: an unsupervised detector can see it
    dec = DC.registry()[name](ROW_PARAMS[name])
    healthy = train[train["label"] == 0].reset_index(drop=True)
    dec.fit(RowViews(healthy, D), 0)
    s = dec.score(RowViews(valid, D))
    assert s.shape == (len(valid),) and np.isfinite(s).all()
    from sklearn.metrics import roc_auc_score
    assert roc_auc_score(valid["label"], s) > 0.55                  # input 0 shifts for the cases: an unusual reading
    assert isinstance(dec.resolved_params(), dict) and len(dec.resolved_params()) >= 1


def test_deep_detector_records_one_thread_and_the_device():
    train, valid = fold_pair(500, 200, 4)
    dec = DC.registry()["autoencoder"](ROW_PARAMS["autoencoder"])
    dec.fit(RowViews(train[train["label"] == 0].reset_index(drop=True), D), 0)
    r = dec.resolved_params()
    assert r["torch_num_threads"] == 1 and r["device"] == "cpu" and r["fit_seconds"] >= 0 and r["torch_parameters"] > 0


def test_a_missing_reading_is_filled_by_rule_c6_not_zero_in_row_detectors():
    train, valid = fold_pair(600, 100, 5)
    valid = valid.copy()
    valid.loc[valid.index[:10], F.FEATURE_COLS[9:18]] = np.nan
    dec = DC.registry()["iforest"](ROW_PARAMS["iforest"]).fit(RowViews(train[train["label"] == 0].reset_index(drop=True), D), 0)
    s = dec.score(RowViews(valid, D))
    assert np.isfinite(s).all()
    zero = valid.copy()
    zero.loc[zero.index[:10], F.FEATURE_COLS[9:18]] = 0.0
    assert not np.allclose(dec.score(RowViews(zero, D))[:10], s[:10])       # zero is not what the missing reading was filled with


# ------------------------------------------------------------------------------------------------ fitting never sees validation rows
def test_fitting_never_sees_validation_rows_and_a_random_validation_set_changes_nothing_in_the_fit():
    cfg = copy.deepcopy(CFG)
    cand = DC.make_candidates(cfg)["iforest"]
    train, valid = fold_pair(700, 300, 6)
    fitted, seen = [], []
    orig = DC.registry()["iforest"].fit

    def spy(self, views, seed):
        seen.append(views.table[["pc_key", "ref_day", "label"]].copy())
        out = orig(self, views, seed)
        fitted.append(self)
        return out
    import ew.detectors.metric.iforest as mod
    mod.IsolationForestDetector.fit = spy
    try:
        params = {"n_estimators": 20, "max_samples": 256, "max_features": 1.0}
        cand.fit_score(train, valid, params, 0)
        rnd = valid.copy()
        rnd[F.FEATURE_COLS] = np.random.RandomState(9).randn(len(rnd), 135)
        rnd["label"] = np.random.RandomState(9).randint(0, 2, len(rnd))
        cand.fit_score(train, rnd, params, 0)
    finally:
        mod.IsolationForestDetector.fit = orig
    assert len(seen) == 2
    for t in seen:
        assert (t["label"] == 0).all() and not set(t["pc_key"]) & set(valid["pc_key"])        # healthy training rows only
        assert len(t) == int((train["label"] == 0).sum())
    probe = RowViews(train.iloc[:100], D)
    assert np.array_equal(fitted[0].score(probe), fitted[1].score(probe))                      # the fitted object is identical
