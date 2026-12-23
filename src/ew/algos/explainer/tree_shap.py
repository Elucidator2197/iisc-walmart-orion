"""TreeSHAP of an XGBoost booster (pred_contribs): the exact Shapley values of the trees, in the log-odds of the model, for one issue (explain_v1). The input matrix is the imputed one the booster was
scored with (the median imputer of the weekly models); a positive value pushes the issue's score up. Nothing is learned or random."""

from __future__ import annotations

from typing import Any, Dict, Sequence

import numpy as np

from ew.algos import register
from ew.algos.base import Explainer


@register("explainer", "tree_shap")
class TreeShap(Explainer):
    def fit(self, model: Any, columns: Sequence[str]) -> "TreeShap":
        self.booster = model
        self.columns = list(columns)
        self.model = model
        return self

    def explain(self, X: np.ndarray) -> np.ndarray:
        import xgboost as xgb
        out = np.empty((len(X), len(self.columns) + 1), dtype=np.float32)
        step = int(self.params.get("batch_rows", 20000))
        for a in range(0, len(X), step):
            dm = xgb.DMatrix(np.asarray(X[a:a + step], dtype=np.float32), missing=np.nan)
            out[a:a + step] = self.booster.predict(dm, pred_contribs=True)
        return out

    def resolved_params(self) -> Dict[str, Any]:
        return {**self.params, "output": "log-odds contribution per input, bias in the last column", "direction": "positive = pushes the issue's score up"}

    def library_versions(self) -> Dict[str, str]:
        import xgboost
        return {"xgboost": xgboost.__version__}
