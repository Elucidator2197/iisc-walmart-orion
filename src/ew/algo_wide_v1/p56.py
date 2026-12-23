"""Parts 5 (calibration) and 6 (alert list) on the winner of part 1 (the current XGBoost unless the decision rule of part 1 replaced it; a seed or 5-seed-average winner is represented by its seed-0 fit, which
has all five out-of-fold folds).

Part 5: method {isotonic, Platt, none} x calibration weeks {last 2, 4, 6 training weeks}. Main Br: Brier score (frame weights, mean over the 8 issues) on the held-out training weeks of each of the 5 folds, the
calibrator fitted on the last N weeks among the OTHER training weeks' out-of-fold scores. Guard A and B on validation (calibrator on the last N weeks W31 back).
Part 6: no refit. Lists on the winner's calibrated scores: fleet list vs share per issue; shares set by {training yield per alert (current L3), training ticket count, equal}; floor per issue {0, 0.05% of PCs};
at 0.25%, 1%, 5%. Main B."""

from __future__ import annotations

import json
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import decide as DC
from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import measure as M
from ew.algo_wide_v1 import seeds as SE
from ew.algo_wide_v1 import settings as S
from ew.improve_v1 import core as IC


def winner(part: str = "p1", arch: str = "direct") -> Dict[str, Any]:
    dec = pd.read_csv(S.report_dir() / f"decision_{part}_{arch}.csv")
    win = dec[dec.get("replaces_current", False) == True] if "replaces_current" in dec else dec.iloc[0:0]
    E = EN.engine(arch)
    if len(win):
        name = win.iloc[0]["name"]
        key = name.split(":")[0]
        fam, cid = (key.split("_")[0], "_".join(key.split("_")[1:])) if "_" in key and key != "XGB_cur" else (key, None)
        if key == "XGB_cur":
            fam, cid = "XGB", "cur"
        if cid is None:
            fam, cid = key, EN.Store(part, arch, key, "_records").get("family")["chosen"]
    else:
        name, fam, cid = "current (kept)", "XGB", "cur"
    d = E.cdir(part, fam, cid)
    return {"name": name, "family": fam, "id": cid, "oof": np.load(d / "oof.npy").astype(float), "raw": E.valid_raw(part, fam, cid, 0)}


def brier(E, oof, kind, weeks_N):
    """Mean over issues of the weighted Brier score on the held-out weeks of the 5 folds."""
    tr = E.data.train
    wk = E.data.wk
    out = np.zeros(S.K)
    num = np.zeros(S.K)
    den = np.zeros(S.K)
    for k, weeks in enumerate(E.fold_weeks):
        held = np.isin(wk, weeks)
        pool = [w for w in range(S.TRAIN_WEEKS[0], S.TRAIN_WEEKS[1] + 1) if w not in weeks][-weeks_N:]
        o = oof.copy()
        cal = IC.apply_calibration(kind, o, tr, o[held], pool) if kind != "none" else o[held]
        for i in range(S.K):
            y = E.data.Y[held, i].astype(float)
            w = E.wt[held]
            num[i] += (w * (cal[:, i] - y) ** 2).sum()
            den[i] += w.sum()
    return float(np.mean(num / den))


def run_p5(log=S.log) -> pd.DataFrame:
    st = EN.Store("p5")
    if st.has("table"):
        return pd.DataFrame(st.get("table")["rows"])
    E = EN.engine("direct")
    W = winner()
    ref = M.base_vectors()
    rows = []
    for kind in ("isotonic", "platt", "none"):
        for n in (2, 4, 6):
            if kind == "none" and n != 4:
                continue
            weeks = list(range(S.TRAIN_WEEKS[1] - n + 1, S.TRAIN_WEEKS[1] + 1))
            br = brier(E, W["oof"], kind, n)
            cal = IC.apply_calibration(kind, W["oof"], E.data.train, W["raw"], weeks)
            vec = M.vectors(cal)
            sm, pr = M.summary(vec), M.paired(vec, ref)
            rows.append({"method": kind, "weeks": f"last {n}" if kind != "none" else "-", "brier_heldout_training": br, "A_tickets": sm["h3_tickets"], "A_hours": sm["h3_hours"], "B_tickets": sm["c1_tickets"], "B_hours": sm["c1_hours"],
                         "A_diff": pr["h3_tickets_diff"], "A_lo": pr["h3_tickets_diff_lo"], "A_hi": pr["h3_tickets_diff_hi"], "B_diff": pr["c1_tickets_diff"], "B_lo": pr["c1_tickets_diff_lo"], "B_hi": pr["c1_tickets_diff_hi"]})
            log(f"  p5 {kind} last {n}: Brier {br:.5f}, A {sm['h3_tickets']:.0f}, B {sm['c1_tickets']:.0f}")
    df = pd.DataFrame(rows)
    cur = df[(df.method == "isotonic") & (df.weeks == "last 4")].iloc[0]
    df["brier_diff_vs_current"] = df["brier_heldout_training"] - cur["brier_heldout_training"]
    df.to_csv(S.report_dir() / "part5_calibration.csv", index=False)
    st.put("table", {"rows": df.to_dict("records"), "winner": W["name"]})
    return df


def alloc(rule: str, total: float, floor: float, counts: np.ndarray, l3: Dict[float, np.ndarray]) -> np.ndarray:
    if rule == "yield":
        base = l3[total].copy()
        w = base / max(base.sum(), 1e-12)
    elif rule == "count":
        w = counts / counts.sum()
    else:
        w = np.full(S.K, 1.0 / S.K)
    f = min(floor, total / S.K)
    return f + (total - S.K * f) * w


def run_p6(log=S.log) -> pd.DataFrame:
    st = EN.Store("p6")
    if st.has("table"):
        return pd.DataFrame(st.get("table")["rows"])
    E = EN.engine("direct")
    W = winner()
    cal = E.calibrate(W["oof"], W["raw"])
    l3 = M.l3_shares()
    counts = E.data.Y.sum(0).astype(float)
    cur_vec = M.vectors(cal)
    rows = []
    for rule in ("yield", "count", "equal"):
        for floor in (0.0, 0.05):
            shares = {t: alloc(rule, t, floor, counts, l3) for t in S.L3_TOTALS}
            vec = M.vectors(cal, shares)
            sm = M.summary(vec)
            for t, k in ((0.25, "c025"), (1.0, "c1"), (5.0, "c5")):
                d = vec[k] - cur_vec[k]
                V = np.column_stack([d, d * E.b.H]) * E.b.ctx.has_row[:, None]
                B = IC._boot(V)
                rows.append({"list": f"share per issue, shares by {rule}", "floor_pct": floor, "budget_pct": t, "tickets": sm[f"{k}_tickets"], "hours": sm[f"{k}_hours"], "diff": float(V[:, 0].sum()),
                             "lo": float(np.percentile(B[:, 0], 2.5)), "hi": float(np.percentile(B[:, 0], 97.5))})
    sm = M.summary(cur_vec)
    for t, k in ((0.25, "f025"), (1.0, "f1"), (5.0, "f5")):
        d = cur_vec[k] - cur_vec[{"f025": "c025", "f1": "c1", "f5": "c5"}[k]]
        V = np.column_stack([d, d * E.b.H]) * E.b.ctx.has_row[:, None]
        B = IC._boot(V)
        rows.append({"list": "one fleet list (one issue per PC)", "floor_pct": 0.0, "budget_pct": t, "tickets": float(cur_vec[k][E.b.ctx.has_row].sum()), "hours": float((cur_vec[k] * E.b.H)[E.b.ctx.has_row].sum()),
                     "diff": float(V[:, 0].sum()), "lo": float(np.percentile(B[:, 0], 2.5)), "hi": float(np.percentile(B[:, 0], 97.5))})
    df = pd.DataFrame(rows)
    df.to_csv(S.report_dir() / "part6_lists.csv", index=False)
    st.put("table", {"rows": rows, "winner": W["name"]})
    return df
