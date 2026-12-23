"""Reading the weeks after W39: a contest run never lists the event files of W40 and later; a frozen model does when it is told the last week (cfg["last_week"]), and only after
the freeze marker exists. Also the measures of a scored set on a hand-worked example (ew.freeze.locked_metrics)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import brier_score_loss, roc_auc_score

from ew.cases import addons as AD
from ew.cases import features as F
from ew.cases import folds as FO
from ew.core import config, paths
from ew.detectors.log import counts as CT
from ew.freeze import locked_metrics as LM
from tests.fixtures.locked_root import info, locked_template, root  # noqa: F401  (fixtures)

SRC = ("d3_system_events", "system_events_daily")

FIRST_PLAN_CALENDAR = True          # round 2, step 0b: the lock lists inside this module are the first plan's (tests/fixtures/first_plan_guard.py); the real guard is untouched


def cfg_for(**kw):
    return {**config.load_contest_config("log_detectors")["detectors"], **kw}


def rows_for(info, day: str, n: int = 40):
    keys = sorted(info["keys"])[:n]
    return pd.DataFrame({"pc_key": keys, "end_day": F.to_day(pd.Timestamp(day))})


# ---------------------------------------------------------------------------------------------------- the file lists
def test_the_default_list_stops_at_w39_and_a_later_week_is_listed_only_when_asked(root):
    names = lambda files: [p.rsplit("/", 1)[-1] for p in files]
    default = names(AD.week_files(*SRC))
    assert default == ["2026-W20.parquet"] and names(AD.week_files(*SRC, last_week="2026-W41"))[-3:] == ["2026-W20.parquet", "2026-W40.parquet", "2026-W41.parquet"]
    assert names(AD.week_files(*SRC, last_week=None)) == default and len(AD.schemas(*SRC, last_week="2026-W43")) == 5 and len(AD.schemas(*SRC)) == 1


# ---------------------------------------------------------------------------------------------------- the counts of the detectors
def test_counts_of_a_window_after_w39_are_missing_by_default_and_present_when_the_week_is_given(root, info):
    table = rows_for(info, "2026-10-20")                                                    # the 7-day window lies in W43
    c0, has0 = CT.count_matrix(table, cfg_for())
    c1, has1 = CT.count_matrix(table, cfg_for(last_week="2026-W43"))
    assert not has0.any() and c0.isna().all().all()
    with_logs = [i for i, k in enumerate(table["pc_key"]) if k in info["keys"][: int(len(info["keys"]) * 0.7)]]
    assert has1[with_logs].all() and not has1[[i for i in range(len(table)) if i not in with_logs]].any() and (c1.loc[has1, "all_critical"] >= 0).all()


def test_a_window_that_reaches_into_a_later_week_sums_the_days_of_both_files(root, info):
    """Window end 2026-10-01: days 09-25 to 10-01. Default: only the 09-25..09-27 days of the old file; with W40 listed the days 09-28..10-01 add to it."""
    table = rows_for(info, "2026-10-01")
    default, _ = CT.count_matrix(table, cfg_for())
    full, _ = CT.count_matrix(table, cfg_for(last_week="2026-W40"))
    both = (full["evid_507"] - default["evid_507"]).dropna()
    assert (both > 0).any() and (both >= 0).all()                                            # the truncated window silently under-counts: this is why the week must be passed


def test_a_later_week_cannot_be_listed_before_the_freeze_marker_exists(root, info):
    paths.get_freeze_marker().unlink()
    with pytest.raises(FO.LockedWeeksError):
        CT.count_matrix(rows_for(info, "2026-10-20"), cfg_for(last_week="2026-W43"))
    CT.count_matrix(rows_for(info, "2026-09-20"), cfg_for())                                 # the default never needs the marker


# ---------------------------------------------------------------------------------------------------- the measures of a scored set
def table():
    return pd.DataFrame({"pc_key": [f"p{i}" for i in range(8)], "ref_day": pd.to_datetime(["2026-09-29", "2026-09-30", "2026-10-01", "2026-10-06", "2026-10-07",
                                                                                         "2026-10-08", "2026-10-09", "2026-10-10"]),
                         "label": [1, 0, 0, 1, 0, 0, 1, 0], "week": ["2026-W40"] * 3 + ["2026-W41"] * 5, "weight": [1, 4, 4, 1, 4, 4, 1, 4.0],
                         "seen": [True, True, False, True, False, False, True, True], "known_problem": [False, True, False, False, False, False, False, False],
                         "ticket_opened": pd.to_datetime(["2026-09-29", None, None, "2026-10-06", None, None, "2026-10-09", None])})


RAW = np.array([0.9, 0.1, 0.4, 0.8, 0.3, np.nan, 0.2, 0.5])
RISK = np.array([0.7, 0.1, 0.3, 0.6, 0.2, np.nan, 0.1, 0.4])
TH = config.load_contest_config("predictor")["thresholds"]


def test_the_measures_are_those_of_the_scored_rows_with_the_blocks_worked_out_by_hand():
    m = LM.measures(table(), RAW, RISK, TH, ["2026-W40", "2026-W41"])
    ok = ~np.isnan(RAW)
    y = np.array([1, 0, 0, 1, 0, 0, 1, 0])
    assert m["rows_scored"] == 7 and m["rows_missing"] == 1 and m["rows"] == 7 and m["cases"] == 3
    assert m["roc_auc"] == pytest.approx(roc_auc_score(y[ok], RAW[ok]))
    assert m["per_week"]["2026-W40"]["rows"] == 3 and m["per_week"]["2026-W41"]["rows"] == 4 and m["per_week"]["2026-W40"]["cases"] == 1
    assert m["seen"]["rows"] == 5 and m["seen"]["cases"] == 3 and m["seen"]["roc_auc"] == pytest.approx(5 / 6)         # cases score 0.9, 0.8, 0.2; the two healthy rows 0.1, 0.5
    assert m["unseen"]["rows"] == 2 and m["unseen"]["cases"] == 0 and np.isnan(m["unseen"]["roc_auc"])
    assert m["calibrated"]["brier"] == pytest.approx(brier_score_loss(y[ok], RISK[ok])) and m["known_problem"] == {"rows": 1, "cases": 0}
    w = np.array([1, 4, 4, 1, 4, 4, 1, 4.0])[ok]
    assert m["calibrated"]["brier_weighted"] == pytest.approx(np.average((RISK[ok] - y[ok]) ** 2, weights=w))
    assert m["calibrated"]["case_share_weighted"] == pytest.approx(np.average(y[ok], weights=w))


def test_a_week_without_rows_has_no_measures_and_a_subset_with_one_class_has_no_auc():
    t = table()
    m = LM.measures(t, RAW, RISK, TH, ["2026-W40", "2026-W41", "2026-W42"])
    assert m["per_week"]["2026-W42"] == {"rows": 0, "cases": 0}
    one = LM.subset_measures([0, 0, 0], [0.1, 0.2, 0.3])
    assert one["rows"] == 3 and one["cases"] == 0 and np.isnan(one["roc_auc"])
    assert LM.subset_measures([], [])["rows"] == 0


def test_a_set_where_no_row_has_a_score_is_refused():
    with pytest.raises(ValueError, match="no row of the set has a score"):
        LM.measures(table(), np.full(8, np.nan), np.full(8, np.nan), TH, ["2026-W40"])


def test_readable_files_leaves_out_the_locked_weeks_until_the_freeze_marker_exists(tmp_path, monkeypatch):
    """STEP 3C: the data gate and the EDA list week files through this function, so they never open a file of W40 to W43 before the freeze."""
    from ew.cases import folds as FO
    from ew.core import paths
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(tmp_path / "data"))
    files = [tmp_path / f"2026-W{w:02d}.parquet" for w in (38, 39, 40, 41, 42, 43)]
    assert [f.stem for f in FO.readable_files(files)] == ["2026-W38", "2026-W39"]
    m = paths.get_freeze_marker()
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text("x")
    assert len(FO.readable_files(files)) == 6
