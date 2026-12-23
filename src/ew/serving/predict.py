"""Scoring with a frozen model (models/<variant>/, written at the freeze by AG8) and the reasons of an alert.

load_model(variant) returns None when no model is frozen yet; every function that needs one then raises NotComputed, which the API turns into a 503 "not computed yet".
The model file is models/<variant>/model.joblib with a manifest models/<variant>/manifest.json (sha256 of the file; the file is refused if the hash differs). A frozen
B or A+B model has predict_proba on the 135 inputs (plus the detector scores for A+B). Reasons: Shapley values for B and A+B (ew.explain.reasons), the detectors that
fired and the readings beyond the healthy 80th percentile for A. Nothing here trains or writes anything.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.core import config, paths


class NotComputed(RuntimeError):
    """The data this answer needs does not exist yet."""


def model_dir(variant: str):
    return paths.get_model_dir(variant)


def load_model(variant: str) -> Optional[Any]:
    d = model_dir(variant)
    f, m = d / "model.joblib", d / "manifest.json"
    if not f.is_file():
        return None
    if m.is_file():
        want = json.loads(m.read_text(encoding="utf-8")).get("sha256")
        got = hashlib.sha256(f.read_bytes()).hexdigest()
        if want and want != got:
            raise ValueError(f"{f} does not match its manifest (sha256 differs)")
    import joblib
    return joblib.load(f)


def score(variant: str, x: pd.DataFrame, calibrated: bool = False) -> np.ndarray:
    """Risk of each row of x. A frozen model of the freeze (ew.serving.frozen) scores a table of frame rows (`score_table`: for A+B and A the detectors read what they
    need from the table); a plain model scores the 135 inputs in ew.cases.features.FEATURE_COLS order. calibrated=True returns the calibrated probability."""
    model = load_model(variant)
    if model is None:
        raise NotComputed(f"no frozen model for variant {variant} (models/{variant}/model.joblib)")
    if hasattr(model, "score_table"):
        return model.risk_table(x) if calibrated else model.score_table(x)
    cols = getattr(model, "feature_names_in_", None) or F.FEATURE_COLS
    return model.predict_proba(x[list(cols)].to_numpy(float))[:, 1]


def reasons(variant: str, x: pd.DataFrame, background: pd.DataFrame) -> List[Dict[str, Any]]:
    from ew.explain import reasons as RS
    model = load_model(variant)
    if model is None:
        raise NotComputed(f"no frozen model for variant {variant}")
    cfg = config.load_section("explain")["shapley"]
    cols = list(getattr(model, "feature_names_in_", None) or F.FEATURE_COLS)
    det = [c for c in cols if c.startswith("ab_")]
    return RS.shapley_reasons(model, x[cols].to_numpy(float), background[cols].to_numpy(float), cols, cfg, variant, det)
