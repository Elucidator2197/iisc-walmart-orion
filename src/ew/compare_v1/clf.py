"""Part 3 of compare_v1: the classifiers, in the DIRECT architecture (the 924 inputs of A4) and as the MIXED fusion (F3: the 12 family scores of the built detector + PROFILE + HISTORY).

Algorithms and grids (searched: a random search of 8 settings, the same seed for every algorithm; a grid smaller than 8 is used whole):
  LR    logistic regression, saga: C {0.001, 0.01, 0.1, 1, 10}, penalty {l2, elasticnet 0.2, elasticnet 0.5}, class weight {balanced, none}; standardised inputs, missing = training median + flag; max_iter 2000
  RF    random forest: trees {300, 600}, depth {8, 16, none}, minimum leaf {5, 20, 50}, max_features {sqrt, 0.1, 0.3}, class weight {balanced_subsample, none}
  XGB   XGBoost: learning rate {0.03, 0.1}, depth {3, 5, 7}, minimum child weight {1, 10}, subsample {0.7, 0.9}, column sample {0.5, 0.8}, lambda {1, 10}; up to 2000 trees, early stopping 50
  LGBM  LightGBM: leaves {15, 31, 63}, learning rate {0.03, 0.1}, minimum child samples {20, 100}, feature fraction {0.5, 0.8}, bagging fraction 0.8, lambda_l2 {0, 10}; up to 2000 trees, early stopping 50
  MLP   multilayer perceptron: hidden {(256,128), (128,64), (128)}, alpha {1e-4, 1e-3, 1e-2}, learning rate {1e-3, 3e-4}; batch 512, early stopping on 10%
  SEQ   (direct only) the event-sequence network of step 19d stacked into A4 as in arm S2 (ew.compare_v1.seq)
One binary model per issue, rows unweighted (as the pipelines). A setting is chosen by the 5-fold-by-week cross-validation of the TRAINING weeks only: the model is fitted on eight weeks, scores the held-out two,
the held-out scores are calibrated by isotonic regression fitted on the out-of-fold scores of the other eight weeks, and the tickets of the training weeks named correctly in the top 3 are counted (ties: top 1, then the
mean out-of-fold ROC-AUC). Validation is scored once for EVERY setting (the model fitted on all training weeks, isotonic calibration on the out-of-fold scores of W28-W31, as in the pipelines) and saved,
marked "not used for choosing". Everything is saved per fit, so a rerun continues where it stopped.
"""

from __future__ import annotations

import json
import os
import time
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.direct import data as DT
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK

A4_GROUPS = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
GRIDS: Dict[str, Dict[str, List[Any]]] = {
    "LR": {"C": [0.001, 0.01, 0.1, 1, 10], "penalty": ["l2", "enet0.2", "enet0.5"], "class_weight": ["balanced", "none"]},
    "RF": {"n_estimators": [300, 600], "max_depth": [8, 16, None], "min_samples_leaf": [5, 20, 50], "max_features": ["sqrt", 0.1, 0.3], "class_weight": ["balanced_subsample", None]},
    "XGB": {"learning_rate": [0.03, 0.1], "max_depth": [3, 5, 7], "min_child_weight": [1, 10], "subsample": [0.7, 0.9], "colsample_bytree": [0.5, 0.8], "reg_lambda": [1, 10]},
    "LGBM": {"num_leaves": [15, 31, 63], "learning_rate": [0.03, 0.1], "min_child_samples": [20, 100], "colsample_bytree": [0.5, 0.8], "reg_lambda": [0, 10]},
    "MLP": {"hidden": [[256, 128], [128, 64], [128]], "alpha": [1e-4, 1e-3, 1e-2], "learning_rate": [1e-3, 3e-4]},
    "SEQ": {"hidden": [32, 64], "dropout": [0.1, 0.3], "lr": [1e-3, 3e-4], "loss": ["frame", "balanced"]},
}
PLUG = {"LR": "logistic_saga", "RF": "random_forest", "XGB": "xgboost_es", "LGBM": "lightgbm", "MLP": "mlp"}
NAMES = {"LR": "Logistic regression (saga)", "RF": "Random forest", "XGB": "XGBoost (early stopping)", "LGBM": "LightGBM", "MLP": "Multilayer perceptron", "SEQ": "Event-sequence network stacked into A4"}
ORDER = ["LR", "RF", "XGB", "LGBM", "MLP", "SEQ"]
PARALLEL = {"LR": 12, "RF": 1, "XGB": 12, "LGBM": 12, "MLP": 12}                   # tasks run at once; RF runs one forest at a time on 12 threads
THREADS_IN_FIT = {"RF": 12}
ARCHS = ["direct", "mixed"]


def cdir(*a):
    return S.sub("clf", *a)


def fixed_params(algo: str, arch: str, cols: List[str]) -> Dict[str, Any]:
    p: Dict[str, Any] = {}
    if algo == "RF":
        p["n_jobs"] = 12
    if arch == "mixed" and algo in ("XGB",):
        p["native_missing_columns"] = [j for j, c in enumerate(cols) if c.startswith("fs_")]
    return p


def setting_params(algo: str, setting: Dict[str, Any], arch: str, cols: List[str]) -> Dict[str, Any]:
    p = dict(setting)
    if algo == "LR":
        p.setdefault("tol", 0.001)
    return {**p, **fixed_params(algo, arch, cols)}


def settings_of(algo: str) -> List[Dict[str, Any]]:
    return SR.sample_settings(GRIDS[algo])


# ------------------------------------------------------------------------------------------------ data of one architecture
class Data:
    """Training and validation inputs of an architecture, written once as float32 .npy files for the worker processes."""

    def __init__(self, arch: str, log=S.log):
        self.arch = arch
        d = cdir("data")
        if arch == "direct":
            tr = DT.load_block(1, "train", A4_GROUPS)
            va = DT.load_block(1, "validation", A4_GROUPS)
            cols = DT.kept_columns(1, A4_GROUPS)
        else:
            from ew.mixed import features as FT
            store = FT.Store()
            groups = ["FAMILIES", "PROFILE", "HISTORY"]
            tr = FT.load_block("train", groups, store)
            va = FT.load_block("validation", groups, store)
            cols = FT.input_set_columns(groups)
        self.cols = cols
        self.train = tr[["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]].reset_index(drop=True)
        self.valid = va[["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]].reset_index(drop=True)
        self.p_tr, self.p_va = d / f"{arch}_train.npy", d / f"{arch}_valid.npy"
        if not self.p_tr.exists():
            np.save(self.p_tr, tr[cols].to_numpy(np.float32))
            np.save(self.p_va, va[cols].to_numpy(np.float32))
        self.Y = self.train[[f"t{i}" for i in range(S.K)]].to_numpy(int)
        self.wk = self.train["wk"].to_numpy()
        self.folds = FS.fv()["oof_folds"]
        log(f"{arch}: train {len(tr):,} rows, validation {len(va):,} rows, {len(cols)} inputs")
        del tr, va


class TrainWorld:
    """The training tickets with their frame rows, for counting the tickets named correctly in the top 3 on held-out folds."""

    def __init__(self, rows: pd.DataFrame):
        P = FS.load_population()
        order = TK.train_order(P)
        L = SC.long_tickets(P, SC.open_forever(P))
        self.t = TK.block_tickets(P, "train", order)
        self.row_of = TK.attach_rows(self.t, rows)
        self.open_m = SC.open_matrix(rows, L)
        self.ctx = SimpleNamespace(has_row=self.row_of >= 0, row_of=self.row_of, flags=self.t[[f"t{i}" for i in range(S.K)]].to_numpy(bool))
        self.rows = rows


def cv_score(tw: TrainWorld, oof: np.ndarray, data: Data) -> Dict[str, Any]:
    odf = pd.DataFrame({"wk": data.wk, "weight": data.train["weight"].to_numpy(float), **{f"t{i}": data.Y[:, i] for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    cal = np.full(oof.shape, np.nan)
    for fold, weeks in data.folds.items():
        held = np.isin(data.wk, weeks)
        others = [w for w in range(22, 32) if w not in weeks]
        for i in range(S.K):
            iso = S0.fit_iso(odf, i, others)
            if iso is not None:
                cal[held, i] = iso.predict(oof[held, i])
    h3, h1 = MS.hits(tw.ctx, MS.rank_rows(cal, tw.open_m))
    tw_wk = tw.t["wk"].to_numpy()
    fold_counts = [int((h3 & np.isin(tw_wk, weeks) & tw.ctx.has_row).sum()) for weeks in data.folds.values()]
    wt = data.train["weight"].to_numpy(float)
    aucs = [MS.auc_ap(data.Y[:, i].astype(float), wt, MS.prep_scores(oof[:, i]))[0] for i in range(S.K)]
    return {"fold_top3_tickets": fold_counts, "cv_top3_tickets": int(h3.sum()), "cv_top1_tickets": int(h1.sum()), "cv_scorable_tickets": int(tw.ctx.has_row.sum()), "cv_roc_auc_mean": float(np.mean(aucs))}


_M: Dict[str, Any] = {}


def measures():
    if "m" not in _M:
        _M["m"] = MT.Measures()
    return _M["m"]


# ------------------------------------------------------------------------------------------------ the fits
def fit_task(arch: str, algo: str, params: Dict[str, Any], issue: int, fold: str, seed: int, threads: int) -> Tuple[int, str, np.ndarray, float, Optional[Dict[str, Any]]]:
    """One fit: fold 'f0'..'f4' = fitted without the weeks of that fold, predicts them; 'full' = fitted on all training rows, predicts the validation rows."""
    from threadpoolctl import threadpool_limits
    d = cdir("data")
    Xtr = np.load(d / f"{arch}_train.npy", mmap_mode="r")
    y = np.load(d / f"{arch}_Y.npy")[:, issue]
    wk = np.load(d / f"{arch}_wk.npy")
    with threadpool_limits(limits=threads):
        t0 = time.time()
        if fold == "full":
            fit_idx = np.arange(len(y))
            Xp = np.load(d / f"{arch}_valid.npy", mmap_mode="r")
        else:
            weeks = FS.fv()["oof_folds"][list(FS.fv()["oof_folds"])[int(fold[1:])]]
            held = np.isin(wk, weeks)
            fit_idx = np.flatnonzero(~held)
            Xp = Xtr[np.flatnonzero(held)]
        m = algos.build("classifier", algo, params, seed).fit(np.asarray(Xtr[fit_idx], dtype=float), y[fit_idx])
        pred = m.predict_proba(np.asarray(Xp, dtype=float))
        res = m.resolved_params() if fold == "full" else None
    return issue, fold, pred.astype(np.float32), time.time() - t0, res


def run_setting(data: Data, tw: TrainWorld, algo: str, si: int, setting: Dict[str, Any], log=S.log) -> None:
    arch = data.arch
    key = f"{si}_{SR.tag(setting)}"
    store = SR.Store("clf", arch, algo)
    if store.has(key):
        return
    from joblib import Parallel, delayed
    d = cdir(arch, algo, key)
    params = setting_params(algo, setting, arch, data.cols)
    plug = PLUG[algo]
    threads = THREADS_IN_FIT.get(algo, 1)
    tasks = [(i, f) for i in range(S.K) for f in [f"f{k}" for k in range(5)] + ["full"] if not (d / f"p_{i}_{f}.npy").exists()]
    t0 = time.time()
    log(f"  {arch} {algo} setting {si} {setting}: {len(tasks)} fits to do ({48 - len(tasks)} saved), {PARALLEL[algo]} at once")

    def save(r):
        i, f, pred, sec, res = r
        np.save(d / f"p_{i}_{f}.npy", pred)
        (d / f"t_{i}_{f}.json").write_text(json.dumps({"seconds": sec, "resolved": res}, default=str))
    if PARALLEL[algo] > 1:
        for r in Parallel(n_jobs=PARALLEL[algo], backend="loky", return_as="generator_unordered")(delayed(fit_task)(arch, plug, params, i, f, S.SEED, threads) for i, f in tasks):
            save(r)
    else:
        for i, f in tasks:
            save(fit_task(arch, plug, params, i, f, S.SEED, threads))
    finish_setting(data, tw, algo, si, setting, key, time.time() - t0, log)


def finish_setting(data: Data, tw: TrainWorld, algo: str, si: int, setting: Dict[str, Any], key: str, wall: float, log=S.log) -> None:
    arch = data.arch
    d = cdir(arch, algo, key)
    oof = np.full((len(data.train), S.K), np.nan)
    raw = np.zeros((len(data.valid), S.K))
    fit_s = np.zeros(S.K)
    cv_s = 0.0
    resolved = {}
    for i in range(S.K):
        for k, weeks in enumerate(data.folds.values()):
            held = np.isin(data.wk, weeks)
            oof[held, i] = np.load(d / f"p_{i}_f{k}.npy")
            cv_s += json.loads((d / f"t_{i}_f{k}.json").read_text())["seconds"]
        raw[:, i] = np.load(d / f"p_{i}_full.npy")
        t = json.loads((d / f"t_{i}_full.json").read_text())
        fit_s[i] = t["seconds"]
        resolved[S.ISSUES[i]] = t["resolved"]
    record_setting(data, tw, algo, si, setting, key, oof, raw, fit_s, cv_s, wall, resolved[S.ISSUES[0]], log)


def record_setting(data: Data, tw: TrainWorld, algo: str, si: int, setting: Dict[str, Any], key: str, oof: np.ndarray, raw: np.ndarray, fit_s: np.ndarray, cv_s: float, wall: float,
                   resolved0: Any, log=S.log, extra: Optional[Dict[str, Any]] = None) -> None:
    arch = data.arch
    d = cdir(arch, algo, key)
    np.save(d / "oof.npy", oof.astype(np.float32))
    np.save(d / "valid_raw.npy", raw.astype(np.float32))
    cv = cv_score(tw, oof, data)
    M = measures()
    cals = MT.calibrate(oof, data.train)
    cal = MT.apply_cal(cals, raw)
    np.save(d / "valid_cal.npy", cal.astype(np.float32))
    head = M.headline(raw, cal)
    rec = {"algorithm": algo, "architecture": arch, "setting_index": si, "setting": setting, "cv": cv, "validation_not_used_for_choosing": head, "fit_seconds_final_models": float(fit_s.sum()), "fit_seconds_by_issue": fit_s.tolist(),
           "cv_fit_seconds": cv_s, "wall_seconds": wall, "resolved_issue_0": resolved0, **(extra or {})}
    SR.Store("clf", arch, algo).put(key, rec)
    for p in d.glob("p_*.npy"):                                                  # the per-fold fit scores are in oof.npy / valid_raw.npy now
        p.unlink()
    log(f"  {arch} {algo} setting {si}: cv top-3 {cv['cv_top3_tickets']} of {cv['cv_scorable_tickets']}, top-1 {cv['cv_top1_tickets']}, cv AUC {cv['cv_roc_auc_mean']:.4f}; validation top-3 {head['top3_tickets']} "
        f"(not used for choosing); final fits {fit_s.sum():.0f} s, wall {wall:.0f} s")


# ------------------------------------------------------------------------------------------------ the driver
def prepare(arch: str, log=S.log) -> Tuple[Data, TrainWorld]:
    data = Data(arch, log)
    d = cdir("data")
    np.save(d / f"{arch}_Y.npy", data.Y)
    np.save(d / f"{arch}_wk.npy", data.wk)
    tw = TrainWorld(DT.load_block(1, "train", []).reset_index(drop=True))
    return data, tw


def estimate(algo: str, arch: str) -> float:
    """Seconds for one setting, from a one-issue benchmark on the full training set (12 threads): direct / mixed (mixed is about 5 times cheaper)."""
    per = {"LR": 350.0, "RF": 70.0, "XGB": 25.0, "LGBM": 8.0, "MLP": 10.0, "SEQ": 700.0}[algo]
    per *= 1.0 if arch == "direct" else 0.2
    return per * 48 / (PARALLEL.get(algo, 12) if algo != "RF" else 1)


def run(argv: List[str], log=S.log) -> None:
    stage = int(argv[0]) if argv else 0
    only = argv[1].split(",") if len(argv) > 1 else None
    a, b = S.STAGES[stage]
    t0 = time.time()
    S.check_disk("classifiers")
    for arch in ARCHS:
        todo = [(algo, si, st) for algo in ORDER if algo != "SEQ" for si, st in enumerate(settings_of(algo)) if a <= si < b and (not only or algo in only)]
        if arch == "mixed" and only and set(only) <= {"SEQ"}:
            continue
        log(f"classifiers, {arch}, stage {stage} (settings {a}-{b - 1}): {len(todo)} settings; estimate {sum(estimate(x[0], arch) for x in todo) / 3600:.1f} h, about 1 GB of disk; free disk {S.free_gb():.1f} GB")
        data, tw = prepare(arch, log)
        for algo, si, st in todo:
            S.check_disk(f"{arch} {algo}")
            run_setting(data, tw, algo, si, st, log)
        if arch == "direct" and (not only or "SEQ" in only):
            from ew.compare_v1 import seq as SQ
            SQ.run_stage(data, tw, a, b, log)
    log(f"classifiers stage {stage} done in {(time.time() - t0) / 3600:.2f} h")
