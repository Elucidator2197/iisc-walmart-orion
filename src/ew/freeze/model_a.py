"""Fit A for the freeze: the best fusion of the fusion contest on the out-of-fold detector scores of all R1 rows of W05 to W39 (PLAN 5.4, 7.7).

The combiner is the contest's (ew.fusion.contest.registry) with the winner's parameters and the freeze seed; it learns only from out-of-fold scores of the training rows
(ew.freeze.detector_fit). The frozen model keeps the final detectors (fitted on all healthy training rows), which score new rows, and the combiner.
"""

from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd

from ew.freeze import detector_fit as DF
from ew.freeze.winners import Plan
from ew.fusion import contest as fusion_contest
from ew.fusion.base import FusionData
from ew.serving.frozen import FrozenFusion


def fit(plan: Plan, train: pd.DataFrame, fitted: List[DF.Fitted], seed: int) -> FrozenFusion:
    """A on the training rows; `fitted` are the detectors of the plan (metric detectors first, then log detectors), in column order."""
    matrix = DF.score_matrix(train, fitted)
    n_metric = sum(1 for f in fitted if f.ref.contest == plan.metric_contest)
    keys = train[DF.KEY].assign(ref_day=pd.to_datetime(train["ref_day"])).reset_index(drop=True)
    names = [f.ref.column for f in fitted]
    data = FusionData(keys, train["label"].to_numpy(int), matrix[:, :n_metric], matrix[:, n_metric:], names[:n_metric], names[n_metric:])
    combiner = fusion_contest.registry()[plan.family](dict(plan.params))
    combiner.fit(data, seed)
    meta = {"method": plan.family, "inputs": plan.inputs, "detector_columns": names, "n_metric": n_metric, "rows_fitted": int(len(train)),
            "cases_fitted": int(np.sum(data.y)), "combiner_params": combiner.resolved_params(), "seed": seed}
    return FrozenFusion("A", plan.family, plan.params, plan.inputs, [f.frozen for f in fitted], n_metric, combiner, None, meta)
