"""Fix method 1: always the most common fix of the training case tickets (the reference of plan 9.7). Scores = the training class frequencies."""

from __future__ import annotations

import numpy as np

from ew.explain.kg.context import KGData


def scores(ctx: KGData, n: int) -> np.ndarray:
    return np.tile(ctx.prior(), (n, 1))
