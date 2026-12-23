"""Plug-in registry of the algorithms (direct_v1, 29 Oct 2026). See ew.algos.base for the three interfaces and docs/build_log/PLUGIN_GUIDE.md for how to add an algorithm.

    from ew import algos
    clf = algos.build("classifier", "xgboost", params=None, seed=0)       # params None = the default setting of configs/algorithms.yaml
    algos.names("classifier")                                               # registered names

The classes of src/ew/algos/<part>/<name>.py register themselves when their package is imported (`import_all`); the YAML entry (library, fixed parameters, grid, default) is read by `spec`.
"""

from __future__ import annotations

import importlib
import pkgutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Type

import yaml

from ew.algos.base import INTERFACES, Algorithm

_REGISTRY: Dict[str, Dict[str, Type[Algorithm]]] = {p: {} for p in INTERFACES}
_LOADED = False


def register(part: str, name: str):
    """Class decorator: `@register("classifier", "xgboost")`."""
    if part not in INTERFACES:
        raise ValueError(f"unknown part '{part}' (parts: {sorted(INTERFACES)})")

    def deco(cls: Type[Algorithm]) -> Type[Algorithm]:
        if not issubclass(cls, INTERFACES[part]):
            raise TypeError(f"{cls.__name__} must subclass {INTERFACES[part].__name__} to be a {part}")
        if name in _REGISTRY[part]:
            raise ValueError(f"{part} '{name}' is registered twice")
        cls.part, cls.name = part, name
        _REGISTRY[part][name] = cls
        return cls
    return deco


def import_all() -> None:
    """Import every module of src/ew/algos/<part>/ once, so that the classes register."""
    global _LOADED
    if _LOADED:
        return
    root = Path(__file__).parent
    for part in INTERFACES:
        pkg = importlib.import_module(f"ew.algos.{part}")
        for m in pkgutil.iter_modules([str(root / part)]):
            importlib.import_module(f"ew.algos.{part}.{m.name}")
    _LOADED = True


def names(part: str) -> List[str]:
    import_all()
    return sorted(_REGISTRY[part])


def get(part: str, name: str) -> Type[Algorithm]:
    import_all()
    if name not in _REGISTRY.get(part, {}):
        raise KeyError(f"no {part} named '{name}' (registered: {sorted(_REGISTRY.get(part, {}))}); add src/ew/algos/{part}/{name}.py and an entry in configs/algorithms.yaml")
    return _REGISTRY[part][name]


def config_path() -> Path:
    from ew.core import paths
    return paths.get_root() / "configs" / "algorithms.yaml"


def load_config() -> Dict[str, Any]:
    return yaml.safe_load(config_path().read_text(encoding="utf-8"))


def spec(part: str, name: str) -> Dict[str, Any]:
    """The YAML entry of an algorithm: library, fixed, grid, default."""
    cfg = load_config()
    try:
        return cfg[part][name]
    except KeyError:
        raise KeyError(f"configs/algorithms.yaml has no entry {part}.{name}")


def resolve_params(part: str, name: str, setting: Any = "default", overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """fixed + (default setting | a dict of parameters) + command-line overrides, in this order (later wins)."""
    s = spec(part, name)
    p: Dict[str, Any] = dict(s.get("fixed") or {})
    if setting in (None, "default"):
        p.update(s.get("default") or {})
    elif isinstance(setting, dict):
        p.update(setting)
    else:
        raise ValueError(f"setting must be 'default' or a dict of parameters, not {setting!r}")
    p.update(overrides or {})
    return p


def build(part: str, name: str, params: Optional[Dict[str, Any]] = None, seed: int = 0) -> Algorithm:
    """An algorithm object. `params` None = fixed + default setting of the YAML entry; a dict = those parameters on top of the fixed ones."""
    p = resolve_params(part, name, "default") if params is None else resolve_params(part, name, params)
    return get(part, name)(p, seed)


def library_versions(part: str, name: str) -> Dict[str, str]:
    import_all()
    return get(part, name)({}, 0).library_versions()
