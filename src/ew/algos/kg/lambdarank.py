"""Learned ranker of compare_v1: LightGBM LambdaRank over the candidate labels of an alert, on the scores of B1 (issue popularity), B2 (issue + hardware model), B3 (the PC's own last label) and the redesigned
PageRank (ew.compare_v1.kg builds the features). One query = one (PC, issue, alert day); one row per candidate label; relevance 1 for the label of the ticket that followed. Trained on the training weeks'
queries (features computed from the graph and tickets as of each alert day), scored on the validation queries."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np

from ew.algos import register
from ew.algos.base import KGRanker


@register("kg", "lambdarank")
class LambdaRankKG(KGRanker):
    def fit(self, training: Any, before_date: Any = None) -> "LambdaRankKG":
        """training: dict with X [rows, features], y [rows] 0/1, group [queries] (rows per query)."""
        import lightgbm as lgb
        p = {k: v for k, v in self.params.items() if k in ("num_leaves", "learning_rate", "min_data_in_leaf", "n_estimators", "feature_fraction", "lambda_l2")}
        self.model = lgb.LGBMRanker(objective="lambdarank", random_state=self.seed, n_jobs=int(self.params.get("n_jobs", 12)), verbose=-1, **p)
        self.model.fit(training["X"], training["y"], group=training["group"], eval_at=[3])
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        return self.model.predict(X)

    def rank(self, pc: str, issue: str, day: Any, k: int) -> List[Any]:
        raise NotImplementedError("the ranker scores feature matrices built by ew.compare_v1.kg")

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "objective": "lambdarank", "eval_at": 3, "features": "B1 share, B2 share and fallback flag, B3 own-last flag, PageRank score and rank, issue, counts"}

    def library_versions(self) -> Dict[str, str]:
        import lightgbm
        return {"lightgbm": lightgbm.__version__}
