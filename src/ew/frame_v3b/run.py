"""The stages of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits) that run jobs and the context every measure needs.

grid     every setting of the contest (3 algorithms x 4 settings x 8 issues) for every arm and scaling of the frame at gap 1, through the engine (resumable, one heavy job at a time)
select   per arm and algorithm the best setting and scaling by the validation top-3 tickets named correctly (raw scores, the issues a PC has open left out)
oof      for those settings the 5 out-of-fold calibration folds (two training weeks each, fitted on the other eight)
gap3     the same for gap 3, for the best setting of each arm only
Every stage prints what it did and stops if free disk is under 20 GB.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.contest.grid import expand_grid
from ew.core import config
from ew.frame_v3b import measures as MS
from ew.frame_v3b import rows as RW
from ew.frame_v3b import scoring as SG
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK
from ew.predictor.contests import make_runner

ALGOS = ["logistic_regression", "random_forest", "xgboost"]
ALGO_TITLE = {"logistic_regression": "logistic regression", "random_forest": "random forest", "xgboost": "XGBoost"}


def variants(gap: int, arm: Optional[str] = None) -> List[Dict[str, Any]]:
    out = []
    for a, spec in ST.fv()["arms"].items():
        if arm and a != arm:
            continue
        for sc in spec["scalings"]:
            out.append({"arm": a, "scaling": sc, "gap": int(gap)})
    return out


def get_runner(tag: str):
    return make_runner("frame_v3b", run_id=f"frame_v3b_{tag}_{time.strftime('%Y%m%d_%H%M%S')}")


def stage_grid(log=ST.log, arms: Optional[List[str]] = None, gap: Optional[int] = None) -> Dict[str, Any]:
    """Every Tier-1 setting x issue for every variant of the arms at the gap; jobs with an ok row are skipped."""
    gap = int(ST.fv()["gap_days"]) if gap is None else int(gap)
    runner = get_runner("grid")
    settings = [s for s in expand_grid(config.load_contest_config("frame_v3b")) if s.tier <= 1]
    order = {"xgboost": 0, "random_forest": 1, "logistic_regression": 2}
    settings = sorted(settings, key=lambda s: order[s.candidate_name])
    total: Dict[str, Any] = {}
    for v in variants(gap):
        if arms and v["arm"] not in arms:
            continue
        ST.check_disk(f"grid {v}")
        log(f"grid {v}: {len(settings)} jobs")
        stats = runner.run_jobs(settings, "dev", 1, variant=v)
        total[json.dumps(v)] = stats
        log(f"grid {v}: {stats}")
        if stats["stopped"]:
            ST.stop(f"the runner stopped: {runner.stop_reason}")
    runner.store.compact()
    return total


# ------------------------------------------------------------------------------------------------ the validation world
class World:
    """Rows, tickets, long ticket table and the context of one gap (built once)."""

    def __init__(self, gap: int):
        self.gap = gap
        self.P = ST.load_population()
        forever = SC.open_forever(self.P)
        self.L = SC.long_tickets(self.P, forever)
        self.order = TK.train_order(self.P)
        self.rows_v = RW.load_rows(gap, "validation").reset_index(drop=True)
        self.rows_t = RW.load_rows(gap, "train").reset_index(drop=True)
        self.t = TK.block_tickets(self.P, "validation", self.order)
        self.t["res_hours"] = self.t["res_hours"].astype(float)
        row_of = TK.attach_rows(self.t, self.rows_v)
        self.open_v = SC.open_matrix(self.rows_v, self.L)
        el = RW.load_eligible(gap)
        el = el[el["wk"].between(*ST.fv()["blocks"]["validation"]) & ~(el["any_excluded"] & ~el["case"])]           # the PCs that are neither case nor healthy (only an excluded device issue) are not in the fleet of the measures
        follow = TK.follow_up(self.t, self.L)
        self.ctx = MS.Ctx(self.rows_v, self.t, row_of, self.open_v, el, TK.bulk_closed(self.P), follow, self.order)
        tr = TK.block_tickets(self.P, "train", self.order)
        self.mean_hours = np.array([float(np.nanmean(tr.loc[tr[f"t{i}"].astype(bool), "res_hours"])) for i in range(len(ST.targets()))])


# ------------------------------------------------------------------------------------------------ selection
def skey_text(skey: str) -> str:
    s = json.loads(skey)["setting"]
    return ", ".join(f"{k}={v}" for k, v in sorted(s.items()) if k not in ("class_weight", "penalty", "max_features", "subsample", "min_child_weight"))


def select_best(world: World, gap: int, log=ST.log) -> pd.DataFrame:
    """Screening of every (arm, algorithm, setting, scaling) with all 8 issue jobs: the validation top-3 and top-1 tickets named correctly on the RAW scores (shown, not used: class-balanced raw
    probabilities are not comparable across issues) and the mean ROC-AUC over the 8 issues (calibration-free). Per (arm, algorithm) the 3 best candidates by mean ROC-AUC are `screened` (all 4 for the
    arms with one scaling) and get the out-of-fold folds; the best setting is then chosen among them by the CALIBRATED top-3 tickets named (final_select)."""
    jobs = SG.stored_jobs()
    jobs = jobs[(jobs["gap"] == gap) & (jobs["fold"] == "2026-W32_W36")]
    rows = []
    ctx = world.ctx
    for (arm, sc, skey), g in jobs.groupby(["arm", "scaling", "skey"]):
        if g["issue"].nunique() < len(ST.targets()):
            continue
        S = SG.matrix(jobs, world.rows_v, "2026-W32_W36", arm, sc, gap, skey)
        if np.isnan(S).any():
            continue
        h3, h1 = MS.hits(ctx, MS.rank_rows(S, world.open_v))
        cand = json.loads(skey)["candidate"]
        rows.append({"arm": arm, "algo": cand, "scaling": sc, "skey": skey, "setting": skey_text(skey), "raw_top3_named": int(h3.sum()), "raw_top1_named": int(h1.sum()),
                     "scorable_tickets": int(ctx.has_row.sum()), "mean_roc_auc_over_issues": float(g["metrics_json"].map(lambda x: json.loads(x)["roc_auc"]).mean())})
    d = pd.DataFrame(rows)
    if d.empty:
        return d
    d = d.sort_values(["arm", "algo", "mean_roc_auc_over_issues"], ascending=[True, True, False]).reset_index(drop=True)
    d["auc_rank"] = d.groupby(["arm", "algo"]).cumcount() + 1
    keep = d["arm"].map(lambda a: 4 if len(ST.fv()["arms"][a]["scalings"]) == 1 else 3)
    d["screened"] = d["auc_rank"] <= keep
    return d


def final_select(world: World, sel: pd.DataFrame, gap: int, log=ST.log) -> pd.DataFrame:
    """For the screened candidates: the CALIBRATED validation top-3 and top-1 tickets named (isotonic fitted on their out-of-fold predictions); the best of each (arm, algorithm) is the one with the
    most top-3 tickets named, then the most top-1, then the highest mean ROC-AUC."""
    jobs = SG.stored_jobs()
    jobs = jobs[jobs["gap"] == gap]
    sel = sel.copy()
    sel["cal_top3_named"], sel["cal_top1_named"] = np.nan, np.nan
    for i, r in sel[sel["screened"]].iterrows():
        raw = SG.matrix(jobs, world.rows_v, "2026-W32_W36", r["arm"], r["scaling"], gap, r["skey"])
        oof = SG.oof_matrix(jobs, world.rows_t, r["arm"], r["scaling"], gap, r["skey"])
        cal = SG.apply_isotonic(SG.fit_isotonic(oof, world.rows_t), raw)
        h3, h1 = MS.hits(world.ctx, MS.rank_rows(cal, world.open_v))
        sel.loc[i, ["cal_top3_named", "cal_top1_named"]] = [int(h3.sum()), int(h1.sum())]
    sc = sel[sel["screened"]].sort_values(["arm", "algo", "cal_top3_named", "cal_top1_named", "mean_roc_auc_over_issues"], ascending=[True, True, False, False, False])
    sel["is_best"] = False
    sel.loc[sc.drop_duplicates(["arm", "algo"]).index, "is_best"] = True
    return sel


# ------------------------------------------------------------------------------------------------ out-of-fold folds and gap 3
def _setting_objs(skey: str) -> List[Any]:
    cfg = config.load_contest_config("frame_v3b")
    want = json.loads(skey)
    out = []
    for s in expand_grid(cfg):
        if s.candidate_name == want["candidate"] and {k: v for k, v in s.params.items() if k != "issue"} == want["setting"]:
            out.append(s)
    return out


def stage_oof(best: pd.DataFrame, gap: int, log=ST.log) -> Dict[str, Any]:
    """The 5 out-of-fold folds of the best setting of every (arm, algorithm)."""
    runner = get_runner(f"oof_gap{gap}")
    folds = list(ST.fv()["oof_folds"])
    total = {}
    for r in best[best["screened"]].itertuples():
        ST.check_disk(f"oof {r.arm} {r.algo}")
        v = {"arm": r.arm, "scaling": r.scaling, "gap": int(gap)}
        st = runner.run_jobs(_setting_objs(r.skey), "dev", 1, variant=v, folds=folds)
        total[f"{r.arm}|{r.algo}"] = st
        log(f"oof gap {gap} {r.arm} {r.algo} {r.setting}: {st}")
        if st["stopped"]:
            ST.stop(f"the runner stopped: {runner.stop_reason}")
    runner.store.compact()
    return total


def stage_gap3(best: pd.DataFrame, log=ST.log) -> Dict[str, Any]:
    """Gap 3 for the best setting of each arm (the best algorithm of the arm by top-3 tickets named): the 8 issue jobs and the 5 calibration folds."""
    runner = get_runner("gap3")
    arm_best = best[best["is_best"]].sort_values(["arm", "cal_top3_named", "cal_top1_named"], ascending=[True, False, False]).drop_duplicates("arm")
    out = {}
    for r in arm_best.itertuples():
        ST.check_disk(f"gap3 {r.arm}")
        v = {"arm": r.arm, "scaling": r.scaling, "gap": 3}
        objs = _setting_objs(r.skey)
        st1 = runner.run_jobs(objs, "dev", 1, variant=v)
        st2 = runner.run_jobs(objs, "dev", 1, variant=v, folds=list(ST.fv()["oof_folds"]))
        out[r.arm] = {"fit": st1, "oof": st2, "algo": r.algo, "setting": r.setting, "scaling": r.scaling}
        log(f"gap3 {r.arm} {r.algo} {r.setting} {r.scaling}: {st1} {st2}")
    runner.store.compact()
    return out


def calibrated(world: World, best: pd.DataFrame, gap: int) -> Dict[Tuple[str, str], Dict[str, Any]]:
    """For the best setting of every (arm, algorithm): the raw and the isotonic-calibrated validation scores and the isotonic functions."""
    jobs = SG.stored_jobs()
    jobs = jobs[jobs["gap"] == gap]
    out = {}
    for r in best[best["is_best"]].itertuples():
        raw = SG.matrix(jobs, world.rows_v, "2026-W32_W36", r.arm, r.scaling, gap, r.skey)
        oof = SG.oof_matrix(jobs, world.rows_t, r.arm, r.scaling, gap, r.skey)
        cals = SG.fit_isotonic(oof, world.rows_t)
        out[(r.arm, r.algo)] = {"raw": raw, "cal": SG.apply_isotonic(cals, raw), "oof": oof, "isotonic": cals, "setting": r.setting, "scaling": r.scaling, "skey": r.skey}
    return out
