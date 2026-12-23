"""`python -m ew.run --experiment direct_daily_v1_daily_<family>`: train the 24 models of a family (3 windows x 8 issues, five out-of-fold folds, isotonic calibration) and register the run.
The headline measures of the run (tickets caught at the alert budgets, naming) are written into the same registry row by the report stage, after the validation days are scored."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from ew.direct import config as CF
from ew.direct import registry as RG
from ew.direct_daily import settings as S
from ew.direct_daily import train as TR


def family_of(name: str) -> str:
    return name.replace("direct_daily_v1_daily_", "")


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=S.log) -> Dict[str, Any]:
    cfg = CF.resolve(name, algo, params)
    fam = family_of(name)
    cl = cfg["resolved"]["classifier"]
    if cl["algo"] != "xgboost":
        raise NotImplementedError("the daily models are trained with the XGBoost setting of step 16; other algorithms are a later step")
    from ew.direct_daily import train_matrix as TM
    import numpy as np
    n_rows = len(np.load(TM.tdir() / "X.npy", mmap_mode="r"))
    log(f"experiment {name}: daily scoring, family {fam}, input set {cfg['input_set']}, windows {S.WINDOWS}, classifier {cl['algo']} {cl['params']}")
    est = 24 * 6 * 20.0
    log(f"estimate before the heavy run: 144 fits on {n_rows:,} rows, about {est / 60:.0f} to {2 * est / 60:.0f} min, about 100 MB of disk; free disk now {S.free_gb():.1f} GB (stop under 20 GB)")
    rec = TR.train_family(fam, log)
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    ver = RG.versions()
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": "direct", "input_set": cfg["input_set"], "family": fam, "parts": cfg["resolved"],
               "windows": list(S.WINDOWS), "seed": cfg["seed"], "n_inputs": rec["n_inputs"], "training_rows": rec["rows"], "n_fits": rec["fits"], "fit_seconds_total": rec["seconds"], "healthy_per_case": S.HEALTHY_PER_CASE,
               "model_dir": f"results/direct_daily_v1/models/{fam}", "library_versions": ver, "oof_auc_7d_mean": rec["oof_auc_7d_mean"], "alert": cfg.get("alert")}
    RG.write_json(d / "run.json", run_rec)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": "direct", "input_set": cfg["input_set"],
           "algorithm_json": RG.json.dumps({"classifier": "xgboost"}), "params_json": RG.json.dumps({"classifier": cl["params"]}, default=str), "alert_setup_json": RG.json.dumps(cfg.get("alert") or {}),
           "scaling": "raw", "seed": cfg["seed"], "status": "ok", "roc_auc_mean": rec["oof_auc_7d_mean"], "fit_seconds": rec["seconds"], "n_inputs": rec["n_inputs"], "n_train_rows": rec["rows"],
           "frame": "frame_v3b", "frame_hash": "daily", "code_version": ""}
    RG.append_index(row)
    log(f"run {run_id} written ({rec['seconds'] / 60:.0f} min)")
    return {"run_id": run_id, **rec}
