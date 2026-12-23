"""Agglomerative clustering of normalised ticket vectors on cosine distance (average linkage, distance threshold): the incident groups of kg_v1. A group is its members' mean vector (normalised);
a new vector joins the nearest centroid if its cosine distance (1 - cosine) is within the threshold, else it has no group (-1)."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.base import Grouper


@register("grouper", "agglomerative")
class Agglomerative(Grouper):
    def fit(self, vectors: np.ndarray) -> "Agglomerative":
        from sklearn.cluster import AgglomerativeClustering
        v = np.asarray(vectors, dtype=np.float32)
        thr = float(self.params["distance_threshold"])
        if len(v) < 2:
            self.labels_ = np.zeros(len(v), dtype=int)
        else:
            self.model = AgglomerativeClustering(n_clusters=None, distance_threshold=thr, metric=self.params["metric"], linkage=self.params["linkage"])
            self.labels_ = self.model.fit_predict(v)
        k = int(self.labels_.max()) + 1 if len(v) else 0
        c = np.zeros((k, v.shape[1] if len(v) else 384), dtype=np.float32)
        np.add.at(c, self.labels_, v)
        n = np.linalg.norm(c, axis=1, keepdims=True)
        self.centroids = c / np.maximum(n, 1e-12)
        self.sizes = np.bincount(self.labels_, minlength=k) if len(v) else np.zeros(0, int)
        return self

    def assign(self, vectors: np.ndarray) -> tuple:
        v = np.asarray(vectors, dtype=np.float32)
        if len(self.centroids) == 0 or len(v) == 0:
            return np.full(len(v), -1, dtype=int), np.zeros(len(v), dtype=np.float32)
        sim = v @ self.centroids.T
        g = sim.argmax(1)
        s = sim[np.arange(len(v)), g]
        thr = float(self.params["distance_threshold"])
        return np.where(1.0 - s <= thr, g, -1), s

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "groups": int(len(getattr(self, "centroids", [])))}

    def library_versions(self) -> Dict[str, str]:
        import sklearn
        return {"scikit-learn": sklearn.__version__}
