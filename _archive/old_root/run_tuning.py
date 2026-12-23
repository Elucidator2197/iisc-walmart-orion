#!/usr/bin/env python3
"""Orion Early Warning - product tuning (thin wrapper).

The studies run from src/orion_ew/selection/runner.py (layers: docs/ARCHITECTURE.md). Same arguments as before:
  python run_tuning.py                  # all studies, then apply to the pipeline
  python run_tuning.py --only fusion    # one study
  python run_tuning.py --no-apply       # do not re-run the pipeline afterwards
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

# runner sets ORION_IGNORE_TUNED and the BLAS thread variables before it loads the configuration
from orion_ew.selection.runner import main  # noqa: E402

if __name__ == "__main__":
    main()
