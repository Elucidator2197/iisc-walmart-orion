"""Personalised PageRank over the typed graph of kg_v1 (ew.kg.graph): ranks the fixes and the past tickets for an alert.

Seeds (equal restart weight): the PC, its hardware model, the named issue and the PC's two most unusual detector families on the alert day. alpha = the probability of restarting at the seeds at each
step (0.3); the walk goes both ways along every edge, proportional to the edge weights (recency half-life of 90 days for the edges of a past ticket). The score of a fix node is the fix's rank score;
past tickets are ranked among those about the named issue. Only the graph built from tickets resolved before the alert day is accepted (`fit` checks the dates).
"""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.base import KGRanker


@register("kg", "pagerank")
class PageRankKG(KGRanker):
    def fit(self, graph: Any, before_date: Any) -> "PageRankKG":
        import pandas as pd
        day = pd.Timestamp(before_date)
        if pd.Timestamp(graph.day) != day:
            raise ValueError(f"the graph is for {graph.day.date()}, not {day.date()}")
        if graph.max_resolved is not None and not (graph.max_resolved < np.datetime64(day)):
            raise ValueError("the graph holds a ticket resolved on or after the alert day")
        self.graph, self.model = graph, graph
        return self

    # seeds for a batch of queries: pc index, issue index, family indices [Q, 2] (-1 none)
    def seeds(self, pc: np.ndarray, issue: np.ndarray, fam: np.ndarray) -> np.ndarray:
        g = self.graph
        Q = len(pc)
        X = np.zeros((g.n, Q))
        inp = g.inp
        for q in range(Q):
            nodes = [g.off["pc"][0] + int(pc[q]), g.off["issue"][0] + int(issue[q])]
            m = inp.model_of[int(pc[q])]
            if m >= 0:
                nodes.append(g.off["model"][0] + int(m))
            for j in range(fam.shape[1]):
                if fam[q, j] >= 0:
                    nodes.append(g.off["family"][0] + int(fam[q, j]))
            X[nodes, q] = 1.0 / len(nodes)
        return X

    def rank_batch(self, pc: np.ndarray, issue: np.ndarray, fam: np.ndarray) -> Dict[str, np.ndarray]:
        """PageRank scores of the fix nodes [Q, fixes], the group nodes [Q, groups] and the past-ticket nodes [Q, past tickets]."""
        g = self.graph
        x = g.pagerank(self.seeds(pc, issue, fam), float(self.params["alpha"]), int(self.params["max_iter"]), float(self.params["tolerance"]))
        a, b = g.off["fix"]
        c, d = g.off["group"]
        e, f = g.off["ticket"]
        return {"fix": x[a:b].T, "group": x[c:d].T, "ticket": x[e:f].T}

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        g = self.graph
        inp = g.inp
        from ew.kg import settings as S
        r = self.rank_batch(np.array([inp.pc_ix[pc]]), np.array([S.ISSUES.index(issue)]), np.array([[-1, -1]]))
        order = np.argsort(-r["fix"][0], kind="stable")[:k]
        return [inp.classes[j] for j in order]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "walk": "both directions, proportional to edge weights", "seeds": "PC, hardware model, named issue, the PC's top 2 unusual detector families (equal weight)",
                "weights": "0.5 ** (age / half_life_days) for edges of a past ticket; 1 for the others; SIMILAR_TO: cosine x recency", "edge_types": 10}

    def library_versions(self) -> Dict[str, str]:
        import scipy
        return {"numpy": np.__version__, "scipy": scipy.__version__}
