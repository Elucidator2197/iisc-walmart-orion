"""The same random search for every algorithm: the settings are drawn from the algorithm's grid with a RandomState(seed) permutation of the full grid (the first N of the same permutation, so the list of 8 is the first
8 of the list of 16; a grid smaller than the budget is used whole). A resumable store keeps every result in a small json file as soon as it is finished; a rerun skips what is saved."""

from __future__ import annotations

import itertools
import json
from pathlib import Path
from typing import Any, Callable, Dict, List

import numpy as np

from ew.compare_v1 import settings as S


def full_grid(grid: Dict[str, List[Any]]) -> List[Dict[str, Any]]:
    keys = list(grid)
    return [dict(zip(keys, v)) for v in itertools.product(*[grid[k] for k in keys])]


def sample_settings(grid: Dict[str, List[Any]], n: int = S.N_SETTINGS, seed: int = S.SEED) -> List[Dict[str, Any]]:
    allv = full_grid(grid)
    if len(allv) <= n:
        return allv
    perm = np.random.RandomState(seed).permutation(len(allv))
    return [allv[i] for i in perm[:n]]


def sample_settings_16(grid: Dict[str, List[Any]], seed: int = S.SEED) -> List[Dict[str, Any]]:
    return sample_settings(grid, S.N_SETTINGS_BRIEF, seed)


def tag(setting: Dict[str, Any]) -> str:
    return "_".join(f"{k}={setting[k]}" for k in sorted(setting)).replace(" ", "").replace("(", "").replace(")", "").replace(",", "-")


class Store:
    """results/compare_v1/store/<part>/<name>/<key>.json"""

    def __init__(self, *parts: str):
        self.dir = S.sub("store", *parts)

    def path(self, key: str) -> Path:
        return self.dir / f"{key}.json"

    def has(self, key: str) -> bool:
        return self.path(key).exists()

    def get(self, key: str) -> Dict[str, Any]:
        return json.loads(self.path(key).read_text())

    def put(self, key: str, obj: Dict[str, Any]) -> None:
        tmp = self.path(key).with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, default=float, indent=1))
        tmp.replace(self.path(key))

    def cached(self, key: str, fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
        if self.has(key):
            return self.get(key)
        out = fn()
        self.put(key, out)
        return out
