"""Shapley values per alert for the models of B and A+B (PLAN 7.3): which readings pushed the risk up.

Estimated by permutation sampling (Strumbelj and Kononenko, 2014), the estimator behind the shap package's PermutationExplainer, written here so that the
additivity can be checked exactly and the sampling error is reported. Players are the 15 readings (each with its 9 summaries) and, for A+B, each
detector-score column on its own. A player that is "absent" takes the values of a background row drawn from healthy training rows (interventional
Shapley). Each sampled permutation goes from f(background) to f(alert) one player at a time, so the values add up to f(alert) - mean f(background)
exactly for every permutation; only the split between players is sampled. Port of _archive/old_src/orion_ew/explain/shapley.py (`shapley`, `explain`).
Settings: the `shapley` block of configs/explain.yaml.
"""

from __future__ import annotations

from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.cases import features as F


def reading_groups(columns: Sequence[str], extra_players: Sequence[str] = ()) -> Dict[str, List[int]]:
    """Players: every reading with its summaries (columns named `<reading>_<summary>`), then each extra column (a detector score) on its own."""
    groups: Dict[str, List[int]] = {}
    for i, c in enumerate(columns):
        if c in extra_players:
            groups[c] = [i]
            continue
        reading = next((m for m in F.METRICS if c.startswith(m + "_")), None)
        groups.setdefault(reading or c, []).append(i)
    return groups


def shapley(f: Callable[[np.ndarray], np.ndarray], x: np.ndarray, background: np.ndarray, groups: Dict[str, List[int]], n_perm: int, seed: int
            ) -> Tuple[pd.DataFrame, pd.DataFrame, np.ndarray, float, np.ndarray]:
    """(phi [n x players], standard error, f(x), mean f(background), sampled reference per alert). f maps a matrix of rows to one number per row.
    phi of an alert adds up exactly to f(x) - its sampled reference (the mean of f over the background rows its permutations drew)."""
    rng = np.random.default_rng(seed)
    names, idx = list(groups), list(groups.values())
    g = len(names)
    phi, se, fx, sampled = np.zeros((len(x), g)), np.zeros((len(x), g)), f(x), np.zeros(len(x))
    for i, row in enumerate(x):
        z = np.repeat(background[rng.integers(0, len(background), n_perm)][:, None, :], g + 1, axis=1)
        orders = np.array([rng.permutation(g) for _ in range(n_perm)])
        for step in range(g):
            for p in range(n_perm):
                cols = idx[orders[p, step]]
                z[p, step + 1:][:, cols] = row[cols]
        out = f(z.reshape(-1, x.shape[1])).reshape(n_perm, g + 1)
        sampled[i] = out[:, 0].mean()
        gains = np.diff(out, axis=1)
        contrib = np.zeros((n_perm, g))
        np.put_along_axis(contrib, orders, gains, axis=1)
        phi[i], se[i] = contrib.mean(0), (contrib.std(0, ddof=1) / np.sqrt(n_perm) if n_perm > 1 else 0.0)
    return pd.DataFrame(phi, columns=names), pd.DataFrame(se, columns=names), fx, float(f(background).mean()), sampled


def explain(model, x: np.ndarray, background: np.ndarray, groups: Dict[str, List[int]], cfg: Dict[str, object]) -> Dict[str, object]:
    """Shapley values of the risk (probability of the positive class) for the rows x of the model's input matrix."""
    f = lambda z: model.predict_proba(z)[:, 1]                                      # noqa: E731
    phi, se, fx, base, sampled = shapley(f, x, background, groups, int(cfg["permutations"]), int(cfg["seed"]))
    resid = float(np.abs(phi.sum(axis=1).to_numpy() - (fx - sampled)).max()) if len(x) else 0.0
    return {"phi": phi, "se": se, "risk": fx, "base": base, "sampled_base": sampled, "additivity_gap": resid}


def top_reasons(phi: pd.DataFrame, top: int) -> List[List[Tuple[str, float]]]:
    """For every alert the players that raise the risk most: [(player, value), ...], positive values only."""
    out = []
    for _, row in phi.iterrows():
        s = row[row > 0].sort_values(ascending=False).head(top)
        out.append([(k, float(v)) for k, v in s.items()])
    return out
