"""The calibrator of each frozen variant (PLAN 7.1, 7.7).

The method is the winner of the calibration contest. Each variant's calibrator is fitted on that variant's own saved validation predictions of the forward folds (the
counted rows of its winner's chosen setting at the calibration seed, one score per PC and day), so a variant is never calibrated on another variant's scores. A score the
variant did not give (a detector declared the row missing) is left out of the fit. A calibrator that cannot be fitted (one class only) stops the freeze: a model is never
frozen with a calibrator that was not fitted on its own predictions.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import numpy as np
import pandas as pd

from ew.contest import results
from ew.core import paths
from ew.freeze import winners
from ew.freeze.detector_fit import FreezeError
from ew.predictor import calibration as CAL


def method_of(scale: str, fcfg: Dict[str, Any]) -> str:
    """The calibration method the calibration contest chose at this scale."""
    contest = fcfg["calibration"]["contest"]
    body = winners.read_winner(contest, scale)
    chosen = results.chosen_setting(contest, body) if body else None
    if chosen is None:
        raise FreezeError(f"the winner file of {contest} at scale {scale} names no calibration method")
    return str(chosen["params"]["method"])


def options_of(scale: str, fcfg: Dict[str, Any]) -> Dict[str, Any]:
    """The options of the chosen calibration setting besides the method (C, bins, inner_folds: settings since EXTENDED_GRIDS); empty for the first plan's settings."""
    contest = fcfg["calibration"]["contest"]
    body = winners.read_winner(contest, scale)
    chosen = results.chosen_setting(contest, body) if body else None
    return {k: v for k, v in (chosen["params"] if chosen else {}).items() if k != "method"}


def saved_predictions(contest: str, scale: str, seed: int) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """(the scored predictions of the winner's forward folds at one seed, the rows they came from)."""
    body = winners.read_winner(contest, scale)
    rows = results.chosen_rows(contest, scale, body) if body else pd.DataFrame()
    rows = rows[rows["seed"] == seed] if len(rows) else rows
    if rows.empty:
        raise FreezeError(f"{contest} has no counted row of seed {seed} at scale {scale}: its predictions cannot calibrate the model")
    parts = [pd.read_parquet(paths.get_prediction_path(contest, r.key)).assign(fold=r.fold) for r in rows.sort_values("fold").itertuples()]
    return pd.concat(parts, ignore_index=True), rows


def fit(variant: str, contest: str, scale: str, method: str, seed: int, options: Dict[str, Any] = None) -> Tuple[Any, Dict[str, Any]]:
    """(fitted calibrator, what it was fitted on)."""
    preds, rows = saved_predictions(contest, scale, seed)
    preds = preds[~preds["score"].isna()]
    y, s = preds["label"].to_numpy(int), preds["score"].to_numpy(float)
    if len(set(y)) < 2:
        raise FreezeError(f"the saved predictions of {variant} hold one class only ({len(y)} rows, {int(y.sum())} cases): calibration method {method} cannot be fitted")
    cal = CAL.make(method, **(options or {})).fit(s, y)
    info = {"method": method, "options": dict(options or {}), "calibrator": type(cal).__name__, "source_contest": contest, "seed": int(seed), "folds": sorted(set(preds["fold"])),
            "rows": int(len(y)), "cases": int(y.sum()), "source_row_keys": sorted(rows["key"]), "score_min": float(np.min(s)), "score_max": float(np.max(s))}
    return cal, info
