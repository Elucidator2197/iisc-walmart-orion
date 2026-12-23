"""G3 of kg_v2: node2vec embeddings of the typed graph, then rank the label nodes (fix classes, fix types or teams) by cosine to the alert's PC and issue nodes.

Walks: `num_walks` per node, `walk_length` nodes, second-order bias p = q = 1 (so the walk is a first-order random walk along the edge weights, in both directions); skip-gram with negative sampling
(gensim Word2Vec): `dimensions`, `window`, `epochs`, `negative`, one worker, fixed seed. The embedding of a graph is computed by ew.kg_v2.n2v (one embedding per alert day and graph, from the tickets resolved
before that day only). The query vector is the sum of the unit vectors of the PC node and the issue node; the score is the cosine to each label node."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.base import KGRanker


@register("kg", "node2vec")
class Node2Vec(KGRanker):
    def fit(self, graph: Any, before_date: Any) -> "Node2Vec":
        import pandas as pd
        day = pd.Timestamp(before_date)
        if pd.Timestamp(graph.day) != day:
            raise ValueError(f"the context is for {graph.day.date()}, not {day.date()}")
        if graph.graph.max_resolved is not None and not (graph.graph.max_resolved < np.datetime64(day)):
            raise ValueError("the graph holds a ticket resolved on or after the alert day")
        if graph.emb is None or graph.emb.shape[0] != graph.graph.n:
            raise ValueError("no node2vec embedding for this graph")
        self.ctx, self.model = graph, graph.emb
        return self

    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        c = self.ctx
        g, E = c.graph, c.emb
        En = E / np.maximum(np.linalg.norm(E, axis=1, keepdims=True), 1e-12)
        v = En[g.off["pc"][0] + q["pc"]] + En[g.off["issue"][0] + q["issue"]]
        a, b = g.off[c.readout]
        return v @ En[a:b].T / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        from ew.kg_v2 import settings as S
        q = self.ctx.single(pc, S.ISSUES.index(issue))
        names = self.ctx.classes if self.ctx.readout == "fix" else self.ctx.graph.inp.teams
        return [names[j] for j in np.argsort(-self.score(q), axis=1, kind="stable")[0, :k]]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "walk": "weighted first-order walk along the edge weights, both directions (p = q = 1)", "query": "unit vector of the PC node + unit vector of the issue node", "score": "cosine to the label node"}

    def library_versions(self) -> Dict[str, str]:
        import gensim
        return {"gensim": gensim.__version__, "numpy": np.__version__}
