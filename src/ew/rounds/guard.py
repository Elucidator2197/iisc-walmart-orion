"""Who may be chosen: only rows of the selecting rounds (R3, R4) with every fold the contest requires at that scale.

A screening row (R0 to R2) lives in results/<contest>/rounds/<round>/ and is never read by the selector. This guard is the second line: it also removes, from any table about
to go to the selector, a row that carries a screening round tag, and every setting that does not have an ok row for each fold the scale requires (a one-fold row that scored
higher than a four-fold mean must not win). A fold that no setting could be judged on (a validation week without cases at the smoke scale) is not required of anyone.
"""

from __future__ import annotations

import json
from typing import List, Optional

import pandas as pd

from ew.core.hashing import canonical_json
from ew.rounds import spec as S


def round_of(params_json: str) -> Optional[str]:
    try:
        return json.loads(params_json).get("round")
    except Exception:
        return None


def without_screening_rows(rows: pd.DataFrame) -> pd.DataFrame:
    """The rows that are not tagged with a screening round."""
    if rows is None or rows.empty:
        return rows
    scr = set(S.screening_rounds())
    return rows[~rows["params_json"].map(lambda p: round_of(p) in scr)].reset_index(drop=True)


def selectable_rows(rows: pd.DataFrame, scale: str, required_folds: List[str]) -> pd.DataFrame:
    """Rows of `scale` that may go to the selector: no screening tag, and only the settings that have an ok row for every required fold."""
    if rows is None or rows.empty:
        return rows
    rows = without_screening_rows(rows)
    at = rows[(rows["scale"] == scale) & (rows["status"] == "ok")]
    judged = {f for f in required_folds if (at["fold"] == f).any()}
    sid = at.apply(lambda r: canonical_json({"candidate": r["candidate"], "setting": json.loads(r["params_json"])["setting"]}), axis=1)
    folds_of = at.assign(_sid=sid).groupby("_sid")["fold"].agg(lambda s: set(s))
    complete = {k for k, v in folds_of.items() if judged <= set(v)}
    all_sid = rows.apply(lambda r: canonical_json({"candidate": r["candidate"], "setting": json.loads(r["params_json"])["setting"]}), axis=1)
    keep = ((rows["scale"] != scale) | (rows["status"] != "ok") | all_sid.isin(complete))
    return rows[keep].reset_index(drop=True)
