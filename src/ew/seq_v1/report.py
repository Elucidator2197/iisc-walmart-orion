"""Tables of seq_v1 on the validation Saturdays W32-W36 (never the test or live weeks). Counts, hours and shares only: no PC, user or ticket identifier, no ticket text.

Methods: S1 GRU / S1 TCN (sequence network alone), S0 (XGBoost on the 43-day summaries of the same channels), S2 GRU / S2 TCN (direct A4 + the 8 sequence scores as extra inputs), and the references direct A4 and
mixed F3 (mixed_v2, Saturday list without triggers). Every method is read from its registered run (scores_validation.parquet), calibrated on the out-of-fold training scores of W28-W31; the references are
calibrated the same way. Naming = tickets named in the PC's top 3 / top 1 issues; early warning = the one fleet list each Saturday at 1% and 5% of the eligible PCs (frame weights restore the fleet), 7-day window,
as DM.fleet_flag; ROC-AUC and average precision per issue. Differences S1-S0 and S2-A4 are paired (the same 1,000 resamples of PCs for both sides).
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.direct import config as CF
from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.direct.run import get_world
from ew.frame_v3b import measures as MS
from ew.mixed import report as MXR
from ew.mixed import settings as MXS
from ew.seq_v1 import settings as S

EXPERIMENTS = {"S1 GRU": "seq_v1_S1_GRU", "S1 TCN": "seq_v1_S1_TCN", "S0 summaries": "seq_v1_S0", "S2 A4 + GRU": "seq_v1_S2_GRU", "S2 A4 + TCN": "seq_v1_S2_TCN"}
REFERENCES = {"direct A4": "direct_v1_A4", "mixed F3": f"{MXS.CONTEST}_F3"}
CONTRASTS = [("S1 GRU", "S0 summaries"), ("S1 TCN", "S0 summaries"), ("S2 A4 + GRU", "direct A4"), ("S2 A4 + TCN", "direct A4")]
SHARES = (1.0, 5.0)


class Arms:
    def __init__(self, log=CF.log):
        self.log = log
        self.w = get_world(1)
        self.mult, self.codes = DM.boot_multiplicities(self.w)
        self.raw: Dict[str, np.ndarray] = {}
        self.cal: Dict[str, np.ndarray] = {}
        self.run_id: Dict[str, str] = {}
        for k, e in {**EXPERIMENTS, **REFERENCES}.items():
            r = MXR.latest_run(e)
            if r is None:
                log(f"no run of {e}")
                continue
            d = RG.runs_root() / r["run_id"]
            sv = pd.read_parquet(d / "scores_validation.parquet")
            assert (sv["pc_key"].to_numpy() == self.w.rows_v["pc_key"].to_numpy()).all()
            raw = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
            if e.startswith("direct_v1"):                                                                  # the direct references are calibrated on W28-W31 here, as in the mixed report
                from ew.seq_v1.auto_check import _full_cal
                cal = _full_cal(pd.read_parquet(d / "scores_oof.parquet"), raw)
            else:
                cal = sv[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
            self.raw[k], self.cal[k], self.run_id[k] = raw, cal, r["run_id"]
        self.hit = {k: DM.hits_of(self.w, c) for k, c in self.cal.items()}
        ctx = self.w.ctx
        self.Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
        self.caught: Dict[Tuple[str, float], np.ndarray] = {}
        self.named: Dict[Tuple[str, float], np.ndarray] = {}
        for k, c in self.cal.items():
            key, named = MS.flag_choice(ctx, c, None)
            for sh in SHARES:
                f = MS.flagged_fraction(ctx, key, sh)
                r = np.where(ctx.has_row, ctx.row_of, 0)
                self.caught[(k, sh)] = ctx.has_row * f[r] * ctx.flags[np.arange(len(ctx.t)), named[r]]
                self.named[(k, sh)] = named

    def methods(self) -> List[str]:
        return [k for k in list(EXPERIMENTS) + list(REFERENCES) if k in self.cal]

    def contrasts(self) -> List[Tuple[str, str]]:
        return [(a, b) for a, b in CONTRASTS if a in self.cal and b in self.cal]

    # -------------------------------------------------------------- naming
    def naming(self) -> pd.DataFrame:
        return pd.concat([DM.table1(self.w, m, *self.hit[m], {"run_id": self.run_id.get(m, "")}) for m in self.methods()], ignore_index=True)

    def paired(self) -> pd.DataFrame:
        return pd.concat([DM.table2(self.w, a, b, self.hit[a], self.hit[b]) for a, b in self.contrasts()], ignore_index=True)

    # -------------------------------------------------------------- early warning
    def early_warning(self) -> pd.DataFrame:
        parts = [DM.fleet_flag(self.w, m, self.cal[m], {}, shares=SHARES, rankings=("probability",)) for m in self.methods()]
        out = pd.concat(parts, ignore_index=True)
        ctx = self.w.ctx
        wd = (ctx.t["opened"] - ctx.t["sat"]).dt.total_seconds().to_numpy() / 86400
        out["mean_warning_days"] = [float(wd[self.caught[(m, sh)] > 0].mean()) if (self.caught[(m, sh)] > 0).any() else np.nan for m, sh in zip(out["method"], out["flag_share_pct"])]
        return out

    def early_warning_paired(self) -> pd.DataFrame:
        ctx = self.w.ctx
        rows = []
        for a, b in self.contrasts():
            for sh in SHARES:
                ca, cb = self.caught[(a, sh)], self.caught[(b, sh)]
                D = np.column_stack([ca - cb, (ca - cb) * self.Hh])
                B = MS.resample(ctx, D)
                pt = D.sum(0)
                for j, m in enumerate(("tickets", "hours")):
                    rows.append({"contrast": f"{a} minus {b}", "flag_share_pct": sh, "measure": m, "a_minus_b": float(pt[j]), "lo": float(np.percentile(B[:, j], 2.5)), "hi": float(np.percentile(B[:, j], 97.5))})
        return pd.DataFrame(rows)

    # -------------------------------------------------------------- ROC-AUC and average precision
    def roc_ap(self) -> pd.DataFrame:
        return pd.concat([DM.roc_ap(self.w, m, self.raw[m], {}, self.mult, self.codes) for m in self.methods()], ignore_index=True)

    def roc_ap_paired(self) -> pd.DataFrame:
        rows_v = self.w.rows_v
        wt = rows_v["weight"].to_numpy(float)
        rows = []
        for a, b in self.contrasts():
            for i, issue in enumerate(S.ISSUES):
                y = rows_v[f"t{i}"].to_numpy(float)
                ok = ~(np.isnan(self.raw[a][:, i]) | np.isnan(self.raw[b][:, i]))
                yy, ww, cd = y[ok], wt[ok], self.codes[ok]
                pa, pb = MS.prep_scores(self.raw[a][ok, i]), MS.prep_scores(self.raw[b][ok, i])
                xa, xb = MS.auc_ap(yy, ww, pa), MS.auc_ap(yy, ww, pb)
                da, dp = [], []
                for k in range(self.mult.shape[0]):
                    m_ = self.mult[k][cd]
                    ra, rb = MS.auc_ap(yy, ww, pa, m_), MS.auc_ap(yy, ww, pb, m_)
                    da.append(ra[0] - rb[0]), dp.append(ra[1] - rb[1])
                rows.append({"contrast": f"{a} minus {b}", "issue": issue, "roc_auc_diff": xa[0] - xb[0], "roc_auc_lo": float(np.nanpercentile(da, 2.5)), "roc_auc_hi": float(np.nanpercentile(da, 97.5)),
                             "ap_diff": xa[1] - xb[1], "ap_lo": float(np.nanpercentile(dp, 2.5)), "ap_hi": float(np.nanpercentile(dp, 97.5)), "positive_rows": int(y.sum())})
        return pd.DataFrame(rows)


def run(log=CF.log) -> Dict[str, pd.DataFrame]:
    A = Arms(log)
    od = S.report_dir()
    out = {"naming": A.naming(), "paired": A.paired(), "early_warning": A.early_warning(), "early_warning_paired": A.early_warning_paired(), "roc_ap": A.roc_ap(), "roc_ap_paired": A.roc_ap_paired()}
    for k, v in out.items():
        v.to_csv(od / f"{k}.csv", index=False)
    log("report tables written: " + ", ".join(f"{k} ({len(v)} rows)" for k, v in out.items()))
    return out
