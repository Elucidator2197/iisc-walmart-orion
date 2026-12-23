"""The named variants of improve_v1 that need no new data: each is BASE (direct A4) with one change, run through ew.improve_v1.core.fit_variant (resumable, registered, paired against BASE).

  noise        BASE refitted with seeds 0, 1, 2 (the size of the differences that are only the fit's own randomness)
  curve        BASE fitted on the last 2, 4, 6, 8 training weeks (10 = BASE)                                                       [part 2]
  cal          S2 calibration: Platt, none, isotonic on W26-W31 (from the BASE out-of-fold scores, no new fit)                    [part 2b]
  s3           S3 healthy sampling: half the healthy rows of the training weeks (weights doubled)                                  [part 2b]
  s4           S4 summary statistics: drop one group of summaries at a time                                                        [part 2b]
  s6           S6 input rules: the 90%-empty cut at 70% (columns of A4 that are over 70% empty are dropped)                        [part 2b]
  l2           L2 train for the top of the list: positive weight x2, x5, x10 and the pairwise ranking objective                    [part 3]
  l5           L5 recency weights of the training weeks: half-life 4 and 8 weeks                                                   [part 3]
"""

from __future__ import annotations

import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from ew import algos
from ew.improve_v1 import core as C
from ew.improve_v1 import settings as S
from ew.frame_v3b import settings as FS

SUMMARY_GROUPS = {
    "level (average, lowest, highest, spread)": ("mean", "min", "max", "std"),
    "shape (first, last, change, trend)": ("first", "last", "delta", "slope", "trend"),
    "build-up of bad days (cusum)": ("cusum",),
    "days with a value": ("ndays",),
}


def folds_for(weeks: List[int]) -> Dict[str, List[int]]:
    base = C.base().folds
    out = {k: [w for w in v if w in weeks] for k, v in base.items()}
    out = {k: v for k, v in out.items() if v}
    if len(out) < 2:
        out = {f"w{w}": [w] for w in weeks}
    return out


def noise(log=S.log) -> None:
    for seed in (0, 1, 2):
        C.fit_variant(f"BASE_refit_seed{seed}", seed=seed, description=f"BASE refitted, seed {seed}", variant={"seed": seed}, log=log)


def curve(log=S.log) -> None:
    b = C.base()
    for n in (2, 4, 6, 8):
        weeks = list(range(32 - n, 32))
        tr = b.tr[b.tr["wk"].isin(weeks)].reset_index(drop=True)
        C.fit_variant(f"curve_last{n}_weeks", train=tr, folds=folds_for(weeks), description=f"BASE fitted on the last {n} training weeks (W{32 - n}-W31)", variant={"training_weeks": n}, log=log)


def cal(log=S.log) -> None:
    b = C.base()
    rows = []
    for name, kind, weeks in (("cal_platt_w28_31", "platt", S.CAL_WEEKS), ("cal_none", "none", S.CAL_WEEKS), ("cal_isotonic_w26_31", "isotonic", list(range(26, 32))),
                              ("cal_platt_w26_31", "platt", list(range(26, 32)))):
        if (C.vdir(name) / "result.json").exists():
            continue
        calv = C.apply_calibration(kind, b.base_oof, b.tr, b.base_raw, weeks)
        np.save(C.vdir(name) / "valid_cal.npy", calv.astype(np.float32))
        C.finish(name, calv, b.base_raw, b.base_oof, b.tr, b.cols, float("nan"), "xgboost", {}, f"BASE scores, calibration {kind} on W{weeks[0]}-W{weeks[-1]}", {"calibration": kind, "weeks": f"W{weeks[0]}-W{weeks[-1]}"}, log)
    ce = []
    for name, calv in (("isotonic W28-W31 (BASE)", b.base_cal), ("platt W28-W31", np.load(C.vdir("cal_platt_w28_31") / "valid_cal.npy").astype(float)), ("none (raw score)", b.base_raw),
                       ("isotonic W26-W31", np.load(C.vdir("cal_isotonic_w26_31") / "valid_cal.npy").astype(float)), ("platt W26-W31", np.load(C.vdir("cal_platt_w26_31") / "valid_cal.npy").astype(float))):
        d = C.calibration_error(calv)
        d.insert(0, "calibration", name)
        ce.append(d)
    pd.concat(ce).to_csv(S.report_dir() / "s2_calibration_error.csv", index=False)


def s3_half(log=S.log) -> None:
    b = C.base()
    tr = b.tr
    ratio = tr.groupby("wk").apply(lambda g: float((g["part"] == "healthy").sum() / max((g["part"] == "case").sum(), 1))).mean()
    u = np.array([FS.salted_u(p, f"{FS.fv()['sample_salt']}|{w}") for p, w in zip(tr["pc_key"], tr["wk"])])
    keep = np.ones(len(tr), bool)
    wt = tr["weight"].to_numpy(float).copy()
    h = (tr["part"] == "healthy").to_numpy()
    for (w, d), idx in tr[h].groupby(["wk", "days"]).groups.items():
        idx = np.asarray(idx)
        k = int(np.ceil(len(idx) / 2))
        order = idx[np.argsort(u[idx], kind="mergesort")]
        drop = order[k:]
        keep[drop] = False
        wt[order[:k]] *= len(idx) / k
    t2 = tr[keep].copy()
    t2["weight"] = wt[keep]
    t2 = t2.reset_index(drop=True)
    log(f"S3: healthy rows per case in training: current {ratio:.1f}, half {((t2['part'] == 'healthy').sum() / (t2['part'] == 'case').sum()):.1f}")
    C.fit_variant("s3_healthy_half", train=t2, description="half the healthy rows in the training weeks (weights doubled)", variant={"healthy_per_case": "half of the current (20)"}, log=log)


def drop_cols(groups: Dict[str, tuple]) -> Dict[str, List[str]]:
    b = C.base()
    out = {}
    for g, sfx in groups.items():
        out[g] = [c for c in b.cols if c.rsplit("_", 1)[-1] in sfx and (c.startswith(("core__", "ev__", "nw_")))]
    return out


def s4(log=S.log) -> None:
    b = C.base()
    dc = drop_cols(SUMMARY_GROUPS)
    for i, (g, cols_drop) in enumerate(dc.items()):
        keep = [c for c in b.cols if c not in set(cols_drop)]
        C.fit_variant(f"s4_drop_{i + 1}", cols=keep, description=f"drop the summary group: {g} ({len(cols_drop)} inputs)", variant={"dropped_group": g, "dropped_inputs": len(cols_drop)}, log=log)


def s6(log=S.log) -> None:
    b = C.base()
    emp = np.maximum(b.tr[b.cols].isna().mean().to_numpy(), b.va[b.cols].isna().mean().to_numpy())
    keep = [c for c, e in zip(b.cols, emp) if e <= 0.70]
    log(f"S6: 70% cut keeps {len(keep)} of {len(b.cols)} inputs")
    C.fit_variant("s6_cut70", cols=keep, description=f"inputs over 70% empty dropped ({len(b.cols) - len(keep)} inputs)", variant={"empty_cut": 0.70, "dropped_inputs": len(b.cols) - len(keep)}, log=log)


def s6_98(log=S.log) -> None:
    """S6: the 90%-empty cut at 98%: the inputs the frame dropped only for being over 90% (and at most 98%) empty are rebuilt (NEW tables, same rows, 43-day window) and added."""
    from ew.improve_v1 import frames as FR
    from ew.improve_v1 import part2
    b = C.base()
    t = pd.read_csv(FS.build_log_dir() / "FRAME_V3B_INPUTS.csv")
    only = t[(t["decision"] == "dropped") & (t["reason"].astype(str) == "over 90% empty in the training or the validation block") & (np.maximum(t["share_empty_train"], t["share_empty_validation"]) <= 0.98)]
    add = list(only["input"])
    log(f"S6: {len(add)} inputs are over 90% and at most 98% empty and were dropped for that reason only")
    ids = _ids()
    X = FR.build_inputs("same_rows_all_columns", ids, 43, log, all_columns=True)
    add = [c for c in add if c in X.columns]
    n = len(b.tr)
    tr = pd.concat([b.tr, X[add].iloc[:n].reset_index(drop=True)], axis=1)
    va = pd.concat([b.va, X[add].iloc[n:].reset_index(drop=True)], axis=1)
    C.fit_variant("s6_cut98", train=tr, valid=va, cols=b.cols + add, description=f"90%-empty cut raised to 98%: {len(add)} more inputs", variant={"empty_cut": 0.98, "added_inputs": len(add)}, log=log)


def l2(log=S.log) -> None:
    pr = algos.resolve_params("classifier", "xgboost_improve", "default")
    for m in (2, 5, 10):
        C.fit_variant(f"l2_pos_weight_x{m}", algo="xgboost_improve", params={**pr, "spw_mult": m}, description=f"positives weigh x{m} more (focal-style weighting)", variant={"positive_weight_multiplier": m}, log=log)
    C.fit_variant("l2_rank_pairwise", algo="xgboost_improve", params={**pr, "rank": True}, description="XGBoost rank:pairwise objective", variant={"objective": "rank:pairwise"}, log=log)


def l5(log=S.log) -> None:
    for hl in (4, 8):
        C.fit_variant(f"l5_recency_hl{hl}", fit_weight=lambda t, hl=hl: 0.5 ** ((31 - t["wk"].to_numpy(float)) / hl), description=f"training weeks weighted with half-life {hl} weeks",
                      variant={"half_life_weeks": hl}, log=log)


def _ids() -> pd.DataFrame:
    from ew.improve_v1 import part2
    return part2.rows_ids()


def s5(log=S.log) -> None:
    from ew.frame_v3b import static as SC
    from ew.improve_v1 import context as CX
    b = C.base()
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    ids = _ids()
    h = CX.history_windows(ids, L, (30, 90, 180))
    cols = [c for c in h.columns if c.startswith("hx_n")]
    tr, va = b.tr.copy(), b.va.copy()
    n = len(tr)
    for c in cols:
        tr[c] = h[c].to_numpy()[:n]
        va[c] = h[c].to_numpy()[n:]
    C.fit_variant("s5_history_30_90_180", train=tr, valid=va, description="HISTORY look-backs 30, 90, 180 days instead of 7, 28, 90", variant={"history_windows_days": [30, 90, 180], "base": [7, 28, 90]}, log=log)


def l1(log=S.log) -> None:
    from ew.improve_v1 import context as CX
    b = C.base()
    p = S.sub("frames") / "l1_context.parquet"
    ids = _ids()
    if p.exists():
        X = pd.read_parquet(p)
    else:
        X = CX.context_features(ids, log)
        X.to_parquet(p, index=False)
    n = len(b.tr)
    cx = list(X.columns)
    tr, va = pd.concat([b.tr, X.iloc[:n].reset_index(drop=True)], axis=1), pd.concat([b.va, X.iloc[n:].reset_index(drop=True)], axis=1)
    sets = {"l1_fleet_context_all": cx, "l1_context_model_country": [c for c in cx if c.startswith(("ctx_model", "ctx_country"))], "l1_context_cohort": [c for c in cx if c.startswith("ctx_cohort")]}
    for name, add in sets.items():
        C.fit_variant(name, train=tr, valid=va, cols=b.cols + add, description=f"BASE + fleet-context inputs ({len(add)})", variant={"added_inputs": len(add), "kind": name}, log=log)


def l7(log=S.log) -> None:
    """L7: the step-19d sequence score stacked into BASE. Step 21 already ran it with both losses (8 settings of the 16-setting grid); its saved scores of the best setting by training-week cv with the class-balanced loss
    and of the chosen setting (frame-weighted loss) are measured here against BASE (not refitted)."""
    import json as _json
    import pandas as _pd
    from ew.compare_v1 import clf as CL
    from ew.compare_v1 import search as SR
    b = C.base()
    st = SR.Store("clf", "direct", "SEQ")
    recs = [st.get(f.stem) for f in sorted(st.dir.glob("*.json"))]
    bal = max([r for r in recs if r["setting"]["loss"] == "balanced"], key=lambda r: (r["cv"]["cv_top3_tickets"], -r["setting_index"]))
    frm = max([r for r in recs if r["setting"]["loss"] == "frame"], key=lambda r: (r["cv"]["cv_top3_tickets"], -r["setting_index"]))
    for name, r in (("l7_seq_stacked_balanced_loss", bal), ("l7_seq_stacked_frame_loss", frm)):
        if (C.vdir(name) / "result.json").exists():
            continue
        d = CL.cdir("direct", "SEQ", f"{r['setting_index']}_{SR.tag(r['setting'])}")
        raw, cal0 = np.load(d / "valid_raw.npy").astype(float), np.load(d / "valid_cal.npy").astype(float)
        oof = np.load(d / "oof.npy").astype(float)
        np.save(C.vdir(name) / "valid_cal.npy", cal0.astype(np.float32))
        C.finish(name, cal0, raw, oof, b.tr, b.cols, r["fit_seconds_final_models"], "tcn_seq2 + xgboost", {}, f"BASE + 8 TCN scores (step 21 setting {r['setting']}), not refitted",
                 {"seq_setting": r["setting"], "source": "compare_v1 direct SEQ"}, log)


def combos(log=S.log) -> None:
    """Best 2-3 levers together. The levers are ranked by training-week cv top-3 (training weeks only, no validation number is used): the best setting of each lever, then
    the top 2 and top 3 by cv gain over BASE, plus the best two that do not change the objective (so a lever that hurts the validation catch at 1% / 5% is not the only way in)."""
    import json as _json
    b = C.base()

    def cv(name):
        return _json.loads((C.vdir(name) / "result.json").read_text())["cv_top3_tickets"]
    best = {"L2 positive weight": max(("l2_pos_weight_x2", "l2_pos_weight_x5", "l2_pos_weight_x10"), key=cv),
            "L5 recency": max(("l5_recency_hl4", "l5_recency_hl8"), key=cv),
            "S4 summary group": max(("s4_drop_1", "s4_drop_2", "s4_drop_3", "s4_drop_4"), key=cv),
            "L1 fleet context": max(("l1_fleet_context_all", "l1_context_model_country", "l1_context_cohort"), key=cv),
            "S3 healthy ratio": max(("s3_healthy_half", "s3_healthy_double"), key=cv)}
    ranked = sorted(best.items(), key=lambda kv: -cv(kv[1]))
    log("combos: best setting of each lever by training-week cv top-3 (BASE " + str(cv("BASE")) + "): " + "; ".join(f"{k}: {v} {cv(v)}" for k, v in ranked))
    pr = algos.resolve_params("classifier", "xgboost_improve", "default")
    chosen = [v for _, v in ranked[:3]]

    def fit(name, levers):
        kw, var = {}, {"levers": levers}
        for v in levers:
            if v.startswith("l2_pos_weight_x"):
                kw["algo"], kw["params"] = "xgboost_improve", {**pr, "spw_mult": int(v.rsplit("x", 1)[1])}
            if v.startswith("l5_recency_hl"):
                hl = int(v.rsplit("hl", 1)[1])
                kw["fit_weight"] = lambda t, hl=hl: 0.5 ** ((31 - t["wk"].to_numpy(float)) / hl)
        cols = list(b.cols)
        for v in levers:
            if v.startswith("s4_drop_"):
                g = list(SUMMARY_GROUPS)[int(v.rsplit("_", 1)[1]) - 1]
                cols = [c for c in cols if c not in set(drop_cols(SUMMARY_GROUPS)[g])]
        C.fit_variant(name, cols=cols, description="combination: " + " + ".join(levers), variant=var, log=log, **kw)
    fit("combo_top2", chosen[:2])
    fit("combo_top3", chosen[:3])
    no_obj = [v for _, v in ranked if not v.startswith("l2_")][:2]
    if set(no_obj) != set(chosen[:2]):
        fit("combo_without_l2", no_obj)




GROUPS = {"noise": noise, "curve": curve, "cal": cal, "s3": s3_half, "s4": s4, "s6": s6, "l2": l2, "l5": l5, "s5": s5, "s6b": s6_98, "l1": l1, "l7": l7, "combos": combos}


def run(names: List[str], log=S.log) -> None:
    for n in names:
        t0 = time.time()
        log(f"variants: {n}")
        GROUPS[n](log)
        log(f"variants: {n} done in {(time.time() - t0) / 60:.1f} min; free disk {S.free_gb():.1f} GB")
