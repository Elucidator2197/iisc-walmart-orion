"""The vector database (PLAN 8.4): an embedded Qdrant collection of ticket embeddings, and the index study (contest vectordb).

A job builds a collection `tickets` (cosine distance, no server) from the embeddings of the tickets of the fold's index weeks, with the HNSW
settings of the setting (m, ef_construct), the quantization (none or scalar int8) and a search ef, runs the query tickets of the fold's week,
and measures: Recall@10 (and @1, 3, 5) against exact cosine search over the same vectors, p95 and mean query time, build time, the number of
points and the size of the vectors. Ties in the exact search (identical vectors) count as hits (a returned ticket scores at least the exact 10th
score). Embeddings come from the saved file by ticket number (ew.explain.embed.EmbeddingStore); only tickets with a saved embedding are used.

This module holds the data of the fold (VectorProvider), exact cosine search (the truth of the study), the embedded Qdrant collection used by the app and the
ticket helper (build_collection, query), and the decision (decide_vector). The index STUDY itself is in ew.explain.hnsw_index (hnswlib, in process): the
embedded Qdrant mode answers every query by exact search and ignores the HNSW and quantization settings, so its recall is not reported (OQ-48).
Decided by Recall@10, then p95 query time, then size. Settings: configs/contests/vectordb.yaml.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.contest import selector
from ew.contest.candidate import Candidate
from ew.contest.provider import DataProvider
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.explain.embed import EmbeddingStore

QDRANT_MODE = "local (embedded): exact search; HNSW and quantization settings are stored, not used"


def exact_topk(queries: np.ndarray, pool: np.ndarray, k: int, chunk: int = 512) -> Tuple[np.ndarray, np.ndarray]:
    """(indices [n, k], scores [n, k]) of the k most similar pool vectors by cosine (vectors are normalised), best first."""
    q, p = queries.astype("float32"), pool.astype("float32")
    q = q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)             # cosine, whatever the stored precision
    p = p / np.maximum(np.linalg.norm(p, axis=1, keepdims=True), 1e-12)
    idx = np.zeros((len(q), k), dtype=np.int64)
    sc = np.zeros((len(q), k), dtype=np.float32)
    for a in range(0, len(q), chunk):
        s = q[a:a + chunk] @ p.T
        kk = min(k, s.shape[1])
        top = np.argpartition(-s, kk - 1, axis=1)[:, :kk]
        part = np.take_along_axis(s, top, axis=1)
        order = np.argsort(-part, axis=1, kind="stable")
        idx[a:a + chunk, :kk] = np.take_along_axis(top, order, axis=1)
        sc[a:a + chunk, :kk] = np.take_along_axis(part, order, axis=1)
    return idx, sc


def build_collection(client, name: str, emb: np.ndarray, payloads: Sequence[Dict[str, Any]], params: Dict[str, Any], batch: int = 2048) -> None:
    """Create the collection (cosine) with the setting's HNSW and quantization configuration and upload the vectors."""
    from qdrant_client import models
    hnsw = models.HnswConfigDiff(m=int(params["m"]), ef_construct=int(params["ef_construct"]))
    quant = None
    if params.get("quantization") == "scalar_int8":
        quant = models.ScalarQuantization(scalar=models.ScalarQuantizationConfig(type=models.ScalarType.INT8, always_ram=True))
    client.create_collection(name, vectors_config=models.VectorParams(size=int(emb.shape[1]), distance=models.Distance.COSINE),
                             hnsw_config=hnsw, quantization_config=quant)
    client.upload_collection(name, vectors=emb.astype("float32"), payload=list(payloads), ids=list(range(len(emb))), batch_size=batch)


def query(client, name: str, vector: np.ndarray, k: int, search_ef: Optional[int], flt=None) -> List[Tuple[int, float, Dict[str, Any]]]:
    from qdrant_client import models
    sp = models.SearchParams(hnsw_ef=int(search_ef)) if search_ef else None
    hits = client.query_points(name, query=np.asarray(vector, dtype="float32"), limit=k, search_params=sp, query_filter=flt).points
    return [(h.id, float(h.score), h.payload) for h in hits]


class VectorProvider(DataProvider):
    """(index tickets, query tickets) of a fold from the saved metadata: tickets of the index weeks before the fold's week, and a sample of the fold week."""

    def __init__(self, cfg: Optional[Dict[str, Any]] = None, meta: Optional[pd.DataFrame] = None, store: Optional[EmbeddingStore] = None):
        self.cfg = cfg or config.load_contest_config("vectordb")
        self.v = self.cfg["vector"]
        self.store = store or EmbeddingStore(self.cfg["embeddings"])
        self._meta = meta

    def meta(self) -> pd.DataFrame:
        if self._meta is None:
            m = pd.read_parquet(self.store.saved_meta, columns=["number", "opened_at", "week"])
            m["number"] = m["number"].astype(str)
            self._meta = m
        return self._meta

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        FO.assert_readable([fold])
        m = self.meta()
        first = f"2026-W{int(self.v['index_first_week']):02d}"
        index = m[(m["week"] >= first) & (m["week"] < fold)]
        queries = m[m["week"] == fold]
        rng = np.random.RandomState(int(self.v["seed"]))
        nq = int(self.v["smoke"]["queries"] if scale == "smoke" else self.v["queries"])
        if scale == "smoke" and len(index) > int(self.v["smoke"]["index_max"]):
            index = index.iloc[np.sort(rng.choice(len(index), int(self.v["smoke"]["index_max"]), replace=False))]
        if len(queries) > nq:
            queries = queries.iloc[np.sort(rng.choice(len(queries), nq, replace=False))]
        index, queries = index.reset_index(drop=True), queries.reset_index(drop=True)
        index["label"], queries["label"] = 0, 1
        return index, queries

    def data_hash(self) -> str:
        """Hash of the two store build records (what the stores were built from); STEP 3C: the base class returned a fixed word."""
        from ew.cases import frame as FR
        return FR.data_identity()

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        f = self.store.saved_meta
        return sha256_str(canonical_json({"scale": scale, "vector": self.v, "embeddings": self.cfg["embeddings"]["model"],
                                          "saved_meta": sha256_file(f) if f.is_file() else "missing"}))


def decide_vector(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Highest mean Recall@10; settings within the margin of it are ordered by mean p95 query time, then by size (points x vector bytes, equal here)."""
    import json
    from ew.explain import index_library
    from ew.predictor import studies
    libs = index_library.write_check()                       # which library the study can use, saved as tables/index_library.csv (AG8 decision 5)
    table = selector.setting_table(rows, scale, rules["metric"])
    if not table:
        return studies.write_outcome(contest, scale, {"winner": None, "status": "not measured", "index_library": index_library.used_library(libs),
                                                      "reason": index_library.not_measured_reason(libs),
                                                      "rule": "highest mean Recall@10, then lowest p95 query time, then size", "settings": []})
    ok = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    t95: Dict[str, List[float]] = {}
    for r in ok.itertuples():
        sid = f"{r.candidate}|{json.dumps(json.loads(r.params_json)['setting'], sort_keys=True)}"
        t95.setdefault(sid, []).append(json.loads(r.metrics_json).get("p95_query_ms", float("nan")))
    for e in table:
        e["p95_query_ms"] = float(np.nanmean(t95.get(f"{e['candidate']}|{json.dumps(e['setting'], sort_keys=True)}", [np.nan])))
    best = max(e["mean_metric"] for e in table)
    near = [e for e in table if best - e["mean_metric"] < rules["margin"]]
    chosen = sorted(near, key=lambda e: (e["p95_query_ms"], e["simplicity_rank"]))[0]
    return studies.write_outcome(contest, scale, {
        "winner": dict(studies._brief(chosen), p95_query_ms=chosen["p95_query_ms"]), "settings_within_margin": len(near), "index_library": index_library.used_library(libs),
        "rule": "highest mean Recall@10, then lowest p95 query time, then size",
        "qdrant_server": "not measured: no Qdrant server here; the embedded Qdrant mode ignores the index settings (OQ-48)",
        "settings": [dict(studies._brief(e), p95_query_ms=e["p95_query_ms"]) for e in selector.rank(table)]})
