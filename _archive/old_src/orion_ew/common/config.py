"""Central configuration: the ONE loader for configs/*.yaml, plus the derived constants every layer imports.

Every setting and hard-coded threshold lives in configs/*.yaml (docs/ARCHITECTURE.md lists each file and
docs/CONFIG_CONSTANTS.md each constant with its old location). This module reads them and exposes them under the same
names as before (C.LOOKBACK, C.METRICS, ...). Module-level settings of individual modules are read with
module_settings(group, module). Defaults are overridden by artifacts/tuned_params.json when it exists (written by
run_tuning.py), so the pipeline always runs with the settings chosen by the tuning studies; ORION_IGNORE_TUNED=1
switches the override off (the tuning studies set it).

YAML tags keep Python types exact: !tuple [..], !set [..], !frozenset [..], !regex {pattern, flags},
!path "{NAME}/a/b" (NAME = a directory or file defined in configs/paths.yaml core, resolved at load time).
"""

import json
import os
import re
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]   # src/orion_ew/common/config.py -> project root
CONFIGS = Path(os.environ.get("ORION_CONFIGS") or ROOT / "configs")
# ORION_HOME moves data, artifacts and outputs elsewhere (e.g. the synthetic demo: scripts/make_demo_data.py);
# code, docs and the anonymisation salt stay in ROOT.
HOME = Path(os.environ.get("ORION_HOME") or ROOT).resolve()


# ------------------------------------------------------------------------------------------------------- YAML loader
class _Loader(yaml.SafeLoader):
    pass


def _seq(loader, node):
    return loader.construct_sequence(node, deep=True)


_Loader.add_constructor("!tuple", lambda l, n: tuple(_seq(l, n)))
_Loader.add_constructor("!set", lambda l, n: set(_seq(l, n)))
_Loader.add_constructor("!frozenset", lambda l, n: frozenset(_seq(l, n)))


def _regex(loader, node):
    spec = loader.construct_mapping(node, deep=True)
    return re.compile(spec["pattern"], int(spec.get("flags", 0)))


_Loader.add_constructor("!regex", _regex)
_Loader.add_constructor("!path", lambda l, n: path(l.construct_scalar(n)))


@lru_cache(maxsize=None)
def cfg(name):
    """configs/<name>.yaml as a dict (cached)."""
    with open(CONFIGS / f"{name}.yaml", encoding="utf-8") as f:
        return yaml.load(f, Loader=_Loader) or {}


def module_settings(group, module):
    """Module-level settings of one module: section `modules: <module>:` of configs/<group>.yaml."""
    return cfg(group)["modules"][module]


def module_paths(module):
    """Module-level paths of one module: section `modules: <layer>.<module>:` of configs/paths.yaml, as Paths."""
    return {k: path(v) for k, v in cfg("paths")["modules"][module].items()}


def path(template):
    """'{NAME}/a/b' -> NAME / 'a' / 'b' (NAME: HOME, ROOT or an entry of configs/paths.yaml core)."""
    head, *rest = str(template).split("/")
    m = re.fullmatch(r"\{(\w+)\}", head)
    base = (globals()[m.group(1)] if m else Path(head))
    for part in rest:
        base = base / part
    return base


def snow_headers():
    """ServiceNow request headers (credentials): $ORION_SNOW_HEADERS or the git-ignored secret file. Never logged."""
    sn = cfg("servicenow")
    raw = os.environ.get(sn["HEADERS_ENV"])
    if not raw:
        with open(ROOT / sn["HEADERS_SECRET_FILE"], encoding="utf-8") as f:
            raw = f.read()
    return json.loads(raw)


# ------------------------------------------------------------------------------------------------------------- paths
for _name, _tpl in cfg("paths")["core"].items():
    globals()[_name] = path(_tpl)
# "store" (data/raw, data/daily, data/tickets) or "legacy" (data/monthly_pull); see configs/paths.yaml.
DATA_LAYOUT = os.environ.get("ORION_DATA_LAYOUT") or cfg("paths").get("DATA_LAYOUT", "store")
if DATA_LAYOUT not in ("store", "legacy"):
    raise ValueError(f"DATA_LAYOUT must be 'store' or 'legacy', not {DATA_LAYOUT!r}")

# --------------------------------------------------------------------------------------------- protocol and features
globals().update(cfg("protocol"))
globals().update(cfg("features")["core"])
globals().update(cfg("model")["core"])
globals().update(cfg("serving")["core"])
globals().update(cfg("labels")["core"])
globals().update(cfg("fleet"))

EXTRA_METRICS = [m for ms in EXTRA_GROUPS.values() for m in ms]
FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
EXTRA_FEATURE_COLS = [f"{m}_{s}" for m in EXTRA_METRICS for s in STATS]
TIER_ORDER = ["High", "Elevated", KNOWN_PROBLEM, "Normal"]
FLEET_NO_TICKET_DEVICES = FLEET_ORION_DEVICES - FLEET_TICKET_DEVICES
# Over the whole window; per-week reports use reports.fleet_fraction() because each control has ONE reference week.
NEG_FRACTION = N_CONTROLS / FLEET_NO_TICKET_DEVICES if FLEET_NO_TICKET_DEVICES else None


# ---------------------------------------------------------------------------------------------------- tuned overrides
def load_tuned():
    # Tuning studies set ORION_IGNORE_TUNED=1 so they always start from the untuned defaults.
    if TUNED.exists() and not os.environ.get("ORION_IGNORE_TUNED"):
        with open(TUNED) as f:
            return json.load(f)
    return {}


_T = load_tuned()
LOOKBACK = _T.get("window", {}).get("lookback", LOOKBACK)
MIN_COVERAGE = _T.get("window", {}).get("min_coverage", MIN_COVERAGE)
# V5: a window keeps days ref - LOOKBACK .. ref - GAP, both ends included (store.window uses >= and <=).
WINDOW_DAYS = LOOKBACK - GAP + 1
PREDICTOR = _T.get("predictor", PREDICTOR)
if not os.environ.get("ORION_IGNORE_TUNED") and "clf__n_estimators" in PREDICTOR.get("params", {}):
    PREDICTOR = {**PREDICTOR, "params": {**PREDICTOR["params"],
                                         "clf__n_estimators": max(PREDICTOR["params"]["clf__n_estimators"],
                                                                  STABLE_TREES)}}
TEXT_MODEL_CFG = _T.get("text_model", TEXT_MODEL_CFG)
CALIBRATION = _T.get("calibration", CALIBRATION)
_KG = _T.get("kg", {})
SYMPTOM_PCT = _KG.get("symptom_pct", SYMPTOM_PCT)
MIN_PATTERN_SUPPORT = _KG.get("min_support", MIN_PATTERN_SUPPORT)
KG_METHOD = _KG.get("method", KG_METHOD)
PATTERN_SCORING = _KG.get("scoring", PATTERN_SCORING)
KG_K = _KG.get("k", KG_K)
# Onset = last few days vs the device's own earlier days; switched on only if study 9 adopts it.
ONSET = _T.get("features", {}).get("onset", False)
if ONSET:
    STATS = STATS + ("onset",)
    TREND_STATS = TREND_STATS | {"onset"}
    FEATURE_COLS = [f"{m}_{s}" for m in METRICS for s in STATS]
    EXTRA_FEATURE_COLS = [f"{m}_{s}" for m in EXTRA_METRICS for s in STATS]
# Device profile (static attributes), target-encoded inside the predictor; switched on only if study 10 adopts it.
PROFILE_COLS = list(PROFILE_ATTRS)
PROFILE = _T.get("features", {}).get("profile", False)
MODEL_COLS = FEATURE_COLS + (PROFILE_COLS if PROFILE else [])
METRIC_LABELS["profile"] = ("Device profile (model, make, chassis, OS)", "")
