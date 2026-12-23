"""The active round and where its files go.

A screening round (R0, R1, R2) writes everything of a contest under results/<contest>/rounds/<round>/ (rows, predictions, reports, winner files) and the detector score files
under data/features/detector_scores/_<round>/, so a screening row can never reach the tables the selector reads. The redirect is a context manager that replaces
ew.core.paths.get_results_dir for its length and sets EW_SCORES_SCOPE (an existing hook of ew.core.paths); ew/core and ew/contest are not edited, because their files are in
the code hash of every stored row. R3 and R4 write to the usual places (a job of R3 is the job a plain dev run is, key and all).
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator, Optional

from ew.core import paths
from ew.rounds.spec import RoundSpec

_ACTIVE: Optional[RoundSpec] = None


def active() -> Optional[RoundSpec]:
    return _ACTIVE


def round_dir(contest: str, round_id: str):
    return paths.get_results_dir(contest) / "rounds" / round_id


@contextmanager
def activate(spec: RoundSpec) -> Iterator[RoundSpec]:
    global _ACTIVE
    prev, orig = _ACTIVE, paths.get_results_dir
    prev_scope = os.environ.get(paths.SCORES_SCOPE_ENV)
    _ACTIVE = spec
    if spec.screening:
        def scoped(contest: Optional[str] = None):
            base = orig(contest)
            return base / "rounds" / spec.round if contest else base
        paths.get_results_dir = scoped
        os.environ[paths.SCORES_SCOPE_ENV] = spec.round
    try:
        yield spec
    finally:
        paths.get_results_dir = orig
        if prev_scope is None:
            os.environ.pop(paths.SCORES_SCOPE_ENV, None)
        else:
            os.environ[paths.SCORES_SCOPE_ENV] = prev_scope
        _ACTIVE = prev
