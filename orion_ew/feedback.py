"""Feedback loop: engineer verdicts from the dashboard flow back into training and the KG.

  Confirmed   -> the flagged window becomes a labeled device-health positive.
  False alarm -> the flagged window becomes a labeled negative.
  Other verdicts are logged for review but not used for learning.
On the next pipeline run these rows join the training set, so both the predictor and the
mined Knowledge Graph patterns adapt.
"""

import json
from datetime import datetime

import pandas as pd

from . import config as C

VERDICTS = ["Confirmed issue", "False alarm", "Already fixed", "Needs follow-up"]
LEARNABLE = {"Confirmed issue": 1, "False alarm": 0}


def record(host, verdict, note, alert, user="engineer", root_cause=None):
    C.ARTIFACTS.mkdir(exist_ok=True)
    entry = {"ts": datetime.now().isoformat(timespec="seconds"), "host": host, "verdict": verdict,
             "note": (note or "")[:500], "user": user, "root_cause": root_cause or "",
             "risk": float(alert.get("risk", 0)), "tier": alert.get("tier"),
             "likely_issue": alert.get("likely_issue"), "pattern": alert.get("pattern"),
             "window_end": str(alert.get("window_end"))[:10]}
    with open(C.FEEDBACK, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return entry


def load():
    if not C.FEEDBACK.exists():
        return pd.DataFrame(columns=["ts", "host", "verdict", "note", "user", "root_cause", "risk", "tier",
                                     "likely_issue", "pattern", "window_end"])
    rows = [json.loads(line) for line in open(C.FEEDBACK, encoding="utf-8") if line.strip()]
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["ts"])
    return df


def training_rows():
    """Latest learnable verdict per device -> rows in the training-set schema."""
    fb = load()
    fb = fb[fb["verdict"].isin(LEARNABLE)]
    if fb.empty:
        return None
    fb = fb.sort_values("ts").groupby("host").tail(1)
    label = fb["verdict"].map(LEARNABLE)
    return pd.DataFrame({
        "host": fb["host"].values,
        # Same window geometry as training: features end GAP days before ref_date.
        "ref_date": pd.to_datetime(fb["window_end"]).values + pd.Timedelta(days=C.GAP),
        "label_any": label.values, "label_hw": label.values,
        "issue_type": fb["likely_issue"].where(label == 1, "None").fillna("Other").values,
        "resolution": "Unresolved / other", "incident_number": "", "source": "feedback",
    })
