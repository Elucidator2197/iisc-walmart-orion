"""Fit A+B for the freeze: B's family with the detector scores of the chosen score set as extra columns (PLAN 6, 7.7).

Only when the A+B contest was adopted (its winner file names a family, its parameters and a score set). The extra columns of the training rows are the out-of-fold
scores of the detectors (ew.freeze.detector_fit), in the order of ew.predictor.a_plus_b.score_columns; a missing score stays NaN and the model's median imputer fills it,
as in the contest. The frozen model keeps the final detectors, which compute the same columns for new rows. Trees: as in B (ew.freeze.model_b).
"""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd

from ew.freeze import detector_fit as DF
from ew.freeze import model_b
from ew.freeze.winners import Plan
from ew.serving.frozen import FrozenRisk


def fit(plan: Plan, train: pd.DataFrame, fitted: List[DF.Fitted], production: Dict[str, Any], seed: int) -> FrozenRisk:
    """A+B on the training rows; `fitted` are the detectors of the plan's score set, in column order."""
    matrix = DF.score_matrix(train, fitted)
    names = [f.ref.column for f in fitted]
    extra = train[DF.KEY].assign(ref_day=pd.to_datetime(train["ref_day"])).reset_index(drop=True)
    for j, name in enumerate(names):
        extra[name] = matrix[:, j]
    model, columns, used, info = model_b.fit_pipeline(plan.family, plan.params, train, extra, names, production, seed)
    meta = {"winner_setting": plan.params, "score_set": plan.score_set, "score_columns": names, **info, "seed": seed}
    return FrozenRisk("A+B", plan.family, used, bool(used.get("profile_codes")), columns, model, None, [f.frozen for f in fitted], meta)
