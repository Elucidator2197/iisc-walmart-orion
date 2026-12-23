"""The measures of algo_wide_v1 on validation W32-W36 (frame world, weights restore the fleet) for any calibrated score matrix [validation rows, 8]:
  A  tickets with the right issue in the top 3 (of the scorable validation tickets), and top 1; hours = resolved minus opened, uncapped;
  B  tickets caught by the weekly 1% list of the whole fleet with the share per issue (the step-21b L3 shares), also 0.25% and 5%; the plain fleet list (one issue per PC) is kept as f025/f1/f5.
Paired differences and 95% intervals: 1,000 resamples of PCs (the project's resampler), paired against a reference vector set."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import settings as S
from ew.frame_v3b import measures as MS
from ew.improve_v1 import core as IC

SHARES: Dict[float, np.ndarray] = {}


def l3_shares() -> Dict[float, np.ndarray]:
    if not SHARES:
        a = pd.read_csv("reports/improve_v1/l3_allocation_by_issue.csv")
        for total, g in a.groupby("total_budget_pct"):
            SHARES[float(total)] = g.set_index("issue").loc[S.SHORT, "budget_pct_of_PCs"].to_numpy(float)
    return SHARES


def vec_l3(cal: np.ndarray, shares: Dict[float, np.ndarray] = None) -> Dict[str, np.ndarray]:
    """Per scorable ticket: 1 if the weekly list with a budget per issue catches the ticket's issue on its PC (part of the last row counts as a fraction)."""
    b = IC.base()
    ctx = b.ctx
    shares = shares or l3_shares()
    r = np.where(ctx.has_row, ctx.row_of, 0)
    out = {}
    for total, key_name in ((0.25, "c025"), (1.0, "c1"), (5.0, "c5")):
        sh = shares[total]
        caught = np.zeros(len(ctx.t))
        for i in range(S.K):
            if sh[i] <= 0:
                continue
            key = np.where(ctx.open_m[:, i] | np.isnan(cal[:, i]), -np.inf, cal[:, i])
            f = MS.flagged_fraction(ctx, key, sh[i])
            caught = np.maximum(caught, np.where(ctx.has_row, ctx.flags[:, i] * f[r], 0.0))
        out[key_name] = caught
    return out


def vectors(cal: np.ndarray, shares: Dict[float, np.ndarray] = None) -> Dict[str, np.ndarray]:
    """h3, h1 (A); c025, c1, c5 (B, per-issue shares); f025, f1, f5 (the plain fleet list)."""
    fleet = IC.vectors(cal)
    out = {"h3": fleet["h3"], "h1": fleet["h1"]}
    out.update(vec_l3(cal, shares))
    out.update({"f025": fleet["c025"], "f1": fleet["c1"], "f5": fleet["c5"]})
    return out


def base_vectors() -> Dict[str, np.ndarray]:
    if "bv" not in SHARES:
        b = IC.base()
        SHARES["bv"] = vectors(b.base_cal)
    return SHARES["bv"]


def summary(vec: Dict[str, np.ndarray]) -> Dict[str, Any]:
    out = IC.summary({k: vec[k] for k in IC.VEC})
    b = IC.base()
    for k in ("f1", "f5"):
        out[f"{k}_tickets"] = float(vec[k][b.ctx.has_row].sum())
        out[f"{k}_hours"] = float((vec[k] * b.H)[b.ctx.has_row].sum())
    return out


def paired(vec: Dict[str, np.ndarray], ref: Dict[str, np.ndarray]) -> Dict[str, Any]:
    return IC.paired({k: vec[k] for k in IC.VEC}, {k: ref[k] for k in IC.VEC})


def save_vec(path: Path, vec: Dict[str, np.ndarray]) -> None:
    np.savez_compressed(path, **vec)


def load_vec(path: Path) -> Dict[str, np.ndarray]:
    z = np.load(path)
    return {k: z[k] for k in z.files}
