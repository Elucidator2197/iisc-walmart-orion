"""Data of the label-classifier contest (PLAN 8.1): the text of tickets, labelled by how they were fixed, split by unseen ticket templates.

A ticket has the label 1 when its resolution class is a hardware fix (labels.yaml HW_RES) and 0 when it is a software fix (SW_RES); tickets
with any other resolution carry no label. The text is the title plus the description (close notes are label-only fields). A tuning sample of
`text.sample` labelled tickets of W35 to W39 is drawn once (seed `text.seed`). For the fold of week F: training = the sample's tickets of the
weeks before F; validation = the sample's tickets of week F whose template (title with the digits removed) does not occur in the training
tickets, so a template is never in both. Smoke scale: `text.smoke_share` of all labelled tickets of the weeks instead of the sample.
Settings: the `text` block of configs/contests/label_classifier.yaml and the rule lists of configs/labels.yaml.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional, Tuple

import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.classifiers import tickets as T
from ew.contest.provider import DataProvider
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str

_RULES = config.load_section("labels")["labels"]
HW_RES, SW_RES = list(_RULES["HW_RES"]), list(_RULES["SW_RES"])


def week_of(ts: pd.Series) -> pd.Series:
    iso = pd.to_datetime(ts).dt.isocalendar()
    return iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)


def label_of(resolution: pd.Series) -> np.ndarray:
    """1 for a hardware fix, 0 for a software fix, -1 for no label."""
    r = resolution.astype(str)
    return np.where(r.isin(HW_RES), 1, np.where(r.isin(SW_RES), 0, -1))


class LabelProvider(DataProvider):
    def __init__(self, cfg: Optional[Dict[str, Any]] = None, table: Optional[pd.DataFrame] = None):
        self.cfg = cfg or config.load_contest_config("label_classifier")
        self.tcfg = self.cfg["text"]
        self._table = table
        self._cache: Dict[str, pd.DataFrame] = {}

    def _labelled(self) -> pd.DataFrame:
        if self._table is None:
            t = T.load_ticket_table(int(self.tcfg["first_week"]), int(self.tcfg["last_week"]), ["short_description", "description", "resolution"])
            t["label"] = label_of(t["resolution"])
            t = t[t["label"] >= 0].reset_index(drop=True)
            t["week"] = week_of(t["opened_at"])
            t["template"] = T.template_of(t)
            self._table = t
        return self._table

    def sample(self, scale: str) -> pd.DataFrame:
        if scale not in self._cache:
            t = self._labelled()
            n = int(self.tcfg["sample"])
            if scale == "smoke":
                n = max(2, int(round(len(t) * float(self.tcfg["smoke_share"]))))
            rng = np.random.RandomState(int(self.tcfg["seed"]))
            idx = np.sort(rng.choice(len(t), min(n, len(t)), replace=False))
            self._cache[scale] = t.iloc[idx].reset_index(drop=True)
        return self._cache[scale]

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
        FO.assert_readable([fold])
        s = self.sample(scale)
        train = s[s["week"] < fold].reset_index(drop=True)
        valid = s[s["week"] == fold]
        valid = valid[~valid["template"].isin(set(train["template"]))].reset_index(drop=True)
        train.attrs["n_templates"], valid.attrs["n_templates"] = int(train["template"].nunique()), int(valid["template"].nunique())
        return train, valid

    def data_hash(self) -> str:
        """Hash of the two store build records (what the stores were built from); STEP 3C: the base class returned a fixed word."""
        from ew.cases import frame as FR
        return FR.data_identity()

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        build = paths.get_ticket_store() / "_build.json"
        return sha256_str(canonical_json({"scale": scale, "text": self.tcfg, "hw": HW_RES, "sw": SW_RES,
                                          "ticket_store": sha256_file(build) if build.is_file() else "missing"}))
