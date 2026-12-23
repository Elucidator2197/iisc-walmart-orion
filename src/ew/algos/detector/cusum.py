"""CUSUM change-point detector (compare_v1; the midterm's): a one-sided-pair cumulative sum on each column of a PC's OWN daily series, in robust-scale units.

For a column: the baseline is the median and MAD of the PC's 28 days before the last 7 days (at least 7 values; scale = max(MAD, column minimum)); z_t = (x_t - median) / scale for the 7 days before the alert
day (a missing day adds nothing); S+ = max(0, S+ + z - k), S- = max(0, S- - z - k); the statistic of the column is the largest S reached in the window, and both sums restart at 0 whenever one exceeds the
threshold h. The family score is the largest statistic over the family's columns (missing when no column has a baseline). Parameters: threshold h {4, 5}, drift k {0.5, 1}."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from numba import njit, prange

from ew.algos import register
from ew.algos.base import Detector
from ew.algos.detector.robust_zscore_capped import _window


@njit(cache=True)
def _cusum(x_win, med, scale, k, h):
    sp = 0.0
    sn = 0.0
    best = 0.0
    seen = False
    for t in range(x_win.shape[0]):
        v = x_win[t]
        if np.isnan(v):
            continue
        seen = True
        z = (v - med) / scale
        sp = max(0.0, sp + z - k)
        sn = max(0.0, sn - z - k)
        m = max(sp, sn)
        if m > best:
            best = m
        if m > h:
            sp = 0.0
            sn = 0.0
    return best if seen else np.nan


@njit(parallel=True, cache=True)
def _score_batch(X, col_min, k, h):
    """X [rows, columns, 35]: 28 baseline days then the 7 window days."""
    rows, ncol, _ = X.shape
    out = np.full(rows, np.nan)
    for r in prange(rows):
        buf = np.empty(28)
        dev = np.empty(28)
        for c in range(ncol):
            med, mad = _window(X[r, c, :28], buf, dev, 7)
            if np.isnan(med):
                continue
            v = _cusum(X[r, c, 28:], med, max(mad, col_min[c]), k, h)
            if not np.isnan(v) and (np.isnan(out[r]) or v > out[r]):
                out[r] = v
    return out


@register("detector", "cusum")
class CUSUM(Detector):
    def fit(self, X_family: np.ndarray) -> "CUSUM":
        """Learns the column minimum (the 25th percentile of the non-zero own MADs) from windows X_family [rows, columns, 35]."""
        X = np.ascontiguousarray(X_family, dtype=np.float64)
        cm = []
        for c in range(X.shape[1]):
            m = np.array([_window(X[r, c, :28], np.empty(28), np.empty(28), 7)[1] for r in range(min(len(X), 20000))])
            m = m[np.isfinite(m) & (m > 0)]
            cm.append(float(np.percentile(m, 25)) if len(m) else 1.0)
        self.col_min = np.array(cm)
        self.model = "column minimum"
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        return _score_batch(np.ascontiguousarray(X_family, dtype=np.float64), np.asarray(self.col_min, dtype=np.float64), float(self.params["k"]), float(self.params["h"]))

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "baseline": "median and MAD of the 28 days before the 7-day window", "window_days": 7, "scale": "max(MAD, column minimum)", "restart": "both sums restart at 0 after exceeding h",
                "family_score": "largest statistic over the family's columns"}

    def library_versions(self) -> Dict[str, str]:
        import numba
        return {"numpy": np.__version__, "numba": numba.__version__}
