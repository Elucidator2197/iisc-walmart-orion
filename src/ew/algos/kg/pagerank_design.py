"""Redesigned personalised PageRank of compare_v1 (G1 of kg_v2 after step 19e).

Graph (ew.compare_v1.kgw.GraphC): nodes PC, hardware model, issue, past ticket, label (fix type), team, driver (the 100 most common), detector family. Edges RAISED (PC-ticket), ABOUT (ticket-issue),
FIXED_BY (ticket-label), HANDLED_BY (ticket-team), TICKET_MODEL (ticket-hardware model of its PC: new), SEEN_IN (issue-family), UNUSUAL_IN (PC-family, now and at each past ticket), HAS_INSTALLED (PC-driver
only). SIMILAR_TO, IN_GROUP and the PC-model link are gone. A ticket edge weighs 0.5 ** (age / half_life_days) (1 when half_life_days is None).
Seeds (relative weights, normalised to 1): the alert PC 1, the issue 1, its 2 unusual families 1 each, the hardware model `w_model`, and the PC's own past tickets about the issue (all its past tickets when it
has none about the issue) `w_hist` in total, spread equally. alpha = restart probability. The score of a label node is read from the graph of the target ('fix' or 'team' block)."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.base import KGRanker

BATCH = 400


@register("kg", "pagerank_design")
class PageRankDesign(KGRanker):
    def fit(self, graph: Any, before_date: Any) -> "PageRankDesign":
        import pandas as pd
        day = pd.Timestamp(before_date)
        if pd.Timestamp(graph.day) != day:
            raise ValueError(f"the context is for {graph.day.date()}, not {day.date()}")
        g = graph.graph
        if g is None:
            raise ValueError("no graph in the context")
        if g.max_resolved is not None and not (g.max_resolved < np.datetime64(day)):
            raise ValueError("the graph holds a ticket resolved on or after the alert day")
        self.ctx, self.model, self.graph = graph, g, g
        return self

    def seeds(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        g, c = self.graph, self.ctx
        n = len(q["issue"])
        wh, wm = float(self.params["w_hist"]), float(self.params["w_model"])
        X = np.zeros((g.n, n))
        for k in range(n):
            pc, iss = int(q["pc"][k]), int(q["issue"][k])
            w: Dict[int, float] = {g.off["pc"][0] + pc: 1.0, g.off["issue"][0] + iss: 1.0}
            m = int(q["model"][k])
            if m >= 0:
                w[g.off["model"][0] + m] = wm
            for f in q["fam"][k]:
                if f >= 0:
                    w[g.off["family"][0] + int(f)] = w.get(g.off["family"][0] + int(f), 0.0) + 1.0
            own = c.own_positions(pc, iss)
            if len(own):
                for p in own:
                    w[g.off["ticket"][0] + int(p)] = wh / len(own)
            tot = sum(w.values())
            for node, v in w.items():
                X[node, k] = v / tot
        return X

    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        g = self.graph
        a, b = g.off[self.ctx.readout]
        n = len(q["issue"])
        out = np.zeros((n, b - a), dtype=np.float32)
        for s in range(0, n, BATCH):
            sub = {k: (v[s:s + BATCH] if isinstance(v, np.ndarray) and len(v) == n else v) for k, v in q.items()}
            x = g.pagerank(self.seeds(sub), float(self.params["alpha"]), int(self.params["max_iter"]), float(self.params["tolerance"]))
            out[s:s + BATCH] = x[a:b].T
        return out

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        from ew.compare_v1 import settings as S
        q = self.ctx.single(pc, S.ISSUES.index(issue))
        q["fam"] = np.array([[-1, -1]])
        return [self.ctx.classes[j] for j in np.argsort(-self.score(q), axis=1, kind="stable")[0, :k]]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "edges": "RAISED, ABOUT, FIXED_BY, HANDLED_BY, TICKET_MODEL, SEEN_IN, UNUSUAL_IN, HAS_INSTALLED (drivers only)", "seeds": "PC 1, issue 1, 2 unusual families 1 each, model w_model, own past tickets w_hist in total"}

    def library_versions(self) -> Dict[str, str]:
        import scipy
        return {"numpy": np.__version__, "scipy": scipy.__version__}
