"""Unit tests: every metric against scikit-learn or a hand-worked example, the NAB scorer on a hand example,
bootstrap and DeLong."""

import math

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, f1_score, roc_auc_score

from ew.evaluation import metrics as M
from ew.evaluation import nab
from ew.evaluation import significance as SG

CFG = {"top_fraction": 0.05, "list_size": 50, "high_size": 10, "elevated_size": 40, "recall_ks": [50],
       "fleet_share": 0.005, "known_problem_days": 14}


def synth(n=2000, seed=0, pos=0.1):
    rng = np.random.RandomState(seed)
    y = (rng.rand(n) < pos).astype(int)
    s = np.clip(0.25 * y + rng.rand(n) * 0.75, 0, 1)
    return y, s


def test_auc_prauc_brier_f1_equal_scikit_learn():
    y, s = synth()
    assert M.roc_auc(y, s) == pytest.approx(roc_auc_score(y, s))
    assert M.pr_auc(y, s) == pytest.approx(average_precision_score(y, s))
    df = pd.DataFrame({"label": y, "weight": np.ones(len(y))})
    m = M.fold_metrics(df, s, CFG)
    assert m["brier"] == pytest.approx(brier_score_loss(y, s))
    pred = s >= m["threshold"]
    assert m["f1_macro"] == pytest.approx(f1_score(y, pred, average="macro"))
    assert m["f1_micro"] == pytest.approx(f1_score(y, pred, average="micro"))
    assert m["confusion_matrix"] == confusion_matrix(y, pred).tolist()


def test_best_f1_threshold_is_the_brute_force_optimum():
    y, s = synth(400, 3)
    best = M.best_f1_threshold(y, s)
    brute = max(f1_score(y, s >= t) for t in np.unique(s))
    assert best["f1"] == pytest.approx(brute) and f1_score(y, s >= best["threshold"]) == pytest.approx(brute)


def test_precision_at_top_fraction_and_k_hand_worked():
    y = np.array([1, 0, 1, 0, 0, 0, 0, 0, 0, 0] * 2)            # 20 rows
    s = np.array([.9, .8, .7, .1, .1, .1, .1, .1, .1, .1, .6, .5, .4, .3, .2, .2, .2, .2, .2, .2])
    # top 20% = 4 rows: scores .9 (y1) .8 (y0) .7 (y1) .6 (y1) -> 3 of 4
    assert M.precision_at_fraction(y, s, 0.2) == 0.75
    assert M.precision_at_k(y, s, 2) == 0.5 and M.recall_at_k(y, s, 3) == pytest.approx(2 / 4)


def test_ties_do_not_favour_row_order():
    y = np.array([1] * 50 + [0] * 50)
    s = np.zeros(100)
    assert 0.3 < M.precision_at_k(y, s, 20) < 0.7              # cases stored first must not win every tie


def test_weekly_list_tiers_and_known_problems_hand_worked():
    n = 100
    s = np.linspace(1, 0, n)                                     # row i has rank i
    y = np.zeros(n, int)
    y[[0, 3, 12, 49, 60]] = 1                                   # cases at ranks 0, 3 (High), 12, 49 (Elevated), 60 (outside)
    known = np.zeros(n, bool)
    known[1] = True                                              # a known problem leaves the list; rank 49 moves to list position 48
    df = pd.DataFrame({"label": y, "weight": 1.0, "known_problem": known})
    m = M.fold_metrics(df, s, CFG)
    hi, el = m["tier_high"], m["tier_elevated"]
    assert (hi["tp"], hi["fp"]) == (2, 8)                       # list positions 0-9 = ranks 0,2,3..10 : cases at ranks 0 and 3
    assert (el["tp"], el["fp"]) == (2, 38)                      # positions 10-49 = ranks 11..50 : cases at 12 and 49
    assert m["recall_at_50"] == pytest.approx(4 / 5) and m["precision_at_50"] == pytest.approx(4 / 50)
    assert hi["fn"] + hi["tp"] == 5 and el["tn"] + el["fp"] + el["fn"] + el["tp"] == n


def test_false_alarms_per_1000_pc_days_hand_worked():
    y = np.array([1, 0, 0, 0])
    w = np.array([1.0, 100.0, 100.0, 99.0])                     # the three healthy rows stand for 299 PC-days, 300 in all
    alerted = np.array([True, True, False, False])
    assert M.false_alarms_per_1000_pc_days(y, alerted, w) == pytest.approx(1000 * 100 / 300)
    assert M.false_alarms_per_1000_pc_days(y, alerted, w, days=7) == pytest.approx(1000 * 100 / 300 / 7)


def test_lead_time_of_alerted_cases():
    r = pd.to_datetime(["2026-09-01", "2026-09-01", "2026-09-01"])
    t = pd.to_datetime(["2026-09-04", "2026-09-10", None])
    out = M.lead_time_days(r, t, [True, True, True])
    assert out["lead_time_n"] == 2 and out["lead_time_median_days"] == 6.0 and out["lead_time_mean_days"] == 6.0


def test_topk_accuracy_and_mrr_hand_worked():
    classes = ["a", "b", "c", "d"]
    proba = np.array([[.5, .3, .1, .1], [.1, .2, .3, .4], [.4, .3, .2, .1]])
    y = ["a", "b", "c"]
    acc = M.topk_accuracy(y, proba, classes)
    assert acc["top1"] == pytest.approx(1 / 3) and acc["top3"] == pytest.approx(3 / 3)
    # ranks of the true class: 1st, 3rd, 3rd -> MRR = (1 + 1/3 + 1/3) / 3
    out = M.classification_metrics(y, proba, classes)
    assert out["mrr"] == pytest.approx((1 + 1 / 3 + 1 / 3) / 3)
    assert M.mrr([[False, True], [True], [False, False]]) == pytest.approx((0.5 + 1 + 0) / 3)


# ------------------------------------------------------------------------------------------------ NAB
def sigma(y):                                                    # typed independently of the module: 2 / (1 + e^(5y)) - 1
    return 2 / (1 + math.exp(5 * y)) - 1


def test_nab_sigmoid_is_the_package_form_with_hand_worked_values():
    """2 * sigmoid(-5 x) - 1 = 2 / (1 + e^(5x)) - 1 and exactly -1.0 beyond x = 3: x = -1 -> 2 / (1 + e^-5) - 1 = 2 / 1.006737947 - 1 = 0.986614; x = 0 -> 0;
    x = 1 -> 2 / (1 + e^5) - 1 = 2 / 149.4131591 - 1 = -0.986614; x = 3.5 -> -1.0."""
    import math
    assert nab.scaled_sigmoid(-1.0) == pytest.approx(2 / (1 + math.exp(-5)) - 1, abs=1e-12) and nab.scaled_sigmoid(-1.0) == pytest.approx(0.986614, abs=1e-6)
    assert nab.scaled_sigmoid(0.0) == 0.0
    assert nab.scaled_sigmoid(1.0) == pytest.approx(-0.986614, abs=1e-6)
    assert nab.scaled_sigmoid(3.5) == -1.0 and nab.scaled_sigmoid(3.0001) == -1.0
    assert nab.scaled_sigmoid(3.0) == pytest.approx(2 / (1 + math.exp(15)) - 1, abs=1e-15) and nab.scaled_sigmoid(3.0) > -1.0
    assert nab.scaled_sigmoid(2.0) == pytest.approx(2 * (1 / (1 + math.exp(10))) - 1, abs=1e-12)          # 2 * sigmoid(-5 x) - 1


def test_nab_constants_record_labels_each_source_honestly():
    rec = nab.constants_record()
    assert rec["sources"]["weights"] == "verified (otsad GetDetectorScore table)" and rec["weights_status"] == "verified (otsad GetDetectorScore table)"
    assert rec["normalisation_status"] == "recalled, unverified" and rec["sources"]["normalisation"] == "recalled, unverified"
    assert rec["sources"]["window"] == "this project's adaptation, not NAB's rule" and rec["window_rule"].startswith("this project's adaptation, not NAB's rule")
    assert "-1.0 for x > 3" in rec["sources"]["sigmoid"]
    assert rec["profiles"]["standard"] == {"a_tp": 1.0, "a_fp": 0.11, "a_fn": 1.0}


def test_nab_scaled_sigmoid_known_points():
    assert nab.scaled_sigmoid(0.0) == 0.0
    assert nab.scaled_sigmoid(-1.0) == pytest.approx(0.98661, abs=1e-5)
    assert nab.scaled_sigmoid(100.0) == -1.0


def test_nab_hand_worked_stream_early_late_and_outside():
    # one window: ticket on day 53, so the 14 days 40..53; width 14, the day after the window is 54
    win = nab.window_for_ticket(53)
    assert win == (40, 53)
    # detections: day 41 (early, inside), day 50 (later, inside: ignored), day 56 (just outside), day 90 (far outside)
    # y(41) = (41 - 54) / 14 = -13/14 -> sigma = 0.98092 ; y(56) = 2/14 -> sigma = -0.34269 ; y(90) = 36/14 -> sigma = -0.99999
    # standard profile: raw = 1 * 0.98092 + 0.11 * (-0.34269) + 0.11 * (-0.99999) = 0.83323
    # null = -1 (one window missed) ; perfect = sigma(-1) = 0.98661 ; score = 100 * (0.83323 + 1) / (0.98661 + 1) = 92.279
    res = nab.score_streams({"pc": {"detections": [41, 50, 56, 90], "windows": [win]}}, "standard")
    assert res["tp"] == 1 and res["fp"] == 2 and res["fn"] == 0
    assert res["raw"] == pytest.approx(0.83323, abs=1e-4)
    assert res["nab_score"] == pytest.approx(92.279, abs=1e-2)
    assert res["raw"] == pytest.approx(sigma(-13 / 14) + 0.11 * sigma(2 / 14) + 0.11 * sigma(36 / 14))


def test_nab_null_and_perfect_detectors_score_0_and_100():
    win = nab.window_for_ticket(53)
    never = nab.score_streams({"pc": {"detections": [], "windows": [win]}})
    perfect = nab.score_streams({"pc": {"detections": [40], "windows": [win]}})
    assert never["nab_score"] == pytest.approx(0.0) and never["fn"] == 1
    assert perfect["nab_score"] == pytest.approx(100.0)


def test_nab_late_detection_scores_less_than_early_and_profiles_differ():
    win = nab.window_for_ticket(53)
    early = nab.score_streams({"p": {"detections": [41], "windows": [win]}})["nab_score"]
    late = nab.score_streams({"p": {"detections": [53], "windows": [win]}})["nab_score"]
    assert early > late > 0
    fp_heavy = {"p": {"detections": [41, 90], "windows": [win]}}
    assert nab.score_streams(fp_heavy, "reward_low_fp_rate")["nab_score"] < nab.score_streams(fp_heavy, "standard")["nab_score"]
    missed = {"p": {"detections": [], "windows": [win, nab.window_for_ticket(120)]}}
    assert nab.score_streams(missed, "reward_low_fn_rate")["raw"] == pytest.approx(-4.0)       # 2 windows x -A_FN (2.0)


def test_nab_false_positive_before_any_window_is_full_penalty():
    win = nab.window_for_ticket(53)
    r = nab.score_streams({"p": {"detections": [10, 41], "windows": [win]}}, "standard")
    assert r["fp"] == 1 and r["raw"] == pytest.approx(sigma(-13 / 14) - 0.11)


def test_nab_streams_from_rows_and_threshold_from_training_only():
    valid = pd.DataFrame({"pc_key": ["a", "b", "c"], "ref_day": pd.to_datetime(["2026-09-01"] * 3), "label": [1, 0, 0],
                          "weight": [1.0, 10.0, 10.0], "ticket_opened": [pd.Timestamp("2026-09-05"), pd.NaT, pd.NaT]})
    thr = nab.threshold_from_training([0.1, 0.2, 0.3, 0.9], [1, 1, 1, 1], fraction=0.25)
    assert thr == 0.9
    res = nab.nab_scores(valid, [0.95, 0.95, 0.1], thr)
    assert set(res) == {"nab_standard", "nab_reward_low_fp_rate", "nab_reward_low_fn_rate"}
    st = nab.streams_from_rows(valid, [0.95, 0.95, 0.1], thr)
    assert st["a"]["windows"] and st["a"]["detections"] and st["b"]["fp_weights"] == [10.0] and st["c"]["detections"] == []


# ------------------------------------------------------------------------------------------------ significance
def test_bootstrap_interval_contains_the_auc_and_uses_500_resamples():
    y, s = synth(1500, 5)
    r = SG.bootstrap_auc(y, s)
    assert r["resamples"] == 500 and r["ci_low"] <= r["auc"] <= r["ci_high"] and r["ci_high"] - r["ci_low"] < 0.1
    assert r["auc"] == pytest.approx(roc_auc_score(y, s))


def test_delong_matches_the_u_statistic_variance_brute_force():
    rng = np.random.RandomState(1)
    y = np.r_[np.ones(12), np.zeros(25)].astype(int)
    s1 = rng.rand(37) + 0.6 * y
    s2 = s1 + rng.randn(37) * 0.4
    aucs, cov = SG.fast_delong(np.vstack([s1, s2]), y)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    psi = lambda a, b: 1.0 if a > b else (0.5 if a == b else 0.0)       # noqa: E731
    def comps(s):
        v10 = np.array([np.mean([psi(s[i], s[j]) for j in neg]) for i in pos])
        v01 = np.array([np.mean([psi(s[i], s[j]) for i in pos]) for j in neg])
        return v10, v01
    (a1, b1), (a2, b2) = comps(s1), comps(s2)
    m, n = len(pos), len(neg)
    brute = np.cov(a1, a2)[0, 1] / m + np.cov(b1, b2)[0, 1] / n
    assert cov[0, 1] == pytest.approx(brute) and aucs[0] == pytest.approx(roc_auc_score(y, s1))
    assert cov[0, 0] == pytest.approx(np.var(a1, ddof=1) / m + np.var(b1, ddof=1) / n)


def test_delong_identical_scores_give_p_one_and_a_clear_difference_a_small_p():
    y, s = synth(800, 2)
    assert SG.delong_test(y, s, s)["p_value"] == 1.0
    worse = s + np.random.RandomState(0).randn(len(s)) * 0.6
    r = SG.delong_test(y, s, worse)
    assert r["diff"] > 0 and r["p_value"] < 0.01


def test_paired_gain_ci_counts_better_folds():
    folds = []
    for seed in (1, 2, 3, 4):
        y, s = synth(1200, seed)
        folds.append({"y": y, "a": s, "b": s + np.random.RandomState(seed).randn(len(s)) * 0.5})
    r = SG.paired_gain_ci(folds, resamples=100)
    assert r["better_folds"] == 4 and r["ci_low"] > 0 and r["mean_gain"] == pytest.approx(np.mean(r["fold_gains"]))
