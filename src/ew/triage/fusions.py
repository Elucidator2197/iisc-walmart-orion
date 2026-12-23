"""The 16 ways of fusing Signal A (the ticket text score) with the telemetry risk into one triage score (PLAN 8.6, Tier 2).

Ported one to one from `candidates()` of _archive/old_src/orion_ew/ticketside/fusion.py (lines 232-236), the library of Study 5 (_archive/old_src/orion_ew/selection/
fusion_study.py). Both inputs are probabilities in [0, 1] that come from models which never saw the ticket (out of fold), so the fusion is fitted on the same kind of score it will
meet later. Every method is fitted on the TRAINING rows only (`fit(a, b, y)`) and applied unchanged to the validation rows (`score(a, b)`); the label is read only by the learning
methods, and only from the training rows. The scores are clipped to [0, 1] after scoring, as in the old study.

The 16 methods are grouped in six families (one contest candidate each, one setting per method; `METHODS` is the exact list):
  single_signal       text_only, telemetry_only
  weighted_average    equal_weights, auc_proportional, logreg_coefficient, plan_average, grid_search
  rank_average        borda
  calibrated_average  platt, isotonic
  stacking            logistic, logistic_interaction, gradient_boosting
  rule                maximum, geometric_mean, noisy_or
Differences from the old code: (1) the gradient-boosting stack takes its seed from the job (the old code fixed 42); (2) `resolved_params()` reports what a fit settled (a weight, the
coefficients) so the stored row shows it; (3) a training set with one class cannot fit a learning method: it raises ValueError (the contest skips the job). Not reused from ew.fusion
(the detector-score fusion): its combiners work on percentiles of several detector columns with a missing-score rule, which would change the definition of these methods (the maximum
of two probabilities is not the maximum of two percentiles). Settings: configs/contests/ticket_triage.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

EPS = 1e-4                                                  # old ticketside.yaml fusion.EPS: the clip before a logit
W_GRID = np.round(np.linspace(0, 1, 21), 2)                 # 0.00 .. 1.00 step 0.05 (the grid-search and Borda weight)

# (family, setting parameter name, method key, old display name, old complexity), in the order of candidates() of the old file: the 16 methods
METHODS: List[Tuple[str, str, str, str, int]] = [
    ("single_signal", "method", "text_only", "Text only (Signal A)", 0),
    ("single_signal", "method", "telemetry_only", "Telemetry only", 0),
    ("weighted_average", "weights", "equal_weights", "Equal weights (0.5 / 0.5)", 0),
    ("weighted_average", "weights", "auc_proportional", "AUC-proportional weights", 1),
    ("weighted_average", "weights", "logreg_coefficient", "LogReg-coefficient weights", 1),
    ("weighted_average", "weights", "plan_average", "Plan average (A+B)/2", 1),
    ("weighted_average", "weights", "grid_search", "Tuned weight (grid search)", 1),
    ("rank_average", "ranks", "borda", "Rank average (Borda)", 1),
    ("calibrated_average", "calibrator", "platt", "Calibrated average (Platt)", 4),
    ("calibrated_average", "calibrator", "isotonic", "Calibrated average (isotonic)", 6),
    ("stacking", "meta", "logistic", "Stacking (logistic)", 3),
    ("stacking", "meta", "logistic_interaction", "Stacking (logistic + interaction)", 4),
    ("stacking", "meta", "gradient_boosting", "Stacking (gradient boosting)", 10),
    ("rule", "rule", "maximum", "Max (OR logic)", 0),
    ("rule", "rule", "geometric_mean", "Geometric mean (AND logic)", 0),
    ("rule", "rule", "noisy_or", "Noisy-OR", 0),
]
FAMILIES: Dict[str, str] = {}                               # family -> the name of its setting parameter
for _fam, _param, *_ in METHODS:
    FAMILIES[_fam] = _param


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def auc(y: np.ndarray, s: np.ndarray) -> float:
    return float(roc_auc_score(y, s)) if len(np.unique(y)) == 2 else 0.5


def _two_classes(y: np.ndarray, who: str) -> None:
    if len(np.unique(y)) < 2:
        raise ValueError(f"{who} needs training rows of both classes")


class Fusion:
    """fit(a, b, y) on training rows, score(a, b) on any rows; a = text score, b = telemetry risk."""
    key = ""
    w: float = float("nan")

    def __init__(self, seed: int = 0):
        self.seed = seed

    def fit(self, a: np.ndarray, b: np.ndarray, y: np.ndarray) -> "Fusion":
        return self

    def score(self, a: np.ndarray, b: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def resolved_params(self) -> Dict[str, Any]:
        return {"method": self.key, **({"w_text": float(self.w)} if self.w == self.w else {})}


class TextOnly(Fusion):
    key = "text_only"

    def score(self, a, b):
        return a


class TelemetryOnly(Fusion):
    key = "telemetry_only"

    def score(self, a, b):
        return b


class FixedWeight(Fusion):
    """w x text + (1 - w) x telemetry."""
    key = "equal_weights"

    def __init__(self, seed: int = 0, w: float = 0.5):
        super().__init__(seed)
        self.w = w

    def score(self, a, b):
        return self.w * a + (1 - self.w) * b


class AUCProportional(FixedWeight):
    """w_i proportional to max(0, AUC_i - 0.5) of each signal on the training rows (the architecture plan's Method A)."""
    key = "auc_proportional"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        sa, sb = max(auc(y, a) - 0.5, 0.01), max(auc(y, b) - 0.5, 0.01)
        self.w = sa / (sa + sb)
        return self


class LRCoefficientWeights(FixedWeight):
    """w_i = |beta_i| / sum |beta| from logistic regression of y on (text, telemetry) (Method B)."""
    key = "logreg_coefficient"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        beta = np.abs(LogisticRegression(max_iter=1000).fit(np.c_[a, b], y).coef_[0])
        self.w = float(beta[0] / beta.sum()) if beta.sum() else 0.5
        return self


class PlanAverage(FixedWeight):
    """The mean of the weights of Method A and Method B (the architecture plan's stated final rule)."""
    key = "plan_average"

    def fit(self, a, b, y):
        self.w = (AUCProportional(self.seed).fit(a, b, y).w + LRCoefficientWeights(self.seed).fit(a, b, y).w) / 2
        return self


class GridWeight(FixedWeight):
    """The weight on 0.00 .. 1.00 (step 0.05) with the best ROC-AUC on the training rows."""
    key = "grid_search"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.w = float(W_GRID[int(np.argmax([auc(y, w * a + (1 - w) * b) for w in W_GRID]))])
        return self


class RankAverage(Fusion):
    """Borda: each signal becomes its percentile in the TRAINING distribution, then the weighted mean (weight on the grid, best training ROC-AUC)."""
    key = "borda"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.sa, self.sb = np.sort(a), np.sort(b)
        ra, rb = self._ranks(a, b)
        self.w = float(W_GRID[int(np.argmax([auc(y, w * ra + (1 - w) * rb) for w in W_GRID]))])
        return self

    def _ranks(self, a, b):
        return np.searchsorted(self.sa, a, side="right") / len(self.sa), np.searchsorted(self.sb, b, side="right") / len(self.sb)

    def score(self, a, b):
        ra, rb = self._ranks(a, b)
        return self.w * ra + (1 - self.w) * rb


class PlattAverage(Fusion):
    """Each signal calibrated to a probability by logistic regression on its logit (Platt), then the mean."""
    key = "platt"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.ca = LogisticRegression().fit(logit(a)[:, None], y)
        self.cb = LogisticRegression().fit(logit(b)[:, None], y)
        return self

    def score(self, a, b):
        return (self.ca.predict_proba(logit(a)[:, None])[:, 1] + self.cb.predict_proba(logit(b)[:, None])[:, 1]) / 2


class IsotonicAverage(Fusion):
    """Each signal calibrated by isotonic regression, then the mean."""
    key = "isotonic"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.ca = IsotonicRegression(out_of_bounds="clip").fit(a, y)
        self.cb = IsotonicRegression(out_of_bounds="clip").fit(b, y)
        return self

    def score(self, a, b):
        return (self.ca.predict(a) + self.cb.predict(b)) / 2


class LogisticStack(Fusion):
    """Logistic regression on (logit text, logit telemetry)."""
    key = "logistic"

    def _x(self, a, b):
        return np.c_[logit(a), logit(b)]

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.m = LogisticRegression(max_iter=1000).fit(self._x(a, b), y)
        return self

    def score(self, a, b):
        return self.m.predict_proba(self._x(a, b))[:, 1]

    def resolved_params(self):
        return {"method": self.key, "coef": [float(c) for c in self.m.coef_[0]], "intercept": float(self.m.intercept_[0])}


class LogisticStackInteraction(LogisticStack):
    """The same with the product of the two logits as a third input (the signals can reinforce each other)."""
    key = "logistic_interaction"

    def _x(self, a, b):
        la, lb = logit(a), logit(b)
        return np.c_[la, lb, la * lb]


class GBMStack(Fusion):
    """Histogram gradient boosting (depth 2, 100 iterations, rate 0.1) on the two raw scores."""
    key = "gradient_boosting"

    def fit(self, a, b, y):
        _two_classes(y, self.key)
        self.m = HistGradientBoostingClassifier(max_depth=2, max_iter=100, learning_rate=0.1, random_state=self.seed).fit(np.c_[a, b], y)
        return self

    def score(self, a, b):
        return self.m.predict_proba(np.c_[a, b])[:, 1]


class MaxRule(Fusion):
    key = "maximum"

    def score(self, a, b):
        return np.maximum(a, b)


class GeometricMean(Fusion):
    key = "geometric_mean"

    def score(self, a, b):
        return np.sqrt(np.clip(a, 0, 1) * np.clip(b, 0, 1))


class NoisyOr(Fusion):
    key = "noisy_or"

    def score(self, a, b):
        return 1 - (1 - a) * (1 - b)


CLASSES = {c.key: c for c in (TextOnly, TelemetryOnly, FixedWeight, AUCProportional, LRCoefficientWeights, PlanAverage, GridWeight, RankAverage, PlattAverage, IsotonicAverage,
                              LogisticStack, LogisticStackInteraction, GBMStack, MaxRule, GeometricMean, NoisyOr)}


def method_of(family: str, params: Dict[str, Any]) -> str:
    """The method key of a setting of a family."""
    return str(params[FAMILIES[family]])


def build(family: str, params: Dict[str, Any], seed: int = 0) -> Fusion:
    key = method_of(family, params)
    known = [m[2] for m in METHODS if m[0] == family]
    if key not in known:
        raise ValueError(f"'{key}' is not a method of {family}; one of {known}")
    return CLASSES[key](seed)
