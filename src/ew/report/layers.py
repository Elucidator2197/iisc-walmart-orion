"""The winner of every layer and the simple-rule references, as groups of counted rows (gate G7).

A layer is a contest whose winner file names one setting (the metric detectors, the log detectors, the sequence detectors, the fusion A, the direct model B, A+B when adopted):
its group holds the counted rows of that setting at the report's scale, every fold and seed. A reference is a simple rule or a reference setting named in configs/report.yaml
(`references`): its group holds the rows of its best setting by the mean ROC-AUC. A group with no rows says why in `missing`; the builders print that text instead of a number.
The winner file only names the setting; every number comes from the rows. Settings: the `layers` and `references` lists of configs/report.yaml.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.contest import results
from ew.core.hashing import canonical_json
from ew.report import aggregate as AG
from ew.report.sources import Sources


@dataclass
class Group:
    """A named set of counted rows: one setting of a layer winner or of a reference."""
    id: str
    label: str
    kind: str                   # layer | reference
    contest: str
    rows: pd.DataFrame
    note: str = ""              # what the label does not say (for example: restricted, matched, not served)
    missing: str = ""           # why there are no rows ("" when there are some)
    setting: str = ""           # the setting as text
    candidate: str = ""

    @property
    def has_rows(self) -> bool:
        return self.rows is not None and len(self.rows) > 0


def layer_group(src: Sources, spec: Dict[str, Any]) -> Group:
    """The group of one layer: the counted rows of the setting its winner file names."""
    contest = spec["contest"]
    g = Group(spec["id"], spec["label"], "layer", contest, pd.DataFrame(), note=spec.get("note", ""))
    body = src.winner(contest)
    if body is None:
        g.missing = f"no {src.winner_file(contest).split('/')[-1]}: the contest has no winner at this scale"
        return g
    chosen = results.chosen_setting(contest, body)
    if chosen is None:
        g.missing = str(body.get("note") or body.get("reason") or "the winner file names no single setting")
        if body.get("adopted") is False:
            g.missing = str(body.get("note") or "not adopted")
        return g
    counted = src.counted(contest)
    rows = counted[(counted["candidate"] == chosen["candidate"]) & (counted["sid"] == canonical_json(chosen["params"]))] if len(counted) else counted
    if rows is None or len(rows) == 0:
        g.missing = "no counted row of the winner's setting at this scale (a row of other code, settings or frames is not used)"
        return g
    g.rows, g.candidate, g.setting = rows, chosen["candidate"], AG.setting_text(chosen["params"])
    return g


def reference_group(src: Sources, spec: Dict[str, Any], metric: str) -> Group:
    """The group of one reference: the rows of the best setting of the named candidate (or of the setting marked as the reference)."""
    contest = spec["contest"]
    g = Group(spec["id"], spec["label"], "reference", contest, pd.DataFrame(), note=spec.get("note", ""))
    counted = src.counted(contest)
    if len(counted) == 0:
        g.missing = "no counted row at this scale"
        return g
    rows = counted
    if spec.get("candidate"):
        rows = rows[rows["candidate"] == spec["candidate"]]
    if spec.get("reference"):
        rows = rows[rows["ref"]]
    best = AG.setting_stats(rows, metric)
    if not best:
        g.missing = "no counted row of this reference at this scale"
        return g
    top = best[0]
    g.rows, g.candidate, g.setting = top["rows"], top["candidate"], AG.setting_text(top["setting"])
    return g


def layers(src: Sources, cfg: Dict[str, Any]) -> List[Group]:
    return [layer_group(src, s) for s in cfg["layers"]]


def references(src: Sources, cfg: Dict[str, Any], metric: str) -> List[Group]:
    return [reference_group(src, s, metric) for s in cfg["references"]]


def all_groups(src: Sources, cfg: Dict[str, Any], metric: str, with_references: bool = True) -> List[Group]:
    return layers(src, cfg) + (references(src, cfg, metric) if with_references else [])


def by_id(groups: List[Group], gid: str) -> Optional[Group]:
    return next((g for g in groups if g.id == gid), None)
