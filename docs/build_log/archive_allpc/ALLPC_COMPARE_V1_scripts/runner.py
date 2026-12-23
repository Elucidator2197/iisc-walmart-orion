"""allpc_compare_v1: runs candidates over the rolling folds, resumable (every setting x fold is saved at once; a rerun skips saved work), successive halving for large grids, and the tables
`all_settings_<choice>.csv` (every setting tried) and the comparison table of a choice (per fold and pooled, paired intervals against the reference candidate)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K
import kit as KT

_W = {}


def worlds(frame_name):
    if frame_name not in _W:
        F = KT.frame(frame_name)
        _W.clear()
        _W[frame_name] = KT.worlds(F)
    return _W[frame_name]


def evaluate(choice, cand, params, colidx, frame_name="base", fam="xgb", seed=0, ratio=KT.TRAIN_RATIO, wmode=None, cal_weeks=4, folds=("fold1", "fold2", "fold3"), keep=False, extend=False, extra=None, purge=0):
    """Score one candidate on the given folds. Returns {fold: record}. Records carry sums of the measures over the fold's check tickets."""
    F = KT.frame(frame_name)
    W = worlds(frame_name)
    stored = KT.load_scores(choice)
    out = {}
    for fold in folds:
        pj = dict(params)
        key = KT.setting_key(choice, cand, {"p": pj, "fam": fam, "ratio": ratio, "w": wmode, "cal": cal_weeks, "frame": frame_name, "x": extra, "ncol": len(colidx)}, fold, seed)
        if key in stored and (not keep or (KT.VEC / f"{key}_cal.npy").exists()):
            out[fold] = stored[key]
            continue
        K.guard(f"{choice} {cand} {fold}")
        t0 = time.time()
        r = KT.fold_fit(F, fold, colidx, fam, pj, seed, ratio, wmode, cal_weeks, tlo_override=(F.wk.min() if extend else None), thi_shift=purge)
        vec = W[fold].vectors(r["cal"])
        s = KT.summarize(vec, W[fold])
        rec = {"key": key, "choice": choice, "cand": cand, "params": json.dumps({"fam": fam, **pj, "ratio": ratio, "wmode": wmode, "cal_weeks": cal_weeks, "frame": frame_name, "seed": seed, "extend": extend, "extra": extra}, default=str),
               "fold": fold, **s, "fit_seconds": round(r["fit_seconds"], 1), "wall_seconds": round(r["wall_seconds"], 1), "n_train_rows": int(len(r["tr"])), "n_inputs": int(len(colidx))}
        KT.save_score(choice, rec)
        KT.save_vectors(key, vec)
        if keep:
            np.save(KT.VEC / f"{key}_cal.npy", r["cal"].astype(np.float32))
            if choice == "C00_ref":                      # only the reference's out-of-fold chances are needed later (C13); removed by drive C when C13 is done
                np.savez_compressed(KT.VEC / f"{key}_oof.npz", oof=r["oof"], oof_cal=r["oof_cal"], tr=r["tr"])
        K.log(f"{choice} | {cand} | {fold}: h3 {s['h3']:.0f} h1 {s['h1']:.0f} c1 {s['c1']:.1f} c5 {s['c5']:.1f} of {s['scorable']} tickets; fit {rec['fit_seconds']:.0f} s cpu, {time.time() - t0:.0f} s wall")
        del r
        K.clean_tmp()
        K.guard(f"after {choice} {cand} {fold}")        # free disk checked after every setting (stop under the floor)
        out[fold] = rec
    return out


def table(choice, only=None):
    """All settings tried: one row per (candidate, parameters, seed) with the fold scores and the mean over the folds scored."""
    st = KT.load_scores(choice)
    rows = {}
    for r in st.values():
        k = (r["cand"], r["params"])
        d = rows.setdefault(k, {"candidate": r["cand"], "parameters": r["params"], "n_inputs": r["n_inputs"], "n_train_rows": r["n_train_rows"], "fit_seconds": 0.0})
        for m in ("h3", "h1", "c025", "c1", "c5"):
            d[f"{r['fold']}_{m}"] = r[m]
        d[f"{r['fold']}_scorable"] = r["scorable"]
        d["fit_seconds"] += r["fit_seconds"]
    df = pd.DataFrame(list(rows.values()))
    if not len(df):
        return df
    for m in ("h3", "h1", "c1", "c5"):
        cs = [f"{f}_{m}" for f in ("fold1", "fold2", "fold3") if f"{f}_{m}" in df.columns]
        df[f"mean_{m}"] = df[cs].mean(axis=1)
    df["folds_scored"] = df[[c for c in df.columns if c.endswith("_h3") and c.startswith("fold")]].notna().sum(axis=1)
    return df.sort_values(["folds_scored", "mean_h3", "mean_c1"], ascending=[False, False, False]).reset_index(drop=True)


def write_all_settings(choice, extra_cols=None):
    df = table(choice)
    if len(df):
        K.write_csv(df, f"all_settings_{choice}.csv")
    return df


def vectors_for(choice, cand, params_json):
    st = KT.load_scores(choice)
    out = {}
    for r in st.values():
        if r["cand"] == cand and r["params"] == params_json:
            out[r["fold"]] = KT.load_vectors(r["key"])
    return out


def halving(choice, cands, keep_top=10, stage1_fold="fold3", **common):
    """cands: list of dict(cand=..., params=..., colidx=..., fam=...). All on fold 3; the best `keep_top` (by h3, then c1) on the other folds."""
    res1 = []
    for c in cands:
        r = evaluate(choice, c["cand"], c["params"], c["colidx"], fam=c.get("fam", "xgb"), folds=(stage1_fold,), **{**common, **c.get("kw", {})})
        res1.append((c, r[stage1_fold]["h3"], r[stage1_fold]["c1"]))
    res1.sort(key=lambda x: (-x[1], -x[2]))
    top = [x[0] for x in res1[:keep_top]]
    others = [f for f in ("fold1", "fold2", "fold3") if f != stage1_fold]
    for c in top:
        evaluate(choice, c["cand"], c["params"], c["colidx"], fam=c.get("fam", "xgb"), folds=tuple(others), **{**common, **c.get("kw", {})})
    return top


_PAIR = {}


def pair():
    if "p" not in _PAIR:
        _PAIR["p"] = KT.Pair(worlds("base"))
    return _PAIR["p"]


def comparison(choice, cands, ref, measures=("h3", "h1", "c1", "c5")):
    """cands: {name: params_json}; per fold and pooled over the 3 folds, with the paired difference to `ref` (PC resamples). Vectors are those saved by evaluate()."""
    vec = {n: vectors_for(choice, n, pj) for n, pj in cands.items()}
    vec = {n: v for n, v in vec.items() if len(v) == 3}
    P = pair()
    rows = []
    for n, v in vec.items():
        r = {"candidate": n}
        for m in measures:
            for f in ("fold1", "fold2", "fold3"):
                r[f"{f}_{m}"] = float(v[f][m].sum())
            s, lo, hi = P.pooled(v, m)
            r[f"pooled_{m}"], r[f"pooled_{m}_lo"], r[f"pooled_{m}_hi"] = s, lo, hi
            if ref in vec and n != ref:
                d, dl, dh = P.diff(v, vec[ref], m)
                r[f"diff_{m}"], r[f"diff_{m}_lo"], r[f"diff_{m}_hi"] = d, dl, dh
        rows.append(r)
    return pd.DataFrame(rows)
