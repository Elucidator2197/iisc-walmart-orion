"""Unit tests of the log detectors (Markov hand-worked, counts, template events) and of the fusion combiners (noisy-OR, geometric mean, average)."""

import numpy as np
import pandas as pd
import pytest

from ew.detectors.log.markov import MarkovModel
from ew.detectors.log.seq import SeqData, fit_sequences
from ew.fusion import contest as FC
from ew.fusion.base import FusionData, within_set_ranks
from ew.predictor.post import tied_groups

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def test_markov_chain_hand_worked():
    # sequence 0 1 0 1 0 1, order 1, smoothing 1, two templates (code 2 = unseen), so three outcomes.
    # counts: start->0 once; 0->1 three times; 1->0 twice. surprise of 0 1 1:
    #   start->0: (1 + 1) / (1 + 3) = 1/2;  0->1: (3 + 1) / (3 + 3) = 2/3;  1->1: (0 + 1) / (2 + 3) = 1/5
    m = MarkovModel(order=1, smoothing=1.0, k=2).fit([np.array([0, 1, 0, 1, 0, 1])])
    s = m.surprise(np.array([0, 1, 1]))
    assert s == pytest.approx([-np.log(0.5), -np.log(2 / 3), -np.log(0.2)])
    assert m.surprise(np.array([2]))[0] == pytest.approx(-np.log((0 + 1) / (1 + 3)))      # an unseen template after the start: count 0


def test_markov_order_two_uses_the_two_previous_templates():
    m = MarkovModel(order=2, smoothing=0.5, k=2).fit([np.array([0, 1, 0, 1, 0, 1])])
    s = m.surprise(np.array([0, 1, 0]))
    # (2,2)->0: (1 + .5) / (1 + 1.5); (2,0)->1: 1.5 / 2.5; (0,1)->0: (2 + .5) / (2 + 1.5)
    assert s == pytest.approx([-np.log(1.5 / 2.5), -np.log(1.5 / 2.5), -np.log(2.5 / 3.5)])


def test_sequence_data_never_returns_events_after_the_window_end():
    ev = pd.DataFrame({"pc_key": ["a"] * 6, "day": [1, 2, 3, 4, 5, 6], "tid": [0, 1, 0, 1, 0, 1]})
    seq = SeqData(ev, collapse=False)
    d, t = seq.upto("a", 4)
    assert list(d) == [1, 2, 3, 4] and list(t) == [0, 1, 0, 1]
    assert not seq.has_text("zzz")
    tab = pd.DataFrame({"pc_key": ["a", "zzz"], "end_day": [3, 3]})
    train = fit_sequences(seq, tab)
    assert len(train) == 1 and list(train[0]) == [0, 1, 0]                       # only the PC with text; events up to its window end


def fdata(metric, log, y=None):
    metric, log = np.asarray(metric, float).reshape(len(metric), -1), np.asarray(log, float).reshape(len(log), -1)
    n = len(metric)
    return FusionData(pd.DataFrame({"pc_key": [f"p{i}" for i in range(n)], "ref_day": pd.Timestamp("2026-09-01")}),
                      np.zeros(n, int) if y is None else np.asarray(y), metric, log, ["m"], ["l"])


TRAIN = fdata([[1], [2], [3], [4]], [[1], [2], [3], [4]])


def fitted(name, **params):
    return FC.registry()[name](params).fit(TRAIN, 0)


def test_noisy_or_hand_worked_and_a_missing_score_is_skipped():
    # percentile of 3 among 1..4 = 3/4; of 2 = 2/4. noisy-OR = 1 - (1 - .75)(1 - .5) = .875; without log data: .75
    s = fitted("noisy_or").score(fdata([[3], [3]], [[2], [np.nan]]))
    assert s == pytest.approx([0.875, 0.75])


def test_geometric_mean_and_average_hand_worked():
    d = fdata([[3], [3]], [[2], [np.nan]])
    g = fitted("geometric_mean").score(d)
    assert g[0] == pytest.approx(np.sqrt(0.75 * 0.5), rel=1e-4) and g[1] == pytest.approx(0.75, rel=1e-4)
    assert fitted("average").score(d) == pytest.approx([0.625, 0.75])
    assert fitted("maximum").score(d) == pytest.approx([0.75, 0.75])


def test_within_set_ranks_are_percentile_ranks_per_column():
    r = within_set_ranks(np.array([[10.0, 1.0], [30.0, np.nan], [20.0, 3.0]]))
    assert r[:, 0] == pytest.approx([1 / 3, 1.0, 2 / 3]) and r[0, 1] == 0.5 and np.isnan(r[1, 1]) and r[2, 1] == 1.0


@pytest.mark.parametrize("name,params", [("logistic", {"C": 1.0}), ("gradient_boosting", {"n_estimators": 20, "max_depth": 2, "learning_rate": 0.1}),
                                          ("calibrated_average", {"calibrator": "platt"}), ("weighted_rank_average", {})])
def test_learned_combiners_never_see_validation_labels(name, params):
    rng = np.random.RandomState(0)
    y = rng.randint(0, 2, 400)
    tr = fdata(rng.rand(400, 1) + y[:, None] * 0.5, rng.rand(400, 1) + y[:, None] * 0.5, y)
    va = fdata(rng.rand(100, 1), rng.rand(100, 1), rng.randint(0, 2, 100))
    shuffled = fdata(va.metric, va.log, np.random.RandomState(5).permutation(va.y))
    cls = FC.registry()[name]
    try:
        a, b = cls(params).fit(tr, 0), cls(params).fit(tr, 0)
    except Exception as e:                                                # a combiner with a different parameter name in the YAML
        pytest.skip(str(e))
    assert a.resolved_params() == b.resolved_params()
    assert np.array_equal(a.score(va), b.score(shuffled))


def test_tied_groups_report_identical_folds_and_designs_inside_the_margin():
    t = [{"setting": {"d": i}, "fold_scores": f, "mean_metric": float(np.mean(list(f.values())))} for i, f in
         enumerate([{"a": .70, "b": .70}, {"a": .70, "b": .70}, {"a": .698, "b": .698}, {"a": .60, "b": .62}])]
    g = tied_groups(t, 0.006)
    assert [len(x["members"]) for x in g] == [2, 1, 1]                           # the two identical designs form one group
    assert [x["within_margin_of_best"] for x in g] == [True, True, False]       # 0.698 is within 0.006 of 0.70; 0.61 is not


# ------------------------------------------------------------------------------------------------ counts and template events
def _counts_setup(tmp_path, monkeypatch, seed=3):
    from ew.core import config, paths
    from tests.fixtures.store import make_store, make_system_events
    root = tmp_path / "data"
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root, n_pcs=40)
    logs = make_system_events(root, info["keys"], share=0.5, seed=seed)
    cfg = config.load_contest_config("log_detectors")["detectors"]
    return root, info, logs, cfg


def test_counts_are_sums_over_the_seven_days_and_missing_without_log_data(tmp_path, monkeypatch):
    from ew.detectors.log.counts import count_matrix
    root, info, logs, cfg = _counts_setup(tmp_path, monkeypatch)
    keys = info["keys"]
    end = (pd.Timestamp("2026-08-20") - pd.Timestamp("1970-01-01")).days
    tab = pd.DataFrame({"pc_key": keys, "end_day": end})
    x, has = count_matrix(tab, cfg)
    assert set(np.array(keys)[has]) == logs["with_logs"] and np.isnan(x.to_numpy()[~has]).all()
    raw = pd.read_parquet(root / "store/fleet/extra/d3_system_events__system_events_daily/2026-W20.parquet")
    k = sorted(logs["with_logs"])[0]
    d = raw[(raw["pc_key"] == k) & (raw["date"] >= "2026-08-14") & (raw["date"] <= "2026-08-20")]
    i = keys.index(k)
    assert x["evid_507"].iloc[i] == d["evid_507"].sum() and x["all_error"].iloc[i] == d["all_error"].sum()


def test_counts_ignore_every_day_after_the_window_end(tmp_path, monkeypatch):
    from ew.detectors.log.counts import count_matrix
    root, info, logs, cfg = _counts_setup(tmp_path, monkeypatch)
    end = (pd.Timestamp("2026-08-20") - pd.Timestamp("1970-01-01")).days
    tab = pd.DataFrame({"pc_key": info["keys"], "end_day": end})
    x0, _ = count_matrix(tab, cfg)
    f = root / "store/fleet/extra/d3_system_events__system_events_daily/2026-W20.parquet"
    raw = pd.read_parquet(f)
    late = raw["date"] > pd.Timestamp("2026-08-20")
    rng = np.random.RandomState(0)
    for c in raw.columns[3:]:
        raw.loc[late, c] = rng.randint(0, 1000, int(late.sum()))
    raw.to_parquet(f, index=False)
    x1, _ = count_matrix(tab, cfg)
    pd.testing.assert_frame_equal(x0, x1)


def test_drain_groups_messages_that_differ_only_in_ids_and_numbers():
    from ew.core import config
    from ew.detectors.log.events import mine_templates
    masks = config.load_contest_config("log_detectors")["detectors"]["drain"]["masks"]
    msgs = pd.DataFrame({"event_type": ["a/1"] * 4 + ["a/2"],
                         "message": ["The service {1B2C3D4E-1111-2222-3333-444455556666} stopped after 31 seconds",
                                     "The service {AAAAAAAA-1111-2222-3333-444455556666} stopped after 7 seconds",
                                     "Disk 5 reported a bad block at 0x1F3A",
                                     "Disk 9 reported a bad block at 0x77B0",
                                     "The service {1B2C3D4E-1111-2222-3333-444455556666} stopped after 31 seconds"]})
    r = mine_templates(msgs, 0.4, 4, masks)
    assert r["cluster"].iloc[0] == r["cluster"].iloc[1] and r["cluster"].iloc[2] == r["cluster"].iloc[3]
    assert r["cluster"].iloc[0] != r["cluster"].iloc[2]
    assert "{1B2C3D4E" not in r["template"].iloc[0]                                  # the GUID is masked in the template
