"""`make run TIER=1|2` (python -m ew run --tier N): every contest of configs/project.yaml `run_order`, unattended, resumable, one heavy job at a time.

Order: first the studies that can change the frame (warning gap, window), then the contests in layer order, `variants` last. TIER=2 does that for Tier 1 first (a
stored job is skipped), then again for Tier 2: the Tier-2 settings of every contest, and only after them the contests with `tier_min: 2` (the matched sequence detectors,
reported as "restricted, matched, not served", and extras), `variants` last again (`schedule`). A contest with a dev scale runs stage 1 (every Tier-N
setting at dev scale), the finalists and stage 2 at full scale with extra seeds for the best 3; a contest without a dev scale runs every Tier-N setting at full scale
(recipes: ew.orchestrate.steps). Resumable: a restart runs the same list, the engine skips every stored job key. The disk watchdog is in the engine (it stops the run
below the floor and says so in results/_status.json); a stopped contest stops the whole run. After every contest `ew audit` checks that nothing went unsaved, and at the
end once more for everything. Settings that `make plan` moved to Tier 2 (results/_trim.json) are skipped at TIER=1. The Makefile starts this under `caffeinate -i`.
Never needs an agent: it prints where the results go. Settings: configs/project.yaml.
"""

from __future__ import annotations

import time
import traceback
from typing import Any, Dict, List, Optional, Tuple

from ew.core import config
from ew.core.privacy import scrub_text
from ew.orchestrate import audit, guard, progress, steps


def _stopped(res: Any) -> bool:
    if isinstance(res, dict):
        return bool(res.get("stopped")) or any(_stopped(v) for v in res.values() if isinstance(v, dict))
    return False


def schedule(tier: int = 1, only: Optional[List[str]] = None) -> List[Tuple[Dict[str, Any], int]]:
    """The (run_order entry, tier) steps of a run, in order (AG8 decision 4).

    TIER=1: the contests with tier_min 1 in run_order order, `variants` last. TIER=2 does all of that first, then a second pass at Tier 2: every contest again with its
    Tier-2 settings, the contests with `tier_min: 2` (matched sequence detectors, extras) after all the others, `variants` last. So Tier-2 work begins only after every
    Tier-1 contest has finished, and the sequence detectors never take time from Tier 1."""
    entries = [e for e in config.load_project_config()["run_order"] if not only or e["contest"] in only]
    out: List[Tuple[Dict[str, Any], int]] = []
    for t in range(1, int(tier) + 1):
        body = sorted([e for e in entries if e["kind"] != "variants" and int(e.get("tier_min", 1)) <= t], key=lambda e: int(e.get("tier_min", 1)))     # stable sort
        out += [(e, t) for e in body] + [(e, t) for e in entries if e["kind"] == "variants"]
    return out


def run(tier: int = 1, only: Optional[List[str]] = None, log=print) -> Dict[str, Any]:
    guard.require_temp_root("run")                  # a test never starts a run on the real data and results (AG8 decision 3)
    todo = schedule(tier, only)
    started = time.strftime("%Y-%m-%dT%H:%M:%S")
    out: Dict[str, Any] = {}
    done_steps: List[Dict[str, Any]] = []
    halted = None
    for e, t in todo:
        name = e["contest"]
        progress.update(name, state="running", mode="run", tier=t)
        t0 = time.time()
        try:
            res = steps.run_one(name, "run", tier=t, log=log)
            state = "skipped" if str(res.get("status", "")).startswith("not built") else ("stopped" if _stopped(res) else "done")
            out[name] = {"state": state, "seconds": round(time.time() - t0, 1), "tier": t}
        except Exception:
            out[name] = {"state": "failed", "seconds": round(time.time() - t0, 1), "tier": t, "traceback": scrub_text(traceback.format_exc())}
        progress.update(name, state=out[name]["state"], mode="run", tier=t, seconds=out[name]["seconds"])
        a = audit.run(only=[name])
        out[name]["audit_ok"] = a["ok"]
        done_steps.append({"contest": name, "tier": t, "state": out[name]["state"], "seconds": out[name]["seconds"]})
        log(f"run {name} (Tier {t}): {out[name]['state']} in {out[name]['seconds']} s; audit {'ok' if a['ok'] else 'FAILED'}")
        if out[name]["state"] == "stopped":
            halted = name
            break
    final = audit.run()
    return {"tier": tier, "started": started, "finished": time.strftime("%Y-%m-%dT%H:%M:%S"), "contests": out, "steps": done_steps, "halted_at": halted,
            "failed": [k for k, v in out.items() if v["state"] == "failed"], "audit_ok": bool(final["ok"]), "audit": final}


def render(rec: Dict[str, Any]) -> str:
    lines = [f"run TIER={rec['tier']}: {len(rec['contests'])} contest(s), failed: {rec['failed'] or 'none'}, audit {'ok' if rec['audit_ok'] else 'FAILED (see results/_audit.json)'}"]
    if rec["halted_at"]:
        lines.append(f"stopped at {rec['halted_at']} (see results/_status.json); run again to continue")
    lines += ["results: results/<contest>/ (rows.parquet, winner.json, report.md, predictions/), results/_runs/, results/_status.json, results/_progress.json",
              "detector scores: data/features/detector_scores/; frames: data/cases/; `make status` to look, `make doctor` for failed or missing runs"]
    return "\n".join(lines)
