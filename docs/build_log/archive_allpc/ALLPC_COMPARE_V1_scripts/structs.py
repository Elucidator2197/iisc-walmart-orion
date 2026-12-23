"""allpc_compare_v1: generic fold fits for C9 (multi-issue structure), C11 (calibration) and C13 (lists). Leaves kit.py untouched. A generic fit works on any label matrix (k columns): binary models per column,
a multiclass XGBoost, or the any-ticket model; OOF pairs on the last `cal_weeks` training weeks as in kit.fold_fit."""
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K
import kit as KT

_GS = {}


def _w(task):
    j, tr_idx, pred_idx, key = task
    G = _GS
    t0 = time.time()
    y = G["Y"][tr_idx, j].astype(int)
    if y.sum() < 3 or (y == 0).sum() < 3:
        return key, j, np.full(len(pred_idx), np.nan, np.float32), 0.0
    out = KT.fit_predict(G["fam"], G["p"], G["seed"], G["X"][tr_idx], y, None, [G["X"][pred_idx]])[0]
    return key, j, out, time.time() - t0


def _wm(task):
    """multiclass XGBoost (classes 0 = no case, 1..11 = primary issue); returns the probability matrix of the prediction rows."""
    tr_idx, pred_idx, key, cases_only = task
    G = _GS
    from xgboost import XGBClassifier
    y = G["C"][tr_idx]
    X = G["X"][tr_idx]
    if cases_only:
        keep = y > 0
        X, y = X[keep], y[keep] - 1
        nc = KT.NI
    else:
        nc = KT.NI + 1
    cnt = np.bincount(y, minlength=nc).astype(float)
    sw = (len(y) / (nc * np.maximum(cnt, 1)))[y]
    m = XGBClassifier(n_estimators=200, learning_rate=0.03, max_depth=3, subsample=0.8, tree_method="hist", n_jobs=1, random_state=G["seed"], objective="multi:softprob", num_class=nc)
    m.fit(X, y, sample_weight=sw)
    P = np.zeros((len(pred_idx), nc), np.float32)
    P[:, m.classes_] = m.predict_proba(G["X"][pred_idx])
    return key, 0, P, 0.0


def prepare(F, fold, colidx, ratio=KT.TRAIN_RATIO, cal_weeks=4):
    (tlo, thi), (clo, chi) = KT.FOLDS[fold]
    tr = F.sel(tlo, thi, ratio)
    ck = F.sel(clo, chi, KT.CHECK_RATIO)
    rows_all = np.concatenate([tr, ck])
    Xs = np.ascontiguousarray(F.X[np.ix_(rows_all, np.asarray(colidx))])
    wk_tr = F.wk[tr]
    last = sorted(set(wk_tr))[-cal_weeks:]
    pairs = [last[j:j + 2] for j in range(0, cal_weeks, 2)]
    return tr, ck, rows_all, Xs, wk_tr, pairs


def generic_binary(F, fold, colidx, ymat, fam="xgb", p=None, seed=0, ratio=KT.TRAIN_RATIO, cal_weeks=4, nproc=None):
    """Binary models per column of ymat [all frame rows, k]. Returns raw [n_check, k], oof [n_train, k]."""
    tr, ck, rows_all, Xs, wk_tr, pairs = prepare(F, fold, colidx, ratio, cal_weeks)
    k = ymat.shape[1]
    _GS.clear()
    _GS.update(X=Xs, Y=ymat[rows_all], fam=fam, p=dict(p or {}), seed=seed)
    pos_tr, pos_ck = np.arange(len(tr)), len(tr) + np.arange(len(ck))
    tasks = []
    for j in range(k):
        tasks.append((j, pos_tr, pos_ck, ("full", j)))
        for q, pr in enumerate(pairs):
            held = np.isin(wk_tr, pr)
            tasks.append((j, pos_tr[~held], pos_tr[held], ("oof", j, q)))
    t0 = time.time()
    with mp.get_context("fork").Pool(nproc or KT.adaptive_nproc()) as pool:
        res = list(pool.imap_unordered(_w, tasks, chunksize=1))
    raw = np.full((len(ck), k), np.nan, np.float32)
    oof = np.full((len(tr), k), np.nan, np.float32)
    for key, j, out, s in res:
        if key[0] == "full":
            raw[:, j] = out
        else:
            oof[np.isin(wk_tr, pairs[key[2]]), j] = out
    _GS.clear()
    return {"raw": raw, "oof": oof, "tr": tr, "ck": ck, "pairs": pairs, "wall": time.time() - t0}


def primary_class(F):
    """0 = no case; else 1 + the lowest issue index of the row's label."""
    Y = F.Y
    c = np.where(Y.any(1), 1 + np.argmax(Y, axis=1), 0)
    return c.astype(int)


def multiclass(F, fold, colidx, seed=0, ratio=KT.TRAIN_RATIO, cal_weeks=4, cases_only=False, nproc=None):
    """One multiclass XGBoost per fold (+ OOF pairs). cases_only: the model of the issue among the case rows only (the second step of any-then-issue)."""
    tr, ck, rows_all, Xs, wk_tr, pairs = prepare(F, fold, colidx, ratio, cal_weeks)
    _GS.clear()
    _GS.update(X=Xs, C=primary_class(F)[rows_all], seed=seed)
    pos_tr, pos_ck = np.arange(len(tr)), len(tr) + np.arange(len(ck))
    tasks = [(pos_tr, pos_ck, ("full",), cases_only)]
    for q, pr in enumerate(pairs):
        held = np.isin(wk_tr, pr)
        tasks.append((pos_tr[~held], pos_tr[held], ("oof", q), cases_only))
    t0 = time.time()
    with mp.get_context("fork").Pool(min(len(tasks), 3)) as pool:
        res = list(pool.imap_unordered(_wm, tasks, chunksize=1))
    off = 0 if cases_only else 1
    raw = np.full((len(ck), KT.NI), np.nan, np.float32)
    oof = np.full((len(tr), KT.NI), np.nan, np.float32)
    for key, j, P, s in res:
        if key[0] == "full":
            raw[:] = P[:, off:]
        else:
            oof[np.isin(wk_tr, pairs[key[1]])] = P[:, off:]
    _GS.clear()
    return {"raw": raw, "oof": oof, "tr": tr, "ck": ck, "pairs": pairs, "wall": time.time() - t0}


# ------------------------------------------------------------------------------------------------ calibration (generic)
def logit(a):
    a = np.clip(a, 1e-6, 1 - 1e-6)
    return np.log(a / (1 - a))


def fit_cal(method, s, y, w):
    if method == "none":
        return lambda a: a
    if method == "platt":
        from sklearn.linear_model import LogisticRegression
        lr = LogisticRegression(C=1e6, max_iter=500).fit(logit(s)[:, None], y, sample_weight=w)
        return lambda a: lr.predict_proba(logit(a)[:, None])[:, 1]
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(s, y, sample_weight=w)
    return iso.predict


def calibrate_generic(F, out, ymat, ratio, method="isotonic", cal_weeks=4, per_issue=None):
    """Calibrated chances of the check rows [n_check, k]; method per issue when per_issue is a list."""
    tr, ck, raw, oof = out["tr"], out["ck"], out["raw"], out["oof"]
    wk_tr = F.wk[tr]
    last = sorted(set(wk_tr))[-cal_weeks:]
    use = np.isin(wk_tr, last)
    w = F.weight(tr, ratio)[use]
    k = raw.shape[1]
    cal = np.full(raw.shape, np.nan, np.float32)
    for j in range(k):
        m = per_issue[j] if per_issue is not None else method
        s, y = oof[use, j], ymat[tr][use, j]
        ok = ~np.isnan(s)
        good = ~np.isnan(raw[:, j])
        if m == "none" or ok.sum() < 10 or y[ok].sum() < 3:
            cal[:, j] = raw[:, j]
            continue
        f = fit_cal("platt" if m == "platt" else "iso", s[ok], y[ok], w[ok])
        cal[good, j] = f(raw[good, j])
    return cal


def choose_per_issue(F, out, ymat, ratio, cal_weeks=6, methods=("iso", "platt", "none")):
    """Per issue, the method with the lowest weighted Brier score of leave-one-pair-out calibration inside the OOF weeks of the training weeks (nothing from the check weeks)."""
    tr, oof = out["tr"], out["oof"]
    wk_tr = F.wk[tr]
    last = sorted(set(wk_tr))[-cal_weeks:]
    pairs = [last[j:j + 2] for j in range(0, cal_weeks, 2)]
    w_all = F.weight(tr, ratio)
    k = oof.shape[1]
    pick = []
    for j in range(k):
        best, bm = None, "iso"
        for m in methods:
            err, wt = 0.0, 0.0
            for pr in pairs:
                h = np.isin(wk_tr, pr)
                o = np.isin(wk_tr, last) & ~h & ~np.isnan(oof[:, j])
                if ymat[tr][o, j].sum() < 3 or ymat[tr][h, j].sum() < 1:
                    continue
                f = fit_cal("platt" if m == "platt" else m if m != "iso" else "iso", oof[o, j], ymat[tr][o, j], w_all[o])
                p = f(np.where(np.isnan(oof[h, j]), 0, oof[h, j]))
                err += float((w_all[h] * (p - ymat[tr][h, j]) ** 2).sum())
                wt += float(w_all[h].sum())
            e = err / wt if wt > 0 else 1e9
            if best is None or e < best:
                best, bm = e, m
        pick.append(bm)
    return pick


def record(choice, cand, params, fold, vec, W, secs, ncols, ntr, seed=0):
    key = KT.setting_key(choice, cand, params, fold, seed)
    s = KT.summarize(vec, W)
    rec = {"key": key, "choice": choice, "cand": cand, "params": json.dumps(params, default=str), "fold": fold, **s, "fit_seconds": round(secs, 1), "wall_seconds": round(secs, 1), "n_train_rows": int(ntr), "n_inputs": int(ncols)}
    if key not in KT.load_scores(choice):
        KT.save_score(choice, rec)
        KT.save_vectors(key, vec)
    K.clean_tmp()
    K.guard(f"after {choice} {cand} {fold}")
    K.log(f"{choice} | {cand} | {fold}: h3 {s['h3']:.0f} h1 {s['h1']:.0f} c1 {s['c1']:.1f} c5 {s['c5']:.1f} of {s['scorable']} tickets")
    return rec
