"""kg_v2 experiments in the run registry: configs/experiments/kg_v2_<direct|mixed>_<B1|B2|B3|B4|G1|G2|G3>.yaml. The measures are computed by `python -m ew.kg_v2 evaluate`
(reports/kg_v2/b_end_to_end.csv and c_alert_lists.csv); this command resolves the experiment (algorithm and parameters of each part), checks the files, and writes results/runs/<run_id>/ and ONE row in the
run index (counts and settings only): the end-to-end numbers of the architecture with this KG method for the RECOMMENDED target (reports/kg_v2/recommended_target.json), and all three targets in run.json.
right_fix_top3 / right_fix_top1 = tickets named correctly in the top 3 / top 1 whose actual label is in the method's top 3."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import registry as RG
from ew.direct.run import code_version
from ew.kg_v2 import settings as S


def recommended() -> str:
    p = S.report_dir() / "recommended_target.json"
    return json.loads(p.read_text())["target"] if p.exists() else "fixtype"


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    cfg = CF.resolve(name, algo, params, part="kg")
    kg = cfg["resolved"]["kg"]
    arch = cfg["architecture"]
    method = name.rsplit("_", 1)[1]
    target = recommended()
    b = pd.read_csv(S.report_dir() / "b_end_to_end.csv")
    c = pd.read_csv(S.report_dir() / "c_alert_lists.csv")
    rb = b[(b["architecture"] == arch) & (b["method"] == method)]
    rc = c[(c["architecture"] == arch) & (c["method"] == method)]
    if rb.empty or rc.empty:
        raise FileNotFoundError(f"no row for {arch} + {method} in reports/kg_v2/b_end_to_end.csv: run python -m ew.kg_v2 evaluate first")
    r = rb[rb["target"] == target].iloc[0]
    a1 = rc[(rc["target"] == target) & (rc["budget_pct"] == 1)].iloc[0]
    a5 = rc[(rc["target"] == target) & (rc["budget_pct"] == 5)].iloc[0]
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    base = RG.latest(cfg["base_run"])
    alert = {**dict(cfg.get("alert") or {}), "target": target, "method": method}
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    jr = lambda df: [{k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in row.items()} for _, row in df.iterrows()]
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": arch, "input_set": cfg["input_set"], "parts": cfg["resolved"], "alert_setup": alert,
               "base_run": cfg["base_run"], "base_run_id": None if base is None else str(base["run_id"]), "kg_library_versions": algos.library_versions("kg", kg["algo"]),
               "kg_resolved": algos.build("kg", kg["algo"], kg["params"], cfg["seed"]).resolved_params(), "code_version": code_version(), "recommended_target": target,
               "end_to_end_all_targets": jr(rb), "alert_lists_all_targets": jr(rc)}
    RG.write_json(d / "run.json", run_rec)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": arch, "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "scorable_tickets": float(r["scorable_tickets"]), "scorable_hours": float(r["scorable_hours"]), "top3_tickets": float(r["top3_tickets"]), "top3_hours": float(r["top3_hours"]),
           "top1_tickets": float(r["top1_tickets"]), "top1_hours": float(r["top1_hours"]), "right_fix_top3": float(r["right3_top3_tickets"]), "right_fix_top1": float(r["right3_top1_tickets"]),
           "alerts_1pct_tickets": float(a1["tickets_caught"]), "alerts_1pct_hours": float(a1["hours_caught"]), "alerts_5pct_tickets": float(a5["tickets_caught"]), "alerts_5pct_hours": float(a5["hours_caught"]),
           "median_days_warning_1pct": float(a1["median_days_of_warning"]), "roc_auc_mean": None if base is None else base.get("roc_auc_mean"),
           "average_precision_mean": None if base is None else base.get("average_precision_mean"), "n_inputs": None if base is None else base.get("n_inputs"), "frame": "frame_v3b + kg_v2",
           "code_version": run_rec["code_version"]}
    RG.append_index(row)
    log(f"run {run_id} written: {arch} + {method} ({target}): named in top 3 {r['top3_tickets']:.0f}, with the right label in the top 3 {r['right3_top3_tickets']:.0f}; alerts at 1%: {a1['tickets_caught']:.0f} caught, {a1['right_fix_tickets']:.0f} right")
    return {"run_id": run_id, **row}
