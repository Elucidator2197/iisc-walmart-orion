"""Experiment configuration: configs/experiments/<name>.yaml + overrides from the command line -> a resolved dict stored with the run."""

from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

from ew import algos
from ew.core import paths

PARTS = {"direct": ["classifier", "kg", "explainer", "tier_policy"], "mixed": ["detector", "classifier", "kg", "explainer", "tier_policy"]}      # parts an architecture uses (kg = the knowledge graph, last)
SCALINGS = ("raw",)


def experiments_dir() -> Path:
    return paths.get_root() / "configs" / "experiments"


def input_sets() -> Dict[str, Any]:
    return yaml.safe_load((paths.get_root() / "configs" / "input_sets.yaml").read_text(encoding="utf-8"))


def log_path() -> Path:
    p = paths.get_runs_dir() / "logs" / "direct_v1.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def log(msg: str) -> None:
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with log_path().open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def parse_params(items: Optional[List[str]]) -> Dict[str, Any]:
    """['key=value', ...] -> {key: value} with the value read as YAML (3 -> int, 0.1 -> float, null -> None, sqrt -> str)."""
    out: Dict[str, Any] = {}
    for it in items or []:
        if "=" not in it:
            raise ValueError(f"--params expects key=value, got '{it}'")
        k, v = it.split("=", 1)
        out[k.strip()] = yaml.safe_load(v)
    return out


def load_experiment(name: str) -> Dict[str, Any]:
    p = experiments_dir() / f"{name}.yaml"
    if not p.is_file():
        raise FileNotFoundError(f"no experiment '{name}': {p}")
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def resolve(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None, part: str = "classifier") -> Dict[str, Any]:
    """The run configuration: the experiment with the algorithm and parameters of each part resolved (fixed + default | the given setting + the command-line overrides)."""
    exp = copy.deepcopy(load_experiment(name))
    arch = exp.get("architecture", "direct")
    if arch not in PARTS:
        raise ValueError(f"architecture must be 'direct' or 'mixed', not '{arch}'")
    sets = input_sets()
    if exp["input_set"] not in sets:
        raise ValueError(f"input set '{exp['input_set']}' is not in configs/input_sets.yaml ({sorted(sets)})")
    exp["groups"] = list(sets[exp["input_set"]]["groups"])
    exp.setdefault("gap", 1)
    exp.setdefault("scaling", "raw")
    exp.setdefault("seed", 0)
    exp.setdefault("fit_weights", False)
    exp["overrides"] = {"algo": algo, "params": params or {}}
    resolved: Dict[str, Any] = {}
    for p in PARTS[arch]:
        sp = (exp.get("parts") or {}).get(p)
        if not sp:
            resolved[p] = None
            continue
        a = sp["algo"]
        setting = sp.get("setting", "default")
        over = dict(sp.get("params") or {})
        if p == part:
            if algo:
                a, setting, over = algo, "default", {}
            over.update(params or {})
        resolved[p] = {"algo": a, "setting": setting if isinstance(setting, str) else "custom",
                       "params": algos.resolve_params(p, a, setting, over), "library": algos.spec(p, a).get("library", "")}
    exp["resolved"] = resolved
    return exp
