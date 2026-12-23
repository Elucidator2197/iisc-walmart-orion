"""python -m ew.kg_v2 <command>   (EW_MIXED_CONTEST=mixed_v2 is set by the package)

  fixtypes    step 1: close-notes embeddings, fix types (k chosen on the training weeks), labels, assignments
  teams       step 2: the support-team target and the multi-team proxy (hours)
  graphs      the labelled graphs of the five validation Saturdays, exported for node2vec
  n2v         node2vec embeddings of those graphs
  evaluate    the methods B1-B4, G1-G3 on the three targets: given the true issue, end to end, date test
  extra       paired differences the main table does not hold (B3-B2, B2-G1, B3-G1, G2-G1, B4-B2)
  ablation    G1 without one edge type at a time
  tables      reports/kg_v2/tables.md and the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "fixtypes":
        from ew.kg_v2 import fixtypes
        fixtypes.run()
    elif cmd == "teams":
        from ew.kg_v2 import teams
        teams.run()
    elif cmd == "graphs":
        from ew.kg_v2 import evaluate
        evaluate.export_graphs()
    elif cmd == "n2v":
        from ew.kg_v2 import n2v
        n2v.run()
    elif cmd == "evaluate":
        from ew.kg_v2 import evaluate
        evaluate.run_all()
    elif cmd == "extra":
        from ew.kg_v2 import evaluate
        evaluate.extra_pairs()
    elif cmd == "ablation":
        from ew.kg_v2 import ablation
        ablation.run()
    elif cmd == "tables":
        from ew.kg_v2 import render, algorithms_record
        render.run()
        algorithms_record.write()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
