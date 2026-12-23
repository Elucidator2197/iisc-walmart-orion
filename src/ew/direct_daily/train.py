"""Models of direct_daily_v1: one XGBoost per issue and window (8 x 3 = 24) for an input set, with and without the recent-change inputs (the four families A3r_rc, A4_rc, A3r_base, A4_base).

Setting: the step-16 XGBoost setting from configs/algorithms.yaml (learning rate 0.03, depth 3, 200 rounds, subsample 0.8, minimum child weight 1, scale_pos_weight = healthy / case rows of the fit, hist, logloss,
seed 0); a median imputer fitted on the training rows, except that the recent-change inputs keep their NaN (XGBoost handles them). The 24 models of one fit share one quantised data matrix per window and
fold (the labels change, the inputs do not): the trees are those of `ew.algos.classifier.xgboost` fitted one at a time (checked by `selftest`). Rows are fitted without their weights, as in step 16.
For each window: a fit on all training rows with d + w <= 3 Aug (purge), and five out-of-fold fits (folds of two ISO weeks W22-23 ... W30-31, fitted on the other eight) that score the held-out weeks.
Isotonic calibration per (family, window, issue) on the out-of-fold scores with the row weights: on all five folds ("all") and on the last two folds, W28-W31 ("last4").
Files: results/direct_daily_v1/models/<family>/ (boosters .ubj, medians, oof.parquet, isotonic.json).
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import roc_auc_score

from ew import algos
from ew.direct_daily import eligible as EL
from ew.direct_daily import settings as S
from ew.direct_daily import train_matrix as TM

FAMILIES = {
    "A3r_rc": {"groups": ["CORE", "EVENTS", "NEW", "PROFILE", "RC"], "input_set": "A3r_RC"},
    "A4_rc": {"groups": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY", "RC"], "input_set": "A4_RC"},
    "A3r_base": {"groups": ["CORE", "EVENTS", "NEW", "PROFILE"], "input_set": "A3r"},
    "A4_base": {"groups": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"], "input_set": "A4"},
}


def mdir(family: str):
    return S.sub(f"models/{family}")


def booster_params(setting: Dict[str, Any], y: np.ndarray) -> Dict[str, Any]:
    p = {"objective": "binary:logistic", "eval_metric": setting.get("eval_metric", "logloss"), "eta": setting["learning_rate"], "max_depth": setting["max_depth"], "subsample": setting["subsample"],
         "min_child_weight": setting["min_child_weight"], "tree_method": setting.get("tree_method", "hist"), "seed": S.SEED, "nthread": 12, "verbosity": 0,
         "scale_pos_weight": float((y == 0).sum() / max(1, (y == 1).sum()))}
    return p


def setting() -> Dict[str, Any]:
    return algos.resolve_params("classifier", "xgboost", "default")


def load_matrix() -> Tuple[np.ndarray, List[str], Dict[str, str], pd.DataFrame, np.ndarray]:
    X = np.load(TM.tdir() / "X.npy", mmap_mode="r")
    nm = json.loads((TM.tdir() / "names.json").read_text())
    tr = pd.read_parquet(EL.edir() / "train_rows.parquet")
    Y = np.load(EL.edir() / "train_labels.npy")
    return X, nm["names"], nm["groups"], tr, Y


def family_columns(family: str, names: List[str], groups: Dict[str, str]) -> List[int]:
    g = set(FAMILIES[family]["groups"])
    return [j for j, n in enumerate(names) if groups[n] in g]


def impute_matrix(X: np.ndarray, med: np.ndarray, native: np.ndarray) -> np.ndarray:
    Xp = np.array(X, dtype=np.float32, copy=True)
    miss = np.isnan(Xp)
    miss[:, native] = False
    r, c = np.nonzero(miss)
    Xp[r, c] = med[c]
    return Xp


def train_family(family: str, log=S.log, only_windows=None) -> Dict[str, Any]:
    t_all = time.time()
    S.check_disk(f"train {family}")
    X, names, groups, tr, Y = load_matrix()
    cols = family_columns(family, names, groups)
    fn = [names[j] for j in cols]
    Xf = np.asarray(X[:, cols], dtype=np.float32)
    native = np.array([j for j, n in enumerate(fn) if n.startswith("rc_")], dtype=int)
    med = np.nanmedian(Xf, axis=0).astype(np.float32)
    med = np.where(np.isnan(med), 0.0, med)
    Xp = impute_matrix(Xf, med, native)
    d = mdir(family)
    np.save(d / "medians.npy", med)
    (d / "columns.json").write_text(json.dumps({"names": fn, "native_missing": native.tolist(), "setting": setting()}))
    st = setting()
    wk = tr["wk"].to_numpy()
    n = len(tr)
    oof = np.full((n, len(S.WINDOWS), S.K), np.nan, dtype=np.float32)
    fits = 0
    secs: Dict[str, float] = {}
    for wi, w in enumerate(S.WINDOWS):
        if only_windows and w not in only_windows:
            continue
        ok = tr[f"ok_w{w}"].to_numpy()
        for fold in ["full"] + list(S.OOF_FOLDS):
            t0 = time.time()
            if fold == "full":
                trn = ok
                held = None
            else:
                held = ok & np.isin(wk, S.OOF_FOLDS[fold])
                trn = ok & ~np.isin(wk, S.OOF_FOLDS[fold])
            dm = xgb.DMatrix(Xp[trn], missing=np.nan)
            dh = xgb.DMatrix(Xp[held], missing=np.nan) if held is not None else None
            for i in range(S.K):
                y = Y[trn, wi, i].astype(float)
                if y.sum() < 3 or (y == 0).sum() < 3:
                    continue
                dm.set_label(y)
                b = xgb.train(booster_params(st, y), dm, num_boost_round=int(st["n_estimators"]))
                fits += 1
                if fold == "full":
                    b.save_model(str(d / f"w{w}_i{i}.ubj"))
                else:
                    oof[np.flatnonzero(held), wi, i] = b.predict(dh)
            secs[f"w{w}_{fold}"] = time.time() - t0
            log(f"  {family} window {w} fold {fold}: {int(trn.sum()):,} training rows, {time.time() - t0:.0f} s")
    np.save(d / "oof.npy", oof)
    iso = calibrate(oof, tr, Y)
    (d / "isotonic.json").write_text(json.dumps(iso))
    # out-of-fold ROC-AUC (weighted) of the 7-day window as the training-side figure of the run
    wi7 = S.WINDOWS.index(7)
    aucs = []
    for i in range(S.K):
        m = ~np.isnan(oof[:, wi7, i])
        y = Y[m, wi7, i]
        if y.sum() >= 3:
            aucs.append(float(roc_auc_score(y, oof[m, wi7, i], sample_weight=tr.loc[m, "weight"].to_numpy())))
    rec = {"family": family, "fits": fits, "seconds": time.time() - t_all, "oof_auc_7d_mean": float(np.mean(aucs)) if aucs else float("nan"), "n_inputs": len(fn), "rows": n, "seconds_by_step": secs}
    (d / "train_record.json").write_text(json.dumps(rec))
    log(f"train {family}: {fits} fits in {rec['seconds'] / 60:.0f} min; mean out-of-fold ROC-AUC (7-day window) {rec['oof_auc_7d_mean']:.3f}")
    return rec


def calibrate(oof: np.ndarray, tr: pd.DataFrame, Y: np.ndarray) -> Dict[str, Any]:
    """{variant: {window: {issue: {x, y} | None}}} isotonic functions fitted on the out-of-fold scores (variant all: weeks W22-W31, last4: W28-W31) with the row weights."""
    wk = tr["wk"].to_numpy()
    w_ = tr["weight"].to_numpy(float)
    out: Dict[str, Any] = {"all": {}, "last4": {}}
    for variant, weeks in (("all", list(range(22, 32))), ("last4", [28, 29, 30, 31])):
        for wi, w in enumerate(S.WINDOWS):
            out[variant][str(w)] = {}
            for i in range(S.K):
                s = oof[:, wi, i]
                m = np.isin(wk, weeks) & ~np.isnan(s)
                y = Y[m, wi, i]
                if m.sum() < 10 or y.sum() < 3:
                    out[variant][str(w)][str(i)] = None
                    continue
                iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(s[m], y, sample_weight=w_[m])
                out[variant][str(w)][str(i)] = {"x": iso.X_thresholds_.tolist(), "y": iso.y_thresholds_.tolist()}
    return out


def selftest(log=S.log) -> float:
    """The shared-matrix booster against the plug-in XGBClassifier on the same rows and issue (maximum absolute difference of the probabilities)."""
    X, names, groups, tr, Y = load_matrix()
    cols = family_columns("A3r_base", names, groups)
    Xf = np.asarray(X[:4000, cols], dtype=np.float32)
    y = Y[:4000, 2, 0].astype(int)
    clf = algos.build("classifier", "xgboost", None, S.SEED).fit(Xf, y)
    med = np.nanmedian(Xf, axis=0)
    Xp = impute_matrix(Xf, np.where(np.isnan(med), 0.0, med), np.array([], dtype=int))
    dm = xgb.DMatrix(Xp, label=y.astype(float), missing=np.nan)
    st = setting()
    b = xgb.train(booster_params(st, y.astype(float)), dm, num_boost_round=int(st["n_estimators"]))
    diff = float(np.abs(b.predict(xgb.DMatrix(Xp, missing=np.nan)) - clf.predict_proba(Xf)).max())
    log(f"selftest: max |difference| between xgb.train and the plug-in on 4,000 rows: {diff:.2e}")
    return diff
