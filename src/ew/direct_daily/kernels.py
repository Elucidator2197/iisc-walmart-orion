"""Numba kernels: window summaries and recent-change inputs for (PC, day) pairs.

A is [PC, T, K] float32 (NaN = no value). A pair (p, e) is the PC row p and the exclusive end index e: its window is A[p, e - 43 : e, :] (the 43 days ending the day before the alert day).
Out [pairs, K, NS] float32 (NaN where undefined):
  0 mean  1 min  2 max  3 std (population)  4 first  5 last  6 delta (last - first)  7 slope (least squares per day)  8 cusum (peak of the one-sided running sum of sign * (x - median))
  9 days with a value  10 rc1  11 rc3  12 rc7  (recent change: mean of the last 1 / 3 / 7 days of the window minus the window median, divided by the median absolute deviation; NaN with fewer than 7
  days of values)  13 median  14 median absolute deviation (15 spare)
The definitions of 0-8 are those of ew.issue_b.frame.summaries9 / ew.frame_v3b.features (mean, max, last, trend = slope, ndays) so the weekly frame inputs are reproduced.
Scale of the recent change: the MAD; when the MAD is 0 the mean absolute deviation about the median; when that is 0 too, 1 (raw units): a spike on a flat series stays visible.
"""

from __future__ import annotations

import numpy as np
from numba import njit, prange

SPAN = 43
NS = 16
MIN_DAYS_RC = 7


@njit(cache=True)
def _sort_small(a, n):
    for i in range(1, n):
        v = a[i]
        j = i - 1
        while j >= 0 and a[j] > v:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = v


@njit(cache=True)
def _median_sorted(a, n):
    if n == 0:
        return np.nan
    if n % 2 == 1:
        return a[n // 2]
    return 0.5 * (a[n // 2 - 1] + a[n // 2])


@njit(parallel=True, cache=True)
def window_stats(A, pi, ei, sign, out):
    m = pi.shape[0]
    K = A.shape[2]
    for q in prange(m):
        p = pi[q]
        s = ei[q] - SPAN
        vals = np.empty(SPAN)
        tix = np.empty(SPAN)
        srt = np.empty(SPAN)
        dev = np.empty(SPAN)
        for c in range(K):
            n = 0
            tot = 0.0
            mn = np.inf
            mx = -np.inf
            for t in range(SPAN):
                v = A[p, s + t, c]
                if v == v:
                    vals[n] = v
                    tix[n] = t
                    srt[n] = v
                    tot += v
                    if v < mn:
                        mn = v
                    if v > mx:
                        mx = v
                    n += 1
            for j in range(NS):
                out[q, c, j] = np.nan
            out[q, c, 9] = n
            if n == 0:
                continue
            mean = tot / n
            ss = 0.0
            for i in range(n):
                ss += (vals[i] - mean) ** 2
            out[q, c, 0] = mean
            out[q, c, 1] = mn
            out[q, c, 2] = mx
            out[q, c, 3] = np.sqrt(ss / n)
            out[q, c, 4] = vals[0]
            out[q, c, 5] = vals[n - 1]
            out[q, c, 6] = vals[n - 1] - vals[0]
            xm = 0.0
            for i in range(n):
                xm += tix[i]
            xm /= n
            sxx = 0.0
            sxy = 0.0
            for i in range(n):
                dx = tix[i] - xm
                sxx += dx * dx
                sxy += dx * (vals[i] - mean)
            out[q, c, 7] = sxy / sxx if sxx > 0 else 0.0
            _sort_small(srt, n)
            med = _median_sorted(srt, n)
            out[q, c, 13] = med
            # cusum over the 43 days in time order (days without a value add nothing)
            running = 0.0
            peak = 0.0
            for t in range(SPAN):
                v = A[p, s + t, c]
                d = sign[c] * (v - med) if v == v else 0.0
                running = max(0.0, running + d)
                if running > peak:
                    peak = running
            out[q, c, 8] = peak
            if n >= MIN_DAYS_RC:
                tad = 0.0
                for i in range(n):
                    dev[i] = abs(vals[i] - med)
                    tad += dev[i]
                _sort_small(dev, n)
                mad = _median_sorted(dev, n)
                out[q, c, 14] = mad
                scale = mad
                if scale <= 0.0:
                    scale = tad / n
                if scale <= 0.0:
                    scale = 1.0
                for w_i, w in enumerate((1, 3, 7)):
                    sw = 0.0
                    nw = 0
                    for t in range(SPAN - w, SPAN):
                        v = A[p, s + t, c]
                        if v == v:
                            sw += v
                            nw += 1
                    if nw > 0:
                        out[q, c, 10 + w_i] = (sw / nw - med) / scale


def run(A: np.ndarray, pi: np.ndarray, ei: np.ndarray, sign: np.ndarray) -> np.ndarray:
    """Window statistics for the pairs; A float32 [PC, T, K], pi / ei int arrays, sign float64 [K]."""
    out = np.empty((len(pi), A.shape[2], NS), dtype=np.float32)
    window_stats(A, pi.astype(np.int64), ei.astype(np.int64), sign.astype(np.float64), out)
    return out
