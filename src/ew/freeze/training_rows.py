"""The rows the frozen models are fitted on: all R1 rows of W05 to W39 at the scale of the freeze (PLAN 7.7).

The frame is read the way a fold is (ew.cases.provider.FrameProvider: data gate checked, profile codes left in their side file, the frame path kept for it). Rows whose
label window reaches the Monday of the first unread week (W40) would be purged, as the Saturday rows are purged from a fold's training; the frame has none (its last
label window ends on the Sunday of W39), and the count is stored in the freeze record so this stays visible. The locked weeks are never read here.
"""

from __future__ import annotations

from typing import Any, Dict, Tuple

import pandas as pd

from ew.cases import features as F
from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import provider as P
from ew.data import gate


def load(scale: str, fcfg: Dict[str, Any]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """(training rows, counts): all R1 rows from train_first_week to train_last_week, without the rows whose label window reaches the first unread week."""
    gate.require_passed()
    prov = P.FrameProvider()
    frame = prov._frame(scale, None)
    first, last = fcfg["train_first_week"], fcfg["train_last_week"]
    in_weeks = (frame["week"] >= first) & (frame["week"] <= last)
    reach = pd.to_datetime(frame["label_end"]) >= FO.monday_of(fcfg["first_unread_week"])
    keep = in_weeks & ~reach
    drop = [c for c in F.PROFILE_COLS if c in frame.columns]
    train = frame[keep].drop(columns=drop).reset_index(drop=True)
    train.attrs["frame_path"] = str(P.frame_location(FR.FrameSettings(), scale))
    train.attrs["scale"] = scale
    counts = {"scale": scale, "first_week": first, "last_week": last, "rows": int(len(train)), "cases": int(train["label"].sum()), "pcs": int(train["pc_key"].nunique()),
              "weeks": int(train["week"].nunique()), "rows_outside_weeks": int((~in_weeks).sum()), "purged_rows": int((in_weeks & reach).sum()),
              "first_unread_week": fcfg["first_unread_week"]}
    return train, counts
