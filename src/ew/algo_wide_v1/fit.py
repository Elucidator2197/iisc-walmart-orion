"""One fit in a worker process (spawned, one thread): family + setting + issue + fold -> predictions. Inputs are float32 .npy files written once by data.py. Missing values: XGBoost keeps the project's
median imputer (and, for the mixed architecture, NaN for the family-score inputs); LightGBM and CatBoost handle missing themselves; forests, logistic regression and the perceptron use the median (plus a
missing flag and standard scaling for the last two)."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import numpy as np


def _limit_threads() -> None:
    for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[k] = "1"


def _median(X: np.ndarray, add_indicator: bool = False):
    from sklearn.impute import SimpleImputer
    return SimpleImputer(strategy="median", keep_empty_features=True, add_indicator=add_indicator)


def make(fam: str, p: Dict[str, Any], y: np.ndarray, seed: int):
    """The estimator (a pipeline where an imputer is needed)."""
    spw = float((y == 0).sum() / max(1, (y == 1).sum()))
    if fam == "XGB":
        from xgboost import XGBClassifier
        return XGBClassifier(tree_method="hist", eval_metric="logloss", n_jobs=1, scale_pos_weight=spw, random_state=seed, **p)
    if fam == "LGBM":
        from lightgbm import LGBMClassifier
        return LGBMClassifier(n_jobs=1, scale_pos_weight=spw, random_state=seed, subsample_freq=1, verbose=-1, **p)
    if fam == "CAT":
        from catboost import CatBoostClassifier
        return CatBoostClassifier(thread_count=1, scale_pos_weight=spw, random_seed=seed, verbose=0, allow_writing_files=False, **p)
    if fam in ("RF", "ET"):
        from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
        from sklearn.pipeline import Pipeline
        cls = RandomForestClassifier if fam == "RF" else ExtraTreesClassifier
        return Pipeline([("imp", _median(None)), ("clf", cls(n_jobs=1, random_state=seed, **p))])
    if fam == "LR":
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        pen = str(p["penalty"])
        kw: Dict[str, Any] = {"penalty": pen} if pen in ("l2", "l1") else {"penalty": "elasticnet", "l1_ratio": float(pen.replace("enet", ""))}
        return Pipeline([("imp", _median(None, True)), ("sc", StandardScaler()),
                         ("clf", LogisticRegression(solver="saga", C=float(p["C"]), class_weight=p["class_weight"], max_iter=2000, tol=1e-3, random_state=seed, **kw))])
    if fam == "MLP":
        from sklearn.neural_network import MLPClassifier
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import StandardScaler
        return Pipeline([("imp", _median(None, True)), ("sc", StandardScaler()),
                         ("clf", MLPClassifier(hidden_layer_sizes=tuple(p["hidden"]), alpha=float(p["alpha"]), learning_rate_init=float(p["learning_rate"]), batch_size=int(p["batch_size"]),
                                               early_stopping=True, max_iter=200, random_state=seed))])
    raise ValueError(fam)


def fit_predict(fam: str, p: Dict[str, Any], Xf: np.ndarray, yf: np.ndarray, Xp: np.ndarray, seed: int, native_idx: Optional[np.ndarray]) -> np.ndarray:
    if fam == "XGB":                                                            # the project's median imputer; NaN kept for the native-missing columns (mixed family scores)
        imp = _median(None).fit(Xf)
        A, B = imp.transform(Xf), imp.transform(Xp)
        if native_idx is not None and len(native_idx):
            A[:, native_idx], B[:, native_idx] = Xf[:, native_idx], Xp[:, native_idx]
        m = make(fam, p, yf, seed).fit(A, yf)
        return m.predict_proba(B)[:, 1]
    m = make(fam, p, yf, seed).fit(Xf, yf)
    return m.predict_proba(Xp)[:, 1]


def fit_task(root: str, arch: str, fam: str, p: Dict[str, Any], issue: int, fold: str, seed: int, out_dir: str, folds: Dict[str, list]) -> Tuple[str, int, str, float]:
    """fold 'f0'..'f4' = fitted without the weeks of that fold and predicts them; 'full' = fitted on all training rows and predicts the validation rows. Saves p_<issue>_<fold>.npy and t_*.json."""
    _limit_threads()
    t0 = time.time()
    d = Path(root)
    Xtr = np.load(d / f"{arch}_train.npy", mmap_mode="r")
    y = np.load(d / f"{arch}_Y.npy")[:, issue]
    wk = np.load(d / f"{arch}_wk.npy")
    meta = json.loads((d / f"{arch}_meta.json").read_text())
    native = np.asarray(meta.get("native_idx", []), int) if fam == "XGB" else None
    if fold == "full":
        fit_idx = np.arange(len(y))
        Xp = np.asarray(np.load(d / f"{arch}_valid.npy", mmap_mode="r"), dtype=np.float64)
    else:
        weeks = folds[list(folds)[int(fold[1:])]]
        held = np.isin(wk, weeks)
        fit_idx = np.flatnonzero(~held)
        Xp = np.asarray(Xtr[np.flatnonzero(held)], dtype=np.float64)
    pred = fit_predict(fam, p, np.asarray(Xtr[fit_idx], dtype=np.float64), y[fit_idx], Xp, seed, native)
    od = Path(out_dir)
    np.save(od / f"p_{issue}_{fold}_s{seed}.npy", pred.astype(np.float32))
    sec = time.time() - t0
    (od / f"t_{issue}_{fold}_s{seed}.json").write_text(json.dumps({"seconds": sec}))
    return out_dir, issue, fold, sec
