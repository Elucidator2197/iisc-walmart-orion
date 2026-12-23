"""One model per issue (one versus rest) for logistic regression, random forest and XGBoost: the pipeline of round 1 (median imputer, a scaler for logistic regression only, the project's own
classifier from ew.predictor.families, class weight balanced; XGBoost: scale_pos_weight = healthy rows / case rows). Rows are fitted without their weights, as in round 1; the weights are used
for the fleet-scale calibration and the weighted scores."""

from __future__ import annotations

from typing import Any, Dict, List, Sequence

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ew.predictor import families

META = {"pc_key", "ref_day", "wk", "week", "block", "days", "label", "any_excluded", "weight", "part", "label_end"}


def input_columns(df: pd.DataFrame) -> List[str]:
    """The input columns of a frame table: everything that is not a key, a label or a flag."""
    return [c for c in df.columns if c not in META and not (len(c) == 2 and c[0] == "t" and c[1].isdigit())]


def build_pipeline(family: str, params: Dict[str, Any], y: np.ndarray, seed: int) -> Pipeline:
    p = {k: v for k, v in params.items() if k != "issue"}
    if family == "xgboost":
        p.pop("class_weight", None)
        p["scale_pos_weight"] = float((y == 0).sum() / max(1, (y == 1).sum()))
    steps = [("impute", SimpleImputer(strategy="median"))]
    if family == "logistic_regression":
        steps.append(("scale", StandardScaler()))
        # Round 2 fits the L2 logistic regression with L-BFGS, not liblinear: the same objective and C, but liblinear needed 5 minutes per issue on the 937 inputs (the grid would have taken
        # about a day); on the same job L-BFGS took 14 s with a validation AUC of 0.867 against 0.867 and a score correlation of 0.9995. The intercept is not penalised by L-BFGS.
        steps.append(("clf", LogisticRegression(solver="lbfgs", max_iter=3000, **p)))
    else:
        steps.append(("clf", families.make_classifier(family, p, seed)))
    return Pipeline(steps)


def fit_predict(train: pd.DataFrame, cols: Sequence[str], label: str, family: str, params: Dict[str, Any], seed: int, frames: Sequence[pd.DataFrame]):
    """Fit on the training frame; return (model, [probability of the positive class for each frame])."""
    y = train[label].to_numpy(int)
    model = build_pipeline(family, params, y, seed)
    model.fit(train[list(cols)].to_numpy(float), y)                       # float64 like round 1, so the round-1 best setting reproduces
    return model, [model.predict_proba(f[list(cols)].to_numpy(float))[:, 1] for f in frames]
