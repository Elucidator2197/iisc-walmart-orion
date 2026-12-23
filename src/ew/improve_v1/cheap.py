"""Analyses of improve_v1 that refit nothing: S8 (hours), S9 (the alert-budget curve), L3 (per-issue alert budgets), on the BASE scores (isotonic on the out-of-fold scores of W28-W31).

S8  hours of the validation tickets: no cap (BASE) against a cap of 30 days (720 h) per ticket and the median hours per ticket; how much the totals lean on a few very long tickets.
S9  tickets and hours caught by the weekly list at 0.1% .. 10% of the eligible PCs (with 95% intervals), so 0.25%, 1% and 5% are seen as points on the curve.
L3  per-issue alert budgets: the same total share of PCs is split across the 8 issues by the expected tickets per alert measured on the TRAINING weeks (out-of-fold scores, calibrated from the other eight weeks),
    each issue gets its own top-share list (a PC can be on several lists); a ticket is caught when its PC is on the list of one of its issues; against the one fleet list (one issue per PC) with the same total.
"""

from __future__ import annotations

import json
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from ew.compare_v1 import maint as MT
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.frame_v3b import rows as RW
from ew.improve_v1 import core as C
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S

CURVE = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.6, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.5, 10.0]


# ------------------------------------------------------------------------------------------------ S9
def s9(log=S.log) -> None:
    od = S.report_dir()
    if (od / "s9_budget_curve.csv").exists():
        return
    b = C.base()
    ctx = b.ctx
    key, named = MS.flag_choice(ctx, b.base_cal)
    r = np.where(ctx.has_row, ctx.row_of, 0)
    ok = ctx.flags[np.arange(len(ctx.t)), named[r]] & ctx.has_row
    rows = []
    cols, vecs = [], []
    for sh in CURVE:
        f = MS.flagged_fraction(ctx, key, sh)
        v = np.where(ctx.has_row, f[r], 0.0) * ok
        vecs.append(v)
    V = np.column_stack([x for v in vecs for x in (v, v * b.H)]) * ctx.has_row[:, None]
    B = MS.resample(ctx, V)
    n, h = float(ctx.has_row.sum()), float(b.H[ctx.has_row].sum())
    for j, sh in enumerate(CURVE):
        rows.append({"share_of_PCs_pct": sh, "tickets_caught": float(V[:, 2 * j].sum()), "tickets_lo": float(np.percentile(B[:, 2 * j], 2.5)), "tickets_hi": float(np.percentile(B[:, 2 * j], 97.5)),
                     "share_of_scorable_tickets": float(V[:, 2 * j].sum() / n), "hours_caught": float(V[:, 2 * j + 1].sum()), "hours_lo": float(np.percentile(B[:, 2 * j + 1], 2.5)),
                     "hours_hi": float(np.percentile(B[:, 2 * j + 1], 97.5)), "share_of_hours": float(V[:, 2 * j + 1].sum() / h), "median_days_of_warning": MS.warning_days(ctx, vecs[j] * ctx.has_row),
                     "tickets_per_percent_of_PCs": float(V[:, 2 * j].sum() / sh)})
    pd.DataFrame(rows).to_csv(od / "s9_budget_curve.csv", index=False)
    log("S9 budget curve saved")


# ------------------------------------------------------------------------------------------------ S8
def s8(log=S.log) -> None:
    od = S.report_dir()
    if (od / "s8_hours.csv").exists():
        return
    b = C.base()
    ctx = b.ctx
    Hraw = ctx.H
    ok_h = ~np.isnan(Hraw)
    cap = np.where(ok_h, np.minimum(np.nan_to_num(Hraw), 720.0), 0.0)
    vec = C.base_vectors()
    rows = []
    sc = ctx.has_row
    for name, Hv in (("no cap (BASE)", np.where(ok_h, Hraw, 0.0)), ("capped at 30 days per ticket", cap)):
        for k in C.VEC:
            V = np.column_stack([vec[k] * sc, vec[k] * Hv * sc])
            B = MS.resample(ctx, V)
            tot = Hv[sc].sum()
            rows.append({"hours": name, "measure": k, "tickets": float(V[:, 0].sum()), "hours_total": float(V[:, 1].sum()), "hours_lo": float(np.percentile(B[:, 1], 2.5)), "hours_hi": float(np.percentile(B[:, 1], 97.5)),
                         "share_of_all_hours": float(V[:, 1].sum() / tot), "all_scorable_hours": float(tot)})
    # median hours per ticket in the cells
    med = []
    for k in C.VEC:
        m = (vec[k] > 0.5) & sc & ok_h
        med.append({"measure": k, "tickets_with_hours": int(m.sum()), "median_hours": float(np.median(Hraw[m])) if m.any() else np.nan, "mean_hours": float(Hraw[m].mean()) if m.any() else np.nan})
    med.append({"measure": "all scorable tickets", "tickets_with_hours": int((sc & ok_h).sum()), "median_hours": float(np.median(Hraw[sc & ok_h])), "mean_hours": float(Hraw[sc & ok_h].mean())})
    pd.DataFrame(med).to_csv(od / "s8_median_hours.csv", index=False)
    pd.DataFrame(rows).to_csv(od / "s8_hours.csv", index=False)
    # dependence on a few very long tickets: the top 1% of the tickets' share of the hours, per issue (all validation tickets, first issue)
    out = []
    for i in range(-1, S.K):
        m = (ctx.t["prim"].to_numpy(int) == i) if i >= 0 else np.ones(len(ctx.t), bool)
        h = np.sort(np.nan_to_num(Hraw[m]))[::-1]
        n = len(h)
        k1 = max(1, int(np.ceil(0.01 * n)))
        k10 = max(1, int(np.ceil(0.10 * n)))
        out.append({"issue": S.SHORT[i] if i >= 0 else "all", "tickets": n, "hours": float(h.sum()), "top1pct_tickets": k1, "top1pct_share_of_hours": float(h[:k1].sum() / max(h.sum(), 1e-9)),
                    "top10pct_share_of_hours": float(h[:k10].sum() / max(h.sum(), 1e-9)), "longest_ticket_hours": float(h[0]), "median_hours": float(np.median(h)),
                    "hours_over_30_days": float(np.clip(h - 720.0, 0, None).sum()), "share_of_hours_over_30_days": float(np.clip(h - 720.0, 0, None).sum() / max(h.sum(), 1e-9))})
    pd.DataFrame(out).to_csv(od / "s8_dependence_on_long_tickets.csv", index=False)
    log("S8 hours saved")


# ------------------------------------------------------------------------------------------------ L3
def eligible_counts() -> Dict[pd.Timestamp, int]:
    el = RW.load_eligible(1)
    el = el[el["wk"].between(22, 31) & ~(el["any_excluded"] & ~el["case"])]
    n = el.groupby("ref_day").size()
    return {pd.Timestamp(k): int(v) for k, v in n.items()}


def cv_calibrated(rows: pd.DataFrame, oof: np.ndarray) -> np.ndarray:
    odf = pd.DataFrame({"wk": rows["wk"].to_numpy(), "weight": rows["weight"].to_numpy(float), **{f"t{i}": rows[f"t{i}"].to_numpy(int) for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    cal = np.full(oof.shape, np.nan)
    b = C.base()
    for fold, weeks in b.folds.items():
        held = np.isin(rows["wk"].to_numpy(), weeks)
        others = [w for w in range(22, 32) if w not in weeks]
        for i in range(S.K):
            iso = S0.fit_iso(odf, i, others)
            if iso is not None:
                cal[held, i] = iso.predict(oof[held, i])
    return cal


def training_yield(rows: pd.DataFrame, cal: np.ndarray, open_m: np.ndarray, grid: np.ndarray) -> np.ndarray:
    """[issues, len(grid)]: positive training rows of the issue per Saturday caught by its own top-share list, summed over the training Saturdays (share of the eligible PCs of each Saturday)."""
    n_el = eligible_counts()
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
            cum = np.cumsum(w[o]) / n * 100.0
            pos = np.cumsum(rows[f"t{i}"].to_numpy(float)[o])
            j = np.searchsorted(cum, grid, side="right")
            out[i] += np.where(j > 0, pos[np.clip(j - 1, 0, len(pos) - 1)], 0.0)
    return out


def allocate(Y: np.ndarray, grid: np.ndarray, total: float) -> np.ndarray:
    """Greedy split of `total` (% of PCs) across issues on the grid steps by the training yield gain of the next step."""
    step = grid[1] - grid[0]
    pos = np.zeros(S.K, int)
    left = int(round(total / step))
    for _ in range(left):
        gain = np.array([(Y[i, pos[i] + 1] - Y[i, pos[i]]) if pos[i] + 1 < Y.shape[1] else -1.0 for i in range(S.K)])
        pos[np.argmax(gain)] += 1
    return pos * step


def l3(log=S.log) -> None:
    od = S.report_dir()
    if (od / "l3_per_issue_budgets.csv").exists():
        return
    b = C.base()
    ctx = b.ctx
    tw, sel = b.train_world(b.tr)
    sub = b.tr.iloc[sel].reset_index(drop=True)
    cal_tr = cv_calibrated(sub, b.base_oof[sel])
    grid = np.arange(0, 5.0 + 1e-9, 0.025)
    Y = training_yield(sub, cal_tr, tw.open_m, grid)
    vecb = C.base_vectors()
    r = np.where(ctx.has_row, ctx.row_of, 0)
    w = ctx.rows["weight"].to_numpy(float)
    rows, alloc = [], []
    for total in (0.25, 1.0, 5.0):
        shares = allocate(Y, grid, total)
        f_i = []
        for i in range(S.K):
            if shares[i] <= 0:
                f_i.append(np.zeros(len(ctx.rows)))
                continue
            key = np.where(ctx.open_m[:, i] | np.isnan(b.base_cal[:, i]), -np.inf, b.base_cal[:, i])
            f_i.append(MS.flagged_fraction(ctx, key, shares[i]))
        F = np.column_stack(f_i)
        caught = np.zeros(len(ctx.t))
        for i in range(S.K):
            caught = np.maximum(caught, np.where(ctx.has_row, ctx.flags[:, i] * F[r, i], 0.0))
        n_el = sum(ctx.n_elig.values())
        pcs = float((w * F.max(1)).sum() / n_el * 100.0)
        vec = dict(vecb)
        key_name = {0.25: "c025", 1.0: "c1", 5.0: "c5"}[total]
        vec[key_name] = caught
        pdf = C.paired(vec, vecb)
        sm = C.summary(vec)
        rows.append({"total_budget_pct": total, "unique_pcs_flagged_pct": pcs, "tickets_caught": sm[f"{key_name}_tickets"], "tickets_lo": sm[f"{key_name}_tickets_lo"], "tickets_hi": sm[f"{key_name}_tickets_hi"],
                     "hours_caught": sm[f"{key_name}_hours"], "median_days_of_warning": sm[f"{key_name}_median_days_of_warning"],
                     "fleet_list_tickets": vecb[key_name].sum(), "fleet_list_hours": float((vecb[key_name] * b.H).sum()),
                     "diff_tickets": pdf[f"{key_name}_tickets_diff"], "diff_lo": pdf[f"{key_name}_tickets_diff_lo"], "diff_hi": pdf[f"{key_name}_tickets_diff_hi"],
                     "diff_hours": pdf[f"{key_name}_hours_diff"], "diff_hours_lo": pdf[f"{key_name}_hours_diff_lo"], "diff_hours_hi": pdf[f"{key_name}_hours_diff_hi"]})
        for i in range(S.K):
            mi = (b.prim == i) & ctx.has_row
            alloc.append({"total_budget_pct": total, "issue": S.SHORT[i], "budget_pct_of_PCs": float(shares[i]), "training_yield_at_budget": float(Y[i, int(round(shares[i] / 0.025))]) if shares[i] > 0 else 0.0,
                          "validation_tickets_of_issue": int(mi.sum()), "caught_by_issue_lists": float(caught[mi].sum()), "caught_by_fleet_list": float(vecb[key_name][mi].sum())})
    pd.DataFrame(rows).to_csv(od / "l3_per_issue_budgets.csv", index=False)
    pd.DataFrame(alloc).to_csv(od / "l3_allocation_by_issue.csv", index=False)
    log("L3 per-issue budgets saved")


def run(log=S.log) -> None:
    for fn in (s9, s8, l3):
        fn(log)
