"""One stored row of the locked test per model and set (rule 11): the schema of every contest row (ew.contest.store.REQUIRED_COLUMNS) filled for a frozen model scored once
on the rows of the locked test or of the live check.

The row says which model (variant, family, the winner setting, the sha256 of the model file, the calibration method), which set (fold = its weeks, stage 1 for the locked
test and 2 for the live check, scale), how many rows and cases the model was fitted on and scored on, every measure with its thresholds and confusion matrices, seconds and
peak memory, the status with its reason or traceback, the frame, data, code and config hashes, the package versions and the start and finish times. The scores and the
calibrated probabilities of every row are the predictions file of the row. A model that was not fitted at the freeze (A+B when not adopted) is a skipped row with the reason.
Locked rows count when their status is ok whatever the code is later (ew.contest.results.counted_rows(..., hashes=False)): they cannot be recomputed.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest.runner import get_installed_packages_info
from ew.core import hashing, paths

_CODE_FILES = ("src/ew/cases/locked.py", "src/ew/freeze/locked_*.py", "src/ew/serving/frozen.py", "configs/freeze.yaml")
CONTEST = "locked_test"


def code_hash() -> str:
    """One hash of the code and settings of the locked test: the rows builder, the scoring modules, the frozen-model classes and configs/freeze.yaml."""
    root = paths.get_root()
    files = sorted({p for pattern in _CODE_FILES for p in root.glob(pattern) if "__pycache__" not in p.parts})
    return hashing.sha256_str("\n".join(f"{p.relative_to(root).as_posix()}:{hashing.sha256_file(p)}" for p in files))


def fold_label(spec: Dict[str, Any]) -> str:
    """The `fold` of the rows of one set: its weeks, e.g. 2026-W40+2026-W41."""
    return "+".join(spec["weeks"])


def frame_hash(which: str, scale: str, frame: pd.DataFrame, lcfg: Dict[str, Any]) -> str:
    """Hash of what defines the rows of the set: their identities, labels and weights, the frame settings, the store identity and the locked settings."""
    s = P.scale_settings(FR.FrameSettings(), scale)
    settings = {k: v for k, v in lcfg.items() if k != "statement"}
    return hashing.sha256_str(hashing.canonical_json({"set": which, "scale": scale, "content": FR.content_hash(frame), "data": FR.data_identity(), "settings": s.as_dict(),
                                                      "locked": settings}))


class SetContext:
    """What every row of one set shares."""

    def __init__(self, which: str, scale: str, lcfg: Dict[str, Any], record: Dict[str, Any], frame: pd.DataFrame, project: Dict[str, Any], fcfg: Dict[str, Any], run_id: str):
        self.which, self.scale, self.lcfg, self.record, self.run_id = which, scale, lcfg, record, run_id
        self.spec = lcfg[which]
        self.frame_hash = frame_hash(which, scale, frame, lcfg)
        self.data_hash = FR.data_identity()
        self.code_hash = code_hash()
        self.config_hash = hashing.config_hash(project, {"freeze": fcfg, "locked": lcfg})
        self.packages = get_installed_packages_info()
        self.rows, self.cases = int(len(frame)), int(frame["label"].sum())


def model_sha256(variant: str, scale: str) -> str:
    p = paths.get_model_manifest_path(variant, scale)
    return str(json.loads(p.read_text(encoding="utf-8")).get("sha256", "")) if p.is_file() else ""


def make_row(ctx: SetContext, variant: str, rank: int, status: str, metrics: Optional[Dict[str, Any]], seconds: float, peak_mb: float, reason: str,
             started: str, finished: str, n_valid: int = 0, n_valid_cases: int = 0) -> Dict[str, Any]:
    """The stored row of one model on one set."""
    rec = (ctx.record.get("variants") or {}).get(variant, {})
    training = ctx.record.get("training", {})
    params = {"setting": rec.get("winner_setting") or {}, "reference": False, "simplicity_rank": int(rank),
              "resolved": {"model_sha256": model_sha256(variant, ctx.scale), "calibration": (rec.get("calibration") or {}).get("method"), "family": rec.get("family"),
                           "inputs": rec.get("inputs"), "score_set": rec.get("score_set"), "detectors": [d.get("detector_id") for d in rec.get("detectors", [])],
                           "frozen_at_scale": ctx.record.get("scale"), "set": ctx.which, "set_label": ctx.spec["label"]}}
    key = hashing.job_key(contest=CONTEST, candidate=variant, params={"variant": variant, "set": ctx.which}, fold=fold_label(ctx.spec), seed=int(ctx.lcfg["seed"]),
                          scale=ctx.scale, frame_hash=ctx.frame_hash, code_hash=ctx.code_hash, variant={"set": ctx.which}, config_hash=ctx.config_hash)
    return {"key": key, "run_id": ctx.run_id, "contest": CONTEST, "candidate": variant, "family": str(rec.get("family") or variant),
            "params_json": hashing.canonical_json(params), "tier": 1, "stage": int(ctx.spec["stage"]), "scale": ctx.scale,
            "variant_json": hashing.canonical_json({"set": ctx.which}), "fold": fold_label(ctx.spec), "seed": int(ctx.lcfg["seed"]),
            "n_train": int(training.get("rows", 0)), "n_train_cases": int(training.get("cases", 0)), "n_valid": int(n_valid), "n_valid_cases": int(n_valid_cases),
            "metrics_json": hashing.canonical_json(metrics or {}), "seconds": float(seconds), "peak_mb": float(peak_mb), "status": status, "reason_or_traceback": reason,
            "frame_hash": ctx.frame_hash, "data_hash": ctx.data_hash, "code_hash": ctx.code_hash, "config_hash": ctx.config_hash,
            "packages_json": hashing.canonical_json(ctx.packages), "started": started, "finished": finished}


def predictions(table: pd.DataFrame, raw, risk) -> pd.DataFrame:
    """The predictions file of a row: one line per row of the set with its score and calibrated probability (the columns the contest store asks for come first)."""
    return pd.DataFrame({"pc_key": table["pc_key"].to_numpy(), "ref_day": pd.to_datetime(table["ref_day"]).astype(str).to_numpy(), "label": table["label"].to_numpy(int),
                         "score": np.asarray(raw, dtype=float), "risk": np.asarray(risk, dtype=float), "week": table["week"].to_numpy(), "seen": table["seen"].to_numpy(bool),
                         "known_problem": table["known_problem"].to_numpy(bool), "weight": table["weight"].to_numpy(float)})


def now() -> str:
    return datetime.now().isoformat()
