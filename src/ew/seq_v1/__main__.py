"""python -m ew.seq_v1 <command>   (EW_MIXED_CONTEST=mixed_v2 is set by the package)
  build        the sequence tensors for every frame row (43 days x 71 channels), results/seq_v1/tensors
  train        GRU and TCN: stage A (early stopping), stage B (validation scores), stage C (out-of-fold scores), 3 seeds each
  auto_check   step 0: the two hardware models against the rest (counts only)
  arms         the paired tables of all arms (naming, early warning, ROC-AUC/AP) -> reports/seq_v1/*.csv
  attr         integrated gradients: what the networks react to, per issue
  tables       reports/seq_v1/tables.md, the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "build":
        from ew.seq_v1 import build
        build.run()
    elif cmd == "train":
        from ew.seq_v1 import train
        for a in (argv[1:] or ["GRU", "TCN"]):
            train.run(a)
    elif cmd == "auto_check":
        from ew.seq_v1 import auto_check
        auto_check.run()
    elif cmd == "arms":
        from ew.seq_v1 import report
        report.run()
    elif cmd == "attr":
        from ew.seq_v1 import attr
        attr.run()
    elif cmd == "tables":
        from ew.seq_v1 import render, algorithms_record
        render.run()
        algorithms_record.write()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
