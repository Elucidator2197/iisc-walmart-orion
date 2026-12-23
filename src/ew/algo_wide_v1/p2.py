"""Part 2 extra: the three fusion input sets F1 (12 family scores), F2 (+ profile), F3 (+ ticket history) with the best fusion setting of part 2 (the family winner with the highest cross-validation score)."""

from __future__ import annotations

import numpy as np

from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import grids as G
from ew.algo_wide_v1 import seeds as SE
from ew.algo_wide_v1 import settings as S


def run_sets(log=S.log):
    st = EN.Store("p2", "mixed", "_sets")
    if st.has("sets"):
        return st.get("sets")
    fams = {f: EN.Store("p2", "mixed", f, "_records").get("family") for f in G.ORDER if EN.Store("p2", "mixed", f, "_records").has("family")}
    f, r = max(fams.items(), key=lambda kv: kv[1]["candidates"][kv[1]["chosen"]]["cv_top3"])
    cid, setting = r["chosen"], r["chosen_setting"]
    ref = SE.mixed_ref()
    out = {"best_setting": {"family": f, "id": cid, "setting": setting}}
    for arch, name in (("mixedF1", "F1"), ("mixedF2", "F2")):
        E = EN.engine(arch)
        E.run_tasks("p2sets", f, [(cid, setting)], [f"f{k}" for k in range(5)] + ["full"])
        oof = E.oof("p2sets", f, cid, range(5))
        cv = E.cv(oof, range(5))
        cal = E.calibrate(oof, E.valid_raw("p2sets", f, cid))
        out[name] = {"cv": cv, "validation": E.measure_valid(f"p2sets_{name}_{f}_{cid}", cal, None, ref)}
        log(f"  p2 {name}: cv top-3 {cv['top3']}, validation top-3 {out[name]['validation']['h3_tickets']:.0f}")
    out["F3"] = {"cv": {"top3": r["candidates"][cid]["cv_top3"]}, "validation": r["validation"] if r["chosen"] == cid else None}
    st.put("sets", out)
    return out
