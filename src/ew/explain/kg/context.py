"""Everything the fix-suggestion methods read for one fold, computed once (PLAN 9.6, 9.7).

From the provider tables it builds: the classes (fix classes with at least `min_class_cases` training tickets; the others merged), the training case
tickets (one per ticket: its last label-1 row, issue type, fix, text) with their factor sets (model, OS, drivers, apps), the validation tickets with
theirs, the healthy cut-offs and symptom sets at each percentile asked for, and the patterns mined per percentile. Factor sets use only the window of the
row (drivers and apps seen inside it; model and OS as of its end); cut-offs come from healthy training rows only. Cached per (fold, percentile).
Settings: the `kg` block of configs/contests/kg.yaml.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew.core import paths
from ew.explain.kg import factors as FX
from ew.explain.kg import patterns as PT
from ew.explain.kg import symptoms as SY


@dataclass
class KGData:
    cfg: Dict[str, Any]
    classes: List[str]
    train_cases: pd.DataFrame            # one row per training case ticket: ticket_key, pc_key, opened_at, issue_type, fix (raw), fix_class ('' if unknown), title, text
    valid: pd.DataFrame                  # one row per validation ticket (same columns plus the true class)
    train_rows: pd.DataFrame             # every training row (symptom cut-offs and patterns)
    factors_train: List[frozenset]
    factors_valid: List[frozenset]
    case_rows: pd.DataFrame              # the last label-1 row of every training case ticket (135 inputs)
    valid_rows: pd.DataFrame
    _cuts: Dict[int, Dict[str, float]] = field(default_factory=dict)
    _sym_train: Dict[int, List[frozenset]] = field(default_factory=dict)
    _sym_valid: Dict[int, List[frozenset]] = field(default_factory=dict)
    _patterns: Dict[int, pd.DataFrame] = field(default_factory=dict)

    # ---------------------------------------------------------------------------- symptoms and patterns by percentile
    def cuts(self, percentile: int) -> Dict[str, float]:
        if percentile not in self._cuts:
            healthy = self.train_rows[self.train_rows["label"] == 0]
            self._cuts[percentile] = SY.cutoffs(healthy, percentile)
        return self._cuts[percentile]

    def sym_train(self, percentile: int) -> List[frozenset]:
        if percentile not in self._sym_train:
            self._sym_train[percentile] = SY.on_sets(SY.symptom_flags(self.case_rows, self.cuts(percentile)))
        return self._sym_train[percentile]

    def sym_valid(self, percentile: int) -> List[frozenset]:
        if percentile not in self._sym_valid:
            self._sym_valid[percentile] = SY.on_sets(SY.symptom_flags(self.valid_rows, self.cuts(percentile)))
        return self._sym_valid[percentile]

    def patterns(self, percentile: int, min_support: int = 0) -> pd.DataFrame:
        """Patterns mined on one row per training PC (cases: their last label-1 row) at the percentile; kept if support >= min_support."""
        if percentile not in self._patterns:
            rows = self.train_rows.sort_values(["pc_key", "label", "ref_day"]).drop_duplicates("pc_key", keep="last").reset_index(drop=True)
            flags = SY.symptom_flags(rows, self.cuts(percentile))
            info = self.train_cases.drop_duplicates("pc_key", keep="last").set_index("pc_key")
            fix = rows["pc_key"].map(info["fix_class"]).where(rows["label"] == 1)
            issue = rows["pc_key"].map(info["issue_type"]).where(rows["label"] == 1)
            self._patterns[percentile] = PT.mine(flags, (rows["label"] == 1).to_numpy(), fix.tolist(), issue.tolist(), int(self.cfg["min_class_cases"]))
        p = self._patterns[percentile]
        return p[p["support"] >= min_support] if min_support else p

    def prior(self) -> np.ndarray:
        """Training frequency of the classes (known fixes only)."""
        known = self.train_cases[self.train_cases["fix_class"] != ""]["fix_class"]
        c = np.array([(known == k).sum() for k in self.classes], dtype=float)
        return c / c.sum() if c.sum() else np.full(len(self.classes), 1.0 / max(1, len(self.classes)))


def prepare(train: pd.DataFrame, valid: pd.DataFrame, cfg: Dict[str, Any], names_dir: Optional[Path] = None, history: Optional[pd.DataFrame] = None,
            registry: Optional[pd.DataFrame] = None) -> KGData:
    names_dir = names_dir or (paths.get_root() / cfg["names_dir"])
    span = int(cfg["window_span"])
    unknown = set(cfg["unknown_fix"])
    cases = train[train["label"] == 1].sort_values(["ticket_key", "ref_day"]).drop_duplicates("ticket_key", keep="last").reset_index(drop=True)
    cases["fix_raw"] = cases["fix"]
    known = cases["fix"].notna() & ~cases["fix"].isin(unknown)
    counts = cases.loc[known, "fix"].value_counts()
    keep = set(counts[counts >= int(cfg["min_class_cases"])].index)
    cases["fix_class"] = np.where(known, np.where(cases["fix"].isin(keep), cases["fix"], cfg["merged_class"]), "")
    v = valid.copy()
    v["fix_class"] = np.where(v["fix"].isin(keep), v["fix"], cfg["merged_class"])
    merged_used = (cases["fix_class"] == cfg["merged_class"]).any() or (v["fix_class"] == cfg["merged_class"]).any()
    classes = sorted(keep | ({cfg["merged_class"]} if merged_used else set()))
    fac_tr = FX.factor_sets(cases, span, names_dir, history, registry)
    fac_va = FX.factor_sets(v, span, names_dir, history, registry)
    keep_cols = ["ticket_key", "pc_key", "opened_at", "issue_type", "fix", "fix_class", "title", "text"]
    return KGData(cfg=cfg, classes=classes, train_cases=cases[keep_cols + [c for c in ("number",) if c in cases]], valid=v[keep_cols], train_rows=train,
                  factors_train=fac_tr, factors_valid=fac_va, case_rows=cases, valid_rows=v)
