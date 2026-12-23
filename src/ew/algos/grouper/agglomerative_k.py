"""Agglomerative clustering of normalised vectors on cosine distance into a fixed number of clusters (linkage average, complete or Ward): the fix types of kg_v2. A cluster is its members' mean vector (normalised);
a new vector joins the nearest centroid by cosine (every vector gets a cluster)."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.base import Grouper


@register("grouper", "agglomerative_k")
class AgglomerativeK(Grouper):
    def fit(self, vectors: np.ndarray) -> "AgglomerativeK":
        from sklearn.cluster import AgglomerativeClustering
        v = np.asarray(vectors, dtype=np.float32)
        k = int(self.params["n_clusters"])
        if len(v) <= k:
            self.labels_ = np.arange(len(v))
        else:
            lk = self.params["linkage"]
            metric = "euclidean" if lk == "ward" else self.params["metric"]          # Ward needs Euclidean distance; on vectors of length 1 it is a monotone function of the cosine distance
            self.model = AgglomerativeClustering(n_clusters=k, metric=metric, linkage=lk)
            self.labels_ = self.model.fit_predict(v)
        k_ = int(self.labels_.max()) + 1 if len(v) else 0
        c = np.zeros((k_, v.shape[1] if len(v) else 384), dtype=np.float32)
        np.add.at(c, self.labels_, v)
        self.centroids = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-12)
        self.sizes = np.bincount(self.labels_, minlength=k_) if len(v) else np.zeros(0, int)
        return self

    def assign(self, vectors: np.ndarray) -> tuple:
        v = np.asarray(vectors, dtype=np.float32)
        if len(self.centroids) == 0 or len(v) == 0:
            return np.full(len(v), -1, dtype=int), np.zeros(len(v), dtype=np.float32)
        sim = v @ self.centroids.T
        g = sim.argmax(1)
        return g, sim[np.arange(len(v)), g]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "clusters": int(len(getattr(self, "centroids", [])))}

    def library_versions(self) -> Dict[str, str]:
        import sklearn
        return {"scikit-learn": sklearn.__version__}
