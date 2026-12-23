"""Classifiers of compare_v1 (31 Oct 2026): logistic regression with saga (L2 or elastic net), XGBoost and LightGBM with early stopping, and a multilayer perceptron. One binary model per issue, as the
other classifier plug-ins. Missing inputs: logistic regression and the perceptron use the training median plus a 0/1 flag for every input that has a missing value in the fit (and standardised inputs);
XGBoost uses the median imputer of the project (and keeps NaN for `native_missing_columns`); LightGBM handles missing values itself. Early stopping (50 rounds, AUC) is measured on a stratified 10% part of the rows
of the fit that is left out of the fit; the trees of the final model are those up to the best round."""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ew.algos import register
from ew.algos.base import Classifier
from ew.algos.classifier import _sk
from ew.algos.classifier.xgboost import XGBoostClassifier


def _flag_imputer() -> SimpleImputer:
    return SimpleImputer(strategy="median", keep_empty_features=True, add_indicator=True)


@register("classifier", "logistic_saga")
class LogisticSaga(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "LogisticSaga":
        pen = str(self.params["penalty"])
        kw: Dict[str, Any] = {"penalty": "l2"} if pen == "l2" else {"penalty": "elasticnet", "l1_ratio": float(pen.replace("enet", ""))}
        cw = None if self.params["class_weight"] in (None, "none") else self.params["class_weight"]
        self.model = Pipeline([("impute", _flag_imputer()), ("scale", StandardScaler()),
                               ("clf", LogisticRegression(solver="saga", C=float(self.params["C"]), class_weight=cw, max_iter=int(self.params["max_iter"]), tol=float(self.params["tol"]), random_state=self.seed, **kw))])
        sw = {} if weights is None else {"clf__sample_weight": np.asarray(weights, float)}
        self.model.fit(np.asarray(X, float), np.asarray(y, int), **sw)
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(X, float))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        c = self.model.named_steps["clf"]
        return {**_sk.plain(c), "iterations_used": int(np.max(c.n_iter_)), "imputer": "median + missing flag", "scaler": "standard", "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("sklearn", "numpy")


@register("classifier", "xgboost_es")
class XGBoostES(XGBoostClassifier):
    def _make(self, y: np.ndarray):
        from xgboost import XGBClassifier
        p = {k: v for k, v in self.params.items() if k not in {"imputer", "balance", "native_missing_prefixes", "native_missing_columns", "val_fraction"}}
        p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum()))
        return XGBClassifier(random_state=self.seed, **p)

    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "XGBoostES":
        X, y = np.asarray(X, float), np.asarray(y, int)
        self.imp = _sk.imputer().fit(X)
        Xp = self.prepare(X)
        tr, va = train_test_split(np.arange(len(y)), test_size=float(self.params.get("val_fraction", 0.1)), stratify=y, random_state=self.seed)
        self.clf = self._make(y[tr])
        self.model = self.clf
        self.clf.fit(Xp[tr], y[tr], eval_set=[(Xp[va], y[va])], verbose=False)
        return self

    def resolved_params(self) -> Dict[str, Any]:
        return {**super().resolved_params(), "best_iteration": int(getattr(self.clf, "best_iteration", -1)), "early_stopping": "50 rounds on AUC of a stratified 10% of the fit rows"}


@register("classifier", "lightgbm")
class LightGBMClassifier(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "LightGBMClassifier":
        import lightgbm as lgb
        X, y = np.asarray(X, np.float32), np.asarray(y, int)
        tr, va = train_test_split(np.arange(len(y)), test_size=float(self.params.get("val_fraction", 0.1)), stratify=y, random_state=self.seed)
        p = {k: v for k, v in self.params.items() if k not in {"val_fraction", "early_stopping_rounds", "balance"}}
        p["scale_pos_weight"] = float((y[tr] == 0).sum() / max(1, (y[tr] == 1).sum()))
        self.clf = lgb.LGBMClassifier(random_state=self.seed, verbose=-1, **p)
        self.model = self.clf
        self.clf.fit(X[tr], y[tr], eval_set=[(X[va], y[va])], eval_metric="auc", callbacks=[lgb.early_stopping(int(self.params.get("early_stopping_rounds", 50)), verbose=False)])
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.clf.predict_proba(np.asarray(X, np.float32))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        return {**_sk.plain(self.clf), "best_iteration": int(self.clf.best_iteration_ or 0), "early_stopping": "50 rounds on AUC of a stratified 10% of the fit rows", "missing": "native", "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("lightgbm", "numpy")


@register("classifier", "mlp")
class MLP(Classifier):
    def fit(self, X: np.ndarray, y: np.ndarray, weights: Optional[np.ndarray] = None) -> "MLP":
        h = self.params["hidden"]
        h = tuple(h) if isinstance(h, (list, tuple)) else (int(h),)
        self.model = Pipeline([("impute", _flag_imputer()), ("scale", StandardScaler()),
                               ("clf", MLPClassifier(hidden_layer_sizes=h, alpha=float(self.params["alpha"]), learning_rate_init=float(self.params["learning_rate"]), batch_size=int(self.params["batch_size"]),
                                                     early_stopping=True, validation_fraction=0.1, n_iter_no_change=10, max_iter=int(self.params["max_iter"]), random_state=self.seed))])
        self.model.fit(np.asarray(X, float), np.asarray(y, int))
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(X, float))[:, 1]

    def resolved_params(self) -> Dict[str, Any]:
        c = self.model.named_steps["clf"]
        return {**_sk.plain(c), "epochs_run": int(c.n_iter_), "imputer": "median + missing flag", "scaler": "standard", "class_balance": "none (scikit-learn's perceptron takes no class weight)", "seed": self.seed}

    def library_versions(self) -> Dict[str, str]:
        return _sk.version("sklearn", "numpy")
