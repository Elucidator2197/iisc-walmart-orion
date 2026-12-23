"""tiers_v1 experiments in the run registry (configs/experiments/tiers_v1_*.yaml): resolves the experiment, checks that its tables exist (python -m ew.tiers_v1 tiers | risk), writes results/runs/<run_id>/ and ONE
row in the run index (counts and settings only). The summary of the row: for the tier experiments the default combination (tier T 0.25%, tier A with Disk space and Driver reinstall, tier R 0.25% per issue)."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import registry as RG
from ew.direct.run import code_version
from ew.tiers_v1 import settings as S


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    cfg = CF.resolve(name, algo, params)
    od = S.report_dir()
    arch = cfg["architecture"]
    base = RG.latest(cfg["base_run"])
    if base is None:
        raise FileNotFoundError(f"the base run {cfg['base_run']} is not in the registry")
    summary: Dict[str, Any] = {}
    if name.endswith("fleet_risk"):
        m = pd.read_csv(od / "part2_hardware_model.csv")
        fl = pd.read_csv(od / "part2_fleet_totals.csv").iloc[0]
        summary = {"models_with_200_pcs": int(len(m)), "models_flagged": m.loc[m["flag_more_than_twice_the_fleet_rate_with_interval_above_1_5x"], "group"].tolist(), "fleet_rate_per_1000_pc_weeks": float(fl["rate"])}
    else:
        t = pd.read_csv(od / "part1_total.csv")
        x = t[(t["architecture"] == arch) & (t["auto_issues"] == "default") & (t["t_pct"] == 0.25) & (t["r_pct"] == 0.25)].iloc[0]
        summary = {"default_combination": "T 0.25% + A (Disk space, Driver reinstall) + R 0.25% per issue", "alerts_per_week": float(x["alerts_per_week"]), "tickets_caught": int(x["tickets_caught"]),
                   "hours_caught": float(x["hours_caught"]), "tickets_per_1000_alerts": float(x["tickets_per_1000_alerts"]), "median_days_of_warning": float(x["median_days_of_warning"])}
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    alert = {**dict(cfg.get("alert") or {}), "tiers_v1_summary": summary}
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": arch, "input_set": cfg["input_set"], "parts": cfg["resolved"], "base_run": cfg["base_run"],
               "base_run_id": str(base["run_id"]), "summary": summary, "code_version": code_version(), "tier_config": S.tiers_config()}
    RG.write_json(d / "run.json", run_rec)
    keep = ["scorable_tickets", "scorable_hours", "top3_tickets", "top3_hours", "top1_tickets", "top1_hours", "right_fix_top3", "right_fix_top1", "alerts_1pct_tickets", "alerts_1pct_hours", "alerts_5pct_tickets",
            "alerts_5pct_hours", "median_days_warning_1pct", "roc_auc_mean", "average_precision_mean", "brier_mean", "brier_fleet_rate_mean", "n_inputs", "n_train_rows", "n_validation_rows"]
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": arch, "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert, default=str), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "frame": "frame_v3b + tiers_v1", "code_version": run_rec["code_version"], **{k: base.get(k) for k in keep}}
    RG.append_index(row)
    log(f"run {run_id} written: {name}; summary {str(summary)[:280]}")
    return {"run_id": run_id, **row}
