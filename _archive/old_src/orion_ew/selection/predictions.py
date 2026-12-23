"""Save per-example fold predictions for every model trained (Step 5, Prompt 11d2).

Controlled by the environment variable ORION_SAVE_PREDICTIONS:
  "1" (default) = enabled - predictions are written to <tuning_run>/predictions/
  "0"           = disabled - all save calls return immediately
"""

import json
import os

import numpy as np
import pandas as pd

from orion_ew.common import config as C


def enabled():
    """True unless ORION_SAVE_PREDICTIONS is explicitly set to "0"."""
    return os.environ.get("ORION_SAVE_PREDICTIONS", "1") != "0"


def _out_dir():
    """Return (and create) the predictions/ subfolder of the current tuning run directory."""
    d = C.TUNING_OUT / "predictions"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe(s):
    """Make a string safe for use in file names."""
    return (str(s).replace(" ", "_").replace("/", "_").replace("+", "")
            .replace("->", "to").replace("(", "").replace(")", ""))


def save_fold_predictions(keys, scores, labels, fold_name, weeks, study, family=None):
    """Save one fold's per-example predictions to a parquet file.

    Parameters
    ----------
    keys : array-like   Example identifier (pc_key / ticket index) per validation row.
    scores : array-like Predicted score per validation row.
    labels : array-like True label (0 / 1) per validation row.
    fold_name : str     Human-readable fold label (e.g. "W35+W36+W37+W38 -> W39").
    weeks : array-like  Week label per validation row.
    study : str         Study identifier (e.g. "1_windows", "9_onset").
    family : str, opt   Sub-study, algorithm family, or feature-set name.

    Returns the written path, or None when saving is disabled.
    """
    if not enabled():
        return None
    df = pd.DataFrame({
        "pc_key": np.asarray(keys),
        "score": np.asarray(scores, dtype=float),
        "label": np.asarray(labels, dtype=int),
        "fold": str(fold_name),
        "week": np.asarray(weeks),
    })
    parts = [study]
    if family:
        parts.append(_safe(family))
    parts.append(_safe(fold_name))
    path = _out_dir() / f"{'__'.join(parts)}.parquet"
    df.to_parquet(path, index=False)
    return path


def save_grid_predictions(keys, weeks, labels, fold_preds_by_combo, fold_labels, study, family):
    """Bulk-save predictions from a grid search (all combos, all folds) into one parquet file.

    Parameters
    ----------
    keys : array-like              Example identifier for each row in the development set.
    weeks : array-like             Week label for each row.
    labels : array-like            True label for each row.
    fold_preds_by_combo : list     [(params_dict, [(va_idx_array, va_score_array) | None, ...]), ...]
    fold_labels : list of str      Human-readable name for each fold.
    study : str                    Study identifier.
    family : str                   Algorithm family name.

    Returns the written path, or None when disabled or no predictions were collected.
    """
    if not enabled() or not fold_preds_by_combo:
        return None
    keys = np.asarray(keys)
    weeks = np.asarray(weeks)
    labels = np.asarray(labels, dtype=int)
    parts = []
    for params, fold_preds in fold_preds_by_combo:
        pj = json.dumps(params, sort_keys=True, default=str)
        for fi, fp in enumerate(fold_preds):
            if fp is None:
                continue
            va_idx, va_scores = np.asarray(fp[0]), np.asarray(fp[1], dtype=float)
            parts.append(pd.DataFrame({
                "pc_key": keys[va_idx],
                "score": va_scores,
                "label": labels[va_idx],
                "fold": fold_labels[fi] if fi < len(fold_labels) else str(fi),
                "week": weeks[va_idx],
                "params": pj,
            }))
    if not parts:
        return None
    df = pd.concat(parts, ignore_index=True)
    path = _out_dir() / f"{study}__{_safe(family)}__all_predictions.parquet"
    df.to_parquet(path, index=False)
    return path
