"""One experiment end to end: configs/experiments/<name>.yaml -> frame -> model -> calibrated scores -> headline measures -> results/runs/<run_id>/ and one row in the run index."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.core.hashing import canonical_json, sha256_file, sha256_str
from ew.direct import config as CF
from ew.direct import data as DT
from ew.direct import measures as DM
from ew.direct import pipeline as PL
from ew.direct import registry as RG
from ew.frame_v3b import settings as ST

SECONDS_PER_FIT_AT_900_INPUTS = {"xgboost": 5.0, "random_forest": 40.0, "logistic_regression": 10.0}          # first guess; later runs use the median of the registered runs of the algorithm
_WORLD: Dict[int, Any] = {}


def code_version() -> str:
    root = paths.get_root() / "src" / "ew"
    files = sorted(list((root / "algos").rglob("*.py")) + list((root / "direct").glob("*.py")))
    return sha256_str(canonical_json([sha256_file(f) for f in files]))[:16]


def get_world(gap: int):
    if gap not in _WORLD:
        t = time.time()
        _WORLD[gap] = DM.world(gap)
        CF.log(f"validation world built in {time.time() - t:.0f} s ({int(_WORLD[gap].ctx.has_row.sum())} scorable tickets of {len(_WORLD[gap].ctx.t)})")
    return _WORLD[gap]


def estimate(cfg: Dict[str, Any], n_inputs: int) -> Dict[str, float]:
    """Time and disk before a heavy run (printed): number of fits x seconds per fit scaled by the number of inputs."""
    cl = cfg["resolved"]["classifier"]
    folds = 5
    n_fits = len(ST.targets()) * (1 + folds)
    idx = RG.read_index()
    per = None
    if len(idx):
        x = idx[(idx["status"] == "ok") & idx["algorithm_json"].astype(str).str.contains(f'"{cl["algo"]}"') & idx["fit_seconds"].notna() & idx["n_inputs"].notna()]
        if len(x):
            per = float(np.median(x["fit_seconds"] / n_fits * 900.0 / x["n_inputs"]))
    per = per or SECONDS_PER_FIT_AT_900_INPUTS.get(cl["algo"], 20.0)
    est = n_fits * per * max(n_inputs, 20) / 900.0 + 120.0
    return {"fits": n_fits, "seconds": est, "disk_mb": 120.0}


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    t_start = time.time()
    if name.startswith("improve_v2_"):                                                            # improve_v2: switchable improvements (ew.improve; configs/improvements.yaml)
        from ew.improve import run as IR
        return IR.run_experiment(name, algo, params)
    if name.startswith("kg_v2_"):                                                                  # kg_v2: improved knowledge graph, methods and targets (ew.kg_v2)
        from ew.kg_v2 import run as K2R
        return K2R.run_experiment(name, algo, params)
    if name.startswith("seq_v1_"):                                                                # seq_v1: sequence models and their arms (ew.seq_v1)
        from ew.seq_v1 import run as SR
        return SR.run_experiment(name, algo, params)
    if name.startswith("tiers_v1_"):                                                              # tiers_v1: alert tiers by action and the fleet risk report (ew.tiers_v1)
        from ew.tiers_v1 import run as TR
        return TR.run_experiment(name, algo, params)
    if name.startswith("explain_v1_"):                                                           # explain_v1: per-issue results and the 'why' of the direct alerts (ew.explain_v1)
        from ew.explain_v1 import run as ER
        return ER.run_experiment(name, algo, params)
    if name.startswith("kg_v1_"):                                                                 # kg_v1: the knowledge graph on top of an architecture (ew.kg)
        from ew.kg import run as KR
        return KR.run_experiment(name, algo, params)
    if ((CF.load_experiment(name).get("alert") or {}).get("cadence")) == "daily":            # direct_daily_v1: daily scoring has its own trainer (ew.direct_daily)
        from ew.direct_daily import run as DR
        return DR.run_experiment(name, algo, params)
    cfg = CF.resolve(name, algo, params)
    if cfg["architecture"] == "mixed":                                                         # mixed_v1: detectors, then a fusion classifier (ew.mixed)
        from ew.mixed import run as MR
        return MR.run_experiment(name, algo, params)
    if cfg["architecture"] != "direct":
        raise NotImplementedError(f"unknown architecture {cfg['architecture']}")
    gap = int(cfg["gap"])
    groups = cfg["groups"]
    cl = cfg["resolved"]["classifier"]
    ST.check_disk(f"run {name}")
    cols = DT.kept_columns(gap, groups)
    est = estimate(cfg, len(cols))
    free = ST.free_gb()
    log(f"experiment {name}: {cfg['architecture']} architecture, input set {cfg['input_set']} ({len(cols)} inputs), classifier {cl['algo']} {cl['params']}, seed {cfg['seed']}")
    log(f"estimate before the heavy run: {est['fits']} fits, about {est['seconds'] / 60:.0f} min, about {est['disk_mb']:.0f} MB of disk; free disk now {free:.1f} GB (stop under {ST.fv().get('disk_floor_gb', 20.0)} GB)")
    train = DT.load_block(gap, "train", groups)
    valid = DT.load_block(gap, "validation", groups)
    in_cols = PL.input_columns(train)
    assert len(in_cols) == len(cols), (len(in_cols), len(cols))
    log(f"frame loaded: train {len(train):,} rows ({int(train['label'].sum()):,} cases), validation {len(valid):,} rows ({int(valid['label'].sum()):,} cases), {len(in_cols)} inputs")
    t_fit = time.time()
    sc = PL.run_classifier(train, valid, in_cols, cl["algo"], cl["params"], int(cfg["seed"]), ST.fv()["oof_folds"], bool(cfg.get("fit_weights", False)), log)
    fit_seconds = time.time() - t_fit
    ST.check_disk(f"run {name} measures")
    w = get_world(gap)
    assert (w.rows_v["pc_key"].to_numpy() == valid["pc_key"].to_numpy()).all() and (pd.to_datetime(w.rows_v["ref_day"]).to_numpy() == pd.to_datetime(valid["ref_day"]).to_numpy()).all()
    hl = DM.headline(w, sc.raw, sc.cal)
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    per_issue = pd.DataFrame(hl.pop("per_issue"))
    per_issue["fit_seconds"] = sc.fit_seconds
    per_issue["out_of_fold_seconds"] = sc.oof_seconds
    per_issue["train_positive_rows"] = [int(train[f"t{i}"].sum()) for i in range(len(ST.targets()))]
    per_issue["validation_positive_rows"] = [int(valid[f"t{i}"].sum()) for i in range(len(ST.targets()))]
    per_issue["skipped"] = [sc.skipped.get(i, "") for i in range(len(ST.targets()))]
    per_issue.to_csv(d / "per_issue.csv", index=False)
    keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(len(ST.targets()))]
    sv = valid[keys].copy()
    for i in range(len(ST.targets())):
        sv[f"raw_{i}"], sv[f"cal_{i}"] = sc.raw[:, i], sc.cal[:, i]
    sv.to_parquet(d / "scores_validation.parquet", index=False, compression="zstd")
    so = train[keys].copy()
    for i in range(len(ST.targets())):
        so[f"oof_{i}"] = sc.oof[:, i]
    so.to_parquet(d / "scores_oof.parquet", index=False, compression="zstd")
    imp = [{"issue": ST.targets()[i], "input": c, "gain": g} for i in range(len(ST.targets())) for c, g in sc.importance[i].items()]
    if imp:
        pd.DataFrame(imp).to_csv(d / "importance.csv", index=False)
    iso = {ST.targets()[i]: (None if c is None else {"x": c.X_thresholds_.tolist(), "y": c.y_thresholds_.tolist()}) for i, c in enumerate(sc.cals)}
    RG.write_json(d / "isotonic.json", iso)
    alert = dict(cfg.get("alert") or {})
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    ver = RG.versions()
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": cfg["architecture"], "input_set": cfg["input_set"], "groups": groups, "n_inputs": len(in_cols),
               "parts": cfg["resolved"], "resolved_library_parameters_issue_0": sc.resolved[0], "seed": cfg["seed"], "fit_weights": cfg.get("fit_weights", False), "alert_setup": alert, "overrides": cfg["overrides"],
               "library_versions": {**ver, **algos.library_versions("classifier", cl["algo"])}, "fit_seconds_total": fit_seconds, "fit_seconds_by_issue": sc.fit_seconds.tolist(), "n_fits": sc.n_fits,
               "frame": DT.FRAME, "frame_hash": DT.frame_hash(gap, groups), "code_version": code_version(), "validation_scores": {k: v for k, v in hl.items()}}
    RG.write_json(d / "run.json", run_rec)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": cfg["architecture"], "input_set": cfg["input_set"],
           "algorithm_json": RG.json.dumps(algo_json), "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "fit_seconds": fit_seconds, "n_inputs": len(in_cols), "n_train_rows": len(train), "n_validation_rows": len(valid), "frame": DT.FRAME, "frame_hash": run_rec["frame_hash"], "code_version": run_rec["code_version"], **hl}
    RG.append_index(row)
    log(f"run {run_id} written ({time.time() - t_start:.0f} s in all, {fit_seconds:.0f} s of fits): top-3 tickets {hl['top3_tickets']} of {hl['scorable_tickets']}, top-1 {hl['top1_tickets']}, "
        f"alerts at 1%: {hl['alerts_1pct_tickets']:.0f} tickets, mean ROC-AUC {hl['roc_auc_mean']:.3f}")
    return {"run_id": run_id, **hl}
