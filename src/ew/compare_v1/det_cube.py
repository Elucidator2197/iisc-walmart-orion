"""The inputs of every detector of compare_v1, computed once (resumable, a table at a time).

For each daily reading table of the mixed architecture (13 tables + the 2 change series, 149 columns in 12 families) the readings of the whole fleet are read as in the mixed_v2 pass (count columns on log(1 + value),
peers = same hardware model that day, column minimums = those of mixed_v2: results/mixed_v2/scores_top/col_min_full.json). For a list of (PC, alert day) pairs the pass then writes, per column:
  Zb28, Zo28   the capped-at-10 distance of the day before the alert day from its own 28-day baseline: larger of own and peer distance (both), own only (the built robust z-score before the family step)
  Zb14, Zo14   the same with a 14-day own baseline
  CUS          the CUSUM statistic over the 7 days before the alert day (two-sided, standardised by the PC's own median and MAD of the 28 days before those 7 days, scale at least the column minimum),
               for the four settings (h, k) in {4, 5} x {0.5, 1}: the largest CUSUM value reached, the sum being reset to 0 whenever it exceeds h
Pairs = the 137,574 frame rows (train and validation Saturdays) followed by 200,000 random scorable PC-days of the 70 TRAINING alert days (25 May - 2 Aug) of the whole fleet (the training rows of IF, LOF, ECOD
and the autoencoder; seed 0). Nothing dated after 6 Sep is read. Output (results/compare_v1/det/cube/): pairs.parquet, cube_<table>.npz (float16).
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
from numba import njit, prange

from ew import algos
from ew.algos.detector.cusum import _cusum
from ew.algos.detector.robust_zscore_capped import _distances, _window
from ew.compare_v1 import settings as S
from ew.direct import data as DT
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.mixed import scores as SC1
from ew.mixed import scores_v2 as V2
from ew.mixed import settings as MS_

N_FIT = 200_000
CUS_SETTINGS = [(4.0, 0.5), (4.0, 1.0), (5.0, 0.5), (5.0, 1.0)]
OWN = (28, 14)
MIN_N = 7


def cdir():
    return S.sub("det", "cube")


@njit(parallel=True, cache=True)
def pair_kernel(A, pi, pt, PM, PD, PN, model_of, col_min, with_all, out_b28, out_o28, out_b14, out_o14, out_cus, ks, hs):
    n = pi.shape[0]
    C = A.shape[1]
    for p in prange(n):
        i, t = pi[p], pt[p]
        tc = t + 28
        m = model_of[i]
        buf = np.empty(28)
        dev = np.empty(28)
        hist = np.empty(28)
        h14 = np.empty(14)
        b14 = np.empty(14)
        d14 = np.empty(14)
        win = np.empty(7)
        hist34 = np.empty(28)
        for c in range(C):
            x = A[i, c, tc]
            if np.isnan(x):
                out_b28[p, c] = np.nan
                out_o28[p, c] = np.nan
                out_b14[p, c] = np.nan
                out_o14[p, c] = np.nan
                for q in range(out_cus.shape[2]):
                    out_cus[p, c, q] = np.nan
            else:
                if m >= 0:
                    pm, pd_, pn = np.float64(PM[t, m, c]), np.float64(PD[t, m, c]), PN[t, m, c]
                else:
                    pm, pd_, pn = np.nan, np.nan, 0
                for k in range(28):
                    hist[k] = A[i, c, tc - 28 + k]
                zo, zb = _distances(np.float64(x), hist, buf, dev, pm, pd_, pn, MIN_N, col_min[c])
                out_o28[p, c] = min(zo, 10.0) if not np.isnan(zo) else np.nan
                out_b28[p, c] = min(zb, 10.0) if not np.isnan(zb) else np.nan
                if with_all:
                    for k in range(14):
                        h14[k] = A[i, c, tc - 14 + k]
                    zo, zb = _distances(np.float64(x), h14, b14, d14, pm, pd_, pn, MIN_N, col_min[c])
                    out_o14[p, c] = min(zo, 10.0) if not np.isnan(zo) else np.nan
                    out_b14[p, c] = min(zb, 10.0) if not np.isnan(zb) else np.nan
                else:
                    out_o14[p, c] = np.nan
                    out_b14[p, c] = np.nan
            if with_all:
                for k in range(7):
                    win[k] = A[i, c, tc - 6 + k]
                for k in range(28):
                    j = tc - 34 + k
                    hist34[k] = A[i, c, j] if j >= 0 else np.nan
                med, mad = _window(hist34, buf, dev, MIN_N)
                if np.isnan(med):
                    for q in range(out_cus.shape[2]):
                        out_cus[p, c, q] = np.nan
                else:
                    scale = max(mad, col_min[c])
                    for q in range(out_cus.shape[2]):
                        out_cus[p, c, q] = _cusum(win, med, scale, ks[q], hs[q])
            else:
                for q in range(out_cus.shape[2]):
                    out_cus[p, c, q] = np.nan


def build_pairs(log=S.log) -> pd.DataFrame:
    p = cdir() / "pairs.parquet"
    if p.exists():
        return pd.read_parquet(p)
    parts = []
    for blk in ("train", "validation"):
        r = DT.load_block(1, blk, [])
        parts.append(pd.DataFrame({"pc_key": r["pc_key"].to_numpy(), "day": pd.to_datetime(r["ref_day"]).to_numpy().astype("datetime64[ns]"), "wk": r["wk"].to_numpy(), "block": blk, "kind": "frame"}))
    fr = pd.concat(parts, ignore_index=True)
    u, sel, scor, codes, n_models = SC1.universe_info(None)
    pos = pd.Series(np.arange(len(u)), index=u)
    row_of = np.full(len(u), -1, dtype=np.int64)
    row_of[sel] = np.arange(len(sel))
    pp = pos.reindex(fr["pc_key"]).to_numpy()
    ri = np.where(np.isnan(pp), -1, row_of[np.where(np.isnan(pp), 0, pp).astype(np.int64)])
    t = ((pd.to_datetime(fr["day"]) - MS_.TRAIN_FIRST).dt.days).to_numpy()
    ok = (ri >= 0) & (t >= 0) & (t < MS_.N_AD)
    ok[ok] &= scor[ri[ok], t[ok]]                                              # a PC-day that is not scorable has no family score
    fr["i"] = np.where(ok, ri, -1)
    fr["t"] = np.where(ok, t, -1)
    # the fit sample: scorable PC-days of the 70 training alert days, whole fleet
    rng = np.random.RandomState(S.SEED)
    ii, tt = np.nonzero(scor[:, :MS_.VAL_AD0])
    pick = rng.choice(len(ii), N_FIT, replace=False)
    fs = pd.DataFrame({"pc_key": u[sel[ii[pick]]].to_numpy(), "day": pd.to_datetime(MS_.TRAIN_FIRST) + pd.to_timedelta(tt[pick], unit="D"), "kind": "fit", "i": ii[pick], "t": tt[pick]})
    fs["wk"] = pd.to_datetime(fs["day"]).dt.isocalendar().week.astype(int).to_numpy()
    fs["block"] = "train"
    out = pd.concat([fr, fs], ignore_index=True)
    out["i"] = out["i"].astype(np.int64)
    out["t"] = out["t"].astype(np.int64)
    out.to_parquet(p, index=False)
    log(f"detector pairs: {int((out['kind'] == 'frame').sum()):,} frame rows ({int((fr['i'] >= 0).sum()):,} scorable) + {N_FIT:,} fit PC-days")
    return out


def run(log=S.log, only: List[str] = None) -> None:
    S.check_disk("detector cube")
    t0 = time.time()
    pairs = build_pairs(log)
    plan = F.Plan(1)
    cf = SC1.column_family()
    fam = SC1.family_keys()
    cnt = V2.count_columns()
    u, sel, scor, codes, n_models = SC1.universe_info(None)
    order, seg, max_seg = SC1.segments(codes, n_models)
    meta = json.loads((V2.tdir() / "col_min_full.json").read_text())
    cmin_of = {(r["table"], r["column"]): float(r["col_min"]) for r in meta["columns"]}
    tables = [(sn, plan.cols[sn]) for sn in plan.spec_names] + [("changes", SC1.CHANGE_COLS)]
    todo = [(sn, cols) for sn, cols in tables if not (cdir() / f"cube_{sn}.npz").exists() and (not only or sn in only)]
    log(f"detector cube: {len(pairs):,} pairs, {len(todo)} of {len(tables)} tables to read; estimate about 25 min, 20 GB of memory, 1 GB of disk; free disk {S.free_gb():.1f} GB")
    if not todo:
        return
    pcs = pd.Index(u[sel])
    con = SC1.connect(pcs.to_numpy())
    det = algos.build("detector", "robust_zscore_capped", None, S.SEED)
    tcs = np.arange(MS_.N_AD, dtype=np.int64) + MS_.OWN_DAYS
    P = len(pairs)
    pi = pairs["i"].to_numpy()
    pt = pairs["t"].to_numpy()
    valid = pi >= 0
    with_all = (pairs["kind"] == "frame").to_numpy()
    ks = np.array([k for h, k in CUS_SETTINGS])
    hs = np.array([h for h, k in CUS_SETTINGS])
    for sn, cols in todo:
        S.check_disk(f"table {sn}")
        t1 = time.time()
        A = SC1.read_changes(con, pcs) if sn == "changes" else SC1.read_table(con, plan, sn, pcs)
        is_cnt = [c in set(cnt.get(sn, [])) for c in cols]
        for j, flag in enumerate(is_cnt):
            if flag:
                A[:, j, :] = np.log1p(np.maximum(A[:, j, :], 0.0))
        t_read = time.time() - t1
        PM, PD, PN = det.peer_stats(A, tcs, order, seg, max_seg)
        cmin = np.array([cmin_of[(sn, c)] for c in cols], dtype=np.float64)
        C = len(cols)
        o = {k: np.full((P, C), np.nan, dtype=np.float32) for k in ("b28", "o28", "b14", "o14")}
        cus = np.full((P, C, 4), np.nan, dtype=np.float32)
        idx = np.flatnonzero(valid)
        sl = 100_000
        for a in range(0, len(idx), sl):
            j = idx[a:a + sl]
            ob = {k: np.full((len(j), C), np.nan, dtype=np.float32) for k in o}
            oc = np.full((len(j), C, 4), np.nan, dtype=np.float32)
            pair_kernel(A, np.ascontiguousarray(pi[j]), np.ascontiguousarray(pt[j]), PM, PD, PN, codes, cmin, True, ob["b28"], ob["o28"], ob["b14"], ob["o14"], oc, ks, hs)
            for k in o:
                o[k][j] = ob[k]
            cus[j] = oc
        # the 14-day and CUSUM columns are only meaningful for the frame rows (the fit sample uses b28 only); they are computed for all pairs here, which costs little
        np.savez(cdir() / f"cube_{sn}.npz", b28=o["b28"].astype(np.float16), o28=o["o28"].astype(np.float16), b14=o["b14"].astype(np.float16), o14=o["o14"].astype(np.float16), cus=cus.astype(np.float16),
                 columns=np.array(cols), family=np.array([cf[sn][c] for c in cols]), is_count=np.array(is_cnt))
        log(f"  {sn}: {C} columns, read {t_read:.0f} s, pairs {time.time() - t1 - t_read:.0f} s; free disk {S.free_gb():.1f} GB")
        del A, PM, PD, PN, o, cus
    con.close()
    log(f"detector cube done in {time.time() - t0:.0f} s")
