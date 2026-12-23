"""Research modules for the thesis questions (not part of the product).

rq1_log_anomaly      RQ1: do unusual event-log sequences precede device trouble? (S2, B3)
rq2_fusion           RQ2: does fusing log features with telemetry metrics help? (S3, F5, B1)
rq3_knowledge_graph  RQ3: a knowledge graph across devices; its evaluation (S4, B4, F7, T35)

Run from the project root, e.g. `python -m research.rq1_log_anomaly.log_anomaly`. Research code may import the
product package (src/orion_ew); the product never imports research code.
"""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))
