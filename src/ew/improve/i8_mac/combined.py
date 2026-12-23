"""The combined weekly list (step 6): ONE list for the whole fleet (Windows + Macs) with the per-issue budgets split by platform in proportion to the training-week yield (tickets caught per alert), as 21b L3 split them by issue.

Units = platform x issue (8 Windows lists and the Mac lists of the issues the Mac model offers). The total budget T (0.25%, 1%, 5%) is a number of ALERTS per Saturday: T per cent of the eligible Windows PCs, the same count BASE spends
on Windows alone. Each unit's training yield curve counts the training positives caught per Saturday by its own top-x list, x in alerts as a per cent of the Windows PCs (a Mac list uses the Windows eligible counts as its
base); the greedy split gives each unit its share of T. Windows tickets are caught by Windows lists, Mac tickets by Mac lists; whole-fleet catch = both. BASE = the Windows-only list with all of T on Windows.
Intervals: Windows and Mac PCs are different PCs, so their 1,000 resamples (Poisson(1), seed 7) are independent and are added; differences are paired within each platform.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.frame_v3b import measures as MS
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve.i8_mac import models as MD
from ew.improve.i8_mac import settings as S
from ew.improve.i8_mac import world as WD
from ew.improve_v1 import cheap as CH
from ew.improve_v1 import core as C

KEYS = ("c025", "c1", "c5")
TOT = {"c025": 0.25, "c1": 1.0, "c5": 5.0}


def _block(ctx, H, vecs, scorable) -> np.ndarray:
    return np.column_stack([v for k in KEYS for v in (vecs[k], vecs[k] * H)]) * scorable[:, None]


def compute(mac: MD.Eval, W: WD.MacWorld, label: str, log=S.log, forced_share: Optional[float] = None) -> Dict[str, Any]:
    b = C.base()
    ctxw = b.ctx
    Hw = b.H
    # ---- training yield curves: Windows (BASE) and Mac, budget in alerts as a per cent of the Windows PCs
    cal_w = LS.cv_calibrated(b.tr, b.base_oof)
    Yw = CH.training_yield(b.tr, cal_w, PI.train_world_open(b.tr), LS.GRID)
    cal_m = LS.cv_calibrated(W.rows_t, mac.oof)
    Ym = WD.training_yield(W.rows_t, cal_m, W.train_open(), LS.GRID, CH.eligible_counts())
    units = np.vstack([Yw, Ym])
    shares_w: Dict[float, np.ndarray] = {}
    shares_m: Dict[float, np.ndarray] = {}
    for t in (0.25, 1.0, 5.0):
        if forced_share is None:
            a = WD.allocate_units(units, LS.GRID, t)
            shares_w[t], shares_m[t] = a[:S.K], a[S.K:]
        else:                                                           # sensitivity: the Macs get their share of the fleet as alerts, each platform splits its part by its own yield
            shares_w[t] = WD.allocate_units(Yw, LS.GRID, t * (1 - forced_share))
            shares_m[t] = WD.allocate_units(Ym, LS.GRID, t * forced_share)
    # ---- lists
    wd = LS.base_world()
    lists_w = wd.per_issue_vectors(b.base_cal, shares_w)
    lw_m = LS.ListWorld(W.lw.sat, W.lw.w, W.lw.open_m, dict(ctxw.n_elig), W.lw.row_of, W.lw.flags)         # Mac validation rows, budget base = the Windows eligible PCs of the Saturday
    lists_m = lw_m.per_issue_vectors(mac.cal, shares_m)
    ref = PI.base_ref()["lists"]
    scw = ctxw.has_row
    scm = W.ctx.has_row
    Vw, Vb, Vm = _block(ctxw, Hw, lists_w, scw), _block(ctxw, Hw, ref, scw), _block(W.ctx, W.H, lists_m, scm)
    Bw, Bb, Bm = MS.resample(ctxw, Vw), MS.resample(ctxw, Vb), MS.resample(W.ctx, Vm)
    out: Dict[str, Any] = {"label": label, "mac_method": mac.name, "shares_windows": {str(k): [float(x) for x in v] for k, v in shares_w.items()},
                           "shares_mac": {str(k): [float(x) for x in v] for k, v in shares_m.items()}}
    ci = lambda B, c: (float(np.percentile(B[:, c], 2.5)), float(np.percentile(B[:, c], 97.5)))
    for j, k in enumerate(KEYS):
        for m, nm in ((0, "tickets"), (1, "hours")):
            c = 2 * j + m
            base_v, win_v, mac_v = float(Vb[:, c].sum()), float(Vw[:, c].sum()), float(Vm[:, c].sum())
            rec = {"windows_only_base": base_v, "windows_inside": win_v, "mac_inside": mac_v, "whole_fleet": win_v + mac_v}
            d_win = Bw[:, c] - Bb[:, c]
            d_all = d_win + Bm[:, c]
            rec["windows_inside_minus_base"] = win_v - base_v
            rec["windows_inside_minus_base_ci"] = (float(np.percentile(d_win, 2.5)), float(np.percentile(d_win, 97.5)))
            rec["whole_fleet_minus_base"] = win_v + mac_v - base_v
            rec["whole_fleet_minus_base_ci"] = (float(np.percentile(d_all, 2.5)), float(np.percentile(d_all, 97.5)))
            rec["whole_fleet_ci"] = (float(np.percentile(Bw[:, c] + Bm[:, c], 2.5)), float(np.percentile(Bw[:, c] + Bm[:, c], 97.5)))
            rec["base_ci"] = ci(Bb, c)
            rec["mac_inside_ci"] = ci(Bm, c)
            out[f"{k}_{nm}"] = rec
        out[f"{k}_mac_alert_share_pct_of_total"] = float(shares_m[TOT[k]].sum() / TOT[k] * 100.0)
    np.savez_compressed(S.sub("combined") / f"vectors_{label}.npz", **{f"win_{k}": v for k, v in lists_w.items()}, **{f"mac_{k}": v for k, v in lists_m.items()})
    return out


def run(log=S.log) -> Dict[str, Any]:
    d = S.sub("combined")
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    W = MD.world()
    chosen = json.loads((S.report_dir() / "chosen_arm.json").read_text())["chosen"]
    results: Dict[str, Any] = {"chosen_arm": chosen}
    n_m, n_w = sum(W.ctx.n_elig.values()), sum(C.base().ctx.n_elig.values())
    f_mac = n_m / (n_m + n_w)
    results["mac_share_of_fleet_eligible"] = f_mac
    for label, key, name, forced in ((f"chosen_{chosen}", f"arm_{chosen}", f"chosen Mac arm {chosen}", None), ("A4_mac", "arm_A4_mac", "A4_mac (best readings arm)", None), ("hardware", "hardware", "hardware-model list", None),
                                     ("pooled", "pooled_mac", "pooled model", None), ("forced_A4_mac", "arm_A4_mac", "A4_mac with a forced proportional split", f_mac), (f"forced_{chosen}", f"arm_{chosen}", f"chosen arm {chosen} with a forced proportional split", f_mac),
                                     ("forced_hardware", "hardware", "hardware-model list with a forced proportional split", f_mac)):
        e = MD.load_eval(W, key, name)
        if key == "hardware":
            e.oof = hw_oof(W)
        elif key == "pooled_mac":
            e.oof = np.load(_pooled_oof_path(W))
        else:
            e.oof = np.load(_arm_oof(key))
        results[label] = compute(e, W, label, log, forced)
        r = results[label]
        log(f"combined list with {name}: whole-fleet catch at 1% {r['c1_tickets']['whole_fleet']:.0f} against BASE {r['c1_tickets']['windows_only_base']:.0f}; at 5% {r['c5_tickets']['whole_fleet']:.0f} against {r['c5_tickets']['windows_only_base']:.0f}; "
            f"Mac alert share at 5% {r['c5_mac_alert_share_pct_of_total']:.1f}%")
    (d / "result.json").write_text(json.dumps(results, indent=1, default=float))
    return results


def hw_oof(W: WD.MacWorld) -> np.ndarray:
    return MD.hardware_scores(W)[1]


def _arm_oof(key: str):
    """The out-of-fold chances of an arm come from its cached fit."""
    arm = key[4:]
    tr, va, cols = MD.arm_data(arm)
    k = MD.fit_key(tr, cols, S.SEED, f"{json.dumps(MD.xgb_params(), sort_keys=True, default=str)}|{list(S.MAC_ISSUES)}|{arm}")
    return S.sub("fits", k) / "oof.npy"


def _pooled_oof_path(W: WD.MacWorld):
    p = S.sub("pooled") / "oof_mac.npy"
    if not p.exists():
        raise FileNotFoundError("pooled out-of-fold chances of the Mac rows are not saved")
    return p
