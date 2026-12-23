"""Baseline B3 of kg_v2: the PC's own last label (fix class, fix type or team) for this issue.

Among the past tickets (resolved before the alert day) of the PC about the issue with a known label, the most recently resolved one gives the first choice; the other places follow B2
(issue + hardware model popularity). A PC with no such ticket gets B2 as it is."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.kg.popularity import PopularityModel


@register("kg", "own_last")
class OwnLast(PopularityModel):
    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        out = super().score(q)
        c = self.ctx
        has = np.zeros(len(out), dtype=bool)
        for k in range(len(out)):
            lab = c.own_last(int(q["pc"][k]), int(q["issue"][k]))
            if lab >= 0:
                out[k, lab] += 1e6
                has[k] = True
        self.has_own = has
        return out

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "first_choice": "label of the PC's most recently resolved past ticket about the issue with a known label", "then": "B2 (issue + hardware model popularity)"}
