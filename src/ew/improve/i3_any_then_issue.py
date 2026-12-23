"""I3 any-ticket first, then the issue (switch I3). Model 1: XGBoost (the step-16 setting, scale_pos_weight = healthy / case rows) for "any of the 8 issues in the 7 days". Model 2: the issue given a ticket, either
(a) the BASE per-issue calibrated chances renormalised over the 8 issues, or (b) a multiclass XGBoost (multi:softprob) trained on the case rows only (a case with two issues gives one example per issue). The choice between (a) and (b)
is made on the TRAINING weeks only: the share of training cases whose issue is in the top 3 of the out-of-fold P(issue | ticket). Chance of issue k = P(any) x P(k | ticket) (raw), then calibrated as BASE (isotonic, W28-W31)."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.direct import pipeline as PL
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State

K = S.K


def fit_any(st: State, tr: pd.DataFrame, va: pd.DataFrame, cols, seed: int):
    """Raw P(any ticket): validation and out-of-fold training, saved by key."""
    params = dict(algos.resolve_params("classifier", "xgboost", "default"))
    key = PI.fit_key(tr, cols, seed, "any|" + json.dumps(params, sort_keys=True, default=str))
    d = S.sub("fits", key)
    if (d / "fit.json").exists():
        return np.load(d / "raw.npy"), np.load(d / "oof.npy")
    t0 = time.time()
    tr2 = tr.copy()
    tr2["t0"] = tr["label"].to_numpy(int)
    sc = PL.run_classifier(tr2, va, list(cols), "xgboost", params, seed, st.base.folds, False, lambda m: None, issues=[0])
    np.save(d / "raw.npy", sc.raw[:, 0])
    np.save(d / "oof.npy", sc.oof[:, 0])
    (d / "fit.json").write_text(json.dumps({"fit_seconds": time.time() - t0, "rows": len(tr), "model": "any"}))
    st.fit_seconds += time.time() - t0
    return sc.raw[:, 0], sc.oof[:, 0]


def multiclass(st: State, tr: pd.DataFrame, va: pd.DataFrame, cols, seed: int):
    """P(issue | ticket) for every row: validation (fit on all training cases) and training (out-of-fold: fit on the cases of the other folds)."""
    key = PI.fit_key(tr, cols, seed, "multiclass")
    d = S.sub("fits", key)
    if (d / "fit.json").exists():
        return np.load(d / "pk_val.npy"), np.load(d / "pk_oof.npy")
    from xgboost import XGBClassifier
    from ew.algos.classifier import _sk
    t0 = time.time()
    X = tr[list(cols)].to_numpy(float)
    Xv = va[list(cols)].to_numpy(float)
    T = tr[[f"t{i}" for i in range(K)]].to_numpy(int)
    case = tr["label"].to_numpy(int) == 1
    p = dict(algos.resolve_params("classifier", "xgboost", "default"))
    for k in ("imputer", "balance", "native_missing_prefixes", "native_missing_columns"):
        p.pop(k, None)

    def fit_pred(train_mask, X_pred_list):
        rows = np.flatnonzero(train_mask & case)
        ii, kk = np.nonzero(T[rows])
        xs, ys = X[rows[ii]], kk
        imp = _sk.imputer().fit(xs)
        m = XGBClassifier(objective="multi:softprob", num_class=K, random_state=seed, **p)
        # classes absent from the fit get a zero column below
        present = np.unique(ys)
        remap = {c: j for j, c in enumerate(present)}
        m = XGBClassifier(objective="multi:softprob", num_class=len(present), random_state=seed, **p)
        m.fit(imp.transform(xs), np.array([remap[c] for c in ys]))
        outs = []
        for Xp in X_pred_list:
            pr = m.predict_proba(imp.transform(Xp))
            full = np.zeros((len(Xp), K))
            full[:, present] = pr
            outs.append(full)
        return outs
    pk_val = fit_pred(np.ones(len(tr), bool), [Xv])[0]
    pk_oof = np.zeros((len(tr), K))
    for fold, weeks in st.base.folds.items():
        held = tr["wk"].isin(weeks).to_numpy()
        pk_oof[held] = fit_pred(~held, [X[held]])[0]
    np.save(d / "pk_val.npy", pk_val)
    np.save(d / "pk_oof.npy", pk_oof)
    (d / "fit.json").write_text(json.dumps({"fit_seconds": time.time() - t0, "rows": len(tr), "model": "multiclass"}))
    st.fit_seconds += time.time() - t0
    return pk_val, pk_oof


def renorm(c: np.ndarray) -> np.ndarray:
    c = np.nan_to_num(c, nan=0.0)
    s = c.sum(1, keepdims=True)
    return np.where(s > 0, c / np.where(s > 0, s, 1.0), 1.0 / K)


def case_top3_share(tr: pd.DataFrame, pk_oof: np.ndarray) -> float:
    case = tr["label"].to_numpy(int) == 1
    T = tr[[f"t{i}" for i in range(K)]].to_numpy(bool)[case]
    r = np.argsort(np.argsort(-pk_oof[case], axis=1, kind="stable"), axis=1)
    return float(((T & (r < 3)).any(1)).mean())


class Improvement(ImprovementBase):
    id = "I3"

    def score(self, st: State):
        raw_any, oof_any = fit_any(st, st.tr, st.va, st.cols, st.seed)
        raw_k, oof_k = st.fit_classifier(st.tr, st.va, st.cols, st.seed)
        cal_val = MT.apply_cal(MT.calibrate(oof_k, st.tr, S.CAL_WEEKS), raw_k)
        cal_oof = LS.cv_calibrated(st.tr, oof_k)                       # out-of-fold chances calibrated from the other folds
        a_val, a_oof = renorm(cal_val), renorm(cal_oof)
        b_val, b_oof = multiclass(st, st.tr, st.va, st.cols, st.seed)
        sa, sb = case_top3_share(st.tr, a_oof), case_top3_share(st.tr, b_oof)
        choice = self.settings.get("issue_model", "auto")
        use_b = (choice == "multiclass") or (choice == "auto" and sb > sa)
        pk_val, pk_oof = (b_val, b_oof) if use_b else (a_val, a_oof)
        st.notes["I3_issue_model_training_top3_share"] = {"renormalised_BASE_chances": sa, "multiclass_xgboost": sb}
        st.notes["I3_issue_model_used"] = "multiclass_xgboost" if use_b else "renormalised_BASE_chances"
        st.raw = raw_any[:, None] * pk_val
        st.oof = oof_any[:, None] * pk_oof
