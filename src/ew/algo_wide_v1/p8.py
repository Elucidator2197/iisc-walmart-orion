"""Part 8 of algo_wide_v1: sequence models (GRU and TCN on the 43-day tensors of daily event counts) stacked into the direct model (the 8 network scores as extra inputs of the step-16 XGBoost on A4).
Grid per network: hidden {32,64,128} x layers {1,2} x dropout {0.1,0.3} x lr {1e-3,3e-4} x loss {frame-weighted, class-balanced} = 48. Owner's cut: 16 of the 48 per network (a fixed random third).
Successive halving: every setting is screened on 2 of the 5 folds (the network's own scores, isotonic from the other screened fold, tickets named in the top 3), the best quarter runs all 5 folds and the
A4 + scores XGBoost (5 folds), the best by A on the training folds goes to validation once. Each network fit stops early on its own last two weeks (as in step 19d). Tensors are rebuilt into this contest's folder."""

from __future__ import annotations

import itertools
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import fit as F
from ew.algo_wide_v1 import grids as G
from ew.algo_wide_v1 import measure as M
from ew.algo_wide_v1 import settings as S

GRID = {"hidden": [32, 64, 128], "layers": [1, 2], "dropout": [0.1, 0.3], "lr": [1e-3, 3e-4], "loss": ["frame", "balanced"]}
N_NET = 16
NETS = {"GRU": "gru_seq2", "TCN": "tcn_seq2"}


def patch():
    from ew.seq_v1 import build as B
    B.tdir = lambda: S.sub("p8", "tensors")
    return B


def settings_of(net: str) -> List[Dict[str, Any]]:
    keys = list(GRID)
    allv = [dict(zip(keys, v)) for v in itertools.product(*[GRID[k] for k in keys])]
    perm = np.random.RandomState(0 if net == "GRU" else 1).permutation(len(allv))
    return [allv[i] for i in sorted(perm[:N_NET])]


def params_of(net: str, st: Dict[str, Any]) -> Dict[str, Any]:
    base = {"batch_size": 256, "max_epochs": 30, "patience": 5, "threads": 1, "lr": st["lr"], "dropout": st["dropout"], "loss": st["loss"], "hidden": st["hidden"]}
    if net == "GRU":
        return {**base, "layers": st["layers"]}
    return {**base, "kernel": 3, "dilations": [1, 2, 4][:st["layers"]]}


def net_job(spec: Dict[str, Any]):
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        patch()
        from ew import algos
        from ew.algo_wide_v1 import p8_nets  # noqa: F401  (registers gru_seq2)
        from ew.frame_v3b import settings as FS
        from ew.seq_v1 import train as TR
        D = TR._data()
        t0 = time.time()
        wk = D.wk
        if spec["fold"] == "full":
            fit, pred = D.tr, D.va
        else:
            ws = FS.fv()["oof_folds"][list(FS.fv()["oof_folds"])[int(spec["fold"][1:])]]
            held = np.isin(wk[D.tr], ws)
            fit, pred = D.tr[~held], D.tr[held]
        w_fit = wk[fit]
        last2 = sorted(set(w_fit))[-2:]
        inner, core = fit[np.isin(w_fit, last2)], fit[~np.isin(w_fit, last2)]
        m = algos.build("classifier", NETS[spec["net"]], spec["params"], 0)
        m.fit(D.Xs[core], D.Y[core], D.w[core], D.Xs[inner], D.Y[inner], D.w[inner])
        out = m.predict_proba(D.Xs[pred]).astype(np.float32)
        d = Path(spec["dir"])
        np.save(d / f"net_{spec['fold']}.npy", out)
        (d / f"net_{spec['fold']}.json").write_text(json.dumps({"seconds": time.time() - t0, "best_epoch": int(m.best_epoch)}))
        return spec["key"], spec["fold"], time.time() - t0


def stack_task(root: str, key: str, issue: int, fold: str, d: str, folds: Dict[str, list]):
    F._limit_threads()
    t0 = time.time()
    r = Path(root)
    Xtr = np.load(r / "direct_train.npy", mmap_mode="r")
    y = np.load(r / "direct_Y.npy")[:, issue]
    wk = np.load(r / "direct_wk.npy")
    dd = Path(d)
    ntr = np.load(dd / "net_oof.npy")
    if fold == "full":
        fit_idx = np.arange(len(y))
        Xp = np.hstack([np.asarray(np.load(r / "direct_valid.npy", mmap_mode="r"), dtype=np.float64), np.load(dd / "net_full.npy").astype(np.float64)])
    else:
        held = np.isin(wk, folds[list(folds)[int(fold[1:])]])
        fit_idx = np.flatnonzero(~held)
        Xp = np.hstack([np.asarray(Xtr[np.flatnonzero(held)], dtype=np.float64), ntr[held].astype(np.float64)])
    Xf = np.hstack([np.asarray(Xtr[fit_idx], dtype=np.float64), ntr[fit_idx].astype(np.float64)])
    pred = F.fit_predict("XGB", dict(G.CURRENT_XGB), Xf, y[fit_idx], Xp, 0, None)
    np.save(dd / f"stk_{issue}_{fold}.npy", pred.astype(np.float32))
    return fold, issue, time.time() - t0


def run(log=S.log):
    st = EN.Store("p8", "_final")
    if st.has("final"):
        return st.get("final")
    from ew.compare_v1 import seq as CS
    from ew.seq_v1 import build as B
    from ew.seq_v1 import train as TR
    B = patch()
    if not (B.tdir() / "Xs.npy").exists():
        if not (B.tdir() / "X.npy").exists():
            log("p8: rebuilding the sequence tensors into this contest's folder")
            B.run()
        TR.Data(0).save_scaled()
    E = EN.engine("direct")
    folds = E.data.folds
    t0 = time.time()
    cands = [(f"{n}{i:02d}", n, s) for n in ("GRU", "TCN") for i, s in enumerate(settings_of(n))]
    if S.SMOKE:
        cands = cands[:2]
    def cdir(cid):
        return S.sub("p8", "nets", cid)
    # stage 1: folds 1 and 3
    def jobs(ids, fs):
        out = []
        for cid, n, s in cands:
            if cid in ids:
                for f in fs:
                    if not (cdir(cid) / f"net_{f}.npy").exists():
                        out.append({"key": cid, "net": n, "params": params_of(n, s), "fold": f, "dir": str(cdir(cid))})
        return out
    allids = {c[0] for c in cands}
    js = jobs(allids, ["f1", "f3"])
    log(f"p8 screening: {len(js)} network fits ({S.WORKERS} workers)")
    for r in Parallel(n_jobs=S.WORKERS, backend="loky", return_as="generator_unordered")(delayed(net_job)(j) for j in js):
        pass
    recs = {}
    sf = list(S.SCREEN_FOLDS)
    for cid, n, s in cands:
        oof = np.full((len(E.data.train), S.K), np.nan)
        for k in sf:
            held = np.isin(E.data.wk, E.fold_weeks[k])
            oof[held] = np.load(cdir(cid) / f"net_f{k}.npy")
        sc = E.cv(oof, sf, {sf[0]: [sf[1]], sf[1]: [sf[0]]})
        recs[cid] = {"id": cid, "net": n, "setting": s, "screen_top3": sc["top3"], "screen_top1": sc["top1"], "screen_auc": sc["auc"]}
    kept = []
    for n in ("GRU", "TCN"):
        ids = sorted([c for c in recs if recs[c]["net"] == n], key=lambda c: (-recs[c]["screen_top3"], -recs[c]["screen_top1"], -recs[c]["screen_auc"]))
        kept += ids[:max(1, math.ceil(len(ids) / 4))]
    for c in recs:
        recs[c]["kept_for_all_folds"] = c in kept
    log(f"p8: kept {kept}")
    js = jobs(set(kept), [f"f{k}" for k in range(5) if k not in sf] + ["full"])
    log(f"p8 all folds for the kept settings: {len(js)} network fits")
    for r in Parallel(n_jobs=S.WORKERS, backend="loky", return_as="generator_unordered")(delayed(net_job)(j) for j in js):
        pass
    # stacks: A4 + 8 network scores, XGBoost step-16, 5 folds
    tasks = []
    for cid in kept:
        d = cdir(cid)
        oof = np.zeros((len(E.data.train), S.K), dtype=np.float32)
        for k in range(5):
            oof[np.isin(E.data.wk, E.fold_weeks[k])] = np.load(d / f"net_f{k}.npy")
        np.save(d / "net_oof.npy", oof)
        np.save(d / "net_full.npy", np.load(d / "net_full.npy"))
        for i in range(S.K):
            for f in [f"f{k}" for k in range(5)]:
                if not (d / f"stk_{i}_{f}.npy").exists():
                    tasks.append((cid, i, f))
    log(f"p8 stacks: {len(tasks)} XGBoost fits")
    for r in Parallel(n_jobs=S.WORKERS, backend="loky", return_as="generator_unordered")(delayed(stack_task)(E.data.root, cid, i, f, str(cdir(cid)), folds) for cid, i, f in tasks):
        pass
    for cid in kept:
        d = cdir(cid)
        o = np.zeros((len(E.data.train), S.K))
        for k in range(5):
            held = np.isin(E.data.wk, E.fold_weeks[k])
            for i in range(S.K):
                o[held, i] = np.load(d / f"stk_{i}_f{k}.npy")
        cv = E.cv(o, range(5))
        recs[cid].update({"cv_top3": cv["top3"], "cv_top1": cv["top1"], "cv_auc": cv["auc"]})
        np.save(d / "stack_oof.npy", o.astype(np.float32))
    best = sorted(kept, key=lambda c: (-recs[c]["cv_top3"], -recs[c]["cv_top1"], -recs[c]["cv_auc"]))[0]
    d = cdir(best)
    ft = [(best, i, "full") for i in range(S.K) if not (d / f"stk_{i}_full.npy").exists()]
    for r in Parallel(n_jobs=S.WORKERS, backend="loky")(delayed(stack_task)(E.data.root, c, i, f, str(d), folds) for c, i, f in ft):
        pass
    raw = np.column_stack([np.load(d / f"stk_{i}_full.npy") for i in range(S.K)]).astype(float)
    oof = np.load(d / "stack_oof.npy").astype(float)
    cal = E.calibrate(oof, raw)
    val = E.measure_valid(f"p8_{best}", cal, raw)
    out = {"candidates": recs, "chosen": best, "chosen_setting": recs[best]["setting"], "net": recs[best]["net"], "validation": val, "wall_seconds": time.time() - t0}
    st.put("final", out)
    log(f"p8 done in {(time.time() - t0) / 3600:.2f} h: chosen {best}, validation top-3 {val['h3_tickets']:.0f}, 1% list {val['c1_tickets']:.0f}")
    return out
