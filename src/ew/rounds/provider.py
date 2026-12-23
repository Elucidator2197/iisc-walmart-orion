"""The data provider of a round: the contest's own provider with the training rows cut to the K most recent weeks before the fold.

K counts the weeks that are left after the purge (the provider already removed the purged rows), exactly as the learning curve contest does it
(ew.predictor.studies.StudyCandidate: the last K of the sorted training weeks). The validation rows are untouched. The frame hash, the data hash and the files are the inner
provider's, so the hash of a frame does not change. Keys of the variant that start with an underscore belong to the round (round id, K) and never reach the inner provider.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

import pandas as pd

from ew.contest.provider import DataProvider

WEEK_COLUMNS = ("week", "case_week")


def clean_variant(variant: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return {k: v for k, v in (variant or {}).items() if not str(k).startswith("_")}


def cut_to_recent_weeks(train: Any, k: Optional[int]) -> Any:
    """The rows of the K most recent weeks of `train`; unchanged when K is None or the table has no rows. A training table without a week column cannot be cut: an error, never silently all rows."""
    if not k or not isinstance(train, pd.DataFrame) or len(train) == 0:
        return train
    col = next((c for c in WEEK_COLUMNS if c in train.columns), None)
    if col is None:
        raise ValueError(f"train_weeks {k} cannot be applied: the training table has no week column (columns {list(train.columns)[:6]}...)")
    keep = sorted(train[col].dropna().unique())[-int(k):]
    out = train[train[col].isin(keep)].reset_index(drop=True)
    out.attrs.update(train.attrs)
    return out


class RoundProvider(DataProvider):
    def __init__(self, inner: DataProvider, train_weeks: Optional[int] = None, applies: bool = True):
        self.inner, self.train_weeks, self.applies = inner, train_weeks, applies

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[Any, Any]:
        train, valid = self.inner.get(scale=scale, fold=fold, variant=clean_variant(variant))
        return (cut_to_recent_weeks(train, self.train_weeks) if self.applies else train), valid

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        return self.inner.frame_hash(scale=scale, variant=clean_variant(variant))

    def data_hash(self) -> str:
        return self.inner.data_hash()

    def __getattr__(self, name: str) -> Any:             # anything else a driver asks of the provider (frames, locations) is the inner provider's
        if name in ("inner", "train_weeks", "applies"):
            raise AttributeError(name)
        return getattr(self.inner, name)
