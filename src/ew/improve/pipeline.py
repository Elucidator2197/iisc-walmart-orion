"""The staged pipeline of improve_v2: filter training rows -> fit the 8 per-issue classifiers -> chance matrices -> calibrate -> alert lists -> measures -> ranker stage.

BASE = direct A4 (the step-16 XGBoost, 924 inputs, seed 0), isotonic calibration on the out-of-fold scores of W28-W31, the per-issue budget lists (improve_v1 L3: the budget of each issue is set from the training-week yield) as the
MAIN list and the fleet list (one issue per PC) as REFERENCE, and the step-21 learned ranker with PageRank for fix type and team. An improvement changes a stage through its hooks (ew.improve.base); with every switch off
nothing is changed and the outputs are BASE's. Every fit is cached in results/improve_v2/fits/<key>/ by (training rows, inputs, seed), so a rerun skips what is saved.
"""

from __future__ import annotations

import hashlib
import json
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import maint as MT
from ew.direct import pipeline as PL
from ew.improve import lists as LS
from ew.improve import reg
from ew.improve import settings as S
from ew.improve import switches as SW
from ew.improve.base import State
from ew.improve_v1 import core as C

XGB = "xgboost"


def fit_key(train: pd.DataFrame, cols, seed: int, extra: str = "") -> str:
    h = hashlib.sha1()
    h.update(pd.util.hash_pandas_object(train[["pc_key", "ref_day"]], index=False).to_numpy().tobytes())
    h.update(("|".join(cols) + f"|{seed}|{extra}|{len(train)}").encode())
    return h.hexdigest()[:16]


def fit_scores(train: pd.DataFrame, valid: pd.DataFrame, cols, seed: int, algo: str = XGB, params: Optional[Dict[str, Any]] = None, extra: str = "", log=S.log) -> Tuple[np.ndarray, np.ndarray, float]:
    """(raw validation chances, out-of-fold training chances, fit seconds) of the 8 per-issue classifiers; saved by key."""
    b = C.base()
    params = dict(algos.resolve_params("classifier", algo, "default")) if params is None else dict(params)
    key = fit_key(train, cols, seed, f"{algo}|{json.dumps(params, sort_keys=True, default=str)}|{extra}")
    d = S.sub("fits", key)
    if (d / "fit.json").exists():
        return np.load(d / "raw.npy"), np.load(d / "oof.npy"), json.loads((d / "fit.json").read_text())["fit_seconds"]
    S.check_disk(f"fit {key}")
    log(f"fit {key}: {len(train):,} training rows, {len(cols)} inputs, seed {seed}; about {len(train) / 71631 * 5:.0f} min, 0.1 GB of disk; free disk {S.free_gb():.1f} GB")
    t0 = time.time()
    sc = PL.run_classifier(train, valid, list(cols), algo, params, seed, b.folds, False, lambda m: None)
    fs = time.time() - t0
    np.save(d / "raw.npy", sc.raw)                                  # float64: a cached fit returns exactly what the fit gave
    np.save(d / "oof.npy", sc.oof)
    (d / "fit.json").write_text(json.dumps({"fit_seconds": fs, "rows": len(train), "inputs": len(cols), "seed": seed, "algo": algo}))
    return sc.raw, sc.oof, fs


def default_fit(st: State) -> Callable:
    def fn(train, valid, cols, seed):
        raw, oof, fs = fit_scores(train, valid, cols, seed)
        st.fit_seconds += fs
        return raw, oof
    return fn


def default_calibrate(st: State) -> np.ndarray:
    return MT.apply_cal(MT.calibrate(st.oof, st.tr, S.CAL_WEEKS), st.raw)


def train_world_open(tr: pd.DataFrame) -> np.ndarray:
    b = C.base()
    tw, sel = b.train_world(tr)
    assert len(sel) == len(tr)
    return tw.open_m


def default_lists(st: State) -> None:
    """MAIN list = per-issue budgets from the training-week yield; REFERENCE = the fleet list."""
    wd = LS.base_world()
    cal_tr = LS.cv_calibrated(st.tr, st.oof)
    shares = LS.allocate_shares(st.tr, cal_tr, train_world_open(st.tr))
    st.notes["shares"] = {str(k): [float(x) for x in v] for k, v in shares.items()}
    st.lists = wd.per_issue_vectors(st.cal, shares)
    st.fleet = wd.fleet_vectors(st.cal)


def run_state(ids: List[str], log=S.log, override: Optional[Dict[str, bool]] = None) -> State:
    b = C.base()
    imps = [SW.get(i) for i in ids]
    st = State(b, SW.tag(ids), ids)
    st.fleet = None
    for im in imps:                                                 # 1. training-row filter
        if hasattr(im, "filter_train"):
            m = im.filter_train(st)
            if m is not None:
                st.keep &= np.asarray(m, bool)
    st.tr = b.tr[st.keep].reset_index(drop=True)
    st.fit_classifier = default_fit(st)
    for im in imps:                                                 # 2. wrap the classifier fit
        if hasattr(im, "wrap_classifier"):
            st.fit_classifier = im.wrap_classifier(st, st.fit_classifier)
    scorer = [im for im in imps if hasattr(im, "score")]            # 3. chance matrices
    if scorer:
        scorer[0].score(st)
    else:
        st.raw, st.oof = st.fit_classifier(st.tr, st.va, st.cols, st.seed)
    cal_hook = [im for im in imps if hasattr(im, "calibrate")]      # 4. calibration
    if cal_hook:
        cal_hook[0].calibrate(st)
    else:
        st.cal = default_calibrate(st)
    default_lists(st)                                               # 5. lists
    for im in imps:
        if hasattr(im, "build_lists"):
            im.build_lists(st)
    for im in imps:
        if hasattr(im, "extra"):
            im.extra(st)
    return st


# ------------------------------------------------------------------------------------------------ results
def vdir(label: str):
    return S.sub("runs", label)


def measure(st: State, ref: Optional[Dict[str, Any]] = None, scorable: Optional[np.ndarray] = None) -> Dict[str, Any]:
    """Summary + paired difference to BASE of the main list (c*) and of the fleet list (f*), plus h3/h1."""
    res: Dict[str, Any] = {"label": st.label, "improvements": st.ids, "fit_seconds": st.fit_seconds, "n_train_rows": int(len(st.tr)), "n_inputs": len(st.cols)}
    main = LS.summary(st.lists, scorable)
    fleet = LS.summary(st.fleet, scorable)
    res["main"], res["fleet"] = main, fleet
    if ref is not None:
        res["main_vs_base"] = LS.paired(st.lists, ref["lists"], scorable)
        res["fleet_vs_base"] = LS.paired(st.fleet, ref["fleet"], scorable)
    res["notes"] = st.notes
    return res


def save_run(st: State, res: Dict[str, Any], log=S.log) -> str:
    d = vdir(st.label)
    arrs = {f"main_{k}": v for k, v in st.lists.items()}
    arrs.update({f"fleet_{k}": v for k, v in st.fleet.items()})
    np.savez_compressed(d / "vectors.npz", **arrs)
    np.save(d / "cal.npy", st.cal.astype(np.float32))
    np.save(d / "raw.npy", st.raw.astype(np.float32))
    np.save(d / "oof.npy", st.oof.astype(np.float32))
    (d / "result.json").write_text(json.dumps(res, indent=1, default=float))
    for name, t in st.tables.items():
        t.to_csv(d / f"{name}.csv", index=False)
    m, f = res["main"], res["fleet"]
    row = {"scorable_tickets": m["scorable_tickets"], "scorable_hours": m["scorable_hours"], "top3_tickets": m["h3_tickets"], "top3_hours": m["h3_hours"], "top1_tickets": m["h1_tickets"], "top1_hours": m["h1_hours"],
           "alerts_1pct_tickets": m["c1_tickets"], "alerts_1pct_hours": m["c1_hours"], "alerts_5pct_tickets": m["c5_tickets"], "alerts_5pct_hours": m["c5_hours"], "fit_seconds": res["fit_seconds"],
           "n_inputs": res["n_inputs"], "n_train_rows": res["n_train_rows"]}
    cfg = {"parts": {"classifier": XGB, "list": "per-issue budgets (main), fleet list (reference)"}, "improve": {i: "on" for i in st.ids}, "variant": {"improvements": st.ids}, "input_set": "A4",
           "alert": {"cadence": "weekly", "budget_pct": [0.25, 1.0, 5.0], "list": "per-issue budgets"}}
    return reg.register(f"improve_v2_{st.label}", cfg, row, {"improvements": st.ids, "notes": st.notes})


def base_ref() -> Dict[str, Any]:
    d = vdir("base")
    z = np.load(d / "vectors.npz")
    return {"lists": {k[5:]: z[k] for k in z.files if k.startswith("main_")}, "fleet": {k[6:]: z[k] for k in z.files if k.startswith("fleet_")}}


def run(ids: List[str], log=S.log, force: bool = False) -> Dict[str, Any]:
    label = SW.tag(ids)
    d = vdir(label)
    if (d / "result.json").exists() and not force:
        return json.loads((d / "result.json").read_text())
    t0 = time.time()
    st = run_state(ids, log)
    ref = None if label == "base" else base_ref()
    res = measure(st, ref, getattr(st, "scorable", None))
    save_run(st, res, log)
    m = res["main"]
    msg = f"{label}: main list top-3 {m['h3_tickets']:.0f}, top-1 {m['h1_tickets']:.0f}, catch 0.25% {m['c025_tickets']:.0f}, 1% {m['c1_tickets']:.0f}, 5% {m['c5_tickets']:.0f}"
    if ref is not None:
        v = res["main_vs_base"]
        msg += " (vs BASE: " + ", ".join(f"{k} {v[f'{k}_tickets_diff']:+.0f} [{v[f'{k}_tickets_diff_lo']:+.0f}, {v[f'{k}_tickets_diff_hi']:+.0f}]" for k in ("h3", "c1", "c5")) + ")"
    log(msg + f"; {time.time() - t0:.0f} s")
    return res
