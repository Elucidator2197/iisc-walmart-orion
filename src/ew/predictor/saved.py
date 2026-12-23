"""Saved predictions as a data provider: the calibration and list contests train nothing, they read what a model contest saved.

For a fold week V the provider returns (train, valid): valid = the saved validation predictions of V of the winning setting
of the source contest (pc_key, ref_day, label, score) joined with the frame's row attributes (week, weight, known_problem,
ticket_opened); train = the saved predictions of the validation weeks before V (the only earlier scores that exist without
training; PLAN 7.1 fits on earlier weeks only). The frame hash of this provider identifies the source rows used.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import pandas as pd

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest.provider import DataProvider
from ew.core import paths
from ew.core.hashing import canonical_json, sha256_str

ATTR_COLS = ["pc_key", "ref_day", "week", "weight", "known_problem", "ticket_opened"]


def winner_rows(source_contest: str, scale: str = "full") -> pd.DataFrame:
    """Rows of the source contest that belong to its winning setting (ok, given scale), one per fold and seed."""
    wpath = paths.get_winner_path(source_contest, scale)
    if not wpath.is_file():
        raise FileNotFoundError(f"{wpath} is missing: run the {source_contest} contest first")
    win = json.loads(wpath.read_text())
    rows = pd.read_parquet(paths.get_rows_path(source_contest))
    rows = rows[(rows["status"] == "ok") & (rows["scale"] == scale) & (rows["candidate"] == win["setting"]["candidate"])]
    want = canonical_json(win["setting"]["params"])
    keep = rows["params_json"].map(lambda p: canonical_json(json.loads(p)["setting"]) == want)
    return rows[keep]


class SavedPredictions(DataProvider):
    """Provider over the saved predictions of a source contest's winner."""

    def __init__(self, source_contest: str, source_scale: str = "full", frame_variant: Optional[Dict[str, Any]] = None,
                 seed: int = 0):
        self.source_contest, self.source_scale, self.variant, self.seed = source_contest, source_scale, frame_variant, seed
        self._attrs: Optional[pd.DataFrame] = None

    def _source(self, scale: Optional[str] = None) -> pd.DataFrame:
        r = winner_rows(self.source_contest, scale or self.source_scale)
        r = r[r["seed"] == self.seed]
        return r.sort_values("fold")

    def _frame_attrs(self) -> pd.DataFrame:
        if self._attrs is None:
            s = FR.settings_from_variant(self.variant)
            f = pd.read_parquet(P.frame_location(s, self.source_scale), columns=ATTR_COLS + ["label"])
            f["ref_day"] = pd.to_datetime(f["ref_day"])
            self._attrs = f.rename(columns={"label": "frame_label"})
        return self._attrs

    def _predictions(self, row) -> pd.DataFrame:
        p = pd.read_parquet(paths.get_prediction_path(self.source_contest, row.key))
        p["ref_day"] = pd.to_datetime(p["ref_day"])
        out = p.merge(self._frame_attrs(), on=["pc_key", "ref_day"], how="left", validate="one_to_one")
        if out["week"].isna().any():
            raise ValueError("saved predictions contain rows the frame does not have")
        out["fold"] = row.fold
        return out

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        src = self._source()
        earlier = [self._predictions(r) for r in src.itertuples() if r.fold < fold]
        this = [self._predictions(r) for r in src.itertuples() if r.fold == fold]
        if not this:
            raise ValueError(f"no saved predictions for fold {fold} in {self.source_contest}")
        train = pd.concat(earlier, ignore_index=True) if earlier else this[0].iloc[0:0]
        return train, this[0]

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        src = self._source(scale)          # the source rows of the asked scale (a readonly runner is built without a scale; AG8 resume)
        return sha256_str(canonical_json({"source": self.source_contest, "keys": sorted(src["key"]),
                                          "frame_hashes": sorted(set(src["frame_hash"]))}))

    def data_hash(self) -> str:
        return sha256_str(self.frame_hash(self.source_scale))
