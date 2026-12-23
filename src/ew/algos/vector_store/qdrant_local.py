"""Qdrant in local embedded mode (qdrant-client with a folder path, no server): exact cosine search with a payload filter on the day a ticket was resolved (kg_v1)."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from ew.algos import register
from ew.algos.base import VectorStore

COLLECTION = "tickets"


@register("vector_store", "qdrant_local")
class QdrantLocal(VectorStore):
    def fit(self, vectors: np.ndarray, ids: np.ndarray, payload: Optional[dict] = None) -> "QdrantLocal":
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, PointStruct, VectorParams
        path = Path(self.params["path"])
        if path.exists():
            shutil.rmtree(path)
        self.path = path
        self.client = QdrantClient(path=str(path))
        self.client.create_collection(COLLECTION, vectors_config=VectorParams(size=int(vectors.shape[1]), distance=Distance.COSINE))
        payload = {k: np.asarray(x) for k, x in (payload or {}).items()}
        n, batch = len(vectors), 4000
        for a in range(0, n, batch):
            b = min(n, a + batch)
            pts = [PointStruct(id=int(ids[j]), vector=vectors[j].tolist(), payload={k: float(x[j]) for k, x in payload.items()}) for j in range(a, b)]
            self.client.upsert(COLLECTION, points=pts, wait=True)
        self.model = self.client
        return self

    def attach(self, path) -> "QdrantLocal":
        """Open a collection built earlier (no rebuild)."""
        from qdrant_client import QdrantClient
        self.path = Path(path)
        self.client = QdrantClient(path=str(self.path))
        self.model = self.client
        return self

    def search(self, queries: np.ndarray, k: int, before_day: Optional[float] = None) -> tuple:
        from qdrant_client.models import FieldCondition, Filter, Range
        flt = None if before_day is None else Filter(must=[FieldCondition(key="day", range=Range(lt=float(before_day)))])
        ids = np.full((len(queries), k), -1, dtype=np.int64)
        sc = np.full((len(queries), k), -1.0, dtype=np.float32)
        for a in range(len(queries)):
            r = self.client.query_points(COLLECTION, query=queries[a].tolist(), limit=k, query_filter=flt, with_payload=False).points
            for j, p in enumerate(r):
                ids[a, j], sc[a, j] = p.id, p.score
        return ids, sc

    def size_on_disk(self) -> int:
        self.client.close()
        n = sum(f.stat().st_size for f in self.path.rglob("*") if f.is_file())
        from qdrant_client import QdrantClient
        self.client = QdrantClient(path=str(self.path))
        return n

    def library_versions(self) -> Dict[str, str]:
        import qdrant_client
        return {"qdrant_client": getattr(qdrant_client, "__version__", "1.12.1")}
