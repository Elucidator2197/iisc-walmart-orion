"""The restricted population of the sequence detectors (AG6 decision 3): rows of PCs with raw text from option_a, backfill_extra and oct_extend.

RestrictedProvider is the frame provider with every table cut to the rows of those PCs (training and validation); the healthy rows are
the frame rows of the same PCs. Nothing else changes. The frame hash gets the tag "restricted" and the PC count, so result rows of this
population can never be confused with the full-frame rows. Results of this population are labelled "restricted population, not served".
The PC list is data/features/log_events/text_days.parquet (ew.detectors.log.text_days). With `population.matched: true` (AG7) the rows are cut further to the
rows kept by the matching on the exact number of text days (ew.detectors.log.text_matched), and results are labelled "restricted, matched, not served".
Settings: `population` of seq_detectors.yaml.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Set

import pandas as pd

from ew.cases import provider as P
from ew.core import paths
from ew.core.hashing import canonical_json, sha256_str


def restricted_pcs(path=None) -> Set[str]:
    p = path or paths.get_log_text_days_path()
    if not p.is_file():
        raise FileNotFoundError(f"{p} is missing: run ew.detectors.log.text_days.run() first (AG6 decision 3)")
    return set(pd.read_parquet(p, columns=["pc_key"])["pc_key"])


class RestrictedProvider(P.FrameProvider):
    """FrameProvider cut to the restricted population."""

    def __init__(self, pcs: Optional[Set[str]] = None, matched: bool = False, matched_rows: Optional[pd.DataFrame] = None):
        super().__init__()
        self._pcs, self.matched, self._rows = pcs, matched, matched_rows

    def keep_keys(self) -> Optional[Set[tuple]]:
        if not self.matched:
            return None
        if self._rows is None:
            p = paths.get_log_text_matched_rows_path()
            if not p.is_file():
                raise FileNotFoundError(f"{p} is missing: run ew.detectors.log.text_matched.run() first")
            self._rows = pd.read_parquet(p)
        return set(zip(self._rows["pc_key"], self._rows["ref_day"].astype(str)))

    def pcs(self) -> Set[str]:
        if self._pcs is None:
            self._pcs = restricted_pcs()
        return self._pcs

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        tr, va = super().get(scale, fold, variant)
        keep = self.pcs()
        keys = self.keep_keys()
        out = []
        for part in (tr, va):
            cut = part[part["pc_key"].isin(keep)]
            if keys is not None:
                days = pd.to_datetime(cut["ref_day"]).dt.strftime("%Y-%m-%d")
                cut = cut[[(k, d) in keys for k, d in zip(cut["pc_key"], days)]]
            cut = cut.reset_index(drop=True)
            cut.attrs.update(part.attrs)
            cut.attrs["population"] = "restricted, matched" if self.matched else "restricted"
            out.append(cut)
        return out[0], out[1]

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        return sha256_str(canonical_json({"frame": super().frame_hash(scale, variant), "population": "restricted, matched" if self.matched else "restricted",
                                          "pcs": len(self.pcs()), "matched_rows": None if not self.matched else len(self.keep_keys())}))
