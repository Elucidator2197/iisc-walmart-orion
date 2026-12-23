"""Variants of improve_v1 that need MORE ROWS than BASE (inputs are built for the new rows only, with the frame_v3b builders; the rows BASE already has keep their inputs):

  s3_double   S3: twice the healthy rows per case in the training weeks (40 instead of 20 per case; a superset of BASE's rows by the salted hash order; weights recomputed)
  l4_all      L4: every eligible PC-Saturday of the training weeks (no matched sampling; weights 1); the memory estimate is printed first and the run is skipped over 16 GB
"""

from __future__ import annotations

import time
from typing import Optional, Tuple

import numpy as np
import pandas as pd

from ew.improve_v1 import core as C
from ew.improve_v1 import frames as FR
from ew.improve_v1 import part2 as P2
from ew.improve_v1 import settings as S

ID = P2.ID


def extended_train(name: str, healthy_per_case: int, log=S.log) -> Tuple[pd.DataFrame, int]:
    """BASE's training frame with the rows of a larger healthy sample added (rows with their new weights; inputs of the new rows built)."""
    b = C.base()
    rows = FR.build_rows(name, 43, 22, 31, healthy_per_case, 7, log)
    have = b.tr[["pc_key", "ref_day"]].copy()
    new = FR.new_rows_only(name, rows, b.tr)
    if len(new):
        X_new = FR.build_inputs(f"{name}_new_inputs", new, 43, log)
        new = pd.concat([new[ID].reset_index(drop=True), X_new.reset_index(drop=True)], axis=1)
    old_map = {(k, pd.Timestamp(d)): i for i, (k, d) in enumerate(zip(b.tr["pc_key"], b.tr["ref_day"]))}
    new_map = {(k, pd.Timestamp(d)): i for i, (k, d) in enumerate(zip(new["pc_key"], new["ref_day"]))} if len(new) else {}
    keep_cols = ID + b.cols
    parts = []
    for k, d in zip(rows["pc_key"], rows["ref_day"]):
        key = (k, pd.Timestamp(d))
        parts.append((0, old_map[key]) if key in old_map else (1, new_map[key]))
    src = np.array([p[0] for p in parts])
    pos = np.array([p[1] for p in parts])
    out = pd.concat([b.tr.iloc[pos[src == 0]][keep_cols], new.iloc[pos[src == 1]][keep_cols] if len(new) else b.tr.iloc[0:0][keep_cols]], ignore_index=True)
    order = np.concatenate([np.flatnonzero(src == 0), np.flatnonzero(src == 1)])
    w = rows["weight"].to_numpy(float)[order]
    out["weight"] = w                                                   # the new sample's weights (whole-fleet rate)
    out["part"] = rows["part"].to_numpy()[order]
    out["label"] = rows["label"].to_numpy()[order]
    for i in range(S.K):
        out[f"t{i}"] = rows[f"t{i}"].to_numpy()[order]
    out["ref_day"] = pd.to_datetime(rows["ref_day"].to_numpy()[order])
    out = out.sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)
    return out, int(len(new))


def s3_double(log=S.log) -> None:
    b = C.base()
    if (C.vdir("s3_healthy_double") / "result.json").exists():
        return
    tr, n_new = extended_train("rows_hp40", 40, log)
    ratio = (tr["part"] == "healthy").sum() / max((tr["part"] == "case").sum(), 1)
    log(f"S3 double: {len(tr):,} training rows ({n_new:,} new), healthy per case {ratio:.1f}")
    C.fit_variant("s3_healthy_double", train=tr, description="twice the healthy rows per case in the training weeks (40 per case)", variant={"healthy_per_case": 40}, log=log)


def l4_estimate(log=S.log) -> dict:
    """Rows and memory of all PC-weeks of the training weeks, before anything is built."""
    from ew.frame_v3b import rows as RW
    el = RW.load_eligible(1)
    el = el[el["wk"].between(22, 31) & ~(el["any_excluded"] & ~el["case"])]
    n = len(el)
    gb = n * len(C.base().cols) * 8 / 1e9
    peak = gb * 2.6                                       # float64 matrix + the imputed copy of a fit + the XGBoost matrix and the fold copies
    rec = {"eligible_rows_training_weeks": int(n), "float64_matrix_gb": gb, "estimated_peak_gb": peak, "ram_limit_gb": 16}
    return rec


def l4_all(log=S.log) -> Optional[dict]:
    import json
    est = l4_estimate()
    out = S.report_dir() / "l4_memory_estimate.json"
    out.write_text(json.dumps(est, indent=1))
    log(f"L4 all PC-weeks: {est['eligible_rows_training_weeks']:,} rows, float64 matrix {est['float64_matrix_gb']:.1f} GB, estimated peak {est['estimated_peak_gb']:.1f} GB (limit 16 GB)")
    if est["estimated_peak_gb"] > est["ram_limit_gb"]:
        log("L4 skipped: the estimate is over 16 GB of RAM (see l4_memory_estimate.json)")
        return None
    if (C.vdir("l4_all_pc_weeks") / "result.json").exists():
        return None
    tr, n_new = extended_train("rows_all", 10 ** 6, log)
    log(f"L4: {len(tr):,} training rows ({n_new:,} new)")
    C.fit_variant("l4_all_pc_weeks", train=tr, description="all eligible PC-Saturdays in the training weeks (no matched sampling)", variant={"healthy_per_case": "all"}, log=log)
    return est


def run(names, log=S.log) -> None:
    for n in names:
        S.check_disk(n)
        t0 = time.time()
        {"s3_double": s3_double, "l4_all": l4_all}[n](log)
        log(f"bigger {n} done in {(time.time() - t0) / 60:.1f} min; free disk {S.free_gb():.1f} GB")
