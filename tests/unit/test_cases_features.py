"""Unit tests: window arithmetic, the nine summaries on hand-worked numbers, no look-ahead, donor fill (rule C6)."""

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyClassifier

from ew.cases import features as F
from ew.cases.frame import FrameSettings, settings_from_variant


def test_window_arithmetic_defaults_and_variants():
    s = FrameSettings()
    assert (s.window_days, s.min_days, s.gap_days, s.horizon_days, s.healthy_per_case) == (45, 7, 3, 14, 50)
    assert s.reference_weekday == "saturday" and s.weekday_number == 6 and s.design == "r1"
    assert s.feature_span == 42                      # window ends gap days before the reference day: 45 - 3
    assert settings_from_variant({"window_days": 30, "gap_days": 1}).feature_span == 29
    with pytest.raises(ValueError, match="unknown frame variant"):
        settings_from_variant({"window": 30})


def test_window_includes_both_ends_and_nothing_after_the_end():
    days = pd.date_range("2026-03-01", periods=10)
    tel = pd.DataFrame({"pc_key": "p", "date": days})
    for i, m in enumerate(F.METRICS):
        tel[m] = np.arange(10, dtype=float) + i
    store = F.WindowStore(tel)
    end = F.to_day("2026-03-10")
    d, v = store.window("p", end, 3)                  # days end-3 .. end = 4 days
    assert len(d) == 4 and d[-1] == end and d[0] == end - 3
    d2, _ = store.window("p", F.to_day("2026-03-05"), 3)
    assert d2.max() == F.to_day("2026-03-05")         # nothing after the end enters


def test_nine_summaries_hand_worked():
    vals = np.full((4, len(F.METRICS)), np.nan)
    vals[:, 0] = [10, 8, 9, 5]                        # perf_score: lower is worse
    out = F.window_stats(np.arange(4), vals).reshape(len(F.METRICS), 9)[0]
    mean, mn, mx, std, first, last, delta, slope, cusum = out
    assert (mean, mn, mx, first, last, delta) == (8.0, 5.0, 10.0, 10.0, 5.0, -5.0)
    assert std == pytest.approx(np.sqrt(14 / 4))      # population std
    assert slope == pytest.approx(-1.4)               # sum((x-1.5)(v-8)) / sum((x-1.5)^2) = -7 / 5
    assert cusum == pytest.approx(3.5)                # median 8.5, worse = lower: 0, .5, 0, 3.5 -> peak 3.5
    assert np.isnan(F.window_stats(np.arange(4), vals).reshape(len(F.METRICS), 9)[1]).all()   # an empty reading stays NaN


def test_cusum_goes_the_other_way_for_readings_where_higher_is_worse():
    vals = np.full((4, len(F.METRICS)), np.nan)
    vals[:, 1] = [10, 8, 9, 5]                        # cpu_util: higher is worse
    cusum = F.window_stats(np.arange(4), vals).reshape(len(F.METRICS), 9)[1, 8]
    assert cusum == pytest.approx(1.5)                # median 8.5, worse = higher: running 1.5, 1.0, 1.5, 0 -> peak 1.5


def test_feature_names_are_135_readings_times_summaries():
    assert len(F.FEATURE_COLS) == 135 == 15 * 9
    assert F.FEATURE_COLS[0] == "perf_score_mean" and F.FEATURE_COLS[-1] == "crash_count_cusum"


def test_inputs_use_only_days_up_to_the_window_end(fixture_store, tmp_path):
    keys = fixture_store["keys"][:3]
    end = F.to_day("2026-06-10")
    pairs = pd.DataFrame({"pc_key": keys, "end_day": end})
    x, cov = F.compute_inputs(pairs, 42)
    tel = F.load_telemetry(keys, pd.Timestamp("2026-04-01"), pd.Timestamp("2026-06-30"))
    clipped = tel[tel["date"] <= F.from_day(end)]
    st = F.WindowStore(clipped)
    x2, cov2 = F.feature_matrix(st, keys, [end] * 3, 42)
    assert np.array_equal(np.isnan(x), np.isnan(x2)) and np.allclose(np.nan_to_num(x), np.nan_to_num(x2))
    assert list(cov) == list(cov2) == [43, 43, 43]    # 43 calendar days: end-42 .. end


def test_readings_after_the_cutoff_are_refused(fixture_store):
    pairs = pd.DataFrame({"pc_key": fixture_store["keys"][:1], "end_day": F.to_day("2026-09-27")})
    with pytest.raises(ValueError, match="after the last allowed day"):
        F.compute_inputs(pairs, 42, last_allowed_day=pd.Timestamp("2026-09-20"))


def test_donor_fill_rule_c6():
    rng = np.random.RandomState(0)
    x = rng.rand(200, 135)
    y = rng.randint(0, 2, 200)
    x_missing = x.copy()
    x_missing[0, 0:9] = np.nan                        # reading 0 missing for the whole window in row 0
    x_missing[1, 3] = np.nan                          # one summary missing: left for the median imputer

    class Probe(DummyClassifier):
        seen = None

        def fit(self, X, y):
            Probe.seen = np.array(X)
            return super().fit(X, y)

        def predict_proba(self, X):
            return np.tile([0.5, 0.5], (len(X), 1))

    model = F.DonorFill(Probe(strategy="prior"), k=5, seed=42).fit(x_missing, y)
    assert not np.isnan(Probe.seen[0, 0:9]).any()                # block filled from a donor row that has it
    assert np.isnan(Probe.seen[1, 3])                             # a partial gap is NOT filled by donors
    donor_rows = {tuple(r) for r in x_missing[2:, 0:9]}
    assert tuple(Probe.seen[0, 0:9]) in donor_rows
    first_fill = Probe.seen[0, 0:9].copy()
    model2 = F.DonorFill(Probe(strategy="prior"), k=5, seed=42).fit(x_missing, y)
    assert np.array_equal(first_fill, Probe.seen[0, 0:9])         # same seed, same donor
    assert model2.predict_proba(x_missing).shape == (200, 2)
    # deep parameters are visible for the result rows (every library default)
    assert "base__strategy" in model.get_params(deep=True) and model.get_params()["k"] == 5


def test_profile_codes_are_as_of_the_window_end(fixture_store):
    k = fixture_store["keys"][0]
    hist = pd.DataFrame({"pc_key": [k, k], "day": pd.to_datetime(["2025-12-01", "2026-06-01"]),
                         "model": ["old model", "new model"], "manufacturer": "HP", "chassis_type": "Notebook",
                         "operating_system": "Windows 11"})
    reg = pd.DataFrame({"pc_key": [k], "model": ["new model"], "manufacturer": ["HP"], "chassis_type": ["Notebook"],
                        "operating_system": ["Windows 11"]})
    before = F.profile_codes([k], [F.to_day("2026-05-01")], hist, reg)
    after = F.profile_codes([k], [F.to_day("2026-07-01")], hist, reg)
    assert before[0, 0] != after[0, 0]                            # a reimage after the window cannot leak in
    assert before[0, 1] == after[0, 1]                            # unchanged attributes keep their code
