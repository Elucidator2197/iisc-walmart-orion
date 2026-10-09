#!/usr/bin/env python3
"""Orion Early Warning - run the full pipeline end to end.

  ingest -> labels -> features -> model -> graph -> memory -> predict -> triage

Usage:
  python run_pipeline.py                 # reuse ingested Parquet if present
  python run_pipeline.py --refresh       # re-ingest raw SNOW + Orion JSONL first
  python run_pipeline.py --from model    # resume from a given step
"""

import argparse
import json
import time
from datetime import datetime

import pandas as pd

from orion_ew import config as C
from orion_ew import feedback, features, graph, ingest, labels, memory, model, predict, triage

STEPS = ["ingest", "labels", "features", "model", "graph", "memory", "predict", "triage"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-ingest raw JSONL")
    ap.add_argument("--from", dest="start", choices=STEPS, default="ingest")
    args = ap.parse_args()
    C.ARTIFACTS.mkdir(exist_ok=True)

    steps = STEPS[STEPS.index(args.start):]
    if "ingest" in steps and not args.refresh and C.TELEMETRY.exists() and C.INCIDENTS.exists():
        steps.remove("ingest")
        print("[ingest] reusing existing Parquet (use --refresh to rebuild)")

    timings, store = {}, None
    for step in steps:
        t0 = time.time()
        if step == "ingest":
            ingest.run()
        elif step == "labels":
            labels.run()
        else:
            store = store or features.TelemetryStore()
            if step == "features":
                print("[features] building training windows")
                tr = features.build_training_set(store, pd.read_parquet(C.INCIDENTS),
                                                 pd.read_parquet(C.DEVICES), feedback.training_rows())
                features.population_stats(store, tr)
            elif step == "model":
                model.run(store)
            elif step == "graph":
                graph.run()
            elif step == "memory":
                memory.run(store)
            elif step == "predict":
                predict.run(store)
            elif step == "triage":
                triage.run(store)
        timings[step] = round(time.time() - t0, 1)
        print(f"  ({step} took {timings[step]}s)")

    with open(C.RUN_LOG, "w") as f:
        json.dump({"finished_at": datetime.now().isoformat(timespec="seconds"), "steps": timings}, f, indent=2)
    print(f"\nPipeline complete in {sum(timings.values()):.0f}s. Dashboard: streamlit run dashboard/app.py")


if __name__ == "__main__":
    main()
