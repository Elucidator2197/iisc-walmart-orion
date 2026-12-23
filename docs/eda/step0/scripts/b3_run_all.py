"""Step 0 / B: run the profilers over the registry, one source at a time (one heavy job at a time).

Usage: python -I b3_run_all.py [--max-mb N] [--min-mb N] [--only SUBSTR] [--force]
Skips sources that already have _work/stats/<id>.json. Stops (and says so in run.log) if free disk < 15 GB.
"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

HERE = os.path.dirname(os.path.abspath(__file__))
PY = sys.executable


def arg(name, default=None):
    if name in sys.argv:
        return sys.argv[sys.argv.index(name) + 1]
    return default


def main():
    max_mb = float(arg("--max-mb", 1e12))
    min_mb = float(arg("--min-mb", -1))
    only = arg("--only")
    force = "--force" in sys.argv
    reg = load_registry()
    todo = [r for r in reg if r.get("role") == "data" and min_mb < r["bytes"] / 1e6 <= max_mb and (only is None or only in r["id"])]
    todo.sort(key=lambda r: (r["bytes"], r["id"]))
    nw, wk = int(arg("--workers", 1)), int(arg("--worker", 0))
    if nw > 1:  # balanced split of the not-yet-done sources, biggest first
        pend = sorted([r for r in todo if not os.path.exists(os.path.join(WORK, "stats", f"{r['id']}.json"))],
                      key=lambda r: -r["bytes"])
        load = [0] * nw
        mine = []
        for r in pend:
            k = load.index(min(load))
            load[k] += r["bytes"]
            if k == wk:
                mine.append(r)
        todo = sorted(mine, key=lambda r: r["bytes"])
    log(f"batch start: {len(todo)} sources (min_mb={min_mb}, max_mb={max_mb}, only={only})")
    t0 = time.time()
    for i, r in enumerate(todo):
        marker = os.path.join(WORK, "stats", f"{r['id']}.json")
        if os.path.exists(marker) and not force:
            continue
        try:
            g = check_disk()
        except StopRun as e:
            log(f"STOP: {e}")
            sys.exit(3)
        script = "b1_profile.py" if r["fmt"] in ("parquet", "csv", "jsonl") else "b2_profile_other.py"
        log(f"[{i + 1}/{len(todo)}] {r['id']} ({r['fmt']}, {r['n_files']} files, {r['bytes'] / 1e6:,.1f} MB; free disk {g:.1f} GB)")
        t = time.time()
        orion_like = (r["zone"] in ("raw_orion", "store_fleet") or "fleet_names" in r["id"]
                      or (r["archive"] and ("fleet" in r["id"] or "daily" in r["id"])))
        env = dict(os.environ, STEP0_LITE="0")
        if orion_like and r["bytes"] > 300e6:
            env["STEP0_SAMPLE_MOD"] = "20"   # Orion: 1-in-20 PC sample; dates/weeks/row counts stay full-data
        p = subprocess.run([PY, "-I", os.path.join(HERE, script), r["id"]] + (["--force"] if force else []), env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        if p.returncode != 0:
            log(f"  FAILED rc={p.returncode}: {p.stderr[-600:]}")
            os.makedirs(os.path.join(WORK, "stats"), exist_ok=True)
            import json
            json.dump({"id": r["id"], "error": f"subprocess rc={p.returncode}: {p.stderr[-400:]}"}, open(marker, "w"))
            open(os.path.join(DICT, f"{r['id']}.md"), "w").write(
                f"# {r['id']}\n\n## COULD NOT BE PROFILED\n\nExact error (subprocess exit {p.returncode}):\n\n```\n{p.stderr[-800:]}\n```\n")
        log(f"  took {time.time() - t:.0f}s")
    log(f"batch finished in {(time.time() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()
