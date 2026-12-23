"""Day-by-day calibrated A4 scores for the simulator.

    source.day(j) -> (pcs, C7, W): universe indices of the PCs scored that day (ascending), the calibrated 7-day DAILY scores [n, 8] and, on a Saturday, the calibrated WEEKLY Saturday scores [n, 8]
    (same PCs, same order: the weekly model scores the Saturday rows of the daily matrix), otherwise None. Calibration: isotonic functions fitted on the out-of-fold scores of the last four training
    weeks (W28-W31), the setting of step 17 (variant 'last4').
ChoiceSource: the four choice weeks (W28-W31), out-of-fold scores. ValSource: the five validation weeks (W32-W36), the models of step 17 (A4 daily 7-day, A4 weekly), regenerated.
"""

from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import pandas as pd

from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as DS
from ew.direct_mix import choice_scores as CS
from ew.direct_mix import settings as S


def calibrate(fn, x):
    return AL.Calibrators.apply(fn, x)


class _Base:
    def __init__(self):
        self.cal = AL.Calibrators("last4")
        self.iso_d = self.cal.family("A4_base")["7"]
        self.iso_w = self.cal.weekly("A4")

    def cal_daily(self, raw: np.ndarray) -> np.ndarray:
        return np.column_stack([calibrate(self.iso_d[str(i)], raw[:, i]) for i in range(S.K)])

    def cal_weekly(self, raw: np.ndarray) -> np.ndarray:
        return np.column_stack([calibrate(self.iso_w[str(i)], raw[:, i]) for i in range(S.K)])


class ChoiceSource(_Base):
    def __init__(self):
        super().__init__()
        self.store = CS.ChoiceRaw()
        self.ad0 = S.CHOICE_AD0
        self.dates = S.CHOICE_DAYS

    def day(self, j: int) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        pcs = self.store.day(j)
        C7 = self.cal_daily(self.store.day_raw(j))
        W = self.cal_weekly(self.store.sat_raw(j)) if S.is_saturday(self.dates[j]) else None
        return pcs, C7, W


class ValSource(_Base):
    def __init__(self):
        super().__init__()
        self.store = AL.Store(["A4_base", "A4_rc"])
        self.ad0 = EL.VAL_AD0
        self.dates = DS.days(DS.VAL_FIRST, DS.VAL_LAST)

    def day(self, j: int) -> Tuple[np.ndarray, np.ndarray, Optional[np.ndarray]]:
        pcs = self.store.day(j)
        raw = self.store.day_raw("A4_base", j)[:, DS.WINDOWS.index(7), :]
        C7 = self.cal_daily(raw)
        W = None
        if S.is_saturday(self.dates[j]):
            assert np.array_equal(self.store.sat_pc(j), pcs)
            W = self.cal_weekly(self.store.sat_raw("A4", j))
        return pcs, C7, W


def n_saturday(src, scor: np.ndarray) -> np.ndarray:
    """Scorable PCs on the Saturday of each block."""
    n_blocks = len(src.dates) // 7
    return np.array([int(scor[:, src.ad0 + 7 * b + 5].sum()) for b in range(n_blocks)])
