#!/usr/bin/env python3
"""Orion Early Warning - run the full pipeline (thin wrapper).

The pipeline itself is src/orion_ew/serving/pipeline.py (layers: docs/ARCHITECTURE.md). Same arguments as before:
  python run_pipeline.py                 # reuse ingested Parquet if present
  python run_pipeline.py --refresh       # re-ingest raw SNOW + Orion JSONL first
  python run_pipeline.py --from model    # resume from a given step
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from orion_ew.serving.pipeline import main  # noqa: E402

if __name__ == "__main__":
    main()
