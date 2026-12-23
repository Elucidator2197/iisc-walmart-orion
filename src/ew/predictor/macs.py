"""Macs: the same code on group = mac (PLAN 4.6). The frame is built with the Mac registry group as the population.

The frame builder (ew.cases.frame) is not changed: for the build only, the two population entries of its r1 settings are
set to the Mac exclusion value and restored afterwards. A Mac frame has its own hash (the Windows frame hash plus the group)
and is cached under data/cases/variants/<hash>/. Macs report 14 of the 15 readings; the missing block is filled by rule C6.
Contest: random forest, extra trees and XGBoost at the settings the Windows predictor contest chose (run_macs), reported
beside the Windows result.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest import selector
from ew.contest.grid import Setting, expand_grid
from ew.core import config, paths
from ew.core.hashing import canonical_json, sha256_str
from ew.predictor import saved, studies


@contextmanager
def population_override(value: str):
    """Build frames for another registry group: both population entries of the r1 settings are replaced for the block."""
    r1 = FR._R1
    old = (r1["population_saturday"], r1["population_v6"])
    r1["population_saturday"] = r1["population_v6"] = value
    try:
        yield
    finally:
        r1["population_saturday"], r1["population_v6"] = old


class GroupProvider(P.FrameProvider):
    """Frame provider of another device group (group = mac)."""

    def __init__(self, group: str, exclusion: str):
        super().__init__()
        self.group, self.exclusion = group, exclusion

    def _hash(self, s: FR.FrameSettings, scale: str) -> str:
        return sha256_str(canonical_json({"base": FR.frame_hash(P.scale_settings(s, scale), scale), "group": self.group}))

    def location(self, s: FR.FrameSettings, scale: str) -> Path:
        return paths.get_variant_dir(self._hash(s, scale)) / "frame_frame.parquet"

    def build(self, s: FR.FrameSettings, scale: str) -> pd.DataFrame:
        p = self.location(s, scale)
        if p.is_file():
            return pd.read_parquet(p)
        if scale == "smoke":
            from ew.data import gate
            gate.require_passed()
            with population_override(self.exclusion), P.registry_of(P.smoke_pcs()):             # built for the Mac smoke PCs only (a full Mac build is not a smoke job)
                f, stats = FR.build_frame(P.scale_settings(s, scale), cache_dir=paths.get_cases_dir())
        else:
            from ew.data import gate
            gate.require_passed()
            with population_override(self.exclusion):
                f, stats = FR.build_frame(P.scale_settings(s, scale), cache_dir=paths.get_cases_dir())
        FR.save_frame(f, stats, p.parent, "frame", P.scale_settings(s, scale), scale)
        return f

    def frame_hash(self, scale: str, variant: Optional[Dict[str, Any]] = None) -> str:
        return self._hash(FR.settings_from_variant(variant), scale)


def mac_provider() -> GroupProvider:
    cfg = config.load_contest_config("macs")
    return GroupProvider(cfg["study"]["group"], cfg["study"]["population_exclusion"])


def windows_chosen_settings(cfg: Dict[str, Any], scale: str = "full") -> Optional[List[Setting]]:
    """The best setting of each Mac family in the Windows predictor contest, or None when it has no ok rows."""
    p = paths.get_rows_path(cfg["study"]["source_contest"])
    if not p.is_file():
        return None
    rows = pd.read_parquet(p)
    metric = cfg["metric"]
    table = selector.setting_table(rows, scale, metric)
    out = []
    for fam in cfg["study"]["families"]:
        best = next((e for e in selector.rank(table) if e["candidate"] == fam), None)
        if best is None:
            return None
        out.append(Setting(fam, fam, dict(best["setting"]), tier=1, reference=(fam == "random_forest"), simplicity_rank=best["simplicity_rank"]))
    return out


def decide_macs(contest: str, rows: pd.DataFrame, scale: str, rules: Dict[str, Any]) -> Any:
    """Reported beside the Windows result: the Mac table, no setting changes."""
    table = selector.setting_table(rows, scale, rules["metric"])
    if not table:
        return None
    return studies.write_outcome(contest, scale, {"settings": [studies._brief(e) | {"candidate": e["candidate"]} for e in selector.rank(table)],
                                                  "changes_setting": False})


def run_macs(runner, scale: str = "dev", stage: int = 1, max_seconds: Optional[float] = None) -> Dict[str, Any]:
    settings = windows_chosen_settings(runner.contest_cfg) or [s for s in expand_grid(runner.contest_cfg) if s.tier == 1]
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    decide_macs(runner.contest, rows, scale, runner.rules)
    return stats
