"""Issue B round 2 (ew.issue_b2): the pieces that carry the measures, on small synthetic data. No store, no results and no real frame is read."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import average_precision_score, roc_auc_score

from ew.issue_b2 import features as FE
from ew.issue_b2 import measures as MS
from ew.issue_b2 import models as MD
from ew.issue_b2 import rows as RW
from ew.issue_b2 import scoring as SG
from ew.issue_b2 import settings as ST
from ew.issue_b2 import static as SC


# ------------------------------------------------------------------------------------------------ settings and registration
def test_the_contest_is_registered_with_three_algorithms_and_the_arms_of_the_brief():
    from ew.contest.grid import expand_grid
    from ew.core import config
    from ew.predictor.contests import FACTORIES
    cfg = config.load_contest_config("issue_b2")
    assert set(FACTORIES["issue_b2"](cfg)) == {"logistic_regression", "random_forest", "xgboost"}
    assert len(expand_grid(cfg)) == (4 + 4 + 4) * 8
    assert set(ST.fv()["arms"]) == {"A1", "A2", "A3", "A4", "A3_noNEW"}
    assert ST.fv()["horizon_days"] == 7 and ST.fv()["gap_days"] == 1 and ST.fv()["comparison_gap_days"] == 3 and ST.SPAN == 43


def test_the_window_of_a_saturday_ends_the_day_before_for_gap_1_and_three_days_before_for_gap_3():
    S = pd.Timestamp("2026-08-08")
    assert ST.window(S, 1) == (pd.Timestamp("2026-06-26"), pd.Timestamp("2026-08-07"))
    a, b = ST.window(S, 3)
    assert b == pd.Timestamp("2026-08-05") and (b - a).days == 42


# ------------------------------------------------------------------------------------------------ rows: matched healthy sampling
def test_healthy_rows_are_matched_on_days_with_readings_with_weights_that_restore_the_stratum(monkeypatch):
    rng = np.random.RandomState(0)
    n = 4000
    tg = ST.targets()
    el = pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "days": rng.choice([20, 43], n, p=[0.3, 0.7]), "wk": 22, "ref_day": ST.ref_day(22)})
    for i in range(len(tg)):
        el[f"t{i}"] = False
    el["any_excluded"] = False
    el.loc[:59, "t0"] = True
    el.loc[60:69, "any_excluded"] = True
    el["case"] = el[[f"t{i}" for i in range(len(tg))]].any(axis=1)
    rows = RW.sample_rows(el, log=lambda *_: None)
    cases = rows[rows["part"] == "case"]
    healthy = rows[rows["part"] == "healthy"]
    assert len(cases) == 60 and (cases["weight"] == 1).all()
    assert set(healthy["pc_key"]).isdisjoint(set(el.loc[60:69, "pc_key"]))                       # the PCs with only an excluded issue are neither case nor healthy
    per = int(ST.fv()["healthy_per_case"]["train"])
    for d, g in healthy.groupby("days"):
        assert len(g) == min(per * int((cases["days"] == d).sum()), int(((el["days"] == d) & ~el["case"] & ~el["any_excluded"]).sum()))
        pool = int(((el["days"] == d) & ~el["case"] & ~el["any_excluded"]).sum())
        assert g["weight"].sum() == pytest.approx(pool)


# ------------------------------------------------------------------------------------------------ reading summaries
def test_new5_summaries_are_mean_max_last_trend_and_the_number_of_days():
    A = np.full((2, 43, 1), np.nan, dtype=np.float32)
    A[0, :, 0] = np.arange(43)                               # a straight line: slope 1
    A[1, [3, 10, 20], 0] = [1.0, 5.0, 2.0]
    S = FE.summaries_new5(A)
    assert S[0, 0, 0] == pytest.approx(21.0) and S[0, 0, 1] == 42 and S[0, 0, 2] == 42 and S[0, 0, 3] == pytest.approx(1.0) and S[0, 0, 4] == 43
    assert S[1, 0, 0] == pytest.approx(8 / 3) and S[1, 0, 1] == 5 and S[1, 0, 2] == 2 and S[1, 0, 4] == 3


def test_week_statistics_use_only_the_days_up_to_the_window_end():
    days = pd.date_range("2026-08-03", "2026-08-09")         # one ISO week, Monday to Sunday
    ds = pd.DataFrame({"n__0": 10.0, "m__0": np.arange(7, dtype=float), "q__0": 0.0}, index=days)
    window = list(pd.date_range("2026-08-03", periods=7))
    idx, MU, SD = FE.week_params(ds, 1, pd.Timestamp("2026-08-05"), window)               # the window ends on the Wednesday
    assert MU[0, 0] == pytest.approx(1.0)                    # mean of the daily means of Mon, Tue, Wed only (0, 1, 2)
    idx2, MU2, _ = FE.week_params(ds, 1, pd.Timestamp("2026-08-09"), window)
    assert MU2[0, 0] == pytest.approx(3.0)
    # the SD combines the within-day variance and the spread of the daily means exactly
    assert SD[0, 0] == pytest.approx(np.sqrt(10 * (1.0 + 0.0 + 1.0) / 29))


def test_standardise_gives_zero_for_a_week_without_spread_and_keeps_missing_days_missing():
    A = np.array([[[1.0], [np.nan], [3.0]]], dtype=np.float32)
    Z = FE.standardise(A, np.array([0, 0, 0]), np.array([[2.0]]), np.array([[1.0]]))
    assert Z[0, 0, 0] == -1 and np.isnan(Z[0, 1, 0]) and Z[0, 2, 0] == 1
    Z0 = FE.standardise(A, np.array([0, 0, 0]), np.array([[2.0]]), np.array([[0.0]]))
    assert Z0[0, 0, 0] == 0 and np.isnan(Z0[0, 1, 0])


def test_no_reading_after_w36_is_opened_and_the_performance_events_partial_day_is_missing(tmp_path):
    import duckdb
    for wk, days in (("2026-W23", ["2026-06-05", "2026-06-07"]), ("2026-W37", ["2026-09-08"])):
        pd.DataFrame({"pc_key": ["a"] * len(days), "date": pd.to_datetime(days), "x": [1.0] * len(days)}).to_parquet(tmp_path / f"{wk}.parquet")
    sp = FE.Spec("t", "NEW", [str(tmp_path / "2026-W*.parquet")], "new5", ["x"], nan_days=["2026-06-07"])
    assert [f.split("/")[-1] for f in sp.files()] == ["2026-W23.parquet"]                  # the W37 file is never listed
    con = duckdb.connect()
    df = FE.read_days(con, sp, ["x"], pd.Timestamp("2026-06-01"), pd.Timestamp("2026-09-30"))
    assert set(df["day"]) == {pd.Timestamp("2026-06-05"), pd.Timestamp("2026-06-07")}
    assert df.set_index("day").loc[pd.Timestamp("2026-06-05"), "x"] == 1.0 and np.isnan(df.set_index("day").loc[pd.Timestamp("2026-06-07"), "x"])


# ------------------------------------------------------------------------------------------------ history and open issues
def _tickets():
    S = ST.ref_day(32)
    return pd.DataFrame({"pc": ["a", "a", "b"], "issue": [0, 1, 0], "opened": [S - pd.Timedelta(days=3), S - pd.Timedelta(days=40), S - pd.Timedelta(days=10)],
                         "resolved": [pd.NaT, S - pd.Timedelta(days=39), S - pd.Timedelta(days=9)], "forever": [True, False, False]}), S


def test_history_counts_days_since_open_flags_and_the_last_issue_use_only_tickets_before_s():
    L, S = _tickets()
    L = pd.concat([L, pd.DataFrame({"pc": ["a"], "issue": [2], "opened": [S + pd.Timedelta(days=1)], "resolved": [pd.NaT], "forever": [False]})], ignore_index=True)       # after S: never seen
    rows = pd.DataFrame({"pc_key": ["a", "b", "c"], "ref_day": [S] * 3})
    h = SC.history(rows, L)
    assert h.loc[0, "hx_n7d__0"] == 1 and h.loc[0, "hx_n28d__1"] == 0 and h.loc[0, "hx_n90d__1"] == 1 and h.loc[0, "hx_days_since__0"] == pytest.approx(3.0)
    assert h.loc[0, "hx_days_since__2"] == 366 and h.loc[0, "hx_open__0"] == 1 and h.loc[0, "hx_open__1"] == 0 and h.loc[0, "hx_last_issue__0"] == 1
    assert h.loc[1, "hx_days_since__any"] == pytest.approx(10.0) and h.loc[1, "hx_open__0"] == 0
    assert h.loc[2, "hx_days_since__any"] == 366 and h.loc[2].filter(like="hx_n").sum() == 0
    om = SC.open_matrix(rows, L)
    assert om[0].tolist() == [True] + [False] * 7 and not om[1].any() and not om[2].any()


# ------------------------------------------------------------------------------------------------ scores, ranks, calibration
def test_open_issues_are_never_offered_and_ranks_break_ties_by_issue_order():
    S = np.array([[0.9, 0.5, 0.5, 0.1, 0, 0, 0, 0.2], [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]])
    open_m = np.zeros((2, 8), bool)
    open_m[0, 0] = True
    R = MS.rank_rows(S, open_m)
    assert R[0, 0] == 7 and R[0, 1] == 0 and R[0, 2] == 1           # issue 0 is open: the next two are offered, tied scores in issue order
    assert R[1].tolist() == [7, 6, 5, 4, 3, 2, 1, 0]


def test_isotonic_calibration_uses_the_row_weights_and_is_monotone():
    rows = pd.DataFrame({"weight": [1.0] * 20 + [10.0] * 80})
    rng = np.random.RandomState(0)
    s = rng.rand(100)
    for i in range(8):
        rows[f"t{i}"] = (rng.rand(100) < 0.3 * s).astype(int)
    rows.loc[:5, "t0"] = 1
    oof = np.tile(s[:, None], (1, 8))
    cals = SG.fit_isotonic(oof, rows)
    cal = SG.apply_isotonic(cals, oof)
    assert np.all(np.diff(cal[np.argsort(s), 0]) >= -1e-12) and cal.min() >= 0 and cal.max() <= 1
    mean_fleet = (rows["weight"] * rows["t0"]).sum() / rows["weight"].sum()
    assert (rows["weight"] * cal[:, 0]).sum() / rows["weight"].sum() == pytest.approx(mean_fleet, rel=0.02)         # the weighted calibrated mean is the fleet rate


def test_weighted_auc_and_average_precision_equal_scikit_learn_with_ties():
    rng = np.random.RandomState(1)
    n = 3000
    y = (rng.rand(n) < 0.1).astype(float)
    s = np.round(rng.rand(n) + 0.5 * y, 1)                   # many ties
    w = rng.rand(n) * 5 + 0.5
    a, p = MS.auc_ap(y, w, MS.prep_scores(s))
    assert a == pytest.approx(roc_auc_score(y, s, sample_weight=w))
    assert p == pytest.approx(average_precision_score(y, s, sample_weight=w), abs=1e-3)
    m = rng.poisson(1.0, n).astype(float)
    a2, _ = MS.auc_ap(y, w, MS.prep_scores(s), m)
    assert a2 == pytest.approx(roc_auc_score(y, s, sample_weight=w * m))


# ------------------------------------------------------------------------------------------------ tickets, hours, flag shares
def _ctx(n_rows=6, hours=(2.0, 200.0, np.nan, 1.0)):
    S1, S2 = ST.ref_day(32), ST.ref_day(33)
    rows = pd.DataFrame({"pc_key": [f"p{i}" for i in range(n_rows)], "ref_day": [S1] * 3 + [S2] * 3, "weight": [1.0, 1.0, 8.0, 1.0, 1.0, 8.0]})
    for i in range(8):
        rows[f"t{i}"] = 0
    t = pd.DataFrame({"tk": ["a", "b", "c", "d"], "pc": ["p0", "p1", "p3", "zz"], "sat": [S1, S1, S2, S2], "opened": [S1 + pd.Timedelta(days=1), S1 + pd.Timedelta(days=2), S2 + pd.Timedelta(days=1), S2],
                      "res_hours": list(hours), "prim": [0, 1, 0, 0]})
    for i in range(8):
        t[f"t{i}"] = 0
    t.loc[0, "t0"], t.loc[1, "t1"], t.loc[2, "t0"], t.loc[3, "t0"] = 1, 1, 1, 1
    row_of = np.array([0, 1, 3, -1])                          # the last ticket's PC is not scorable
    el = pd.DataFrame({"pc_key": rows["pc_key"], "ref_day": rows["ref_day"]})
    el = pd.concat([el] * 40, ignore_index=True)              # 120 eligible PCs a Saturday
    return MS.Ctx(rows, t, row_of, np.zeros((n_rows, 8), bool), el, {"a"}, np.zeros(4, bool), list(range(8)))


def test_hours_stats_count_tickets_without_a_resolved_time_but_not_their_hours():
    H = np.array([2.0, 200.0, np.nan, 1.0])
    s = MS.hours_stats(H, np.ones(4, bool))
    assert s["tickets"] == 4 and s["no_time"] == 1 and s["hours"] == 203.0 and s["median_h"] == 2.0 and s["over7_n"] == 1 and s["over7_hours"] == 200.0


def test_a_ticket_is_scorable_only_with_a_row_and_a_hit_needs_one_of_its_issues_in_the_top_3():
    ctx = _ctx()
    S = np.zeros((6, 8))
    S[0, 0], S[1, 1], S[3, 5] = 0.9, 0.9, 0.9                  # row 0 names issue 0, row 1 issue 1, row 3 issue 5 (wrong)
    h3, h1 = MS.hits(ctx, MS.rank_rows(S, ctx.open_m))
    assert ctx.has_row.tolist() == [True, True, True, False]
    assert h1.tolist() == [True, True, False, False] and h3.tolist() == [True, True, True, False]       # ticket 2: its issue is second in its row (top 3, not first); ticket 3 has no row


def test_the_flag_budget_is_a_share_of_the_eligible_pcs_filled_by_weight_with_a_partial_last_row():
    ctx = _ctx()
    key = np.array([5.0, 4.0, 3.0, 5.0, 4.0, 3.0])
    f = MS.flagged_fraction(ctx, key, 1.0)                    # 1% of 120 PCs = 1.2 PCs a Saturday
    assert f[0] == 1.0 and f[1] == pytest.approx(0.2) and f[2] == 0.0 and f[3] == 1.0 and f[4] == pytest.approx(0.2)
    kk = key.copy()
    kk[1] = -np.inf
    f2 = MS.flagged_fraction(ctx, kk, 1.0)
    assert f2[1] == 0.0                                       # a row with no usable key is never flagged


def test_the_pc_resampling_is_reproducible_and_paired_differences_use_the_same_resamples():
    ctx = _ctx()
    ctx2 = _ctx()
    assert np.array_equal(ctx.W, ctx2.W) and ctx.W.shape == (1000, ctx.n_pc)
    h3 = np.array([True, False, True, False])
    a = (h3, h3)
    d = MS.paired_difference(ctx, a, a, "all tickets")
    assert all(r["a_minus_b"] == 0 and r["lo"] == 0 and r["hi"] == 0 for r in d)


# ------------------------------------------------------------------------------------------------ models
def test_each_algorithm_fits_one_issue_on_a_small_table_and_logistic_regression_uses_lbfgs():
    from ew.issue_b2 import smoke
    train, valid = smoke.synthetic_frame()
    cols = MD.input_columns(train)
    assert "x0" in cols and "label" not in cols and "t0" not in cols and "weight" not in cols
    for fam, params in (("logistic_regression", {"C": 1, "penalty": "l2", "class_weight": "balanced"}), ("random_forest", {"n_estimators": 10, "max_depth": 4, "min_samples_leaf": 5, "max_features": "sqrt", "class_weight": "balanced"}),
                        ("xgboost", {"n_estimators": 10, "max_depth": 3, "learning_rate": 0.1, "subsample": 0.8, "min_child_weight": 1, "class_weight": "balanced"})):
        m, (s,) = MD.fit_predict(train, cols, "t0", fam, {**params, "issue": ST.targets()[0]}, 0, [valid])
        assert len(s) == len(valid) and roc_auc_score(valid["t0"], s) > 0.6
        if fam == "logistic_regression":
            assert m.steps[-1][1].solver == "lbfgs"


def test_the_smoke_chain_fits_the_first_setting_of_every_candidate_of_both_issue_b_contests():
    from ew.issue_b2 import smoke
    for c in ("issue_b", "issue_b2"):
        out = smoke.run(c)
        assert set(out) == {"logistic_regression", "random_forest", "xgboost"} and all(0.5 < v <= 1.0 for v in out.values())
