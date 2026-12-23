"""Signal fusion: combine Signal A (ticket text) with telemetry risk into one triage score.

Every method exposes fit(text, telemetry, y) and score(text, telemetry). `complexity` counts
the learned parameters - the selection rule prefers the simplest method whose score is within
one standard error of the best (the 'one-standard-error rule').
"""

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from orion_ew.common.config import module_settings as _cfg

EPS = _cfg("ticketside", "fusion")["EPS"]
W_GRID = np.round(np.linspace(0, 1, 21), 2)


def _logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def _auc(y, s):
    return roc_auc_score(y, s) if len(np.unique(y)) == 2 else 0.5


class Fusion:
    name, family, complexity, source = "", "", 0, ""
    w = None

    def fit(self, a, b, y):
        return self

    def score(self, a, b):
        raise NotImplementedError

    def describe(self):
        if self.w is not None:
            return f"{self.w:.2f} × text + {1 - self.w:.2f} × telemetry"
        return self.name


class TextOnly(Fusion):
    name, family, source = "Text only (Signal A)", "Single signal", "Ablation"

    def score(self, a, b):
        return a


class TelemetryOnly(Fusion):
    name, family, source = "Telemetry only", "Single signal", "Ablation"

    def score(self, a, b):
        return b


class FixedWeight(Fusion):
    family = "Weighted average"

    def __init__(self, w, name, source=""):
        self.w, self.name, self.source = w, name, source

    def score(self, a, b):
        return self.w * a + (1 - self.w) * b


class AUCProportional(FixedWeight):
    """w_i ∝ max(0, AUC_i - 0.5) - architecture plan 'Method A' (the pre-tuning product rule)."""
    complexity = 1

    def __init__(self):
        super().__init__(0.5, "AUC-proportional weights", "Architecture plan · Method A (previous product)")

    def fit(self, a, b, y):
        sa, sb = max(_auc(y, a) - 0.5, 0.01), max(_auc(y, b) - 0.5, 0.01)
        self.w = sa / (sa + sb)
        return self


class LRCoefficientWeights(FixedWeight):
    """w_i = |β_i| / Σ|β| from LogReg(y ~ text + telemetry) - architecture plan 'Method B'."""
    complexity = 1

    def __init__(self):
        super().__init__(0.5, "LogReg-coefficient weights", "Architecture plan · Method B")

    def fit(self, a, b, y):
        beta = np.abs(LogisticRegression(max_iter=1000).fit(np.c_[a, b], y).coef_[0])
        self.w = float(beta[0] / beta.sum()) if beta.sum() else 0.5
        return self


class PlanAverage(FixedWeight):
    """Average of Method A and Method B weights - the architecture plan's stated final rule."""
    complexity = 1

    def __init__(self):
        super().__init__(0.5, "Plan average (A+B)/2", "Architecture plan · final rule")

    def fit(self, a, b, y):
        self.w = (AUCProportional().fit(a, b, y).w + LRCoefficientWeights().fit(a, b, y).w) / 2
        return self


class GridWeight(FixedWeight):
    """Search w over 0.00..1.00 (step 0.05) for the best ROC-AUC on the training fold."""
    complexity = 1

    def __init__(self):
        super().__init__(0.5, "Tuned weight (grid search)", "Weight grid 0-1, step 0.05")

    def fit(self, a, b, y):
        scores = [_auc(y, w * a + (1 - w) * b) for w in W_GRID]
        self.w = float(W_GRID[int(np.argmax(scores))])
        return self


class RankAverage(Fusion):
    """Borda-style: convert each signal to its percentile rank, then weighted-average (w tuned)."""
    name, family, complexity, source = "Rank average (Borda)", "Rank-based", 1, "Architecture plan · Borda rank"

    def fit(self, a, b, y):
        self.sa, self.sb = np.sort(a), np.sort(b)
        ra, rb = self._ranks(a, b)
        self.w = float(W_GRID[int(np.argmax([_auc(y, w * ra + (1 - w) * rb) for w in W_GRID]))])
        return self

    def _ranks(self, a, b):
        return (np.searchsorted(self.sa, a, side="right") / len(self.sa),
                np.searchsorted(self.sb, b, side="right") / len(self.sb))

    def score(self, a, b):
        ra, rb = self._ranks(a, b)
        return self.w * ra + (1 - self.w) * rb

    def describe(self):
        return f"{self.w:.2f} × rank(text) + {1 - self.w:.2f} × rank(telemetry)"


class PlattAverage(Fusion):
    """Calibrate each signal to a probability (Platt), then average - plan 'Calibrated Avg'."""
    name, family, complexity, source = "Calibrated average (Platt)", "Calibrated", 4, "Architecture plan · Calibrated avg"

    def fit(self, a, b, y):
        self.ca = LogisticRegression().fit(_logit(a)[:, None], y)
        self.cb = LogisticRegression().fit(_logit(b)[:, None], y)
        return self

    def score(self, a, b):
        return (self.ca.predict_proba(_logit(a)[:, None])[:, 1] + self.cb.predict_proba(_logit(b)[:, None])[:, 1]) / 2


class IsotonicAverage(Fusion):
    name, family, complexity, source = "Calibrated average (isotonic)", "Calibrated", 6, "Non-parametric calibration"

    def fit(self, a, b, y):
        self.ca = IsotonicRegression(out_of_bounds="clip").fit(a, y)
        self.cb = IsotonicRegression(out_of_bounds="clip").fit(b, y)
        return self

    def score(self, a, b):
        return (self.ca.predict(a) + self.cb.predict(b)) / 2


class LogisticStack(Fusion):
    name, family, complexity, source = "Stacking (logistic)", "Stacking", 3, "Architecture plan · Stacking"

    def fit(self, a, b, y):
        self.m = LogisticRegression(max_iter=1000).fit(np.c_[_logit(a), _logit(b)], y)
        return self

    def score(self, a, b):
        return self.m.predict_proba(np.c_[_logit(a), _logit(b)])[:, 1]

    def describe(self):
        c = self.m.coef_[0]
        return f"logistic({c[0]:.2f}·logit(text) + {c[1]:.2f}·logit(telemetry) + {self.m.intercept_[0]:.2f})"


class LogisticStackInteraction(LogisticStack):
    name, complexity, source = "Stacking (logistic + interaction)", 4, "Lets the two signals reinforce each other"

    def _x(self, a, b):
        la, lb = _logit(a), _logit(b)
        return np.c_[la, lb, la * lb]

    def fit(self, a, b, y):
        self.m = LogisticRegression(max_iter=1000).fit(self._x(a, b), y)
        return self

    def score(self, a, b):
        return self.m.predict_proba(self._x(a, b))[:, 1]

    def describe(self):
        return self.name


class GBMStack(Fusion):
    name, family, complexity, source = "Stacking (gradient boosting)", "Stacking", 10, "Non-linear meta-learner"

    def fit(self, a, b, y):
        self.m = HistGradientBoostingClassifier(max_depth=2, max_iter=100, learning_rate=0.1,
                                                random_state=42).fit(np.c_[a, b], y)
        return self

    def score(self, a, b):
        return self.m.predict_proba(np.c_[a, b])[:, 1]


class MaxRule(Fusion):
    name, family, source = "Max (OR logic)", "Rule", "Flag if either signal is high"

    def score(self, a, b):
        return np.maximum(a, b)


class GeometricMean(Fusion):
    name, family, source = "Geometric mean (AND logic)", "Rule", "High only when both agree"

    def score(self, a, b):
        return np.sqrt(np.clip(a, 0, 1) * np.clip(b, 0, 1))


class NoisyOr(Fusion):
    name, family, source = "Noisy-OR", "Rule", "Independent-evidence probability"

    def score(self, a, b):
        return 1 - (1 - a) * (1 - b)


def candidates():
    return [TextOnly(), TelemetryOnly(), FixedWeight(0.5, "Equal weights (0.5 / 0.5)", "Naive baseline"),
            AUCProportional(), LRCoefficientWeights(), PlanAverage(), GridWeight(), RankAverage(),
            PlattAverage(), IsotonicAverage(), LogisticStack(), LogisticStackInteraction(), GBMStack(),
            MaxRule(), GeometricMean(), NoisyOr()]


def by_name(name):
    return next(m for m in candidates() if m.name == name)
