"""23-R shared helpers: the 21-Q code (q_common) plus an output folder of its own. Read-only on saved results."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "EXAMINER_21Q_scripts"))
sys.path.insert(0, str(ROOT / "docs" / "build_log" / "EXAMINER_21Q3_scripts"))
from q_common import *          # noqa: F401,F403,E402
OUT23 = ROOT / "reports" / "reconcile_23r"
OUT23.mkdir(parents=True, exist_ok=True)
