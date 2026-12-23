"""Part 4 of algo_wide_v1: detectors of the mixed architecture. The detector inputs ('cube': capped distances of every PC-day from its own 28/14-day baseline and its peers, and CUSUM statistics) are rebuilt into THIS
contest's folder with the compare_v1 code (patched to write here). Each setting gives the 12 family scores of the frame rows; the F3 fusion (XGBoost, step-16 setting, + profile + history) is fitted on them and A and B
are measured on validation. Setting choice per detector: stability S (mean Spearman of the PC rankings across the 5 training folds, no tickets); deterministic detectors tie at S = 1, the tie goes to the best
cross-validation A of the fusion on the training folds.
What the rebuilt cube can and cannot reach (owner's cut and a limit of the inputs): robust z-score own baseline {14, 28} (42 days is not in the cube), compare {own, larger of own and peer} (peer only is not in
the cube), cap {3, 5, 10}, family score {max, mean of top 3} = 24 of the brief's 108; the minimum scale is fixed (the column minimums of mixed_v2). CUSUM: the four (h, k) in {4, 5} x {0.5, 1}. ECOD: 28-day baseline.
Isolation Forest 6 of 27, LOF 4 of 8, autoencoder 4 of 36 (fixed random subsets, seed 42; 21-W-REDUCE). RZ 8 of 24 (the current setting always in), CUSUM all 4, ECOD both baselines."""

from __future__ import annotations

import itertools
import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import decide as DC_
from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import measure as M
from ew.algo_wide_v1 import settings as S
from ew.compare_v1 import det as D1
from ew.compare_v1 import det_cube as DCUBE
from ew.compare_v1 import settings as CS


def _patch():
    DCUBE.cdir = lambda: S.sub("p4", "cube")
    CS.log = S.log
    CS.FLOOR_GB = S.FLOOR_GB


_patch()
CAP_MAX = 10.0
GRIDS = {
    "RZ": {"own_days": [14, 28], "compare": ["own", "both"], "cap": [3, 5, 10], "combine": ["max", "mean3"]},
    "CUSUM": {"h": [4, 5], "k": [0.5, 1]},
    "ECOD": {"own_days": [14, 28]},
    "IF": {"n_estimators": [100, 200, 500], "max_samples": [256, 1024, 4096], "max_features": [0.5, 0.75, 1.0]},
    "LOF": {"n_neighbors": [10, 20, 50, 100], "metric": ["euclidean", "manhattan"]},
    "AE": {"layers": [[128, 32, 128], [64, 16, 64], [32, 8, 32]], "learning_rate": [1e-3, 3e-4], "dropout": [0.0, 0.1, 0.2], "epochs": [20, 50]},
}
N_PICK = {"RZ": 8, "IF": 6, "LOF": 4, "AE": 4}      # 21-W-REDUCE (owner, 4 Nov): fixed random subsets, seed 42; CUSUM has 4 combinations only (all 4 run), ECOD both baselines (14 and 28 days)
CURRENT = {"RZ": {"own_days": 28, "compare": "both", "cap": 5, "combine": "max"}}   # read from the registered run mixed_v2_F3_20261030_145545: own_days 28, distance own_and_peer, cap 5, top_k 1 (largest column score), min_values 7, column minimum = 25th percentile; no other detector is in that run
ORDER = ["RZ", "CUSUM", "ECOD", "IF", "LOF", "AE"]


def settings_of(a: str) -> List[Dict[str, Any]]:
    keys = list(GRIDS[a])
    allv = [dict(zip(keys, v)) for v in itertools.product(*[GRIDS[a][k] for k in keys])]
    if a in N_PICK:
        perm = np.random.RandomState(42).permutation(len(allv))
        pick = [allv[i] for i in sorted(perm[:N_PICK[a]])]
        cur = CURRENT.get(a)
        if cur is not None and cur not in pick:
            pick[-1] = cur                                   # the current setting is always in
        allv = pick
    return allv


def rz_scores(cube, st):
    key = ("b" if st["compare"] == "both" else "o") + str(st["own_days"])
    out = np.full((len(cube.frame_idx), 12), np.nan, dtype=np.float32)
    A = cube.arr[key][cube.frame_idx].astype(np.float32)
    for f in range(12):
        Z = np.minimum(A[:, cube.fam_cols[f]], float(st["cap"]))
        if st["combine"] == "max":
            with np.errstate(all="ignore"):
                m = np.nanmax(np.where(np.isnan(Z), -1, Z), axis=1)
            out[:, f] = np.where(m < 0, np.nan, m)
        else:
            Zs = np.sort(np.where(np.isnan(Z), -1, Z), axis=1)[:, ::-1][:, :3]
            n = (Zs >= 0).sum(1)
            out[:, f] = np.where(n > 0, np.where(Zs >= 0, Zs, 0).sum(1) / np.maximum(n, 1), np.nan)
    return out


def ml_task(algo: str, params: Dict[str, Any], f: int, drop_weeks, which: str, key: str = "b28"):
    from threadpoolctl import threadpool_limits
    from ew import algos
    with threadpool_limits(limits=1):
        cube = D1._CUBE.get("c") or D1._CUBE.setdefault("c", D1.Cube())
        t0 = time.time()
        fi = cube.fit_idx
        if drop_weeks:
            fi = fi[~np.isin(cube.fit_wk, drop_weeks)]
        Xf, has = cube.family_input(f, fi, key)
        det = algos.build("detector", D1.PLUG[algo], params, S.SEED).fit(Xf[has])
        idx = cube.eval_idx if which == "eval" else cube.frame_idx
        X, hs = cube.family_input(f, idx, key)
        sc = np.full(len(idx), np.nan, dtype=np.float32)
        sc[hs] = det.score(X[hs]).astype(np.float32)
        return f, drop_weeks, sc, time.time() - t0


def run_ml(cube, algo, st):
    from joblib import Parallel, delayed
    from ew.frame_v3b import settings as FS
    params = {**st, "n_jobs": 1} if algo in ("IF", "LOF") else dict(st)
    key = "b28"
    if algo == "ECOD":
        key, params = f"b{st['own_days']}", {}
    if algo == "AE":
        params = {"layers": st["layers"], "learning_rate": st["learning_rate"], "dropout": st["dropout"], "epochs": st["epochs"]}
    folds = FS.fv()["oof_folds"]
    res = Parallel(n_jobs=S.WORKERS, backend="loky")(delayed(ml_task)(algo, params, f, list(w), "eval", key) for f in range(12) for w in folds.values())
    stab = [D1.spearman_mean([r[2] for r in res if r[0] == f]) for f in range(12)]
    full = Parallel(n_jobs=S.WORKERS, backend="loky")(delayed(ml_task)(algo, params, f, None, "frame", key) for f in range(12))
    Fm = np.full((len(cube.frame_idx), 12), np.nan, dtype=np.float32)
    for f, _, sc, _ in full:
        Fm[:, f] = sc
    Fm[~cube.valid[cube.frame_idx]] = np.nan
    return Fm, float(np.nanmean(stab))


def run(log=S.log):
    from ew.algo_wide_v1 import seeds as SE
    st = EN.Store("p4", "_final")
    if st.has("final"):
        return st.get("final")
    t0 = time.time()
    S.check_disk("p4")
    if not (DCUBE.cdir() / "pairs.parquet").exists() or len(list(DCUBE.cdir().glob("cube_*.npz"))) < 6:
        DCUBE.run(log)
    cube = D1.Cube()
    E = EN.engine("mixed")
    ref = SE.mixed_ref()
    recs = EN.Store("p4", "settings")
    for a in ORDER:
        for si, s in enumerate(settings_of(a)):
            key = f"{a}_{si:02d}"
            if recs.has(key):
                continue
            S.check_disk(f"p4 {a}")
            t1 = time.time()
            if a == "RZ":
                Fm, stab = rz_scores(cube, s), 1.0
            elif a == "CUSUM":
                Fm, stab = D1.cusum_scores(cube, s), 1.0
            else:
                Fm, stab = run_ml(cube, a, s)
            Fm[~cube.valid[cube.frame_idx]] = np.nan
            fu = D1.fusion(cube, Fm, log)
            cv = E.cv(fu["oof"], range(5))
            cal = fu["cal"]
            val = E.measure_valid(f"p4_{key}", cal, fu["raw"], ref)
            recs.put(key, {"detector": a, "index": si, "setting": s, "stability": stab, "cv_top3": cv["top3"], "cv_top1": cv["top1"], "cv_auc": cv["auc"], "validation": val, "seconds": time.time() - t1})
            log(f"  p4 {key} {s}: S {stab:.4f}, cv top-3 {cv['top3']}, validation top-3 {val['h3_tickets']:.0f}, 1% list {val['c1_tickets']:.0f} ({time.time() - t1:.0f} s)")
    allr = recs.all()
    chosen = {}
    for a in ORDER:
        rs = [r for r in allr.values() if r["detector"] == a]
        chosen[a] = max(rs, key=lambda r: (round(r["stability"], 4), r["cv_top3"], -r["index"]))
    out = {"settings": allr, "chosen": chosen, "wall_seconds": time.time() - t0}
    st.put("final", out)
    log(f"p4 done in {(time.time() - t0) / 3600:.2f} h")
    return out
