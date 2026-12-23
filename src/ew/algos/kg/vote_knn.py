"""Baseline B4 of kg_v2: vote of the `k` most similar past tickets (FAISS).

The query vector is the mean of the PC's own past ticket vectors (any ticket resolved before the alert day) when it has any, else the centroid of the issue's incident groups weighted by their tickets on the
PC's hardware model (kg_v1). The `k` nearest past tickets about the issue (resolved before the alert day, taken among the `depth` nearest) vote for their label, weighted by cosine; tickets with an unknown
label do not vote. Ties: the issue's counts."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.kg.popularity import _Day


@register("kg", "vote_knn")
class VoteKNN(_Day):
    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        c = self.ctx
        k = int(self.params["k"])
        out = np.zeros((len(q["issue"]), c.n_labels))
        base = c.issue_counts[q["issue"]]
        near = c.neighbours(q["qvec"], q["issue"], int(self.params["depth"]), k)          # [Q, k] rows of c.pt (-1 none), cosines [Q, k]
        for i in range(len(out)):
            for r, s in zip(near[0][i], near[1][i]):
                if r >= 0 and c.lab[r] >= 0:
                    out[i, c.lab[r]] += max(float(s), 0.0)
        return out + 1e-6 * base / np.maximum(base.sum(1, keepdims=True), 1) + 1e-9 * np.arange(c.n_labels)[::-1][None, :]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "store": "FAISS IndexFlatIP (exact), MiniLM vectors of the full ticket text", "weights": "cosine", "ties": "the issue's counts"}

    def library_versions(self) -> Dict[str, str]:
        import faiss
        return {"faiss-cpu": faiss.__version__}
