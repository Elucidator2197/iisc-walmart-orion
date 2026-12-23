"""Shared parts of the fusion methods (PLAN 5.4): the score table of a fold, percentiles, and the combiner interface.

FusionData holds, for the rows of one fold and role (train = out-of-fold scores of the training weeks, valid = scores of detectors fitted on
the training weeks): the label, the metric-detector scores and the event-ID count detector scores (NaN where a score is missing). Scores are turned into percentiles of the TRAINING out-of-fold distribution (Ecdf), so
nothing of the validation rows shapes the scale.
Methods without weights (average, maximum, geometric mean, noisy-OR, rank average) skip a missing score; the learning methods (weighted
rank average, calibrated average, logistic regression, gradient boosting, stacking) use 0.5 (the median percentile) in its place. There
is no no-log flag and no population split by log availability (AG6 decision 2). Weights are learned only from out-of-fold training scores.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np
import pandas as pd


@dataclass
class FusionData:
    keys: pd.DataFrame            # pc_key, ref_day
    y: np.ndarray                 # R1 label
    metric: np.ndarray            # [n, m]
    log: np.ndarray               # [n, l]; NaN = missing score
    names_metric: List[str]
    names_log: List[str]

    @property
    def n(self) -> int:
        return len(self.y)

    def subset(self, mask) -> "FusionData":
        mask = np.asarray(mask, dtype=bool)
        return FusionData(self.keys[mask].reset_index(drop=True), self.y[mask], self.metric[mask], self.log[mask], self.names_metric, self.names_log)


class Ecdf:
    """Percentile of a score in the training out-of-fold distribution of its column (NaN stays NaN)."""

    def fit(self, x: np.ndarray) -> "Ecdf":
        self.sorted_ = [np.sort(x[~np.isnan(x[:, j]), j]) for j in range(x.shape[1])]
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        out = np.full(x.shape, np.nan)
        for j, s in enumerate(self.sorted_):
            ok = ~np.isnan(x[:, j])
            if len(s) and ok.any():
                out[ok, j] = np.searchsorted(s, x[ok, j], side="right") / len(s)
        return out


def percentiles(ecdf_m: Ecdf, ecdf_l: Ecdf, d: FusionData) -> np.ndarray:
    """[n, m + l] percentiles; a missing score stays NaN (the weight-free methods skip it, the learning methods use 0.5)."""
    pm = ecdf_m.transform(d.metric)
    pl = ecdf_l.transform(d.log) if d.log.shape[1] else d.log
    return np.column_stack([pm, pl])


def within_set_ranks(x: np.ndarray) -> np.ndarray:
    """Percentile rank of each value inside the given rows, column by column (NaN stays NaN)."""
    out = np.full(x.shape, np.nan)
    for j in range(x.shape[1]):
        ok = ~np.isnan(x[:, j])
        if ok.any():
            out[ok, j] = pd.Series(x[ok, j]).rank(method="average").to_numpy() / ok.sum()
    return out


def design(p: np.ndarray, n_metric: int, interaction: bool = False) -> np.ndarray:
    """Feature matrix of the learning methods: percentiles with 0.5 (the median percentile) for a missing score, optionally the
    product of the mean log percentile and the mean metric percentile. No availability flag (AG6 decision 2)."""
    x = np.where(np.isnan(p), 0.5, p)
    cols = [x]
    if interaction and p.shape[1] > n_metric:
        cols.append((x[:, :n_metric].mean(axis=1) * x[:, n_metric:].mean(axis=1))[:, None])
    return np.column_stack(cols)


class Combiner:
    """Interface: fit(train FusionData, seed) -> self; score(FusionData) -> one float per row, higher = riskier."""

    name = "combiner"

    def __init__(self, params):
        self.params = dict(params)

    def fit(self, tr: FusionData, seed: int) -> "Combiner":
        self.ecdf_m = Ecdf().fit(tr.metric)
        self.ecdf_l = Ecdf().fit(tr.log) if tr.log.shape[1] else Ecdf()
        return self

    def p(self, d: FusionData) -> np.ndarray:
        return percentiles(self.ecdf_m, self.ecdf_l, d)

    def score(self, d: FusionData) -> np.ndarray:
        raise NotImplementedError

    def resolved_params(self):
        return dict(self.params)
