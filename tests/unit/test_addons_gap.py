"""ROUNDS step 0c: why the add-on group `category_scores` is "not judged" on the early validation folds (the stored dev skip of the stopped timing run): the table has no
Windows rows from 2 May to 20 Sep 2026 (configs/frame.yaml `category_gap_where`), so a validation window that ends on or before 20 Sep holds no data. Config arithmetic only."""

from __future__ import annotations

from datetime import date, timedelta

from ew.cases import folds as FO
from ew.core import config

FRAME = config.load_section("frame")
GAP_DAYS = int(FRAME["r1"]["gap_days"])


def window_end_range(week):
    monday = FO.monday_of(week).date()
    return monday - timedelta(days=GAP_DAYS), monday + timedelta(days=6) - timedelta(days=GAP_DAYS)


def test_the_category_group_excludes_the_dates_of_the_gap():
    where = FRAME["addons"]["category_gap_where"]
    assert "2026-05-02" in where and "2026-09-20" in where and where.strip().startswith("NOT")
    assert FRAME["addons"]["groups"]["category_scores"]["where"] == "category_gap_where"


def test_validation_weeks_w36_to_w38_have_windows_inside_the_gap_and_w39_reaches_past_it():
    last_gap_day = date(2026, 9, 20)
    for wk in ("2026-W36", "2026-W37", "2026-W38"):
        latest_end = window_end_range(wk)[1]
        assert latest_end <= last_gap_day, f"{wk}: windows end up to {latest_end}, past the gap"
    assert window_end_range("2026-W39")[1] > last_gap_day
