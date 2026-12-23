"""Metric detector: robust covariance / Elliptic Envelope on the 135 inputs (EXTENDED_GRIDS). Score = squared Mahalanobis distance from the robust centre (higher = more unusual).

The minimum-covariance-determinant estimate is fitted on a sample of the healthy rows (`sample_rows` of the contest YAML, chosen with the seed); `support_fraction` is the share
of the sample the estimate must cover (None = the library default). The decision threshold (contamination) does not change the distance, so it is not a setting.
"""

from __future__ import annotations

import numpy as np
from sklearn.covariance import EllipticEnvelope

from ew.detectors.base import Detector, RowViews, ScaledInputs


class EllipticEnvelopeDetector(Detector):
    name = "elliptic_envelope"

    def fit(self, views: RowViews, seed: int):
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views)
        n = int(views.cfg["sample_rows"])
        if len(z) > n:
            z = z[np.sort(np.random.RandomState(seed).choice(len(z), n, replace=False))]
        self.model = EllipticEnvelope(support_fraction=self.params.get("support_fraction"), random_state=seed).fit(z)
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return self.model.mahalanobis(self.prep.transform(views))

    def resolved_params(self):
        return {**self.params, **{f"model__{k}": v for k, v in self.model.get_params().items()}}
