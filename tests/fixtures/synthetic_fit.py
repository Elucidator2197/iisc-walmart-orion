"""Instantiate and fit every setting of every contest on a tiny synthetic table (EXTENDED_GRIDS test a).

`check(contest, setting)` returns ("ok", "") when the object the contest's code builds for the setting is built and fitted on a few dozen synthetic rows, ("skipped", reason)
when it cannot be run here (a package missing, or the setting is a rule over data that has no synthetic stand-in: the reason is always written), and raises on a real failure.
Parameters that only say how long to train (trees, boosting rounds, epochs, windows) are reduced to a small number: every integer they accept is accepted by the library, and
the test is about whether the other values are accepted, not about how long the fit takes. Nothing here reads data/ or results/.
"""

from __future__ import annotations

import copy
import importlib
import json
from typing import Any, Dict, Tuple

import numpy as np

UNITS = {"n_estimators", "max_iter", "iterations", "ada_estimators", "epochs", "windows", "context_windows"}
CAPS = {"n_estimators": 3, "max_iter": 5, "iterations": 5, "ada_estimators": 3, "epochs": 1}


def shrink(params: Any) -> Any:
    """A copy of the parameters with the training-length values reduced (recursively, also inside ensemble member lists)."""
    if isinstance(params, dict):
        return {k: (min(v, CAPS[k]) if k in CAPS and isinstance(v, (int, float)) and not isinstance(v, bool) else shrink(v)) for k, v in params.items()}
    if isinstance(params, list):
        return [shrink(x) for x in params]
    return params


def synthetic_table(n: int = 120, p: int = 135, seed: int = 0, nan_share: float = 0.05, pos_share: float = 0.15) -> Tuple[np.ndarray, np.ndarray]:
    rng = np.random.RandomState(seed)
    x = rng.randn(n, p)
    y = (rng.rand(n) < pos_share).astype(int)
    y[:3] = 1
    y[3:6] = 0
    x[y == 1, :5] += 1.5
    x[rng.rand(n, p) < nan_share] = np.nan
    return x, y


def missing(packages) -> str:
    for pkg in packages:
        try:
            importlib.import_module(pkg)
        except Exception as exc:                                          # noqa: BLE001
            return f"package '{pkg}' is not importable ({type(exc).__name__})"
    return ""


def check_family(family: str, params: Dict[str, Any], seed: int = 0) -> Tuple[str, str]:
    from ew.predictor import families
    from ew.predictor import more
    req = more.requires(family) if more.has(family) else {"lightgbm": ("lightgbm",), "xgboost": ("xgboost",)}.get(family, ("sklearn",))
    why = missing(req)
    if why:
        return "skipped", why
    p = shrink(copy.deepcopy(params))
    # the under-sampling families take a target ratio of cases to healthy rows: the table must be as imbalanced as the real frame (about 2%), not 15%
    x, y = synthetic_table(600, pos_share=0.03) if family in ("balanced_random_forest", "easy_ensemble") else synthetic_table()
    if p.get("train_sample"):
        p["train_sample"] = 60
    model = families.build_model(family, p, seed)
    model.fit(x, y)
    proba = model.predict_proba(x)[:, 1]
    assert proba.shape == (len(y),) and np.isfinite(proba).all(), f"{family}: probabilities are not finite"
    families.plain_params(model)
    return "ok", ""


def check(contest: str, candidate: str, params: Dict[str, Any], cfg: Dict[str, Any]) -> Tuple[str, str]:
    """Dispatch by contest; contests are added below as their algorithms are added."""
    from tests.fixtures.synthetic_checks import dispatch
    return dispatch(contest, candidate, params, cfg)
