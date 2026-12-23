"""Command line of the plug-in pipeline (direct_v1, 29 Oct 2026).

    python -m ew.run --experiment direct_v1_A3r                      one experiment of configs/experiments/ (several names run one after the other)
    python -m ew.run --experiment direct_v1_A3r --algo random_forest --params n_estimators=300 max_depth=12
    python -m ew.run --search --experiment direct_v1_A3r --n-iter 30 --part classifier --algo xgboost      random search over the grid of configs/algorithms.yaml (5-fold by week)
    python -m ew.run --experiment improve_v2_base --improve I2=on,I5=on     switchable improvements (configs/improvements.yaml; improve_v2)
    python -m ew.run --list                                           the registered algorithms
No command reads a test week (W37-W41) or a live week (W42-W43), and none runs freeze or score-locked.
"""

from __future__ import annotations

import argparse
import sys
import traceback

from ew.core.privacy import scrub_text


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m ew.run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--experiment", nargs="+", help="experiment name(s) in configs/experiments/")
    ap.add_argument("--algo", help="replace the algorithm of --part (default part: classifier); its default setting is used")
    ap.add_argument("--params", nargs="*", default=[], help="parameter overrides key=value (YAML values)")
    ap.add_argument("--part", default="classifier", choices=["classifier", "detector", "kg"])
    ap.add_argument("--search", action="store_true", help="random search instead of a run")
    ap.add_argument("--n-iter", type=int, default=20)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--improve", default=None, help="switch improvements for this run, e.g. I2=on,I5=on (overrides configs/improvements.yaml; improve_v2 experiments)")
    a = ap.parse_args(argv)
    from ew import algos
    from ew.direct import config as CF
    if a.list:
        for p in ("classifier", "detector", "kg"):
            print(p, algos.names(p))
        return 0
    if not a.experiment:
        ap.error("--experiment is required")
    CF.log(scrub_text(f"command: python -m ew.run {' '.join(sys.argv[1:] if argv is None else argv)}"))
    params = CF.parse_params(a.params)
    if a.improve:
        from ew.improve import switches as IMPROVE_SW
        IMPROVE_SW.set_cli(a.improve)
    try:
        if a.search:
            from ew.direct import search
            for e in a.experiment:
                search.run_search(e, a.part, a.algo, a.n_iter)
        else:
            from ew.direct import run
            for e in a.experiment:
                run.run_experiment(e, a.algo, params)
    except SystemExit:
        raise
    except Exception:
        CF.log("FAILED with an unexpected error:\n" + scrub_text(traceback.format_exc()))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
