"""Log detector: PCA reconstruction error on 7-day event-ID counts (PLAN 5.3, after Xu et al., 2009). Score = squared reconstruction error.

Counts are log1p-transformed and standardised on the healthy rows that have log data; n_components 5, 10 or 20 (capped below the number of
columns). Rows with no log data score NaN (declared missing).
"""

from __future__ import annotations

import numpy as np
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from ew.detectors.base import Detector, RowViews
from ew.detectors.log.counts import count_matrix, with_groups


def counts_view(views: RowViews, params=None):
    """(counts [n x columns], has_log [n]) of the rows. `params` may switch on `events_source` (a second source, d3_events) and `groups` (the meaning-group columns of the event-ID
    lookup); without them the view is the event-ID counts alone, as before. The views are cached per choice."""
    p = params or {}
    ev, gr = bool(p.get("events_source", False)), bool(p.get("groups", False))
    c, has = views.cached("counts" + ("_ev" if ev else "") + ("_grp" if gr else ""), lambda t: _both(t, views.cfg, ev, gr))
    return c, has


def _both(table, cfg, events_source=False, groups=False):
    c, has = count_matrix(table, cfg, events_source=events_source)
    if groups:
        c = with_groups(c, cfg)
    return c.to_numpy(dtype=float), has


class CountPCADetector(Detector):
    name = "count_pca"

    def fit(self, views: RowViews, seed: int):
        x, has = counts_view(views, self.params)
        z = np.log1p(np.nan_to_num(x[has]))
        self.scaler = StandardScaler().fit(z)
        k = min(int(self.params["n_components"]), z.shape[1] - 1, max(1, len(z) - 1))
        self.model = PCA(n_components=k, random_state=seed).fit(self.scaler.transform(z))
        return self

    def score(self, views: RowViews) -> np.ndarray:
        x, has = counts_view(views, self.params)
        out = np.full(len(x), np.nan)
        if has.any():
            z = self.scaler.transform(np.log1p(np.nan_to_num(x[has])))
            out[has] = ((z - self.model.inverse_transform(self.model.transform(z))) ** 2).sum(axis=1)
        return out

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
