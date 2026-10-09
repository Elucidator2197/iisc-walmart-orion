"""Model families + hyperparameter grids shared by the tuning studies and the production pipeline.

Both tuning (run_tuning.py) and production (run_pipeline.py) build estimators from this one
registry, so the winning configuration is reproduced exactly in production.
"""

from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import (LogisticRegression, PassiveAggressiveClassifier, RidgeClassifier,
                                  SGDClassifier)
from sklearn.naive_bayes import ComplementNB, GaussianNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from . import config as C

RS = C.RANDOM_STATE
CS = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]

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

TFIDF_GRID = {"tfidf__ngram_range": [(1, 1), (1, 2)], "tfidf__min_df": [1, 3], "tfidf__sublinear_tf": [True, False]}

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

HYPERPARAM_DOCS = {
    "clf__C": "Inverse regularisation: higher = fits training data harder.",
    "clf__penalty": "Regularisation type (l1 = sparse, l2 = small weights).",
    "clf__class_weight": "Up-weight the rarer class.",
    "clf__loss": "The error function minimised.",
    "clf__alpha": "Regularisation (linear) or smoothing (NB) strength.",
    "clf__n_neighbors": "KNN: neighbours that vote.",
    "clf__weights": "KNN: equal votes or closer-is-stronger.",
    "clf__metric": "KNN: distance measure.",
    "clf__max_depth": "Tree depth limit (deeper = more complex).",
    "clf__min_samples_leaf": "Minimum samples per leaf (larger = smoother).",
    "clf__criterion": "Split quality measure.",
    "clf__n_estimators": "Number of trees.",
    "clf__max_features": "Features considered per split.",
    "clf__learning_rate": "Boosting step size.",
    "clf__max_iter": "Boosting iterations.",
    "clf__l2_regularization": "Boosting leaf-value penalty.",
    "clf__var_smoothing": "NB variance smoothing.",
    "tfidf__ngram_range": "Word n-grams used (1 = single words, 2 = adds two-word phrases).",
    "tfidf__min_df": "Ignore terms seen in fewer tickets than this.",
    "tfidf__sublinear_tf": "Use log term frequency so repeated words don't dominate.",
}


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


def build_predictor(cfg=None):
    cfg = cfg or C.PREDICTOR
    pipe = predictor_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    return _with_proba(pipe)


def build_text(cfg=None):
    cfg = cfg or C.TEXT_MODEL_CFG
    pipe = text_pipeline(cfg["algorithm"]).set_params(**_fix(cfg["params"]))
    return _with_proba(pipe)


def clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}
