"""Shared parts of every detector (variant A): the detector interface, the out-of-fold groups, rule C6 and the row views.

A detector is fitted on the HEALTHY rows (label 0) of a fold's training weeks and gives one score per row, higher = more unusual;
a score can be declared missing (NaN) when the row has no input for that detector (a PC with no log data). Every score uses readings
and events dated up to the window end (3 days before the reference day) only.

  oof_group(pc_key)   one of 5 groups from the salted hash of the PC key. An out-of-fold training row is scored by a detector fitted
                      on the healthy rows of the OTHER four groups, so a detector never scores a PC with a model fitted on that PC's group.
  C6Filler            rule C6 for the 135 inputs: a reading missing for the whole window is filled from a donor row that has it
                      (the donor is chosen by a hash of the row, so a score does not depend on which other rows are scored), any
                      other gap takes the training median; a missing reading is never filled with zero.
  RowViews            the inputs a detector can read for a table of rows: the 135 inputs, the daily values of the window, the 7-day
                      event counts, the template sequences. Views are built once per table and sliced for subsets.
Settings: the `detectors` block of the contest YAML.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.cases.frame import salted_u

OOF_GROUPS = 5
OOF_SALT = "oof-group"
READINGS = len(F.METRICS)
STATS = len(F.STATS)


def oof_group(pc_key: str) -> int:
    """Group 0..4 of a PC from the salted hash of its key (the same PC is always in the same group)."""
    return min(OOF_GROUPS - 1, int(salted_u(str(pc_key), OOF_SALT) * OOF_GROUPS))


def oof_groups(pc_keys) -> np.ndarray:
    return np.array([oof_group(p) for p in pc_keys], dtype=int)


def worse_sign(reading: str, stat: str) -> float:
    """+1 when a higher value of this summary is worse, -1 when a lower value is worse."""
    if stat in ("std", "cusum"):
        return 1.0
    return -1.0 if reading in F.BAD_LOW else 1.0


def input_signs() -> np.ndarray:
    """Worse direction of each of the 135 inputs, in column order."""
    return np.array([worse_sign(m, s) for m in F.METRICS for s in F.STATS])


class C6Filler:
    """Rule C6 for matrices of the 135 inputs (15 readings x 9 summaries)."""

    def __init__(self, seed_salt: str = "c6"):
        self.salt = seed_salt

    @staticmethod
    def blocks():
        return [list(range(i * STATS, (i + 1) * STATS)) for i in range(READINGS)]

    def fit(self, x: np.ndarray) -> "C6Filler":
        x = np.asarray(x, dtype=float)
        self.donors_ = [x[~np.isnan(x[:, b]).all(axis=1)][:, b] for b in self.blocks()]
        with np.errstate(all="ignore"):
            self.median_ = np.nanmedian(x, axis=0)
        self.median_ = np.where(np.isnan(self.median_), 0.0, self.median_)
        return self

    def transform(self, x: np.ndarray, keys: Optional[pd.DataFrame] = None) -> np.ndarray:
        x = np.array(x, dtype=float, copy=True)
        for j, (b, donors) in enumerate(zip(self.blocks(), self.donors_)):
            miss = np.flatnonzero(np.isnan(x[:, b]).all(axis=1))
            if len(miss) and len(donors):
                for i in miss:
                    tag = f"{keys['pc_key'].iloc[i]}|{keys['ref_day'].iloc[i]}|{j}" if keys is not None else f"{i}|{j}"
                    x[i, b] = donors[int(salted_u(tag, self.salt) * len(donors)) % len(donors)]
        nan = np.isnan(x)
        if nan.any():
            x[nan] = np.take(self.median_, np.where(nan)[1])
        return x


class RowViews:
    """The inputs a detector can read for a table of rows (built once, sliced for subsets)."""

    def __init__(self, table: pd.DataFrame, cfg: Dict[str, Any], cache: Optional[Dict[str, Any]] = None):
        self.table, self.cfg = table.reset_index(drop=True), cfg
        self._cache: Dict[str, Any] = cache or {}

    def __len__(self) -> int:
        return len(self.table)

    @property
    def keys(self) -> pd.DataFrame:
        return self.table[["pc_key", "ref_day"]]

    def x135(self) -> np.ndarray:
        if "x135" not in self._cache:
            self._cache["x135"] = self.table[F.FEATURE_COLS].to_numpy(dtype=float)
        return self._cache["x135"]

    def daily(self, span: int) -> np.ndarray:
        """[n, span + 1, 15] daily values of the window; NaN where a day has no reading."""
        k = f"daily{span}"
        if k not in self._cache:
            from ew.predictor.extras import window_tensor
            self._cache[k] = window_tensor(self.table, span)
        return self._cache[k]

    def cached(self, name: str, build):
        if name not in self._cache:
            self._cache[name] = build(self.table)
        return self._cache[name]

    def subset(self, mask) -> "RowViews":
        """Views of the rows where mask is true (cached arrays are sliced, not rebuilt)."""
        mask = np.asarray(mask, dtype=bool)
        cache = {}
        for k, v in self._cache.items():
            if isinstance(v, np.ndarray) and len(v) == len(mask):
                cache[k] = v[mask]
            elif isinstance(v, tuple) and all(isinstance(a, np.ndarray) and len(a) == len(mask) for a in v):
                cache[k] = tuple(a[mask] for a in v)
            elif isinstance(v, pd.DataFrame) and len(v) == len(mask):
                cache[k] = v[mask].reset_index(drop=True)
        return RowViews(self.table[mask], self.cfg, cache)


class Detector:
    """Interface: fit(views of healthy rows, seed) -> self; score(views) -> one float per row (NaN = declared missing)."""

    name = "detector"

    def __init__(self, params: Dict[str, Any]):
        self.params = dict(params)

    def fit(self, views: RowViews, seed: int) -> "Detector":
        raise NotImplementedError

    def score(self, views: RowViews) -> np.ndarray:
        raise NotImplementedError

    def resolved_params(self) -> Dict[str, Any]:
        """Every parameter of the fitted detector, library defaults included (stored in the result row)."""
        return dict(self.params)


class ScaledInputs:
    """The 135 inputs prepared for a row-based detector: rule C6, then standardised on the healthy rows and clipped to +-10."""

    def fit(self, views: RowViews) -> "ScaledInputs":
        from sklearn.preprocessing import StandardScaler
        x = views.x135()
        self.filler = C6Filler().fit(x)
        z = self.filler.transform(x, views.keys)
        self.scaler = StandardScaler().fit(z)
        return self

    def transform(self, views: RowViews) -> np.ndarray:
        z = self.filler.transform(views.x135(), views.keys)
        return np.clip(self.scaler.transform(z), -10.0, 10.0)


class DailySeries:
    """The daily values of the window prepared for the day-by-day detectors, worse direction made positive.

    A reading missing for the whole window is replaced by the series of a donor row (chosen by a hash of the row, rule C6);
    a missing day takes the median of that row's own days of the reading. Nothing is ever filled with zero.
    """

    def fit(self, views: RowViews, span: int) -> "DailySeries":
        a = views.daily(span)
        self.donors_ = [a[~np.isnan(a[:, :, j]).all(axis=1)][:, :, j] for j in range(READINGS)]
        self.sign_ = np.array([-1.0 if m in F.BAD_LOW else 1.0 for m in F.METRICS])
        return self

    def transform(self, views: RowViews, span: int) -> np.ndarray:
        a = np.array(views.daily(span), dtype=np.float64, copy=True)
        keys = views.keys
        for j in range(READINGS):
            whole = np.isnan(a[:, :, j]).all(axis=1)
            donors = self.donors_[j]
            for i in np.flatnonzero(whole):
                if len(donors):
                    tag = f"{keys['pc_key'].iloc[i]}|{keys['ref_day'].iloc[i]}|d{j}"
                    a[i, :, j] = donors[int(salted_u(tag, "c6") * len(donors)) % len(donors)]
            with np.errstate(all="ignore"):
                med = np.nanmedian(a[:, :, j], axis=1)
            miss = np.isnan(a[:, :, j])
            a[:, :, j] = np.where(miss, med[:, None], a[:, :, j])
        a = np.where(np.isnan(a), 0.0, a) * 1.0       # a reading that no donor could fill stays flat (all donors missing)
        return a * self.sign_[None, None, :]


def standardise_by_base(series: np.ndarray, base_days: int):
    """Mean and standard deviation of the first `base_days` days of each row and reading, with a floor on the deviation."""
    base = series[:, :base_days, :]
    mu = base.mean(axis=1)
    sd = base.std(axis=1)
    sd = np.maximum(sd, 0.1 * np.abs(mu) + 1e-3)
    return mu, sd
