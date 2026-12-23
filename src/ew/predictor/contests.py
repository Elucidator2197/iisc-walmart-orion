"""Build the runner of a contest by name: provider, candidates, configuration (predictor, macs, gap, window, ...).

Every contest is a YAML file in configs/contests/ plus a candidate factory registered here. The engine (ew.contest.runner)
runs the jobs, stores every row and predictions, and writes status files. This module only wires them together.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional

from ew.cases.provider import FrameProvider
from ew.contest.candidate import Candidate
from ew.contest.runner import ContestRunner
from ew.core import config
from ew.predictor import a_plus_b, addon_contest, extras, families, issue_type, macs, post, studies, variant_candidates

FACTORIES: Dict[str, Callable[[Dict[str, Any]], Dict[str, Candidate]]] = {
    "predictor": families.make_family_candidates,
}
PROVIDERS: Dict[str, Callable[[], Any]] = {}
for _name in ("gap", "window", "learning_curve"):
    FACTORIES[_name] = studies.make_study_candidates
FACTORIES["addons"] = addon_contest.make_addon_candidates
FACTORIES["a_plus_b"] = a_plus_b.make_a_plus_b_candidates
FACTORIES["extras"] = extras.make_extras_candidates
FACTORIES["issue_type"] = issue_type.make_issue_candidates
FACTORIES["macs"] = families.make_family_candidates
PROVIDERS["macs"] = macs.mac_provider
FACTORIES["calibration"] = post.make_calibration_candidates
FACTORIES["lists"] = post.make_list_candidates
PROVIDERS["calibration"] = post.saved_provider("calibration")
PROVIDERS["lists"] = post.saved_provider("lists")
FACTORIES["variants"] = variant_candidates.make_variant_candidates         # AG8: B, A+B and A scored from the saved predictions of their winners
PROVIDERS["variants"] = variant_candidates.VariantsProvider


def register(name: str, candidates: Callable[[Dict[str, Any]], Dict[str, Candidate]],
             provider: Optional[Callable[[], Any]] = None) -> None:
    """Register a contest's candidate factory (and provider factory if it is not the plain frame provider)."""
    FACTORIES[name] = candidates
    if provider is not None:
        PROVIDERS[name] = provider


def make_runner(contest: str, run_id: Optional[str] = None, provider=None, project_cfg=None, contest_cfg=None,
                get_free_func=None, clock=None, readonly: bool = False) -> ContestRunner:
    """A ContestRunner for the named contest. readonly=True gives a runner that only works out the current hashes (ew.contest.current): it writes nothing and runs nothing."""
    project_cfg = project_cfg or config.load_project_config()
    contest_cfg = contest_cfg or config.load_contest_config(contest)
    provider = provider or PROVIDERS.get(contest, FrameProvider)()
    kwargs = {} if clock is None else {"clock": clock}
    return ContestRunner(contest, provider, FACTORIES[contest](contest_cfg), project_cfg, contest_cfg, run_id=run_id,
                         get_free_func=get_free_func, readonly=readonly, **kwargs)


# ---- AG5: detector contests ----
def _detector_candidates(cfg):
    from ew.detectors.candidates import make_candidates
    return make_candidates(cfg)


def _log_candidates(cfg):
    """Log detectors: the sequence detectors read template events of the PCs of the frame. `detectors.events_tag` names the tag of a real run (full: every PC with text); a smoke run
    (EW_SCORES_SCOPE=smoke, set by `make smoke`) always reads the tag `smoke`, the PCs of the 1% slice (STEP 3C: the YAML said smoke for every run, so a round would have read 1% of the PCs)."""
    import os
    from ew.cases import frame as FR
    from ew.cases import provider as P
    from ew.core import paths
    from ew.detectors.candidates import make_candidates
    from ew.detectors.log import events
    holder = {}

    def provider(params):
        tag = "smoke" if os.environ.get(paths.SCORES_SCOPE_ENV) == "smoke" else cfg["detectors"]["events_tag"]
        if tag not in holder:
            f = P.ensure_frame(FR.FrameSettings(), "smoke" if tag == "smoke" else "full")
            holder[tag] = events.seq_provider(tag, set(f["pc_key"]))
        return holder[tag](params)
    return make_candidates(cfg, provider)


FACTORIES["metric_detectors"] = _detector_candidates
FACTORIES["log_detectors"] = _log_candidates


def _log_provider():
    from ew.detectors.log.provider import LogProvider                      # STEP 3B: the event-ID lookup is part of the frame hash
    return LogProvider()


PROVIDERS["log_detectors"] = _log_provider


def _fusion_candidates(cfg):
    from ew.fusion.contest import make_fusion_candidates
    return make_fusion_candidates(cfg)


FACTORIES["fusion"] = _fusion_candidates


def _restricted_provider():
    from ew.core import config
    from ew.detectors.log.restricted import RestrictedProvider
    return RestrictedProvider(matched=bool(config.load_contest_config("seq_detectors").get("population", {}).get("matched", False)))


FACTORIES["seq_detectors"] = _log_candidates
PROVIDERS["seq_detectors"] = _restricted_provider


# ---- AG6: ticket side ----
def _label_provider():
    from ew.classifiers.label_data import LabelProvider
    return LabelProvider()


def _label_candidates(cfg):
    from ew.classifiers.label_text import make_label_candidates
    return make_label_candidates(cfg)


FACTORIES["label_classifier"] = _label_candidates
PROVIDERS["label_classifier"] = _label_provider


def _fix_provider():
    from ew.classifiers.fix_data import FixProvider
    return FixProvider()


def _fix_candidates(cfg):
    from ew.classifiers.fix_text import make_fix_candidates
    return make_fix_candidates(cfg)


FACTORIES["fix_classifier"] = _fix_candidates
PROVIDERS["fix_classifier"] = _fix_provider


def _vector_provider():
    from ew.explain.vector import VectorProvider
    return VectorProvider()


def _vector_candidates(cfg):
    from ew.explain.hnsw_index import make_vector_candidates
    return make_vector_candidates(cfg)


FACTORIES["vectordb"] = _vector_candidates
PROVIDERS["vectordb"] = _vector_provider


def _retrieval_provider():
    from ew.explain.retrieval import RetrievalProvider
    return RetrievalProvider()


def _retrieval_candidates(cfg):
    from ew.explain.retrieval import make_retrieval_candidates
    return make_retrieval_candidates(cfg)


FACTORIES["retrieval"] = _retrieval_candidates
PROVIDERS["retrieval"] = _retrieval_provider


def _duplicates_provider():
    from ew.explain.duplicates import DuplicatesProvider
    return DuplicatesProvider()


def _duplicates_candidates(cfg):
    from ew.explain.duplicates import make_duplicate_candidates
    return make_duplicate_candidates(cfg)


FACTORIES["duplicates"] = _duplicates_candidates
PROVIDERS["duplicates"] = _duplicates_provider


def _kg_provider():
    from ew.explain.kg.provider import KGProvider
    return KGProvider()


def _kg_candidates(cfg):
    from ew.explain.kg.contest import make_kg_candidates
    return make_kg_candidates(cfg)


FACTORIES["kg"] = _kg_candidates
PROVIDERS["kg"] = _kg_provider


def _triage_provider():
    from ew.triage.data import TriageProvider
    return TriageProvider()


def _triage_candidates(cfg):
    from ew.triage.contest import make_triage_candidates
    return make_triage_candidates(cfg)


FACTORIES["ticket_triage"] = _triage_candidates               # STEP 3B: the 16 ways of fusing the ticket text score with the telemetry risk (PLAN 8.6)
PROVIDERS["ticket_triage"] = _triage_provider


# ---- Issue B (28 Oct 2026): round 1 and round 2. Their own packages hold the candidate and the provider (ew.issue_b, ew.issue_b2).
def _issue_b_candidates(cfg):
    from ew.issue_b.candidate import IssueBCandidate
    return {c["name"]: IssueBCandidate(c["family"], int(c.get("simplicity_rank", 1))) for c in cfg["candidates"]}


def _issue_b_provider():
    from ew.issue_b.provider import IssueBProvider
    return IssueBProvider()


def _issue_b2_candidates(cfg):
    from ew.issue_b2.candidate import IssueB2Candidate
    return {c["name"]: IssueB2Candidate(c["family"], int(c.get("simplicity_rank", 1))) for c in cfg["candidates"]}


def _issue_b2_provider():
    from ew.issue_b2.provider import IssueB2Provider
    return IssueB2Provider()


register("issue_b", _issue_b_candidates, _issue_b_provider)
register("issue_b2", _issue_b2_candidates, _issue_b2_provider)


# ---- frame_v3, frame_v3b and direct_v1 (29 Oct 2026). frame_v3 / frame_v3b are the sentinel-fixed frame and its Wi-Fi / battery fixes (packages of their own); direct_v1 (the DIRECT architecture, one
# model per issue) fits through ew.direct and uses the frame_v3b candidate and provider only for the registry, the smoke and the docs.
def _frame_v3_candidates(cfg):
    from ew.frame_v3.candidate import FrameV3Candidate
    return {c["name"]: FrameV3Candidate(c["family"], int(c.get("simplicity_rank", 1))) for c in cfg["candidates"]}


def _frame_v3_provider():
    from ew.frame_v3.provider import FrameV3Provider
    return FrameV3Provider()


def _frame_v3b_candidates(cfg):
    from ew.frame_v3b.candidate import FrameV3bCandidate
    return {c["name"]: FrameV3bCandidate(c["family"], int(c.get("simplicity_rank", 1))) for c in cfg["candidates"]}


def _frame_v3b_provider():
    from ew.frame_v3b.provider import FrameV3bProvider
    return FrameV3bProvider()


register("frame_v3", _frame_v3_candidates, _frame_v3_provider)
register("frame_v3b", _frame_v3b_candidates, _frame_v3b_provider)
register("direct_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("direct_daily_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("mixed_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("mixed_v2", _frame_v3b_candidates, _frame_v3b_provider)
register("kg_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("explain_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("tiers_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("seq_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("kg_v2", _frame_v3b_candidates, _frame_v3b_provider)
register("compare_v1", _frame_v3b_candidates, _frame_v3b_provider)
register("direct_mix_v1", _frame_v3b_candidates, _frame_v3b_provider)
