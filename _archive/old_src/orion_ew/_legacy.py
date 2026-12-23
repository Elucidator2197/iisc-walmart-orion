"""Old flat module names -> new layered modules (orion_ew.<module> before the October 2026 restructure).

Saved models were pickled with the old names (orion_ew.calibration, orion_ew.memory, orion_ew.fusion), so those names
must keep resolving or the frozen models stop loading. The finder maps an old name to the SAME module object as the new
name (no copy), and only when the old name is imported. Four old names are not aliased because a layer package now has
that name: orion_ew.features, orion_ew.labels, orion_ew.evaluation, orion_ew.monitoring (see docs/ARCHITECTURE.md).
"""

import importlib
import importlib.abc
import importlib.util
import sys

LEGACY = {
    "orion_ew.ablation": "orion_ew.evaluation.ablation",
    "orion_ew.acquire": "orion_ew.data.acquire",
    "orion_ew.anonymise": "orion_ew.common.anonymise",
    "orion_ew.api": "orion_ew.serving.api",
    "orion_ew.backtest": "orion_ew.evaluation.backtest",
    "orion_ew.baselines": "orion_ew.evaluation.baselines",
    "orion_ew.beyond_type": "orion_ew.evaluation.beyond_type",
    "orion_ew.calibration": "orion_ew.models.calibration",
    "orion_ew.config": "orion_ew.common.config",
    "orion_ew.duplicates": "orion_ew.ticketside.duplicates",
    "orion_ew.error_analysis": "orion_ew.evaluation.error_analysis",
    "orion_ew.estimators": "orion_ew.models.estimators",
    "orion_ew.feedback": "orion_ew.serving.feedback",
    "orion_ew.feedback_sim": "orion_ew.evaluation.feedback_sim",
    "orion_ew.fleet_new_weeks": "orion_ew.evaluation.fleet_new_weeks",
    "orion_ew.frozen_eval": "orion_ew.evaluation.frozen_eval",
    "orion_ew.fusion": "orion_ew.ticketside.fusion",
    "orion_ew.graph": "orion_ew.explain.graph",
    "orion_ew.importance": "orion_ew.explain.importance",
    "orion_ew.ingest": "orion_ew.data.ingest",
    "orion_ew.issue_type": "orion_ew.models.issue_type",
    "orion_ew.kg_eval": "research.rq3_knowledge_graph.kg_eval",
    "orion_ew.kg_examples": "research.rq3_knowledge_graph.kg_examples",
    "orion_ew.kg_impact": "research.rq3_knowledge_graph.kg_impact",
    "orion_ew.kg_stats": "research.rq3_knowledge_graph.kg_stats",
    "orion_ew.linkability": "orion_ew.evaluation.linkability",
    "orion_ew.log_anomaly": "research.rq1_log_anomaly.log_anomaly",
    "orion_ew.log_fusion": "research.rq2_fusion.log_fusion",
    "orion_ew.log_lstm_grid": "research.rq1_log_anomaly.log_lstm_grid",
    "orion_ew.logs": "orion_ew.features.logs",
    "orion_ew.memory": "orion_ew.explain.memory",
    "orion_ew.metric_anomaly": "research.rq2_fusion.metric_anomaly",
    "orion_ew.model": "orion_ew.models.model",
    "orion_ew.model_card": "orion_ew.evaluation.model_card",
    "orion_ew.outcomes": "orion_ew.evaluation.outcomes",
    "orion_ew.predict": "orion_ew.serving.predict",
    "orion_ew.reports": "orion_ew.evaluation.reports",
    "orion_ew.retrieval_eval": "orion_ew.evaluation.retrieval_eval",
    "orion_ew.root_cause_eval": "orion_ew.evaluation.root_cause_eval",
    "orion_ew.shapley": "orion_ew.explain.shapley",
    "orion_ew.text_eval": "orion_ew.evaluation.text_eval",
    "orion_ew.triage": "orion_ew.ticketside.triage",
    "orion_ew.tuning": "orion_ew.selection",
    "orion_ew.tuning.calibration": "orion_ew.selection.calibration",
    "orion_ew.tuning.common": "orion_ew.selection.common",
    "orion_ew.tuning.final": "orion_ew.selection.final",
    "orion_ew.tuning.fusion_study": "orion_ew.selection.fusion_study",
    "orion_ew.tuning.kg": "orion_ew.selection.kg",
    "orion_ew.tuning.onset": "orion_ew.selection.onset",
    "orion_ew.tuning.predictor": "orion_ew.selection.predictor",
    "orion_ew.tuning.profile": "orion_ew.selection.profile",
    "orion_ew.tuning.root_cause": "orion_ew.selection.root_cause",
    "orion_ew.tuning.significance": "orion_ew.selection.significance",
    "orion_ew.tuning.text": "orion_ew.selection.text",
    "orion_ew.tuning.windows": "orion_ew.selection.windows",
    "orion_ew.vectordb": "orion_ew.ticketside.vectordb",
}


class _AliasLoader(importlib.abc.Loader):
    def __init__(self, target):
        self.target = target

    def create_module(self, spec):
        module = importlib.import_module(self.target)
        self._spec = module.__spec__
        return module

    def exec_module(self, module):
        module.__spec__ = self._spec      # keep the real module's spec; only the sys.modules key is an alias


class _AliasFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        new = LEGACY.get(name)
        if new is None:
            return None
        return importlib.util.spec_from_loader(name, _AliasLoader(new))


def install():
    if not any(isinstance(f, _AliasFinder) for f in sys.meta_path):
        sys.meta_path.append(_AliasFinder())
