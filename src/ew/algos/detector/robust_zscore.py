"""Robust z-score detector (MIXED architecture, mixed_v1, 30 Oct 2026). No tickets and no training: the score compares each PC with its own past and with its peers.

For one column of a family, a PC and a day:
  current value x      the PC's value on the day before the alert day (the window end of the frame)
  (a) own distance     |x - median| / max(MAD, floor) over the PC's previous `own_days` (28) daily values; missing with fewer than `min_values` (7) values
  (b) peer distance    |x - median| / max(MAD, floor) over the PCs of the same hardware model that day; missing with fewer than `min_values` PCs having a value
  column distance      the larger of (a) and (b) (the one that exists when only one exists; missing when neither)
  family score         the mean of the `top_k` (3) largest column distances of the family (of all of them when the family has fewer; missing when no column has a distance)
MAD = median absolute deviation (not multiplied by 1.4826), floor 1e-6, two-sided (the distance has no sign).

Two entry points that run the same numba code: `score(X_family)` for a small batch, X_family [rows, columns, 1 + own_days + 3] (channel 0 the current value, 1..own_days the previous days, then the
peer median, peer MAD and peer count of the column that day) and `score_series(...)`, the whole-fleet pass used by mixed_v1 (all PCs, all days, a table at a time; it updates the running top-k
distances of the families in place). `fit` learns nothing.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from numba import njit, prange

from ew.algos import register
from ew.algos.base import Detector


@njit(cache=True)
def _median_sorted(s, n):
    if n % 2 == 1:
        return s[n // 2]
    return 0.5 * (s[n // 2 - 1] + s[n // 2])


@njit(cache=True)
def _distance(x, hist, buf, dev, pm, pd_, pn, min_n, floor):
    """Column distance of the value x: the larger of the own and the peer distance (NaN when neither exists). hist: the previous values (NaN = missing); buf, dev: work arrays of its length."""
    if np.isnan(x):
        return np.nan
    z = np.nan
    n = 0
    for k in range(hist.shape[0]):
        v = hist[k]
        if not np.isnan(v):
            buf[n] = v
            n += 1
    if n >= min_n:
        b = buf[:n]
        b.sort()
        med = _median_sorted(b, n)
        for k in range(n):
            dev[k] = abs(b[k] - med)
        d = dev[:n]
        d.sort()
        mad = _median_sorted(d, n)
        z = abs(x - med) / max(mad, floor)
    if pn >= min_n and not np.isnan(pm):
        zp = abs(x - pm) / max(pd_, floor)
        if np.isnan(z) or zp > z:
            z = zp
    return z


@njit(cache=True)
def _insert(top, z):
    """Keep the largest values of `top` (descending; -1 = empty slot) after offering z >= 0."""
    k = top.shape[0]
    if z <= top[k - 1]:
        return
    j = k - 1
    while j > 0 and top[j - 1] < z:
        top[j] = top[j - 1]
        j -= 1
    top[j] = z


@njit(cache=True)
def _family_mean(top):
    s = 0.0
    n = 0
    for j in range(top.shape[0]):
        if top[j] >= 0.0:
            s += top[j]
            n += 1
    return s / n if n > 0 else np.nan


@njit(parallel=True, cache=True)
def _score_batch(X, own_days, min_n, floor, top_k):
    rows, ncol, _ = X.shape
    out = np.full(rows, np.nan)
    for r in prange(rows):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        top = np.full(top_k, -1.0)
        for c in range(ncol):
            z = _distance(X[r, c, 0], X[r, c, 1:1 + own_days], buf, dev, X[r, c, 1 + own_days], X[r, c, 2 + own_days], X[r, c, 3 + own_days], min_n, floor)
            if not np.isnan(z):
                _insert(top, z)
        out[r] = _family_mean(top)
    return out


@njit(parallel=True, cache=True)
def peer_stats(A, tcs, order, seg, max_seg):
    """Median, MAD and count over the PCs of each hardware model, for each current day tcs[t] and column. A [PC, column, day]; order: PC positions sorted by model; seg: segment starts (len models + 1)."""
    N, C, T = A.shape
    M = seg.shape[0] - 1
    Tn = tcs.shape[0]
    PM = np.full((Tn, M, C), np.nan, dtype=np.float32)
    PD = np.full((Tn, M, C), np.nan, dtype=np.float32)
    PN = np.zeros((Tn, M, C), dtype=np.int32)
    for q in prange(Tn * C):
        ti = q // C
        c = q % C
        tc = tcs[ti]
        buf = np.empty(max_seg)
        for m in range(M):
            n = 0
            for k in range(seg[m], seg[m + 1]):
                v = A[order[k], c, tc]
                if not np.isnan(v):
                    buf[n] = v
                    n += 1
            PN[ti, m, c] = n
            if n >= 1:
                b = buf[:n]
                b.sort()
                med = _median_sorted(b, n)
                for j in range(n):
                    b[j] = abs(b[j] - med)
                b.sort()
                PM[ti, m, c] = med
                PD[ti, m, c] = _median_sorted(b, n)
    return PM, PD, PN


@njit(parallel=True, cache=True)
def table_pass(A, tcs, PM, PD, PN, model_of, col_fam, top, own_days, min_n, floor):
    """For every PC, current day tcs[t] and column of the table: the column distance, offered to the running top-k of the column's family (top [family, PC, t, k], updated in place)."""
    N, C, T = A.shape
    Tn = tcs.shape[0]
    for i in prange(N):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        m = model_of[i]
        for ti in range(Tn):
            tc = tcs[ti]
            for c in range(C):
                x = A[i, c, tc]
                if np.isnan(x):
                    continue
                if m >= 0:
                    pm, pd_, pn = PM[ti, m, c], PD[ti, m, c], PN[ti, m, c]
                else:
                    pm, pd_, pn = np.nan, np.nan, 0
                z = _distance(np.float64(x), A[i, c, tc - own_days:tc], buf, dev, np.float64(pm), np.float64(pd_), pn, min_n, floor)
                if not np.isnan(z):
                    _insert(top[col_fam[c], i, ti], z)


@njit(parallel=True, cache=True)
def family_means(top):
    f, n, t, k = top.shape
    out = np.full((n, t, f), np.nan, dtype=np.float32)
    for i in prange(n):
        for ti in range(t):
            for q in range(f):
                out[i, ti, q] = _family_mean(top[q, i, ti])
    return out


@register("detector", "robust_zscore")
class RobustZScore(Detector):
    def fit(self, X_family: np.ndarray) -> "RobustZScore":
        self.model = "none (the score compares each PC with its own past and its peers; nothing is learned)"
        return self

    def _p(self):
        return int(self.params["own_days"]), int(self.params["min_values"]), float(self.params["mad_floor"]), int(self.params["top_k"])

    def score(self, X_family: np.ndarray) -> np.ndarray:
        own, mn, fl, k = self._p()
        X = np.ascontiguousarray(X_family, dtype=np.float64)
        if X.ndim != 3 or X.shape[2] != own + 4:
            raise ValueError(f"X_family must be [rows, columns, {own + 4}] (current, {own} previous days, peer median, peer MAD, peer count); got {X.shape}")
        return _score_batch(X, own, mn, fl, k)

    def peer_stats(self, A, tcs, order, seg, max_seg):
        return peer_stats(A, tcs, order, seg, max_seg)

    def score_series(self, A, tcs, PM, PD, PN, model_of, col_fam, top) -> None:
        own, mn, fl, _ = self._p()
        table_pass(A, tcs, PM, PD, PN, model_of, col_fam, top, own, mn, fl)

    def new_top(self, n_family: int, n_pc: int, n_days: int) -> np.ndarray:
        return np.full((n_family, n_pc, n_days, int(self.params["top_k"])), -1.0, dtype=np.float32)

    def family_scores(self, top: np.ndarray) -> np.ndarray:
        return family_means(top)

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "mad_scale": 1.0, "direction": "two_sided", "combine_references": "max of own and peer distance", "peer_group": "hardware model (registry), same day, whole fleet",
                "current_value": "daily value of the day before the alert day", "own_baseline": f"the {self.params['own_days']} days before the current day", "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        import numba
        return {"numpy": np.__version__, "numba": numba.__version__}
