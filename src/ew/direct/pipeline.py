"""frame -> model -> calibrated scores.

One classifier per issue (one versus rest). For every issue: a fit on all training rows (W22-W31) that scores the validation rows (W32-W36); five fits on four-fifths of the training weeks (the five
folds of two weeks of the frame, fitted on the other eight) that score the held-out weeks; an isotonic regression per issue on those out-of-fold training scores with the training row weights (cases 1,
healthy rows the number of healthy PCs each stands for), so that it estimates the whole-fleet rate, applied to the validation scores of the full fit. Rows are fitted without their weights unless the
experiment says `fit_weights: true` (round 1 and 2 did not). The test block and the live weeks are never loaded.
"""

from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np
import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST


def input_columns(df: pd.DataFrame) -> List[str]:
    from ew.frame_v3b import models as MD
    return MD.input_columns(df)


class Scores:
    """Result of one classifier run."""

    def __init__(self, k: int, n_valid: int, n_train: int):
        self.raw = np.full((n_valid, k), np.nan)
        self.cal = np.full((n_valid, k), np.nan)
        self.oof = np.full((n_train, k), np.nan)
        self.cals: List[Any] = []
        self.fit_seconds = np.zeros(k)
        self.oof_seconds = np.zeros(k)
        self.importance: List[Dict[str, float]] = [{} for _ in range(k)]
        self.resolved: List[Dict[str, Any]] = [{} for _ in range(k)]
        self.skipped: Dict[int, str] = {}
        self.n_fits = 0
        self.models: Dict[int, Any] = {}                      # the fitted classifier of each issue (full fit), only when `keep_models` is set (mixed_v1 scores the whole fleet with them)


def run_classifier(train: pd.DataFrame, valid: pd.DataFrame, cols: Sequence[str], algo: str, params: Dict[str, Any], seed: int, oof_folds: Dict[str, List[int]],
                   fit_weights: bool = False, log: Callable[[str], None] = CF.log, issues: Optional[Sequence[int]] = None, keep_models: bool = False) -> Scores:
    """Fit, score and calibrate the classifier `algo` with `params` for each issue."""
    k = len(ST.targets())
    params = dict(params)
    if params.get("native_missing_prefixes"):                      # inputs that keep their NaN (XGBoost handles them): by name prefix -> column positions
        pre = tuple(params["native_missing_prefixes"])
        params["native_missing_columns"] = [j for j, c in enumerate(cols) if c.startswith(pre)]
    X_tr = train[list(cols)].to_numpy(float)
    X_va = valid[list(cols)].to_numpy(float)
    w_tr = train["weight"].to_numpy(float) if fit_weights else None
    out = Scores(k, len(valid), len(train))
    for i in (range(k) if issues is None else issues):
        y = train[f"t{i}"].to_numpy(int)
        if y.sum() < 3 or (y == 0).sum() < 3:
            out.skipped[i] = f"{int(y.sum())} positive and {int((y == 0).sum())} negative training rows: both classes need at least 3"
            log(f"  issue {i} {ST.targets()[i]}: skipped ({out.skipped[i]})")
            continue
        t0 = time.time()
        clf = algos.build("classifier", algo, params, seed).fit(X_tr, y, w_tr)
        out.raw[:, i] = clf.predict_proba(X_va)
        if keep_models:
            out.models[i] = clf
        out.fit_seconds[i] = time.time() - t0
        out.importance[i] = clf.importance(list(cols))
        out.resolved[i] = clf.resolved_params()
        out.n_fits += 1
        t1 = time.time()
        for fold, weeks in oof_folds.items():
            held = train["wk"].isin(weeks).to_numpy()
            c2 = algos.build("classifier", algo, params, seed).fit(X_tr[~held], y[~held], None if w_tr is None else w_tr[~held])
            out.oof[held, i] = c2.predict_proba(X_tr[held])
            out.n_fits += 1
        out.oof_seconds[i] = time.time() - t1
        log(f"  issue {i} {ST.targets()[i]}: full fit {out.fit_seconds[i]:.1f} s, 5 out-of-fold fits {out.oof_seconds[i]:.1f} s")
    out.cals = SG.fit_isotonic(out.oof, train)
    out.cal = SG.apply_isotonic(out.cals, out.raw)
    return out
