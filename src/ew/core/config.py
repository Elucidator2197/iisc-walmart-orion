"""Configuration loader and validator for Orion Early Warning.

Loads `configs/project.yaml` and contest-specific YAML files under `configs/contests/<contest>.yaml`.
Enforces strict schema validation: missing or unrecognized keys raise informative ValueError exceptions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import yaml

_ROOT = Path(__file__).resolve().parents[3]

PROJECT_REQUIRED_SECTIONS = {
    "paths": ["raw", "store", "cases", "features", "results", "models", "reports", "snapshots", "archive"],
    "weeks": ["first_training", "forward_folds", "locked_test", "live_check"],
    "seeds": None,
    "seed_noise": None,
    "rules": ["switching", "addon"],
    "tiers": None,
    "scales": ["smoke", "dev", "full"],
    "finalists": ["per_family", "within_noise", "max_per_family", "include_reference", "top_for_seeds"],
    "time_budget_hours": ["stage1", "stage2"],
    "disk_floor_gb": None,
    "heavy_jobs_at_a_time": None,
    "caffeinate": None,
    "trim_order": None,
    "run_order": None,
    "plan": None,
}

PROJECT_OPTIONAL_SECTIONS = {"config_hash_ignore"}     # AG8: project keys left out of the config hash of a row (they do not change what a row holds)

CONTEST_REQUIRED_KEYS = ["contest", "metric", "candidates"]
CONTEST_OPTIONAL_KEYS = ["selection", "direction", "variants", "scales", "provider", "thresholds",
                         "calibration", "lists", "study", "a_plus_b", "addons", "extras", "frame_variant", "l0", "detectors", "fusion", "scores",
                         "population", "tickets", "embeddings", "text", "vector", "retrieval", "duplicates", "kg", "helper"]
SELECTION_KEYS = {"metric", "margin", "switching", "addon", "top3_floor"}
SCALE_KEYS = {"folds", "seeds", "final_candidate_seeds", "pc_share", "healthy_per_case", "fold_list"}


def load_project_config(config_path: Path | str | None = None) -> Dict[str, Any]:
    """Load and validate `configs/project.yaml`.

    Raises
    ------
    FileNotFoundError
        If config_path does not exist.
    ValueError
        If required keys are missing or unexpected keys are present.
    """
    path = Path(config_path) if config_path else _ROOT / "configs" / "project.yaml"
    if not path.is_file():
        raise FileNotFoundError(f"Project config file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML in {path}: expected a dictionary root")

    # Check for missing top-level sections
    missing_sections = [k for k in PROJECT_REQUIRED_SECTIONS if k not in data]
    if missing_sections:
        raise ValueError(f"Missing required section(s) in {path}: {', '.join(missing_sections)}")

    # Check for unrecognized top-level sections
    extra_sections = [k for k in data if k not in PROJECT_REQUIRED_SECTIONS and k not in PROJECT_OPTIONAL_SECTIONS]
    if extra_sections:
        raise ValueError(f"Unrecognized section(s) in {path}: {', '.join(extra_sections)}")

    # Check required subkeys
    for section, subkeys in PROJECT_REQUIRED_SECTIONS.items():
        if subkeys is not None:
            sec_dict = data.get(section)
            if not isinstance(sec_dict, dict):
                raise ValueError(f"Section '{section}' in {path} must be a dictionary")
            missing_sub = [sk for sk in subkeys if sk not in sec_dict]
            if missing_sub:
                raise ValueError(
                    f"Missing required key(s) in '{section}' in {path}: {', '.join(missing_sub)}"
                )

    return data


def load_contest_config(contest_name_or_path: Path | str) -> Dict[str, Any]:
    """Load and validate a contest configuration YAML.

    Parameters
    ----------
    contest_name_or_path : Path or str
        Either a direct path to a YAML file, or a contest name (resolved to configs/contests/<name>.yaml).

    Raises
    ------
    FileNotFoundError
        If the contest file cannot be found.
    ValueError
        If required keys are missing or unexpected keys are present.
    """
    p = Path(contest_name_or_path)
    if not p.suffix:
        p = _ROOT / "configs" / "contests" / f"{contest_name_or_path}.yaml"
    elif not p.is_absolute():
        if (p.parent == Path(".")):
            p = _ROOT / "configs" / "contests" / p
        else:
            p = _ROOT / p

    if not p.is_file():
        raise FileNotFoundError(f"Contest config file not found: {p}")

    with p.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise ValueError(f"Invalid YAML in {p}: expected a dictionary root")

    missing = [k for k in CONTEST_REQUIRED_KEYS if k not in data]
    if missing:
        raise ValueError(f"Missing required key(s) in {p}: {', '.join(missing)}")

    allowed = set(CONTEST_REQUIRED_KEYS + CONTEST_OPTIONAL_KEYS)
    extra = [k for k in data if k not in allowed]
    if extra:
        raise ValueError(f"Unrecognized key(s) in {p}: {', '.join(extra)}")

    if not isinstance(data.get("candidates"), (list, tuple)):
        raise ValueError(f"Field 'candidates' in {p} must be a list")

    for i, cand in enumerate(data["candidates"]):
        if not isinstance(cand, dict) or not cand.get("name"):
            raise ValueError(f"Candidate #{i} in {p} must be a dictionary with a 'name'")

    sel = data.get("selection")
    if sel is not None:
        if not isinstance(sel, dict):
            raise ValueError(f"Field 'selection' in {p} must be a dictionary")
        bad = [k for k in sel if k not in SELECTION_KEYS]
        if bad:
            raise ValueError(f"Unrecognized key(s) in 'selection' in {p}: {', '.join(bad)}")

    scales = data.get("scales")
    if scales is not None:
        if not isinstance(scales, dict):
            raise ValueError(f"Field 'scales' in {p} must be a dictionary")
        for sc, sc_cfg in scales.items():
            if sc not in ("smoke", "dev", "full") or not isinstance(sc_cfg, dict):
                raise ValueError(f"Bad scale entry '{sc}' in {p}")
            bad = [k for k in sc_cfg if k not in SCALE_KEYS]
            if bad:
                raise ValueError(f"Unrecognized key(s) in scale '{sc}' in {p}: {', '.join(bad)}")

    return data



_SECTION_CACHE: Dict[str, Dict[str, Any]] = {}


def load_section(name: str) -> Dict[str, Any]:
    """Load configs/<name>.yaml (data, frame or labels) as a dict; an empty or missing file stops with a clear message."""
    if name not in _SECTION_CACHE:
        path = _ROOT / "configs" / f"{name}.yaml"
        if not path.is_file():
            raise FileNotFoundError(f"Config file not found: {path}")
        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        if not isinstance(data, dict) or not data:
            raise ValueError(f"{path} is empty; fill it before running this stage")
        _SECTION_CACHE[name] = data
    return _SECTION_CACHE[name]
