"""Profile codes as a side file keyed by the row key (pc_key, reference day) (AG4 decision 3).

The four codes (crc32 of model, manufacturer, chassis, operating system as of the window end) are not part of the frame
that candidates read, so the frame hash does not change. ensure_side_file extracts them from the frame file (or computes
them if the frame has none) into data/cases/profile_<frame name>.parquet; attach joins them onto a fold's table.
A candidate asks for them with the setting profile_codes: true; the reference setting uses false.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd

from ew.cases import features as F
from ew.core import paths

KEY = ["pc_key", "ref_day"]
COLS: List[str] = list(F.PROFILE_COLS)


def ensure_side_file(frame_path: Path) -> Path:
    """Write (once) the side file of a frame file and return its path."""
    side = paths.get_profile_path(frame_path)
    if side.is_file():
        return side
    have = [c for c in COLS if c in _columns(frame_path)]
    if len(have) == len(COLS):
        df = pd.read_parquet(frame_path, columns=KEY + COLS)
    else:
        base = pd.read_parquet(frame_path, columns=KEY + ["end_day"])
        df = base[KEY].copy()
        df[COLS] = F.profile_codes(base["pc_key"], base["end_day"])
    side.parent.mkdir(parents=True, exist_ok=True)
    tmp = side.with_name(side.name + ".tmp")
    df.to_parquet(tmp, index=False, compression="zstd")
    tmp.replace(side)
    return side


def _columns(path: Path) -> List[str]:
    import pyarrow.parquet as pq
    return pq.ParquetFile(path).schema.names


def attach(df: pd.DataFrame) -> pd.DataFrame:
    """The table with the four profile columns joined by (pc_key, ref_day); needs df.attrs['frame_path'] (set by the provider)."""
    fp = df.attrs.get("frame_path")
    if not fp:
        raise ValueError("this table has no frame_path; profile codes can only be attached to provider tables")
    side = pd.read_parquet(ensure_side_file(Path(fp)))
    out = df.merge(side, on=KEY, how="left", validate="one_to_one")
    if out[COLS].isna().any().any():
        raise ValueError("profile side file lacks rows of this table")
    out.attrs.update(df.attrs)
    return out
