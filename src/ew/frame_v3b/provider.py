"""Data provider of the contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) contest. The frame variant is {arm, scaling, gap}; the fold is `2026-W32_W36` (train block -> validation block) or one of the out-of-fold names
oof1 .. oof5 (the train block without those two weeks -> those two weeks). The test block is never returned. A loaded variant is kept in memory for the next job."""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import pandas as pd

from ew.contest.provider import DataProvider
from ew.frame_v3b import build as BD
from ew.frame_v3b import settings as ST

_CACHE: Dict[Tuple, Tuple[pd.DataFrame, pd.DataFrame]] = {}


def default_variant() -> Dict[str, Any]:
    return {"arm": "A4", "scaling": "raw", "gap": int(ST.fv()["gap_days"])}


def _variant(variant: Optional[Dict[str, Any]]) -> Tuple[str, str, int]:
    v = {**default_variant(), **(variant or {})}
    return str(v["arm"]), str(v["scaling"]), int(v["gap"])


class FrameV3bProvider(DataProvider):
    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        arm, sc, gap = _variant(variant)
        key = (arm, sc, gap)
        if key not in _CACHE:
            _CACHE.clear()
            _CACHE[key] = (BD.load_block(gap, "train", arm, sc), BD.load_block(gap, "validation", arm, sc))
        train, valid = _CACHE[key]
        if fold.startswith("oof"):
            weeks = ST.fv()["oof_folds"][fold]
            m = train["wk"].isin(weeks)
            return train[~m].reset_index(drop=True), train[m].reset_index(drop=True)
        return train, valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        arm, sc, gap = _variant(variant)
        return BD.load_record(gap)["frame_hash"][f"{arm}|{sc}"]

    def data_hash(self) -> str:
        return BD.load_record(int(ST.fv()["gap_days"]))["base_hash"]
