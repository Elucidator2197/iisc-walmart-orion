"""Lifts the read-date caps of the frozen feature code for final_v1 and nothing else.

The caps (frame_v3b.settings.LAST_READ_DAY = 6 Sep and LAST_READ_WEEK = 36) were written for the validation weeks. For the test Saturdays the readings, the presence tables, the device table and the change
tables exist up to October, so they are raised to the end of the window of the last Saturday of the set (the day before it) and to the last week file of the data. A window still ends on S-1 for every Saturday
S (the window statistics cut each PC's array at S), ticket history still uses tickets opened before S, and no boosters, isotonic maps or settings change.
"""

from __future__ import annotations

import pandas as pd

from ew.final_v1 import settings as S
from ew.frame_v3b import settings as FS

LAST_WEEK = 43                                   # last week file of the daily tables and of the presence tables


def apply(sats) -> None:
    FS.LAST_READ_DAY = max(pd.Timestamp(x) for x in sats) - pd.Timedelta(days=1)
    FS.LAST_READ_WEEK = LAST_WEEK
    S.log(f"read caps for final_v1: last reading day {FS.LAST_READ_DAY.date()}, last week file W{FS.LAST_READ_WEEK}")
