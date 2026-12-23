"""Fix method 3: the graph's nearest cases by shared factors and symptoms (Jaccard), k 5, 15, 30 (plan 9.6, 9.7).

A case is represented by the factors it shares with the graph (model, OS, drivers, apps) and its symptoms (percentile `symptom_percentile` of the graph).
The k training cases with the highest Jaccard similarity to the alerted PC vote for their fix. One factor type can be switched off (drop_factor: model, os,
drv, app, sym) to see what it adds. Returns the class vote shares and the retrieved cases. Ties go to the earlier training ticket.
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np

from ew.explain.kg.context import KGData


def represent(factors: List[frozenset], symptoms: List[frozenset], drop: str) -> List[frozenset]:
    out = []
    for f, s in zip(factors, symptoms):
        items = set() if drop == "sym" else {f"sym:{x}" for x in s}
        items |= {x for x in f if not (drop != "none" and x.startswith(drop + ":"))}
        out.append(frozenset(items))
    return out


def jaccard_matrix(query: List[frozenset], pool: List[frozenset]) -> np.ndarray:
    """[n_query, n_pool] Jaccard similarities through a sparse item-by-set incidence matrix."""
    from scipy.sparse import csr_matrix
    vocab = {}
    for s in list(query) + list(pool):
        for x in s:
            vocab.setdefault(x, len(vocab))

    def inc(sets):
        rows, cols = [], []
        for i, s in enumerate(sets):
            for x in s:
                rows.append(i)
                cols.append(vocab[x])
        return csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(sets), max(1, len(vocab))))
    q, p = inc(query), inc(pool)
    inter = (q @ p.T).toarray()
    union = np.asarray(q.sum(axis=1)) + np.asarray(p.sum(axis=1)).T - inter
    return np.divide(inter, union, out=np.zeros_like(inter), where=union > 0)


def vote(sim: np.ndarray, labels: np.ndarray, classes: List[str], k: int) -> Tuple[np.ndarray, np.ndarray]:
    """(class vote shares [n, c] with the training prior as a tiny tie-breaker, retrieved case positions [n, k])."""
    k = min(k, sim.shape[1])
    order = np.argsort(-sim, axis=1, kind="stable")[:, :k]
    idx = {c: j for j, c in enumerate(classes)}
    out = np.zeros((sim.shape[0], len(classes)))
    for i in range(sim.shape[0]):
        for t in order[i]:
            if labels[t] in idx:
                out[i, idx[labels[t]]] += 1
    out /= max(k, 1)
    return out, order


def scores(ctx: KGData, k: int, drop_factor: str, percentile: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(class scores, retrieved positions, the training labels they index) for the validation tickets."""
    known = (ctx.train_cases["fix_class"] != "").to_numpy()
    pool_idx = np.flatnonzero(known)
    pool = represent([ctx.factors_train[i] for i in pool_idx], [ctx.sym_train(percentile)[i] for i in pool_idx], drop_factor)
    query = represent(ctx.factors_valid, ctx.sym_valid(percentile), drop_factor)
    sim = jaccard_matrix(query, pool)
    labels = ctx.train_cases["fix_class"].to_numpy()[pool_idx]
    proba, order = vote(sim, labels, ctx.classes, k)
    proba = proba + 1e-6 * ctx.prior()[None, :]
    return proba, order, labels
