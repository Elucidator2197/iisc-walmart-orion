"""allpc_v1 arms: P0 = BASE (Windows only), P1 = all PCs (Windows + Macs), P2 = P1 + virtual machines. One model per issue (the step-16 XGBoost setting) on the rows of ALL the arm's PCs, calibrated (isotonic on W28-W31) on
all of them together, ONE weekly list ranking all the arm's PCs by calibrated chance with the per-issue budgets of 21b (budgets as a share of ALL eligible PCs of the arm). No platform split or quota.
Inputs: the unified layout of `allpc_frame` (the 924 Windows inputs, two PC-type flags, the Mac-only inputs); an input a PC type does not produce is missing. The inputs that are structurally missing for one PC type
(missing in 90% or more of its training rows while another type has them) are left to XGBoost as missing; the median imputer fills the rest (as BASE does).
Seeds: 0 for every arm; seeds 1-4 for P0 (the cached fits of step 22b) and P1 (to show the seed spread).
Also reported: the list at the SAME ALERT COUNT as P0 (budgets as a share of the eligible Windows PCs), because a share of all PCs spends more alerts than P0 when Macs are added.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew.compare_v1 import maint as MT
from ew.improve import lists as LS
from ew.improve import pipeline as PI
from ew.improve.i8_mac import allpc_frame as AF
from ew.improve.i8_mac import allpc_settings as A
from ew.improve.i8_mac import allpc_world as AW
from ew.improve.i8_mac import models as MD
from ew.improve_v1 import core as C

ARMS = {"P0": ["windows"], "P1": ["windows", "mac"], "P2": ["windows", "mac", "vm"]}
ARM_TITLE = {"P0": "P0 = BASE (Windows only)", "P1": "P1 = all PCs (Windows + Macs)", "P2": "P2 = P1 + virtual machines"}
_WORLD: Dict[str, AW.AllWorld] = {}


def world(arm: str) -> AW.AllWorld:
    if arm not in _WORLD:
        _WORLD[arm] = AW.AllWorld(ARMS[arm])
    return _WORLD[arm]


def stacked(arm: str, block: str) -> pd.DataFrame:
    U = AF.ucols()
    parts = [AF.load_unified(p, block)[AW.KEYS + U["all"]] for p in ARMS[arm]]
    return pd.concat(parts, ignore_index=True)


def native_columns(arm: str) -> List[int]:
    U = AF.ucols()
    cols = U["all"]
    share = []
    for p in ARMS[arm]:
        x = AF.load_unified(p, "train")[cols]
        share.append(x.isna().mean().to_numpy())
    S_ = np.vstack(share)
    return [j for j in range(len(cols)) if S_[:, j].max() >= 0.9 and S_[:, j].min() < 0.9] if len(share) > 1 else []


def get_scores(arm: str, seed: int, log=A.log):
    """(raw validation chances, out-of-fold training chances) of the arm and seed."""
    if arm == "P0":
        b = C.base()
        if seed == 0:
            return b.base_raw, b.base_oof
        raw, oof, _ = PI.fit_scores(b.tr, b.va, b.cols, seed, log=log)
        return raw, oof
    U = AF.ucols()
    tr, va = stacked(arm, "train"), stacked(arm, "validation")
    native = native_columns(arm)
    log(f"{arm} seed {seed}: {len(tr):,} training rows, {len(U['all'])} inputs, {len(native)} left to XGBoost as missing")
    raw, oof, fs = MD.fit_scores(tr, va, U["all"], seed=seed, issues=list(range(A.K)), native=native, tag=f"allpc_{arm}", log=log)
    return raw, oof


def run_arm(arm: str, seed: int, log=A.log) -> Dict[str, Any]:
    d = A.sub("runs", f"{arm}_s{seed}")
    if (d / "result.json").exists():
        return json.loads((d / "result.json").read_text())
    t0 = time.time()
    W = world(arm)
    raw, oof = get_scores(arm, seed, log)
    cal = MT.apply_cal(MT.calibrate(oof, W.rows_t, A.CAL_WEEKS), raw)
    sh = W.shares(W.rows_t, oof, "all")
    sh_eq = W.shares(W.rows_t, oof, "windows")
    lists = W.lists(cal, sh, "all")
    lists_eq = W.lists(cal, sh_eq, "windows")
    fleet = W.lw.fleet_vectors(cal)
    np.savez_compressed(d / "vectors.npz", **{f"main_{k}": v for k, v in lists.items()}, **{f"eq_{k}": v for k, v in lists_eq.items()}, **{f"fleet_{k}": v for k, v in fleet.items()})
    np.save(d / "cal.npy", cal.astype(np.float32))
    np.save(d / "raw.npy", raw.astype(np.float32))
    (d / "shares.json").write_text(json.dumps({"all": {str(k): [float(x) for x in v] for k, v in sh.items()}, "windows": {str(k): [float(x) for x in v] for k, v in sh_eq.items()}}))
    base = PI.base_ref()
    res: Dict[str, Any] = {"arm": arm, "seed": seed}
    sc_all = W.mask(None)
    sc_win = W.mask("windows")
    zero = {k: np.zeros(len(W.t)) for k in LS.VEC}
    ref_main = {k: np.asarray(v) for k, v in base["lists"].items()}
    for lab, vec in (("main", lists), ("eq", lists_eq), ("fleet", fleet)):
        res[f"all_{lab}"] = {k: v for k, v in W.summary(vec, sc_all).items()}
        for p in AW.PLAT_NAME:
            if p in W.platforms:
                res[f"{p}_{lab}"] = W.summary(vec, W.mask(p))
    res["windows_vs_P0_main"] = W.paired(lists, ref_main, sc_win)
    res["windows_vs_P0_eq"] = W.paired(lists_eq, ref_main, sc_win)
    res["windows_vs_P0_fleet"] = W.paired(fleet, {k: np.asarray(v) for k, v in base["fleet"].items()}, sc_win)
    res["all_vs_P0_main"] = W.paired(lists, ref_main, sc_all)
    res["all_vs_P0_eq"] = W.paired(lists_eq, ref_main, sc_all)
    pi_rows, au_rows = [], []
    for p in [None] + [q for q in AW.PLAT_NAME if q in W.platforms]:
        pi_rows.append(W.per_issue(lists, p))
        au_rows.append(W.auc_ap(raw, p))
    pd.concat(pi_rows).to_csv(d / "per_issue.csv", index=False)
    pd.concat(au_rows).to_csv(d / "auc_ap.csv", index=False)
    res["n_train_rows"], res["n_validation_rows"] = int(len(W.rows_t)), int(len(W.rows_v))
    res["seconds"] = time.time() - t0
    (d / "result.json").write_text(json.dumps(res, indent=1, default=float))
    m, v = res["all_main"], res["windows_vs_P0_main"]
    log(f"{arm} seed {seed}: all-PC top 3 {m['h3_tickets']:.0f}, 1% {m['c1_tickets']:.0f}, 5% {m['c5_tickets']:.0f} of {m['scorable_tickets']}; Windows vs P0: "
        + ", ".join(f"{k} {v[f'{k}_tickets_diff']:+.0f} [{v[f'{k}_tickets_diff_lo']:+.0f}, {v[f'{k}_tickets_diff_hi']:+.0f}]" for k in ("h3", "c1", "c5")) + f"; {res['seconds']:.0f} s")
    return res


def check_p0(log=A.log) -> Dict[str, Any]:
    """P0 in the all-PC machinery equals BASE's vectors (the world builder and the list code are the same as BASE's)."""
    p = A.report_dir() / "check_p0_reproduces_base.json"
    if p.exists():
        return json.loads(p.read_text())
    W = world("P0")
    base = PI.base_ref()
    d = A.sub("runs", "P0_s0")
    z = np.load(d / "vectors.npz")
    diffs = {k: float(np.abs(z[f"main_{k}"] - np.asarray(base["lists"][k])).max()) for k in LS.VEC}
    out = {"max_abs_difference_main_list_vectors": diffs, "all_zero": bool(all(v == 0 for v in diffs.values())), "scorable_tickets": int(W.scorable.sum())}
    p.write_text(json.dumps(out, indent=1))
    log(f"P0 in the all-PC machinery against BASE: {out}")
    return out


def main(argv: List[str], log=A.log):
    A.check_disk("allpc")
    plan = []
    if not argv or argv[0] == "all":
        plan = [("P0", s) for s in range(5)] + [("P1", 0), ("P2", 0)] + [("P1", s) for s in range(1, 5)]
    else:
        arm = argv[0]
        seeds = [int(x) for x in argv[1:]] or [0]
        plan = [(arm, s) for s in seeds]
    for arm, s in plan:
        run_arm(arm, s, log)
        if arm == "P0" and s == 0:
            check_p0(log)
