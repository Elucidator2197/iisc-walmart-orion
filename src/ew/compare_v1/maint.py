"""The measures of the step-19 main table for any set of validation scores of the 8 issues (classifier or fusion), used by the classifier and detector parts of compare_v1.

For raw scores [validation rows, 8] and their isotonic-calibrated version (calibrated on the out-of-fold training scores of W28-W31):
  naming       tickets named correctly in the top 3 / top 1 (frame world: the 1,359 scorable validation tickets), with hours, intervals from 1,000 resamples of PCs;
  right fix    of the tickets named in the top 3 (top 1) those whose actual fix type (and, separately, support team) is in the top 3 of the built knowledge graph for the named issue (step 19e's PageRank G1,
               on the 41 fix types without the generic ones, and on the 205 teams);
  alerts       the one fleet list each Saturday at 1% and 5% of the eligible PCs (frame world; weights restore the fleet): tickets caught, hours, median days of warning;
  ROC-AUC and average precision per issue (frame weights);
and the headline numbers of every setting (not only the chosen one) as one small dict.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import settings as S
from ew.direct import measures as DM
from ew.direct.run import get_world
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.kg import evaluate as EV
from ew.kg_v2 import evaluate as E2


def calibrate(oof: np.ndarray, train: pd.DataFrame, weeks=S.CAL_WEEKS):
    o = pd.DataFrame({"wk": train["wk"].to_numpy(), "weight": train["weight"].to_numpy(float), **{f"t{i}": train[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    return [S0.fit_iso(o, i, list(weeks)) for i in range(S.K)]


def apply_cal(cals, raw: np.ndarray) -> np.ndarray:
    out = np.full(raw.shape, np.nan)
    for i, c in enumerate(cals):
        if c is not None:
            ok = ~np.isnan(raw[:, i])
            out[ok, i] = c.predict(raw[ok, i])
    return out


class Measures:
    def __init__(self, with_kg: bool = True):
        self.w = get_world(1)
        self.ctx_shim = SimpleNamespace(w=self.w, t=self.w.t.reset_index(drop=True))
        self.mult, self.codes = DM.boot_multiplicities(self.w)
        self.H = np.where(np.isnan(self.w.ctx.H), 0.0, self.w.ctx.H)
        self.kg = None
        if with_kg:
            z = np.load(S.sub("kg") / "reference.npz", allow_pickle=True)
            self.kg = {k: z[k] for k in z.files}

    # ---------------------------------------------------------------------------------------------- headline of one setting (cheap)
    def headline(self, raw: np.ndarray, cal: np.ndarray) -> Dict[str, Any]:
        h = DM.headline(self.w, raw, cal)
        per = h.pop("per_issue")
        h["per_issue_roc_auc"] = [p["roc_auc"] for p in per]
        h["per_issue_average_precision"] = [p["average_precision"] for p in per]
        h.update(self.right_fix_counts(cal))
        return h

    def right_fix_flags(self, cal: np.ndarray, kind: str) -> Tuple[np.ndarray, ...]:
        """(named top 3 & label in the built KG's top 3, named top 3 & first, named top 1 & top 3, named top 1 & first) over the validation tickets."""
        k = self.kg
        pairs = pd.DataFrame({"ticket": k["pair_ticket"], "issue": k["pair_issue"], f"true_{kind}": k[f"pair_true_{kind}"]})
        scores = k[f"built_{kind}"]
        return E2.flags_for(self.ctx_shim, pairs, k["pair_qk"], scores, kind, cal)

    def right_fix_counts(self, cal: np.ndarray) -> Dict[str, Any]:
        out = {}
        if self.kg is None:
            return out
        w = self.w.ctx
        for kind in ("fixtype", "team"):
            f = self.right_fix_flags(cal, kind)
            for name, a in zip(("named3_right3", "named3_right1", "named1_right3", "named1_right1"), f):
                out[f"{kind}_{name}_tickets"] = int((a & w.has_row).sum())
                out[f"{kind}_{name}_hours"] = float(self.H[a & w.has_row].sum())
        return out

    # ---------------------------------------------------------------------------------------------- the full tables of one chosen setting
    def full(self, name: str, raw: np.ndarray, cal: np.ndarray) -> Dict[str, pd.DataFrame]:
        h3, h1 = DM.hits_of(self.w, cal)
        out = {"naming": DM.table1(self.w, name, h3, h1, {}), "early_warning": DM.fleet_flag(self.w, name, cal, {}, shares=(1.0, 5.0), rankings=("probability",)),
               "roc_ap": DM.roc_ap(self.w, name, raw, {}, self.mult, self.codes)}
        rows = []
        if self.kg is not None:
            for kind in ("fixtype", "team"):
                f = self.right_fix_flags(cal, kind)
                rec = {"method": name, "target": kind}
                V = np.column_stack([f[0], f[0] * self.H, f[1], f[1] * self.H, f[2], f[2] * self.H, f[3], f[3] * self.H]).astype(float) * self.w.ctx.has_row[:, None]
                B = MS.resample(self.w.ctx, V)
                labels = ["named3_right3", "named3_right1", "named1_right3", "named1_right1"]
                for j, lab in enumerate(labels):
                    for t, (nm, col) in enumerate((("tickets", 2 * j), ("hours", 2 * j + 1))):
                        rec[f"{lab}_{nm}"] = float(V[:, col].sum())
                        rec[f"{lab}_{nm}_lo"] = float(np.percentile(B[:, col], 2.5))
                        rec[f"{lab}_{nm}_hi"] = float(np.percentile(B[:, col], 97.5))
                rows.append(rec)
        out["right_fix"] = pd.DataFrame(rows)
        return out

    # ---------------------------------------------------------------------------------------------- paired differences between two chosen settings
    def paired(self, name_a: str, cal_a: np.ndarray, name_b: str, cal_b: np.ndarray) -> Dict[str, pd.DataFrame]:
        ha, hb = DM.hits_of(self.w, cal_a), DM.hits_of(self.w, cal_b)
        out = {"naming": DM.table2(self.w, name_a, name_b, ha, hb)}
        rows = []
        for sh in (1.0, 5.0):
            caught = {}
            for k, c in (("a", cal_a), ("b", cal_b)):
                key, named = MS.flag_choice(self.w.ctx, c, None)
                f = MS.flagged_fraction(self.w.ctx, key, sh)
                rr = np.where(self.w.ctx.has_row, self.w.ctx.row_of, 0)
                caught[k] = self.w.ctx.has_row * f[rr] * self.w.ctx.flags[np.arange(len(self.w.ctx.t)), named[rr]]
            D = np.column_stack([caught["a"] - caught["b"], (caught["a"] - caught["b"]) * self.H])
            B = MS.resample(self.w.ctx, D)
            for j, m in enumerate(("tickets", "hours")):
                rows.append({"contrast": f"{name_a} minus {name_b}", "flag_share_pct": sh, "measure": m, "difference": float(D[:, j].sum()), "lo": float(np.percentile(B[:, j], 2.5)), "hi": float(np.percentile(B[:, j], 97.5))})
        out["early_warning"] = pd.DataFrame(rows)
        if self.kg is not None:
            rows = []
            for kind in ("fixtype", "team"):
                fa, fb = self.right_fix_flags(cal_a, kind), self.right_fix_flags(cal_b, kind)
                d = fa[0].astype(float) - fb[0].astype(float)
                V = np.column_stack([d, d * self.H]) * self.w.ctx.has_row[:, None]
                B = MS.resample(self.w.ctx, V)
                rows.append({"contrast": f"{name_a} minus {name_b}", "target": kind, "right_in_top3_tickets_difference": float(V[:, 0].sum()), "lo": float(np.percentile(B[:, 0], 2.5)), "hi": float(np.percentile(B[:, 0], 97.5)),
                             "hours_difference": float(V[:, 1].sum()), "hours_lo": float(np.percentile(B[:, 1], 2.5)), "hours_hi": float(np.percentile(B[:, 1], 97.5))})
            out["right_fix"] = pd.DataFrame(rows)
        return out

    def auc_paired(self, raw_a: np.ndarray, raw_b: np.ndarray, label: str) -> pd.DataFrame:
        rows_v = self.w.rows_v
        wt = rows_v["weight"].to_numpy(float)
        rows = []
        for i in range(S.K):
            y = rows_v[f"t{i}"].to_numpy(float)
            ok = ~(np.isnan(raw_a[:, i]) | np.isnan(raw_b[:, i]))
            yy, ww, cd = y[ok], wt[ok], self.codes[ok]
            pa, pb = MS.prep_scores(raw_a[ok, i]), MS.prep_scores(raw_b[ok, i])
            xa, xb = MS.auc_ap(yy, ww, pa), MS.auc_ap(yy, ww, pb)
            da = []
            for b in range(self.mult.shape[0]):
                m_ = self.mult[b][cd]
                da.append(MS.auc_ap(yy, ww, pa, m_)[0] - MS.auc_ap(yy, ww, pb, m_)[0])
            rows.append({"contrast": label, "issue": S.SHORT[i], "roc_auc_diff": xa[0] - xb[0], "lo": float(np.nanpercentile(da, 2.5)), "hi": float(np.nanpercentile(da, 97.5))})
        return pd.DataFrame(rows)
