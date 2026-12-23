"""Template sequences per PC for the sequence detectors, and window means of per-event scores.

SeqData holds, for each PC, the days and template codes of its events in time order with repeats of the same template collapsed (a flood
of identical lines counts once). A row's 7-day window is the events of its PC with day in [end - 6, end]. A PC with no text has no
sequence at all: its rows score NaN (declared missing). A PC with text but no event in the window scores 0.0 (no events is a normal state).
Text exists only from `text_first_day` on; a row whose window ends before it scores NaN. Only events on or before the row's window end
are ever used for that row.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional, Tuple

import numpy as np
import pandas as pd

HIST_CAP_DEFAULT = 5000


class SeqData:
    def __init__(self, events: pd.DataFrame, history_cap: int = HIST_CAP_DEFAULT, collapse: bool = True):
        self.pcs: Dict[str, Tuple[np.ndarray, np.ndarray]] = {}
        for pc, g in events.groupby("pc_key", sort=False):
            d, t = g["day"].to_numpy(np.int64), g["tid"].to_numpy(np.int64)
            if collapse and len(t) > 1:
                keep = np.r_[True, t[1:] != t[:-1]]
                d, t = d[keep], t[keep]
            self.pcs[pc] = (d, t)
        self.history_cap = history_cap
        self.first_day = int(events["day"].min()) if len(events) else None

    def has_text(self, pc: str) -> bool:
        return pc in self.pcs

    def upto(self, pc: str, end_day: int) -> Tuple[np.ndarray, np.ndarray]:
        """Days and codes of the PC's events on or before end_day (the last history_cap of them)."""
        d, t = self.pcs[pc]
        n = int(np.searchsorted(d, end_day, side="right"))
        lo = max(0, n - self.history_cap)
        return d[lo:n], t[lo:n]


def fit_sequences(seq: SeqData, table: pd.DataFrame) -> list:
    """Training sequences: for each PC of the (healthy) rows, its events up to the last window end among those rows."""
    last = table.groupby("pc_key")["end_day"].max()
    out = []
    for pc, e in last.items():
        if seq.has_text(pc):
            d, t = seq.upto(pc, int(e))
            if len(t) > 1:
                out.append(t)
    return out


def window_scores(seq: SeqData, table: pd.DataFrame, per_event: Callable[[np.ndarray], np.ndarray], window_days: int,
                  n_outputs: int = 1) -> np.ndarray:
    """Mean per-event score over each row's 7-day window; NaN where the row has no text coverage. per_event(codes) -> scores per event
    (shape [events] or [events, n_outputs]); every event is scored with its real predecessors (history up to the row's window end)."""
    n = len(table)
    out = np.full((n, n_outputs), np.nan)
    first = seq.first_day
    pcs = table["pc_key"].to_numpy(str)
    ends = table["end_day"].to_numpy(np.int64)
    by_pc: Dict[str, list] = {}
    for i, pc in enumerate(pcs):
        by_pc.setdefault(pc, []).append(i)
    for pc, idx in by_pc.items():
        if not seq.has_text(pc):
            continue
        d, t = seq.upto(pc, int(ends[idx].max()))
        sc = per_event(t).reshape(len(t), n_outputs) if len(t) else np.zeros((0, n_outputs))
        csum = np.vstack([np.zeros((1, n_outputs)), np.cumsum(sc, axis=0)]) if len(t) else np.zeros((1, n_outputs))
        for i in idx:
            e = int(ends[i])
            if first is not None and e < first:
                continue
            hi = int(np.searchsorted(d, e, side="right"))
            lo = int(np.searchsorted(d, e - window_days + 1, side="left"))
            out[i] = (csum[hi] - csum[lo]) / (hi - lo) if hi > lo else 0.0
    return out
