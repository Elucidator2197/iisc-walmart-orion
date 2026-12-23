"""The search spaces of part 1 and part 2 (the brief's grids), the current settings, and the random draw (N settings, a RandomState(0) permutation of the full grid, the same rule as compare_v1)."""

from __future__ import annotations

import itertools
from typing import Any, Dict, List

import numpy as np

GRIDS: Dict[str, Dict[str, List[Any]]] = {
    "XGB": {"learning_rate": [0.01, 0.03, 0.05, 0.1], "max_depth": [2, 3, 4, 5, 6, 8], "n_estimators": [100, 200, 400, 800], "min_child_weight": [1, 5, 10, 20], "subsample": [0.6, 0.8, 1.0],
            "colsample_bytree": [0.4, 0.6, 0.8, 1.0], "reg_lambda": [0, 1, 5, 10], "reg_alpha": [0, 0.5, 1], "gamma": [0, 0.5, 1]},
    "LGBM": {"num_leaves": [7, 15, 31, 63, 127], "learning_rate": [0.01, 0.03, 0.05, 0.1], "n_estimators": [100, 200, 400, 800], "min_child_samples": [10, 20, 50, 100], "colsample_bytree": [0.4, 0.6, 0.8, 1.0],
             "subsample": [0.6, 0.8, 1.0], "reg_alpha": [0, 1], "reg_lambda": [0, 1, 10]},
    "CAT": {"depth": [4, 6, 8], "learning_rate": [0.03, 0.05, 0.1], "iterations": [200, 400, 800], "l2_leaf_reg": [1, 3, 10], "border_count": [64, 128]},
    "RF": {"n_estimators": [200, 400, 800], "max_depth": [8, 12, 16, None], "min_samples_leaf": [1, 5, 20, 50], "max_features": ["sqrt", 0.1, 0.2, 0.3], "class_weight": ["balanced_subsample", None]},
    "ET": {"n_estimators": [200, 400, 800], "max_depth": [8, 12, 16, None], "min_samples_leaf": [1, 5, 20, 50], "max_features": ["sqrt", 0.1, 0.2, 0.3], "class_weight": ["balanced_subsample", None]},
    "LR": {"C": [0.0003, 0.001, 0.003, 0.01, 0.03, 0.1, 1, 10], "penalty": ["l2", "l1", "enet0.2", "enet0.5", "enet0.8"], "class_weight": ["balanced", None]},
    "MLP": {"hidden": [[64], [128], [128, 64], [256, 128], [256, 128, 64]], "alpha": [1e-5, 1e-4, 1e-3, 1e-2], "learning_rate": [3e-4, 1e-3, 3e-3], "batch_size": [256, 1024]},
}
ORDER = ["XGB", "LGBM", "CAT", "RF", "ET", "MLP", "LR"]      # the slowest family (logistic regression) last; nothing is cut
NAMES = {"XGB": "XGBoost", "LGBM": "LightGBM", "CAT": "CatBoost", "RF": "Random forest", "ET": "Extra trees", "LR": "Logistic regression (saga)", "MLP": "Multilayer perceptron"}

# the current setting of the project (step 16): XGBoost with the yaml defaults; the other families get their compare_v1 choice as a reference candidate (so that every family has its last known setting in the search)
CURRENT_XGB = {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 200, "min_child_weight": 1, "subsample": 0.8, "colsample_bytree": 1.0, "reg_lambda": 1, "reg_alpha": 0, "gamma": 0}
REFERENCE: Dict[str, Dict[str, Dict[str, Any]]] = {
    "direct": {"XGB": CURRENT_XGB,
               "LGBM": {"num_leaves": 15, "learning_rate": 0.03, "n_estimators": 400, "min_child_samples": 100, "colsample_bytree": 0.8, "subsample": 0.8, "reg_alpha": 0, "reg_lambda": 0},
               "RF": {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 5, "max_features": 0.1, "class_weight": "balanced_subsample"},
               "LR": {"C": 0.001, "penalty": "enet0.2", "class_weight": "balanced"},
               "MLP": {"hidden": [128, 64], "alpha": 1e-2, "learning_rate": 1e-3, "batch_size": 256}},
    "mixed": {"XGB": CURRENT_XGB,
              "LGBM": {"num_leaves": 31, "learning_rate": 0.1, "n_estimators": 200, "min_child_samples": 100, "colsample_bytree": 0.5, "subsample": 0.8, "reg_alpha": 0, "reg_lambda": 10},
              "RF": {"n_estimators": 300, "max_depth": 8, "min_samples_leaf": 20, "max_features": 0.3, "class_weight": "balanced_subsample"},
              "LR": {"C": 0.001, "penalty": "enet0.2", "class_weight": "balanced"},
              "MLP": {"hidden": [256, 128], "alpha": 1e-2, "learning_rate": 1e-3, "batch_size": 256}},
}


N_BY_FAMILY = {"CAT": 8, "LR": 8, "MLP": 8}  # MLP cut to 8 by the owner on 4 Nov 2026 to save time


def n_for(fam: str, default: int) -> int:
    return min(default, N_BY_FAMILY.get(fam, default))


def full_grid(grid: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
    keys = list(grid)
    return [dict(zip(keys, v)) for v in itertools.product(*[grid[k] for k in keys])]


def draw(fam: str, n: int, seed: int = 0) -> List[Dict[str, Any]]:
    allv = full_grid(GRIDS[fam])
    if len(allv) <= n:
        return allv
    perm = np.random.RandomState(seed).permutation(len(allv))
    return [allv[i] for i in perm[:n]]


def candidates(fam: str, arch: str, n: int, seed: int = 0) -> List[Dict[str, Any]]:
    """[{id, setting, role}]: n random settings s00.. plus the current/reference setting (id 'cur' for XGBoost, 'ref' for the others; CatBoost and extra trees have none)."""
    out = [{"id": f"s{i:02d}", "setting": s, "role": "random"} for i, s in enumerate(draw(fam, n, seed))]
    ref = REFERENCE[arch].get(fam)
    if ref is not None:
        out.append({"id": "cur" if fam == "XGB" else "ref", "setting": ref, "role": "current" if fam == "XGB" else "reference"})
    return out


def tag(setting: Dict[str, Any]) -> str:
    return "_".join(f"{k}={setting[k]}" for k in sorted(setting)).replace(" ", "").replace("[", "").replace("]", "").replace(",", "-")
