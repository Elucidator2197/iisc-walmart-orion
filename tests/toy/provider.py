"""Toy data provider: synthetic tabular data for the toy contest (tests only).

Sizes, feature count and label noise come from configs/contests/toy.yaml.
"""

from __future__ import annotations

import zlib
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.contest.provider import DataProvider
from ew.core.hashing import frame_hash as compute_frame_hash
from ew.core.privacy import key as make_pc_key


class ToyDataProvider(DataProvider):
    """Deterministic synthetic data per (scale, fold)."""

    def __init__(self, provider_cfg: Dict[str, Any]):
        self.cfg = provider_cfg

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        n = int(self.cfg["rows"][scale])
        k = int(self.cfg["features"])
        noise = float(self.cfg["label_noise"])
        rng = np.random.RandomState(zlib.crc32(f"{scale}|{fold}".encode()) % 100000)
        cols = [f"feat_{i}" for i in range(k)]

        def make(rows: int, tag: str, day: str) -> pd.DataFrame:
            x = rng.randn(rows, k)
            y = ((x[:, 0] + x[:, 1] + noise * rng.randn(rows)) > 0).astype(int)
            df = pd.DataFrame(x, columns=cols)
            df["label"] = y
            df["pc_key"] = [make_pc_key(f"{tag}_{scale}_{fold}_{i}") for i in range(rows)]
            df["ref_day"] = day
            return df

        return make(n, "train", "2026-09-01"), make(n // 2, "valid", "2026-09-08")

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        return compute_frame_hash({"provider": self.cfg, "scale": str(scale), "variant": variant or {}})

    def data_hash(self) -> str:
        return compute_frame_hash({"toy_data": self.cfg})
