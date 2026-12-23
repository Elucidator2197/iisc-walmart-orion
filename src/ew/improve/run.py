"""Entry point of `python -m ew.run --experiment improve_v2_base [--improve I2=on,I5=on]`: the improvements enabled in configs/improvements.yaml plus the command-line override are run through the pipeline."""

from __future__ import annotations

from typing import Any, Dict, Optional

from ew.improve import pipeline as PI
from ew.improve import settings as S
from ew.improve import switches as SW


def run_experiment(name: str, algo: Optional[str] = None, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    ids = SW.enabled_ids()
    S.log(f"experiment {name}: improvements on = {ids or 'none (BASE)'}")
    return PI.run(ids)
