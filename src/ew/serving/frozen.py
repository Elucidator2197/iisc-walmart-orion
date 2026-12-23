"""The frozen models as saved by the freeze (models/<variant>/model.joblib) and read by the API and by the locked test.

FrozenDetector  one fitted detector with the `detectors` settings of its contest (it scores a table of rows through ew.detectors.base.RowViews).
FrozenRisk      B and A+B: the fitted pipeline (rule C6 wrapper, imputer, classifier), the columns it reads, the calibrator, and for A+B the detectors whose scores are
                its extra columns.
FrozenFusion    A: the detectors, the fitted combiner and the calibrator.
Each class scores a TABLE of rows with the columns of a frame row (the 135 inputs, the window end, and the four profile codes when the model reads them):
`score_table(table)` is the raw score (higher = riskier; NaN where A has no detector score), `risk_table(table)` the calibrated probability. Nothing here fits anything.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.detectors.base import RowViews
from ew.fusion.base import FusionData
from ew.predictor import a_plus_b as AB


class FrozenDetector:
    """A detector fitted on all healthy training rows, with what it needs to score new rows."""

    def __init__(self, contest: str, detector_id: str, candidate: str, setting: Any, dcfg: Dict[str, Any], detector: Any, info: Optional[Dict[str, Any]] = None):
        self.contest, self.detector_id, self.candidate, self.setting, self.dcfg, self.detector = contest, detector_id, candidate, setting, dcfg, detector
        self.info = dict(info or {})

    @property
    def column(self) -> str:
        return AB.col_name(self.contest, self.detector_id)

    def reading_through(self, week: str) -> None:
        """Let the detector read the event files up to `week` (the locked test and the live check score rows of W40 to W43; a contest run never does)."""
        self.dcfg = {**self.dcfg, "last_week": week}

    def score(self, table: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.detector.score(RowViews(table, self.dcfg)), dtype=float)


class _Calibrated:
    """The calibrator step shared by the three models: the map from a raw score to a probability (clipped to 0..1)."""

    calibrator: Any

    def calibrate(self, raw: np.ndarray) -> np.ndarray:
        raw = np.asarray(raw, dtype=float)
        out = np.full(len(raw), np.nan)
        ok = ~np.isnan(raw)
        if ok.any():
            out[ok] = np.clip(self.calibrator.transform(raw[ok]), 0.0, 1.0)
        return out

    def risk_table(self, table: pd.DataFrame) -> np.ndarray:
        return self.calibrate(self.score_table(table))

    def reading_through(self, week: str) -> None:
        """Pass the last week the detectors may read to every detector the model holds (B holds none)."""
        for d in getattr(self, "detectors", []):
            d.reading_through(week)

    def score_table(self, table: pd.DataFrame) -> np.ndarray:                  # pragma: no cover - implemented by the models
        raise NotImplementedError


class FrozenRisk(_Calibrated):
    """B (no detectors) or A+B (the detector scores are extra columns, named ab_<contest>__<detector id>)."""

    kind = "risk"

    def __init__(self, variant: str, family: str, params: Dict[str, Any], profile: bool, columns: List[str], model: Any, calibrator: Any,
                 detectors: Optional[List[FrozenDetector]] = None, meta: Optional[Dict[str, Any]] = None):
        self.variant, self.family, self.params, self.profile, self.columns = variant, family, dict(params), bool(profile), list(columns)
        self.model, self.calibrator, self.detectors, self.meta = model, calibrator, list(detectors or []), dict(meta or {})

    @property
    def feature_names_in_(self) -> List[str]:
        return list(self.columns)

    def inputs(self, table: pd.DataFrame) -> np.ndarray:
        """The matrix the model reads: its columns of the table, with the detector scores computed for A+B."""
        t = table
        if self.detectors:
            t = table.assign(**{d.column: d.score(table) for d in self.detectors})
        lacking = [c for c in self.columns if c not in t.columns]
        if lacking:
            raise ValueError(f"the table lacks column(s) the {self.variant} model reads: {lacking[:5]}")
        return t[self.columns].to_numpy(dtype=float)

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        return self.model.predict_proba(np.asarray(x, dtype=float))

    def score_table(self, table: pd.DataFrame) -> np.ndarray:
        return self.predict_proba(self.inputs(table))[:, 1]


class FrozenFusion(_Calibrated):
    """A: the detectors of the metric and log contests, the fitted combiner, the calibrator."""

    kind = "fusion"

    def __init__(self, variant: str, method: str, params: Dict[str, Any], inputs: str, detectors: List[FrozenDetector], n_metric: int, combiner: Any,
                 calibrator: Any, meta: Optional[Dict[str, Any]] = None):
        self.variant, self.method, self.params, self.inputs_set = variant, method, dict(params), inputs
        self.detectors, self.n_metric, self.combiner, self.calibrator, self.meta = list(detectors), int(n_metric), combiner, calibrator, dict(meta or {})

    @property
    def feature_names_in_(self) -> List[str]:
        return [d.column for d in self.detectors]

    def score_table(self, table: pd.DataFrame) -> np.ndarray:
        n = len(table)
        scores = [d.score(table) for d in self.detectors]
        metric = np.column_stack(scores[: self.n_metric]) if self.n_metric else np.zeros((n, 0))
        log = np.column_stack(scores[self.n_metric:]) if len(scores) > self.n_metric else np.zeros((n, 0))
        keys = table[["pc_key", "ref_day"]].assign(ref_day=pd.to_datetime(table["ref_day"])).reset_index(drop=True)
        data = FusionData(keys, np.zeros(n, dtype=int), metric, log, [d.column for d in self.detectors[: self.n_metric]],
                          [d.column for d in self.detectors[self.n_metric:]])
        return np.asarray(self.combiner.score(data), dtype=float)
