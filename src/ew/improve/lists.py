"""Alert lists and ticket-level measures of improve_v2, written on arrays so that a list can hold rows that BASE does not have (I4: low-reading PCs).

ListWorld = the rows a Saturday list can choose from (sat, weight, open issues), the eligible PCs per Saturday (the budget base, always BASE's, so every list has the same number of alerts), and the mapping of the tickets
to those rows. `base_world()` is BASE's own validation world; with it `fleet_vectors` and `per_issue_vectors` reproduce the improve_v1 numbers exactly (checked in `python -m ew.improve check`).
Measures: per scorable ticket h3, h1 (named in the top 3 / first of its row) and c025, c1, c5 (caught by the list at 0.25%, 1%, 5%), hours = resolved minus opened with no cap; intervals = 1,000 resamples of PCs
(the project's Poisson(1) multipliers, seed 7), paired against BASE with the same resamples.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.improve import settings as S

VEC = ["h3", "h1", "c025", "c1", "c5"]
SHARE_OF = {"c025": 0.25, "c1": 1.0, "c5": 5.0}
GRID = np.arange(0, 5.0 + 1e-9, 0.025)


class ListWorld:
    def __init__(self, sat: np.ndarray, w: np.ndarray, open_m: np.ndarray, n_el: Dict[pd.Timestamp, int], row_of: np.ndarray, flags: np.ndarray):
        self.sat, self.w, self.open_m, self.n_el, self.row_of, self.flags = sat, w, open_m, n_el, row_of, flags
        self.has = row_of >= 0
        self.r0 = np.where(self.has, row_of, 0)
        self.idx = {s: np.flatnonzero(sat == np.datetime64(s)) for s in n_el}

    def flagged(self, key: np.ndarray, share_pct: float) -> np.ndarray:
        """Fraction of each row flagged (same rule as measures.flagged_fraction): per Saturday the rows with the highest key until their weights reach share% of that Saturday's eligible PCs."""
        f = np.zeros(len(self.w))
        for s, n in self.n_el.items():
            idx = self.idx[s]
            if not len(idx):
                continue
            order = idx[np.argsort(-key[idx], kind="mergesort")]
            order = order[np.isfinite(key[order])]
            if not len(order):
                continue
            budget = share_pct / 100.0 * n
            cum = np.cumsum(self.w[order])
            full = cum <= budget
            f[order[full]] = 1.0
            nxt = np.flatnonzero(~full)
            if len(nxt):
                j = nxt[0]
                prev = cum[j - 1] if j > 0 else 0.0
                f[order[j]] = max(0.0, min(1.0, (budget - prev) / self.w[order[j]]))
        return f

    def masked(self, cal: np.ndarray) -> np.ndarray:
        return np.where(self.open_m | np.isnan(cal), -np.inf, cal)

    def hits(self, cal: np.ndarray):
        from ew.frame_v3b import scoring as SG
        R = SG.ranks_of(self.masked(cal))
        r = R[self.r0]
        h3 = ((self.flags & (r < 3)).any(1)) & self.has
        h1 = ((self.flags & (r == 0)).any(1)) & self.has
        return h3.astype(float), h1.astype(float)

    def fleet_vectors(self, cal: np.ndarray) -> Dict[str, np.ndarray]:
        """The fleet list (one issue per PC: the highest calibrated chance among the issues not open) at 0.25%, 1%, 5%."""
        h3, h1 = self.hits(cal)
        M = self.masked(cal)
        named = np.argmax(M, axis=1)
        key = M[np.arange(len(M)), named]
        ok = self.flags[np.arange(len(self.row_of)), named[self.r0]] & self.has
        out = {"h3": h3, "h1": h1}
        for k, sh in SHARE_OF.items():
            out[k] = np.where(self.has, self.flagged(key, sh)[self.r0], 0.0) * ok
        return out

    def per_issue_vectors(self, cal: np.ndarray, shares: Dict[float, np.ndarray]) -> Dict[str, np.ndarray]:
        """The per-issue lists: issue i gets the budget shares[total][i] (% of the eligible PCs) and flags its own highest chances; a ticket is caught if a list of one of its issues flags its PC."""
        h3, h1 = self.hits(cal)
        out = {"h3": h3, "h1": h1}
        key_all = self.masked(cal)
        for total, name in ((0.25, "c025"), (1.0, "c1"), (5.0, "c5")):
            sh = shares[total]
            F = np.zeros((len(self.w), S.K))
            for i in range(S.K):
                if sh[i] > 0:
                    F[:, i] = self.flagged(key_all[:, i], sh[i])
            caught = np.zeros(len(self.row_of))
            for i in range(S.K):
                caught = np.maximum(caught, np.where(self.has, self.flags[:, i] * F[self.r0, i], 0.0))
            out[name] = caught
        return out


def base_world(b=None) -> ListWorld:
    from ew.improve_v1 import core as C
    b = b or C.base()
    ctx = b.ctx
    return ListWorld(pd.to_datetime(ctx.rows["ref_day"]).to_numpy(), ctx.rows["weight"].to_numpy(float), ctx.open_m, dict(ctx.n_elig), ctx.row_of, ctx.flags)


# ------------------------------------------------------------------------------------------------ the budget of each issue (chosen on the training weeks)
def allocate_shares(rows: pd.DataFrame, cal_tr: np.ndarray, open_m: np.ndarray, totals=(0.25, 1.0, 5.0)) -> Dict[float, np.ndarray]:
    """Greedy split of each total budget across the issues by the training yield (positive training rows caught per issue list) of the next grid step; `cal_tr` = cross-validated calibrated chances of the rows."""
    from ew.improve_v1 import cheap as CH
    Y = CH.training_yield(rows, cal_tr, open_m, GRID)
    return {t: CH.allocate(Y, GRID, t) for t in totals}


def cv_calibrated(rows: pd.DataFrame, oof: np.ndarray) -> np.ndarray:
    from ew.improve_v1 import cheap as CH
    return CH.cv_calibrated(rows, oof)


# ------------------------------------------------------------------------------------------------ summaries (as improve_v1.core, with an explicit scorable set)
def _ctx():
    from ew.improve_v1 import core as C
    return C.base().ctx, C.base().H


def _block(vecs: Dict[str, np.ndarray], scorable: np.ndarray) -> np.ndarray:
    ctx, H = _ctx()
    cols = []
    for k in VEC:
        cols += [vecs[k], vecs[k] * H]
    return np.column_stack(cols) * scorable[:, None]


def summary(vecs: Dict[str, np.ndarray], scorable: Optional[np.ndarray] = None, mask: Optional[np.ndarray] = None) -> Dict[str, Any]:
    ctx, H = _ctx()
    sc = (ctx.has_row if scorable is None else scorable)
    if mask is not None:
        sc = sc & mask
    V = _block(vecs, sc)
    B = MS.resample(ctx, V)
    out = {"scorable_tickets": int(sc.sum()), "scorable_hours": float(H[sc].sum())}
    for j, k in enumerate(VEC):
        for m, nm in ((0, "tickets"), (1, "hours")):
            c = 2 * j + m
            out[f"{k}_{nm}"] = float(V[:, c].sum())
            out[f"{k}_{nm}_lo"] = float(np.percentile(B[:, c], 2.5))
            out[f"{k}_{nm}_hi"] = float(np.percentile(B[:, c], 97.5))
        if k in SHARE_OF:
            out[f"{k}_median_days_of_warning"] = MS.warning_days(ctx, vecs[k] * sc)
    prim = ctx.t["prim"].to_numpy(int)
    for i in range(S.K):
        mi = (prim == i) & sc
        out[f"issue{i}_tickets"] = int(mi.sum())
        for k in VEC:
            out[f"issue{i}_{k}"] = float(vecs[k][mi].sum())
    return out


def paired(vecs: Dict[str, np.ndarray], ref: Dict[str, np.ndarray], scorable: Optional[np.ndarray] = None, mask: Optional[np.ndarray] = None) -> Dict[str, Any]:
    ctx, H = _ctx()
    sc = (ctx.has_row if scorable is None else scorable)
    if mask is not None:
        sc = sc & mask
    V = _block({k: vecs[k] - ref[k] for k in VEC}, sc)
    B = MS.resample(ctx, V)
    out = {}
    for j, k in enumerate(VEC):
        for m, nm in ((0, "tickets"), (1, "hours")):
            c = 2 * j + m
            out[f"{k}_{nm}_diff"] = float(V[:, c].sum())
            out[f"{k}_{nm}_diff_lo"] = float(np.percentile(B[:, c], 2.5))
            out[f"{k}_{nm}_diff_hi"] = float(np.percentile(B[:, c], 97.5))
    return out
