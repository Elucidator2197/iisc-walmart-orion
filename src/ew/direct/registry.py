"""The run registry: every run writes results/runs/<run_id>/ and adds ONE row to results/runs/index.parquet and index.csv.

results/runs/<run_id>/   config.yaml (the resolved experiment), run.json (parameters of every part, library versions, seed, fit times, headline measures), per_issue.csv (validation scores of each
                         issue), importance.csv (input importance per issue where the algorithm has one), isotonic.json (the calibration functions), scores_validation.parquet and scores_oof.parquet
                         (per PC per Saturday: the keys of the frame, labels, weight, raw and calibrated scores; keys are the salted ones of the frame)
index.parquet / .csv     one row per run, counts and settings only, no identifier: a dashboard reads the index alone.
"""

from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import yaml

from ew.core import paths

INDEX_COLUMNS = ["run_id", "date", "kind", "experiment", "architecture", "input_set", "algorithm_json", "params_json", "alert_setup_json", "scaling", "seed", "status",
                 "scorable_tickets", "scorable_hours", "top3_tickets", "top3_hours", "top1_tickets", "top1_hours", "right_fix_top3", "right_fix_top1",
                 "alerts_1pct_tickets", "alerts_1pct_hours", "alerts_5pct_tickets", "alerts_5pct_hours", "median_days_warning_1pct",
                 "roc_auc_mean", "average_precision_mean", "brier_mean", "brier_fleet_rate_mean", "fit_seconds", "n_inputs", "n_train_rows", "n_validation_rows", "frame", "frame_hash", "code_version"]


def runs_root() -> Path:
    p = paths.get_results_dir() / "runs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def index_paths():
    return runs_root() / "index.parquet", runs_root() / "index.csv"


def new_run_id(experiment: str) -> str:
    return f"{experiment}_{time.strftime('%Y%m%d_%H%M%S')}"


def run_dir(run_id: str) -> Path:
    p = runs_root() / run_id
    p.mkdir(parents=True, exist_ok=True)
    return p


def versions() -> Dict[str, str]:
    out = {"python": sys.version.split()[0], "platform": platform.platform()}
    for m in ("numpy", "pandas", "scipy", "sklearn", "xgboost", "lightgbm", "duckdb"):
        try:
            out[m] = str(__import__(m).__version__)
        except Exception:
            pass
    return out


def read_index() -> pd.DataFrame:
    p, c = index_paths()
    if p.exists():
        return pd.read_parquet(p)
    return pd.DataFrame(columns=INDEX_COLUMNS)


def append_index(row: Dict[str, Any]) -> pd.DataFrame:
    """Add one row (columns in INDEX_COLUMNS order; missing ones are empty). Counts and settings only."""
    idx = read_index()
    new = pd.DataFrame([{c: row.get(c) for c in INDEX_COLUMNS}])
    for c in INDEX_COLUMNS:
        if idx[c].dtype == object and new[c].dtype != object:
            pass
    out = pd.concat([idx, new], ignore_index=True) if len(idx) else new
    num = [c for c in INDEX_COLUMNS if c not in ("run_id", "date", "kind", "experiment", "architecture", "input_set", "algorithm_json", "params_json", "alert_setup_json", "scaling", "status", "frame", "frame_hash", "code_version")]
    for c in num:
        out[c] = pd.to_numeric(out[c], errors="coerce")
    p, c = index_paths()
    out.to_parquet(p, index=False)
    out.to_csv(c, index=False)
    return out


def write_json(path: Path, obj: Any) -> None:
    def default(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return None if np.isnan(o) else float(o)
        if isinstance(o, (np.ndarray,)):
            return o.tolist()
        if isinstance(o, (pd.Timestamp,)):
            return str(o)
        return str(o)
    path.write_text(json.dumps(obj, indent=1, default=default), encoding="utf-8")


def write_yaml(path: Path, obj: Any) -> None:
    path.write_text(yaml.safe_dump(obj, sort_keys=False, allow_unicode=True), encoding="utf-8")


def latest(experiment: str, status: str = "ok") -> Optional[pd.Series]:
    idx = read_index()
    x = idx[(idx["experiment"] == experiment) & (idx["status"] == status)]
    return x.sort_values("date").iloc[-1] if len(x) else None


def update_index(run_id: str, fields: Dict[str, Any]) -> None:
    """Fill measures into the registry row of a run (used when the measures of a run are computed after the run itself, direct_daily_v1)."""
    idx = read_index()
    m = idx["run_id"] == run_id
    if not m.any():
        raise KeyError(run_id)
    for k, v in fields.items():
        if k in idx.columns:
            if idx[k].dtype == object and not isinstance(v, str) and v is not None:
                idx[k] = idx[k].astype(object)
            idx.loc[m, k] = v
    p, c = index_paths()
    idx.to_parquet(p, index=False)
    idx.to_csv(c, index=False)
