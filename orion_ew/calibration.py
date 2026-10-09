"""Risk-score calibration and risk-tier cut-off methods (shared by the pipeline and study 8).

Calibration maps the predictor's raw score to a probability that matches observed rates, so a risk of
0.7 means "about 7 in 10 such devices file a device-health ticket" (relative to the training mix of
incident devices and fleet controls). Tier cut-offs pick where Critical / High / Elevated start so that
each tier's precision holds on new weeks.
"""

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold

from . import config as C

EPS = 1e-6
INNER_FOLDS = 5


def _logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


# ------------------------------------------------------------------ calibrators: fit(s, y) -> transform(s)
class Identity:
    name, why = "None (raw score)", "Reference: the forest's vote share as-is."

    def fit(self, s, y):
        return self

    def transform(self, s):
        return np.asarray(s, float)


class _LR:
    def _x(self, s):
        raise NotImplementedError

    def fit(self, s, y):
        self.m = LogisticRegression(C=1e6, max_iter=1000).fit(self._x(np.asarray(s, float)), y)
        return self

    def transform(self, s):
        return self.m.predict_proba(self._x(np.asarray(s, float)))[:, 1]


class Platt(_LR):
    name, why = "Platt (sigmoid on score)", "Classic 2-parameter sigmoid; smooth, needs little data."

    def _x(self, s):
        return s.reshape(-1, 1)


class LogitScaling(_LR):
    name, why = "Logit scaling", "Sigmoid on the score's log-odds (temperature + shift); suits scores squeezed to 0..1."

    def _x(self, s):
        return _logit(s).reshape(-1, 1)


class Beta(_LR):
    name, why = "Beta calibration", "3-parameter map (Kull et al. 2017); fixes asymmetric over/under-confidence."

    def _x(self, s):
        s = np.clip(s, EPS, 1 - EPS)
        return np.column_stack([np.log(s), -np.log(1 - s)])


class Isotonic:
    name, why = "Isotonic regression", "Any monotone shape; flexible but steppy and data-hungry."

    def fit(self, s, y):
        self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(s, y)
        return self

    def transform(self, s):
        return self.m.predict(np.asarray(s, float))


class HistBinning:
    name, why = "Histogram binning (10 equal-mass bins)", "Each score bin gets its observed rate; simplest non-parametric."

    def fit(self, s, y):
        self.edges = np.unique(np.quantile(s, np.linspace(0, 1, 11)))
        idx = self._bin(s)
        prior = float(np.mean(y))
        self.rate = np.array([(y[idx == b].sum() + prior) / ((idx == b).sum() + 1) for b in range(len(self.edges) - 1)])
        return self

    def _bin(self, s):
        return np.clip(np.searchsorted(self.edges, s, side="right") - 1, 0, len(self.edges) - 2)

    def transform(self, s):
        return self.rate[self._bin(np.asarray(s, float))]


POST_HOC = {"none": Identity, "platt": Platt, "logit": LogitScaling, "beta": Beta, "isotonic": Isotonic,
            "histogram": HistBinning}
ENSEMBLE = {"cv_sigmoid": ("CV ensemble + sigmoid (sklearn CalibratedClassifierCV)", Platt),
            "cv_isotonic": ("CV ensemble + isotonic (sklearn CalibratedClassifierCV)", Isotonic)}
NAMES = {**{k: v.name for k, v in POST_HOC.items()}, **{k: v[0] for k, v in ENSEMBLE.items()}}
WHY = {**{k: v.why for k, v in POST_HOC.items()},
       "cv_sigmoid": "Averages 5 models each calibrated on its own held-out fold; no single full model.",
       "cv_isotonic": "As above with isotonic maps."}
SIMPLICITY = ["none", "platt", "logit", "beta", "histogram", "isotonic", "cv_sigmoid", "cv_isotonic"]


def inner_oof(x, y, fit):
    """5-fold out-of-fold scores on the training rows + the fold models (for CV-ensemble calibration)."""
    oof, models = np.zeros(len(y)), []
    for tr, te in StratifiedKFold(INNER_FOLDS, shuffle=True, random_state=C.RANDOM_STATE).split(x, y):
        m = fit(x[tr], y[tr])
        oof[te] = m.predict_proba(x[te])[:, 1]
        models.append((m, te))
    return oof, models


class CalibratedModel:
    """predict_proba() of a base model (or fold ensemble) passed through the chosen calibration."""

    def __init__(self, method, base, oof, y, fold_models):
        self.method = method
        if method in ENSEMBLE:
            cls = ENSEMBLE[method][1]
            self.members = [(m, cls().fit(oof[te], y[te])) for m, te in fold_models]
        else:
            self.base, self.cal = base, POST_HOC[method]().fit(oof, y)

    def score(self, x):
        if self.method in ENSEMBLE:
            return np.mean([c.transform(m.predict_proba(x)[:, 1]) for m, c in self.members], axis=0)
        return self.cal.transform(self.base.predict_proba(x)[:, 1])

    def predict_proba(self, x):
        p = self.score(x)
        return np.column_stack([1 - p, p])

    def calibrated_oof(self, oof, fold_models):
        """Training-row scores on the calibrated scale (used to learn tier cut-offs)."""
        if self.method in ENSEMBLE:
            out = np.zeros(len(oof))
            for (_, te), (_, c) in zip(fold_models, self.members):
                out[te] = c.transform(oof[te])
            return out
        return self.cal.transform(oof)


# ------------------------------------------------------------------ calibration metrics
def ece(y, p, bins=10, strategy="uniform"):
    edges = (np.linspace(0, 1, bins + 1) if strategy == "uniform"
             else np.unique(np.quantile(p, np.linspace(0, 1, bins + 1))))
    idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
    return float(sum((idx == b).mean() * abs(p[idx == b].mean() - y[idx == b].mean())
                     for b in range(len(edges) - 1) if (idx == b).any()))


def cal_metrics(y, p):
    lr = LogisticRegression(C=1e6, max_iter=1000).fit(_logit(p).reshape(-1, 1), y)
    return {"brier": float(brier_score_loss(y, p)), "log_loss": float(log_loss(y, np.clip(p, EPS, 1 - EPS))),
            "ece": ece(y, p), "ece_mass": ece(y, p, strategy="quantile"),
            "slope": float(lr.coef_[0, 0]), "intercept": float(lr.intercept_[0]),
            "mean_pred": float(p.mean()), "observed": float(y.mean()), "auc": float(roc_auc_score(y, p))}


# ------------------------------------------------------------------ tier cut-off methods
def _wilson_low(k, n, z=1.2816):   # one-sided 90%
    p = k / n
    d = 1 + z * z / n
    return (p + z * z / (2 * n) - z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d


def _cumulative(y, s, target, lower=False, min_n=10):
    order = np.argsort(-s)
    ys, ss = y[order], s[order]
    n = np.arange(1, len(ys) + 1)
    k = np.cumsum(ys)
    prec = _wilson_low(k, n) if lower else k / n
    ok = np.flatnonzero((prec >= target) & (n >= min_n))
    return (float(ss[ok[-1]]), float((k / n)[ok[-1]])) if len(ok) else (None, None)


def _expected(p, target, min_n=10):
    """Label-free: lowest cut-off where the MEAN calibrated probability of flagged devices reaches the target."""
    ps = np.sort(p)[::-1]
    n = np.arange(1, len(ps) + 1)
    ok = np.flatnonzero((np.cumsum(ps) / n >= target) & (n >= min_n))
    return (float(ps[ok[-1]]), float((np.cumsum(ps) / n)[ok[-1]])) if len(ok) else (None, None)


CUTOFF_METHODS = {
    "cumulative": ("Cumulative precision on training OOF (previous)",
                   "Largest top-ranked set whose observed precision reaches the target."),
    "wilson": ("Wilson lower bound (90%)",
               "As above, but the precision's 90% lower confidence bound must reach the target - guards against "
               "small-sample luck at the top of the list."),
    "bootstrap": ("Bootstrap median (200 resamples)",
                  "Median of the cumulative-precision cut-off over 200 resamples - removes the jitter of one sample."),
    "probability": ("Calibrated probability >= target",
                    "Flag a device when ITS calibrated probability reaches the target - each flagged device "
                    "individually meets the bar."),
    "expected": ("Expected precision on the scored population (label-free)",
                 "Cut-off where the mean calibrated probability of the flagged devices reaches the target, "
                 "recomputed on every scoring run - adapts to the week's risk mix without labels."),
}


def cutoffs(method, y_learn, s_learn, s_apply=None):
    """{tier: {threshold, validated_precision, target_precision}}. s_apply is used only by 'expected'."""
    out = {}
    for name, target in C.TIER_PRECISION:
        if method == "cumulative":
            thr, val = _cumulative(y_learn, s_learn, target)
        elif method == "wilson":
            thr, val = _cumulative(y_learn, s_learn, target, lower=True)
        elif method == "bootstrap":
            rng = np.random.default_rng(C.RANDOM_STATE)
            ts = []
            for _ in range(200):
                i = rng.integers(0, len(y_learn), len(y_learn))
                t, _ = _cumulative(y_learn[i], s_learn[i], target)
                if t is not None:
                    ts.append(t)
            thr = float(np.median(ts)) if len(ts) >= 100 else None
            val = float(y_learn[s_learn >= thr].mean()) if thr is not None and (s_learn >= thr).any() else None
        elif method == "probability":
            thr = target
            val = float(y_learn[s_learn >= thr].mean()) if (s_learn >= thr).any() else None
        elif method == "expected":
            thr, val = _expected(s_learn if s_apply is None else s_apply, target)
        else:
            raise ValueError(method)
        out[name] = {"threshold": thr, "validated_precision": val, "target_precision": target}
    return out


def threshold_spread(y, s, n=200):
    """Bootstrap standard deviation of the cumulative-precision cut-off per tier (how jittery it is)."""
    rng = np.random.default_rng(C.RANDOM_STATE)
    out = {}
    for name, target in C.TIER_PRECISION:
        ts = []
        for _ in range(n):
            i = rng.integers(0, len(y), len(y))
            t, _ = _cumulative(y[i], s[i], target)
            if t is not None:
                ts.append(t)
        out[name] = {"sd": float(np.std(ts)) if ts else None, "found": len(ts) / n}
    return out
