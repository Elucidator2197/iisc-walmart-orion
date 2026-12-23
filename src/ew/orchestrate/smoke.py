"""`make smoke` (gate G4): every contest of run_order, in order, on the 1% slice at smoke scale, one fold each (two for the predictor: the calibration and list
contests learn from earlier weeks). Writes results/<contest>/ for all of them and results/_smoke.json with the seconds of each contest and the total; the total
must be under `smoke_minutes` (30). A contest that raises is recorded as failed with its traceback and the chain goes on; the exit code is 1 if any failed.
Detector score files go to data/features/detector_scores/_smoke/ so a full-scale run is never overwritten. Settings: configs/project.yaml (run_order).
"""

from __future__ import annotations

import json
import time
import traceback
from typing import Any, Dict, List, Optional

from ew.core import config, paths
from ew.core.privacy import scrub_text
from ew.orchestrate import guard, progress, steps

SMOKE_MINUTES = 30


def run(only: Optional[List[str]] = None, log=print, minutes: float = SMOKE_MINUTES) -> Dict[str, Any]:
    guard.require_temp_root("smoke")                # a test never runs the chain on the real data and results (AG8 decision 3)
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    todo = [c for c in order if not only or c in only]
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    t_all = time.time()
    out: Dict[str, Any] = {}
    for name in todo:
        progress.update(name, state="running", mode="smoke")
        t0 = time.time()
        try:
            res = steps.run_one(name, "smoke", tier=1, log=log)
            state = "skipped" if res.get("status", "").startswith("not built") else "done"
            out[name] = {"state": state, "seconds": round(time.time() - t0, 1), "result": res}
        except Exception:
            out[name] = {"state": "failed", "seconds": round(time.time() - t0, 1), "traceback": scrub_text(traceback.format_exc())}
        progress.update(name, state=out[name]["state"], mode="smoke", seconds=out[name]["seconds"])
        log(f"smoke {name}: {out[name]['state']} in {out[name]['seconds']} s")
    total = round(time.time() - t_all, 1)
    rec = {"started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%S"), "seconds": total, "limit_minutes": minutes, "within_limit": total <= minutes * 60,
           "failed": [k for k, v in out.items() if v["state"] == "failed"], "contests": out}
    p = paths.get_smoke_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(rec, indent=1, default=str), encoding="utf-8")
    tmp.replace(p)
    with (p.parent / "_smoke_runs.jsonl").open("a", encoding="utf-8") as fh:             # every run is kept: a resumed run is much faster than a cold one
        fh.write(json.dumps({k: rec[k] for k in ("started", "finished", "seconds", "within_limit", "failed")}) + "\n")
    return rec
