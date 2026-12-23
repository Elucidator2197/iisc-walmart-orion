"""M6, the full-fleet check, and the reproduction of the round-1 best setting inside the round-2 code.

M6: for the best setting of each arm (refitted on the training rows with the same seed, then scored on every eligible PC of every validation Saturday, about 290,000 PCs a Saturday) the fleet flag
curve is recomputed exactly: no healthy sample, no weights, the flag share of each Saturday is the share of that Saturday's eligible PCs. The calibration functions are those of the out-of-fold
step. Feature building is chunked by Saturday and by PCs; only the validation Saturdays are read.
"""

from __future__ import annotations

import json
from typing import Any, Dict

import numpy as np
import pandas as pd

from ew.frame_v3b import build as BD
from ew.frame_v3b import features as FE
from ew.frame_v3b import measures as MS
from ew.frame_v3b import models as MD
from ew.frame_v3b import rows as RW
from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK


def fleet_rows(gap: int) -> pd.DataFrame:
    """Every eligible PC of every validation Saturday as frame rows (weight 1), with the labels."""
    el = RW.load_eligible(gap)
    el = el[el["wk"].between(*ST.fv()["blocks"]["validation"]) & ~(el["any_excluded"] & ~el["case"])].copy()
    el["label"] = el["case"].astype(int)
    for i in range(len(ST.targets())):
        el[f"t{i}"] = el[f"t{i}"].astype(int)
    el["weight"] = 1.0
    el["week"] = el["wk"].map(ST.week_label)
    return el[["pc_key", "ref_day", "wk", "week", "days", "label"] + [f"t{i}" for i in range(len(ST.targets()))] + ["weight"]].sort_values(["ref_day", "pc_key"], kind="mergesort").reset_index(drop=True)


def fit_models(arm: str, algo: str, scaling: str, skey: str, gap: int, log=ST.log):
    """The 8 issue models of one setting fitted on the training rows of the arm (same code and seed as the contest's jobs)."""
    from ew.core import config
    seed = int(config.load_project_config()["seeds"][0])
    train = BD.load_block(gap, "train", arm, scaling)
    cols = MD.input_columns(train)
    setting = json.loads(skey)["setting"]
    models = []
    for i, issue in enumerate(ST.targets()):
        y = train[f"t{i}"].to_numpy(int)
        m = MD.build_pipeline(algo, {**setting, "issue": issue}, y, seed)
        m.fit(train[cols].to_numpy(np.float32), y)
        models.append(m)
        log(f"fleet check: fitted {arm} {algo} {issue}")
    return models, cols


def score_fleet(best: pd.DataFrame, gap: int, cals: Dict[Any, Any], log=ST.log) -> Dict[str, np.ndarray]:
    """Calibrated score matrices [fleet rows, 8] for the best setting of each arm (the arm's best algorithm by top-3 tickets named)."""
    rows = fleet_rows(gap)
    arm_best = best[best["is_best"]].sort_values(["arm", "cal_top3_named", "cal_top1_named"], ascending=[True, False, False]).drop_duplicates("arm")
    kept = BD.load_record(gap)["kept"]
    models = {}
    for r in arm_best.itertuples():
        models[r.arm] = (fit_models(r.arm, r.algo, r.scaling, r.skey, gap, log), r)
    out = {r.arm: np.full((len(rows), len(ST.targets())), np.nan, dtype=np.float32) for r in arm_best.itertuples()}
    P = ST.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = BD.connect()
    colsrc = BD.source_columns()
    caps = BD.top_process_caps(con)["caps"]
    builder = FE.Builder(con, colsrc, caps, RW.gap_dir(gap), gap)
    need_readings = [a for a in models if any(g in ST.GROUPS[a] for g in ("CORE", "EVENTS", "NEW"))]
    scalings = sorted({models[a][1].scaling for a in need_readings})
    for S, idx in rows.groupby("ref_day").groups.items():
        idx = np.asarray(idx)
        for c0 in range(0, len(idx), 40000):
            sel = idx[c0:c0 + 40000]
            sub = rows.loc[sel, ["pc_key", "ref_day"]].reset_index(drop=True)
            ST.check_disk(f"fleet {S}")
            feats = builder.build(sub, ("CORE", "EVENTS", "NEW"), variants=tuple(scalings), log=lambda *_: None) if need_readings else {}
            static = {"PROFILE": SC.profile(builder.con, sub, gap), "HISTORY": SC.history(sub, L)}
            static["PRESENCE"] = SC.presence(sub, gap, builder.con)
            nw_extra = SC.change_counts(sub, gap, builder.con)
            for arm, ((ms, cols), r) in models.items():
                parts = []
                for g in ST.GROUPS[arm]:
                    if g in ST.STATIC_GROUPS:
                        parts.append(static[g][[c for c in kept[g]]])
                    elif g == "NEW":
                        parts.append(pd.concat([feats[r.scaling]["NEW"], nw_extra], axis=1)[kept["NEW"]])
                    else:
                        parts.append(feats[r.scaling][g][kept[g]])
                X = pd.concat(parts, axis=1)[cols].to_numpy(np.float32)
                for i, m in enumerate(ms):
                    out[arm][sel, i] = m.predict_proba(X)[:, 1]
            log(f"fleet check {S}: scored {len(sel)} PCs")
    cal = {}
    for arm, (_, r) in models.items():
        cal[arm] = SG.apply_isotonic(cals[(arm, r.algo)]["isotonic"], out[arm].astype(float))
    return {"rows": rows, "cal": cal, "algo": {a: models[a][1].algo for a in models}, "L": L}


def run_m6(world, best: pd.DataFrame, cals: Dict[Any, Any], gap: int, log=ST.log) -> pd.DataFrame:
    """M6: the fleet flag curve at 1% and 5% from the exact fleet scores of each arm's best setting."""
    res = score_fleet(best, gap, cals, log)
    rows = res["rows"]
    open_f = SC.open_matrix(rows, res["L"])
    row_of = TK.attach_rows(world.t, rows)
    ctx = MS.Ctx(rows, world.t, row_of, open_f, rows[["pc_key", "ref_day"]], set(world.t.loc[world.ctx.bulk, "tk"]), world.ctx.follow, world.order)
    out = []
    for arm, S in res["cal"].items():
        for rank_name, vw in (("probability", None), ("value", world.mean_hours)):
            key, named = MS.flag_choice(ctx, S, vw)
            for share in (1.0, 5.0):
                out.append(MS.m1_row(ctx, f"{arm} {res['algo'][arm]}", key, named, share, {"arm": arm, "algo": res["algo"][arm], "ranking": rank_name, "check": "full fleet"}))
    return pd.DataFrame(out)
