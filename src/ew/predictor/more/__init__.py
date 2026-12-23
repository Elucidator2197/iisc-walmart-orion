"""Model families added to architecture B in EXTENDED_GRIDS (one algorithm per file): each module has build(p, seed) -> an unfitted classifier for the estimator
parameters p, and the flags SCALED (a StandardScaler goes in front), NONNEG (a clipped MinMaxScaler goes in front: the model needs non-negative inputs) and REQUIRES
(importable packages; a missing one stores a skipped row). `REGISTRY` maps the family key used in configs/contests/predictor.yaml to its module."""

from __future__ import annotations

import importlib
from typing import Any, Dict

NAMES = ["rbf_svm", "lda", "qda", "bernoulli_nb", "complement_nb", "ridge_classifier", "adaboost", "bagging", "balanced_random_forest", "easy_ensemble", "catboost", "mlp",
         "voting_ensemble", "stacking_ensemble"]


def module(family: str):
    return importlib.import_module(f"ew.predictor.more.{family}")


def has(family: str) -> bool:
    return family in NAMES


def build(family: str, p: Dict[str, Any], seed: int):
    return module(family).build(p, seed)


def scaled(family: str) -> bool:
    return bool(getattr(module(family), "SCALED", False))


def nonneg(family: str) -> bool:
    return bool(getattr(module(family), "NONNEG", False))


def requires(family: str):
    return tuple(getattr(module(family), "REQUIRES", ("sklearn",)))
