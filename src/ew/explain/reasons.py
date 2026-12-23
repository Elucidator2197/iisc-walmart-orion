"""Reasons shown with an alert, by variant (PLAN 7.3).

  B and A+B  Shapley value per input (ew.explain.shapley): the readings, and for A+B the detector scores, that pushed the risk up.
  A          A has no prediction model to explain, so the reasons are (1) the detectors that fired (their score at or above their alert threshold, the
             threshold being the training top-5% score of that detector) and (2) the readings beyond the 80th percentile of healthy PCs (below the 20th for
             performance score and free disk): the symptom rule of the knowledge graph (ew.explain.kg.symptoms). New code.
Both return plain dicts (JSON-serialisable) with the reading names, values and cut-offs. Settings: the `reasons` and `shapley` blocks of configs/explain.yaml.

STEP 3B item 3: a name that holds an event ID or a meaning group (an event-count input of the add-on group, a group column of a count-based log detector) is also given in words, from
the one event-ID lookup (ew.detectors.log.event_lookup.readable): `label` on every Shapley reason and `log_events` on a variant-A reason when the PC's 7-day event-ID counts are given.
No message text of any PC is read.
"""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional

import numpy as np
import pandas as pd

from ew.detectors.log import event_lookup as EL
from ew.explain import shapley as SH
from ew.explain.kg import symptoms as SY


def event_reasons(event_counts: Mapping[str, float], top: int, lookup: Optional[pd.DataFrame] = None) -> List[Dict[str, Any]]:
    """The event IDs with the highest 7-day count (event-ID columns `evid_<id>` only), each with its count and its words from the lookup."""
    rows = [(k, float(v)) for k, v in event_counts.items() if str(k).startswith("evid_") and np.isfinite(v) and v > 0]
    rows.sort(key=lambda kv: (-kv[1], kv[0]))
    from ew.detectors.log import event_lookup as EL
    lk = lookup if lookup is not None else (EL.load() if rows else None)
    return [{"column": k, "count": v, "name": EL.readable(k, lk)} for k, v in rows[:top]]


def a_reasons(row: pd.Series, detector_scores: Mapping[str, float], thresholds: Mapping[str, float], cuts: Mapping[str, float], top: int,
              event_counts: Optional[Mapping[str, float]] = None) -> Dict[str, Any]:
    """Reasons of one alert of variant A: the detectors that fired and the readings beyond the healthy cut-offs (worst first); with the PC's 7-day event-ID counts, the
    most frequent events in words (`log_events`)."""
    fired = sorted(({"detector": d, "score": float(s), "threshold": float(thresholds[d])} for d, s in detector_scores.items()
                    if d in thresholds and np.isfinite(s) and s >= thresholds[d]), key=lambda r: -(r["score"] - r["threshold"]))
    flags = SY.symptom_flags(pd.DataFrame([row]), dict(cuts))
    beyond = []
    for s in flags.columns[flags.iloc[0].to_numpy(dtype=bool)]:
        value = float(row[SY.column_of(s)])
        cut = float(cuts[s])
        beyond.append({"symptom": s, "value": value, "healthy_cutoff": cut, "distance": abs(value - cut)})
    beyond.sort(key=lambda r: -r["distance"])
    out = {"variant": "A", "detectors_fired": fired, "readings_beyond_healthy": beyond[:top], "n_readings_beyond": len(beyond)}
    if event_counts is not None:
        out["log_events"] = event_reasons(event_counts, top)
    return out


def shapley_reasons(model, x: np.ndarray, background: np.ndarray, columns: List[str], cfg: Dict[str, Any], variant: str, detector_columns=()) -> List[Dict[str, Any]]:
    """Reasons of alerts of variant B or A+B: the top players by Shapley value, with the additivity gap and the sampling error."""
    groups = SH.reading_groups(columns, detector_columns)
    res = SH.explain(model, x, background, groups, cfg)
    tops = SH.top_reasons(res["phi"], int(cfg["top"]))
    return [{"variant": variant, "risk": float(res["risk"][i]), "base_risk": res["base"],
             "reasons": [{"player": k, "label": EL.readable(k), "shapley": v, "is_detector_score": k in set(detector_columns)} for k, v in tops[i]],
             "max_sampling_error": float(res["se"].iloc[i].max()), "additivity_gap": res["additivity_gap"]} for i in range(len(x))]
