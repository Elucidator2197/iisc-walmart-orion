"""What the freeze fits: the setting of each variant, read from the winner files (PLAN 7.7).

B      the winner of the predictor contest (family and parameters; ew.freeze.model_b raises the trees of a forest to the production number).
A+B    the winner of the A+B contest when it was adopted (family, parameters and the chosen score set); when it was not adopted there is nothing to fit and the reason
       is kept.
A      the best fusion of the fusion contest (method and input set; fitted whether or not it beat the best single detector: the variants contest decides what is served).
The detectors behind A and A+B are the first `n` entries of the `top3` list of each detector contest's winner file (n = 1 for top1, 3 for top3), in the order the
contests exported their score files; the columns are named the way ew.predictor.a_plus_b names them. Nothing here fits or writes anything.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ew.contest import results
from ew.core import config, paths
from ew.fusion import contest as fusion_contest
from ew.predictor import a_plus_b as AB

NOT_ADOPTED = "not adopted: no score set passed the add-on rule in the test of the A+B contest, so B stays and there is no A+B model to fit"


@dataclass(frozen=True)
class DetectorRef:
    """One detector setting that feeds A or A+B."""
    contest: str
    detector_id: str
    candidate: str
    setting: Any

    @property
    def column(self) -> str:
        return AB.col_name(self.contest, self.detector_id)


@dataclass
class Plan:
    """The fit of one variant. `adopted` False means nothing is fitted (`reason` says why)."""
    variant: str
    contest: str
    adopted: bool
    reason: str = ""
    family: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    score_set: str = ""
    inputs: str = ""
    detectors: List[DetectorRef] = field(default_factory=list)
    metric_contest: str = ""
    log_contest: str = ""


def read_winner(contest: str, scale: str) -> Optional[Dict[str, Any]]:
    p = paths.get_winner_path(contest, scale)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def ranking_from_winners(contests: List[str], scale: str) -> Dict[str, List[str]]:
    """{contest: [detector ids, best first]} from the `top3` lists of the detector winners (what ranking.json held when the winners were written)."""
    out: Dict[str, List[str]] = {}
    for c in contests:
        body = read_winner(c, scale)
        if body is None or not (body.get("top5") or body.get("top3")):
            raise FileNotFoundError(f"the winner file of {c} at scale {scale} lists no top detectors: run the detector contests first")
        out[c] = [t["detector_id"] for t in (body.get("top5") or body["top3"])]
    return out


def detector_refs(columns: List[tuple], scale: str) -> List[DetectorRef]:
    """DetectorRef of each (contest, detector id) pair, looked up in the `top3` entries of that contest's winner file."""
    found: Dict[tuple, DetectorRef] = {}
    for c in sorted({c for c, _ in columns}):
        w = read_winner(c, scale) or {}
        for t in (w.get("top5") or w.get("top3", [])):
            found[(c, t["detector_id"])] = DetectorRef(c, t["detector_id"], t["candidate"], t["setting"])
    missing = [c for c in columns if c not in found]
    if missing:
        raise KeyError(f"detector(s) {missing} are not in the top3 list of their winner file")
    return [found[c] for c in columns]


def plan_b(scale: str, fcfg: Dict[str, Any]) -> Plan:
    contest = fcfg["models"]["B"]
    body = read_winner(contest, scale)
    chosen = results.chosen_setting(contest, body) if body else None
    if chosen is None:
        return Plan("B", contest, False, f"the winner file of {contest} at scale {scale} names no setting")
    return Plan("B", contest, True, family=chosen["family"], params=dict(chosen["params"]))


def plan_ab(scale: str, fcfg: Dict[str, Any]) -> Plan:
    contest = fcfg["models"]["A+B"]
    body = read_winner(contest, scale)
    if body is None:
        return Plan("A+B", contest, False, f"the winner file of {contest} at scale {scale} does not exist")
    if not body.get("adopted"):
        return Plan("A+B", contest, False, body.get("note") or NOT_ADOPTED)
    chosen = results.chosen_setting(contest, body)
    if chosen is None:
        return Plan("A+B", contest, False, f"{contest} is adopted but its finalist rerun has no winner at scale {scale}")
    cfg = config.load_contest_config(contest)
    params = {k: v for k, v in chosen["params"].items() if k not in ("score_set", "part")}
    score_set = chosen["params"]["score_set"]
    rank = ranking_from_winners(list(cfg["a_plus_b"]["detector_contests"]), scale)
    cols = AB.score_columns(score_set, cfg["a_plus_b"], rank)
    return Plan("A+B", contest, True, family=chosen["family"], params=params, score_set=score_set, detectors=detector_refs(cols, scale))


def plan_a(scale: str, fcfg: Dict[str, Any]) -> Plan:
    contest = fcfg["models"]["A"]
    body = read_winner(contest, scale)
    chosen = results.chosen_setting(contest, body) if body else None
    if chosen is None:
        return Plan("A", contest, False, f"the winner file of {contest} at scale {scale} names no best fusion")
    f = config.load_contest_config(contest)["fusion"]
    params = dict(chosen["params"])
    inputs = "top3" if chosen["candidate"] == "stacking" else params["inputs"]          # the rule of ew.fusion.contest.FusionCandidate
    rank = ranking_from_winners([f["metric_contest"], f["log_contest"]], scale)
    cols = fusion_contest.input_columns(inputs, f, rank)
    refs = detector_refs(cols["metric"] + cols["log"], scale)
    return Plan("A", contest, True, family=chosen["candidate"], params={k: v for k, v in params.items() if k != "inputs"}, inputs=inputs, detectors=refs,
                metric_contest=f["metric_contest"], log_contest=f["log_contest"])


def load_plans(scale: str, fcfg: Dict[str, Any]) -> Dict[str, Plan]:
    """{variant: Plan} for B, A+B and A, in the order the freeze fits them (the detector-free model first)."""
    return {"B": plan_b(scale, fcfg), "A+B": plan_ab(scale, fcfg), "A": plan_a(scale, fcfg)}
