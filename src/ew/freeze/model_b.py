"""Fit B for the freeze: the winner of the predictor contest on all R1 rows of W05 to W39, with the production number of trees (PLAN 4.1, 7.7).

The setting is the winner's, unchanged, except that a forest family (random forest, extra trees) gets `production.trees` trees ("the final served model uses 2,000
trees if a forest wins"). The table is prepared the way the contest prepares a fold (profile codes attached when the setting asks, the KNN training sample), the model is
built by ew.predictor.families.build_model with the freeze seed, and every parameter of the fitted model (library defaults included) is returned for the record.
`fit_pipeline` is shared with the A+B fit (ew.freeze.model_ab), which adds the detector score columns.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from ew.cases import features as F
from ew.freeze.winners import Plan
from ew.predictor import families
from ew.predictor import profile as PR
from ew.serving.frozen import FrozenRisk

KEY = ["pc_key", "ref_day"]


def production_params(family: str, params: Dict[str, Any], production: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """(the setting with the production number of trees, {parameter: [winner value, production value]} for what changed)."""
    out, changed = dict(params), {}
    if family in production["forest_families"]:
        name, trees = production["tree_parameter"], int(production["trees"])
        changed[name] = [params.get(name), trees]
        out[name] = trees
    return out, changed


def fit_pipeline(family: str, params: Dict[str, Any], train: pd.DataFrame, extra: Optional[pd.DataFrame], extra_names: List[str], production: Dict[str, Any],
                 seed: int) -> Tuple[Any, List[str], Dict[str, Any], Dict[str, Any]]:
    """Fit the family on the training table plus the columns `extra_names` of `extra` (a table keyed by pc_key and ref_day, joined after the contest's own preparation of
    the table, as the A+B contest joins its score columns). Returns (fitted model, the columns it reads, the setting actually used, {"production_changes", "resolved", ...})."""
    used, changed = production_params(family, params, production)
    cand = families.FamilyCandidate(family, 1, {})
    prepared, _ = cand.prepare(train, train, used, seed)
    if extra is not None and extra_names:
        prepared = prepared.merge(extra[KEY + list(extra_names)], on=KEY, how="left", validate="one_to_one")
    profile = bool(used.get("profile_codes"))
    base = F.FEATURE_COLS + (PR.COLS if profile else [])
    x = prepared[base + list(extra_names)].to_numpy(dtype=float)
    model = families.build_model(family, used, seed)
    model.fit(x, prepared["label"].to_numpy(int))
    return model, base + list(extra_names), used, {"production_changes": changed, "resolved": families.plain_params(model), "rows_fitted": int(len(prepared)),
                                                  "cases_fitted": int(prepared["label"].sum())}


def fit(plan: Plan, train: pd.DataFrame, production: Dict[str, Any], seed: int) -> FrozenRisk:
    """B: the predictor winner on the training rows. The calibrator is added by ew.freeze.calibrate."""
    model, columns, used, info = fit_pipeline(plan.family, plan.params, train, None, [], production, seed)
    return FrozenRisk("B", plan.family, used, bool(used.get("profile_codes")), columns, model, None, [], {"winner_setting": plan.params, **info, "seed": seed})
