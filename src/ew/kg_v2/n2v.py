"""node2vec embeddings of the kg_v2 graphs (G3). Reads results/kg_v2/n2v/graph_<label>_<day>.npz (the row-stochastic walk matrix of the graph of that alert day, written by `python -m ew.kg_v2 graphs`),
runs `num_walks` weighted random walks of `walk_length` nodes from every node with an edge (p = q = 1: the next node is drawn along the edge weights, in both directions), trains skip-gram with negative
sampling (gensim Word2Vec) and writes emb_<label>_<day>.npy [nodes, dimensions]. Runs in its own process (no torch, FAISS or numba loaded); the walk files are deleted afterwards. The seed is fixed but the skip-gram training uses 6 threads, so the embedding is not bit-for-bit repeatable."""

from __future__ import annotations

import time
from typing import List

import numpy as np

from ew import algos
from ew.kg_v2 import settings as S


def walks(indptr: np.ndarray, indices: np.ndarray, data: np.ndarray, num_walks: int, length: int, seed: int) -> np.ndarray:
    n = len(indptr) - 1
    deg = np.diff(indptr)
    starts = np.flatnonzero(deg > 0)
    cs = np.cumsum(data.astype(np.float64))
    rng = np.random.RandomState(seed)
    out = []
    for _ in range(num_walks):
        cur = rng.permutation(starts)
        w = np.empty((len(cur), length), dtype=np.int32)
        w[:, 0] = cur
        for j in range(1, length):
            s, e = indptr[cur], indptr[cur + 1]
            base = np.where(s > 0, cs[np.maximum(s - 1, 0)], 0.0)
            total = cs[e - 1] - base
            pos = np.minimum(np.searchsorted(cs, base + rng.random_sample(len(cur)) * total, side="right"), e - 1)
            cur = indices[pos]
            w[:, j] = cur
        out.append(w)
    return np.concatenate(out)


class Sentences:
    def __init__(self, W: np.ndarray):
        self.W = W

    def __iter__(self):
        for row in self.W:
            yield [str(x) for x in row]


def embed(path, params, seed: int = 0, workers: int = 6, log=S.log) -> np.ndarray:
    from gensim.models import Word2Vec
    z = np.load(path)
    t0 = time.time()
    W = walks(z["indptr"], z["indices"], z["data"], int(params["num_walks"]), int(params["walk_length"]), seed)
    log(f"  {path.name}: {len(W):,} walks of {W.shape[1]} nodes in {time.time() - t0:.0f} s")
    m = Word2Vec(sentences=Sentences(W), vector_size=int(params["dimensions"]), window=int(params["window"]), min_count=int(params["min_count"]), sg=1, negative=int(params["negative"]),
                 epochs=int(params["epochs"]), workers=workers, seed=seed, hashfxn=lambda s: int(s))
    n = int(z["n"])
    E = np.zeros((n, int(params["dimensions"])), dtype=np.float32)
    for k in m.wv.index_to_key:
        E[int(k)] = m.wv[k]
    log(f"  {path.name}: embedded {len(m.wv.index_to_key):,} of {n:,} nodes in {time.time() - t0:.0f} s")
    return E


def run(only: List[str] = None, workers: int = 6, log=S.log):
    S.check_disk("node2vec")
    params = algos.resolve_params("kg", "node2vec", "default")
    d = S.sub("n2v")
    files = sorted(d.glob("graph_*.npz"))
    log(f"node2vec: {len(files)} graphs, {params['num_walks']} walks of {params['walk_length']} nodes per node, {params['dimensions']} dimensions, window {params['window']}, {params['epochs']} epochs; free disk {S.free_gb():.1f} GB")
    t0 = time.time()
    for f in files:
        if only and not any(o in f.name for o in only):
            continue
        E = embed(f, params, S.SEED, workers, log)
        np.save(d / f.name.replace("graph_", "emb_").replace(".npz", ".npy"), E)
        f.unlink()
    log(f"node2vec done in {time.time() - t0:.0f} s")
