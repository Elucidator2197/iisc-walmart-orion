"""Fix method 2: a random fix drawn by class frequency (seeds 0 to 4, plan 9.7).

For every ticket the classes are ranked by a weighted random draw without replacement (probability = the training class frequency), so the top-1 is a
frequency-weighted random fix and the top-3 the first three draws. Score = the negative rank (higher is better).
"""

from __future__ import annotations

import numpy as np

from ew.explain.kg.context import KGData


def scores(ctx: KGData, n: int, seed: int) -> np.ndarray:
    rng = np.random.RandomState(seed)
    p = np.maximum(ctx.prior(), 1e-12)
    keys = np.log(p)[None, :] - np.log(-np.log(rng.uniform(1e-12, 1.0, size=(n, len(p)))))      # Gumbel top-k = sampling without replacement
    ranks = np.argsort(np.argsort(-keys, axis=1), axis=1)
    return -ranks.astype(float)
