"""One MIXED experiment end to end: configs/experiments/mixed_v1_<set>.yaml -> frame rows + family scores -> fusion classifier per issue -> calibrated scores -> headline measures -> results/runs/<run_id>/
and one row in the run index (architecture 'mixed'). The classifier is fitted on the training rows, five out-of-fold fits (two training weeks each) give the isotonic functions, fitted on the last
four training weeks (W28-W31) as in the recommended setup of direct_daily_v1; the validation Saturdays of the frame are scored, and so is every scorable PC of the five validation Saturdays
(results/mixed_v1/saturday/scores_<experiment>.parquet: universe position, alert-day number, raw and calibrated probability of each issue) for the alert simulation.
Test weeks and live weeks are never loaded.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import measures as DM
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.direct.run import code_version, get_world
from ew.frame_v3b import settings as FS
from ew.mixed import features as FT
from ew.mixed import settings as S

CAL_WEEKS = [28, 29, 30, 31]


def calibrate(oof: np.ndarray, train: pd.DataFrame, weeks=CAL_WEEKS):
    """Isotonic regression per issue on the out-of-fold training scores of `weeks`, weighted to the whole-fleet rate (cases 1, healthy rows the PCs each stands for)."""
    from ew.direct_daily import step0 as S0
    o = pd.DataFrame({"wk": train["wk"].to_numpy(), "weight": train["weight"].to_numpy(float), **{f"t{i}": train[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    return [S0.fit_iso(o, i, weeks) for i in range(S.K)]


def apply_cal(cals, raw: np.ndarray) -> np.ndarray:
    out = np.full(raw.shape, np.nan)
    for i, c in enumerate(cals):
        if c is not None:
            ok = ~np.isnan(raw[:, i])
            out[ok, i] = c.predict(raw[ok, i])
    return out


def estimate(n_inputs: int, algo: str) -> Dict[str, float]:
    per = {"xgboost": 5.0, "logistic_regression": 10.0, "random_forest": 40.0}.get(algo, 20.0)
    return {"fits": S.K * 6, "seconds": S.K * 6 * per * max(n_inputs, 20) / 900.0 + 400.0, "disk_mb": 200.0}


def saturday_matrix(store: FT.Store, cols, sat: pd.DataFrame) -> np.ndarray:
    """Input matrix [Saturday rows, cols] of every scorable PC on the five validation Saturdays, in the column order of the experiment."""
    r = store.row_of[sat["pos"].to_numpy()]
    ad = sat["ad"].to_numpy()
    fam = FT.transform(np.asarray(store.F[r, ad, :]))
    names = FT.fs_names()
    X = np.full((len(sat), len(cols)), np.nan, dtype=np.float32)
    for j, c in enumerate(cols):
        if c in names:
            X[:, j] = fam[:, names.index(c)]
        else:
            X[:, j] = sat[c].to_numpy(np.float32)
    return X


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    t_start = time.time()
    if not name.startswith(S.CONTEST + "_"):
        raise ValueError(f"experiment '{name}' does not belong to contest {S.CONTEST} (set EW_MIXED_CONTEST for mixed_v2)")
    cfg = CF.resolve(name, algo, params)
    groups = cfg["groups"]
    cl, dt = cfg["resolved"]["classifier"], cfg["resolved"]["detector"]
    S.check_disk(f"run {name}")
    cols = FT.input_set_columns(groups)
    est = estimate(len(cols), cl["algo"])
    log(f"experiment {name}: {cfg['architecture']} architecture, input set {cfg['input_set']} ({len(cols)} inputs), detector {dt['algo']} {dt['params']}, classifier {cl['algo']} {cl['params']}, seed {cfg['seed']}")
    log(f"estimate before the heavy run: {est['fits']} fits, about {est['seconds'] / 60:.0f} min, about {est['disk_mb']:.0f} MB of disk; free disk now {S.free_gb():.1f} GB (stop under {S.FLOOR_GB:.0f} GB)")
    store = FT.Store()
    train = FT.load_block("train", groups, store)
    valid = FT.load_block("validation", groups, store)
    in_cols = PL.input_columns(train)
    assert in_cols == cols, "input columns differ from the input set"
    log(f"frame loaded: train {len(train):,} rows, validation {len(valid):,} rows, {len(cols)} inputs; family scores missing in {np.isnan(train[FT.fs_names()].to_numpy()).mean() * 100:.1f}% of train cells" if "FAMILIES" in groups else "frame loaded")
    t_fit = time.time()
    sc = PL.run_classifier(train, valid, cols, cl["algo"], cl["params"], int(cfg["seed"]), FS.fv()["oof_folds"], bool(cfg.get("fit_weights", False)), log, keep_models=True)
    fit_seconds = time.time() - t_fit
    cals = calibrate(sc.oof, train)
    cal_all = sc.cal.copy()
    cal = apply_cal(cals, sc.raw)
    w = get_world(1)
    assert (w.rows_v["pc_key"].to_numpy() == valid["pc_key"].to_numpy()).all() and (pd.to_datetime(w.rows_v["ref_day"]).to_numpy() == pd.to_datetime(valid["ref_day"]).to_numpy()).all()
    hl = DM.headline(w, sc.raw, cal)
    # the whole fleet on the five validation Saturdays
    sat = FT.load_saturday_inputs() if len(groups) > 1 else None
    if sat is None:
        _, scor = __import__("ew.direct_daily.eligible", fromlist=["x"]).scorable()
        pos, ad = [], []
        for d in FT.saturdays():
            a = (d - S.TRAIN_FIRST).days
            p = np.flatnonzero(scor[:, a])
            pos.append(p), ad.append(np.full(len(p), a))
        sat = pd.DataFrame({"pos": np.concatenate(pos).astype(np.int64), "ad": np.concatenate(ad).astype(np.int64)})
    t_sat = time.time()
    Xs = saturday_matrix(store, cols, sat)
    raw_s = np.full((len(sat), S.K), np.nan, dtype=np.float32)
    for i, clf in sc.models.items():
        for a in range(0, len(sat), 200000):
            raw_s[a:a + 200000, i] = clf.predict_proba(Xs[a:a + 200000].astype(float))
    cal_s = apply_cal(cals, raw_s.astype(float)).astype(np.float32)
    out = pd.DataFrame({"pos": sat["pos"].to_numpy(), "ad": sat["ad"].to_numpy(), **{f"raw_{i}": raw_s[:, i] for i in range(S.K)}, **{f"cal_{i}": cal_s[:, i] for i in range(S.K)}})
    out.to_parquet(S.sub("saturday") / f"scores_{name}.parquet", index=False, compression="zstd")
    log(f"whole-fleet Saturdays scored: {len(sat):,} PC-Saturdays in {time.time() - t_sat:.0f} s")
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    per_issue = pd.DataFrame(hl.pop("per_issue"))
    per_issue["fit_seconds"] = sc.fit_seconds
    per_issue["out_of_fold_seconds"] = sc.oof_seconds
    per_issue["train_positive_rows"] = [int(train[f"t{i}"].sum()) for i in range(S.K)]
    per_issue["validation_positive_rows"] = [int(valid[f"t{i}"].sum()) for i in range(S.K)]
    per_issue["skipped"] = [sc.skipped.get(i, "") for i in range(S.K)]
    per_issue.to_csv(d / "per_issue.csv", index=False)
    keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]
    sv = valid[keys].copy()
    for i in range(S.K):
        sv[f"raw_{i}"], sv[f"cal_{i}"], sv[f"cal_all_{i}"] = sc.raw[:, i], cal[:, i], cal_all[:, i]
    sv.to_parquet(d / "scores_validation.parquet", index=False, compression="zstd")
    so = train[keys].copy()
    for i in range(S.K):
        so[f"oof_{i}"] = sc.oof[:, i]
    so.to_parquet(d / "scores_oof.parquet", index=False, compression="zstd")
    imp = [{"issue": S.ISSUES[i], "input": c, "gain": g} for i in range(S.K) for c, g in sc.importance[i].items()]
    if imp:
        pd.DataFrame(imp).to_csv(d / "importance.csv", index=False)
    RG.write_json(d / "isotonic.json", {"last4": {S.ISSUES[i]: (None if c is None else {"x": c.X_thresholds_.tolist(), "y": c.y_thresholds_.tolist()}) for i, c in enumerate(cals)}})
    alert = dict(cfg.get("alert") or {})
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    ver = RG.versions()
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": cfg["architecture"], "input_set": cfg["input_set"], "groups": groups, "n_inputs": len(cols),
               "parts": cfg["resolved"], "resolved_library_parameters_issue_0": sc.resolved[0], "detector_resolved": algos.build("detector", dt["algo"], dt["params"], int(cfg["seed"])).resolved_params(), "seed": cfg["seed"],
               "fit_weights": cfg.get("fit_weights", False), "alert_setup": alert, "overrides": cfg["overrides"], "calibration_weeks": CAL_WEEKS,
               "library_versions": {**ver, **algos.library_versions("classifier", cl["algo"]), **algos.library_versions("detector", dt["algo"])}, "fit_seconds_total": fit_seconds,
               "fit_seconds_by_issue": sc.fit_seconds.tolist(), "n_fits": sc.n_fits, "frame": f"frame_v3b + family scores (results/{S.CONTEST}/scores)", "code_version": code_version(), "validation_scores": dict(hl)}
    RG.write_json(d / "run.json", run_rec)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": cfg["architecture"], "input_set": cfg["input_set"],
           "algorithm_json": RG.json.dumps(algo_json), "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "fit_seconds": fit_seconds, "n_inputs": len(cols), "n_train_rows": len(train), "n_validation_rows": len(valid), "frame": f"frame_v3b+{S.CONTEST}", "frame_hash": "", "code_version": run_rec["code_version"], **hl}
    RG.append_index(row)
    log(f"run {run_id} written ({time.time() - t_start:.0f} s in all, {fit_seconds:.0f} s of fits): top-3 tickets {hl['top3_tickets']} of {hl['scorable_tickets']}, top-1 {hl['top1_tickets']}, "
        f"alerts at 1%: {hl['alerts_1pct_tickets']:.0f} tickets, mean ROC-AUC {hl['roc_auc_mean']:.3f}")
    return {"run_id": run_id, **hl}
