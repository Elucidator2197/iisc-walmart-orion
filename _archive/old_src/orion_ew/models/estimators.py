"""Model families + hyperparameter grids shared by the tuning studies and the production pipeline.

Both tuning (run_tuning.py) and production (run_pipeline.py) build estimators from this one
registry, so the winning configuration is reproduced exactly in production.
"""

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.utils.metaestimators import available_if
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import (LogisticRegression, PassiveAggressiveClassifier, RidgeClassifier,
                                  SGDClassifier)
from sklearn.naive_bayes import ComplementNB, GaussianNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, TargetEncoder
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from orion_ew.common import config as C
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RS = _paths("models.estimators")["RS"]
CS = _cfg("model", "estimators")["CS"]

# name -> (estimator, needs scaling, grid, why it is a candidate)
PREDICTOR_FAMILIES = {
    "Baseline (most frequent)": (DummyClassifier(strategy="prior"), False, {}, "Sanity floor - no skill."),
    "Gaussian NB": (GaussianNB(), True, {"clf__var_smoothing": [1e-9, 1e-8, 1e-7, 1e-6]},
                    "Fast probabilistic baseline; assumes independent features."),
    "Logistic Regression": (LogisticRegression(max_iter=3000, solver="liblinear"), True,
                            {"clf__C": CS, "clf__penalty": ["l1", "l2"], "clf__class_weight": ["balanced", None]},
                            "Interpretable linear model with native probabilities."),
    "Linear SVM": (LinearSVC(dual="auto", max_iter=5000), True,
                   {"clf__C": CS, "clf__class_weight": ["balanced", None]},
                   "Max-margin linear classifier."),
    "SGD": (SGDClassifier(max_iter=3000, random_state=RS), True,
            {"clf__loss": ["log_loss", "hinge", "modified_huber"], "clf__alpha": [1e-5, 1e-4, 1e-3, 1e-2],
             "clf__penalty": ["l2", "l1", "elasticnet"], "clf__class_weight": ["balanced", None]},
            "Scalable linear model; several loss functions."),
    "K-Nearest Neighbors": (KNeighborsClassifier(), True,
                            {"clf__n_neighbors": [5, 15, 25, 45], "clf__weights": ["uniform", "distance"],
                             "clf__metric": ["euclidean", "manhattan"]},
                            "Devices that look alike share outcomes."),
    "Decision Tree": (DecisionTreeClassifier(random_state=RS), False,
                      {"clf__max_depth": [5, 10, 20, None], "clf__min_samples_leaf": [1, 5, 20],
                       "clf__criterion": ["gini", "entropy"], "clf__class_weight": ["balanced", None]},
                      "Single interpretable tree."),
    "Random Forest": (RandomForestClassifier(n_jobs=-1, random_state=RS), False,
                      {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
                       "clf__min_samples_leaf": [1, 5], "clf__max_features": ["sqrt", 0.3],
                       "clf__class_weight": ["balanced", "balanced_subsample"]},
                      "Bagged trees; robust on noisy tabular data."),
    "Extra Trees": (ExtraTreesClassifier(n_jobs=-1, random_state=RS), False,
                    {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
                     "clf__min_samples_leaf": [1, 5], "clf__class_weight": ["balanced", "balanced_subsample"]},
                    "More randomised forest; lower variance."),
    "Hist Gradient Boosting": (HistGradientBoostingClassifier(random_state=RS), False,
                               {"clf__learning_rate": [0.03, 0.1, 0.3], "clf__max_iter": [200, 400],
                                "clf__max_depth": [None, 6, 12], "clf__l2_regularization": [0.0, 1.0]},
                               "Boosted trees; usually the strongest tabular learner."),
}

# THESIS_GAPS T25: added only when installed; study 2 reports any that are missing.
MISSING_FAMILIES = _cfg("model", "estimators")["MISSING_FAMILIES"]
try:
    from lightgbm import LGBMClassifier
    PREDICTOR_FAMILIES["LightGBM"] = (
        LGBMClassifier(random_state=RS, n_jobs=-1, verbose=-1), False,
        {"clf__learning_rate": [0.03, 0.1], "clf__n_estimators": [200, 400], "clf__num_leaves": [15, 31, 63],
         "clf__min_child_samples": [20, 50], "clf__class_weight": ["balanced", None]},
        "Leaf-wise gradient boosting; the usual state of the art on tabular data.")
except ImportError:
    MISSING_FAMILIES["LightGBM"] = "lightgbm"
try:
    from xgboost import XGBClassifier
    PREDICTOR_FAMILIES["XGBoost"] = (
        XGBClassifier(random_state=RS, n_jobs=-1, tree_method="hist", eval_metric="logloss"), False,
        {"clf__learning_rate": [0.03, 0.1], "clf__n_estimators": [200, 400], "clf__max_depth": [3, 6, 9],
         "clf__min_child_weight": [1, 5], "clf__subsample": [0.8, 1.0]},
        "Regularised gradient boosting; the other standard strong tabular learner.")
except ImportError:
    MISSING_FAMILIES["XGBoost"] = "xgboost"
OPTIONAL_FAMILIES = _cfg("model", "estimators")["OPTIONAL_FAMILIES"]

TFIDF_GRID = _cfg("model", "estimators")["TFIDF_GRID"]

TEXT_FAMILIES = {
    "Logistic Regression": (LogisticRegression(max_iter=3000), {"clf__C": [0.3, 1, 3, 10, 30],
                                                                "clf__class_weight": [None, "balanced"]},
                            "Linear model with calibrated-ish probabilities."),
    "Linear SVM": (LinearSVC(dual="auto", max_iter=5000), {"clf__C": [0.1, 0.3, 1, 3]},
                   "Strong sparse-text margin classifier."),
    "SGD": (SGDClassifier(max_iter=3000, random_state=RS), {"clf__loss": ["log_loss", "modified_huber"],
                                                            "clf__alpha": [1e-5, 1e-4, 1e-3]},
            "Fast linear learner."),
    "Multinomial NB": (MultinomialNB(), {"clf__alpha": [0.01, 0.1, 0.3, 1.0]}, "Classic text baseline."),
    "Complement NB": (ComplementNB(), {"clf__alpha": [0.1, 0.3, 1.0]}, "NB variant for imbalanced text."),
    "Ridge": (RidgeClassifier(), {"clf__alpha": [0.3, 1.0, 3.0]}, "Least-squares linear classifier."),
    "Passive Aggressive": (PassiveAggressiveClassifier(max_iter=3000, random_state=RS),
                           {"clf__C": [0.01, 0.03, 0.1]}, "Online margin learner (previous leaderboard #1)."),
}

HYPERPARAM_DOCS = _cfg("model", "estimators")["HYPERPARAM_DOCS"]


def predictor_pipeline(name):
    est, scale, _, _ = PREDICTOR_FAMILIES[name]
    steps = [("impute", SimpleImputer(strategy="median"))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    return Pipeline(steps)


def text_pipeline(name):
    est, _, _ = TEXT_FAMILIES[name]
    return Pipeline([("tfidf", TfidfVectorizer(max_features=50000)), ("clf", clone(est))])


def _fix(params):
    return {k: tuple(v) if k.endswith("ngram_range") and isinstance(v, list) else v for k, v in params.items()}


def _with_proba(pipe):
    # Risk scores must be probabilities; margin-only models are Platt-calibrated.
    return pipe if hasattr(pipe, "predict_proba") else CalibratedClassifierCV(pipe, method="sigmoid", cv=3)


def build_predictor(cfg=None, profile=None):
    cfg = cfg or C.PREDICTOR
    pipe = predictor_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    if C.PROFILE if profile is None else profile:
        pipe = with_profile(pipe)
    pipe = _with_proba(pipe)
    if cfg.get("missing") == "donor":                  # v5.3: a reading missing for the whole window is not a signal
        pipe = MissingAsMissing(pipe, k=cfg.get("donor_draws", 5), drop=tuple(cfg.get("drop_readings", ())))
    return pipe


class MissingAsMissing(ClassifierMixin, BaseEstimator):
    """v5.3 (23 Oct): a telemetry reading with no value in the whole window (all 9 summaries NaN) counts as missing,
    never as risk. The first 135 columns must be C.FEATURE_COLS (15 readings x 9 summaries, in order). In fit, each
    such reading block is filled from a random training row that has the reading (hot deck, seeded), so its absence
    carries no label information (median imputation put every missing PC on one point mass the trees could isolate).
    predict_proba averages k fills, i.e. the expected risk given the readings the PC does have. Other NaNs (a summary
    undefined on one day of data) are left to the pipeline's median imputer."""

    def __init__(self, base, k=5, seed=C.RANDOM_STATE, drop=()):
        self.base, self.k, self.seed, self.drop = base, k, seed, tuple(drop)   # drop: readings always left out

    @staticmethod
    def blocks():
        n = len(C.STATS)
        return [list(range(i * n, (i + 1) * n)) for i in range(len(C.METRICS))]

    def _fill(self, x, rng):
        x = np.array(x, dtype=float, copy=True)
        if x.shape[1] < len(C.FEATURE_COLS):              # not a telemetry matrix (e.g. onset-only inputs): unchanged
            return x
        for m in getattr(self, "drop", ()):
            x[:, self.blocks()[list(C.METRICS).index(m)]] = 0.0    # left-out reading: constant, carries nothing
        for b, donors in zip(self.blocks(), self.donors_):
            miss = np.isnan(x[:, b]).all(axis=1)
            if miss.any() and len(donors):
                x[np.ix_(np.flatnonzero(miss), b)] = donors[rng.integers(0, len(donors), miss.sum())]
        return x

    def fit(self, x, y):
        x = np.asarray(x, dtype=float)
        self.donors_ = [x[~np.isnan(x[:, b]).all(axis=1)][:, b] for b in self.blocks()] \
            if x.shape[1] >= len(C.FEATURE_COLS) else []
        self.base.fit(self._fill(x, np.random.default_rng(self.seed)), y)
        self.classes_ = getattr(self.base, "classes_", np.array([0, 1]))
        return self

    @available_if(lambda self: hasattr(self.base, "predict_proba"))
    def predict_proba(self, x):
        rng = np.random.default_rng(self.seed + 1)
        x = np.asarray(x, dtype=float)
        if x.shape[1] < len(C.FEATURE_COLS) or not getattr(self, "drop", ()) and not any(np.isnan(x[:, b]).all(axis=1).any() for b in self.blocks()):
            return self.base.predict_proba(x)
        return np.mean([self.base.predict_proba(self._fill(x, rng)) for _ in range(self.k)], axis=0)

    @available_if(lambda self: hasattr(self.base, "decision_function"))
    def decision_function(self, x):                   # margin-only bases (linear SVM, SGD hinge) in the tuning grids
        rng = np.random.default_rng(self.seed + 1)
        x = np.asarray(x, dtype=float)
        return np.mean([self.base.decision_function(self._fill(x, rng)) for _ in range(self.k)], axis=0)

    def predict(self, x):
        return (self.predict_proba(x)[:, 1] >= 0.5).astype(int) if hasattr(self.base, "predict_proba") else \
            (self.decision_function(x) > 0).astype(int)

    def get_params(self, deep=True):
        return {"base": self.base, "k": self.k, "seed": self.seed, "drop": self.drop}

    def set_params(self, **p):
        for k, v in p.items():
            if k in ("base", "k", "seed", "drop"):
                setattr(self, k, v)
            else:
                self.base.set_params(**{k: v})
        return self


def with_profile(pipe):
    """Target-encode the device-profile codes (the last len(PROFILE_COLS) columns) before the model.

    TargetEncoder cross-fits during fit, so a training row never sees its own label in its encoding.
    """
    n = len(C.PROFILE_COLS)
    enc = ColumnTransformer([("te", TargetEncoder(target_type="binary", random_state=C.RANDOM_STATE), slice(-n, None))],
                            remainder="passthrough")
    return Pipeline([("profile", enc), ("model", pipe)])


def build_text(cfg=None):
    cfg = cfg or C.TEXT_MODEL_CFG
    pipe = text_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    return _with_proba(pipe)


def clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}
