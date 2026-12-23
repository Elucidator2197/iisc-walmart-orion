"""What a plain `make run` plans: the schedule of (contest, tier) steps and, per contest, scale and tier, the settings the recipe runs (steps.expected_settings), plus the sha256
of the recipe source files. Pinned before the round code (results/_runs/plain_plan_before.json); tests/unit/test_rounds_hashes.py recomputes it."""
import hashlib, json, sys
from pathlib import Path
from ew.contest.grid import expand_grid
from ew.core import config, paths
from ew.orchestrate import run_all, steps

def plan():
    root = paths.get_root()
    out = {"schedule": {str(t): [(e["contest"], tt) for e, tt in run_all.schedule(t)] for t in (1, 2)}, "expected": {}, "recipe_files": {}}
    for e in config.load_project_config()["run_order"]:
        n = e["contest"]
        for sc in ("smoke", "dev", "full"):
            for t in (1, 2):
                exp = steps.expected_settings(n, sc, t)
                out["expected"][f"{n}|{sc}|{t}"] = None if exp is None else [(s.candidate_name, json.dumps(s.params, sort_keys=True, default=str), s.tier) for s in exp]
        for sc, t in (("dev", 1), ("full", 1)):
            pass
    for f in ("src/ew/orchestrate/run_all.py", "src/ew/orchestrate/plan.py"):
        out["recipe_files"][f] = hashlib.sha256((root / f).read_bytes()).hexdigest()
    return out

if __name__ == "__main__":
    json.dump(plan(), open(sys.argv[1], "w"), default=str)
    print("written", sys.argv[1])
