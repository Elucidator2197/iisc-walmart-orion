"""Learned anomaly detectors of compare_v1, one per family of inputs: Isolation Forest, Local Outlier Factor (novelty), ECOD (PyOD) and an autoencoder. Input of a family = the capped distances (0-5) of its
columns (the column distances of the robust z-score, before the family step), missing = 0. `fit` takes the training rows [rows, columns]; `score` returns the anomaly score (higher = more unusual)."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.base import Detector


@register("detector", "isolation_forest")
class IsolationForestDetector(Detector):
    def fit(self, X_family: np.ndarray) -> "IsolationForestDetector":
        from sklearn.ensemble import IsolationForest
        X = np.asarray(X_family, dtype=np.float32)
        self.model = IsolationForest(n_estimators=int(self.params["n_estimators"]), max_samples=min(int(self.params["max_samples"]), len(X)), max_features=float(self.params["max_features"]), random_state=self.seed, n_jobs=int(self.params.get("n_jobs", 1))).fit(X)
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        return -self.model.score_samples(np.asarray(X_family, dtype=np.float32))

    def library_versions(self) -> Dict[str, str]:
        import sklearn
        return {"scikit-learn": sklearn.__version__}


@register("detector", "lof")
class LOFDetector(Detector):
    def fit(self, X_family: np.ndarray) -> "LOFDetector":
        from sklearn.neighbors import LocalOutlierFactor
        X = np.asarray(X_family, dtype=np.float32)
        n = int(self.params["sample"])
        if len(X) > n:
            X = X[np.random.RandomState(self.seed).choice(len(X), n, replace=False)]
        self.model = LocalOutlierFactor(n_neighbors=int(self.params["n_neighbors"]), metric=self.params["metric"], novelty=True, n_jobs=int(self.params.get("n_jobs", 1))).fit(X)
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        return -self.model.score_samples(np.asarray(X_family, dtype=np.float32))

    def library_versions(self) -> Dict[str, str]:
        import sklearn
        return {"scikit-learn": sklearn.__version__}


@register("detector", "ecod")
class ECODDetector(Detector):
    def fit(self, X_family: np.ndarray) -> "ECODDetector":
        from pyod.models.ecod import ECOD
        self.model = ECOD(contamination=0.1, n_jobs=1).fit(np.asarray(X_family, dtype=np.float64))
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        return self.model.decision_function(np.asarray(X_family, dtype=np.float64))

    def library_versions(self) -> Dict[str, str]:
        import pyod
        return {"pyod": pyod.__version__}


@register("detector", "autoencoder")
class AutoencoderDetector(Detector):
    def fit(self, X_family: np.ndarray) -> "AutoencoderDetector":
        import torch
        torch.set_num_threads(int(self.params.get("threads", 1)))
        torch.manual_seed(self.seed)
        X = torch.from_numpy(np.asarray(X_family, dtype=np.float32) / 5.0)
        d = X.shape[1]
        hid = list(self.params["layers"])
        p = float(self.params["dropout"])
        sizes = [d] + hid + [d]
        layers = []
        for j in range(len(sizes) - 1):
            layers.append(torch.nn.Linear(sizes[j], sizes[j + 1]))
            if j < len(sizes) - 2:
                layers.append(torch.nn.ReLU())
                if p > 0:
                    layers.append(torch.nn.Dropout(p))
        self.net = torch.nn.Sequential(*layers)
        opt = torch.optim.Adam(self.net.parameters(), lr=float(self.params["learning_rate"]))
        rng = np.random.RandomState(self.seed)
        idx = rng.permutation(len(X))
        nv = max(1, len(X) // 10)
        va, tr = idx[:nv], idx[nv:]
        best, bad, best_state = 1e18, 0, None
        self.epochs_run = 0
        for ep in range(int(self.params["max_epochs"])):
            self.net.train()
            perm = tr[rng.permutation(len(tr))]
            for a in range(0, len(perm), 512):
                b = perm[a:a + 512]
                loss = torch.nn.functional.mse_loss(self.net(X[b]), X[b])
                opt.zero_grad()
                loss.backward()
                opt.step()
            self.net.eval()
            with torch.no_grad():
                v = float(torch.nn.functional.mse_loss(self.net(X[va]), X[va]))
            self.epochs_run = ep + 1
            if v < best - 1e-7:
                best, bad = v, 0
                best_state = {k: t.clone() for k, t in self.net.state_dict().items()}
            else:
                bad += 1
                if bad >= int(self.params["patience"]):
                    break
        if best_state is not None:
            self.net.load_state_dict(best_state)
        self.model = self.net
        return self

    def score(self, X_family: np.ndarray) -> np.ndarray:
        import torch
        self.net.eval()
        X = torch.from_numpy(np.asarray(X_family, dtype=np.float32) / 5.0)
        with torch.no_grad():
            return ((self.net(X) - X) ** 2).mean(1).numpy().astype(np.float64)

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "epochs_run": int(getattr(self, "epochs_run", 0)), "score": "mean squared reconstruction error", "input_scale": "distance / 5"}

    def library_versions(self) -> Dict[str, str]:
        import torch
        return {"torch": torch.__version__}
