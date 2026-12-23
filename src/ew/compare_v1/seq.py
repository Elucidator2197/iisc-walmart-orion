"""Classifier 6 of compare_v1: the event-sequence network of step 19d stacked into direct A4 as in its arm S2 (the 8 network scores as extra inputs of the XGBoost step-16 model).

Network: the temporal CNN (TCN), which did better than the GRU in step 19d's arm S2 (1,164 against 1,147 tickets named in the top 3, mean ROC-AUC 0.871 against 0.868); `hidden` = its channels. Grid: hidden {32, 64},
dropout {0.1, 0.3}, learning rate {1e-3, 3e-4}, loss {frame weights, class-balanced}; 8 settings drawn from the 16. The 43 x 71 tensors are those of step 19d (rebuilt with ew.seq_v1.build when missing).
Per setting: six fits of the network (the five folds by week of the training weeks, and all training weeks), each stopping early on the weighted mean ROC-AUC of its own last two weeks (so a fit uses its other
weeks to learn: eight minus two for a fold, W22-W29 for the full fit); the held-out fold gives the out-of-fold network scores of the training rows and the full fit gives the validation scores; XGBoost
(the step-16 setting) is then fitted on A4 + the 8 network scores with its own five folds. One seed.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import clf as CL
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.direct import pipeline as PL
from ew.frame_v3b import settings as FS

PAR = 12


def seq_job(spec: Dict[str, Any]) -> Tuple[int, str, np.ndarray, float, Dict[str, Any]]:
    from ew.seq_v1 import train as TR
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        D = TR._data()
        t0 = time.time()
        weeks_all = D.wk
        tr = D.tr
        if spec["fold"] == "full":
            fit = tr
            pred = D.va
        else:
            ws = FS.fv()["oof_folds"][list(FS.fv()["oof_folds"])[int(spec["fold"][1:])]]
            held = np.isin(weeks_all[tr], ws)
            fit, pred = tr[~held], tr[held]
        w_fit = weeks_all[fit]
        last2 = sorted(set(w_fit))[-2:]
        inner = fit[np.isin(w_fit, last2)]
        core = fit[~np.isin(w_fit, last2)]
        m = algos.build("classifier", "tcn_seq2", spec["params"], S.SEED)
        m.fit(D.Xs[core], D.Y[core], D.w[core], D.Xs[inner], D.Y[inner], D.w[inner])
        out = m.predict_proba(D.Xs[pred]).astype(np.float32)
        return spec["setting_index"], spec["fold"], out, time.time() - t0, {"best_epoch": int(m.best_epoch), "epochs_run": len(m.history)}


def ensure_tensors(log=S.log) -> None:
    from ew.seq_v1 import build as B
    from ew.seq_v1 import train as TR
    if not (B.tdir() / "Xs.npy").exists():
        if not (B.tdir() / "X.npy").exists():
            log("sequence tensors: rebuilding them with ew.seq_v1.build (84 s, 1.5 GB; deleted again at the end)")
            B.run()
        D = TR.Data(0)
        D.save_scaled()


def run_stage(data: CL.Data, tw: CL.TrainWorld, a: int, b: int, log=S.log) -> None:
    from joblib import Parallel, delayed
    sets = [(si, st) for si, st in enumerate(CL.settings_of("SEQ")) if a <= si < b]
    store = SR.Store("clf", "direct", "SEQ")
    todo = [(si, st) for si, st in sets if not store.has(f"{si}_{SR.tag(st)}")]
    if not todo:
        return
    ensure_tensors(log)
    log(f"sequence arm: {len(todo)} settings x 6 network fits, then the A4 + scores XGBoost; estimate about {len(todo) * 12 / 60 + len(todo) * 5 / 60:.1f} h, 1 GB of disk; free disk {S.free_gb():.1f} GB")
    tasks = []
    for si, st in todo:
        key = f"{si}_{SR.tag(st)}"
        d = CL.cdir("direct", "SEQ", key)
        for f in [f"f{k}" for k in range(5)] + ["full"]:
            if not (d / f"p_{f}.npy").exists():
                tasks.append({"setting_index": si, "fold": f, "params": dict(st), "dir": str(d)})

    def save(r):
        si, f, out, sec, info = r
        key = f"{si}_{SR.tag(dict(sets)[si])}"
        d = CL.cdir("direct", "SEQ", key)
        np.save(d / f"p_{f}.npy", out)
        (d / f"t_{f}.json").write_text(json.dumps({"seconds": sec, **info}))
    t0 = time.time()
    for r in Parallel(n_jobs=PAR, backend="loky", return_as="generator_unordered")(delayed(seq_job)(t) for t in tasks):
        save(r)
        log(f"  sequence fit setting {r[0]} {r[1]}: {r[3]:.0f} s, best epoch {r[4]['best_epoch']}")
    for si, st in todo:
        stack_setting(data, tw, si, st, time.time() - t0, log)


def stack_setting(data: CL.Data, tw: CL.TrainWorld, si: int, st: Dict[str, Any], wall: float, log=S.log) -> None:
    from ew.seq_v1 import train as TR
    key = f"{si}_{SR.tag(st)}"
    d = CL.cdir("direct", "SEQ", key)
    D = TR.Data(0, light=True)
    # the network scores in the order of the frame rows (train then validation = the order of the tensors' rows)
    oof = np.full((len(D.tr), S.K), np.nan, dtype=np.float32)
    cv_s = 0.0
    for k, ws in enumerate(data.folds.values()):
        held = np.isin(D.wk[D.tr], ws)
        oof[held] = np.load(d / f"p_f{k}.npy")
        cv_s += json.loads((d / f"t_f{k}.json").read_text())["seconds"]
    va = np.load(d / "p_full.npy")
    full_s = json.loads((d / "t_full.json").read_text())["seconds"]
    from ew.direct import data as DT
    trf = DT.load_block(1, "train", CL.A4_GROUPS)
    vaf = DT.load_block(1, "validation", CL.A4_GROUPS)
    extra = [f"seq_score_{i}" for i in range(S.K)]
    assert (trf["pc_key"].to_numpy() == D.rows.loc[D.rows["block"] == "train", "pc_key"].to_numpy()).all()
    for i, c in enumerate(extra):
        trf[c], vaf[c] = oof[:, i], va[:, i]
    params = algos.resolve_params("classifier", "xgboost", "default")
    t0 = time.time()
    sc = PL.run_classifier(trf, vaf, data.cols + extra, "xgboost", params, S.SEED, FS.fv()["oof_folds"], False, lambda m: None)
    fit_s = np.asarray(sc.fit_seconds, dtype=float) + full_s / S.K
    extra_rec = {"network_fit_seconds_full": full_s, "network_cv_seconds": cv_s, "stack_seconds": time.time() - t0}
    CL.record_setting(data, tw, "SEQ", si, st, key, sc.oof, sc.raw, fit_s, cv_s + float(np.sum(sc.oof_seconds)), wall, sc.resolved[0], log, extra_rec)
