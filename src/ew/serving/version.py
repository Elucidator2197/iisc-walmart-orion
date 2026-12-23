"""Which variant is served: results/variants/winner.json (written by the variants contest, decision 9 of the plan); until it exists, B (the direct model).

The file names the variant under `served` ("B", "A", "A+B"); older files may use `variant` or `winner`. VARIANT_CONTEST maps a variant to the contest whose saved predictions
and winner the API and the dashboard read (configs/contests/variants.yaml: B -> predictor, A+B -> a_plus_b, A -> fusion). Nothing here trains or writes anything.
"""

from __future__ import annotations

import json
from typing import Optional

from ew.core import config, paths

_VARIANTS = config.load_contest_config("variants")["variants"]
VARIANT_CONTEST = dict(_VARIANTS["sources"])
DEFAULT = str(_VARIANTS["default"])


def served_variant() -> str:
    p = paths.get_variants_winner_path()
    if p.is_file():
        body = json.loads(p.read_text(encoding="utf-8"))
        for key in ("served", "variant", "winner"):
            v = body.get(key)
            if isinstance(v, dict):
                v = v.get("variant") or v.get("name")
            if v in VARIANT_CONTEST:
                return v
    return DEFAULT


def contest_of(variant: Optional[str] = None) -> str:
    return VARIANT_CONTEST[variant or served_variant()]
