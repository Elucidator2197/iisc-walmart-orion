"""The pooled arm (step 3): Windows and Mac rows in ONE model per issue.

Rows: the Windows frame_v3b rows (A4, 924 inputs) and the Mac rows. Inputs: the 924 Windows inputs (a Mac row gets its own value where the input passed the Mac input rules, and a missing value otherwise: the Windows-only
inputs are marked missing, not imputed), the Mac-only inputs (Apple model one-hots and the MACX group; missing on Windows rows) and the flag `is_mac`. Missing values of the Windows-only, Mac-only and profile-recode inputs are
left to XGBoost (`native_missing_columns`); the median imputer fills the rest as everywhere. Same setting, same seed, same five out-of-fold folds (a week is held out for both platforms), calibration per platform on W28-W31.
Compared on the Mac validation tickets (against the Mac-only arm and the baselines) AND on the Windows validation tickets (against BASE; the loss may not exceed the single-seed spread of the main list).
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.compare_v1 import maint as MT
from ew.direct import data as DT
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import models as MD
from ew.improve.i8_mac import settings as S
from ew.improve_v1 import core as C

A4 = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
MAC_SHARED_GROUPS = ["CORE", "EVENTS", "NEW", "PROFILE", "HISTORY"]


def mac_matrix(block: str, wcols: List[str]) -> pd.DataFrame:
    """Mac rows in the column layout of the pooled model: the Windows inputs (Mac value where the input passed the Mac rules, else missing), then the Mac-only inputs."""
    rec = FR.record()
    mac_kept = {c for g in MAC_SHARED_GROUPS for c in rec["kept"][g]}
    cand = {}
    for g in FR.GROUPS:
        x = pd.read_parquet(FR.fdir() / f"candidates_{block}_raw_{g}.parquet").drop(columns=["row"])
        for c in x.columns:
            cand[c] = x[c].to_numpy(np.float32)
    n = len(pd.read_parquet(FR.fdir() / f"rows_{block}.parquet", columns=["pc_key"]))
    out = {c: (cand[c] if (c in mac_kept and c in cand) else np.full(n, np.nan, np.float32)) for c in wcols}
    mac_only = [c for g in ("PROFILE", "MACX") for c in rec["kept"][g] if c not in set(wcols)]
    for c in mac_only:
        out[c] = cand[c]
    return pd.DataFrame(out), mac_only, mac_kept


def run(log=S.log) -> Dict[str, Any]:
    d = S.sub("pooled")
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    t0 = time.time()
    b = C.base()
    W = MD.world()
    wcols = list(b.cols)
    rec = FR.record()
    trm, mac_only, mac_kept = mac_matrix("train", wcols)
    vam, _, _ = mac_matrix("validation", wcols)
    keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]
    cols = wcols + mac_only + ["is_mac"]

    def stack(win: pd.DataFrame, mac_rows: pd.DataFrame, mac_x: pd.DataFrame) -> pd.DataFrame:
        w = win[keys + wcols].copy()
        for c in mac_only:
            w[c] = np.float32(np.nan)
        w["is_mac"] = np.float32(0.0)
        m = mac_rows[keys].copy()
        for c in wcols + mac_only:
            m[c] = mac_x[c].to_numpy(np.float32)
        m["is_mac"] = np.float32(1.0)
        return pd.concat([w[keys + cols], m[keys + cols]], ignore_index=True)

    tr = stack(b.tr, W.rows_t, trm)
    va = stack(b.va, W.rows_v, vam)
    native = [j for j, c in enumerate(cols) if (c in mac_only) or (c in set(wcols) and c not in mac_kept)]
    nW_t, nW_v = len(b.tr), len(b.va)
    log(f"pooled arm: {len(tr):,} training rows ({nW_t:,} Windows + {len(W.rows_t):,} Mac), {len(cols)} inputs ({len(native)} left to XGBoost as missing, {len(mac_only)} Mac-only, is_mac); about 6 min, 0.1 GB of disk")
    raw, oof, fs = MD.fit_scores(tr, va, cols, issues=list(range(S.K)), native=native, tag="pooled", log=log)
    raw_w, raw_m = raw[:nW_v], raw[nW_v:]
    oof_w, oof_m = oof[:nW_t], oof[nW_t:]
    np.save(d / "oof_mac.npy", oof_m)
    # ---- Windows side (against BASE)
    cal_w = MT.apply_cal(MT.calibrate(oof_w, b.tr, S.CAL_WEEKS), raw_w)
    wd = LS.base_world()
    cal_tr = LS.cv_calibrated(b.tr, oof_w)
    shares_w = LS.allocate_shares(b.tr, cal_tr, PI.train_world_open(b.tr))
    lists_w = wd.per_issue_vectors(cal_w, shares_w)
    fleet_w = wd.fleet_vectors(cal_w)
    ref = PI.base_ref()
    win = {"main": LS.summary(lists_w), "fleet": LS.summary(fleet_w), "main_vs_base": LS.paired(lists_w, ref["lists"]), "fleet_vs_base": LS.paired(fleet_w, ref["fleet"])}
    np.savez_compressed(d / "windows_vectors.npz", **{f"main_{k}": v for k, v in lists_w.items()}, **{f"fleet_{k}": v for k, v in fleet_w.items()})
    np.save(d / "windows_cal.npy", cal_w.astype(np.float32))
    # ---- Mac side
    cal_m = MD.calibrate(oof_m, W.rows_t, raw_m)
    cv = MD.cv_top3(W, W.rows_t, oof_m)
    e = MD.evaluate(W, "pooled model (Windows + Mac rows, is_mac flag)", raw_m, cal_m, oof_m, W.rows_t)
    MD.save_eval(e, "pooled_mac")
    res = {"n_train_rows": len(tr), "n_inputs": len(cols), "n_native_missing": len(native), "n_mac_only": len(mac_only), "fit_seconds": fs, "windows": win, "mac_cv": cv, "seconds": time.time() - t0}
    (d / "result.json").write_text(json.dumps(res, indent=1, default=float))
    v = win["main_vs_base"]
    log("pooled, Windows against BASE (main list): " + ", ".join(f"{k} {v[f'{k}_tickets_diff']:+.0f} [{v[f'{k}_tickets_diff_lo']:+.0f}, {v[f'{k}_tickets_diff_hi']:+.0f}]" for k in ("h3", "c1", "c5")) + f"; {res['seconds']:.0f} s")
    return res
