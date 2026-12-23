"""The Mac validation world (W32-W36): Mac rows, the 8-issue tickets of the Mac PCs with hours, the row each ticket lands on, the issues each row has open (Driver reinstall is open on every Mac row: it is not offered), the number of
eligible Macs of each Saturday, and the list and measure helpers with an explicit context (ew.improve.lists works on the Windows context only).

Measures per scorable Mac ticket (257 of 310): h3, h1 (the ticket's issue is among the 3 highest / first of its row) and c025, c1, c5 (caught by the weekly list at 0.25%, 1%, 5% of the eligible Macs); hours = resolved minus
opened, no cap. Intervals: 1,000 resamples of Mac PCs (Poisson(1), seed 7), paired for differences.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.compare_v1 import clf as CL
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK
from ew.improve import lists as LS
from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import settings as S

VEC = LS.VEC
DRIVER = 5


class MacWorld:
    """Validation context of the Macs (and the training rows, tickets and Saturday counts the choices on the training weeks need)."""

    def __init__(self):
        P = ST.load_population()
        self.P = P
        self.L = SC.long_tickets(P, SC.open_forever(P))
        self.order = TK.train_order(P)                                      # the Windows training order of the issues (the 'first issue' of a ticket)
        mac = MR.mac_set()
        self.mac = mac
        d = MR.frame_dir()
        self.rows_v = pd.read_parquet(d / "rows_validation.parquet").reset_index(drop=True)
        self.rows_t = pd.read_parquet(d / "rows_train.parquet").reset_index(drop=True)
        Pm = P[P["pc"].isin(mac)]
        self.t = TK.block_tickets(Pm, "validation", self.order)
        self.t["res_hours"] = self.t["res_hours"].astype(float)
        row_of = TK.attach_rows(self.t, self.rows_v)
        open_v = SC.open_matrix(self.rows_v, self.L)
        open_v[:, DRIVER] = True                                            # Driver reinstall is not offered on Macs
        el = pd.read_parquet(d / "eligible_all.parquet")
        self.el_all = el[~(el["any_excluded"] & ~el["case"])]
        elv = self.el_all[self.el_all["wk"].between(*ST.fv()["blocks"]["validation"])]
        follow = TK.follow_up(self.t, self.L)
        self.ctx = MS.Ctx(self.rows_v, self.t, row_of, open_v, elv, set(), follow, self.order)
        self.H = np.where(np.isnan(self.ctx.H), 0.0, self.ctx.H)
        self.lw = LS.ListWorld(pd.to_datetime(self.rows_v["ref_day"]).to_numpy(), self.rows_v["weight"].to_numpy(float), open_v, dict(self.ctx.n_elig), row_of, self.ctx.flags)
        self.prim = self.ctx.prim
        # the training side
        self._tw: Optional[CL.TrainWorld] = None
        elt = self.el_all[self.el_all["wk"].between(22, 31)]
        n = elt.groupby("ref_day").size()
        self.n_el_train = {pd.Timestamp(k): int(v) for k, v in n.items()}

    # ---- training world
    def train_world(self) -> CL.TrainWorld:
        if self._tw is None:
            self._tw = CL.TrainWorld(self.rows_t)
            self._tw.open_m[:, DRIVER] = True
        return self._tw

    def train_open(self) -> np.ndarray:
        return self.train_world().open_m

    # ---- measures with this context
    def block(self, vecs: Dict[str, np.ndarray], scorable: Optional[np.ndarray] = None) -> np.ndarray:
        sc = self.ctx.has_row if scorable is None else scorable
        cols = []
        for k in VEC:
            cols += [vecs[k], vecs[k] * self.H]
        return np.column_stack(cols) * sc[:, None]

    def summary(self, vecs: Dict[str, np.ndarray], scorable: Optional[np.ndarray] = None) -> Dict[str, Any]:
        sc = self.ctx.has_row if scorable is None else scorable
        V = self.block(vecs, scorable)
        B = MS.resample(self.ctx, V)
        out: Dict[str, Any] = {"scorable_tickets": int(sc.sum()), "scorable_hours": float(self.H[sc].sum())}
        for j, k in enumerate(VEC):
            for m, nm in ((0, "tickets"), (1, "hours")):
                c = 2 * j + m
                out[f"{k}_{nm}"] = float(V[:, c].sum())
                out[f"{k}_{nm}_lo"] = float(np.percentile(B[:, c], 2.5))
                out[f"{k}_{nm}_hi"] = float(np.percentile(B[:, c], 97.5))
        out["resample"] = B
        return out

    def paired(self, vecs: Dict[str, np.ndarray], ref: Dict[str, np.ndarray], scorable: Optional[np.ndarray] = None) -> Dict[str, Any]:
        V = self.block({k: vecs[k] - ref[k] for k in VEC}, scorable)
        B = MS.resample(self.ctx, V)
        out = {}
        for j, k in enumerate(VEC):
            for m, nm in ((0, "tickets"), (1, "hours")):
                c = 2 * j + m
                out[f"{k}_{nm}_diff"] = float(V[:, c].sum())
                out[f"{k}_{nm}_diff_lo"] = float(np.percentile(B[:, c], 2.5))
                out[f"{k}_{nm}_diff_hi"] = float(np.percentile(B[:, c], 97.5))
        return out

    def per_issue_counts(self, vecs: Dict[str, np.ndarray]) -> pd.DataFrame:
        rows = []
        sc = self.ctx.has_row
        for i in range(S.K):
            m = (self.prim == i) & sc
            rec = {"issue": S.SHORT[i], "scorable_tickets": int(m.sum()), "scorable_hours": float(self.H[m].sum())}
            for k in VEC:
                rec[f"{k}_tickets"] = float(vecs[k][m].sum())
                rec[f"{k}_hours"] = float((vecs[k][m] * self.H[m]).sum())
            rows.append(rec)
        return pd.DataFrame(rows)

    # ---- the 'AUC and average precision' of the validation rows
    def auc_ap(self, raw: np.ndarray) -> pd.DataFrame:
        w = self.rows_v["weight"].to_numpy(float)
        out = []
        for i in range(S.K):
            y = self.rows_v[f"t{i}"].to_numpy(float)
            ok = ~np.isnan(raw[:, i])
            a = p = np.nan
            if ok.sum() and y[ok].sum() > 0:
                a, p = MS.auc_ap(y[ok], w[ok], MS.prep_scores(raw[ok, i]))
            out.append({"issue": S.SHORT[i], "positive_rows": int(y.sum()), "roc_auc": a, "average_precision": p})
        return pd.DataFrame(out)


def training_yield(rows: pd.DataFrame, cal: np.ndarray, open_m: np.ndarray, grid: np.ndarray, n_el: Dict[pd.Timestamp, int]) -> np.ndarray:
    """[issues, len(grid)]: positive training rows of the issue per Saturday caught by its own top-share list (share of `n_el[S]` alerts-base PCs), summed over the training Saturdays. With the Windows eligible counts as `n_el`
    the budget is in alerts of the Windows fleet (the combined list)."""
    out = np.zeros((S.K, len(grid)))
    sat = pd.to_datetime(rows["ref_day"]).to_numpy()
    w = rows["weight"].to_numpy(float)
    for s, n in n_el.items():
        idx = np.flatnonzero(sat == np.datetime64(s))
        if not len(idx):
            continue
        for i in range(S.K):
            sc = np.where(open_m[idx, i] | np.isnan(cal[idx, i]), -np.inf, cal[idx, i])
            order = np.argsort(-sc, kind="mergesort")
            o = idx[order]
            o = o[np.isfinite(sc[order])]
            if not len(o):
                continue
            cum = np.cumsum(w[o]) / n * 100.0
            pos = np.cumsum(rows[f"t{i}"].to_numpy(float)[o])
            j = np.searchsorted(cum, grid, side="right")
            out[i] += np.where(j > 0, pos[np.clip(j - 1, 0, len(pos) - 1)], 0.0)
    return out


def allocate_units(Y: np.ndarray, grid: np.ndarray, total: float) -> np.ndarray:
    """Greedy split of `total` (% of the base PCs) across the rows of Y (issues, or platform x issue units) on the grid steps by the training yield gain of the next step."""
    step = grid[1] - grid[0]
    pos = np.zeros(Y.shape[0], int)
    for _ in range(int(round(total / step))):
        gain = np.array([(Y[i, pos[i] + 1] - Y[i, pos[i]]) if pos[i] + 1 < Y.shape[1] else -1.0 for i in range(Y.shape[0])])
        pos[np.argmax(gain)] += 1
    return pos * step
