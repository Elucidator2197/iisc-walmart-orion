"""Label neutrality of an add-on group's data (STEP 3C check 10e; the same check as the log availability of AG6 decision 2 and the d3_events check of 10d).

For every row of frame R1, two flags: `has_days` (the group has at least one day with a row in the row's window; the flag the add-on contest uses to choose the rows a group is
judged on) and `has_values` (at least one input of the group is a number, for example a laptop with a battery reading). The share of rows with each flag is counted by week and label
and written to results/eda/addons_<group>_availability_by_label.csv. If the share differs between label 1 and label 0 by more than `max_gap` (2 points) in any week, the row is
marked and the shares are recomputed after matching on the telemetry coverage of the row (the frame's `coverage`, the number of telemetry days in the window): within a week the
gap is the average over coverage values that have both labels of share(label 1) - share(label 0), weighted by the label-1 rows of that coverage value. If a week still exceeds
the limit after matching, the group is marked "not served" (report only). Settings: the `addons` block of configs/contests/addons.yaml (`availability`).
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew.cases import addons as AD
from ew.core import config, paths


def row_flags(frame: pd.DataFrame, group: str, span: int) -> pd.DataFrame:
    """has_days and has_values for every row of `frame` (needs pc_key and end_day)."""
    X, names = AD.build_group(frame[["pc_key", "end_day"]].reset_index(drop=True), span, group)
    num = [i for i, n in enumerate(names) if not n.endswith("__days")]
    return pd.DataFrame({"has_days": AD.has_data(X, names), "has_values": np.isfinite(X[:, num]).any(axis=1)}, index=frame.index)


def matched_gap(week_rows: pd.DataFrame, flag: str) -> Dict[str, float]:
    """Gap label 1 minus label 0 in one week after matching on the exact coverage value; the share of label-1 rows that have a label-0 partner."""
    g = week_rows.groupby(["coverage", "label"])[flag].agg(["mean", "size"]).unstack("label")
    both = g.dropna(subset=[("mean", 0), ("mean", 1)])
    if both.empty:
        return {"matched_gap": float("nan"), "matched_label1_share": 0.0}
    w = both[("size", 1)] / both[("size", 1)].sum()
    n1 = int((week_rows["label"] == 1).sum())
    return {"matched_gap": float((w * (both[("mean", 1)] - both[("mean", 0)])).sum()),
            "matched_label1_share": float(both[("size", 1)].sum() / n1) if n1 else float("nan")}


def by_label_and_week(frame: pd.DataFrame, flags: pd.DataFrame, max_gap: float) -> pd.DataFrame:
    """One row per week and flag: rows and share with data by label, the gap, the gap after matching on coverage, and whether each exceeds the limit."""
    d = pd.concat([frame[["week", "label", "coverage"]].reset_index(drop=True), flags.reset_index(drop=True)], axis=1)
    out = []
    for flag in ("has_days", "has_values"):
        for week, w in d.groupby("week"):
            s = w.groupby("label")[flag].agg(["mean", "size"])
            if 0 not in s.index or 1 not in s.index:
                continue
            gap = float(s.loc[1, "mean"] - s.loc[0, "mean"])
            m = matched_gap(w, flag) if abs(gap) > max_gap else {"matched_gap": gap, "matched_label1_share": 1.0}
            out.append({"week": week, "flag": flag, "rows_label0": int(s.loc[0, "size"]), "rows_label1": int(s.loc[1, "size"]),
                        "share_label0": float(s.loc[0, "mean"]), "share_label1": float(s.loc[1, "mean"]), "gap": gap, "max_gap_allowed": max_gap,
                        "exceeds": bool(abs(gap) > max_gap), "matched_gap": m["matched_gap"], "matched_label1_share": m["matched_label1_share"],
                        "exceeds_after_matching": bool(abs(m["matched_gap"]) > max_gap) if abs(gap) > max_gap else False})
    return pd.DataFrame(out)


def verdict(table: pd.DataFrame, flag: str = "has_days") -> Dict[str, Any]:
    t = table[table["flag"] == flag]
    return {"flag": flag, "weeks_over_limit": sorted(t.loc[t["exceeds"], "week"]), "weeks_over_after_matching": sorted(t.loc[t["exceeds_after_matching"], "week"]),
            "served": not bool(t["exceeds_after_matching"].any())}


def out_path(group: str):
    return paths.get_results_dir() / "eda" / f"addons_{group}_availability_by_label.csv"


def run(group: str, frame: Optional[pd.DataFrame] = None, log=print) -> pd.DataFrame:
    """Compute and save the table of one group for the full frame (or the frame given)."""
    cfg = config.load_contest_config("addons")["addons"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "week", "label", "end_day", "coverage"])
    flags = row_flags(frame, group, int(cfg["span"]))
    out = by_label_and_week(frame, flags, float(cfg["availability"]["max_gap"]))
    p = out_path(group)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    out.to_csv(tmp, index=False)
    tmp.replace(p)
    v = verdict(out)
    log(f"{group}: {len(out)} rows; weeks over the limit {v['weeks_over_limit']}; after matching {v['weeks_over_after_matching']}; served {v['served']}")
    return out
