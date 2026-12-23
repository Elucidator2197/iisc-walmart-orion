"""Significance (PLAN 7.5): bootstrap intervals and DeLong tests.

  * bootstrap_auc: 95% interval of a ROC-AUC from `resamples` (500) stratified bootstrap resamples of one fold (bootstrap_auc_samples gives the draws, `interval` the
    percentile interval of any set of draws: the report averages the draws of the folds to get the interval of a mean over folds).
  * paired_gain_ci: 95% interval of the mean (over folds) ROC-AUC gain of score set A over B on the same rows,
    500 resamples per fold, positives and negatives resampled separately (as the old paired_ci).
  * delong_test: two-sided DeLong test that two correlated ROC-AUCs are equal (fast DeLong, Sun and Xu 2014).
Ported from _archive/old_src/orion_ew/evaluation/evaluation.py (_fast_delong, delong_test) and
selection/significance.py, _archive/scripts/p11g_frame.py (paired_ci). Settings: configs/evaluation.yaml.
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence

import numpy as np
from scipy import stats
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

from ew.core import config

_CFG = config.load_section("evaluation")["significance"]
RESAMPLES = int(_CFG["bootstrap_resamples"])
SEED = int(_CFG["seed"])
ALPHA = float(_CFG["alpha"])


def _auc_fast(y: np.ndarray, s: np.ndarray) -> float:
    r = rankdata(s)
    n1 = int(y.sum())
    n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def bootstrap_auc_samples(y, s, resamples: int = RESAMPLES, seed: int = SEED) -> np.ndarray:
    """The ROC-AUC of each of `resamples` stratified bootstrap resamples of one fold (positives and negatives resampled separately). The report averages the draws of
    several folds resample by resample to get the interval of a mean over folds (AG8)."""
    y, s = np.asarray(y).astype(int), np.asarray(s, dtype=float)
    rng = np.random.default_rng(seed)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    vals = np.empty(resamples)
    for i in range(resamples):
        idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
        vals[i] = _auc_fast(y[idx], s[idx])
    return vals


def interval(vals, alpha: float = ALPHA) -> Dict[str, float]:
    """The percentile interval (1 - alpha) of a set of bootstrap draws."""
    lo, hi = np.percentile(vals, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"ci_low": float(lo), "ci_high": float(hi)}


def bootstrap_auc(y, s, resamples: int = RESAMPLES, seed: int = SEED, alpha: float = ALPHA) -> Dict[str, float]:
    """AUC with a percentile interval from stratified bootstrap resamples."""
    y, s = np.asarray(y).astype(int), np.asarray(s, dtype=float)
    vals = bootstrap_auc_samples(y, s, resamples, seed)
    return {"auc": float(roc_auc_score(y, s)), **interval(vals, alpha), "resamples": resamples}


def paired_gain_ci(folds: Sequence[Dict[str, np.ndarray]], resamples: int = RESAMPLES, seed: int = SEED,
                   alpha: float = ALPHA) -> Dict[str, object]:
    """folds: [{'y', 'a', 'b'}] (same rows). Mean over folds of AUC(a) - AUC(b), with its bootstrap interval."""
    rng = np.random.default_rng(seed)
    gains = np.zeros(resamples)
    point = []
    for f in folds:
        y, a, b = np.asarray(f["y"]).astype(int), np.asarray(f["a"], float), np.asarray(f["b"], float)
        point.append(roc_auc_score(y, a) - roc_auc_score(y, b))
        pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
        for i in range(resamples):
            idx = np.r_[rng.choice(pos, len(pos)), rng.choice(neg, len(neg))]
            gains[i] += (_auc_fast(y[idx], a[idx]) - _auc_fast(y[idx], b[idx])) / len(folds)
    lo, hi = np.percentile(gains, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"mean_gain": float(np.mean(point)), "fold_gains": [float(g) for g in point],
            "better_folds": int(sum(g > 0 for g in point)), "ci_low": float(lo), "ci_high": float(hi), "resamples": resamples}


def fast_delong(scores_2d: np.ndarray, y: np.ndarray):
    """scores_2d: (n_models, n_samples). Returns the AUCs and their covariance matrix."""
    y = np.asarray(y).astype(int)
    order = np.argsort(-y, kind="mergesort")
    preds = np.asarray(scores_2d, dtype=float)[:, order]
    m = int(y.sum())
    n = len(y) - m
    if m == 0 or n == 0:
        raise ValueError("need both classes for AUC")
    k = preds.shape[0]
    tx, ty, tz = np.empty((k, m)), np.empty((k, n)), np.empty((k, m + n))
    for r in range(k):
        tx[r] = rankdata(preds[r, :m])
        ty[r] = rankdata(preds[r, m:])
        tz[r] = rankdata(preds[r])
    aucs = tz[:, :m].sum(axis=1) / m / n - (m + 1.0) / 2.0 / n
    v01 = (tz[:, :m] - tx) / n
    v10 = 1.0 - (tz[:, m:] - ty) / m
    sx = np.atleast_2d(np.cov(v01))
    sy = np.atleast_2d(np.cov(v10))
    return aucs, sx / m + sy / n


def delong_test(y, s1, s2) -> Dict[str, float]:
    """Two-sided DeLong test that two correlated ROC-AUCs (same rows) are equal."""
    y = np.asarray(y).astype(int)
    aucs, cov = fast_delong(np.vstack([np.asarray(s1, float), np.asarray(s2, float)]), y)
    var = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
    diff = aucs[0] - aucs[1]
    if var > 1e-15:
        z = diff / math.sqrt(var)
        p = 2 * stats.norm.sf(abs(z))
    else:
        z, p = 0.0, (1.0 if abs(diff) < 1e-12 else 0.0)
    return {"auc_1": float(aucs[0]), "auc_2": float(aucs[1]), "diff": float(diff), "z": float(z), "p_value": float(p)}


def mcnemar_exact(correct_a, correct_b) -> Dict[str, float]:
    """Exact McNemar test of two methods scored on the same items: b = only A right, c = only B right; two-sided binomial p-value on the discordant pairs.
    Returns {b, c, n, p, accuracy_a, accuracy_b}. p is 1.0 when there is no discordant pair."""
    from scipy.stats import binomtest
    a, b_ = np.asarray(correct_a, dtype=bool), np.asarray(correct_b, dtype=bool)
    only_a, only_b = int((a & ~b_).sum()), int((~a & b_).sum())
    n = only_a + only_b
    p = float(binomtest(only_a, n, 0.5).pvalue) if n else 1.0
    return {"only_a": only_a, "only_b": only_b, "discordant": n, "p": p, "n": int(len(a)),
            "accuracy_a": float(a.mean()) if len(a) else float("nan"), "accuracy_b": float(b_.mean()) if len(b_) else float("nan")}
