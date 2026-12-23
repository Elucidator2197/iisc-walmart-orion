"""Seeds and 5-seed averages on validation for the current choice and the best 2 challengers of a model part; the noise band; the decision rule. Seeds 1-4 need only the two folds that cover the
calibration weeks (W28-W31) and the full fit."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.algo_wide_v1 import decide as DC
from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import grids as G
from ew.algo_wide_v1 import measure as M
from ew.algo_wide_v1 import settings as S

SEEDS = [0, 1, 2, 3, 4]


def seed_run(part: str, arch: str, fam: str, cid: str, setting: Dict[str, Any], tag: str, ref: Dict[str, np.ndarray], log=S.log) -> Dict[str, Any]:
    E = EN.engine(arch)
    raws, oofs, res = [], [], {}
    E.run_tasks(part, fam, [(cid, setting)], ["f3", "f4", "full"], seed=0)
    for s in SEEDS:
        if s:
            E.run_tasks(part, fam, [(cid, setting)], ["f3", "f4", "full"], seed=s)
        raw = E.valid_raw(part, fam, cid, s)
        oof = E.oof(part, fam, cid, [3, 4], s)
        cal = E.calibrate(oof, raw)
        res[f"s{s}"] = E.measure_valid(f"{part}_{arch}_{tag}_s{s}", cal, raw, ref)
        raws.append(raw)
        oofs.append(oof)
        log(f"  {part} {arch} {tag} seed {s}: top-3 {res[f's{s}']['h3_tickets']:.0f}, 1% list {res[f's{s}']['c1_tickets']:.0f}")
    raw = np.mean(raws, axis=0)
    oof = np.nanmean(np.stack(oofs), axis=0)
    cal = E.calibrate(oof, raw)
    res["avg5"] = E.measure_valid(f"{part}_{arch}_{tag}_avg5", cal, raw, ref)
    log(f"  {part} {arch} {tag} 5-seed average: top-3 {res['avg5']['h3_tickets']:.0f}, 1% list {res['avg5']['c1_tickets']:.0f}")
    return res


def finish_part(part: str, arch: str, ref: Dict[str, np.ndarray], log=S.log) -> Dict[str, Any]:
    st = EN.Store(part, arch, "_final")
    fams = {f: EN.Store(part, arch, f, "_records").get("family") for f in G.ORDER if EN.Store(part, arch, f, "_records").has("family")}
    fkey = "final_" + "-".join(sorted(fams))
    if st.has(fkey):
        return st.get(fkey)
    chosen = {f: r for f, r in fams.items()}
    cur_rec = fams["XGB"]["candidates"]["cur"]
    ranked = sorted(((f, r["chosen"], r["candidates"][r["chosen"]]["cv_top3"]) for f, r in fams.items() if not (f == "XGB" and r["chosen"] == "cur")), key=lambda x: -x[2])
    chal = ranked[:2]
    log(f"{part} {arch}: seeds for the current XGBoost and the challengers {[(f, c) for f, c, _ in chal]}")
    out: Dict[str, Any] = {"current": seed_run(part, arch, "XGB", "cur", cur_rec["setting"], "XGB_cur", ref, log), "challengers": {}}
    cur_s = [out["current"][f"s{s}"] for s in SEEDS]
    lo = min(r["h3_tickets"] for r in cur_s)                 # 21-W-SMART: the 5-seed step only for a challenger whose seed-0 top 3 is inside or above the current choice's seed range
    for f, cid, _ in chal:
        s0 = fams[f]["validation"]["h3_tickets"] if fams[f]["chosen"] == cid else None
        if s0 is not None and s0 < lo:
            out["challengers"][f"{f}_{cid}"] = {"skipped": "below the seed range on seed 0", "seed0_top3": s0, "range_min": lo}
            log(f"  {part} {arch} {f}_{cid}: seed 0 top-3 {s0:.0f} is below the current seed range (min {lo:.0f}); seeds skipped")
            continue
        out["challengers"][f"{f}_{cid}"] = seed_run(part, arch, f, cid, fams[f]["candidates"][cid]["setting"], f"{f}_{cid}", ref, log)
    out["noise_band_A"] = DC.band([r["h3_tickets"] for r in cur_s])
    out["noise_band_B"] = DC.band([r["c1_tickets"] for r in cur_s])
    out["families"] = sorted(fams)
    st.put(fkey, out)
    st.put("final", out)
    return out


def decision(part: str, arch: str, ref: Dict[str, np.ndarray], main: str = "A", log=S.log) -> pd.DataFrame:
    """The rule on every validated candidate: each family's chosen setting (seed 0), the challengers' seeds and the 5-seed averages."""
    fin = EN.Store(part, arch, "_final").get("final")
    cands: Dict[str, Dict[str, np.ndarray]] = {}
    S_dir = S.sub("val")
    for f in G.ORDER:
        st = EN.Store(part, arch, f, "_records")
        if st.has("family"):
            r = st.get("family")
            cands[f"{f}:{r['chosen']}"] = M.load_vec(S_dir / f"{part}_{arch}_{f}_{r['chosen']}_s0.npz")
    for tag, res in [("XGB_cur", fin["current"])] + [(t, r) for t, r in fin["challengers"].items() if "skipped" not in r]:
        for k in ("s1", "s2", "s3", "s4", "avg5"):
            cands[f"{tag}:{k}"] = M.load_vec(S_dir / f"{part}_{arch}_{tag}_{k}.npz")
    if arch in ("direct", "mixed"):                          # the owner's rule (4 Nov): logistic regression enters with its step-21 result (8-setting search), labelled as such
        lr = step21_lr(arch)
        if lr is not None:
            cands["LR_step21 (compare_v1, 8 settings, not rerun):" + lr[0]] = lr[1]
    rows = []
    for name, v in cands.items():
        pr = M.paired(v, ref)
        sm = M.summary(v)
        rows.append({"name": name, "A_tickets": sm["h3_tickets"], "A_hours": sm["h3_hours"], "B_tickets": sm["c1_tickets"], "B_hours": sm["c1_hours"],
                     "A_diff": pr["h3_tickets_diff"], "A_lo": pr["h3_tickets_diff_lo"], "A_hi": pr["h3_tickets_diff_hi"], "B_diff": pr["c1_tickets_diff"], "B_lo": pr["c1_tickets_diff_lo"], "B_hi": pr["c1_tickets_diff_hi"]})
    guard = "B" if main == "A" else "A"
    df = DC.apply(rows, main, guard, fin["noise_band_" + main], ["B", "A"] if main == "A" else [main])
    df.to_csv(S.report_dir() / f"decision_{part}_{arch}.csv", index=False)
    return df


def mixed_ref() -> Dict[str, np.ndarray]:
    """Vectors of the current fusion choice (mixed_v2 F3, XGBoost, registered scores, isotonic on W28-W31)."""
    from ew.algo_wide_v1 import measure
    from ew.compare_v1 import maint as MT
    from ew.direct import registry as RG
    from ew.improve_v1 import core as IC
    b = IC.base()
    r = RG.read_index()
    run = r[(r["experiment"] == "mixed_v2_F3") & (r["status"] == "ok")].sort_values("date").iloc[-1]["run_id"]
    sv = pd.read_parquet(RG.runs_root() / run / "scores_validation.parquet")
    so = pd.read_parquet(RG.runs_root() / run / "scores_oof.parquet")
    assert (sv["pc_key"].to_numpy() == b.va["pc_key"].to_numpy()).all() and (so["pc_key"].to_numpy() == b.tr["pc_key"].to_numpy()).all()
    raw = sv[[f"raw_{i}" for i in range(S.K)]].to_numpy(float)
    oof = so[[f"oof_{i}" for i in range(S.K)]].to_numpy(float)
    cal = MT.apply_cal(MT.calibrate(oof, b.tr, S.CAL_WEEKS), raw)
    return measure.vectors(cal)


def step21_lr(arch: str = "direct"):
    """The step-21 logistic regression (direct): chosen setting of the 8-setting search on the training weeks, its saved validation scores (isotonic W28-W31), as measure vectors."""
    import glob
    best = None
    for f in glob.glob(f"results/compare_v1/store/clf/{arch}/LR/*.json"):
        r = json.load(open(f))
        if best is None or r["cv"]["cv_top3_tickets"] > best[1]["cv"]["cv_top3_tickets"]:
            best = (Path(f).stem, r)
    if best is None:
        return None
    p = Path(f"results/compare_v1/clf/{arch}/LR") / best[0] / "valid_cal.npy"
    if not p.exists():
        return None
    return best[0], M.vectors(np.load(p).astype(float))
