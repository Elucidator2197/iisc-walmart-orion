"""Data provider of the Issue B contest: the train block (without purged rows) and the validation block for an input set and a scaling (the frame variant).

The test block is never returned (frame.load_block refuses it). The frame hash of a variant is the hash saved with the frame (rows, inputs, population, code, settings).
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import pandas as pd

from ew.contest.provider import DataProvider
from ew.issue_b import frame as FR

META = {"pc_key", "ref_day", "wk", "week", "block", "days", "label", "any_excluded", "weight", "part", "label_end", "purged", "reaches_next_block"}


def input_columns(df: pd.DataFrame):
    """The input columns of a frame table: everything that is not a key, label or flag."""
    return [c for c in df.columns if c not in META and not (len(c) == 2 and c[0] == "t" and c[1].isdigit())]


class IssueBProvider(DataProvider):
    """Supplies (train, validation) for the frame variant {'input_set', 'scaling'}."""

    @staticmethod
    def _variant(variant: Optional[Dict[str, Any]]) -> Tuple[str, str]:
        v = variant or {}
        return str(v.get("input_set", "core")), str(v.get("scaling", "raw"))

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        s, sc = self._variant(variant)
        train = FR.load_block("train", s, sc)
        train = train[~train["purged"]].reset_index(drop=True)
        valid = FR.load_block("validation", s, sc)
        return train, valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        s, sc = self._variant(variant)
        return FR.load_record()["frame_hash"][f"{s}|{sc}"]

    def data_hash(self) -> str:
        return FR.load_record()["base_hash"]
