"""The frame of an experiment: the rows and input groups of contest frame_v3b for an input set (raw scaling), train and validation blocks. The test block is refused here and nowhere read."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from ew.core.hashing import canonical_json, sha256_str
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST

FRAME = "frame_v3b"
EXTRA_GROUPS = ("WIFI", "PROFILEW")             # direct_daily_v1 step 0(a): the Wi-Fi inputs and the profile flag "has a wireless reading in the window" (kept outside the frame files)


def extra_dir() -> Path:
    from ew.core import paths
    return paths.get_results_dir("direct_daily_v1") / "weekly_extra"


def extra_kept() -> Dict[str, List[str]]:
    return json.loads((extra_dir() / "kept.json").read_text())


def gap_dir(gap: int) -> Path:
    return RW.gap_dir(gap)


def record(gap: int) -> Dict[str, Any]:
    return json.loads((gap_dir(gap) / "frame.json").read_text())


def kept_columns(gap: int, groups: List[str]) -> List[str]:
    rec = record(gap)
    return [c for g in groups for c in (extra_kept()[g] if g in EXTRA_GROUPS else rec["kept"][g])]


def load_block(gap: int, block: str, groups: List[str], scaling: str = "raw") -> pd.DataFrame:
    """Rows (keys, labels t0..t7, weight) followed by the kept inputs of the groups. Raw scaling only."""
    if block not in ("train", "validation"):
        raise PermissionError(f"block '{block}' is not available: the test block (W37-W41) has rows only and the live weeks are not in the frame; no model reads them")
    if scaling != "raw":
        raise ValueError("direct_v1 uses raw values (no week standardisation)")
    rows = RW.load_rows(gap, block)
    rec = record(gap)
    parts = [rows]
    for g in groups:
        if g in EXTRA_GROUPS:
            parts.append(pd.read_parquet(extra_dir() / f"inputs_{block}_raw_{g}.parquet").drop(columns=["row"]))
            continue
        if not rec["kept"][g]:
            continue
        parts.append(pd.read_parquet(gap_dir(gap) / f"inputs_{block}_raw_{g}.parquet").drop(columns=["row"]))
    return pd.concat(parts, axis=1)


def frame_hash(gap: int, groups: List[str]) -> str:
    """Hash of the frame files an input set reads (the file hashes of frame.json) and its columns."""
    rec = record(gap)
    from ew.core.hashing import sha256_file
    files = {f"inputs_{b}_raw_{g}.parquet": rec["files"].get(f"inputs_{b}_raw_{g}.parquet") for b in ("train", "validation") for g in groups if g not in EXTRA_GROUPS and rec["kept"][g]}
    files.update({f"extra_{b}_{g}": sha256_file(extra_dir() / f"inputs_{b}_raw_{g}.parquet") for b in ("train", "validation") for g in groups if g in EXTRA_GROUPS})
    files.update({f"rows_{b}.parquet": rec["files"][f"rows_{b}.parquet"] for b in ("train", "validation")})
    return sha256_str(canonical_json({"base": rec.get("base_hash"), "files": files, "columns": {g: (extra_kept()[g] if g in EXTRA_GROUPS else rec["kept"][g]) for g in groups}}))
