"""Hyperparameter grid expansion for Orion Early Warning contests.

Expands candidate definitions from contest YAML into discrete settings.
Each setting specifies hyperparameter values, explicit Tier (1 or 2), and reference status.
Enforces Rule 8: All parameter values and Tier flags reside in YAML, never in code.

A candidate lists its settings in two ways (EXTENDED_GRIDS): `settings` (explicit, each one a dict) and `grids` (blocks that are expanded here). A grid block is
`{tier: 2, reference: false, fixed: {name: value}, params: {name: [values]}}`: the settings are the cross product of the lists in `params`, in the order the names and
values are written, each with the `fixed` values added. Grid settings come AFTER the explicit ones, so the ordinal of every earlier setting is unchanged, and a grid setting
equal to an earlier setting of the same candidate (same parameters) is left out: nothing is run twice and no existing setting changes id, value or Tier.
"""

from __future__ import annotations

import itertools
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class Setting:
    """A concrete hyperparameter configuration for a candidate."""
    candidate_name: str
    family: str
    params: Dict[str, Any]
    tier: int = 1
    reference: bool = False
    simplicity_rank: int = 1

    def __post_init__(self):
        if self.tier not in (1, 2):
            raise ValueError(f"Tier must be 1 or 2, got {self.tier}")


def _key(params: Dict[str, Any]) -> str:
    return json.dumps(params, sort_keys=True, default=str)


def _block_settings(cand_name: str, block: Dict[str, Any]) -> List[Dict[str, Any]]:
    """The parameter dicts of one grid block: the cross product of block['params'] (lists) with block['fixed'] added; names in the order written."""
    if not isinstance(block, dict) or not isinstance(block.get("params"), dict) or not block["params"]:
        raise ValueError(f"Grid block of {cand_name} must be a dictionary with a non-empty 'params' dictionary of lists")
    names = list(block["params"])
    for n in names:
        if not isinstance(block["params"][n], list) or not block["params"][n]:
            raise ValueError(f"Grid block of {cand_name}: '{n}' must be a non-empty list")
    fixed = dict(block.get("fixed") or {})
    out = []
    for combo in itertools.product(*[block["params"][n] for n in names]):
        p = dict(fixed)
        p.update(dict(zip(names, combo)))
        out.append(p)
    return out


def expand_grid(contest_cfg: Dict[str, Any]) -> List[Setting]:
    """Parse contest configuration and return all defined settings in YAML order.

    Parameters
    ----------
    contest_cfg : Dict[str, Any]
        Contest configuration loaded from configs/contests/<contest>.yaml.

    Returns
    -------
    List[Setting]
        All expanded settings in the exact sequence specified by the YAML.
    """
    settings: List[Setting] = []
    candidates_list = contest_cfg.get("candidates", [])

    for cand_entry in candidates_list:
        cand_name = cand_entry.get("name")
        family = cand_entry.get("family", cand_name)
        simplicity_rank = int(cand_entry.get("simplicity_rank", 1))

        # Check for settings / grid definition
        raw_settings = cand_entry.get("settings") or cand_entry.get("grid") or []
        blocks = cand_entry.get("grids") or []
        mine: List[Setting] = []
        if not raw_settings and not blocks:
            # Single default setting if neither settings nor grid is supplied
            params = cand_entry.get("params", {})
            tier = int(cand_entry.get("tier", 1))
            is_ref = bool(cand_entry.get("reference", False))
            mine.append(Setting(candidate_name=cand_name, family=family, params=params, tier=tier, reference=is_ref, simplicity_rank=simplicity_rank))

        for item in raw_settings:
            if not isinstance(item, dict):
                raise ValueError(f"Setting entry in {cand_name} must be a dictionary")
            params = item.get("params", {k: v for k, v in item.items() if k not in ("tier", "reference")})
            tier = int(item.get("tier", cand_entry.get("tier", 1)))
            is_ref = bool(item.get("reference", cand_entry.get("reference", False)))
            mine.append(Setting(candidate_name=cand_name, family=family, params=params, tier=tier, reference=is_ref, simplicity_rank=simplicity_rank))

        seen = {_key(s.params) for s in mine}
        for block in blocks:
            for params in _block_settings(cand_name, block):
                k = _key(params)
                if k in seen:
                    continue
                seen.add(k)
                mine.append(Setting(candidate_name=cand_name, family=family, params=params, tier=int(block.get("tier", 2)),
                                    reference=bool(block.get("reference", False)), simplicity_rank=simplicity_rank))
        settings.extend(mine)

    return settings

