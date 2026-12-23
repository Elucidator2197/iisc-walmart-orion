"""Reads configs/improvements.yaml and the command-line override (`--improve I2=on,I5=off`). `active()` lists the enabled improvements in id order; nothing else in the pipeline looks at the file."""

from __future__ import annotations

import importlib
from typing import Any, Dict, List, Optional

import yaml

from ew.core import paths

_CLI: Dict[str, bool] = {}
_REGISTRY: Dict[str, Any] = {}


def config_path():
    return paths.get_root() / "configs" / "improvements.yaml"


def load() -> Dict[str, Dict[str, Any]]:
    return yaml.safe_load(config_path().read_text())


def set_cli(spec: Optional[str]) -> None:
    """spec = 'I2=on,I5=on' (on/off/true/false/1/0); replaces any earlier override."""
    _CLI.clear()
    for part in [p for p in (spec or "").replace(" ", "").split(",") if p]:
        k, _, v = part.partition("=")
        if k.partition("@")[0] not in load():
            raise SystemExit(f"unknown improvement {k!r}; known: {sorted(load())}")
        _CLI[k] = v.lower() in ("on", "true", "1", "yes")


def enabled_ids(override: Optional[Dict[str, bool]] = None) -> List[str]:
    cfg = load()
    out = []
    for k, v in sorted(cfg.items()):
        on = bool(v.get("enabled", False))
        if k in _CLI:
            on = _CLI[k]
        if override is not None and k in override:
            on = override[k]
        if on:
            out.append(k)
    for k, on in list(_CLI.items()) + list((override or {}).items()):         # variants such as I5@driver_w26_31 (replace the plain entry)
        if "@" in k and on:
            out = [x for x in out if x != k.partition("@")[0]] + [k]
    return sorted(out)


def tag(ids: List[str]) -> str:
    return "base" if not ids else "_".join(ids).replace("@", "_")


def settings_of(iid: str) -> Dict[str, Any]:
    """Settings of an improvement; `I5@driver_w26_31` = the entry's settings updated with its `variants: {driver_w26_31: {...}}` block."""
    base, _, var = iid.partition("@")
    cfg = load()[base]
    out = dict(cfg.get("settings") or {})
    if var:
        out.update((cfg.get("variants") or {})[var])
    return out


def get(iid: str):
    """The improvement object (module src/ew/improve/<module>.py, class `Improvement`)."""
    if iid not in _REGISTRY:
        cfg = load()[iid.partition("@")[0]]
        mod = importlib.import_module(f"ew.improve.{cfg['module']}")
        _REGISTRY[iid] = mod.Improvement(settings_of(iid))
    return _REGISTRY[iid]


def active(override: Optional[Dict[str, bool]] = None) -> List[Any]:
    return [get(i) for i in enabled_ids(override)]
