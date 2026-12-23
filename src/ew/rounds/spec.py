"""What a round is: its data (training weeks, folds, scale), its settings (all, survivors, finalists) and whether it is a screening round (R0 to R2) or a selecting one
(R3, R4). Every value is in configs/rounds.yaml and configs/project.yaml."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ew.core import config
from ew.core.hashing import canonical_json

ROUND_IDS = ("R0", "R1", "R2", "R3", "R4")


def cfg() -> Dict[str, Any]:
    return config.load_section("rounds")


def forward_folds() -> List[str]:
    return list(config.load_project_config()["weeks"]["forward_folds"])


def screening_rounds() -> Tuple[str, ...]:
    return tuple(cfg()["screening_rounds"])


def weeks_before(fold: str) -> int:
    """Number of weeks before a fold: W05 up to the week before it (W37 -> 32, W39 -> 34)."""
    return int(fold[-2:]) - int(cfg()["first_week"][-2:])


@dataclass(frozen=True)
class RoundSpec:
    """round: 'R0'..'R4'. scale: 'dev' | 'full' | None (the contest's own: dev when the contest has one, else full). folds: None = all folds of the scale.
    train_weeks: None = all weeks before the fold; K otherwise. survivors: a survivors/finalists file, or None (all settings)."""
    round: str
    scale: Optional[str] = None
    folds: Optional[Tuple[str, ...]] = None
    train_weeks: Optional[int] = None
    survivors: Optional[str] = None

    @property
    def screening(self) -> bool:
        return self.round in screening_rounds()

    def label(self) -> str:
        """The label every R0-R2 number carries: 'screening: <training weeks>, <folds>, <scale>'."""
        weeks = "all weeks" if not self.train_weeks else f"{self.train_weeks} most recent weeks"
        folds = "4 folds" if not self.folds else (f"fold {self.folds[0][-3:]}" if len(self.folds) == 1 else "folds " + ", ".join(f[-3:] for f in self.folds))
        return f"{'screening' if self.screening else 'selecting'}: {weeks}, {folds}, {self.scale or 'contest scale'}"


def for_round(round_id: str, k: Optional[int] = None, scale: Optional[str] = None, folds: Optional[List[str]] = None, train_weeks: Optional[int] = None,
              survivors: Optional[str] = None) -> RoundSpec:
    """The spec of a round from configs/rounds.yaml; any argument given overrides the table (the low-level `ew run` flags)."""
    if round_id not in ROUND_IDS:
        raise ValueError(f"unknown round '{round_id}'; one of {ROUND_IDS}")
    r = cfg()["rounds"][round_id]
    ff = forward_folds()
    f: Optional[Tuple[str, ...]] = None if r["folds"] == "all" else tuple(r["folds"])
    tw: Optional[int] = None
    if r["train_weeks"] == "K":
        if k is None and train_weeks is None:
            raise ValueError(f"{round_id} trains on the K most recent weeks: give K (make {round_id.lower()} K=..., or --train-weeks)")
        tw = int(k if k is not None else train_weeks)
    elif r["train_weeks"] == "2K":
        if k is None and train_weeks is None:
            raise ValueError(f"{round_id} trains on 2K weeks: give K")
        tw = 2 * int(k) if k is not None else int(train_weeks)          # --train-weeks is the number of weeks itself (make round2 passes 2K)
    elif train_weeks is not None:
        tw = int(train_weeks)
    if tw is not None and tw >= max(weeks_before(x) for x in (f or tuple(ff))):
        tw = None                                                       # K covers every week before the folds: all weeks
    spec = RoundSpec(round_id, scale or r.get("scale"), tuple(folds) if folds else f, tw, survivors)
    return spec


def with_survivors(spec: RoundSpec, path: Optional[str]) -> RoundSpec:
    return replace(spec, survivors=path)


def load_survivors(path: str) -> List[Dict[str, Any]]:
    """The settings listed as advanced in a survivors file written by `ew screen` (or the finalists file of R3)."""
    body = json.loads(Path(path).read_text(encoding="utf-8"))
    return [e for e in body["settings"] if e.get("decision") == "advanced"]


def setting_id(candidate: str, params: Dict[str, Any]) -> str:
    """The identity of one grid setting, the form the engine and the selector use (ew.contest.runner.setting_id)."""
    return canonical_json({"candidate": candidate, "setting": params})
