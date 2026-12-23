"""Fit one detector for the freeze: the final detector and the out-of-fold scores of the training rows (PLAN 7.7).

The final detector is fitted on all healthy rows of the training table (W05 to W39) and is what scores new rows. The training rows themselves are scored out of fold,
the way the contests' score files are (ew.detectors.scores.oof_train_scores: 5 groups by a salted hash of the PC key; group g is scored by a detector fitted on the other
four), so A's combiner and the extra columns of A+B never see a score a detector gave to a row of its own training data. `score_matrix` puts the out-of-fold scores of
several detectors beside the training rows (NaN where a detector declared the row missing).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.contest.candidate import Skip
from ew.core import config
from ew.detectors import scores
from ew.detectors.base import RowViews
from ew.freeze.winners import DetectorRef
from ew.predictor import contests
from ew.serving.frozen import FrozenDetector

KEY = ["pc_key", "ref_day"]


class FreezeError(RuntimeError):
    """Something the freeze cannot do (a detector that cannot be fitted on the training rows, a calibrator with one class). The freeze stops and writes nothing."""


@dataclass
class Fitted:
    ref: DetectorRef
    frozen: FrozenDetector
    oof: pd.DataFrame
    skipped: List[str] = field(default_factory=list)
    seconds: float = 0.0
    train_rows: int = 0

    def record(self) -> Dict[str, Any]:
        s = self.oof["score"].to_numpy(float) if len(self.oof) else np.zeros(0)
        return {"contest": self.ref.contest, "detector_id": self.ref.detector_id, "candidate": self.ref.candidate, "setting": self.ref.setting,
                "oof_rows_scored": int(len(self.oof)), "oof_rows_without_score": int(self.train_rows - len(self.oof)), "skipped_fits": list(self.skipped),
                "seconds": round(self.seconds, 3), "oof_score_mean": float(np.nanmean(s)) if len(s) else None}


def fit(ref: DetectorRef, train: pd.DataFrame, seed: int) -> Fitted:
    """The final detector and the out-of-fold training scores of one detector setting."""
    t0 = time.perf_counter()
    cfg = config.load_contest_config(ref.contest)
    cand = contests.FACTORIES[ref.contest](cfg)[ref.candidate]
    views = RowViews(train, cand.dcfg)
    scores.warm(cand.name, views)
    healthy = train["label"].to_numpy() == 0
    det = cand.make(ref.setting)
    try:
        det.fit(views.subset(healthy), seed)
    except Skip as exc:
        raise FreezeError(f"detector {ref.detector_id} cannot be fitted on the training rows: {exc}") from exc
    frames, skipped = scores.oof_train_scores(cand, ref.setting, train, seed, views)
    oof = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame({"pc_key": [], "ref_day": [], "score": [], "role": []})
    frozen = FrozenDetector(ref.contest, ref.detector_id, ref.candidate, ref.setting, cand.dcfg, det, {"resolved": det.resolved_params()})
    return Fitted(ref, frozen, oof, skipped, time.perf_counter() - t0, int(len(train)))


def score_matrix(train: pd.DataFrame, fitted: List[Fitted]) -> np.ndarray:
    """[n, k] out-of-fold scores of the k detectors beside the n training rows (NaN = the detector gave the row no score)."""
    keys = train[KEY].assign(ref_day=pd.to_datetime(train["ref_day"])).reset_index(drop=True)
    cols = []
    for f in fitted:
        s = f.oof[KEY + ["score"]].assign(ref_day=lambda d: pd.to_datetime(d["ref_day"]))
        m = keys.merge(s, on=KEY, how="left", validate="one_to_one")
        cols.append(m["score"].to_numpy(dtype=float))
    return np.column_stack(cols) if cols else np.zeros((len(train), 0))
