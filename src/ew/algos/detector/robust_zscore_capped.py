"""Robust z-score detector with a sane scale (MIXED architecture, mixed_v2, 30 Oct 2026). Replaces the MAD floor of 1e-6 of `robust_zscore` (mixed_v1), which gave a distance of (change) / 1e-6 for any
column that was flat over the previous 28 days. No tickets; the only thing learned is one scale minimum per column from the training weeks.

For one column of a family, a PC and a day (count columns are first replaced by log(1 + value), by the caller):
  current value x     the PC's value on the day before the alert day (the window end of the frame)
  own centre          median of the PC's previous `own_days` (28) daily values; exists with at least `min_values` (7) values; own MAD = their median absolute deviation (raw, not x 1.4826)
  peer centre         median over the PCs of the same hardware model that day; exists with at least `min_values` PCs having a value; peer MAD likewise
  scale               the largest of: own MAD (when the own centre exists), peer MAD (when the peer centre exists), the column minimum
  column minimum      the `col_min_percentile` (25th) percentile of the NON-ZERO own MADs of the column over the PC-days of the training weeks (the whole scorable fleet), fitted by `fit`
                      (1.0 when a column has no non-zero own MAD in training: the column never varies; listed in the run record)
  distance            distance = "own":  |x - own median| / scale                        (missing without an own centre)
                      distance = "own_and_peer":  max(|x - own median|, |x - peer median|) / scale   (over the centres that exist)
  capped distance     min(distance, cap)
  family score        mean of the `top_k` largest capped distances of the family (all of them when the family has fewer; missing when no column has a distance)
`score(X_family)` scores a small batch; `score_series` is the whole-fleet pass of mixed_v2: it keeps, for BOTH distance modes, the 3 largest distances of every family clipped at 10 (the largest cap of the
grid) as integers (1 + round(6000 x distance); 0 = empty), from which the family score of any (cap <= 10, top_k <= 3, distance) setting follows exactly (a cap is monotone: top-k of capped = capped top-k).
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from numba import njit, prange

from ew.algos import register
from ew.algos.base import Detector
from ew.algos.detector.robust_zscore import _median_sorted, peer_stats

QSCALE = 6000.0                  # quantisation of a stored distance: 1 + round(6000 x min(distance, 10)); 0 = empty slot (resolution 0.00017)
QMAX_CAP = 10.0
EMPTY = 0


@njit(cache=True)
def _window(hist, buf, dev, min_n):
    """(median, MAD) of the non-missing values of hist when there are at least min_n of them, else (nan, nan). buf, dev: work arrays."""
    n = 0
    for k in range(hist.shape[0]):
        v = hist[k]
        if not np.isnan(v):
            buf[n] = v
            n += 1
    if n < min_n:
        return np.nan, np.nan
    b = buf[:n]
    b.sort()
    med = _median_sorted(b, n)
    for k in range(n):
        dev[k] = abs(b[k] - med)
    d = dev[:n]
    d.sort()
    return med, _median_sorted(d, n)


@njit(cache=True)
def _distances(x, hist, buf, dev, pm, pd_, pn, min_n, col_min):
    """(own distance, own-and-peer distance) of the value x, uncapped; NaN where it does not exist."""
    med, mad = _window(hist, buf, dev, min_n)
    own_ok = not np.isnan(med)
    peer_ok = pn >= min_n and not np.isnan(pm)
    if not own_ok and not peer_ok:
        return np.nan, np.nan
    scale = col_min
    if own_ok and mad > scale:
        scale = mad
    if peer_ok and pd_ > scale:
        scale = pd_
    d_own = abs(x - med) if own_ok else -1.0
    d_peer = abs(x - pm) if peer_ok else -1.0
    z_own = d_own / scale if own_ok else np.nan
    z_both = max(d_own, d_peer) / scale
    return z_own, z_both


@njit(cache=True)
def _q(z):
    return 1 + np.uint16(np.rint(min(z, QMAX_CAP) * QSCALE))


@njit(cache=True)
def _insert_q(top, v):
    """Keep the largest values of `top` (uint16, descending, 0 = empty) after offering v >= 1."""
    k = top.shape[0]
    if v <= top[k - 1]:
        return
    j = k - 1
    while j > 0 and top[j - 1] < v:
        top[j] = top[j - 1]
        j -= 1
    top[j] = v


@njit(parallel=True, cache=True)
def own_mad_column(a, tcs, scorable, own_days, min_n):
    """Own MAD of one column [PC, day] for the current days tcs (index into the day axis): float32 [PC, len(tcs)], NaN where the PC-day is not scorable or has fewer than min_n values."""
    N = a.shape[0]
    Tn = tcs.shape[0]
    out = np.full((N, Tn), np.nan, dtype=np.float32)
    for i in prange(N):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        hist = np.empty(own_days)
        for ti in range(Tn):
            if not scorable[i, ti]:
                continue
            tc = tcs[ti]
            for k in range(own_days):
                hist[k] = a[i, tc - own_days + k]
            med, mad = _window(hist, buf, dev, min_n)
            if not np.isnan(mad):
                out[i, ti] = mad
    return out


@njit(parallel=True, cache=True)
def table_pass(A, tcs, PM, PD, PN, model_of, col_fam, col_min, top_own, top_both, own_days, min_n):
    """For every PC, current day tcs[t] and column of the table: the two distances, offered to the running top-3 of the column's family (top_* [family, PC, t, 3] uint16, updated in place)."""
    N, C, T = A.shape
    Tn = tcs.shape[0]
    for i in prange(N):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        hist = np.empty(own_days)
        m = model_of[i]
        for ti in range(Tn):
            tc = tcs[ti]
            for c in range(C):
                x = A[i, c, tc]
                if np.isnan(x):
                    continue
                if m >= 0:
                    pm, pd_, pn = np.float64(PM[ti, m, c]), np.float64(PD[ti, m, c]), PN[ti, m, c]
                else:
                    pm, pd_, pn = np.nan, np.nan, 0
                for k in range(own_days):
                    hist[k] = A[i, c, tc - own_days + k]
                z_own, z_both = _distances(np.float64(x), hist, buf, dev, pm, pd_, pn, min_n, col_min[c])
                if not np.isnan(z_own):
                    _insert_q(top_own[col_fam[c], i, ti], _q(z_own))
                if not np.isnan(z_both):
                    _insert_q(top_both[col_fam[c], i, ti], _q(z_both))


@njit(parallel=True, cache=True)
def family_scores_full(top, cap, k):
    """Family scores [PC, day, family] float32 of one setting from the stored top-3 (uint16 [family, PC, day, 3]): mean of the first k capped distances (NaN when none)."""
    f, n, t, _ = top.shape
    out = np.full((n, t, f), np.nan, dtype=np.float32)
    for i in prange(n):
        for ti in range(t):
            for q in range(f):
                s = 0.0
                m = 0
                for j in range(k):
                    v = top[q, i, ti, j]
                    if v == 0:
                        break
                    s += min((np.float64(v) - 1.0) / QSCALE, cap)
                    m += 1
                if m > 0:
                    out[i, ti, q] = s / m
    return out


@njit(parallel=True, cache=True)
def family_scores_rows(top, r, d, cap, k):
    """Family scores [rows, family] of the (PC row r, day d) pairs of one setting (r < 0 = not in the store: NaN)."""
    f = top.shape[0]
    n = r.shape[0]
    out = np.full((n, f), np.nan, dtype=np.float32)
    for a in prange(n):
        if r[a] < 0 or d[a] < 0:
            continue
        for q in range(f):
            s = 0.0
            m = 0
            for j in range(k):
                v = top[q, r[a], d[a], j]
                if v == 0:
                    break
                s += min((np.float64(v) - 1.0) / QSCALE, cap)
                m += 1
            if m > 0:
                out[a, q] = s / m
    return out


@njit(parallel=True, cache=True)
def share_at_cap(top, cap, k, scorable):
    """Per family: the PC-days (scorable ones) with a score, with the strongest column at the cap, and with the family score at the cap (all k columns at the cap). Returns int64 [3, family]."""
    f, n, t, _ = top.shape
    out = np.zeros((3, f), dtype=np.int64)
    for q in prange(f):
        a = b = c_ = 0
        for i in range(n):
            for ti in range(t):
                if not scorable[i, ti]:
                    continue
                v0 = top[q, i, ti, 0]
                if v0 == 0:
                    continue
                a += 1
                if (np.float64(v0) - 1.0) / QSCALE >= cap - 1e-9:
                    b += 1
                full = True
                for j in range(k):
                    vj = top[q, i, ti, j]
                    if vj == 0 or (np.float64(vj) - 1.0) / QSCALE < cap - 1e-9:
                        full = False
                        break
                if full:
                    c_ += 1
        out[0, q], out[1, q], out[2, q] = a, b, c_
    return out


@njit(parallel=True, cache=True)
def _score_batch(X, own_days, min_n, col_min, cap, top_k, both):
    rows, ncol, _ = X.shape
    out = np.full(rows, np.nan)
    for r in prange(rows):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        top = np.full(top_k, -1.0)
        for c in range(ncol):
            x = X[r, c, 0]
            if np.isnan(x):
                continue
            z_own, z_both = _distances(x, X[r, c, 1:1 + own_days], buf, dev, X[r, c, 1 + own_days], X[r, c, 2 + own_days], X[r, c, 3 + own_days], min_n, col_min[c])
            z = z_both if both else z_own
            if np.isnan(z):
                continue
            z = min(z, cap)
            if z > top[top_k - 1]:
                j = top_k - 1
                while j > 0 and top[j - 1] < z:
                    top[j] = top[j - 1]
                    j -= 1
                top[j] = z
        s = 0.0
        n = 0
        for j in range(top_k):
            if top[j] >= 0.0:
                s += top[j]
                n += 1
        if n > 0:
            out[r] = s / n
    return out


@njit(parallel=True, cache=True)
def _fit_batch(X, own_days, min_n):
    rows, ncol, _ = X.shape
    out = np.full((rows, ncol), np.nan)
    for r in prange(rows):
        buf = np.empty(own_days)
        dev = np.empty(own_days)
        for c in range(ncol):
            med, mad = _window(X[r, c, :own_days], buf, dev, min_n)
            out[r, c] = mad
    return out


def column_minimum(mads: np.ndarray, percentile: float, fallback: float = 1.0):
    """(minimum, n non-zero MADs, fallback used) from the own MADs of a column (zeros and NaN ignored)."""
    v = mads[np.isfinite(mads) & (mads > 0)]
    if len(v) == 0:
        return fallback, 0, True
    return float(np.percentile(v, percentile)), int(len(v)), False


@register("detector", "robust_zscore_capped")
class RobustZScoreCapped(Detector):
    def _p(self):
        return int(self.params["own_days"]), int(self.params["min_values"]), float(self.params["cap"]), int(self.params["top_k"]), self.params["distance"] == "own_and_peer"

    def fit(self, X_family: np.ndarray) -> "RobustZScoreCapped":
        """Learn the scale minimum of every column from training windows X_family [rows, columns, own_days] (the previous `own_days` values; NaN = missing)."""
        own, mn, _, _, _ = self._p()
        X = np.ascontiguousarray(X_family, dtype=np.float64)
        if X.ndim != 3 or X.shape[2] != own:
            raise ValueError(f"X_family must be [rows, columns, {own}]; got {X.shape}")
        mads = _fit_batch(X, own, mn)
        self.col_min = np.array([column_minimum(mads[:, c], float(self.params["col_min_percentile"]))[0] for c in range(X.shape[1])])
        self.model = "scale minimum per column: the %g-th percentile of the non-zero own MADs" % float(self.params["col_min_percentile"])
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        """X_family [rows, columns, 1 + own_days + 3] (current value, previous days, peer median, peer MAD, peer count); needs `fit` (or `col_min`) first."""
        own, mn, cap, k, both = self._p()
        X = np.ascontiguousarray(X_family, dtype=np.float64)
        if X.ndim != 3 or X.shape[2] != own + 4:
            raise ValueError(f"X_family must be [rows, columns, {own + 4}] (current, {own} previous days, peer median, peer MAD, peer count); got {X.shape}")
        return _score_batch(X, own, mn, np.asarray(self.col_min, dtype=np.float64), cap, k, both)

    def own_mad_column(self, a, tcs, scorable):
        own, mn, _, _, _ = self._p()
        return own_mad_column(a, tcs, scorable, own, mn)

    def peer_stats(self, A, tcs, order, seg, max_seg):
        return peer_stats(A, tcs, order, seg, max_seg)

    def score_series(self, A, tcs, PM, PD, PN, model_of, col_fam, col_min, top_own, top_both) -> None:
        own, mn, _, _, _ = self._p()
        table_pass(A, tcs, PM, PD, PN, model_of, col_fam, np.asarray(col_min, dtype=np.float64), top_own, top_both, own, mn)

    def new_top(self, n_family: int, n_pc: int, n_days: int) -> np.ndarray:
        return np.zeros((n_family, n_pc, n_days, 3), dtype=np.uint16)

    def family_scores(self, top: np.ndarray) -> np.ndarray:
        _, _, cap, k, _ = self._p()
        return family_scores_full(top, cap, k)

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "mad_scale": 1.0, "direction": "two_sided", "scale": "max(own MAD, peer MAD, column minimum)", "count_transform": "log(1 + value) for the count columns (configs/mixed_v2_columns.yaml)",
                "peer_group": "hardware model (registry), same day, whole fleet", "current_value": "daily value of the day before the alert day", "own_baseline": f"the {self.params['own_days']} days before the current day",
                "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        import numba
        return {"numpy": np.__version__, "numba": numba.__version__}
