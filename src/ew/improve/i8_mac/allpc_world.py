"""The validation world of an all-PC arm (allpc_v1): the rows of every PC type of the arm (Windows, Mac, virtual machine), the 8-issue tickets of the validation windows (the 1,798 tickets of population P; those on PCs of the arm that
have a row are scorable), the issues each row has open (nothing is masked by PC type: a PC with a weak signal is ranked low, not excluded), and the eligible PCs of each Saturday over ALL the arm's PCs (the budget base).

The ticket table is BASE's (the first 1,798 positions are the same tickets in the same order as the BASE context), so ticket vectors of an arm are directly comparable with BASE's on the Windows tickets.
Measures per scorable ticket: h3, h1 (named in the top 3 / first of its row), c025, c1, c5 (caught by the ONE weekly list at 0.25%, 1%, 5% of all eligible PCs, per-issue budgets from the training yield); hours = resolved minus opened,
no cap; median days of warning (alert Saturday to ticket opening). Intervals: 1,000 resamples of PCs (Poisson(1), seed 7), the same resamples for every arm (paired).
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.frame_v3b import rows as RW
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK
from ew.improve import lists as LS
from ew.improve.i8_mac import allpc_frame as AF
from ew.improve.i8_mac import allpc_settings as A
from ew.improve.i8_mac import rows as MR
from ew.improve.i8_mac import world as WD
from ew.improve_v1 import core as C

VEC = LS.VEC
KEYS = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(8)]
PLAT_NAME = {"windows": "Windows", "mac": "Mac", "vm": "Virtual machine"}


class AllWorld:
    def __init__(self, platforms: List[str]):
        self.platforms = list(platforms)
        b = C.base()
        self.b = b
        P = b.world.P
        self.L = b.world.L
        t = b.ctx.t.copy()
        self.t = t
        reg = MR.registry()
        sets = {"windows": set(reg.loc[reg["in_population"], "pc_key"]), "mac": MR.mac_set(), "vm": AF.vm_set()}
        self.sets = sets
        self.ticket_platform = np.where(t["pc"].isin(sets["windows"]), "windows", np.where(t["pc"].isin(sets["mac"]), "mac", np.where(t["pc"].isin(sets["vm"]), "vm", "other")))
        in_arm = np.isin(self.ticket_platform, self.platforms)
        self.in_arm = in_arm
        # rows, validation and training
        self.rows_v = pd.concat([self._rows(p, "validation") for p in self.platforms], ignore_index=True)
        self.rows_t = pd.concat([self._rows(p, "train") for p in self.platforms], ignore_index=True)
        self.row_platform_v = np.concatenate([np.full(len(self._rows(p, "validation")), p) for p in self.platforms])
        row_of = TK.attach_rows(t, self.rows_v)
        open_v = SC.open_matrix(self.rows_v, self.L)
        el = self._eligible(32, 36)
        follow = b.ctx.follow
        self.ctx = MS.Ctx(self.rows_v, t, row_of, open_v, el, set(), follow, b.ctx.order)
        self.ctx.bulk = b.ctx.bulk
        self.H = np.where(np.isnan(self.ctx.H), 0.0, self.ctx.H)
        self.lw = LS.ListWorld(pd.to_datetime(self.rows_v["ref_day"]).to_numpy(), self.rows_v["weight"].to_numpy(float), open_v, dict(self.ctx.n_elig), row_of, self.ctx.flags)
        self.prim = self.ctx.prim
        elt = self._eligible(22, 31)
        n = elt.groupby("ref_day").size()
        self.n_el_train = {pd.Timestamp(k): int(v) for k, v in n.items()}
        self.n_el_windows_train = self._windows_counts(22, 31)
        self.n_el_windows_val = self._windows_counts(32, 36)
        self.open_t = SC.open_matrix(self.rows_t, self.L)
        self.scorable = self.ctx.has_row

    def _rows(self, p: str, block: str) -> pd.DataFrame:
        if p == "windows":
            return (self.b.tr if block == "train" else self.b.va)[KEYS].reset_index(drop=True)
        return pd.read_parquet(AF.rows_dir(p) / f"rows_{block}.parquet")[KEYS].reset_index(drop=True)

    def _eligible(self, w0: int, w1: int) -> pd.DataFrame:
        parts = []
        for p in self.platforms:
            el = RW.load_eligible(1) if p == "windows" else pd.read_parquet(AF.rows_dir(p) / "eligible_all.parquet")
            el = el[el["wk"].between(w0, w1) & ~(el["any_excluded"] & ~el["case"])]
            parts.append(el[["ref_day", "wk"]])
        return pd.concat(parts, ignore_index=True)

    def _windows_counts(self, w0: int, w1: int) -> Dict[pd.Timestamp, int]:
        el = RW.load_eligible(1)
        el = el[el["wk"].between(w0, w1) & ~(el["any_excluded"] & ~el["case"])]
        return {pd.Timestamp(k): int(v) for k, v in el.groupby("ref_day").size().items()}

    # ---- masks
    def mask(self, platform: Optional[str]) -> np.ndarray:
        m = self.scorable.copy()
        if platform is not None:
            m &= self.ticket_platform == platform
        return m

    # ---- measures
    def block(self, vecs: Dict[str, np.ndarray], sc: np.ndarray) -> np.ndarray:
        return np.column_stack([v for k in VEC for v in (vecs[k], vecs[k] * self.H)]) * sc[:, None]

    def summary(self, vecs: Dict[str, np.ndarray], sc: np.ndarray, with_resample: bool = False) -> Dict[str, Any]:
        V = self.block(vecs, sc)
        B = MS.resample(self.ctx, V)
        out: Dict[str, Any] = {"scorable_tickets": int(sc.sum()), "scorable_hours": float(self.H[sc].sum())}
        for j, k in enumerate(VEC):
            for m, nm in ((0, "tickets"), (1, "hours")):
                c = 2 * j + m
                out[f"{k}_{nm}"] = float(V[:, c].sum())
                out[f"{k}_{nm}_lo"] = float(np.percentile(B[:, c], 2.5))
                out[f"{k}_{nm}_hi"] = float(np.percentile(B[:, c], 97.5))
            if k.startswith("c"):
                out[f"{k}_median_days_of_warning"] = MS.warning_days(self.ctx, vecs[k] * sc)
        if with_resample:
            out["_B"] = B
        return out

    def paired(self, vecs: Dict[str, np.ndarray], ref: Dict[str, np.ndarray], sc: np.ndarray) -> Dict[str, Any]:
        V = self.block({k: vecs[k] - ref[k] for k in VEC}, sc)
        B = MS.resample(self.ctx, V)
        out = {}
        for j, k in enumerate(VEC):
            for m, nm in ((0, "tickets"), (1, "hours")):
                c = 2 * j + m
                out[f"{k}_{nm}_diff"] = float(V[:, c].sum())
                out[f"{k}_{nm}_diff_lo"] = float(np.percentile(B[:, c], 2.5))
                out[f"{k}_{nm}_diff_hi"] = float(np.percentile(B[:, c], 97.5))
        return out

    def per_issue(self, vecs: Dict[str, np.ndarray], platform: Optional[str]) -> pd.DataFrame:
        sc = self.mask(platform)
        rows = []
        for i in range(A.K):
            m = (self.prim == i) & sc
            rec = {"platform": PLAT_NAME.get(platform, "All PCs"), "issue": A.SHORT[i], "scorable_tickets": int(m.sum()), "scorable_hours": float(self.H[m].sum())}
            for k in VEC:
                rec[f"{k}_tickets"] = float(vecs[k][m].sum())
                rec[f"{k}_hours"] = float((vecs[k][m] * self.H[m]).sum())
            rows.append(rec)
        return pd.DataFrame(rows)

    def auc_ap(self, raw: np.ndarray, platform: Optional[str]) -> pd.DataFrame:
        sel = np.ones(len(self.rows_v), bool) if platform is None else self.row_platform_v == platform
        w = self.rows_v["weight"].to_numpy(float)[sel]
        out = []
        for i in range(A.K):
            y = self.rows_v[f"t{i}"].to_numpy(float)[sel]
            s = raw[sel, i]
            ok = ~np.isnan(s)
            a = p = np.nan
            if ok.sum() and y[ok].sum() > 0 and (y[ok] == 0).sum() > 0:
                a, p = MS.auc_ap(y[ok], w[ok], MS.prep_scores(s[ok]))
            out.append({"platform": PLAT_NAME.get(platform, "All PCs"), "issue": A.SHORT[i], "positive_rows": int(y.sum()), "roc_auc": a, "average_precision": p})
        return pd.DataFrame(out)

    # ---- budgets
    def shares(self, rows_t: pd.DataFrame, oof: np.ndarray, base: str = "all") -> Dict[float, np.ndarray]:
        """Per-issue budgets from the training yield (21b L3). base 'all' = per cent of all eligible PCs of the arm; 'windows' = the same ALERT COUNT BASE spends (per cent of the eligible Windows PCs)."""
        cal_tr = LS.cv_calibrated(rows_t, oof)
        n_el = self.n_el_train if base == "all" else self.n_el_windows_train
        Y = WD.training_yield(rows_t, cal_tr, self.open_t, LS.GRID, n_el)
        return {t: WD.allocate_units(Y, LS.GRID, t) for t in (0.25, 1.0, 5.0)}

    def lists(self, cal: np.ndarray, shares: Dict[float, np.ndarray], base: str = "all"):
        lw = self.lw if base == "all" else LS.ListWorld(self.lw.sat, self.lw.w, self.lw.open_m, dict(self.n_el_windows_val), self.lw.row_of, self.lw.flags)
        return lw.per_issue_vectors(cal, shares)
