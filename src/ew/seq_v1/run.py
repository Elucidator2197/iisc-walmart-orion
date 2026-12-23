"""One seq_v1 arm end to end: configs/experiments/seq_v1_<arm>.yaml -> scores (sequence network scores from ew.seq_v1.train, or an XGBoost fit) -> isotonic calibration on the out-of-fold training scores of W28-W31
-> headline measures on the validation world -> results/runs/<run_id>/ (scores_validation.parquet with the raw and calibrated validation scores, scores_oof.parquet) and one row in the run index.
Arms: S1 (a sequence network alone), S0 (XGBoost on the summaries of the same channels), S2 (direct A4 + the sequence scores), step0 (direct A4 without the PCs of the two hardware models). Test and live weeks are never loaded."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import data as DT
from ew.direct import measures as DM
from ew.direct import registry as RG
from ew.direct.run import code_version, get_world
from ew.seq_v1 import arms as AR
from ew.seq_v1 import build as B
from ew.seq_v1 import settings as S
from ew.seq_v1 import train as TR

ARCH_OF = {"gru_seq": "GRU", "tcn_seq": "TCN"}


def seq_scores(arch: str):
    d = TR.sdir()
    return np.load(d / f"{arch}_val.npy"), np.load(d / f"{arch}_oof.npy")


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    t_start = time.time()
    cfg = CF.resolve(name, algo, params)
    arm = CF.load_experiment(name)["arm"]
    cl = cfg["resolved"]["classifier"]
    S.check_disk(f"run {name}")
    R = pd.read_parquet(B.tdir() / "rows.parquet")
    info: Dict[str, Any] = {}
    if arm == "step0":
        from ew.seq_v1 import auto_check as AC
        return AC.register_refit(name, cfg, log)
    if arm == "S1":
        arch = ARCH_OF[cl["algo"]]
        raw, oof = seq_scores(arch)
        train, valid = AR.split(R, pd.DataFrame(index=range(len(R))))
        rec = json.loads((TR.sdir() / f"{arch}_record.json").read_text())
        n_inputs, fit_seconds = 71, rec["total_seconds"]
        info = {"epochs": rec["epochs"], "seeds": rec["seeds"], "stage_a_best_epochs": {k: v["best_epoch"] for k, v in rec["stage_a"].items()}, "sequence_params": rec["params"]}
    elif arm == "S0":
        feat, cols = AR.summaries()
        train, valid = AR.split(R, feat)
        raw, oof, x = AR.xgb_arm(train, valid, cols, log)
        n_inputs, fit_seconds, info = len(cols), x["fit_seconds"], x
    else:                                                                       # S2
        arch = "GRU" if name.endswith("GRU") else "TCN"
        sv, so = seq_scores(arch)
        tr = DT.load_block(1, "train", AR.A4_GROUPS)
        va = DT.load_block(1, "validation", AR.A4_GROUPS)
        cols = DT.kept_columns(1, AR.A4_GROUPS)
        extra = [f"seq_{arch.lower()}_score_{i}" for i in range(S.K)]
        for j, c in enumerate(extra):
            tr[c], va[c] = so[:, j], sv[:, j]
        assert (tr["pc_key"].to_numpy() == R.loc[R["block"] == "train", "pc_key"].to_numpy()).all() and (va["pc_key"].to_numpy() == R.loc[R["block"] == "validation", "pc_key"].to_numpy()).all()
        train, valid = tr, va
        raw, oof, x = AR.xgb_arm(train, valid, cols + extra, log)
        n_inputs, fit_seconds, info = len(cols) + 8, x["fit_seconds"], {**x, "sequence_model": arch}
    cals = AR.calibrate(oof, train)
    cal = AR.apply_cal(cals, raw)
    w = get_world(1)
    assert (w.rows_v["pc_key"].to_numpy() == valid["pc_key"].to_numpy()).all() and (pd.to_datetime(w.rows_v["ref_day"]).to_numpy() == pd.to_datetime(valid["ref_day"]).to_numpy()).all()
    hl = DM.headline(w, raw, cal)
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    per_issue = pd.DataFrame(hl.pop("per_issue"))
    per_issue.to_csv(d / "per_issue.csv", index=False)
    keys = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(S.K)]
    sv_ = valid[keys].copy()
    for i in range(S.K):
        sv_[f"raw_{i}"], sv_[f"cal_{i}"] = raw[:, i], cal[:, i]
    sv_.to_parquet(d / "scores_validation.parquet", index=False, compression="zstd")
    so_ = train[keys].copy()
    for i in range(S.K):
        so_[f"oof_{i}"] = oof[:, i]
    so_.to_parquet(d / "scores_oof.parquet", index=False, compression="zstd")
    RG.write_json(d / "isotonic.json", {"last4": {S.ISSUES[i]: (None if c is None else {"x": c.X_thresholds_.tolist(), "y": c.y_thresholds_.tolist()}) for i, c in enumerate(cals)}})
    ver = RG.versions()
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    alert = {**dict(cfg.get("alert") or {}), "arm": arm, "calibration": "isotonic on the out-of-fold training scores of W28-W31"}
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": cfg["architecture"], "arm": arm, "input_set": cfg["input_set"], "n_inputs": n_inputs, "parts": cfg["resolved"],
               "seed": cfg["seed"], "library_versions": {**ver, **algos.library_versions("classifier", cl["algo"])}, "fit_seconds_total": fit_seconds, "info": info, "code_version": code_version(), "validation_scores": dict(hl)}
    RG.write_json(d / "run.json", run_rec)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": cfg["architecture"], "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok", "fit_seconds": fit_seconds, "n_inputs": n_inputs,
           "n_train_rows": len(train), "n_validation_rows": len(valid), "frame": "frame_v3b + seq_v1", "frame_hash": "", "code_version": run_rec["code_version"], **hl}
    RG.append_index(row)
    log(f"run {run_id} written ({time.time() - t_start:.0f} s): top-3 tickets {hl['top3_tickets']} of {hl['scorable_tickets']}, top-1 {hl['top1_tickets']}, alerts at 1%: {hl['alerts_1pct_tickets']:.0f} tickets, mean ROC-AUC {hl['roc_auc_mean']:.3f}")
    return {"run_id": run_id, **hl}
