"""Subprocess entry point for the gate G5 resume test: python -m tests.toy.worker <scale> <tier> <run_id>.

The results folder comes from the EW_RESULTS_ROOT environment variable.
"""

from __future__ import annotations

import sys

from tests.toy.build import make_runner


def main() -> None:
    scale, tier, run_id = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    make_runner(run_id).run_stage(scale=scale, tier=tier, stage=1)


if __name__ == "__main__":
    main()
