"""Log detector: per-event-ID rarity score (EXTENDED_GRIDS). For each event ID the share of healthy PC-windows that have it is learned; a row's score is the sum over the IDs it
shows of -log(share), so a window with rare IDs scores high. `weight` is "presence" (each ID counts once) or "log_count" (weighted by 1 + log of its count); `smoothing` is
added to the document counts. Rows with no log data score NaN. Needs no model: it is a count table."""

from __future__ import annotations

import numpy as np

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.count_pca import counts_view


class CountRarityDetector(Detector):
    name = "count_rarity"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        z = np.nan_to_num(x[has])
        s = float(self.params.get("smoothing", 1.0))
        df = (z > 0).sum(axis=0)
        self.rarity = -np.log((df + s) / (len(z) + 2.0 * s))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            z = np.maximum(np.nan_to_num(x[has]), 0.0)
            w = (z > 0).astype(float) if self.params.get("weight", "presence") == "presence" else np.where(z > 0, 1.0 + np.log(np.maximum(z, 1.0)), 0.0)
            out[has] = (w * self.rarity[None, :]).sum(axis=1)
        return out
