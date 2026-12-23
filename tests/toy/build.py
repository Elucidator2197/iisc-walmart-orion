"""Build the toy runner from configs/contests/toy.yaml (tests only)."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from ew.contest.runner import ContestRunner
from ew.core import config
from tests.toy.failing import ToyFailingCandidate
from tests.toy.lr import ToyLRCandidate
from tests.toy.provider import ToyDataProvider
from tests.toy.rf import ToyRFCandidate


def make_runner(
    run_id: str,
    get_free_func: Optional[Callable[[], float]] = None,
    candidates: Optional[Dict[str, Any]] = None,
    provider: Optional[Any] = None,
    project_cfg: Optional[Dict[str, Any]] = None,
    contest_cfg: Optional[Dict[str, Any]] = None,
    clock: Optional[Callable[[], float]] = None,
) -> ContestRunner:
    project_cfg = project_cfg or config.load_project_config()
    contest_cfg = contest_cfg or config.load_contest_config("toy")
    thr = contest_cfg["thresholds"]["decision"]
    kwargs = {} if clock is None else {"clock": clock}
    return ContestRunner(
        contest="toy",
        provider=provider or ToyDataProvider(contest_cfg["provider"]),
        candidates=candidates or {
            "toy_lr": ToyLRCandidate(thr),
            "toy_rf": ToyRFCandidate(thr),
            "toy_failing": ToyFailingCandidate(),
        },
        project_cfg=project_cfg,
        contest_cfg=contest_cfg,
        run_id=run_id,
        get_free_func=get_free_func,
        **kwargs,
    )
