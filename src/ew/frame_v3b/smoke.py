"""Smoke of the Issue B contests on a synthetic frame: the first setting of every candidate is fitted on a few hundred random rows with the real candidate class. Reads no data and
writes nothing; the real frames are built by `python -m ew.frame_v3b rows|inputs`."""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd


def synthetic_frame(n: int = 600, k: int = 8, p: int = 20, seed: int = 0):
    """(train, valid) frames with the columns of the real frames: keys, weight, labels t0..t7 and `p` input columns."""
    rng = np.random.RandomState(seed)

    def one(m: int, wk0: int, shift: float):
        x = rng.randn(m, p)
        d = pd.DataFrame(x, columns=[f"x{i}" for i in range(p)])
        for i in range(k):
            y = (rng.rand(m) < 0.15).astype(int)
            y[:4] = 1
            y[4:8] = 0
            d[f"t{i}"] = y
            d.loc[y == 1, "x0"] += shift
        d["label"] = d[[f"t{i}" for i in range(k)]].max(axis=1)
        d["pc_key"] = [f"pc{j % 150}" for j in range(m)]
        d["ref_day"] = pd.Timestamp("2026-08-08")
        d["wk"] = wk0 + (np.arange(m) % 2)
        d["week"] = [f"2026-W{w:02d}" for w in d["wk"]]
        d["block"], d["days"], d["any_excluded"], d["weight"], d["part"], d["label_end"] = "x", 43, 0, 1.0, "case", pd.Timestamp("2026-08-14")
        return d
    return one(n, 22, 1.0), one(n // 2, 32, 1.0)


def run(contest: str) -> Dict[str, Any]:
    """Fit the first Tier-1 setting of every candidate of the contest on the synthetic frame; returns {candidate: roc_auc}."""
    from ew.contest.grid import expand_grid
    from ew.core import config
    from ew.predictor.contests import FACTORIES
    cfg = config.load_contest_config(contest)
    cands = FACTORIES[contest](cfg)
    train, valid = synthetic_frame()
    out: Dict[str, Any] = {}
    seen = set()
    for s in expand_grid(cfg):
        if s.candidate_name in seen or s.tier > 1:
            continue
        seen.add(s.candidate_name)
        p = dict(s.params)
        p["issue"] = cfg["tickets"]["target_issues"][0]
        params = {k: (min(v, 20) if k in ("n_estimators",) and isinstance(v, int) else v) for k, v in p.items()}
        preds, metrics, _ = cands[s.candidate_name].fit_score(train, valid, params, seed=0)
        assert len(preds) == len(valid) and 0.0 <= metrics["roc_auc"] <= 1.0
        out[s.candidate_name] = round(float(metrics["roc_auc"]), 3)
    return out
