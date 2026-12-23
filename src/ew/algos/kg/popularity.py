"""Baselines B1 and B2 of kg_v2.

B1 (issue popularity): the labels (fix class, fix type or team) of the past tickets about the issue, most common first.
B2 (issue + hardware model popularity): the same among the past tickets of the issue on the PC's hardware model; the issue's counts below `min_tickets` such tickets with a known label.
Both read a DayContext (ew.kg_v2.context): only tickets resolved before the alert day. Ties are broken by the issue's counts, then by the label order."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.base import KGRanker


class _Day(KGRanker):
    def fit(self, graph: Any, before_date: Any) -> "_Day":
        import pandas as pd
        day = pd.Timestamp(before_date)
        if pd.Timestamp(graph.day) != day:
            raise ValueError(f"the context is for {graph.day.date()}, not {day.date()}")
        if graph.max_resolved is not None and not (graph.max_resolved < np.datetime64(day)):
            raise ValueError("the context holds a ticket resolved on or after the alert day")
        self.ctx, self.model = graph, graph
        return self

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        from ew.kg_v2 import settings as S
        q = self.ctx.single(pc, S.ISSUES.index(issue))
        order = np.argsort(-self.score(q), axis=1, kind="stable")[0, :k]
        return [self.ctx.classes[j] for j in order]


@register("kg", "popularity")
class Popularity(_Day):
    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        c = self.ctx
        return c.issue_counts[q["issue"]] + 1e-9 * np.arange(c.n_labels)[::-1][None, :]

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "counts": "labels of the past tickets about the issue (resolved before the alert day)", "ties": "label order"}


@register("kg", "popularity_model")
class PopularityModel(_Day):
    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        c = self.ctx
        mn = int(self.params["min_tickets"])
        base = c.issue_counts[q["issue"]]
        out = base.copy().astype(float)
        tie = 1e-6 * base / np.maximum(base.sum(1, keepdims=True), 1) + 1e-9 * np.arange(c.n_labels)[::-1][None, :]
        used = np.zeros(len(out), dtype=bool)
        for k in range(len(out)):
            cnt = c.model_counts(int(q["issue"][k]), int(q["model"][k]))
            if cnt is not None and cnt.sum() >= mn:
                out[k], used[k] = cnt, True
        self.used_model = used
        return out + tie

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "counts": "labels of the past tickets about the issue on the PC's hardware model; the issue's counts when fewer than min_tickets", "ties": "the issue's counts, then label order"}
