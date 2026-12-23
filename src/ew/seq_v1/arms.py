"""The arms of seq_v1 (S1 sequence model alone, S0 XGBoost on the 43-day summaries of the same channels, S2 direct A4 + sequence scores) and their scores.

Calibration as before: isotonic regression per issue on the out-of-fold training scores of W28-W31 with the frame weights (cases 1, healthy rows the PCs each stands for), applied to the validation scores.
S0 inputs (269): for each of the 66 count channels the mean, the maximum, the mean of the last 7 days and the number of days with a count over zero (all on log(1 + count)), and the share of present days of each
of the 5 tables. S2 inputs: the 924 inputs of A4 + 8 extra inputs, the averaged out-of-fold training scores (training rows) and the averaged full-fit validation scores of the sequence network (validation rows).
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.frame_v3b import settings as FS
from ew.seq_v1 import build as B
from ew.seq_v1 import channels as CH
from ew.seq_v1 import settings as S
from ew.seq_v1 import train as TR

A4_GROUPS = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]


def summaries() -> Tuple[pd.DataFrame, List[str]]:
    """The S0 input matrix for every row of rows.parquet (train block first), float32."""
    R = pd.read_parquet(B.tdir() / "rows.parquet")
    X = np.load(B.tdir() / "X.npy", mmap_mode="r")
    P = np.load(B.tdir() / "P.npy", mmap_mode="r")
    names = CH.names()
    F = X.shape[2]
    cols = [f"{n}__{s}" for n in names[:F] for s in ("mean", "max", "last7", "days_with_events")] + [f"{n}__share_of_days" for n in names[F:]]
    out = np.empty((len(R), len(cols)), dtype=np.float32)
    for a in range(0, len(R), 10000):
        x = np.asarray(X[a:a + 10000], dtype=np.float32)
        p = np.asarray(P[a:a + 10000], dtype=np.float32)
        f = np.stack([x.mean(1), x.max(1), x[:, -7:, :].mean(1), (x > 0).sum(1).astype(np.float32)], axis=2).reshape(len(x), -1)
        out[a:a + 10000] = np.concatenate([f, p.mean(1)], axis=1)
    return pd.DataFrame(out, columns=cols), cols


def split(R: pd.DataFrame, feat: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)] + ["label"]
    tr = (R["block"] == "train").to_numpy()
    a = pd.concat([R.loc[tr, keys].reset_index(drop=True), feat[tr].reset_index(drop=True)], axis=1)
    b = pd.concat([R.loc[~tr, keys].reset_index(drop=True), feat[~tr].reset_index(drop=True)], axis=1)
    return a, b


def calibrate(oof: np.ndarray, train: pd.DataFrame, weeks=(28, 29, 30, 31)):
    from ew.direct_daily import step0 as S0
    o = pd.DataFrame({"wk": train["wk"].to_numpy(), "weight": train["weight"].to_numpy(float), **{f"t{i}": train[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    return [S0.fit_iso(o, i, list(weeks)) for i in range(S.K)]


def apply_cal(cals, raw: np.ndarray) -> np.ndarray:
    out = np.full(raw.shape, np.nan)
    for i, c in enumerate(cals):
        if c is not None:
            ok = ~np.isnan(raw[:, i])
            out[ok, i] = c.predict(raw[ok, i])
    return out


def xgb_arm(train: pd.DataFrame, valid: pd.DataFrame, cols: List[str], log=S.log) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
    """XGBoost, the step-16 setting, one model per issue, five out-of-fold fits by the frame's folds: (validation raw, out-of-fold raw, run info)."""
    params = algos.resolve_params("classifier", "xgboost", "default")
    sc = PL.run_classifier(train, valid, cols, "xgboost", params, S.SEED, FS.fv()["oof_folds"], False, log)
    return sc.raw, sc.oof, {"fit_seconds": float(sc.fit_seconds.sum() + sc.oof_seconds.sum()), "resolved": sc.resolved[0], "n_fits": sc.n_fits}
