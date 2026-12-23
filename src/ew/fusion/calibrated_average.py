"""Fusion: calibrated average (PLAN 5.4). Each score gets a Platt (sigmoid) or isotonic calibrator fitted on the out-of-fold training rows
where it is present, then the calibrated probabilities are averaged. A missing score is skipped."""

from __future__ import annotations

import numpy as np

from ew.fusion.base import Combiner, FusionData
from ew.predictor import calibration as CAL


class CalibratedAverageFusion(Combiner):
    name = "calibrated_average"

    def fit(self, tr: FusionData, seed: int):
        super().fit(tr, seed)
        p = self.p(tr)
        self.cals = []
        for j in range(p.shape[1]):
            ok = ~np.isnan(p[:, j])
            self.cals.append(CAL.make(self.params["calibrator"]).fit(p[ok, j], tr.y[ok]) if ok.sum() > 1 else None)
        return self

    def score(self, d: FusionData) -> np.ndarray:
        p = self.p(d)
        q = np.full(p.shape, np.nan)
        for j, c in enumerate(self.cals):
            ok = ~np.isnan(p[:, j])
            if c is not None and ok.any():
                q[ok, j] = c.transform(p[ok, j])
        with np.errstate(all="ignore"):
            return np.nanmean(q, axis=1)

    def resolved_params(self):
        """What the fit settled: the calibrator class, how many score columns got one (a column with fewer than 2 rows gets none) and the library parameters of the first calibrator."""
        made = [c for c in self.cals if c is not None]
        out = {**self.params, "calibrator_class": type(made[0]).__name__ if made else None, "columns_calibrated": len(made), "columns": len(self.cals)}
        inner = getattr(made[0], "m", None) if made else None
        if inner is not None and hasattr(inner, "get_params"):
            out.update({f"calibrator__{k}": v for k, v in inner.get_params().items() if isinstance(v, (type(None), bool, int, float, str))})
        if made and hasattr(made[0], "bins"):
            out["calibrator__bins"] = made[0].bins
        return out
