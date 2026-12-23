"""Simple rule (reference): event volume. Score = the total number of events in the 7-day window (all levels). No fitting.

Rows with no log data score NaN. This is a reference for the log detectors, not a model.
"""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.counts import count_matrix


class VolumeRule(Detector):
    name = "simple_rule_volume"

    def fit(self, views: RowViews, seed: int):
        return self

    def score(self, views: RowViews) -> np.ndarray:
        c, has = views.cached("volume", lambda t: _volume(t, views.cfg))
        return np.where(has, c, np.nan)


def _volume(table, cfg):
    counts, has = count_matrix(table, cfg)
    cols = [c for c in cfg["volume_columns"][cfg.get("group", "windows")] if c in counts.columns]
    return counts[cols].sum(axis=1).to_numpy(dtype=float), has
