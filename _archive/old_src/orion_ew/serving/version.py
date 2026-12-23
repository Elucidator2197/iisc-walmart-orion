"""Which model version the dashboard and the API show: configs/serving.yaml SERVING_VERSION (env
ORION_SERVING_VERSION), v5 by default since 22 Oct; v4 stays selectable. Only re-points the paths the dashboard and
the API read (called once at their import); the v4 pipeline's own outputs in artifacts/ are never touched.
"""

import json
import os

from orion_ew.common import config as C


def version():
    return os.environ.get("ORION_SERVING_VERSION") or getattr(C, "SERVING_VERSION", "v4")


def apply():
    """v5: alert list from reports/v5/alerts.parquet and the model card of models/v5/CURRENT.json; everything the v5
    run does not rebuild (triage queue, knowledge-graph pages, population) keeps the v4 file."""
    v = version()
    if not v.startswith("v5"):
        return "v4"
    rep, mod = C.ROOT / "reports" / v, C.ROOT / "models" / v                  # v5, v5.1, ...
    if (rep / "alerts.parquet").exists():
        C.ALERTS = rep / "alerts.parquet"
    if (rep / "shap_alerts.parquet").exists():          # Shapley reasons per alert of the frozen v5 model
        C.SHAP_ALERTS = rep / "shap_alerts.parquet"
    cur = mod / "CURRENT.json"
    if cur.exists():
        card = mod / json.loads(cur.read_text())["folder"] / "model_card.json"
        if card.exists():
            C.MODEL_CARD_V5 = card
    return "v5"
