"""Experiment configs (configs/experiments/mac_v1_<name>.yaml) and run-registry rows of mac_v1 (one per run; index.csv and index.parquet are written together by ew.direct.registry.append_index). Counts and settings only."""

from __future__ import annotations

import json
import time
from typing import Any, Dict

import pandas as pd

from ew.core import paths
from ew.direct import registry as RG
from ew.improve.i8_mac import frame as FR
from ew.improve.i8_mac import settings as S

FRAME = "frame_mac_v1"


def _register(name: str, config: Dict[str, Any], row: Dict[str, Any], run_json: Dict[str, Any]) -> str:
    cp = paths.get_root() / "configs" / "experiments" / f"{name}.yaml"
    if not cp.exists():
        RG.write_yaml(cp, {"experiment": name, "contest": S.CONTEST, "frame": FRAME, "seed": S.SEED, **config})
    idx = RG.read_index()
    have = idx[(idx["experiment"] == name) & (idx["status"] == "ok")]
    if len(have):
        return str(have.iloc[-1]["run_id"])
    rid = RG.new_run_id(name)
    d = RG.run_dir(rid)
    RG.write_yaml(d / "config.yaml", {"experiment": name, **config})
    RG.write_json(d / "run.json", {"step": "mac_v1 (step 22c)", **run_json})
    full = {"run_id": rid, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "experiment", "experiment": name, "architecture": "direct", "input_set": config.get("input_set", ""),
            "algorithm_json": json.dumps(config.get("parts", {})), "params_json": json.dumps(config.get("variant", {}), default=str), "alert_setup_json": json.dumps(config.get("alert", {})),
            "scaling": "raw", "seed": S.SEED, "status": "ok", "frame": FRAME, **row}
    RG.append_index(full)
    return rid


def run(log=S.log) -> int:
    od = S.report_dir()
    h = pd.read_csv(od / "table_mac_headline.csv").set_index("key")
    comb = json.loads((S.sub("combined") / "result.json").read_text())
    chosen = json.loads((od / "chosen_arm.json").read_text())
    cv = chosen["cv"]
    pooled = json.loads((S.sub("pooled") / "result.json").read_text())
    n_rows_t, n_rows_v = 11340, 12954
    names = {"rule_b": ("rule_b", "rule b (the PC's own last 3 issues)", ""), "hardware": ("hardware", "hardware-model list", "hardware model"), "arm_A1": ("A1", FR.ARM_TITLE["A1"], "A1"), "arm_A2": ("A2", FR.ARM_TITLE["A2"], "A2"),
             "arm_B2": ("B2", FR.ARM_TITLE["B2"], "B2"), "arm_A3r_mac": ("A3r_mac", FR.ARM_TITLE["A3r_mac"], "A3r_mac"), "arm_A4_mac": ("A4_mac", FR.ARM_TITLE["A4_mac"], "A4_mac"), "pooled_mac": ("pooled", "pooled Windows + Mac model (Mac validation tickets)", "pooled")}
    n = 0
    for key, (short, title, iset) in names.items():
        r = h.loc[key]
        arm = short if short in cv else None
        row = {"scorable_tickets": r["scorable_tickets"], "scorable_hours": r["scorable_hours"], "top3_tickets": r["h3_tickets"], "top3_hours": r["h3_hours"], "top1_tickets": r["h1_tickets"], "top1_hours": r["h1_hours"],
               "alerts_1pct_tickets": r["main_c1_tickets"], "alerts_1pct_hours": r["main_c1_hours"], "alerts_5pct_tickets": r["main_c5_tickets"], "alerts_5pct_hours": r["main_c5_hours"],
               "fit_seconds": (cv[arm]["fit_seconds"] if arm else (pooled["fit_seconds"] if short == "pooled" else 0.0)), "n_inputs": (cv[arm]["n_inputs"] if arm else (pooled["n_inputs"] if short == "pooled" else 0)),
               "n_train_rows": (pooled["n_train_rows"] if short == "pooled" else n_rows_t), "n_validation_rows": n_rows_v}
        cfg = {"parts": {"classifier": "xgboost" if short not in ("rule_b", "hardware") else short, "list": "per-issue budgets (main), fleet list (reference), Mac eligible PCs as the base"},
               "variant": {"platform": "Mac", "method": title}, "input_set": iset or short,
               "alert": {"cadence": "weekly", "budget_pct": [0.25, 1.0, 5.0], "list": "per-issue budgets"}}
        _register(f"mac_v1_{short}", cfg, row, {"title": title, "validation": "Mac tickets W32-W36 (257 scorable of 310)"})
        n += 1
    ch = comb[f"chosen_{comb['chosen_arm']}"]
    row = {"scorable_tickets": 1359 + 257, "top3_tickets": float("nan"), "alerts_1pct_tickets": ch["c1_tickets"]["whole_fleet"], "alerts_1pct_hours": ch["c1_hours"]["whole_fleet"],
           "alerts_5pct_tickets": ch["c5_tickets"]["whole_fleet"], "alerts_5pct_hours": ch["c5_hours"]["whole_fleet"], "n_train_rows": 71631 + n_rows_t, "n_validation_rows": 65943 + n_rows_v}
    _register("mac_v1_I8_combined", {"parts": {"classifier": "xgboost", "list": "combined whole-fleet list, budgets split by platform and issue from the training yield"},
                                     "variant": {"improvements": ["I8"], "mac_method": ch["mac_method"]}, "input_set": "A4 (Windows) + " + comb["chosen_arm"] + " (Mac)",
                                     "improve": {"I8": "on (measured; the switch stays off, see MAC_V1.md)"}, "alert": {"cadence": "weekly", "budget_pct": [0.25, 1.0, 5.0], "list": "combined per-issue budgets"}},
              row, {"title": "combined list, whole fleet", "shares_mac": ch["shares_mac"], "shares_windows": ch["shares_windows"]})
    n += 1
    log(f"registered {n} mac_v1 rows; index rows now {len(RG.read_index())}")
    return n
