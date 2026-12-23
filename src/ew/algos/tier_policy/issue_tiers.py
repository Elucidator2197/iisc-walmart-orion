"""Tiers by action (tiers_v1). Tier T: the top t% of the weekly Saturday fleet list (any issue). Tier A: PCs of the top `list_pct`% of the fleet list whose named issue is an AUTO issue and that are not in tier T.
Tier R: for each rare issue the top r% of the scorable PCs by that issue's calibrated score (PCs with the issue open, and PCs already in T or A that Saturday, left out). The issues and budgets come from
configs/alert_tiers.yaml. `source` is an ew.mixed.alerts.SatSource (per validation Saturday: PC positions and calibrated scores [n, 8]); an alert is a (PC position, issue, alert-day number)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.algos import register
from ew.algos.base import TierPolicy

AD0, VAL_SAT_AD = 70, [75 + 7 * k for k in range(5)]


@register("tier_policy", "issue_tiers")
class IssueTiers(TierPolicy):
    def fit(self, config: dict) -> "IssueTiers":
        self.cfg = config
        self.model = config
        self._fleet: Dict[Any, pd.DataFrame] = {}
        return self

    def issue_index(self, names: List[str], all_issues: List[str]) -> List[int]:
        return [all_issues.index(n) for n in names]

    def fleet_list(self, source, L, n_sat, pct: float) -> pd.DataFrame:
        from ew.mixed import alerts as AL
        key = (id(source), float(pct))
        if key not in self._fleet:
            self._fleet[key] = AL.simulate(source, None, None, L, n_sat, float(pct))
        return self._fleet[key]

    def build(self, source: Any, L: pd.DataFrame = None, n_sat: np.ndarray = None, t_pct: float = 0.25, r_pct: float = 0.25, all_issues: Optional[List[str]] = None,
              auto_issues: Optional[List[str]] = None, **kw: Any) -> Dict[str, pd.DataFrame]:
        from ew.direct_daily import alerts as DA
        from ew.direct_daily import eligible as EL
        all_issues = list(all_issues)
        auto = self.issue_index(auto_issues if auto_issues is not None else self.cfg["automatic"]["issues"], all_issues)
        rare = self.issue_index(self.cfg["rare"]["issues"], all_issues)
        T = self.fleet_list(source, L, n_sat, t_pct).assign(tier="T")
        big = self.fleet_list(source, L, n_sat, float(self.cfg["automatic"]["list_pct"]))
        tk = set(zip(T["pc"], T["ad"]))
        A = big[big["issue"].isin(auto)]
        A = A[[(p, d) not in tk for p, d in zip(A["pc"], A["ad"])]].assign(tier="A")
        taken = tk | set(zip(A["pc"], A["ad"]))
        u = EL.universe()
        pos = pd.Series(np.arange(len(u)), index=u)
        rec = []
        for k, ad in enumerate(VAL_SAT_AD):
            pcs, C = source.pcs[k], source.cal[k]
            d = pd.Timestamp("2026-05-25") + pd.Timedelta(days=ad)
            om = DA.open_ticket_mask(L, d, pos, pcs)
            free = np.array([(int(p), ad) not in taken for p in pcs])
            for i in rare:
                key = np.where(om[:, i] | ~free | np.isnan(C[:, i]), -np.inf, C[:, i])
                a = int(np.rint(r_pct / 100.0 * n_sat[k]))
                pick = DA.top_k(key, a)
                if len(pick):
                    rec.append(pd.DataFrame({"pc": pcs[pick], "issue": i, "ad": ad, "tier": "R"}))
        R = pd.concat(rec, ignore_index=True) if rec else pd.DataFrame({"pc": [], "issue": [], "ad": [], "tier": []})
        cols = ["pc", "issue", "ad", "tier"]
        return {"T": T[cols].astype({"pc": np.int64, "issue": np.int64, "ad": np.int64}), "A": A[cols].astype({"pc": np.int64, "issue": np.int64, "ad": np.int64}),
                "R": R[cols].astype({"pc": np.int64, "issue": np.int64, "ad": np.int64})}

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "config": self.cfg}
