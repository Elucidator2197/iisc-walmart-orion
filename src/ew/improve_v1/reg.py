"""Experiment configs and run-registry rows of improve_v1 (counts and settings only; every variant is one experiment config in configs/experiments/ and one row in results/runs/index)."""

from __future__ import annotations

import json
import time
from typing import Any, Dict, Optional

from ew.core import paths
from ew.direct import registry as RG
from ew.improve_v1 import settings as S


def config_path(name: str):
    p = paths.get_root() / "configs" / "experiments"
    p.mkdir(parents=True, exist_ok=True)
    return p / f"{name}.yaml"


def register(name: str, config: Dict[str, Any], row: Dict[str, Any], run_json: Optional[Dict[str, Any]] = None, replace: bool = False) -> str:
    """Write configs/experiments/<name>.yaml (if missing) and one registry row; a name already in the index is not registered twice unless replace."""
    cp = config_path(name)
    if not cp.exists() or replace:
        RG.write_yaml(cp, {"experiment": name, "contest": S.CONTEST, "frame": "frame_v3b", "seed": S.SEED, **config})
    idx = RG.read_index()
    have = idx[(idx["experiment"] == name) & (idx["status"] == "ok")]
    if len(have) and not replace:
        return str(have.iloc[-1]["run_id"])
    rid = RG.new_run_id(name)
    d = RG.run_dir(rid)
    RG.write_yaml(d / "config.yaml", {"experiment": name, **config})
    RG.write_json(d / "run.json", {"step": "improve_v1 (step 22)", **(run_json or {})})
    full = {"run_id": rid, "date": time.strftime("%Y-%m-%d %H:%M:%S"), "kind": "experiment", "experiment": name, "architecture": "direct", "input_set": config.get("input_set", "A4"),
            "algorithm_json": json.dumps(config.get("parts", {})), "params_json": json.dumps(config.get("variant", {}), default=str), "alert_setup_json": json.dumps(config.get("alert", {"cadence": "weekly", "budget_pct": [1.0, 5.0]})),
            "scaling": "raw", "seed": S.SEED, "status": "ok", "frame": "frame_v3b", **row}
    RG.append_index(full)
    return rid
