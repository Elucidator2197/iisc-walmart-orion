"""Risk-score calibration (PLAN 7.1) and risk-tier cut-off methods.

Methods (a map from a raw score to a probability that matches observed rates), fitted on earlier weeks only:
none; Platt (sigmoid on the score); logit (sigmoid on the score's log-odds); beta (3-parameter map of Kull et al.);
histogram (10 equal-mass bins); isotonic; cross-validated sigmoid and cross-validated isotonic (the average of calibrators
fitted on the training folds, each applied to the new scores). Measure: Brier score; the simpler method wins within 0.01.
Tier cut-offs: cumulative precision, Wilson lower bound, bootstrap median, calibrated probability, expected precision.
Ported from _archive/old_src/orion_ew/models/calibration.py. Settings (eps, folds, bins, targets): the calibration block of
configs/contests/calibration.yaml. Nothing here trains a risk model: the calibrators learn from saved predictions.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from ew.core import config

_CAL = config.load_contest_config("calibration")["calibration"]
EPS = float(_CAL["eps"])
INNER_FOLDS = int(_CAL["inner_folds"])
SEED = int(_CAL["seed"])
BINS = int(_CAL["bins"])
SIMPLICITY = ["none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"]


def _logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


class Identity:
    name = "None (raw score)"

    def fit(self, s, y, w=None):
        return self

    def transform(self, s):
        return np.asarray(s, float)


class _LR:
    def __init__(self, C: float = 1e6):
        self.C = float(C)                       # 1e6 = practically unpenalised (the first plan); a smaller C is a setting since EXTENDED_GRIDS

    def _x(self, s):
        raise NotImplementedError

    def fit(self, s, y, w=None):
        self.m = LogisticRegression(C=self.C, max_iter=1000).fit(self._x(np.asarray(s, float)), y, sample_weight=w)
        return self

    def transform(self, s):
        return self.m.predict_proba(self._x(np.asarray(s, float)))[:, 1]


class Platt(_LR):
    name = "Platt (sigmoid on score)"

    def _x(self, s):
        return s.reshape(-1, 1)


class LogitScaling(_LR):
    name = "Logit scaling"

    def _x(self, s):
        return _logit(s).reshape(-1, 1)


class Beta(_LR):
    name = "Beta calibration"

    def _x(self, s):
        s = np.clip(s, EPS, 1 - EPS)
        return np.column_stack([np.log(s), -np.log(1 - s)])


class Isotonic:
    name = "Isotonic regression"

    def fit(self, s, y, w=None):
        self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(s, y, sample_weight=w)
        return self

    def transform(self, s):
        return self.m.predict(np.asarray(s, float))


class HistBinning:
    name = "Histogram binning (equal-mass bins, 10 unless `bins` is a setting)"

    def __init__(self, bins: int = BINS):
        self.bins = int(bins)

    def fit(self, s, y, w=None):
        s, y = np.asarray(s, float), np.asarray(y, float)
        self.edges = np.unique(np.quantile(s, np.linspace(0, 1, self.bins + 1)))
        if len(self.edges) < 2:                      # all scores equal: one bin holding the base rate
            self.edges = np.array([-np.inf, np.inf])
        idx = self._bin(s)
        prior = float(np.mean(y))
        self.rate = np.array([(y[idx == b].sum() + prior) / ((idx == b).sum() + 1) for b in range(len(self.edges) - 1)])
        return self

    def _bin(self, s):
        return np.clip(np.searchsorted(self.edges, s, side="right") - 1, 0, len(self.edges) - 2)

    def transform(self, s):
        return self.rate[self._bin(np.asarray(s, float))]


class CVEnsemble:
    """Average of calibrators, each fitted on all but one inner fold of the calibration rows."""

    def __init__(self, base, folds: int = INNER_FOLDS):
        self.base, self.folds = base, int(folds)

    def fit(self, s, y, w=None):
        s, y = np.asarray(s, float), np.asarray(y).astype(int)
        k = int(min(self.folds, max(2, y.sum()), max(2, (y == 0).sum())))
        self.members = []
        for tr, _ in StratifiedKFold(k, shuffle=True, random_state=SEED).split(s.reshape(-1, 1), y):
            self.members.append(self.base().fit(s[tr], y[tr], None if w is None else np.asarray(w)[tr]))
        return self

    def transform(self, s):
        return np.mean([m.transform(s) for m in self.members], axis=0)


class Temperature:
    """Temperature scaling (Guo et al., 2017): p = sigmoid(logit(score) / T) with the single T > 0 that minimises the log loss of the calibration rows (EXTENDED_GRIDS)."""
    name = "Temperature scaling"

    def __init__(self, bounds=(0.05, 20.0)):
        self.bounds = (float(bounds[0]), float(bounds[1]))

    def fit(self, s, y, w=None):
        from scipy.optimize import minimize_scalar
        z, y = _logit(np.asarray(s, float)), np.asarray(y, float)
        wt = np.ones_like(y) if w is None else np.asarray(w, float)

        def nll(log_t):
            p = np.clip(1.0 / (1.0 + np.exp(-z / np.exp(log_t))), EPS, 1 - EPS)
            return float(-(wt * (y * np.log(p) + (1 - y) * np.log(1 - p))).sum())
        self.T = float(np.exp(minimize_scalar(nll, bounds=(np.log(self.bounds[0]), np.log(self.bounds[1])), method="bounded").x))
        return self

    def transform(self, s):
        return 1.0 / (1.0 + np.exp(-_logit(np.asarray(s, float)) / self.T))


METHODS = {"none": Identity, "platt": Platt, "logit": LogitScaling, "beta": Beta, "histogram": HistBinning,
           "isotonic": Isotonic, "cv_sigmoid": lambda **o: CVEnsemble(lambda: Platt(), o.get("inner_folds", INNER_FOLDS)),
           "cv_isotonic": lambda **o: CVEnsemble(Isotonic, o.get("inner_folds", INNER_FOLDS)), "temperature": Temperature}
OPTIONS = {"platt": ("C",), "logit": ("C",), "beta": ("C",), "histogram": ("bins",), "cv_sigmoid": ("inner_folds",), "cv_isotonic": ("inner_folds",), "temperature": ("bounds",)}


def make(method: str, **options):
    """A new, unfitted calibrator for one of the methods (the 8 of the first plan and temperature scaling); `options` are the setting's extra values (C, bins, inner_folds)."""
    if method not in METHODS:
        raise ValueError(f"unknown calibration method '{method}'")
    bad = [k for k in options if k not in OPTIONS.get(method, ())]
    if bad:
        raise ValueError(f"calibration method '{method}' has no option {bad}")
    return METHODS[method](**options)


def simpler_within(scores: Dict[str, float], margin: float) -> str:
    """The simplest method whose Brier score is within `margin` of the best (lower is better)."""
    best = min(scores.values())
    return next(m for m in SIMPLICITY if m in scores and scores[m] <= best + margin + 1e-12)


# ------------------------------------------------------------------ calibration metrics
def ece(y, p, bins: int = BINS, strategy: str = "uniform") -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    edges = np.linspace(0, 1, bins + 1) if strategy == "uniform" else np.unique(np.quantile(p, np.linspace(0, 1, bins + 1)))
    idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
    return float(sum((idx == b).mean() * abs(p[idx == b].mean() - y[idx == b].mean()) for b in range(len(edges) - 1) if (idx == b).any()))


def cal_metrics(y, p) -> Dict[str, float]:
    y, p = np.asarray(y).astype(int), np.asarray(p, float)
    out = {"brier": float(brier_score_loss(y, np.clip(p, 0, 1))), "log_loss": float(log_loss(y, np.clip(p, EPS, 1 - EPS), labels=[0, 1])),
           "ece": ece(y, p), "ece_mass": ece(y, p, strategy="quantile"), "mean_pred": float(p.mean()), "observed": float(y.mean())}
    if 0 < y.sum() < len(y):
        lr = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(p).reshape(-1, 1), y)
        out.update({"slope": float(lr.coef_[0, 0]), "intercept": float(lr.intercept_[0]), "auc": float(roc_auc_score(y, p))})
    return out


# ------------------------------------------------------------------ tier cut-offs
def _desc(s):
    return np.lexsort((np.random.default_rng(SEED).random(len(s)), -np.asarray(s)))


def wilson_low(k, n, z: float = float(_CAL["wilson_z"])):
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) - z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def _cumulative(y, s, target, lower=False, min_n=int(_CAL["min_flagged"])):
    y, s = np.asarray(y), np.asarray(s)
    order = _desc(s)
    ys, ss = y[order], s[order]
    n = np.arange(1, len(ys) + 1)
    k = np.cumsum(ys)
    prec = wilson_low(k, n) if lower else k / n
    ok = np.flatnonzero((prec >= target) & (n >= min_n))
    return (float(ss[ok[-1]]), float((k / n)[ok[-1]])) if len(ok) else (None, None)


def _expected(p, target, min_n=int(_CAL["min_flagged"])):
    ps = np.sort(np.asarray(p))[::-1]
    n = np.arange(1, len(ps) + 1)
    ok = np.flatnonzero((np.cumsum(ps) / n >= target) & (n >= min_n))
    return (float(ps[ok[-1]]), float((np.cumsum(ps) / n)[ok[-1]])) if len(ok) else (None, None)


def cutoffs(method: str, y_learn, s_learn, s_apply=None) -> Dict[str, Dict[str, Optional[float]]]:
    """{tier: {threshold, validated_precision, target_precision}} for one cut-off method (s_apply: 'expected' only)."""
    y_learn, s_learn = np.asarray(y_learn), np.asarray(s_learn)
    out = {}
    for name, target in _CAL["tier_precision"].items():
        if method == "cumulative":
            thr, val = _cumulative(y_learn, s_learn, target)
        elif method == "wilson":
            thr, val = _cumulative(y_learn, s_learn, target, lower=True)
        elif method == "bootstrap":
            rng = np.random.default_rng(SEED)
            ts = []
            for _ in range(int(_CAL["bootstrap_resamples"])):
                i = rng.integers(0, len(y_learn), len(y_learn))
                t, _ = _cumulative(y_learn[i], s_learn[i], target)
                if t is not None:
                    ts.append(t)
            thr = float(np.median(ts)) if len(ts) >= int(_CAL["bootstrap_resamples"]) / 2 else None
            val = float(y_learn[s_learn >= thr].mean()) if thr is not None and (s_learn >= thr).any() else None
        elif method == "probability":
            thr, val = target, (float(y_learn[s_learn >= target].mean()) if (s_learn >= target).any() else None)
        elif method == "expected":
            thr, val = _expected(s_learn if s_apply is None else s_apply, target)
        else:
            raise ValueError(method)
        out[name] = {"threshold": thr, "validated_precision": val, "target_precision": target}
    return out
