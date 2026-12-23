"""Metric detector: Deep SVDD (PyOD, torch; EXTENDED_GRIDS) on the 135 inputs. A network maps the healthy rows close to a centre; the score is the squared distance of a row's
image to the centre. `hidden` is the list of layer widths, `epochs`, `dropout` and `use_ae` (pre-train as an autoencoder) are the library options; batch size and learning rate
are in the contest YAML (detectors.deep_svdd). Torch runs on one thread (AG5 decision 6). The library's contamination only sets its own threshold."""

from __future__ import annotations

import time

import numpy as np

from ew.detectors.base import Detector, RowViews, ScaledInputs


class DeepSVDDDetector(Detector):
    name = "deep_svdd"

    def fit(self, views: RowViews, seed: int):
        import torch
        from pyod.models.deep_svdd import DeepSVDD
        torch.set_num_threads(int(views.cfg["deep_svdd"]["threads"]))
        t0 = time.time()
        self.prep = ScaledInputs().fit(views)
        z = self.prep.transform(views).astype(np.float32)
        c = views.cfg["deep_svdd"]
        self.model = DeepSVDD(n_features=z.shape[1], hidden_neurons=[int(h) for h in self.params["hidden"]], epochs=int(self.params["epochs"]),
                              dropout_rate=float(self.params.get("dropout", 0.2)), use_ae=bool(self.params.get("use_ae", False)), batch_size=int(c["batch_size"]),
                              learning_rate=float(c["learning_rate"]), validation_size=float(c["validation_size"]), verbose=0, random_state=seed)
        self.model.fit(z)
        self.fit_seconds = time.time() - t0
        return self

    def score(self, views: RowViews) -> np.ndarray:
        return np.asarray(self.model.decision_function(self.prep.transform(views).astype(np.float32)), dtype=float)

    def resolved_params(self):
        return {**self.params, "fit_seconds": round(float(self.fit_seconds), 3), "device": "cpu"}
