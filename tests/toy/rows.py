"""Hand-made result rows for unit tests of the store and the selector (tests only)."""

from __future__ import annotations

import json
from typing import Any, Dict

import pandas as pd

from ew.contest.store import REQUIRED_COLUMNS


def make_row(
    key: str = "k1",
    status: str = "ok",
    scale: str = "smoke",
    candidate: str = "toy_lr",
    family: str = "linear",
    setting: Dict[str, Any] | None = None,
    metric_value: float = 0.75,
    fold: str = "2026-W36",
    seed: int = 0,
    frame_hash: str = "fh_valid",
    reference: bool = False,
    simplicity_rank: int = 1,
    tier: int = 1,
) -> Dict[str, Any]:
    reason = "" if status == "ok" else f"{status} for a test"
    return {
        "key": key, "run_id": "run_001", "contest": "toy", "candidate": candidate, "family": family,
        "params_json": json.dumps({"setting": setting or {"C": 1.0}, "resolved": {"C": 1.0, "tol": 0.0001},
                                   "reference": reference, "simplicity_rank": simplicity_rank}),
        "tier": tier, "stage": 1, "scale": scale, "variant_json": "{}", "fold": fold, "seed": seed,
        "n_train": 100, "n_train_cases": 10, "n_valid": 50, "n_valid_cases": 5,
        "metrics_json": json.dumps({"roc_auc": metric_value} if status == "ok" else {}),
        "seconds": 0.12, "peak_mb": 15.0, "status": status, "reason_or_traceback": reason,
        "frame_hash": frame_hash, "data_hash": "dh", "code_hash": "ch", "config_hash": "cfg",
        "packages_json": "{}", "started": "2026-10-25T12:00:00", "finished": "2026-10-25T12:00:01",
    }


def make_predictions(key: str = "k1") -> pd.DataFrame:
    return pd.DataFrame({"row_key": [key, key], "pc_key": ["pc_a", "pc_b"],
                         "ref_day": ["2026-09-08", "2026-09-08"], "label": [0, 1], "score": [0.2, 0.9]})


def make_rows_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame(rows)[REQUIRED_COLUMNS]
