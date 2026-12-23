"""Stored jobs -> score matrices, isotonic calibration on the out-of-fold training predictions, and the ranks every measure uses.

A job of the contest is one setting x one issue x one frame variant ({arm, scaling, gap}) x one fold; its predictions file holds pc_key, ref_day, label, score, weight. A score matrix [rows, 8]
joins the 8 issue jobs of one setting on (pc_key, ref_day). Calibration: for each issue an isotonic regression is fitted on the out-of-fold predictions of the training rows (5 folds of two
weeks, fitted on the other eight) with the training row weights (cases 1, healthy rows the number of healthy PCs each stands for), so that it estimates the whole-fleet rate; it is then applied to
the validation scores of the model fitted on all training rows.
"""

from __future__ import annotations

import json
from typing import List, Optional, Sequence

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression

from ew.contest.store import read_rows
from ew.core import paths
from ew.frame_v3b import settings as ST


def stored_jobs() -> pd.DataFrame:
    """The newest ok row of every (candidate, setting, issue, variant, fold) job of the contest, with the parsed setting, issue, arm, scaling, gap and a setting key."""
    rows = read_rows("frame_v3b")
    rows = rows[rows["status"] == "ok"].copy()
    body = rows["params_json"].map(json.loads)
    rows["setting"] = body.map(lambda b: b["setting"])
    rows["issue"] = rows["setting"].map(lambda s: s["issue"])
    v = rows["variant_json"].map(json.loads)
    rows["arm"], rows["scaling"], rows["gap"] = v.map(lambda x: x["arm"]), v.map(lambda x: x["scaling"]), v.map(lambda x: int(x["gap"]))
    rows["skey"] = [json.dumps({"candidate": c, "setting": {k: x for k, x in s.items() if k != "issue"}}, sort_keys=True) for c, s in zip(rows["candidate"], rows["setting"])]
    rows = rows.sort_values("finished").drop_duplicates(["skey", "issue", "arm", "scaling", "gap", "fold"], keep="last")
    return rows.reset_index(drop=True)


def read_preds(key: str) -> pd.DataFrame:
    p = pd.read_parquet(paths.get_prediction_path("frame_v3b", key))
    p["ref_day"] = pd.to_datetime(p["ref_day"])
    return p


def matrix(jobs: pd.DataFrame, rows: pd.DataFrame, fold: str, arm: str, scaling: str, gap: int, skey: str, what: str = "score") -> np.ndarray:
    """[len(rows), 8] matrix of the `what` column of the 8 issue jobs of one setting; NaN where a job is missing."""
    tg = ST.targets()
    out = np.full((len(rows), len(tg)), np.nan)
    ix = pd.MultiIndex.from_arrays([rows["pc_key"], pd.to_datetime(rows["ref_day"])])
    sel = jobs[(jobs["fold"] == fold) & (jobs["arm"] == arm) & (jobs["scaling"] == scaling) & (jobs["gap"] == gap) & (jobs["skey"] == skey)]
    for r in sel.itertuples():
        p = read_preds(r.key)
        pos = pd.Series(np.arange(len(p)), index=pd.MultiIndex.from_arrays([p["pc_key"], p["ref_day"]]))
        j = pos.reindex(ix).to_numpy()
        ok = ~np.isnan(j)
        out[ok, tg.index(r.issue)] = p[what].to_numpy()[j[ok].astype(int)]
    return out


def oof_matrix(jobs: pd.DataFrame, train_rows: pd.DataFrame, arm: str, scaling: str, gap: int, skey: str) -> np.ndarray:
    """Out-of-fold scores of the training rows: for each of the oof folds, the predictions of the model fitted on the other folds."""
    out = np.full((len(train_rows), len(ST.targets())), np.nan)
    for fold in ST.fv()["oof_folds"]:
        m = matrix(jobs, train_rows, fold, arm, scaling, gap, skey)
        ok = ~np.isnan(m)
        out[ok] = m[ok]
    return out


def fit_isotonic(oof: np.ndarray, rows: pd.DataFrame) -> List[Optional[IsotonicRegression]]:
    """One isotonic regression per issue on the out-of-fold scores, labels and row weights of the training rows."""
    cals: List[Optional[IsotonicRegression]] = []
    w = rows["weight"].to_numpy(float)
    for i in range(len(ST.targets())):
        s, y = oof[:, i], rows[f"t{i}"].to_numpy(float)
        ok = ~np.isnan(s)
        if ok.sum() < 10 or y[ok].sum() < 3:
            cals.append(None)
            continue
        iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip")
        iso.fit(s[ok], y[ok], sample_weight=w[ok])
        cals.append(iso)
    return cals


def apply_isotonic(cals: Sequence[Optional[IsotonicRegression]], S: np.ndarray) -> np.ndarray:
    out = np.full_like(S, np.nan, dtype=float)
    for i, iso in enumerate(cals):
        if iso is not None:
            ok = ~np.isnan(S[:, i])
            out[ok, i] = iso.predict(S[ok, i])
    return out


def mask_open(S: np.ndarray, open_m: np.ndarray) -> np.ndarray:
    """Scores with the issues the PC already has open at S set to -inf (never offered)."""
    out = np.where(np.isnan(S), -np.inf, S)
    out[open_m] = -np.inf
    return out


def ranks_of(S: np.ndarray) -> np.ndarray:
    """Rank 0 = the highest score of the row; ties are broken by issue order (stable sort)."""
    order = np.argsort(-S, axis=1, kind="mergesort")
    r = np.empty_like(order)
    np.put_along_axis(r, order, np.arange(S.shape[1])[None, :].repeat(len(S), 0), axis=1)
    return r
