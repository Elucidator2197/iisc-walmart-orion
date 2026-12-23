"""Step 0 of direct_daily_v1: (a) the weekly A3r and A4 with the Wi-Fi inputs against step 16, (b) the choice of the calibration (all training weeks or the last four, W28-W31).

(a) Decision rule, fixed before the runs were looked at: the Wi-Fi inputs and the wireless flag are kept for the rest of the step only if, for BOTH input sets, the tickets of Wi-Fi named in the top 3 go up
and no other issue loses more than 2 tickets in the top 3 or in the top 1. Tickets are counted as in Table 1 (each ticket once, under its first issue). Early-warning numbers are shown, not used in the rule.
(b) The isotonic calibration is fitted on the out-of-fold training scores of all five folds (W22-W31) and on those of the last four training weeks (folds W28-W29 and W30-W31 of the weekly runs),
applied to the validation scores; per issue the mean predicted over the observed rate (weighted to the whole fleet) and a 10-bin reliability table; the closer to 1.0 overall (mean over issues and input sets
of |ln(predicted / observed)|) is used for the rest of the step.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.direct_daily import settings as S
from ew.frame_v3b import measures as MS
from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST

PAIRS = {"A3r": ("direct_v1_A3r", "direct_daily_v1_weekly_A3r_wifi"), "A4": ("direct_v1_A4", "direct_daily_v1_weekly_A4_wifi")}


def load(exp: str):
    r = RG.latest(exp)
    d = RG.runs_root() / r["run_id"]
    return r, pd.read_parquet(d / "scores_validation.parquet"), pd.read_parquet(d / "scores_oof.parquet")


def named_by_issue(w, cal) -> pd.DataFrame:
    h3, h1 = DM.hits_of(w, cal)
    ctx = w.ctx
    Hh = np.where(np.isnan(ctx.H), 0.0, ctx.H)
    rows = []
    for i in [-1] + list(range(ctx.k)):
        m = ctx.has_row & ((ctx.prim == i) if i >= 0 else True)
        rows.append({"issue": ST.targets()[i] if i >= 0 else "TOTAL", "scorable": int(m.sum()), "top3": int((m & h3).sum()), "top1": int((m & h1).sum()), "top3_hours": float(Hh[m & h3].sum()), "top1_hours": float(Hh[m & h1].sum())})
    return pd.DataFrame(rows)


def compare_wifi(w, log=S.log) -> Dict[str, Any]:
    out, flag_rows, ew_rows = [], [], []
    ok_wifi, ok_other = [], []
    for s, (base, wifi) in PAIRS.items():
        _, sv_b, _ = load(base)
        _, sv_w, _ = load(wifi)
        cb = sv_b[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
        cw = sv_w[[f"cal_{i}" for i in range(S.K)]].to_numpy(float)
        nb, nw_ = named_by_issue(w, cb), named_by_issue(w, cw)
        m = nb.merge(nw_, on="issue", suffixes=("_step16", "_wifi"))
        m.insert(0, "input_set", s)
        out.append(m)
        wf = m[m.issue == "Wi-Fi"].iloc[0]
        ok_wifi.append(wf["top3_wifi"] > wf["top3_step16"])
        oth = m[~m.issue.isin(["TOTAL", "Wi-Fi"])]
        ok_other.append(bool(((oth["top3_wifi"] - oth["top3_step16"]) >= -2).all() and ((oth["top1_wifi"] - oth["top1_step16"]) >= -2).all()))
        for tag, c in (("step16", cb), ("wifi", cw)):
            fl = DM.fleet_flag(w, f"{s} {tag}", c, {"input_set": s, "variant": tag}, rankings=("probability",))
            ew_rows.append(fl)
    comp = pd.concat(out, ignore_index=True)
    ew = pd.concat(ew_rows, ignore_index=True)
    keep = bool(all(ok_wifi) and all(ok_other))
    dec = {"wifi_top3_improves_A3r": bool(ok_wifi[0]), "wifi_top3_improves_A4": bool(ok_wifi[1]), "no_other_issue_loses_more_than_2_A3r": ok_other[0], "no_other_issue_loses_more_than_2_A4": ok_other[1], "keep_wifi": keep}
    log(f"step 0(a) decision: {dec}")
    return {"comparison": comp, "early_warning": ew, "decision": dec}


# ------------------------------------------------------------------------------------------------ (b) calibration
def fit_iso(oof: pd.DataFrame, i: int, weeks) -> Any:
    m = oof["wk"].isin(weeks).to_numpy()
    s, y, wt = oof[f"oof_{i}"].to_numpy(float)[m], oof[f"t{i}"].to_numpy(float)[m], oof["weight"].to_numpy(float)[m]
    ok = ~np.isnan(s)
    if ok.sum() < 10 or y[ok].sum() < 3:
        return None
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
    iso.fit(s[ok], y[ok], sample_weight=wt[ok])
    return iso


def calibration_tables(use: Dict[str, str], log=S.log) -> Dict[str, Any]:
    """use: input set -> experiment name of the weekly run to calibrate. Returns per-issue pred/obs and reliability for 'all' and 'last4'."""
    rel, per = [], []
    for s, exp in use.items():
        r, sv, oof = load(exp)
        y = {i: sv[f"t{i}"].to_numpy(float) for i in range(S.K)}
        wt = sv["weight"].to_numpy(float)
        for tag, weeks in (("all training weeks (W22-W31)", list(range(22, 32))), ("last four training weeks (W28-W31)", [28, 29, 30, 31])):
            for i in range(S.K):
                iso = fit_iso(oof, i, weeks)
                raw = sv[f"raw_{i}"].to_numpy(float)
                p = iso.predict(raw) if iso is not None else np.full(len(raw), np.nan)
                ok = ~np.isnan(p)
                obs = float((wt[ok] * y[i][ok]).sum() / wt[ok].sum())
                pre = float((wt[ok] * p[ok]).sum() / wt[ok].sum())
                per.append({"input_set": s, "calibration": tag, "issue": S.ISSUES[i], "mean_predicted": pre, "observed_rate": obs, "predicted_over_observed": pre / obs if obs else np.nan})
                order = np.argsort(p[ok], kind="mergesort")
                pp, yy, ww = p[ok][order], y[i][ok][order], wt[ok][order]
                cw = np.cumsum(ww) / ww.sum()
                b = np.minimum((cw * 10).astype(int), 9)
                for k in range(10):
                    sel = b == k
                    if not sel.any():
                        continue
                    rel.append({"input_set": s, "calibration": tag, "issue": S.ISSUES[i], "bin": k + 1, "rows": int(sel.sum()), "weight": float(ww[sel].sum()), "mean_predicted": float(ww[sel].dot(pp[sel]) / ww[sel].sum()),
                                "observed_rate": float(ww[sel].dot(yy[sel]) / ww[sel].sum())})
    per = pd.DataFrame(per)
    per["abs_log_ratio"] = np.abs(np.log(per["predicted_over_observed"]))
    summ = per.groupby("calibration")["abs_log_ratio"].mean()
    best = summ.idxmin()
    log(f"step 0(b) calibration: mean |ln(predicted/observed)| {summ.to_dict()} -> {best}")
    return {"per_issue": per, "reliability": pd.DataFrame(rel), "summary": summ.to_dict(), "chosen": "last4" if best.startswith("last") else "all"}
