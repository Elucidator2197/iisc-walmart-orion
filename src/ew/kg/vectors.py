"""The vector database part of kg_v1: two local exact stores on the same vectors (FAISS IndexFlatIP, Qdrant local embedded), their comparison (size on disk, build time, query time for 1,000
queries, same top 10 for 100 queries), and the query vector of an alert (v5)."""

from __future__ import annotations

import json
import shutil
import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.kg import embed as EM
from ew.kg import settings as S

DAY0 = pd.Timestamp("2026-01-01")


def day_number(ts) -> float:
    return (pd.Timestamp(ts) - DAY0).total_seconds() / 86400.0


def load_vectors():
    return np.load(EM.vdir() / "vectors_full.npy"), pd.read_parquet(EM.vdir() / "vector_index_full.parquet")


def build_stores(V: np.ndarray, vi: pd.DataFrame, log=S.log):
    ids = np.arange(len(vi), dtype=np.int64)
    pay = {"day": vi["day"].to_numpy(float)}
    out = {}
    t = time.time()
    f = algos.build("vector_store", "faiss_flat", None, S.SEED).fit(V, ids, pay)
    out["faiss_flat"] = (f, time.time() - t)
    t = time.time()
    spec = algos.resolve_params("vector_store", "qdrant_local", "default")
    spec["path"] = str(S.sub("vectors") / "qdrant_store")
    q = algos.build("vector_store", "qdrant_local", spec, S.SEED).fit(V, ids, pay)
    out["qdrant_local"] = (q, time.time() - t)
    return out


def compare(V: np.ndarray, vi: pd.DataFrame, log=S.log) -> pd.DataFrame:
    """Size on disk, build time, query time for 1,000 queries, and agreement of the top 10 on 100 queries (unfiltered and filtered to tickets resolved before 22 Aug)."""
    stores = build_stores(V, vi, log)
    rng = np.random.RandomState(S.SEED)
    qi = rng.choice(len(V), 1000, replace=False)
    Q = V[qi]
    f, fb = stores["faiss_flat"]
    q, qb = stores["qdrant_local"]
    fpath = S.sub("vectors") / "faiss_flat.index"
    f_size = f.save(fpath)
    q_size = q.size_on_disk()
    rows = []
    res = {}
    for name, st, build in (("faiss_flat", f, fb), ("qdrant_local", q, qb)):
        t = time.time()
        res[name] = st.search(Q, 10)
        qt = time.time() - t
        t = time.time()
        res[name + "_f"] = st.search(Q[:100], 10, before_day=day_number("2026-08-22"))
        ft = time.time() - t
        rows.append({"store": name, "tickets_stored": len(V), "vector_size": V.shape[1], "size_on_disk_mb": (f_size if name == "faiss_flat" else q_size) / 1e6, "build_seconds": build,
                     "seconds_for_1000_queries_top10": qt, "ms_per_query": qt / 1000 * 1000, "seconds_for_100_filtered_queries_top10": ft})
    a, b = res["faiss_flat"], res["qdrant_local"]
    same_set = np.mean([set(a[0][j]) == set(b[0][j]) for j in range(100)])
    same_order = np.mean([(a[0][j] == b[0][j]).all() for j in range(100)])
    max_diff = float(np.abs(a[1][:100] - b[1][:100]).max())
    af, bf = res["faiss_flat_f"], res["qdrant_local_f"]
    same_set_f = np.mean([set(af[0][j]) == set(bf[0][j]) for j in range(100)])
    for r in rows:
        r["queries_with_same_top10_set_of_100"] = int(round(same_set * 100))
        r["queries_with_same_top10_in_same_order_of_100"] = int(round(same_order * 100))
        r["largest_cosine_difference"] = max_diff
        r["filtered_queries_with_same_top10_set_of_100"] = int(round(same_set_f * 100))
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "vector_stores_comparison.csv", index=False)
    log("vector stores: " + df.to_string(index=False))
    return df


def stores_for_use(V: np.ndarray, vi: pd.DataFrame):
    """The two stores, built (used by the alert retrieval)."""
    return {k: v[0] for k, v in build_stores(V, vi).items()}


def open_stores(V: np.ndarray, vi: pd.DataFrame) -> Dict[str, Any]:
    """FAISS rebuilt in memory (a second) and the Qdrant collection built by `compare` opened from its folder."""
    ids = np.arange(len(vi), dtype=np.int64)
    pay = {"day": vi["day"].to_numpy(float)}
    f = algos.build("vector_store", "faiss_flat", None, S.SEED).fit(V, ids, pay)
    spec = algos.resolve_params("vector_store", "qdrant_local", "default")
    spec["path"] = str(S.sub("vectors") / "qdrant_store")
    q = algos.build("vector_store", "qdrant_local", spec, S.SEED).attach(spec["path"])
    return {"faiss_flat": f, "qdrant_local": q}
