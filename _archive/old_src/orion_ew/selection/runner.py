#!/usr/bin/env python3
"""Orion Early Warning - product tuning: re-tune every component on the final data.

  1 windows -> 2 predictor -> 3 text model -> 4 knowledge graph -> 5 fusion -> 7 root-cause memory
  -> 8 calibration + tier cut-offs -> 6 final

Every combination is saved to outputs/tuning/ (summary + detailed + JSON per study). The chosen
settings are written to artifacts/tuned_params.json (+ artifacts/fusion.joblib), then the
pipeline is re-run so production uses them.

Usage:
  python run_tuning.py                  # all studies, then apply to the pipeline
  python run_tuning.py --only fusion    # one study (earlier decisions are read from saved results)
  python run_tuning.py --no-apply       # do not re-run the pipeline afterwards
Every run writes into a new folder outputs/tuning/runs/<date>[_<time>]/ (never reused; it starts as a copy of the
latest results so --only and the final study can read the earlier studies), with _run.json (studies run, seconds
per study, library versions, seed). When the run ends its files are copied to outputs/tuning/ (the latest).
"""

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from datetime import datetime

os.environ["ORION_IGNORE_TUNED"] = "1"   # studies always start from the untuned defaults
# Grid search already runs one process per core; stop each process from also spawning BLAS threads.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_var, "1")

from orion_ew.common import config as C  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402
from orion_ew.selection import calibration
from orion_ew.selection import common
from orion_ew.selection import final
from orion_ew.selection import fusion_study
from orion_ew.selection import kg
from orion_ew.selection import onset
from orion_ew.selection import predictor
from orion_ew.selection import profile
from orion_ew.selection import root_cause
from orion_ew.selection import significance
from orion_ew.selection import text
from orion_ew.selection import windows
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

LATEST = _paths("selection.runner")["LATEST"]
# v5 writes to outputs/tuning_v5 (and artifacts/v5/); the v4 tuning archive and production files are never touched.
if SP.v5():
    LATEST = SP.outputs()["tuning"]
    C.TUNED, C.FUSION = SP.outputs()["tuned_params"], SP.outputs()["fusion"]
    # v5: labels end at the v5 label cut-off (27 Sep), not v4's LABEL_END (13 Sep) - otherwise studies that cap cases
    # at LABEL_END (root-cause memory, features.label_last_day) would have no W38-W39 cases
    C.LABEL_END = SP.P["label_cutoff"]
    if os.environ.get("ORION_SMOKE") == "1":      # smoke run (one setting, fold 1): its own folders, never the real ones
        LATEST = LATEST.parent / (LATEST.name + "_smoke")
        C.TUNED, C.FUSION = C.TUNED.parent / "smoke" / C.TUNED.name, C.FUSION.parent / "smoke" / C.FUSION.name
        C.TUNED.parent.mkdir(parents=True, exist_ok=True)
VERSIONED = _cfg("selection", "runner")["VERSIONED"]

STUDIES = [("windows", windows, "1_windows", "window"), ("predictor", predictor, "2_predictor", "predictor"),
           ("onset", onset, "9_onset", "features"), ("profile", profile, "10_profile", "features"),
           ("text", text, "3_text", "text_model"), ("kg", kg, "4_kg", "kg"),
           ("fusion", fusion_study, "5_fusion", "fusion"), ("root_cause", root_cause, "7_root_cause", "root_cause"),
           ("calibration", calibration, "8_calibration", "calibration"),
           ("significance", significance, None, None), ("final", final, None, None)]


def new_run_dir():
    """A fresh dated folder (date, or date_time if that date already has a run), seeded with the latest files."""
    now = datetime.now()
    LATEST.mkdir(parents=True, exist_ok=True)
    d = LATEST / "runs" / f"{now:%Y-%m-%d}"
    if d.exists():
        d = LATEST / "runs" / f"{now:%Y-%m-%d_%H%M%S}"
    d.mkdir(parents=True)
    seeded = []
    for f in sorted(p for p in LATEST.glob("*") if p.is_file()):
        shutil.copy2(f, d / f.name)
        seeded.append(f.name)
    return d, seeded


def versions():
    from importlib import metadata
    out = {"python": platform.python_version()}
    for p in VERSIONED:
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            out[p] = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=[s[0] for s in STUDIES])
    ap.add_argument("--no-apply", action="store_true")
    ap.add_argument("--resume", help="continue this run folder: finished studies are skipped, grid settings already "
                                     "saved in its _progress/ are not refitted")
    args = ap.parse_args()

    if args.resume:
        from pathlib import Path
        run_dir, seeded = Path(args.resume).resolve(), []
    else:
        run_dir, seeded = new_run_dir()
    C.TUNING_OUT = run_dir   # every study writes here; outputs/tuning/ gets a copy at the end
    info = {"run_dir": str(run_dir.relative_to(C.ROOT)), "started": datetime.now().isoformat(timespec="seconds"),
            "protocol": SP.PROTOCOL, "splits": SP.describe(),
            "only": args.only, "seeded_from_latest": seeded, "random_state": C.RANDOM_STATE, "versions": versions(),
            "seconds": {}}
    print(f"Tuning run folder: {info['run_dir']}")

    ctx = common.Context()
    for name, _, key, decision in STUDIES:   # restore decisions already made by earlier runs
        saved = common.load_json(key) if key else None
        if saved and "decision" in saved:
            if decision == "features":   # studies 9 and 10 each own one key of this dict
                ctx.decisions.setdefault("features", {}).update(saved["decision"])
            else:
                ctx.decisions[decision] = saved["decision"]

    t_all = time.time()
    for name, module, key, _ in STUDIES:
        if args.only and name != args.only:
            continue
        if args.resume and key and (run_dir / f"{key}_results.json").exists() and \
                name in json.loads((run_dir / "_run.json").read_text()).get("seconds", {}) \
                if (run_dir / "_run.json").exists() else False:
            print(f"  ({name}: already finished in this run - skipped)")
            continue
        t0 = time.time()
        module.run(ctx)
        info["seconds"][name] = round(time.time() - t0, 1)
        print(f"  ({name} took {time.time() - t0:.0f}s)", flush=True)
        prev = json.loads((run_dir / "_run.json").read_text()) if (run_dir / "_run.json").exists() else {}
        (run_dir / "_run.json").write_text(json.dumps({**prev, **info, "seconds": {**prev.get("seconds", {}),
                                                                               **info["seconds"]}}, indent=2))
    info["finished"] = datetime.now().isoformat(timespec="seconds")
    if C.TUNED.exists() and (not args.only or args.only == "final"):
        shutil.copy2(C.TUNED, run_dir / "tuned_params.json")
    (run_dir / "_run.json").write_text(json.dumps(info, indent=2))
    for f in run_dir.iterdir():
        if f.is_file() and f.name != "tuned_params.json":
            shutil.copy2(f, LATEST / f.name)
    print(f"\nTuning finished in {(time.time() - t_all) / 60:.1f} min. Reports: {info['run_dir']} "
          f"(copied to {LATEST.relative_to(C.ROOT)}/)")

    if SP.v5() and not args.no_apply:
        print("\nProtocol v5: tuned settings saved to " + str(C.TUNED.relative_to(C.ROOT)) + "; the v4 production "
              "pipeline is NOT re-run (v5 training and the one locked-test scoring are separate steps).")
    elif not args.no_apply and (not args.only or args.only == "final"):
        print("\nApplying tuned settings: re-running the pipeline from labels...")
        env = {k: v for k, v in os.environ.items() if k != "ORION_IGNORE_TUNED"}
        subprocess.run([sys.executable, "run_pipeline.py", "--from", "labels"], check=True, env=env)


if __name__ == "__main__":
    main()
