"""The runner of a round: the engine's ContestRunner with the round's folds, training weeks, survivors and tags.

It adds to the engine and does not replace it: `run_jobs` of the base class does the work (disk watchdog, one row per job, resume, predictions, hashes). What changes:
- the folds are the round's (R1: W38; R2: W37 and W39); the settings are the survivors when a survivors file is given;
- a screening round puts the round and K into the variant, so they are part of the job key and of `variant_json` of the row; the provider (ew.rounds.provider) takes them
  out again before the frame is read, and cuts the training rows to the K most recent weeks;
- every row carries the round and K in `params_json` ("round", "train_weeks"), selecting rounds included (their key is the plain key);
- NO time limit: `max_seconds` is refused, so no round target can ever trim a job (the engine's budget stays unused).
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

from ew.contest.grid import Setting
from ew.contest.provider import DataProvider
from ew.contest.runner import ContestRunner
from ew.core import config, hashing
from ew.predictor import contests
from ew.rounds import spec as S
from ew.rounds.provider import RoundProvider


class RoundRunner(ContestRunner):
    def __init__(self, *args: Any, spec: S.RoundSpec, **kwargs: Any):
        self.spec = spec
        super().__init__(*args, **kwargs)
        self._survivor_ids = {S.setting_id(e["candidate"], e["setting"]) for e in S.load_survivors(spec.survivors)} if spec.survivors else None

    def _base_row(self, key, setting, scale, stage, variant_json, fold, seed, frame_hash, data_hash, code_hash) -> Dict[str, Any]:
        row = super()._base_row(key, setting, scale, stage, variant_json, fold, seed, frame_hash, data_hash, code_hash)
        body = json.loads(row["params_json"])
        body["round"], body["train_weeks"] = self.spec.round, self.spec.train_weeks
        row["params_json"] = hashing.canonical_json(body)
        return row

    def chosen(self, settings: List[Setting]) -> List[Setting]:
        """The settings of the survivors file, in grid order; all of them without a file."""
        if self._survivor_ids is None:
            return list(settings)
        return [s for s in settings if S.setting_id(s.candidate_name, s.params) in self._survivor_ids]

    def run_jobs(self, settings: List[Setting], scale: str, stage: int, seeds: Optional[List[int]] = None, variant: Optional[Dict[str, Any]] = None,
                 max_seconds: Optional[float] = None, folds: Optional[List[str]] = None) -> Dict[str, Any]:
        if max_seconds is not None:
            raise ValueError("a round never sets a time limit: every job runs until it finishes")
        if self.spec.screening:
            variant = {**(variant or {}), "_round": self.spec.round, "_train_weeks": int(self.spec.train_weeks or 0)}
        return super().run_jobs(self.chosen(settings), scale, stage, seeds=seeds, variant=variant, max_seconds=None,
                                folds=list(self.spec.folds) if self.spec.folds else folds)


def has_dev_scale(contest: str) -> bool:
    return bool(next(e for e in config.load_project_config()["run_order"] if e["contest"] == contest).get("dev"))


def scale_for(contest: str, spec: S.RoundSpec) -> str:
    """The scale a round uses for a contest: the spec's, but a contest without a dev scale runs at full (its only scale)."""
    want = spec.scale or ("dev" if has_dev_scale(contest) else "full")
    return "full" if want == "dev" and not has_dev_scale(contest) else want


def make_round_runner(contest: str, spec: S.RoundSpec, provider: Optional[DataProvider] = None, project_cfg=None, contest_cfg=None, get_free_func=None) -> RoundRunner:
    """A RoundRunner for the contest. Build it inside `context.activate(spec)`: the store and the report folders of a screening round are chosen at construction."""
    project_cfg = project_cfg or config.load_project_config()
    contest_cfg = contest_cfg or config.load_contest_config(contest)
    inner = provider or contests.PROVIDERS.get(contest, contests.FrameProvider)()
    applies = contest not in config.load_section("rounds")["no_training_weeks"]
    wrapped = RoundProvider(inner, spec.train_weeks, applies) if (spec.screening or spec.train_weeks) else inner
    return RoundRunner(contest, wrapped, contests.FACTORIES[contest](contest_cfg), project_cfg, contest_cfg, run_id=f"{contest}_{spec.round}_{time.strftime('%Y%m%d_%H%M%S')}",
                       get_free_func=get_free_func, spec=spec)
