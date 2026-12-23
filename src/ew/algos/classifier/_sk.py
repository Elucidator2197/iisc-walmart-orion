"""Shared helpers of the scikit-learn style classifiers: the median imputer in front (round 1 and 2), plain parameter dictionaries, library versions."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
from sklearn.impute import SimpleImputer

PRIMITIVES = (type(None), bool, int, float, str)


def imputer() -> SimpleImputer:
    """Median imputer fitted on the training rows. keep_empty_features keeps the column layout when a column is all missing in a fit (then it is filled with 0), so importances map to inputs."""
    return SimpleImputer(strategy="median", keep_empty_features=True)


def plain(model) -> Dict[str, Any]:
    """get_params(deep=True) reduced to values a JSON row can hold."""
    out: Dict[str, Any] = {}
    for k, v in model.get_params(deep=True).items():
        if isinstance(v, PRIMITIVES):
            out[k] = None if (isinstance(v, float) and np.isnan(v)) else v
        elif isinstance(v, (list, tuple)) and all(isinstance(x, PRIMITIVES) for x in v):
            out[k] = list(v)
        else:
            out[k] = type(v).__name__
    return out


def version(*modules: str) -> Dict[str, str]:
    import importlib
    out = {}
    for m in modules:
        try:
            out[m] = str(importlib.import_module(m).__version__)
        except Exception:
            out[m] = "unknown"
    return out
