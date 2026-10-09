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
"""

import argparse
import os
import subprocess
import sys
import time

os.environ["ORION_IGNORE_TUNED"] = "1"   # studies always start from the untuned defaults
# Grid search already runs one process per core; stop each process from also spawning BLAS threads.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_var, "1")

from orion_ew.tuning import (calibration, common, final, fusion_study, kg, onset, predictor,  # noqa: E402
                             root_cause, text, windows)

STUDIES = [("windows", windows, "1_windows", "window"), ("predictor", predictor, "2_predictor", "predictor"),
           ("onset", onset, "9_onset", "features"),
           ("text", text, "3_text", "text_model"), ("kg", kg, "4_kg", "kg"),
           ("fusion", fusion_study, "5_fusion", "fusion"), ("root_cause", root_cause, "7_root_cause", "root_cause"),
           ("calibration", calibration, "8_calibration", "calibration"), ("final", final, None, None)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=[s[0] for s in STUDIES])
    ap.add_argument("--no-apply", action="store_true")
    args = ap.parse_args()

    ctx = common.Context()
    for name, _, key, decision in STUDIES:   # restore decisions already made by earlier runs
        saved = common.load_json(key) if key else None
        if saved and "decision" in saved:
            ctx.decisions[decision] = saved["decision"]

    t_all = time.time()
    for name, module, _, _ in STUDIES:
        if args.only and name != args.only:
            continue
        t0 = time.time()
        module.run(ctx)
        print(f"  ({name} took {time.time() - t0:.0f}s)")
    print(f"\nTuning finished in {(time.time() - t_all) / 60:.1f} min. Reports: outputs/tuning/")

    if not args.no_apply and (not args.only or args.only == "final"):
        print("\nApplying tuned settings: re-running the pipeline from labels...")
        env = {k: v for k, v in os.environ.items() if k != "ORION_IGNORE_TUNED"}
        subprocess.run([sys.executable, "run_pipeline.py", "--from", "labels"], check=True, env=env)


if __name__ == "__main__":
    main()
