"""explain_v1 experiments in the run registry (configs/experiments/explain_v1_*.yaml): resolves the experiment, checks that its tables exist (python -m ew.explain_v1 part1 | why | tables), writes
results/runs/<run_id>/ and ONE row in the run index (counts and settings only)."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import registry as RG
from ew.direct.run import code_version
from ew.explain_v1 import settings as S


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    cfg = CF.resolve(name, algo, params)
    od = S.report_dir()
    arch = cfg["architecture"]
    base = RG.latest(cfg["base_run"])
    if base is None:
        raise FileNotFoundError(f"the base run {cfg['base_run']} is not in the registry")
    summary: Dict[str, Any] = {}
    if name.endswith("part1_direct") or name.endswith("part1_mixed"):
        sm = pd.read_csv(od / "part1_summary_by_hours_per_ticket.csv")
        sm = sm[sm["architecture"] == arch]
        summary = {"issues_where_top3_adds_over_the_best_rule": sm.loc[sm["top3_verdict"] == "adds", "issue"].tolist(), "issues_where_top3_adds_nothing": sm.loc[sm["top3_verdict"] == "nothing", "issue"].tolist(),
                   "issues_where_top3_is_worse": sm.loc[sm["top3_verdict"] == "worse", "issue"].tolist()}
    else:
        m = pd.read_csv(od / "part2_why_match_rate.csv")
        t = m[(m["issue"] == "TOTAL")]
        summary = {f"top3_reasons_match_share_{r.list}": float(r.top3_reasons_match_share) for r in t.itertuples()}
        summary.update({f"chance_{r.list}": float(r.chance_3_random_groups_of_15) for r in t.itertuples()})
        meta = json.loads((S.root() / "why_direct_meta.json").read_text())
        summary["rows_explained"] = meta["rows"]
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    alert = {**dict(cfg.get("alert") or {}), "explain_v1_summary": summary}
    ex = cfg["resolved"].get("explainer")
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": arch, "input_set": cfg["input_set"], "parts": cfg["resolved"], "base_run": cfg["base_run"],
               "base_run_id": str(base["run_id"]), "summary": summary, "code_version": code_version(), "explainer_resolved": None if not ex else algos.build("explainer", ex["algo"], ex["params"], cfg["seed"]).resolved_params()}
    RG.write_json(d / "run.json", run_rec)
    keep = ["scorable_tickets", "scorable_hours", "top3_tickets", "top3_hours", "top1_tickets", "top1_hours", "right_fix_top3", "right_fix_top1", "alerts_1pct_tickets", "alerts_1pct_hours", "alerts_5pct_tickets",
            "alerts_5pct_hours", "median_days_warning_1pct", "roc_auc_mean", "average_precision_mean", "brier_mean", "brier_fleet_rate_mean", "n_inputs", "n_train_rows", "n_validation_rows"]
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": arch, "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert, default=str), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "frame": "frame_v3b + explain_v1", "code_version": run_rec["code_version"], **{k: base.get(k) for k in keep}}
    RG.append_index(row)
    log(f"run {run_id} written: {name}; summary {json.dumps(summary, default=str)[:300]}")
    return {"run_id": run_id, **row}
