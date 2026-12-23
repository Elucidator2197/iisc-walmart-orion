"""Run a detector contest or the fusion contest end to end: the engine's jobs, the report, the winner file, and (detectors) the score files.

  run_detectors(runner, provider, scale, tier, stage)   run the settings of the tier, write rows/report/winner.json (top1 and top3), then
                                                        write the out-of-fold score files of the top 3 settings (ew.detectors.scores)
  run_fusion(runner, scale, tier, stage)                run the combining methods on the saved score files and write winner.json
Nothing here changes a default: the outcome goes to winner.json and the user decides. Full runs are started by the user, never by a test.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ew.contest.grid import expand_grid
from ew.detectors import scores as SC
from ew.fusion import contest as FC


def run_detectors(runner, provider, scale: str = "dev", tier: int = 1, stage: int = 1, folds: Optional[List[str]] = None,
                  export: bool = True, max_seconds: Optional[float] = None, log=print, settings=None) -> Dict[str, Any]:
    """Settings of the tier (or the settings given) -> rows -> winner.json (winner, top1, top3) -> score files of the top 3 settings."""
    settings = settings if settings is not None else [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    SC.decide_detectors(runner.contest, rows, scale, runner.rules)
    if export and not stats["stopped"]:
        folds = folds or sorted(rows[(rows["scale"] == scale) & (rows["status"] == "ok")]["fold"].unique())
        stats["exported"] = SC.export_top3(runner.contest, provider, runner.candidates, rows, scale, folds, log=log)["ranking"]
    return stats


def run_fusion(runner, scale: str = "dev", tier: int = 1, stage: int = 1, max_seconds: Optional[float] = None, settings=None) -> Dict[str, Any]:
    """Tier settings (or the settings given) of the fusion contest -> rows -> winner.json against the best single detector on all rows."""
    settings = settings if settings is not None else [s for s in expand_grid(runner.contest_cfg) if s.tier <= tier]
    stats = runner.run_jobs(settings, scale, stage, max_seconds=max_seconds)
    rows = runner._finish(scale, stage, stats["stopped"])
    FC.decide_fusion(runner.contest, rows, scale, runner.rules)
    return stats
