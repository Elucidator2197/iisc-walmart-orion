"""The lock lists of the first plan, for the tests of the first-plan contests only (round 2, step 0b).

The first plan's code names its weeks itself (frame.py `load_tickets` reads W05-W39, the v6 design is W35-W39, the folds are W36-W39), so a toy store for it must hold those weeks. Since
28 Oct 2026 the real guard (configs/frame.yaml `folds.locked_test_weeks`) locks W37-W41, which is correct for the real data and refuses these weeks. The unit tests of that code check its logic
on synthetic data, so inside a test module that sets `FIRST_PLAN_CALENDAR = True` the two lock lists are the first plan's (locked test W40-W41, live check W42-W43). Nothing else changes: the guard
code is the real one, a toy week inside the toy locks is refused exactly as before (tests/unit/test_locked_reading.py), the configuration files on disk are untouched, and
tests/unit/test_locked_real_calendar.py pins the real lists.
"""

from __future__ import annotations

import copy
from typing import Callable

FIRST_PLAN_LOCKED_TEST = ["2026-W40", "2026-W41"]
FIRST_PLAN_LIVE = ["2026-W42", "2026-W43"]


def enable() -> Callable[[], None]:
    from ew.core import config
    folds = config.load_section("frame")["folds"]
    saved = copy.deepcopy({k: folds[k] for k in ("locked_test_weeks", "live_check_weeks")})
    folds["locked_test_weeks"][:] = FIRST_PLAN_LOCKED_TEST          # in place: ew.cases.folds holds a reference to this dict
    folds["live_check_weeks"][:] = FIRST_PLAN_LIVE

    def undo() -> None:
        folds["locked_test_weeks"][:] = saved["locked_test_weeks"]
        folds["live_check_weeks"][:] = saved["live_check_weeks"]
    return undo
