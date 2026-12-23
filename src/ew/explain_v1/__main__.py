"""python -m ew.explain_v1 <command>
  part1    per-issue results against the base-rate rules (direct and mixed): naming, lifts, watchlists, ROC-AUC, summary
  why      TreeSHAP reasons for every alert of the weekly A4 fleet lists and every scorable ticket's PC (results/explain_v1/why_direct.parquet)
  tables   group shares, the match rate, the five examples, reports/explain_v1/tables.md, the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "part1":
        from ew.explain_v1 import part1
        part1.run()
    elif cmd == "why":
        from ew.explain_v1 import why
        why.run()
    elif cmd == "tables":
        from ew.explain_v1 import render, algorithms_record
        render.run()
        algorithms_record.write()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
