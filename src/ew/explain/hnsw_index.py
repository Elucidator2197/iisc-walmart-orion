"""The HNSW index study (PLAN 8.4, contest vectordb), run in process with hnswlib (AG6 decision 3).

A job builds an hnswlib index (cosine) of the embeddings of the fold's index tickets with the setting's M and ef_construction, answers the fold's query
tickets with the setting's search ef, and measures Recall@10 (and @1, 3, 5) against exact cosine search over the same vectors (ties count as hits), p95 and
mean query time (one query at a time, one thread), build time, and the size of the index (an estimate from the number of points, the vector bytes and the
links, because the index is not written to disk). Quantization `scalar_int8` is emulated: every dimension is rounded to 256 levels between its minimum and
maximum over the index vectors before indexing (hnswlib has no quantizer), and the row says so. The Qdrant server entry is "not measured": there is no
server in this environment, and the embedded Qdrant mode answers by exact search and ignores the index settings (OQ-48), so its recall is not reported.
hnswlib is pinned in requirements.txt but not installed here (OQ-51): the jobs are then written as skipped. AG8 decision 5: which library runs the study is checked by
ew.explain.index_library (hnswlib first; faiss-cpu is acceptable but has no branch here because it is not installed either, so the study stays "not measured" and
says so). Settings: configs/contests/vectordb.yaml.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.contest.candidate import Candidate
from ew.explain.embed import EmbeddingStore
from ew.explain.vector import exact_topk

NOT_MEASURED = ("not measured: no Qdrant server in this environment, and the embedded Qdrant mode answers every query by exact search and ignores the HNSW and "
                "quantization settings (OQ-48)")


def int8_round(x: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> np.ndarray:
    """Round every dimension to 256 levels between lo and hi (scalar int8 quantization, applied and undone)."""
    span = np.maximum(hi - lo, 1e-12)
    q = np.rint((np.clip(x, lo, hi) - lo) / span * 255.0)
    return (lo + q * span / 255.0).astype("float32")


class HNSWCandidate(Candidate):
    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any], store: Optional[EmbeddingStore] = None):
        super().__init__(name=name, family="hnsw", simplicity_rank=simplicity_rank, requires=("hnswlib",))
        self.cfg, self.v = cfg, cfg["vector"]
        self.store = store or EmbeddingStore(cfg["embeddings"])

    def _vectors(self, table: pd.DataFrame) -> np.ndarray:
        emb, found = self.store.lookup(table["number"].tolist())
        if not found.all():
            raise ValueError(f"{int((~found).sum())} of {len(found)} tickets have no embedding; the vector contest uses the saved embeddings only")
        return emb.astype("float32")

    def fit_score(self, train, valid, params, seed):
        import hnswlib
        k = int(self.v["top_k"])
        pool, qv = self._vectors(train), self._vectors(valid)
        truth_idx, truth_sc = exact_topk(qv, pool, k)
        data = pool
        if params.get("quantization") == "scalar_int8":
            lo, hi = pool.min(axis=0), pool.max(axis=0)
            data = int8_round(pool, lo, hi)
        index = hnswlib.Index(space="cosine", dim=int(pool.shape[1]))
        t0 = time.perf_counter()
        index.init_index(max_elements=len(data), ef_construction=int(params["ef_construct"]), M=int(params["m"]), random_seed=int(seed))
        index.set_num_threads(1)
        index.add_items(data, np.arange(len(data)))
        build_s = time.perf_counter() - t0
        ef = int(params["search_ef"]) if params.get("search_ef") else int(self.v["hnswlib_default_search_ef"])
        index.set_ef(max(ef, k))
        times, hits = [], []
        kk = min(k, len(data))
        for i in range(len(qv)):
            t = time.perf_counter()
            labels, dist = index.knn_query(qv[i:i + 1], k=kk)
            times.append((time.perf_counter() - t) * 1000.0)
            sc = 1.0 - dist[0]
            hits.append([(sc[:j] >= truth_sc[i, j - 1] - 1e-5).sum() / j if len(sc) >= j else 0.0 for j in (1, 3, 5, k)])
        hits = np.array(hits)
        dim = int(pool.shape[1])
        vec_bytes = len(data) * dim * (1 if params.get("quantization") == "scalar_int8" else 4)
        m = {"recall_at_1": float(hits[:, 0].mean()), "recall_at_3": float(hits[:, 1].mean()), "recall_at_5": float(hits[:, 2].mean()),
             "recall_at_10": float(hits[:, 3].mean()), "p95_query_ms": float(np.percentile(times, 95)), "mean_query_ms": float(np.mean(times)),
             "build_seconds": build_s, "index_points": int(len(data)), "queries": int(len(qv)), "search_ef_used": max(ef, k),
             "index_size_bytes_estimate": int(vec_bytes + len(data) * (2 * int(params["m"]) * 4 + 12)),
             "size_note": "estimate: vector bytes + level-0 links + ids; the index is not written to disk",
             "quantization_note": "emulated: 256 levels per dimension before indexing" if params.get("quantization") == "scalar_int8" else "none",
             "index_used": "hnswlib", "hnswlib_version": getattr(hnswlib, "__version__", "?")}
        preds = pd.DataFrame({"pc_key": [f"q{i}" for i in range(len(qv))], "ref_day": pd.to_datetime(valid["opened_at"]).dt.strftime("%Y-%m-%d").to_numpy(),
                              "label": 1, "score": hits[:, 3]})
        return preds, m, {**params, "space": "cosine", "top_k": k, "random_seed": int(seed), "num_threads": 1}


class QdrantServerCandidate(Candidate):
    """The Qdrant server result: never measured here; the job is stored as skipped with the reason."""

    def __init__(self, name: str, simplicity_rank: int, cfg: Dict[str, Any]):
        super().__init__(name=name, family="qdrant_server", simplicity_rank=simplicity_rank, requires=())

    def unavailable(self) -> list:
        return [NOT_MEASURED]

    def fit_score(self, train, valid, params, seed):
        raise RuntimeError(NOT_MEASURED)


def make_vector_candidates(cfg: Dict[str, Any]) -> Dict[str, Candidate]:
    out: Dict[str, Candidate] = {}
    for c in cfg["candidates"]:
        out[c["name"]] = (QdrantServerCandidate if c["family"] == "qdrant_server" else HNSWCandidate)(c["name"], int(c["simplicity_rank"]), cfg)
    return out
