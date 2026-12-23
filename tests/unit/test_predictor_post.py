"""Unit tests: the 8 calibration methods, the tier cut-offs, the 18 list designs (hand-worked), and the profile side file."""

import json

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import brier_score_loss

from ew.contest.grid import expand_grid
from ew.core import config
from ew.predictor import calibration as CAL
from ew.predictor import lists as LI
from ew.predictor import post


def miscalibrated(n=4000, seed=0):
    rng = np.random.RandomState(seed)
    p_true = rng.beta(0.5, 6, n)
    y = (rng.rand(n) < p_true).astype(int)
    s = np.clip(p_true ** 0.4, 0, 1)                                    # an over-confident monotone score
    return y, s


# ------------------------------------------------------------------------------------------------ calibration
def test_eight_methods_exist_and_the_simplicity_order():
    assert CAL.SIMPLICITY == ["none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"]
    for m in CAL.SIMPLICITY:
        CAL.make(m)
    with pytest.raises(ValueError):
        CAL.make("bogus")


def test_none_is_the_identity_and_every_method_gives_probabilities():
    y, s = miscalibrated()
    for m in CAL.SIMPLICITY:
        c = CAL.make(m).fit(s[:2500], y[:2500])
        p = c.transform(s[2500:])
        assert p.shape == (1500,) and np.isfinite(p).all() and (p >= -1e-9).all() and (p <= 1 + 1e-9).all()
    assert np.array_equal(CAL.make("none").fit(s, y).transform(s), s)


def test_every_real_method_improves_the_brier_score_of_an_overconfident_score():
    y, s = miscalibrated()
    raw = brier_score_loss(y[2500:], s[2500:])
    for m in CAL.SIMPLICITY[1:]:
        p = CAL.make(m).fit(s[:2500], y[:2500]).transform(s[2500:])
        assert brier_score_loss(y[2500:], p) < raw, m


def test_histogram_uses_ten_equal_mass_bins():
    rng = np.random.RandomState(1)
    s = rng.rand(1000)
    y = (rng.rand(1000) < s).astype(int)
    h = CAL.make("histogram").fit(s, y)
    assert len(h.edges) - 1 == 10
    counts = np.bincount(h._bin(s), minlength=10)
    assert counts.min() >= 95 and counts.max() <= 105                  # equal mass: about 100 rows per bin


def test_isotonic_is_monotone_and_cv_ensemble_averages_its_members():
    y, s = miscalibrated(1500)
    iso = CAL.make("isotonic").fit(s, y)
    grid = np.linspace(0, 1, 50)
    assert (np.diff(iso.transform(grid)) >= -1e-12).all()
    cv = CAL.make("cv_sigmoid").fit(s, y)
    assert len(cv.members) == 5
    assert cv.transform(grid) == pytest.approx(np.mean([m.transform(grid) for m in cv.members], axis=0))


def test_simpler_method_wins_within_the_margin_hand_worked():
    scores = {"none": 0.0211, "platt": 0.0205, "logit": 0.0192, "beta": 0.0190, "isotonic": 0.0189}
    # best 0.0189; margin 0.01 -> every method is within it, the simplest (none) wins
    assert CAL.simpler_within(scores, 0.01) == "none"
    assert CAL.simpler_within(scores, 0.0010) == "logit"                # 0.0192 <= 0.0199; platt 0.0205 and none are not
    assert CAL.simpler_within(scores, 0.0) == "isotonic"


def test_tier_cutoffs_hand_worked():
    # ranked scores 0.9 .. 0.0 ; cases at ranks 1,2,3,5 of 10 (rank 1 = highest score)
    s = np.linspace(0.9, 0.0, 10)
    y = np.array([1, 1, 1, 0, 1, 0, 0, 0, 0, 0])
    thr, val = CAL._cumulative(y, s, 0.8, min_n=3)
    assert thr == pytest.approx(s[4]) and val == pytest.approx(4 / 5)   # the 5 highest: 4 cases = 0.80
    thr, val = CAL._cumulative(y, s, 0.8, lower=True, min_n=3)
    assert thr is None or thr >= s[2]                                   # the Wilson bound is stricter
    t = CAL.cutoffs("probability", y, s)
    assert t["High"]["threshold"] == 0.6 and t["Critical"]["target_precision"] == 0.8
    p, v = CAL._expected(np.array([0.9, 0.8, 0.7, 0.2]), 0.8, min_n=2)
    # running means of the flagged: 0.9, 0.85, 0.80 (three flagged), 0.65 -> the lowest cut-off that still reaches 0.8 is 0.7
    assert p == pytest.approx(0.7) and v == pytest.approx(0.8)


def test_calibration_metrics_names():
    y, s = miscalibrated(800)
    m = CAL.cal_metrics(y, s)
    assert {"brier", "log_loss", "ece", "ece_mass", "slope", "intercept", "auc"} <= set(m)


def test_calibration_candidate_needs_earlier_weeks():
    cfg = config.load_contest_config("calibration")
    cand = post.make_calibration_candidates(cfg)["platt"]
    y, s = miscalibrated(600)
    valid = pd.DataFrame({"pc_key": [f"p{i}" for i in range(300)], "ref_day": pd.Timestamp("2026-09-01"), "label": y[:300], "score": s[:300],
                          "weight": 1.0})
    from ew.contest.candidate import Skip
    with pytest.raises(Skip, match="no earlier"):                                    # a data shortage is a skipped row, not a failure (AG7)
        cand.fit_score(valid.iloc[0:0], valid, {"method": "platt"}, 0)
    with pytest.raises(Skip, match="needs both classes"):
        cand.fit_score(valid.assign(label=0), valid, {"method": "platt"}, 0)
    train = valid.assign(label=y[300:], score=s[300:])
    preds, m, res = cand.fit_score(train, valid, {"method": "platt"}, 0)
    assert m["neg_brier"] == -m["brier"] and set(m["tier_cutoffs"]) == set(cfg["calibration"]["cutoff_methods"]) and res["method"] == "platt"


def test_calibration_contest_yaml_has_8_candidates_and_skips_the_first_fold():
    cfg = config.load_contest_config("calibration")
    first = [s for s in expand_grid(cfg) if s.tier == 1 and s.candidate_name != "temperature"]          # the first plan's 8 methods (EXTENDED_GRIDS added Tier 2 options and temperature scaling)
    assert len(first) == 8 and [s.candidate_name for s in first] == ["none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"]
    assert cfg["selection"]["margin"] == 0.01
    assert cfg["scales"]["full"]["fold_list"] == ["2026-W37", "2026-W38", "2026-W39"]


# ------------------------------------------------------------------------------------------------ lists
def test_eighteen_designs():
    cfg = config.load_contest_config("lists")
    ss = [s for s in expand_grid(cfg) if s.tier == 1]                          # the first plan's 18; the 24 Tier 2 designs of EXTENDED_GRIDS are checked in test_extended_grids.py
    assert len(ss) == 18 and len(expand_grid(cfg)) == 42
    assert {(s.params["cadence"], s.params["size"], s.params["horizon"]) for s in ss} == {
        (c, k, h) for c in ("daily", "weekly") for k in (50, 100, 500) for h in (7, 14, 30)}
    ref = [s for s in ss if s.reference]
    assert len(ref) == 1 and ref[0].params == {"cadence": "weekly", "size": 50, "horizon": 14}
    d = cfg["lists"]["design_in_use"]
    assert (d["cadence"], d["size"], d["horizon"], d["weekday"], d["high"], d["elevated"]) == ("weekly", 50, 14, "Monday", 10, 40)
    assert cfg["lists"]["known_problem_days"] == 14


def _week_table(n=200):
    day = pd.to_datetime("2026-09-01") + pd.to_timedelta(np.arange(n) % 2, unit="D")       # two reference days
    lead = np.full(n, np.nan)
    y = np.zeros(n, int)
    for i, l in ((0, 0), (1, 5), (2, 10), (3, 0), (120, 3)):
        y[i], lead[i] = 1, l
    t = pd.Series(day) + pd.to_timedelta(np.nan_to_num(lead, nan=0), unit="D")
    t[lead != lead] = pd.NaT
    return pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": day, "label": y, "ticket_opened": t, "weight": 1.0,
                         "known_problem": False, "score": np.linspace(1, 0, n)})


def test_weekly_list_hand_worked():
    t = _week_table()
    m = LI.evaluate_design(t, t["score"], "weekly", 50, 14)
    assert m["alerts"] == 50 and m["true_positives"] == 4 and m["cases"] == 5            # rows 0-3 are in the top 50, row 120 is not
    assert m["precision"] == pytest.approx(4 / 50) and m["recall"] == pytest.approx(4 / 5)
    assert m["median_warning_days"] == pytest.approx(np.median([0, 5, 10, 0]))
    assert m["horizon_beyond_label_horizon"] is False


def test_shorter_horizon_drops_cases_with_a_longer_lead():
    t = _week_table()
    m7 = LI.evaluate_design(t, t["score"], "weekly", 50, 7)
    assert m7["cases"] == 4 and m7["true_positives"] == 3                                # the case with a 10-day lead is gone
    assert m7["share_of_cases_with_lead_over_horizon"] == pytest.approx(1 / 5)


def test_horizon_above_the_label_horizon_is_flagged():
    t = _week_table()
    m30 = LI.evaluate_design(t, t["score"], "weekly", 50, 30)
    assert m30["horizon_beyond_label_horizon"] is True and m30["cases"] == 5


def test_daily_cadence_makes_one_list_per_reference_day_and_known_problems_leave():
    t = _week_table()
    d = LI.evaluate_design(t, t["score"], "daily", 10, 14)
    assert d["lists"] == 2 and d["alerts"] == 20
    t2 = t.assign(known_problem=[i == 0 for i in range(len(t))])
    w = LI.evaluate_design(t2, t2["score"], "weekly", 50, 14)
    assert w["alerts"] == 50 and w["true_positives"] == 3 and w["known_problem_rows_removed"] == 1


def test_list_candidate_returns_metrics_and_predictions():
    cfg = config.load_contest_config("lists")
    cand = post.make_list_candidates(cfg)["list_weekly_50_14d"]
    t = _week_table()
    preds, m, res = cand.fit_score(t.iloc[0:0], t, {"cadence": "weekly", "size": 50, "horizon": 14}, 0)
    assert m["precision"] == pytest.approx(4 / 50) and len(preds) == len(t) and res["size"] == 50
    json.dumps(m, default=str)
