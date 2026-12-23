"""Baselines the predictor must beat (THESIS_GAPS T14). Every baseline is fitted on training rows only."""

import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from orion_ew.common import config as C
from orion_ew.common.config import module_settings as _cfg

# Single rules on the last window value, signed so that higher = riskier.
RULES = _cfg("evaluation", "baselines")["RULES"]
SMOOTH = _cfg("evaluation", "baselines")["SMOOTH"]   # m-estimate: a hardware model needs ~20 devices before its own rate outweighs the overall rate


def scores(train, test, y_train, hw_train, hw_test):
    """{'base_<name>': scores for test rows}. hw_* = hardware model per row."""
    out = {"base_random": np.random.default_rng(C.RANDOM_STATE).random(len(test))}
    for name, (col, sign) in RULES.items():
        out[f"base_{name}"] = sign * test[col].fillna(np.nanmedian(train[col])).to_numpy(float)
    lr = make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                       LogisticRegression(max_iter=3000, class_weight="balanced"))
    out["base_logreg"] = lr.fit(train[C.FEATURE_COLS].to_numpy(), y_train).predict_proba(
        test[C.FEATURE_COLS].to_numpy())[:, 1]
    prior = float(np.mean(y_train))
    g = pd.DataFrame({"m": hw_train, "y": y_train}).groupby("m")["y"].agg(["sum", "count"])
    rate = (g["sum"] + SMOOTH * prior) / (g["count"] + SMOOTH)
    out["base_hw_model_rate"] = pd.Series(hw_test).map(rate).fillna(prior).to_numpy(float)
    return out
