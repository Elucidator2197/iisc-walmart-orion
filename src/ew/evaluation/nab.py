"""NAB score (Numenta Anomaly Benchmark), written from the published method (Lavin and Ahmad, 2015) without network.

Method, every constant (they are in configs/evaluation.yaml; OQ-27 lists what could not be checked):
  * A stream is the scored series of one PC; an anomaly window is a closed interval of days [s, e], width W = e - s + 1.
    Here (PLAN 7.4) the window is the 14 days ending on the day of a linked Orion-related ticket: [ticket - 13, ticket].
  * Relative position of a detection on day t: y = (t - (e + 1)) / W of the window that ends last at or before t.
    Inside a window y runs from -1 (first day) to -1/W (last day); the day after the window is y = 0.
  * Scaled sigmoid  sigma(y) = 2 / (1 + exp(5 y)) - 1   (slope 5). sigma(-1) = 0.98661, sigma(0) = 0, sigma(inf) = -1.
  * Only the EARLIEST detection inside a window counts: true positive, reward A_TP * sigma(y). Later detections in the
    same window are ignored.
  * A detection outside every window is a false positive with penalty A_FP * sigma(y), y measured from the end of the
    nearest window before it; with no earlier window the penalty is -A_FP (as sigma = -1).
  * A window with no detection is a false negative: -A_FN.
  * Raw score = sum of all of the above over all streams. Null score (a detector that never fires) = -A_FN * windows.
    Perfect score (fires on the first day of every window, never elsewhere) = A_TP * sigma(-1) * windows.
    Normalised score = 100 * (raw - null) / (perfect - null): 0 for the null detector, 100 for the perfect one.
  * Profiles (A_TP, A_FP, A_FN): standard (1, 0.11, 1); reward low false positives (1, 0.22, 1);
    reward low false negatives (1, 0.11, 2).
  * Threshold: chosen on the training weeks only (threshold_from_training): the score above which the top 5% of the
    weighted training rows lie.
Streams from a fold: each PC's validation rows (alert day = reference day). A false positive on a healthy-sample row
can be weighted by the row's weight (the sample stands for the fleet).
"""

from __future__ import annotations

import math
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

from ew.core import config

_CFG = config.load_section("evaluation")["nab"]
SLOPE = float(_CFG["sigmoid_slope"])
WINDOW_DAYS = int(_CFG["window_days"])
PROFILES: Dict[str, Dict[str, float]] = {k: dict(v) for k, v in _CFG["profiles"].items()}

Window = Tuple[int, int]


def scaled_sigmoid(y: float, slope: float = SLOPE) -> float:
    """The package form of the scaled sigmoid: 2 * sigmoid(-slope * y) - 1 = 2 / (1 + exp(slope * y)) - 1, and exactly -1.0 for y > 3 (as the otsad / NAB scorer does).

    Hand-worked with slope 5: y = -1 gives 2 / (1 + e^-5) - 1 = 0.98661; y = 0 gives 0; y = 1 gives 2 / (1 + e^5) - 1 = -0.98661; y = 3.5 gives -1.0 (beyond 3)."""
    if y > 3.0:
        return -1.0
    z = slope * y
    if z > 700:
        return -1.0
    return 2.0 / (1.0 + math.exp(z)) - 1.0


def relative_position(t: int, window: Window) -> float:
    """y = (t - (e + 1)) / W for a window (s, e)."""
    s, e = window
    return (t - (e + 1)) / float(e - s + 1)


def window_for_ticket(ticket_day: int, width: int = WINDOW_DAYS) -> Window:
    """The anomaly window of a ticket: the `width` days ending on the ticket day."""
    return (ticket_day - width + 1, ticket_day)


def score_stream(detections: Sequence[int], windows: Sequence[Window], profile: Dict[str, float],
                 fp_weights: Optional[Sequence[float]] = None) -> Dict[str, float]:
    """Raw NAB components of one stream. detections: days with an alert; windows: its anomaly windows."""
    a_tp, a_fp, a_fn = profile["a_tp"], profile["a_fp"], profile["a_fn"]
    wins = sorted(windows)
    det = sorted(zip(detections, fp_weights if fp_weights is not None else [1.0] * len(detections)))
    tp = fp = fn = 0
    reward = penalty = missed = 0.0
    seen = set()
    for t, wgt in det:
        inside = next((i for i, (s, e) in enumerate(wins) if s <= t <= e), None)
        if inside is not None:
            if inside not in seen:               # earliest detection of the window only
                seen.add(inside)
                reward += a_tp * scaled_sigmoid(relative_position(t, wins[inside]))
                tp += 1
            continue
        prev = [w for w in wins if w[1] < t]
        pen = a_fp * (scaled_sigmoid(relative_position(t, prev[-1])) if prev else -1.0)
        penalty += pen * wgt
        fp += 1
    for i in range(len(wins)):
        if i not in seen:
            missed -= a_fn
            fn += 1
    return {"reward": reward, "fp_penalty": penalty, "fn_penalty": missed, "tp": tp, "fp": fp, "fn": fn, "windows": len(wins)}


def normalise(raw: float, n_windows: int, profile: Dict[str, float]) -> float:
    """100 * (raw - null) / (perfect - null); 0.0 when there are no windows."""
    if n_windows == 0:
        return 0.0
    null = -profile["a_fn"] * n_windows
    perfect = profile["a_tp"] * scaled_sigmoid(-1.0) * n_windows
    return 100.0 * (raw - null) / (perfect - null)


def score_streams(streams: Dict[str, Dict[str, list]], profile_name: str = "standard") -> Dict[str, float]:
    """Normalised NAB score over many streams. streams[key] = {"detections": [...], "windows": [...], "fp_weights": [...]}."""
    prof = PROFILES[profile_name]
    raw, n_win, tp, fp, fn = 0.0, 0, 0, 0, 0
    for st in streams.values():
        r = score_stream(st.get("detections", []), st.get("windows", []), prof, st.get("fp_weights"))
        raw += r["reward"] + r["fp_penalty"] + r["fn_penalty"]
        n_win += r["windows"]; tp += r["tp"]; fp += r["fp"]; fn += r["fn"]
    return {"nab_score": normalise(raw, n_win, prof), "raw": raw, "windows": n_win, "tp": tp, "fp": fp, "fn": fn}


def threshold_from_training(train_scores, train_weights=None, fraction: float = float(_CFG["threshold_fraction"])) -> float:
    """Score above which the top `fraction` of the (weighted) training rows lie. Training weeks only."""
    s = np.asarray(train_scores, dtype=float)
    w = np.ones(len(s)) if train_weights is None else np.asarray(train_weights, dtype=float)
    o = np.argsort(-s, kind="mergesort")
    cw = np.cumsum(w[o]) / w.sum()
    i = int(min(np.searchsorted(cw, fraction), len(s) - 1))
    return float(s[o][i])


def streams_from_rows(valid: pd.DataFrame, score, threshold: float, weighted: bool = True) -> Dict[str, Dict[str, list]]:
    """One stream per PC from a fold's validation rows (pc_key, ref_day, label, ticket_opened, weight)."""
    day = pd.to_datetime(valid["ref_day"]).map(lambda d: int((d - pd.Timestamp("1970-01-01")).days)).to_numpy()
    tick = pd.to_datetime(valid["ticket_opened"]) if "ticket_opened" in valid else pd.Series(pd.NaT, index=valid.index)
    tday = tick.map(lambda d: None if pd.isna(d) else int((d.normalize() - pd.Timestamp("1970-01-01")).days)).to_numpy()
    w = valid["weight"].to_numpy(float) if weighted and "weight" in valid else np.ones(len(valid))
    s = np.asarray(score, dtype=float)
    streams: Dict[str, Dict[str, list]] = {}
    for i, pc in enumerate(valid["pc_key"].to_numpy()):
        st = streams.setdefault(pc, {"detections": [], "windows": [], "fp_weights": []})
        if valid["label"].iloc[i] == 1 and tday[i] is not None and not pd.isna(tday[i]):
            win = window_for_ticket(int(tday[i]))
            if win not in st["windows"]:
                st["windows"].append(win)
        if s[i] >= threshold:
            st["detections"].append(int(day[i]))
            st["fp_weights"].append(float(w[i]))
    return streams


def nab_scores(valid: pd.DataFrame, score, threshold: float) -> Dict[str, float]:
    """Normalised NAB score of a fold under the three profiles."""
    st = streams_from_rows(valid, score, threshold)
    return {f"nab_{name}": score_streams(st, name)["nab_score"] for name in PROFILES}


def constants_record() -> dict:
    """Every NAB constant in use, with the status of its source (PREPLAN step 1). The label of the weights was applied on the user's instruction (the table of the otsad
    function GetDetectorScore); this project had no network access and did not re-check it."""
    return {"sources": {"weights": "verified (otsad GetDetectorScore table)", "sigmoid": "package form: 2 * sigmoid(-5 x) - 1, and -1.0 for x > 3",
                        "normalisation": "recalled, unverified", "window": "this project's adaptation, not NAB's rule"},
            "note": "weights: the label 'verified (otsad GetDetectorScore table)' was applied on the user's instruction; this project could not re-check it (no network). "
                    "normalisation: 100 * (raw - null) / (perfect - null) is recalled from the published method and unverified. window: NAB's windows are set by its own labels; "
                    "the 14 days ending on the ticket day are this project's adaptation.",
            "sigmoid": "2 * sigmoid(-slope * x) - 1 = 2 / (1 + exp(slope * x)) - 1; exactly -1.0 for x > 3", "sigmoid_slope": SLOPE, "window_days": WINDOW_DAYS,
            "window_rule": "this project's adaptation, not NAB's rule: the window_days days ending on the day of a linked Orion-related ticket",
            "profiles": PROFILES, "weights_status": "verified (otsad GetDetectorScore table)",
            "normalisation": "100 * (raw - null) / (perfect - null); null = -A_FN per window; perfect = A_TP * sigma(-1) per window", "normalisation_status": "recalled, unverified",
            "threshold_fraction": float(_CFG["threshold_fraction"]), "config_file": "configs/evaluation.yaml"}


def write_constants_file(path=None):
    """Write results/nab_constants.json (path from ew.core.paths) and return its path."""
    import json
    from ew.core import paths
    path = path or (paths.get_results_dir() / "nab_constants.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(constants_record(), indent=2), encoding="utf-8")
    return path
