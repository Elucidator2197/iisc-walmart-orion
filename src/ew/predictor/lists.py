"""List designs (PLAN 7.2): 18 designs = daily or weekly x 50, 100 or 500 PCs x 7, 14 or 30 days, scored on saved predictions.

A list picks the highest scores among the rows of its period (a week for the weekly cadence, each reference day for the
daily cadence), after PCs with a ticket in the last 14 days (known problems) are left out. A case is a row labelled 1 whose
ticket opens within `horizon` days of the reference day (lead = ticket day - reference day < horizon). Rows only carry the
14-day label, so a horizon above 14 gives the same cases as 14 days (reported: horizon_beyond_label_horizon). On the
validation weeks (v6 design) every case is referenced on its ticket day, so horizons 7 and 14 also give the same cases
(reported: share_of_cases_with_lead_over_horizon). The design in use is the weekly list of 50, 14 days, High = top 10,
Elevated = next 40. Measures: precision, recall, lift, false alarms per 1,000 PC-days, median warning days.
No training: this module only reads scores. Settings: the lists block of configs/contests/lists.yaml.
"""

from __future__ import annotations

from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.evaluation import metrics as M

LABEL_HORIZON_DAYS = 14   # the horizon of the frame's label (configs/frame.yaml r1.horizon_days)


def lead_days(valid: pd.DataFrame) -> np.ndarray:
    """Days from the reference day to the ticket (NaN for rows without a ticket)."""
    r = pd.to_datetime(valid["ref_day"]).dt.normalize()
    t = pd.to_datetime(valid["ticket_opened"]).dt.normalize()
    return (t - r).dt.days.to_numpy(dtype=float)


def evaluate_design(valid: pd.DataFrame, score, cadence: str, size: int, horizon: int, label_horizon: int = LABEL_HORIZON_DAYS) -> Dict[str, Any]:
    """Metrics of one list design on one validation week of saved predictions."""
    s = np.asarray(score, dtype=float)
    y_frame = valid["label"].to_numpy(int)
    lead = lead_days(valid)
    case_h = (y_frame == 1) & (np.isnan(lead) | (lead < horizon))
    known = valid["known_problem"].to_numpy(bool) if "known_problem" in valid else np.zeros(len(valid), bool)
    w = valid["weight"].to_numpy(float) if "weight" in valid else np.ones(len(valid))
    n = len(valid)
    if cadence == "weekly":
        groups = [np.arange(n)]
    elif cadence == "daily":
        day = pd.to_datetime(valid["ref_day"]).dt.normalize().to_numpy()
        groups = [np.flatnonzero(day == d) for d in np.unique(day)]
    else:
        raise ValueError(f"unknown cadence '{cadence}'")
    chosen = np.zeros(n, bool)
    for g in groups:
        order = M.weekly_list(s[g], known[g], size)
        chosen[g[order]] = True
    tp = int((chosen & case_h).sum())
    alerts = int(chosen.sum())
    cases = int(case_h.sum())
    prevalence = float(w[case_h].sum() / w.sum()) if w.sum() > 0 else float("nan")
    precision = tp / alerts if alerts else 0.0
    caught_lead = lead[chosen & case_h]
    caught_lead = caught_lead[~np.isnan(caught_lead)]
    days = float(len(groups)) if cadence == "daily" else 7.0
    return {
        "precision": float(precision), "recall": float(tp / cases) if cases else float("nan"),
        "lift": float(precision / prevalence) if prevalence and prevalence > 0 else float("nan"),
        "alerts": alerts, "true_positives": tp, "cases": cases,
        "false_alarms_per_1000_pc_days": M.false_alarms_per_1000_pc_days(case_h.astype(int), chosen, w, days=days),
        "median_warning_days": float(np.median(caught_lead)) if len(caught_lead) else float("nan"),
        "known_problem_rows_removed": int(known.sum()), "lists": len(groups), "cadence": cadence, "size": size, "horizon": horizon,
        "horizon_beyond_label_horizon": bool(horizon > label_horizon),
        "share_of_cases_with_lead_over_horizon": float(((y_frame == 1) & (lead >= horizon)).sum() / max(1, (y_frame == 1).sum())),
        "roc_auc": M.roc_auc(case_h.astype(int), s),
    }
