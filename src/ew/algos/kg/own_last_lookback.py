"""B3 of compare_v1: the PC's own last label (fix type or team) for this issue, with a look-back window.

Among the past tickets (resolved before the alert day) of the PC about the issue with a known label, the most recently resolved one gives the first choice, if it was resolved within `lookback_days` days
before the alert day (None = no limit); the other places, and every PC without such a ticket, follow B2 (issue + hardware model popularity, `min_tickets`)."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np

from ew.algos import register
from ew.algos.kg.popularity import PopularityModel


@register("kg", "own_last_lookback")
class OwnLastLookback(PopularityModel):
    def score(self, q: Dict[str, np.ndarray]) -> np.ndarray:
        out = super().score(q)
        c = self.ctx
        lb = self.params.get("lookback_days")
        has = np.zeros(len(out), dtype=bool)
        for k in range(len(out)):
            lab, when = c.own_last_dated(int(q["pc"][k]), int(q["issue"][k]))
            if lab >= 0 and (lb is None or (np.datetime64(c.day) - when) <= np.timedelta64(int(lb), "D")):
                out[k, lab] += 1e6
                has[k] = True
        self.has_own = has
        return out

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "first_choice": "label of the PC's most recently resolved past ticket about the issue with a known label, within the look-back", "then": "B2 (issue + hardware model popularity)"}
