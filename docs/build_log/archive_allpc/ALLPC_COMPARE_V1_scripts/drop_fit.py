"""allpc_drop_v1 step 2: fits the four versions on the three checks (at most 4 workers, free-disk floor 12 GB) and KEEPS the calibrated per-issue scores in results/allpc_drop_v1/scores/<V>_<fold>.npz
(cal, raw, oof, oof_cal, tr, ck). V4 first: it must reproduce the current choice (3,307 of 4,650 in the top 3, within 20) or the run stops. Resumable (a saved fold is skipped).
Run: .venv/bin/python -I docs/build_log/ALLPC_COMPARE_V1_scripts/drop_fit.py [V4 V1 V3 V2]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import drop_common as D
import kit as KT
import common2 as K

REF_H3 = 3307
REF_SCORABLE = 4650


def run(v, F):
    Fv, active = D.version_frame(F, v)
    if v == "V4":                                          # the rebuilt labels, open mask and history inputs must be the stored ones
        assert (Fv.Y == F.Y).all(), "V4 labels differ from the frame"
        assert (Fv.open == F.open).all(), "V4 open mask differs"
        pos, hist = Fv._hist
        assert np.allclose(hist, F.X[:, pos], equal_nan=True), "V4 history inputs differ"
        K.log("V4: rebuilt labels, open mask and history inputs equal the stored ones")
    A4 = KT.input_set(F, "A4")
    W = {}
    tot = 0.0
    scorable = 0
    for fold, (tr, ck) in KT.FOLDS.items():
        path = D.SCORES / f"{v}_{fold}.npz"
        K.guard(f"{v} {fold}")
        if not path.exists():
            r = KT.fold_fit(Fv, fold, A4, "xgb", {}, 0, KT.TRAIN_RATIO, None, 4, nproc=D.NPROC, issues=active)
            np.savez_compressed(path, cal=r["cal"], raw=r["raw"], oof=r["oof"], oof_cal=r["oof_cal"], tr=r["tr"], ck=r["ck"])
            K.log(f"{v} {fold}: fitted {len(active)} issues, {r['fit_seconds']:.0f} s cpu, {r['wall_seconds']:.0f} s wall")
        z = np.load(path)
        w = KT.World(Fv, z["ck"], ck[0], ck[1])
        vec = w.vectors(z["cal"])
        s = KT.summarize(vec, w)
        tot += s["h3"]; scorable += s["scorable"]
        K.log(f"{v} {fold}: top 3 {s['h3']:.0f} of {s['scorable']} scored, top 1 {s['h1']:.0f}, 1% {s['c1']:.1f}, 5% {s['c5']:.1f}")
    K.log(f"{v}: top 3 {tot:.0f} of {scorable}")
    if v == "V4":
        if abs(tot - REF_H3) > 20 or scorable != REF_SCORABLE:
            K.log(f"STOP: V4 gives {tot:.0f} of {scorable}, the current choice gave {REF_H3} of {REF_SCORABLE}")
            raise SystemExit(4)
    np.save(D.DATA / f"{v}_Y.npy", Fv.Y)
    np.save(D.DATA / f"{v}_open.npy", Fv.open)
    Fv.tick.to_parquet(D.DATA / f"{v}_tick.parquet", index=False)
    del Fv


def main():
    F = KT.frame("base")
    for v in (sys.argv[1:] or ["V4", "V1", "V3", "V2"]):
        run(v, F)
    K.log("drop_fit done")


if __name__ == "__main__":
    main()
