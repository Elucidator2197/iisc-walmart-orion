"""kg_v1 experiments in the run registry: configs/experiments/kg_v1_{direct,mixed}[_novec].yaml. The measures are computed by `python -m ew.kg evaluate` (reports/kg_v1/c_main_table.csv); this
command resolves the experiment (algorithm and parameters of each part), checks the files, and writes results/runs/<run_id>/ and ONE row in the run index (counts and settings only), the main
table of the architecture for the recommended alert setup (right_fix_top3 / right_fix_top1 = tickets named correctly in the top 3 / top 1 whose actual fix is in the KG's top 3)."""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

import pandas as pd

from ew import algos
from ew.direct import config as CF
from ew.direct import registry as RG
from ew.direct.run import code_version
from ew.kg import settings as S


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, log=CF.log) -> Dict[str, Any]:
    cfg = CF.resolve(name, algo, params, part="kg")
    kg = cfg["resolved"]["kg"]
    arch = cfg["architecture"]
    novec = not bool(kg["params"].get("vector_edges", True))
    label = f"{arch} + KG (no vector edges)" if novec else f"{arch} + KG"
    tab = pd.read_csv(S.report_dir() / "c_main_table.csv")
    r = tab[tab["row"] == label]
    if r.empty:
        raise FileNotFoundError(f"row '{label}' is not in reports/kg_v1/c_main_table.csv: run python -m ew.kg evaluate first")
    r = r.iloc[0]
    run_id = RG.new_run_id(name)
    d = RG.run_dir(run_id)
    RG.write_yaml(d / "config.yaml", cfg)
    base = RG.latest(cfg["base_run"].replace("direct_v1_", "direct_v1_").replace("mixed_v2_F3", "mixed_v2_F3"))
    alert = dict(cfg.get("alert") or {})
    algo_json = {p: (v["algo"] if v else None) for p, v in cfg["resolved"].items()}
    params_json = {p: (v["params"] if v else None) for p, v in cfg["resolved"].items()}
    rec = {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in r.items()}
    run_rec = {"run_id": run_id, "experiment": name, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "architecture": arch, "input_set": cfg["input_set"], "parts": cfg["resolved"], "alert_setup": alert,
               "base_run": cfg["base_run"], "base_run_id": None if base is None else str(base["run_id"]), "kg_library_versions": algos.library_versions("kg", kg["algo"]),
               "kg_resolved": algos.build("kg", kg["algo"], kg["params"], cfg["seed"]).resolved_params(), "code_version": code_version(), "main_table_row": rec}
    RG.write_json(d / "run.json", run_rec)
    pd.DataFrame([r]).to_csv(d / "main_table_row.csv", index=False)
    row = {"run_id": run_id, "date": run_rec["date"], "kind": "experiment", "experiment": name, "architecture": arch, "input_set": cfg["input_set"], "algorithm_json": RG.json.dumps(algo_json),
           "params_json": RG.json.dumps(params_json, default=str), "alert_setup_json": RG.json.dumps(alert), "scaling": cfg["scaling"], "seed": cfg["seed"], "status": "ok",
           "scorable_tickets": rec["scorable_tickets"], "scorable_hours": rec["scorable_hours"], "top3_tickets": rec["top3_tickets"], "top3_hours": rec["top3_hours"], "top1_tickets": rec["top1_tickets"],
           "top1_hours": rec["top1_hours"], "right_fix_top3": rec["right3_top3_tickets"], "right_fix_top1": rec["right3_top1_tickets"],
           "alerts_1pct_tickets": rec["alerts_1pct_tickets_caught"], "alerts_1pct_hours": rec["alerts_1pct_hours_caught"], "alerts_5pct_tickets": rec["alerts_5pct_tickets_caught"],
           "alerts_5pct_hours": rec["alerts_5pct_hours_caught"], "median_days_warning_1pct": rec["alerts_1pct_median_days_of_warning"],
           "roc_auc_mean": None if base is None else base.get("roc_auc_mean"), "average_precision_mean": None if base is None else base.get("average_precision_mean"),
           "n_inputs": None if base is None else base.get("n_inputs"), "frame": "frame_v3b + kg_v1", "code_version": run_rec["code_version"]}
    RG.append_index(row)
    log(f"run {run_id} written: {label}: named in top 3 {rec['top3_tickets']:.0f}, with the right fix in the KG's top 3 {rec['right3_top3_tickets']:.0f}; alerts at 1%: {rec['alerts_1pct_tickets_caught']:.0f} tickets")
    return {"run_id": run_id, **row}
