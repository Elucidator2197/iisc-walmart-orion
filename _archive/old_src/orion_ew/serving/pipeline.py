#!/usr/bin/env python3
"""Orion Early Warning - run the full pipeline end to end.

  ingest -> labels -> features -> model -> graph -> memory -> predict -> vectordb -> triage -> shapley -> monitoring
  -> card   (vectordb: embed new tickets and upsert them into the Qdrant index; nothing is rebuilt)

Usage:
  python run_pipeline.py                 # reuse ingested Parquet if present
  python run_pipeline.py --refresh       # re-ingest raw SNOW + Orion JSONL first
  python run_pipeline.py --from model    # resume from a given step
  python run_pipeline.py --from predict --to predict   # one step (run_all.py uses slices of the pipeline)
"""

import argparse
import json
import time
from datetime import datetime

import pandas as pd

from orion_ew.common import config as C
from orion_ew.serving import feedback
from orion_ew.features import features
from orion_ew.explain import graph
from orion_ew.data import ingest
from orion_ew.labels import labels
from orion_ew.explain import memory
from orion_ew.models import model
from orion_ew.serving import predict
from orion_ew.ticketside import triage
from orion_ew.common.config import module_settings as _cfg

STEPS = _cfg("serving", "pipeline")["STEPS"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="re-ingest raw JSONL")
    ap.add_argument("--from", dest="start", choices=STEPS, default="ingest")
    ap.add_argument("--to", dest="stop", choices=STEPS, default=STEPS[-1], help="last step to run (run_all.py stages)")
    args = ap.parse_args()
    C.ARTIFACTS.mkdir(exist_ok=True)

    steps = STEPS[STEPS.index(args.start):STEPS.index(args.stop) + 1]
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
        elif step == "vectordb":
            import os
            os.environ.setdefault("HF_HUB_OFFLINE", "1")
            from orion_ew.ticketside import vectordb
            print("[vectordb] daily upsert of new tickets")
            vectordb.upsert_new()
        elif step == "shapley":
            from orion_ew.explain import shapley
            shapley.run()
        elif step == "monitoring":
            from orion_ew.monitoring import monitoring
            monitoring.run()
        elif step == "card":
            from orion_ew.evaluation import model_card
            from orion_ew.evaluation import reports
            reports.rq1_core()   # the card checks its AUC against this report
            if not (C.THESIS_OUT / "results" / "capacity.csv").exists():   # fresh install / demo
                reports.capacity()
            need = ["backtest.json", "lead_time.csv", "stability.csv", "permutation_importance_metrics.csv"]
            missing = [n for n in need if not (C.THESIS_OUT / "results" / n).exists()]
            if missing:
                print(f"[card] skipped: the model card quotes thesis reports not built yet ({', '.join(missing)}); "
                      "run scripts/regenerate_results.py first")
            else:
                model_card.run()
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
    print(f"\nPipeline complete in {sum(timings.values()):.0f}s. Dashboard: streamlit run app/dashboard/app.py")


if __name__ == "__main__":
    main()
