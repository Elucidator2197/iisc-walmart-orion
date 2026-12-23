"""Round 2, step 0b: the real lock is the one of the current plan. The first-plan toy tests run with the first plan's lock lists inside their own modules
(tests/fixtures/first_plan_guard.py); this module has no such marker, so it sees the real lists of configs/frame.yaml, and it checks that the fixture puts them back."""

from __future__ import annotations

import pytest

from ew.cases import folds as FO
from ew.core import config

REAL_TEST = [f"2026-W{w}" for w in range(37, 42)]
REAL_LIVE = ["2026-W42", "2026-W43"]


def test_the_real_lock_lists_are_the_test_block_and_the_live_check_of_the_current_plan():
    f = config.load_section("frame")["folds"]
    assert f["locked_test_weeks"] == REAL_TEST and f["live_check_weeks"] == REAL_LIVE
    assert FO.locked_weeks() == REAL_TEST + REAL_LIVE


@pytest.mark.parametrize("week", REAL_TEST + REAL_LIVE)
def test_every_real_locked_week_is_refused_without_the_freeze_marker(week, tmp_path, monkeypatch):
    monkeypatch.setattr(FO, "frozen", lambda: False)
    with pytest.raises(FO.LockedWeeksError):
        FO.assert_readable([week])


def test_w36_is_readable_and_the_first_locked_day_is_the_monday_of_w37(monkeypatch):
    import pandas as pd
    monkeypatch.setattr(FO, "frozen", lambda: False)
    FO.assert_readable(["2026-W36"])
    FO.assert_day_readable(pd.Timestamp("2026-09-06"))
    with pytest.raises(FO.LockedWeeksError):
        FO.assert_day_readable(pd.Timestamp("2026-09-07"))


def test_the_first_plan_fixture_changes_the_lists_inside_and_puts_them_back_after():
    from tests.fixtures import first_plan_guard as G
    before = list(config.load_section("frame")["folds"]["locked_test_weeks"])
    undo = G.enable()
    assert FO.locked_weeks() == G.FIRST_PLAN_LOCKED_TEST + G.FIRST_PLAN_LIVE
    undo()
    assert config.load_section("frame")["folds"]["locked_test_weeks"] == before == REAL_TEST
