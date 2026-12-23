"""Fix method 6: the text classifier (the fix-classifier contest's winner, plan 9.7) and method 7, text plus graph (Tier 2).

The classifier is trained on the fix pool of the fold (ew.classifiers.fix_data) and scores the knowledge-graph validation tickets; its class list may differ
from the graph's (the pool has more tickets), so the scores are mapped onto the graph's classes by name and the mass of a class the graph does not have is
added to the merged class. Late fusion (text plus graph): graph_weight x the nearest-cases vote + (1 - graph_weight) x the classifier probabilities.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.classifiers.fix_text import FixCandidate
from ew.core import paths


def winner_params(cfg: Dict[str, Any]) -> Dict[str, Any]:
    """{candidate, params}: the fix-classifier winner if its winner.json exists, else the default named in the kg block."""
    p = paths.get_winner_path(cfg["text_classifier"]["winner_file_contest"], "full")
    if p.is_file():
        w = json.loads(p.read_text())["winner"]
        return {"candidate": w["candidate"], "params": w["setting"], "source": "fix_classifier winner"}
    return {"candidate": cfg["text_classifier"]["candidate"], "params": cfg["text_classifier"]["params"], "source": "default (no fix_classifier winner saved)"}


def remap(proba: np.ndarray, from_classes: List[str], to_classes: List[str], merged: str) -> np.ndarray:
    out = np.zeros((proba.shape[0], len(to_classes)))
    for j, c in enumerate(from_classes):
        t = to_classes.index(c) if c in to_classes else to_classes.index(merged)
        out[:, t] += proba[:, j]
    return out


def scores(fix_candidate: FixCandidate, fix_train: pd.DataFrame, valid_keys: pd.Series, fix_valid: pd.DataFrame, params: Dict[str, Any],
           graph_classes: List[str], merged: str, seed: int = 0) -> np.ndarray:
    """Class probabilities for the graph's validation tickets (rows aligned to valid_keys; a ticket the fix pool lacks gets the prior row of zeros)."""
    from ew.classifiers.fix_text import merged_classes
    classes, lab = merged_classes(fix_train["resolution"].astype(str), int(fix_candidate.t["min_class_cases"]), fix_candidate.t["merged_class"])
    proba, _ = fix_candidate.scores(fix_train, fix_valid, params, classes, lab.to_numpy(), seed)
    mapped = remap(proba, classes, graph_classes, merged)
    pos = {k: i for i, k in enumerate(fix_valid["ticket_key"])}
    out = np.zeros((len(valid_keys), len(graph_classes)))
    for i, k in enumerate(valid_keys):
        if k in pos:
            out[i] = mapped[pos[k]]
    return out


def fuse(graph_scores: np.ndarray, text_scores: np.ndarray, graph_weight: float) -> np.ndarray:
    g = graph_scores / np.maximum(graph_scores.sum(axis=1, keepdims=True), 1e-12)
    t = text_scores / np.maximum(text_scores.sum(axis=1, keepdims=True), 1e-12)
    return graph_weight * g + (1.0 - graph_weight) * t
