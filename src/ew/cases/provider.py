"""Frame provider: the data interface the contest engine reads (get, frame_hash, data_hash) over frame R1 and its variants.

Scales (PLAN 12, Run scales):
  full   the frame as built (R1: 485,056 rows, 9,636 cases);
  dev    every case, but only `dev.healthy_per_case` (20) healthy PCs per case in weeks before the first validation
         week, taken by the same salted hash (so dev is a subset of full) with weights recomputed as 1 / new rate;
         the rows of the validation weeks are NOT thinned;
  smoke  a fixed `pc_share` (1%) of PCs chosen by the salted hash, same weeks, weights as in full.
Variant frames are built on demand and cached under data/cases/variants/<frame hash>/ ; the default variant is
frame R1 in data/cases/frame_R1.parquet. One frame hash per scale is saved in data/cases/frame_hashes.json.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.contest.provider import DataProvider
from ew.core import config, paths

_FRAME = config.load_section("frame")


def scale_settings(s: FR.FrameSettings, scale: str) -> FR.FrameSettings:
    """Frame settings of one scale: dev thins the early weeks; smoke and full use the settings as given."""
    if scale == "dev":
        return s.with_(thin_per_case=int(_FRAME["scales"]["dev"]["healthy_per_case"]),
                       thin_before_week=FO.validation_weeks()[0])
    if scale in ("smoke", "full"):
        return s
    raise ValueError(f"unknown scale '{scale}'")


def frame_location(s: FR.FrameSettings, scale: str) -> Path:
    """Where a frame is cached: R1 in data/cases/, every other variant under variants/<frame hash>/."""
    ss = scale_settings(s, scale)
    if s == FR.FrameSettings():
        suffix = "" if scale == "full" else f"_{scale}"
        return paths.get_cases_dir() / f"frame_R1{suffix}.parquet"
    return paths.get_variant_dir(FR.frame_hash(ss, scale)) / "frame_frame.parquet"


def smoke_view(full: pd.DataFrame) -> pd.DataFrame:
    """A fixed share of PCs chosen by the salted hash, all weeks of those PCs."""
    share = float(_FRAME["scales"]["smoke"]["pc_share"])
    salt = _FRAME["r1"]["salt_smoke"]
    pcs = full["pc_key"].drop_duplicates()
    keep = {p for p in pcs if FR.salted_u(p, salt) < share}
    return full[full["pc_key"].isin(keep)].reset_index(drop=True)


def smoke_pcs() -> set:
    """The PCs of the 1% smoke slice, chosen by the salted hash over the whole registry (the same rule as smoke_view)."""
    share = float(_FRAME["scales"]["smoke"]["pc_share"])
    salt = _FRAME["r1"]["salt_smoke"]
    return {p for p in FR.registry()["pc_key"] if FR.salted_u(p, salt) < share}


@contextmanager
def registry_of(pcs: set):
    """For the length of the block the frame builder sees only the registry rows of these PCs (ew.cases.frame is not edited: its hash must not change)."""
    orig = FR.registry
    FR.registry = lambda: orig()[lambda r: r["pc_key"].isin(pcs)].reset_index(drop=True)
    try:
        yield
    finally:
        FR.registry = orig


def ensure_frame(s: FR.FrameSettings, scale: str, log=print) -> pd.DataFrame:
    """Return the frame of (settings, scale), building and caching it if it does not exist yet. The smoke frame of the R1 settings is a view of the full frame;
    the smoke frame of any other variant is built directly for the smoke PCs (a full build per variant would not fit the 30-minute smoke chain)."""
    p = frame_location(s, scale)
    if p.is_file():
        return pd.read_parquet(p)
    ss = scale_settings(s, scale)
    if scale == "smoke" and s == FR.FrameSettings():
        f = smoke_view(ensure_frame(s, "full", log))
        stats = {"saturday": {}, "v6": {}, "rows": len(f), "cases": int(f["label"].sum())}
    elif scale == "smoke":
        with registry_of(smoke_pcs()):
            f, stats = FR.build_frame(ss, cache_dir=paths.get_cases_dir(), log=log)
    else:
        f, stats = FR.build_frame(ss, cache_dir=paths.get_cases_dir(), log=log)
    name = p.stem.replace("frame_", "")
    FR.save_frame(f, stats, p.parent, name, ss, scale)
    return f


def write_frame_hashes(s: Optional[FR.FrameSettings] = None) -> Dict[str, Any]:
    """Save data/cases/frame_hashes.json: one frame hash per scale, plus the content hash of each built frame."""
    s = s or FR.FrameSettings()
    out: Dict[str, Any] = {"settings": s.as_dict(), "data": FR.data_identity(), "frame_hash": {}, "content_hash": {}, "rows": {}}
    for scale in ("smoke", "dev", "full"):
        out["frame_hash"][scale] = FR.frame_hash(scale_settings(s, scale), scale)
        p = frame_location(s, scale)
        if p.is_file():
            f = pd.read_parquet(p, columns=["pc_key", "ref_day", "label", "weight"])
            out["content_hash"][scale] = FR.content_hash(f)
            out["rows"][scale] = {"rows": int(len(f)), "cases": int(f["label"].sum())}
    path = paths.get_frame_hashes_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


class FrameProvider(DataProvider):
    """DataProvider over frame R1 and its variants."""

    def __init__(self):
        self._cache: Dict[Tuple[str, str], pd.DataFrame] = {}

    # hooks, so a provider of another device group (ew.predictor.macs) can reuse get()
    def location(self, s: FR.FrameSettings, scale: str) -> Path:
        return frame_location(s, scale)

    def build(self, s: FR.FrameSettings, scale: str) -> pd.DataFrame:
        return ensure_frame(s, scale)

    def _frame(self, scale: str, variant: Optional[Dict[str, Any]]) -> pd.DataFrame:
        s = FR.settings_from_variant(variant)
        k = (scale, json.dumps(s.as_dict(), sort_keys=True))
        if k not in self._cache:
            self._cache = {k: self.build(s, scale)}          # keep one frame in memory
        return self._cache[k]

    def get(self, scale: str, fold: str, variant: Optional[Dict[str, Any]] = None):
        """(train, validation) for a fold week; the inputs are the 135 columns F.FEATURE_COLS."""
        from ew.data import gate
        gate.require_passed()
        FO.assert_readable([fold])
        f = self._frame(scale, variant)
        tr, va = FO.fold_masks(f, fold)
        drop = [c for c in F.PROFILE_COLS if c in f.columns]       # profile codes live in a side file (AG4 decision 3)
        path = str(self.location(FR.settings_from_variant(variant), scale))
        out = []
        for part in (f[tr].drop(columns=drop).reset_index(drop=True), f[va].drop(columns=drop).reset_index(drop=True)):
            part.attrs["frame_path"] = path
            out.append(part)
        return out[0], out[1]

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        return FR.frame_hash(scale_settings(FR.settings_from_variant(variant), scale), scale)

    def data_hash(self) -> str:
        return FR.data_identity()
