"""allpc_compare_v1 driver B: C7 classifier search. Per family: N settings screened on fold 3 (healthy ratio 10, calibration on the last 2 training weeks: a cheaper protocol used for screening only), the best
FINALISTS re-run on all 3 folds under the standard protocol (ratio 20, calibration on the last 4 weeks); the built XGBoost is candidate 0 of its family and is also a finalist."""
import sys, json
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import kit as KT, runner as R, common2 as K, grids as G

fams = sys.argv[1:] or ["xgb", "lgbm", "cat", "rf", "lr", "mlp"]
NSET = 16
FINAL = 3
F = KT.frame("base")
A4 = KT.input_set(F, "A4")
for fam in fams:
    settings, total = G.sample(fam, NSET)
    K.log(f"C7 {fam}: {len(settings)} of {total} allowed grid combinations; caps: {G.CAPS.get(fam)}")
    scr = []
    for j, p in enumerate(settings):
        name = f"{fam} #{j}"
        r = R.evaluate("C07_screen", name, p, A4, fam=fam, ratio=10, cal_weeks=2, folds=("fold3",))
        scr.append((name, p, r["fold3"]["h3"], r["fold3"]["c1"]))
    scr.sort(key=lambda x: (-x[2], -x[3]))
    top = scr[:FINAL]
    if fam == "xgb":                                   # the built setting is always a finalist (it is the reference; its standard run is C00_ref)
        pass
    for name, p, _, _ in top:
        R.evaluate("C07_final", name, p, A4, fam=fam)
    json.dump([(n, p, h, c) for n, p, h, c in scr], open(K.RES / f"c7_screen_{fam}.json", "w"), default=str)
K.log("driver B done: " + " ".join(fams))
