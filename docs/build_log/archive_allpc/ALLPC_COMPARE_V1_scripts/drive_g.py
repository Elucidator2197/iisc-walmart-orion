"""allpc_compare_v1 driver G: C8 seed averaging for the best 2 classifiers of C7 (pooled top-3 tickets over the 3 folds among the complete candidates of C07_final and the built XGBoost).
Each: 1 seed (seed 0) against the average of the calibrated chances of 5 seeds (0-4). Store C08_seeds."""
import json, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import numpy as np
import kit as KT, runner as R, common2 as K, structs as S

META = {"fam", "ratio", "wmode", "cal_weeks", "frame", "seed", "extend", "extra"}
F = KT.frame("base"); W = R.worlds("base"); A4 = KT.input_set(F, "A4")
REFKEYS = {r["key"] for r in KT.load_scores("C00_ref").values()}
cands = {}
for store in ("C07_final", "C00_ref"):
    for r in KT.load_scores(store).values():
        p = json.loads(r["params"])
        if store == "C07_final" and p.get("seed", 0) != 0: continue
        if store == "C00_ref" and p.get("seed", 0) != 0: continue
        cands.setdefault((r["cand"], r["params"]), {})[r["fold"]] = r
tot = [(sum(d[f]["h3"] for f in d), sum(d[f]["c1"] for f in d), k) for k, d in cands.items() if len(d) == 3]
tot.sort(key=lambda x: (-x[0], -x[1]))
top, seen = [], set()
for h, c, (name, pj) in tot:
    p = json.loads(pj)
    if p["fam"] in seen: continue                      # the best setting of each of the 2 best classifiers (families)
    seen.add(p["fam"]); top.append((name, p))
    if len(top) == 2: break
K.log("C8 classifiers: " + "; ".join(f"{n} ({p['fam']})" for n, p in top))
for name, p in top:
    prm = {k: v for k, v in p.items() if k not in META}
    nm = f"{p['fam']}: {name}"
    for s in range(5):
        R.evaluate("C08_seeds", nm, prm, A4, fam=p["fam"], seed=s, keep=True)
    st = KT.load_scores("C08_seeds")
    for fold in ("fold1", "fold2", "fold3"):
        key5 = KT.setting_key("C08_seeds", nm + " (5-seed average)", {"p": prm}, fold, 0)
        if key5 in st: continue
        cals = []
        for s in range(5):
            k = KT.setting_key("C08_seeds", nm, {"p": dict(prm), "fam": p["fam"], "ratio": KT.TRAIN_RATIO, "w": None, "cal": 4, "frame": "base", "x": None, "ncol": len(A4)}, fold, s)
            cals.append(np.load(KT.VEC / f"{k}_cal.npy"))
        cal = np.nanmean(np.stack(cals), axis=0)
        S.record("C08_seeds", nm + " (5-seed average)", {"p": prm, "seeds": 5}, fold, W[fold].vectors(cal), W[fold], 0.0, len(A4), 0)
for f in KT.VEC.glob("*_cal.npy"):                      # per-seed chances are not needed once the 5-seed averages are scored (the reference's own are removed by drive C)
    if f.stem[:-4] not in REFKEYS: f.unlink()
K.clean_tmp()
K.log("driver G done")
