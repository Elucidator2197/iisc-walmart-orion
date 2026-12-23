"""Part 3 of algo_wide_v1: fix type and team (cheap). Main F (tickets whose true fix type is in the top 3 given the issue), guard T (same for the team).

PageRank: alpha {0.15,0.3,0.5,0.7} x half-life {none,30,90,180 days} x own-history weight {1,3,5,10} x hardware-model weight {1,3,5} = 192 combinations (all run).
References: B2 min tickets {5,10,20}; B3 look-back {90 days, all}; B1 as is.
LambdaRank ranker on B1+B2+B3+PageRank: leaves {7,15,31,63} x lr {0.02,0.05,0.1} x min data {10,20,50,100} x trees {100,200,400} = 144, separately for fix and team; the ablation fits the same 144 without the PageRank score.
Setting choice on the training weeks (5 folds by week, the label in the top 3 of the training-block tickets with a known label); validation scored for every setting and kept, the chosen ones are compared with
the built choice (the step-21 ranker with the compare_v1 settings) by the decision rule."""

from __future__ import annotations

import itertools
import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import settings as S
from ew.compare_v1 import kg as K1
from ew.compare_v1 import kgw as KW
from ew.kg_v2 import evaluate as E2

KINDS = ["fixtype", "team"]
GRID_PR = {"alpha": [0.15, 0.3, 0.5, 0.7], "half_life": [None, 30, 90, 180], "w_hist": [1, 3, 5, 10], "w_model": [1, 3, 5]}
GRID_B2 = {"min_tickets": [5, 10, 20]}
GRID_B3 = {"lookback_days": [90, None]}
GRID_LTR = {"num_leaves": [7, 15, 31, 63], "learning_rate": [0.02, 0.05, 0.1], "min_data_in_leaf": [10, 20, 50, 100], "n_estimators": [100, 200, 400]}
_P: Dict[str, Any] = {}


def full(grid, n=None):
    keys = list(grid)
    allv = [dict(zip(keys, v)) for v in itertools.product(*[grid[k] for k in keys])]
    if n is None or len(allv) <= n:
        return allv
    perm = np.random.RandomState(0).permutation(len(allv))
    return [allv[i] for i in sorted(perm[:n])]


N_PR, N_LTR = 64, 48           # owner's cut of 4 Nov 2026: a fixed random third of the 192 PageRank and 144 ranker combinations (brief: all)


def tag(s):
    return "_".join(f"{k}={s[k]}" for k in sorted(s)) or "default"


def prep():
    if "P" not in _P:
        _P["P"] = K1.Prep(S.log)
    return _P["P"]


def sdir(*a):
    return S.sub("p3", *a)


def run_refs(P, store, log=S.log):
    """B1, B2, B3 and PageRank scores of every setting on the training and validation queries (saved as float16 to keep the disk small)."""
    jobs = [("B1", {}), *[("B2", s) for s in full(GRID_B2)], *[("B3", s) for s in full(GRID_B3)], *[("PR", s) for s in full(GRID_PR, N_PR)]]
    for si, (m, st) in enumerate(jobs):
        for kind in KINDS:
            key = f"{m}_{tag(st)}_{kind}"
            if store.has(key):
                continue
            S.check_disk("p3")
            t0 = time.time()
            sT = P.w.score(m, st, kind, P.train_q)
            sV = P.w.score(m, st, kind, P.val_q)
            np.save(sdir("scores") / f"{key}_T.npy", sT.astype(np.float32))
            np.save(sdir("scores") / f"{key}_V.npy", sV.astype(np.float32))
            folds = P.fold_counts(kind, sT)
            rec = {"method": m, "setting": st, "kind": kind, "fold_top3_tickets": folds, "cv_top3_tickets": int(sum(folds)), "cv_tickets_with_a_label": int((P.train[f"true_{kind}"] > -2).sum()),
                   "validation": K1.val_summary(P, kind, sV), "seconds": time.time() - t0}
            store.put(key, rec)
            if m == "PR" and si % 8 == 0:
                log(f"  p3 PR {tag(st)} [{kind}]: cv top-3 {rec['cv_top3_tickets']}, {rec['seconds']:.0f} s")


def best_of(store, method, kind):
    recs = [r for k, r in store.all().items() if r.get("method") == method and r.get("kind") == kind]
    return max(recs, key=lambda r: (r["cv_top3_tickets"], -r["seconds"]))


def run_ltr(P, store, with_pr: bool, log=S.log):
    name = "LTR" if with_pr else "LTRnoPR"
    for kind in KINDS:
        cB2, cB3, cPR = best_of(store, "B2", kind), best_of(store, "B3", kind), best_of(store, "PR", kind)
        ld = lambda m, rec, part: np.load(sdir("scores") / f"{m}_{tag(rec['setting'])}_{kind}_{part}.npy")
        sB1 = (np.load(sdir("scores") / f"B1_default_{kind}_T.npy"), np.load(sdir("scores") / f"B1_default_{kind}_V.npy"))
        zeros = lambda a: np.zeros_like(a)
        pT, pV = (ld("PR", cPR, "T"), ld("PR", cPR, "V")) if with_pr else (zeros(sB1[0]), zeros(sB1[1]))
        FT = K1.features(P, kind, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), pT, P.train_q["issue"].to_numpy())
        FV = K1.features(P, kind, sB1[1], ld("B2", cB2, "V"), ld("B3", cB3, "V"), pV, P.val_q["issue"].to_numpy())
        true = P.train[f"true_{kind}"].to_numpy()
        folds = P.train["fold"].to_numpy()
        L = FT.shape[1]
        known = true >= 0
        for si, st in enumerate(full(GRID_LTR, N_LTR)):
            key = f"{name}_{tag(st)}_{kind}"
            if store.has(key):
                continue
            S.check_disk("p3")
            t0 = time.time()
            counts = []
            for k in range(5):
                tr, te = np.flatnonzero(known & (folds != k)), np.flatnonzero(known & (folds == k))
                X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
                y = np.zeros((len(tr), L), dtype=int)
                y[np.arange(len(tr)), true[tr]] = 1
                m = algos.build("kg", "lambdarank", dict(st), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
                sc = m.score(FT[P.train_qk[te]].reshape(-1, FT.shape[2])).reshape(len(te), L)
                counts.append(int(E2.hit_arrays(sc, true[te])["h3"].sum()))
            tr = np.flatnonzero(known)
            X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
            y = np.zeros((len(tr), L), dtype=int)
            y[np.arange(len(tr)), true[tr]] = 1
            m = algos.build("kg", "lambdarank", dict(st), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
            sV = m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)
            np.save(sdir("scores") / f"{key}_V.npy", sV)
            store.put(key, {"method": name, "setting": st, "kind": kind, "fold_top3_tickets": counts, "cv_top3_tickets": int(sum(counts)), "cv_tickets_with_a_label": int(known.sum()),
                            "validation": K1.val_summary(P, kind, sV), "seconds": time.time() - t0, "based_on": {"B2": cB2["setting"], "B3": cB3["setting"], "PR": cPR["setting"] if with_pr else None}})
        log(f"  p3 {name} [{kind}] done: {len(full(GRID_LTR, N_LTR))} settings")


# ------------------------------------------------------------------------------------------------ validation measures and the decision
def hits_vec(P, kind: str, scores: np.ndarray):
    sel = (P.pairs["issue"] == P.pairs["prim"]).to_numpy() & P.pairs[f"known_{kind}"].to_numpy()
    true = P.pairs[f"true_{kind}"].to_numpy()[sel]
    h = E2.hit_arrays(scores[P.val_qk[sel]], true)
    return h["h3"].astype(float), P.pairs["pc"].to_numpy()[sel]


def paired_ci(a: np.ndarray, b: np.ndarray, pcs: np.ndarray, n: int = 1000, seed: int = 7):
    codes, nu = pd.factorize(pcs)[0], pd.factorize(pcs)[1].size
    rng = np.random.RandomState(seed)
    d = a - b
    out = np.empty(n)
    for i in range(n):
        out[i] = (np.bincount(rng.randint(0, nu, nu), minlength=nu)[codes] * d).sum()
    return float(d.sum()), float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


def current_scores(P, kind):
    rec = K1.chosen("LTR", kind)
    return np.load(K1.sdir("scores") / f"LTR_{rec['setting_index']}_{kind}_V.npy"), rec["setting"]


def seeds_current(P, store, log=S.log):
    """The current ranker (compare_v1 setting) refitted with 5 seeds: the noise band of part 3."""
    if store.has("seeds"):
        return store.get("seeds")
    out = {}
    for kind in KINDS:
        cB2, cB3, cPR = K1.chosen("B2", kind), K1.chosen("B3", kind), K1.chosen("PR", kind)
        # the compare_v1 inputs of the ranker are its own saved scores
        ld = lambda m, rec, part: np.load(K1.sdir("scores") / f"{m}_{rec['setting_index']}_{kind}_{part}.npy")
        sB1 = (np.load(K1.sdir("scores") / f"B1_0_{kind}_T.npy"), np.load(K1.sdir("scores") / f"B1_0_{kind}_V.npy"))
        FT = K1.features(P, kind, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), ld("PR", cPR, "T"), P.train_q["issue"].to_numpy())
        FV = K1.features(P, kind, sB1[1], ld("B2", cB2, "V"), ld("B3", cB3, "V"), ld("PR", cPR, "V"), P.val_q["issue"].to_numpy())
        true = P.train[f"true_{kind}"].to_numpy()
        L = FT.shape[1]
        tr = np.flatnonzero(true >= 0)
        X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
        y = np.zeros((len(tr), L), dtype=int)
        y[np.arange(len(tr)), true[tr]] = 1
        setting = K1.chosen("LTR", kind)["setting"]
        vals = []
        for seed in range(5):
            m = algos.build("kg", "lambdarank", dict(setting), seed).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
            sV = m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)
            vals.append(float(hits_vec(P, kind, sV)[0].sum()))
        out[kind] = {"values": vals, "band": max(vals) - min(vals)}
    store.put("seeds", out)
    return out


def decide(P, store, log=S.log) -> pd.DataFrame:
    sd = seeds_current(P, store, log)
    cur = {k: current_scores(P, k)[0] for k in KINDS}
    cands: Dict[str, Dict[str, np.ndarray]] = {}
    for m in ("PR", "B2", "B3", "LTR", "LTRnoPR"):
        cands[m] = {k: np.load(sdir("scores") / f"{best_key(store, m, k)}_V.npy") for k in KINDS}
    rows = []
    for name, sc in cands.items():
        r = {"name": name}
        for kind, tg in (("fixtype", "F"), ("team", "T")):
            a, pcs = hits_vec(P, kind, sc[kind])
            b, _ = hits_vec(P, kind, cur[kind])
            d, lo, hi = paired_ci(a, b, pcs)
            r.update({f"{tg}_hits": float(a.sum()), f"{tg}_diff": d, f"{tg}_lo": lo, f"{tg}_hi": hi, f"{tg}_setting": json.dumps(best_rec(store, name, kind)["setting"], default=str), f"{tg}_cv": best_rec(store, name, kind)["cv_top3_tickets"]})
        rows.append(r)
    from ew.algo_wide_v1 import decide as DC
    df = DC.apply(rows, "F", "T", sd["fixtype"]["band"], ["F"])
    df["current_F_hits"] = float(hits_vec(P, "fixtype", cur["fixtype"])[0].sum())
    df["current_T_hits"] = float(hits_vec(P, "team", cur["team"])[0].sum())
    df["noise_band_F"] = sd["fixtype"]["band"]
    df["noise_band_T"] = sd["team"]["band"]
    df.to_csv(S.report_dir() / "decision_p3.csv", index=False)
    return df


def best_rec(store, method, kind):
    if method == "B1":
        return store.get(f"B1_default_{kind}")
    return best_of(store, method, kind)


def best_key(store, method, kind):
    r = best_rec(store, method, kind)
    return f"{r['method']}_{tag(r['setting'])}_{kind}"


def run(log=S.log):
    t0 = time.time()
    st = EN.Store("p3", "_records")
    P = prep()
    log(f"p3: reference methods and PageRank ({len(full(GRID_PR, N_PR))} combinations x 2 targets)")
    run_refs(P, st, log)
    run_ltr(P, st, True, log)
    run_ltr(P, st, False, log)
    df = decide(P, st, log)
    log(f"p3 done in {(time.time() - t0) / 3600:.2f} h; replaces current: {df[df['replaces_current']]['name'].tolist() if 'replaces_current' in df else []}")
