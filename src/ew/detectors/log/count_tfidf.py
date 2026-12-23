"""TF-IDF view of the 7-day event-ID counts (EXTENDED_GRIDS): shared by the three count_tfidf_* detectors.

A PC-window is a document and an event ID is a term. tf is the count (or 1 + log count with `sublinear_tf`), idf = log((1 + n) / (1 + df)) + 1 from the healthy rows that have
log data, and every row is scaled to unit length. Rows with no log data are not part of the view (the detectors score them NaN, as the other count detectors do).
"""

from __future__ import annotations

import numpy as np


class TfidfCounts:
    def __init__(self, sublinear_tf: bool = True, min_df: int = 1):
        self.sublinear, self.min_df = bool(sublinear_tf), int(min_df)

    def _tf(self, x: np.ndarray) -> np.ndarray:
        x = np.maximum(np.nan_to_num(x), 0.0)
        return np.where(x > 0, 1.0 + np.log(np.maximum(x, 1.0)), 0.0) if self.sublinear else x

    def fit(self, x: np.ndarray) -> "TfidfCounts":
        df = (np.nan_to_num(x) > 0).sum(axis=0)
        self.keep_ = np.flatnonzero(df >= self.min_df)
        if len(self.keep_) == 0:
            self.keep_ = np.arange(x.shape[1])
        n = x.shape[0]
        self.idf_ = np.log((1.0 + n) / (1.0 + df[self.keep_])) + 1.0
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        z = self._tf(x)[:, self.keep_] * self.idf_[None, :]
        norm = np.linalg.norm(z, axis=1, keepdims=True)
        return z / np.where(norm > 0, norm, 1.0)
