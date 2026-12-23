"""Matching on the exact number of text days (AG7, AG6 decision 1): one more fix for the label dependence of raw-text availability.

Inside the restricted population (PCs with raw text from option_a, backfill_extra, oct_extend), rows are grouped by week and by the exact number of days of
the 43-day window that have text. In every group the same number of case rows and healthy rows is kept (the smaller of the two counts; the rows are drawn
with a fixed seed), so inside a week both labels have the same distribution of text days. The label gap of the mean share of window days with text is then
recomputed per week and saved to results/eda/log_text_matched.csv together with how many case rows were kept; the kept rows are saved to
data/features/log_events/matched_rows.parquet. If the gap is `detectors.availability.max_gap` or less in every week the sequence detectors may run on these
rows, reported as "restricted, matched, not served"; otherwise they stay out. They are never served. Settings: the `detectors` block of log_detectors.yaml.
"""

from __future__ import annotations

from typing import Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import config, paths
from ew.detectors.log import text_days as TD


def match(frame: pd.DataFrame, n_text: np.ndarray, in_pop: np.ndarray, seed: int) -> np.ndarray:
    """Boolean mask of the kept rows of `frame` (same number of cases and healthy rows in every week x text-days group)."""
    rng = np.random.RandomState(seed)
    keep = np.zeros(len(frame), dtype=bool)
    d = pd.DataFrame({"i": np.arange(len(frame)), "week": frame["week"].to_numpy(), "label": frame["label"].to_numpy(), "n": n_text})[in_pop]
    for (_, _), g in d.groupby(["week", "n"]):
        cases, healthy = g.loc[g["label"] == 1, "i"].to_numpy(), g.loc[g["label"] == 0, "i"].to_numpy()
        k = min(len(cases), len(healthy))
        if k:
            keep[rng.choice(cases, k, replace=False)] = True
            keep[rng.choice(healthy, k, replace=False)] = True
    return keep


def table(frame: pd.DataFrame, n_text: np.ndarray, in_pop: np.ndarray, keep: np.ndarray, window: int, max_gap: float) -> pd.DataFrame:
    """Per week and label: rows kept, mean share of window days with text, the gap, cases before and after, and the 2-point rule."""
    d = pd.DataFrame({"week": frame["week"].to_numpy(), "label": frame["label"].to_numpy(), "share": n_text / window, "pop": in_pop, "kept": keep})
    before = d[d["pop"] & (d["label"] == 1)].groupby("week").size().rename("cases_in_population")
    k = d[d["kept"]].groupby(["week", "label"]).agg(rows_kept=("share", "size"), mean_share_of_window_days_with_text=("share", "mean")).reset_index()
    w = k.pivot(index="week", columns="label", values="mean_share_of_window_days_with_text")
    gap = (w.get(1) - w.get(0)) if (1 in w and 0 in w) else pd.Series(dtype=float)
    k["gap_1_minus_0"] = k["week"].map(gap)
    k["cases_in_population"] = k["week"].map(before)
    k["share_of_cases_kept"] = np.where(k["label"] == 1, k["rows_kept"] / k["cases_in_population"].replace(0, np.nan), np.nan)
    k["max_gap_allowed"] = max_gap
    k["exceeds"] = k["gap_1_minus_0"].abs() > max_gap
    return k


def run(frame: Optional[pd.DataFrame] = None, log=print) -> Tuple[pd.DataFrame, bool]:
    """Compute, save and return (table, passed)."""
    cfg = config.load_contest_config("log_detectors")["detectors"]
    if frame is None:
        from ew.cases import frame as FR, provider as P
        frame = pd.read_parquet(P.frame_location(FR.FrameSettings(), "full"), columns=["pc_key", "ref_day", "week", "label", "end_day"])
    text = TD.build_text_days(log=log)
    window = int(cfg["text_window_days"])
    n_text = TD.window_text_days(frame, text, window - 1)
    in_pop = frame["pc_key"].isin(set(text["pc_key"])).to_numpy()
    keep = match(frame, n_text, in_pop, int(cfg["seed"]))
    t = table(frame, n_text, in_pop, keep, window, float(cfg["availability"]["max_gap"]))
    p = paths.get_log_text_matched_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    t.to_csv(tmp, index=False)
    tmp.replace(p)
    kp = paths.get_log_text_matched_rows_path()
    kp.parent.mkdir(parents=True, exist_ok=True)
    tmpk = kp.with_name(kp.name + ".tmp")
    frame.loc[keep, ["pc_key", "ref_day"]].assign(ref_day=lambda d: pd.to_datetime(d["ref_day"]).dt.strftime("%Y-%m-%d")).to_parquet(tmpk, index=False)
    tmpk.replace(kp)
    passed = not bool(t["exceeds"].any())
    log(f"matched text check: kept {int(keep.sum())} rows ({int(keep[frame['label'].to_numpy() == 1].sum())} cases); passed={passed}")
    return t, passed
