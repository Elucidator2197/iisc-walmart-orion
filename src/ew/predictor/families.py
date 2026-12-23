"""The model families of architecture B (PLAN 4.1) as contest candidates: the 12 of the first plan and the 14 added in EXTENDED_GRIDS (ew.predictor.more, one file each).

One candidate class (FamilyCandidate) builds the model of whichever family it is given: most frequent class, Gaussian
naive Bayes, logistic regression, linear SVM, SGD, K nearest neighbours, decision tree, random forest, extra trees,
histogram gradient boosting, LightGBM and XGBoost. Their grids (393 settings, 87 in Tier 1) and the reference setting
are in configs/contests/predictor.yaml; this file holds only how a setting becomes a model.
Pipeline: median imputer (+ scaler for the distance and linear families) + classifier; margin-only models are Platt
calibrated (3-fold sigmoid); the whole is wrapped in rule C6 (ew.cases.features.DonorFill). With profile_codes: true the four
profile codes of the side file are target-encoded in front of the model. Ported from
_archive/old_src/orion_ew/models/estimators.py (PREDICTOR_FAMILIES, predictor_pipeline, build_predictor, with_profile).
Every fit returns the validation predictions, every measure of ew.evaluation.metrics (and the NAB scores) and the full resolved
parameters of the fitted model (get_params(deep=True), reduced to plain values).
"""

from __future__ import annotations

import functools
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import MinMaxScaler, StandardScaler, TargetEncoder
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from ew.cases import features as F
from ew.contest.candidate import Candidate, Skip
from ew.evaluation import metrics as M
from ew.evaluation import nab
from ew.predictor import more
from ew.predictor import profile as PR

NON_ESTIMATOR = {"profile_codes", "train_sample"}


@functools.lru_cache(maxsize=8)
def _sample_caps(root: str) -> Tuple[Tuple[str, int], ...]:
    from ew.core import config
    caps: Dict[str, int] = {}
    for c in config.load_contest_config("predictor")["candidates"]:
        for st in c.get("settings") or []:
            if "train_sample" in st.get("params", {}):
                caps.setdefault(c["name"], int(st["params"]["train_sample"]))
                break
    return tuple(sorted(caps.items()))


def family_sample_caps() -> Dict[str, int]:
    """{family: training-row cap} of the families the predictor contest caps: those whose settings carry `train_sample` (KNN and the RBF SVM, slow on many rows). The cap is the value of the
    family's first setting in configs/contests/predictor.yaml. Every contest that builds one of these families without a `train_sample` of its own (the A+B placeholders, a winner copied
    from another contest) is held to the same cap, so no contest fits them on all ~440,000 rows (ROUNDS step 0c: A+B RBF SVM, 3,590 s at dev and over 49 minutes at full scale, unfinished)."""
    from ew.core import paths
    return dict(_sample_caps(str(paths.get_root())))


def effective_sample_cap(family: str, params: Dict[str, Any]) -> Optional[int]:
    """The training cap a setting is fitted with: its own `train_sample`, else the family's cap, else None (a family that is not capped)."""
    if params.get("train_sample"):
        return int(params["train_sample"])
    return family_sample_caps().get(family)
SCALED = {"gaussian_nb", "logistic_regression", "linear_svm", "sgd", "knn"}
PRIMITIVES = (type(None), bool, int, float, str)


def make_classifier(family: str, p: Dict[str, Any], seed: int):
    """The scikit-learn (or LightGBM / XGBoost) classifier of a family for the estimator parameters p."""
    if more.has(family):
        return more.build(family, p, seed)
    if family == "dummy_prior":
        return DummyClassifier(random_state=seed, **p)
    if family == "gaussian_nb":
        return GaussianNB(**p)
    if family == "logistic_regression":
        return LogisticRegression(max_iter=3000, solver="saga" if p.get("penalty") == "elasticnet" else "liblinear", **p)         # elasticnet needs saga (EXTENDED_GRIDS)
    if family == "linear_svm":
        return LinearSVC(dual="auto", max_iter=5000, **p)
    if family == "sgd":
        return SGDClassifier(max_iter=3000, random_state=seed, **p)
    if family == "knn":
        return KNeighborsClassifier(**p)
    if family == "decision_tree":
        return DecisionTreeClassifier(random_state=seed, **p)
    if family == "random_forest":
        return RandomForestClassifier(n_jobs=-1, random_state=seed, **p)
    if family == "extra_trees":
        return ExtraTreesClassifier(n_jobs=-1, random_state=seed, **p)
    if family == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(random_state=seed, **p)
    if family == "lightgbm":
        from lightgbm import LGBMClassifier
        return LGBMClassifier(random_state=seed, n_jobs=-1, verbose=-1, **p)
    if family == "xgboost":
        from xgboost import XGBClassifier
        return XGBClassifier(random_state=seed, n_jobs=-1, tree_method="hist", eval_metric="logloss", **p)
    raise ValueError(f"unknown family '{family}'")


def with_profile(pipe, target_type: str = "binary"):
    """Target-encode the last four columns (profile codes) in front of the model; the encoder cross-fits in fit."""
    n = len(PR.COLS)
    enc = ColumnTransformer([("te", TargetEncoder(target_type=target_type, random_state=42), slice(-n, None))], remainder="passthrough")
    return Pipeline([("profile", enc), ("model", pipe)])


def build_model(family: str, params: Dict[str, Any], seed: int):
    """DonorFill( [calibration]( [profile]( impute -> [scale] -> classifier ) ) )."""
    p = {k: v for k, v in params.items() if k not in NON_ESTIMATOR}
    steps = [("impute", SimpleImputer(strategy="median"))]
    if family in SCALED or (more.has(family) and more.scaled(family)):
        steps.append(("scale", StandardScaler()))
    if more.has(family) and more.nonneg(family):
        steps.append(("minmax", MinMaxScaler(clip=True)))             # complement naive Bayes: non-negative inputs
    steps.append(("clf", make_classifier(family, p, seed)))
    pipe = Pipeline(steps)
    if params.get("profile_codes"):
        pipe = with_profile(pipe)
    if not hasattr(pipe, "predict_proba"):                 # margin-only models: Platt-calibrated scores
        pipe = CalibratedClassifierCV(pipe, method="sigmoid", cv=3)
    return F.DonorFill(pipe)


def plain_params(model) -> Dict[str, Any]:
    """get_params(deep=True) reduced to values a JSON row can hold (estimator objects are expanded by deep already)."""
    out = {}
    for k, v in model.get_params(deep=True).items():
        if isinstance(v, PRIMITIVES):
            out[k] = v
        elif isinstance(v, (list, tuple)) and all(isinstance(x, PRIMITIVES) for x in v):
            out[k] = list(v)
        elif isinstance(v, slice):
            out[k] = str(v)
        else:
            out[k] = type(v).__name__
    return out


def matrix(df: pd.DataFrame, profile: bool) -> np.ndarray:
    """The 135 inputs (and the four profile codes when requested) as a float matrix."""
    cols = F.FEATURE_COLS + (PR.COLS if profile else [])
    return df[cols].to_numpy(dtype=float)


def score_with_metrics(model, train: pd.DataFrame, valid: pd.DataFrame, x_tr, x_va, thresholds: Dict[str, Any],
                       seed: int) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Validation predictions and all measures, plus the NAB scores with a threshold from the training weeks only."""
    score = model.predict_proba(x_va)[:, 1]
    metrics = M.fold_metrics(valid, score, thresholds)
    n_nab = int(thresholds.get("nab_train_sample", 20000))
    if n_nab:
        idx = np.random.RandomState(seed).choice(len(train), min(n_nab, len(train)), replace=False)
        s_tr = model.predict_proba(x_tr[idx])[:, 1]
        thr = nab.threshold_from_training(s_tr, train["weight"].to_numpy(float)[idx])
        metrics.update(nab.nab_scores(valid, score, thr))
        metrics["nab_threshold"] = thr
    preds = pd.DataFrame({"pc_key": valid["pc_key"].to_numpy(), "ref_day": valid["ref_day"].astype(str).to_numpy(),
                          "label": valid["label"].to_numpy(int), "score": score})
    return preds, metrics


class FamilyCandidate(Candidate):
    """A family of architecture B; the contest YAML lists one entry per family (name = the family key)."""

    def __init__(self, family: str, simplicity_rank: int, thresholds: Dict[str, Any]):
        requires = more.requires(family) if more.has(family) else {"lightgbm": ("lightgbm",), "xgboost": ("xgboost",)}.get(family, ("sklearn",))
        super().__init__(name=family, family=family, simplicity_rank=simplicity_rank, requires=requires)
        self.thresholds = thresholds

    def prepare(self, train: pd.DataFrame, valid: pd.DataFrame, params: Dict[str, Any], seed: int):
        """(train, valid) with the profile side file attached if asked, the KNN training sample applied."""
        if params.get("profile_codes"):
            train, valid = PR.attach(train), PR.attach(valid)
        cap = effective_sample_cap(self.family, params)
        if cap and len(train) > cap:
            idx = np.sort(np.random.RandomState(seed).choice(len(train), cap, replace=False))
            train = train.iloc[idx].reset_index(drop=True)
        return train, valid

    def fit_score(self, train, valid, params, seed):
        if len(train) == 0:
            raise Skip("no training rows in this fold")
        counts = np.bincount(train["label"].to_numpy(int), minlength=2)
        if (counts > 0).sum() < 2 or counts.min() < 3:                  # a model (and the 3-fold Platt calibration of the margin-only ones) needs rows of both classes
            raise Skip(f"the training rows of this fold hold {int(counts[0])} healthy and {int(counts[1])} case rows: both classes need at least 3 rows")
        train, valid = self.prepare(train, valid, params, seed)
        profile = bool(params.get("profile_codes"))
        x_tr, x_va = matrix(train, profile), matrix(valid, profile)
        model = build_model(self.family, params, seed)
        model.fit(x_tr, train["label"].to_numpy(int))
        preds, metrics = score_with_metrics(model, train, valid, x_tr, x_va, self.thresholds, seed)
        resolved = plain_params(model)
        resolved["train_rows_fitted"] = int(len(train))                  # rows the model was fitted on (after the sample cap), beside n_train of the row
        return preds, metrics, resolved


def make_family_candidates(contest_cfg: Dict[str, Any]) -> Dict[str, FamilyCandidate]:
    """One candidate per candidate entry of a contest YAML (predictor, macs, ...)."""
    th = contest_cfg["thresholds"]
    return {c["name"]: FamilyCandidate(c["name"], int(c.get("simplicity_rank", 1)), th) for c in contest_cfg["candidates"]}
