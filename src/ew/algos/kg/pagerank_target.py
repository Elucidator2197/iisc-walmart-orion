"""G1 and G2 of kg_v2: personalised PageRank over the typed graph (as kg_v1), reading the label nodes of the target.

G1 (`pagerank_g1`): seeds = the PC, its hardware model, the named issue and the PC's 2 most unusual detector families of mixed_v2 (equal restart weight), alpha 0.3, both directions, recency half-life 90
days. The output is the PageRank score of the label nodes: the 'fix' block (11 resolution classes or fix types) or the 'team' block (readout set by the target).
G2 (`pagerank_shap`): the same, for alerts of the DIRECT architecture, with the 2 detector families with the largest summed SHAP push of the alert's A4 model (explain_v1, step 19b) as the family seeds
instead of mixed's unusual families; a query with no SHAP row keeps the unusual families. Mixed alerts keep their own families (so G2 = G1 for them)."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.kg.pagerank import PageRankKG


class _PR(PageRankKG):
    def fit(self, graph: Any, before_date: Any) -> "_PR":
        super().fit(graph.graph, before_date)
        self.ctx = graph
        return self

    def families(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        return q["fam"]

    def blocks(self, q: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        """PageRank scores of the 'fix' nodes (the target's labels in the graph) and of the 'team' nodes for a batch of queries."""
        g = self.graph
        x = g.pagerank(self.seeds(q["pc"], q["issue"], self.families(q)), float(self.params["alpha"]), int(self.params["max_iter"]), float(self.params["tolerance"]))
        return {b: x[g.off[b][0]:g.off[b][1]].T for b in ("fix", "team")}

    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        return self.blocks(q)[self.ctx.readout]

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        from ew.kg_v2 import settings as S
        q = self.ctx.single(pc, S.ISSUES.index(issue))
        q["fam"] = np.array([[-1, -1]])
        names = self.ctx.classes if self.ctx.readout == "fix" else self.graph.inp.teams
        return [names[j] for j in np.argsort(-self.score(q), axis=1, kind="stable")[0, :k]]


@register("kg", "pagerank_g1")
class PageRankG1(_PR):
    pass


@register("kg", "pagerank_shap")
class PageRankSHAP(_PR):
    def families(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        if "fam_shap" not in q:
            return q["fam"]
        return np.where(q["has_shap"][:, None], q["fam_shap"], q["fam"])

    def resolved_params(self) -> Dict[str, Any]:
        return {**super().resolved_params(), "family_seeds": "the 2 families with the largest summed SHAP push of the alert (direct A4, explain_v1); unusual families of mixed_v2 where there is no SHAP row"}
