"""Part 2 of compare_v1: the detectors of the mixed architecture (step 1 of the MIXED pipeline: the 12 family scores that the fusion model reads).

Algorithms and grids (a random search of 8 settings, the same seed for every algorithm; a grid smaller than 8 is used whole):
  RZ    robust z-score (the built detector, own and peer distance, cap 5): own baseline {14, 28} days, combine {max, mean of the top 3 columns}
  IF    Isolation Forest: trees {200, 500}, max_samples {256, 1024, 4096}, max_features {0.5, 1.0}; up to 200,000 training rows
  LOF   Local Outlier Factor (novelty): neighbours {20, 50, 100}, metric {euclidean, manhattan}; 50,000-row sample
  ECOD  ECOD (PyOD), parameter-free
  AE    autoencoder: layers {(64,16,64), (32,8,32)}, learning rate {1e-3, 3e-4}, dropout {0, 0.1}; up to 50 epochs, early stopping
  CUSUM change point on each PC's own series: threshold h {4, 5}, drift k {0.5, 1}; family score = largest CUSUM over its columns in the 7 days before the alert day
IF, LOF, ECOD and the autoencoder read, for each family, the capped (at 5) column distances of the robust z-score of the PC-day (own 28-day baseline and peers; ew.compare_v1.det_cube), one detector per family,
fitted on 200,000 random scorable PC-days of the whole fleet in the training alert days (25 May - 2 Aug). A setting is chosen by the training weeks only, WITHOUT tickets: the detector is fitted on four of the
five folds (the PC-days of eight training weeks), scores one common set of 10,000 training frame rows, and the setting whose scores rank those rows most alike across the five folds (mean Spearman correlation over
the 10 pairs of folds and the 12 families) is taken; ties go to the first setting of the random order. Each setting is then fitted on all training PC-days, its 12 family scores of every frame row feed the F3
fusion model (XGBoost, the step-16 setting, + PROFILE + HISTORY, as mixed_v2) and validation is scored for EVERY setting (marked "not used for choosing").
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import det_cube as DC
from ew.compare_v1 import maint as MT
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.frame_v3b import settings as FS
from ew.mixed import scores as SC1

CAP = 5.0
GRIDS: Dict[str, Dict[str, List[Any]]] = {
    "RZ": {"own_days": [14, 28], "combine": ["max", "mean3"]},
    "IF": {"n_estimators": [200, 500], "max_samples": [256, 1024, 4096], "max_features": [0.5, 1.0]},
    "LOF": {"n_neighbors": [20, 50, 100], "metric": ["euclidean", "manhattan"]},
    "ECOD": {},
    "AE": {"layers": [[64, 16, 64], [32, 8, 32]], "learning_rate": [1e-3, 3e-4], "dropout": [0.0, 0.1]},
    "CUSUM": {"h": [4, 5], "k": [0.5, 1]},
}
PLUG = {"IF": "isolation_forest", "LOF": "lof", "ECOD": "ecod", "AE": "autoencoder", "CUSUM": "cusum", "RZ": "robust_zscore_capped"}
NAMES = {"RZ": "Robust z-score", "IF": "Isolation Forest", "LOF": "Local Outlier Factor (novelty)", "ECOD": "ECOD (PyOD)", "AE": "Autoencoder", "CUSUM": "CUSUM change point"}
ORDER = ["RZ", "IF", "LOF", "ECOD", "AE", "CUSUM"]
N_EVAL = 10_000
PAR = 12


def ddir(*a):
    return S.sub("det", *a)


def settings_of(algo: str) -> List[Dict[str, Any]]:
    return [{}] if algo == "ECOD" else SR.sample_settings(GRIDS[algo])


class Cube:
    """The detector inputs of det_cube as memory-mapped arrays (float16) with the family structure."""

    def __init__(self):
        d = DC.cdir()
        self.pairs = pd.read_parquet(d / "pairs.parquet")
        parts = {k: [] for k in ("b28", "o28", "b14", "o14", "cus")}
        cols, fam = [], []
        plan_tables = [p.stem[5:] for p in sorted(d.glob("cube_*.npz"))]
        order = ["system_events", "events", "crash", "appperf", "drverr", "changes"]
        z = {sn: np.load(d / f"cube_{sn}.npz", allow_pickle=True) for sn in plan_tables}
        for sn in plan_tables:
            for k in parts:
                parts[k].append(z[sn][k])
            cols += [f"{sn}.{c}" for c in z[sn]["columns"]]
            fam += list(z[sn]["family"])
        self.cols, self.fam = cols, np.array(fam)
        self.arr = {k: np.concatenate(v, axis=1) for k, v in parts.items()}
        self.fam_cols = [np.flatnonzero(self.fam == f) for f in range(12)]
        is_frame = (self.pairs["kind"] == "frame").to_numpy()
        self.frame_idx = np.flatnonzero(is_frame)
        self.fit_idx = np.flatnonzero(~is_frame & (self.pairs["i"].to_numpy() >= 0))
        self.valid = (self.pairs["i"].to_numpy() >= 0)
        self.n_train = int(((self.pairs["kind"] == "frame") & (self.pairs["block"] == "train")).sum())
        self.fit_wk = self.pairs["wk"].to_numpy()[self.fit_idx]
        rng = np.random.RandomState(S.SEED)
        tr_ok = np.flatnonzero(((self.pairs["kind"] == "frame") & (self.pairs["block"] == "train") & self.valid).to_numpy())
        self.eval_idx = np.sort(rng.choice(tr_ok, min(N_EVAL, len(tr_ok)), replace=False))

    def family_input(self, f: int, idx: np.ndarray, key: str = "b28") -> Tuple[np.ndarray, np.ndarray]:
        """(capped distances [rows, columns of the family], NaN -> 0; mask of rows with at least one distance)."""
        X = self.arr[key][idx][:, self.fam_cols[f]].astype(np.float32)
        has = ~np.isnan(X).all(1)
        return np.minimum(np.nan_to_num(X, nan=0.0), CAP), has


# ------------------------------------------------------------------------------------------------ family scores
def rz_scores(cube: Cube, setting: Dict[str, Any]) -> np.ndarray:
    key = f"b{setting['own_days']}"
    out = np.full((len(cube.frame_idx), 12), np.nan, dtype=np.float32)
    A = cube.arr[key][cube.frame_idx].astype(np.float32)
    for f in range(12):
        Z = np.minimum(A[:, cube.fam_cols[f]], CAP)
        if setting["combine"] == "max":
            with np.errstate(all="ignore"):
                m = np.nanmax(np.where(np.isnan(Z), -1, Z), axis=1)
            out[:, f] = np.where(m < 0, np.nan, m)
        else:
            Zs = np.sort(np.where(np.isnan(Z), -1, Z), axis=1)[:, ::-1][:, :3]
            n = (Zs >= 0).sum(1)
            out[:, f] = np.where(n > 0, np.where(Zs >= 0, Zs, 0).sum(1) / np.maximum(n, 1), np.nan)
    return out


def cusum_scores(cube: Cube, setting: Dict[str, Any]) -> np.ndarray:
    q = [(h, k) for h, k in DC.CUS_SETTINGS].index((float(setting["h"]), float(setting["k"])))
    out = np.full((len(cube.frame_idx), 12), np.nan, dtype=np.float32)
    A = cube.arr["cus"][cube.frame_idx][:, :, q].astype(np.float32)
    for f in range(12):
        Z = A[:, cube.fam_cols[f]]
        with np.errstate(all="ignore"):
            m = np.nanmax(np.where(np.isnan(Z), -1, Z), axis=1)
        out[:, f] = np.where(m < 0, np.nan, m)
    return out


def ml_task(cube_dir: str, algo: str, params: Dict[str, Any], f: int, fit_mask_weeks: Optional[List[int]], score_which: str) -> Tuple[int, Optional[List[int]], np.ndarray, float]:
    """One detector of one family: fitted on the fit-sample PC-days (without the weeks given), scores the common evaluation rows or all frame rows."""
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        cube = _CUBE.get("c") or _CUBE.setdefault("c", Cube())
        t0 = time.time()
        fi = cube.fit_idx
        if fit_mask_weeks:
            fi = fi[~np.isin(cube.fit_wk, fit_mask_weeks)]
        Xf, has = cube.family_input(f, fi)
        Xf = Xf[has]
        det = algos.build("detector", PLUG[algo], params, S.SEED).fit(Xf)
        idx = cube.eval_idx if score_which == "eval" else cube.frame_idx
        X, hs = cube.family_input(f, idx)
        sc = np.full(len(idx), np.nan, dtype=np.float32)
        sc[hs] = det.score(X[hs]).astype(np.float32)
        return f, fit_mask_weeks, sc, time.time() - t0


_CUBE: Dict[str, Cube] = {}


def spearman_mean(vecs: List[np.ndarray]) -> float:
    from scipy.stats import spearmanr
    rs = []
    for a in range(len(vecs)):
        for b in range(a + 1, len(vecs)):
            ok = ~(np.isnan(vecs[a]) | np.isnan(vecs[b]))
            if ok.sum() > 10:
                rs.append(spearmanr(vecs[a][ok], vecs[b][ok]).statistic)
    return float(np.nanmean(rs)) if rs else float("nan")


def run_ml(cube: Cube, algo: str, setting: Dict[str, Any], log=S.log) -> Tuple[np.ndarray, float, float, float]:
    """(family scores of the frame rows [n, 12], stability, seconds of the final fits and scoring, seconds of the fold fits)."""
    from joblib import Parallel, delayed
    params = {**setting, "n_jobs": 1} if algo in ("IF", "LOF") else dict(setting)
    folds = FS.fv()["oof_folds"]
    t0 = time.time()
    fold_tasks = [(f, w) for f in range(12) for w in folds.values()]
    res = Parallel(n_jobs=PAR, backend="loky")(delayed(ml_task)(str(DC.cdir()), algo, params, f, list(w), "eval") for f, w in fold_tasks)
    cv_s = time.time() - t0
    stab = []
    for f in range(12):
        vecs = [r[2] for r in res if r[0] == f]
        stab.append(spearman_mean(vecs))
    t1 = time.time()
    full = Parallel(n_jobs=PAR, backend="loky")(delayed(ml_task)(str(DC.cdir()), algo, params, f, None, "frame") for f in range(12))
    F = np.full((len(cube.frame_idx), 12), np.nan, dtype=np.float32)
    for f, _, sc, _ in full:
        F[:, f] = sc
    # rows that are not scorable have no family score, whatever the detector says
    F[~cube.valid[cube.frame_idx]] = np.nan
    return F, float(np.nanmean(stab)), time.time() - t1, cv_s


# ------------------------------------------------------------------------------------------------ fusion
_FR: Dict[str, Any] = {}


def frame_blocks():
    if "tr" not in _FR:
        _FR["tr"] = DT.load_block(1, "train", ["PROFILE", "HISTORY"])
        _FR["va"] = DT.load_block(1, "validation", ["PROFILE", "HISTORY"])
        _FR["other"] = DT.kept_columns(1, ["PROFILE", "HISTORY"])
    return _FR["tr"], _FR["va"], _FR["other"]


def fusion(cube: Cube, F: np.ndarray, log=S.log) -> Dict[str, Any]:
    """F3 on the family scores F [frame rows, 12]: XGBoost (the step-16 setting, NaN native for the family scores), 5 out-of-fold fits, calibration on W28-W31, headline measures."""
    tr0, va0, other = frame_blocks()
    names = [f"fs_{k}" for k in SC1.family_keys()]
    tr, va = tr0.copy(), va0.copy()
    nt = cube.n_train
    for j, n in enumerate(names):
        tr[n] = F[:nt, j]
        va[n] = F[nt:, j]
    cols = names + other
    params = algos.resolve_params("classifier", "xgboost", "default", {"native_missing_prefixes": ["fs_"]})
    t0 = time.time()
    sc = PL.run_classifier(tr, va, cols, "xgboost", params, S.SEED, FS.fv()["oof_folds"], False, lambda m: None)
    fit_s = time.time() - t0
    cals = MT.calibrate(sc.oof, tr)
    cal = MT.apply_cal(cals, sc.raw)
    return {"raw": sc.raw, "cal": cal, "oof": sc.oof, "train": tr, "fusion_seconds": fit_s}


def measures():
    if "m" not in _FR:
        _FR["m"] = MT.Measures()
    return _FR["m"]


def run_setting(cube: Cube, algo: str, si: int, setting: Dict[str, Any], log=S.log) -> None:
    key = f"{si}_{SR.tag(setting) if setting else 'default'}"
    store = SR.Store("det", algo)
    if store.has(key):
        return
    t0 = time.time()
    d = ddir("settings", algo, key)
    if algo == "RZ":
        F, stab, fit_s, cv_s = rz_scores(cube, setting), 1.0, 0.0, 0.0
    elif algo == "CUSUM":
        F, stab, fit_s, cv_s = cusum_scores(cube, setting), 1.0, 0.0, 0.0
    else:
        F, stab, fit_s, cv_s = run_ml(cube, algo, setting, log)
    F[~cube.valid[cube.frame_idx]] = np.nan
    np.save(d / "family_scores.npy", F)
    fu = fusion(cube, F, log)
    M = measures()
    head = M.headline(fu["raw"], fu["cal"])
    np.save(d / "valid_raw.npy", fu["raw"].astype(np.float32))
    np.save(d / "valid_cal.npy", fu["cal"].astype(np.float32))
    np.save(d / "oof.npy", fu["oof"].astype(np.float32))
    rec = {"algorithm": algo, "setting_index": si, "setting": setting, "stability_spearman": stab, "validation_not_used_for_choosing": head, "detector_fit_and_score_seconds": fit_s, "cv_seconds": cv_s,
           "fusion_seconds": fu["fusion_seconds"], "wall_seconds": time.time() - t0, "rows_with_a_family_score": float(np.mean(~np.isnan(F[:, 0])))}
    store.put(key, rec)
    log(f"  detector {algo} setting {si} {setting}: stability {stab:.4f}; validation top-3 {head['top3_tickets']} (not used for choosing); fit+score {fit_s:.0f} s, wall {rec['wall_seconds']:.0f} s")


def chosen(algo: str) -> Dict[str, Any]:
    store = SR.Store("det", algo)
    recs = [store.get(f.stem) for f in sorted(store.dir.glob("*.json"))]
    return max(recs, key=lambda r: (round(r["stability_spearman"], 6), -r["setting_index"]))


def run(argv: List[str], log=S.log) -> None:
    only = argv[0].split(",") if argv else None
    t0 = time.time()
    S.check_disk("detectors")
    if not (DC.cdir() / "pairs.parquet").exists() or len(list(DC.cdir().glob("cube_*.npz"))) < 6:
        DC.run(log)
    cube = Cube()
    todo = [(a, si, st) for a in ORDER for si, st in enumerate(settings_of(a)) if not only or a in only]
    log(f"detectors: {len(todo)} settings; estimate about 4 h, 2 GB of disk; free disk {S.free_gb():.1f} GB")
    for a, si, st in todo:
        S.check_disk(f"detector {a}")
        run_setting(cube, a, si, st, log)
    log(f"detectors done in {(time.time() - t0) / 3600:.2f} h")
