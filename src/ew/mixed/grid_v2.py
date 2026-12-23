"""The 8-setting grid of the detector of mixed_v2, scored on the TRAINING WEEKS ONLY (W22-W31), and the family scores of the chosen setting.

For each setting (cap C in {5, 10}, top_k K in {1, 3}, distance in {own, own_and_peer}) the family scores of the training frame rows are read from the stored top-3 distances
(results/mixed_v2/scores_top/), the F3 fusion (12 family scores + PROFILE + HISTORY, XGBoost, the step-16 setting) is fitted with the 5 folds by week of the frame (two weeks each, fitted on the other
eight), the held-out scores are calibrated by isotonic regression fitted on the out-of-fold scores of the OTHER eight weeks (so that a week is never calibrated with itself), and the tickets of the training
weeks named correctly in the top 3 (and top 1) are counted. Choice rule, fixed before the run: most top-3 tickets; ties by top-1 tickets, then by the mean out-of-fold ROC-AUC. Nothing here reads a
validation, test or live row.
"""

from __future__ import annotations

import json
import time
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.algos.detector.robust_zscore_capped import family_scores_full, family_scores_rows, share_at_cap
from ew.direct import config as CF
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.direct_daily import step0 as S0
from ew.frame_v3b import measures as MS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC
from ew.frame_v3b import tickets as TK
from ew.mixed import scores as SC1
from ew.mixed import scores_v2 as V2
from ew.mixed import settings as S
from ew.direct_daily import eligible as EL

CAPS, KS, DISTS = (5, 10), (1, 3), ("own", "own_and_peer")
SETTINGS: List[Tuple[int, int, str]] = [(c, k, d) for c in CAPS for k in KS for d in DISTS]


def tag(c: int, k: int, d: str) -> str:
    return f"C{c}_K{k}_{d}"


class Tops:
    """The stored top-3 distances of both modes, with the lookup from (PC key, alert day) to (row, day)."""

    def __init__(self, name: str = "full"):
        d = V2.tdir()
        self.top = {"own": np.load(d / f"top_own_{name}.npy"), "own_and_peer": np.load(d / f"top_both_{name}.npy")}
        self.sel = np.load(d / f"pc_index_{name}.npy")
        self.scor = np.load(d / f"scorable_{name}.npy")
        self.u = EL.universe()
        self.row_of = np.full(len(self.u), -1, dtype=np.int64)
        self.row_of[self.sel] = np.arange(len(self.sel))
        self.pos = pd.Series(np.arange(len(self.u)), index=self.u)

    def rows_days(self, pc_key, day) -> Tuple[np.ndarray, np.ndarray]:
        p = self.pos.reindex(np.asarray(pc_key)).to_numpy()
        ad = S.ad_index(pd.Series(pd.to_datetime(day)))
        ok = ~np.isnan(p) & (ad >= 0) & (ad < S.N_AD)
        r = np.where(ok, self.row_of[np.where(ok, p, 0).astype(np.int64)], -1)
        r = np.where(ok, r, -1)
        d = np.where(r >= 0, ad, -1)
        # a PC-day that is not scorable has no family score
        sc = np.zeros(len(r), bool)
        m = r >= 0
        sc[m] = self.scor[r[m], d[m]]
        r = np.where(sc, r, -1)
        return r.astype(np.int64), d.astype(np.int64)

    def family_rows(self, pc_key, day, cap: int, k: int, dist: str) -> np.ndarray:
        r, d = self.rows_days(pc_key, day)
        return family_scores_rows(self.top[dist], r, d, float(cap), int(k))


# ------------------------------------------------------------------------------------------------ training-weeks cross-validation
class TrainWorld:
    def __init__(self, log=S.log):
        P = FS.load_population()
        self.order = TK.train_order(P)
        self.rows = DT.load_block(1, "train", ["PROFILE", "HISTORY"]).reset_index(drop=True)
        L = SC.long_tickets(P, SC.open_forever(P))
        self.t = TK.block_tickets(P, "train", self.order)
        self.row_of = TK.attach_rows(self.t, self.rows)
        self.open_m = SC.open_matrix(self.rows, L)
        self.ctx = SimpleNamespace(has_row=self.row_of >= 0, row_of=self.row_of, flags=self.t[[f"t{i}" for i in range(S.K)]].to_numpy(bool))
        self.inputs = PL.input_columns(self.rows)
        self.X_rest = self.rows[self.inputs].to_numpy(float)
        self.wk = self.rows["wk"].to_numpy()
        self.folds = FS.fv()["oof_folds"]
        log(f"training world: {len(self.rows):,} rows ({self.rows['wk'].min()}..{self.rows['wk'].max()}), {len(self.t):,} tickets ({int(self.ctx.has_row.sum())} with a row), "
            f"{len(self.inputs)} PROFILE + HISTORY inputs, folds {self.folds}")


def cv_setting(tw: TrainWorld, tops: Tops, c: int, k: int, d: str, log=S.log) -> Dict[str, Any]:
    t0 = time.time()
    fs = tops.family_rows(tw.rows["pc_key"], tw.rows["ref_day"], c, k, d)
    X = np.hstack([fs, tw.X_rest]).astype(float)
    names = [f"fs_{f}" for f in SC1.family_keys()] + tw.inputs
    cl = algos.resolve_params("classifier", "xgboost", "default", {"native_missing_prefixes": ["fs_"]})
    cl["native_missing_columns"] = [j for j, n in enumerate(names) if n.startswith("fs_")]
    oof = np.full((len(X), S.K), np.nan)
    for i in range(S.K):
        y = tw.rows[f"t{i}"].to_numpy(int)
        for fold, weeks in tw.folds.items():
            held = tw.rows["wk"].isin(weeks).to_numpy()
            clf = algos.build("classifier", "xgboost", cl, S.SEED).fit(X[~held], y[~held], None)
            oof[held, i] = clf.predict_proba(X[held])
    odf = pd.DataFrame({"wk": tw.wk, "weight": tw.rows["weight"].to_numpy(float), **{f"t{i}": tw.rows[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    cal = np.full(oof.shape, np.nan)
    for fold, weeks in tw.folds.items():
        held = tw.rows["wk"].isin(weeks).to_numpy()
        others = [w for w in range(22, 32) if w not in weeks]
        for i in range(S.K):
            iso = S0.fit_iso(odf, i, others)
            if iso is not None:
                cal[held, i] = iso.predict(oof[held, i])
    h3, h1 = MS.hits(tw.ctx, MS.rank_rows(cal, tw.open_m))
    wt = tw.rows["weight"].to_numpy(float)
    aucs = [MS.auc_ap(tw.rows[f"t{i}"].to_numpy(float), wt, MS.prep_scores(oof[:, i]))[0] for i in range(S.K)]
    rec = {"setting": tag(c, k, d), "cap": c, "top_k": k, "distance": d, "cv_top3_tickets": int(h3.sum()), "cv_top1_tickets": int(h1.sum()), "cv_scorable_tickets": int(tw.ctx.has_row.sum()),
           "cv_roc_auc_mean": float(np.mean(aucs)), "cv_seconds": time.time() - t0, "rows_with_family_score": float(np.mean(~np.isnan(fs[:, 0])))}
    log(f"  {rec['setting']}: top-3 {rec['cv_top3_tickets']} of {rec['cv_scorable_tickets']}, top-1 {rec['cv_top1_tickets']}, mean out-of-fold ROC-AUC {rec['cv_roc_auc_mean']:.4f} ({rec['cv_seconds']:.0f} s)")
    return rec


def run_grid(log=S.log) -> pd.DataFrame:
    S.check_disk("grid cv")
    log(f"grid: {len(SETTINGS)} settings x {S.K} issues x {len(FS.fv()['oof_folds'])} folds = {len(SETTINGS) * S.K * 5} fits of XGBoost on 124 inputs; estimate about {len(SETTINGS) * 1.0:.0f} min, a few MB of disk; "
        f"free disk {S.free_gb():.1f} GB")
    tops = Tops()
    tw = TrainWorld(log)
    rows = [cv_setting(tw, tops, c, k, d, log) for c, k, d in SETTINGS]
    g = pd.DataFrame(rows).sort_values(["cv_top3_tickets", "cv_top1_tickets", "cv_roc_auc_mean"], ascending=False).reset_index(drop=True)
    g["rank"] = np.arange(len(g)) + 1
    g.to_csv(S.report_dir() / "grid_training_weeks_cv.csv", index=False)
    return g


def chosen(g: pd.DataFrame) -> Dict[str, Any]:
    return g.sort_values("rank").iloc[0].to_dict()


def register_grid(g: pd.DataFrame, picked: str, log=S.log) -> None:
    """One row per setting in the run index (kind 'detector_grid'): the cross-validation counts of the training weeks; no validation measure (validation was not used for choosing)."""
    for r in g.itertuples():
        p = {"detector": {"algo": "robust_zscore_capped", "params": {"cap": r.cap, "top_k": r.top_k, "distance": r.distance}}, "classifier": {"algo": "xgboost", "params": "default (step-16 setting)"}}
        row = {"run_id": f"{S.CONTEST}_grid_{r.setting}", "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "detector_grid", "experiment": f"{S.CONTEST}_grid", "architecture": "mixed", "input_set": "F3",
               "algorithm_json": RG.json.dumps({"detector": "robust_zscore_capped", "classifier": "xgboost", "kg": None}), "params_json": RG.json.dumps(p),
               "alert_setup_json": RG.json.dumps({"measured_on": "training weeks W22-W31, 5-fold-by-week cross-validation of the F3 fusion (held-out folds, isotonic calibration from the other eight weeks)",
                                                  "validation": "not used for choosing (not scored for this row)", "chosen": bool(r.setting == picked), "cv_rank": int(r.rank)}),
               "scaling": "raw", "seed": S.SEED, "status": "ok", "scorable_tickets": r.cv_scorable_tickets, "top3_tickets": r.cv_top3_tickets, "top1_tickets": r.cv_top1_tickets, "roc_auc_mean": r.cv_roc_auc_mean,
               "fit_seconds": r.cv_seconds, "n_inputs": 124, "n_train_rows": 0, "n_validation_rows": 0, "frame": "frame_v3b+mixed_v2 (training weeks only)", "frame_hash": "", "code_version": ""}
        RG.append_index(row)
    log(f"grid rows registered: {len(g)}")


# ------------------------------------------------------------------------------------------------ the chosen setting
def write_chosen(c: int, k: int, d: str, log=S.log) -> Dict[str, Any]:
    """results/mixed_v2/scores/family_scores.npy [PC, 105, 12] float32 (the format of mixed_v1) for the chosen setting, and the share of PC-days at the cap per family."""
    S.check_disk("family scores of the chosen setting")
    tops = Tops()
    F = family_scores_full(tops.top[d], float(c), int(k))
    F[~tops.scor] = np.nan
    out = SC1.sdir()
    np.save(out / "family_scores.npy", F)
    np.save(out / "family_scores_pc_index.npy", tops.sel)
    fam = SC1.family_keys()
    meta = json.loads((V2.tdir() / "col_min_full.json").read_text())
    (out / "families.json").write_text(json.dumps({"families": fam, "alert_days": meta["alert_days"], "resolved": {**meta["resolved"], "cap": c, "top_k": k, "distance": d}, "timing": meta["timing"]}, indent=1))
    rows = []
    for blk, a, b in (("training days (25 May - 2 Aug)", 0, S.VAL_AD0), ("validation days (3 Aug - 6 Sep)", S.VAL_AD0, S.N_AD)):
        sc = np.ascontiguousarray(tops.scor[:, a:b])
        t = np.ascontiguousarray(tops.top[d][:, :, a:b, :])
        r = share_at_cap(t, float(c), int(k), sc)
        for q, f in enumerate(fam):
            rows.append({"block": blk, "family": f, "scorable_pc_days_with_a_score": int(r[0, q]), "strongest_column_at_cap": int(r[1, q]), "strongest_column_at_cap_share": r[1, q] / max(r[0, q], 1),
                         "family_score_at_cap": int(r[2, q]), "family_score_at_cap_share": r[2, q] / max(r[0, q], 1), "cap": c, "top_k": k})
        del t
    pd.DataFrame(rows).to_csv(S.report_dir() / "share_at_cap.csv", index=False)
    log(f"family scores of {tag(c, k, d)} written: {F.shape}, free disk {S.free_gb():.1f} GB")
    return {"shape": F.shape}


def write_trigger_scores(c: int, k: int, d: str, log=S.log) -> Dict[str, Any]:
    """results/mixed_v2/scores/trigger_scores.npy: the family score of the chosen setting, with the PC-days AT the cap told apart by the mean of their 3 largest distances clipped at 10 (cap + mean / 10, so
    between cap and cap + 1; PC-days with all three at 10 are put in a fixed pseudo-random order above them, seed 0). Used only by the triggers and the "why" (ordering, thresholds, percentiles), where a score tied at the cap for a third of the PC-days cannot pick the few hundred alerts a week;
    the fusion models read the plain family scores."""
    S.check_disk("trigger scores")
    tops = Tops()
    F = family_scores_full(tops.top[d], float(c), int(k))
    fine = family_scores_full(tops.top[d], 10.0, 3)
    F = np.where(F >= c - 1e-4, c + fine / 10.0, F).astype(np.float32)
    sat = F >= c + 1.0 - 1e-4                                       # all 3 largest distances at 10: still tied; a fixed pseudo-random order (seed 0) breaks the tie, above every other PC-day
    F[sat] = (c + 1.0 + np.random.RandomState(0).random_sample(int(sat.sum()))).astype(np.float32)
    F[~tops.scor] = np.nan
    out = SC1.sdir()
    np.save(out / "trigger_scores.npy", F)
    np.save(out / "trigger_scores_pc_index.npy", tops.sel)
    log(f"trigger scores written: {F.shape}, free disk {S.free_gb():.1f} GB")
    return {"shape": F.shape}
