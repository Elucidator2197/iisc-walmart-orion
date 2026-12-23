"""FAISS IndexFlatIP on normalised vectors: exact search by inner product = cosine (kg_v1). In memory; saved as one index file."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from ew.algos import register
from ew.algos.base import VectorStore


@register("vector_store", "faiss_flat")
class FaissFlat(VectorStore):
    def fit(self, vectors: np.ndarray, ids: np.ndarray, payload: Optional[dict] = None) -> "FaissFlat":
        import faiss
        faiss.omp_set_num_threads(1)                    # one thread: FAISS's OpenMP runtime clashes with the one of torch / numba in the same process (segmentation fault on macOS)
        v = np.ascontiguousarray(vectors, dtype=np.float32)
        self.ids = np.asarray(ids, dtype=np.int64)
        self.payload = {k: np.asarray(x) for k, x in (payload or {}).items()}
        self.index = faiss.IndexFlatIP(v.shape[1])
        self.index.add(v)
        self.model = self.index
        return self

    def search(self, queries: np.ndarray, k: int, before_day: Optional[float] = None) -> tuple:
        import faiss
        q = np.ascontiguousarray(queries, dtype=np.float32)
        if before_day is None:
            s, i = self.index.search(q, k)
        else:
            allowed = np.flatnonzero(self.payload["day"] < before_day).astype(np.int64)
            params = faiss.SearchParameters(sel=faiss.IDSelectorBatch(allowed))
            s, i = self.index.search(q, k, params=params)
        out = np.where(i >= 0, self.ids[np.where(i >= 0, i, 0)], -1)
        return out, np.where(i >= 0, s, -1.0)

    def save(self, path: Path) -> int:
        import faiss
        faiss.write_index(self.index, str(path))
        return Path(path).stat().st_size

    def size_on_disk(self) -> int:
        return int(self.index.ntotal * self.index.d * 4)

    def library_versions(self) -> Dict[str, str]:
        import faiss
        return {"faiss": faiss.__version__}
