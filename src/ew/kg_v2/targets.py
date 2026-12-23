"""The three targets of kg_v2 as label columns over the tickets table of kg_v1 (one row per P ticket opened before 7 Sep 2026):
class    the store's 11 resolution classes of kg_v1 (None where unknown);
fixtype  the fix type of the close notes (ew.kg_v2.fixtypes), None where a ticket has no close notes;
team     the assignment group of the ticket (100% filled)."""

from __future__ import annotations

from typing import Dict, List

import numpy as np
import pandas as pd

from ew.kg import groups as GR
from ew.kg_v2 import settings as S


class Target:
    def __init__(self, name: str, labels: np.ndarray, classes: List[str]):
        self.name, self.labels, self.classes = name, labels, classes

    def known(self) -> np.ndarray:
        return np.array([x is not None for x in self.labels])


def fixtype_names() -> pd.DataFrame:
    return pd.read_csv(S.report_dir() / "fixtypes_labels.csv")


def build(D: GR.Data) -> Dict[str, Target]:
    """A ticket has a label only when it was resolved before 7 Sep 2026 (nothing resolved on or after it is read)."""
    t = D.t
    res = (t["resolved"].notna() & (t["resolved"] < S.END_VAL)).to_numpy()
    out: Dict[str, Target] = {"class": Target("class", np.where(res, D.fix, None), list(D.keep))}
    a = pd.read_parquet(S.sub("fixtypes") / "assignments.parquet")
    lab = fixtype_names()
    name_of = {int(i): n for i, n in zip(lab["fixtype"], lab["name"])}
    ft = np.full(len(t), None, dtype=object)
    ft[a["row"].to_numpy()] = [name_of[int(x)] for x in a["fixtype"]]
    out["fixtype"] = Target("fixtype", np.where(res, ft, None), [name_of[i] for i in sorted(name_of)])
    team = np.where(res, t["assignment_group"].to_numpy(dtype=object), None)
    cand = D.target & t["resolved"].notna().to_numpy() & (t["resolved"] < S.END_VAL).to_numpy()
    teams = sorted(set(x for x in team[cand] if x is not None))
    out["team"] = Target("team", team, teams)
    return out
