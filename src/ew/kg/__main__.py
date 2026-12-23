"""python -m ew.kg <command>   (set EW_MIXED_CONTEST=mixed_v2 for the commands that read the mixed_v2 files)

  step0       profile of the resolution fields and the fix label (reports/kg_v1/step0_*.csv)
  embed       MiniLM embeddings of the P tickets resolved before 7 Sep (results/kg_v1/vectors/)
  vectors     FAISS against Qdrant: size, build time, query time, same top 10
  groups      incident groups: threshold on the training weeks, groups, words, fix-label check
  evaluate    graphs of the five validation Saturdays, PageRank, measures (a)-(d), date test
  intervals   95% intervals of the fix hits of (a)
  render      reports/kg_v1/tables.md and the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""

import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "step0":
        from ew.kg import labels
        labels.run()
    elif cmd == "embed":
        from ew.kg import embed
        embed.run()
    elif cmd == "vectors":
        from ew.kg import vectors
        V, vi = vectors.load_vectors()
        vectors.compare(V, vi)
    elif cmd == "groups":
        from ew.kg import groups
        groups.step()
    elif cmd == "evaluate":
        from ew.kg import evaluate
        evaluate.run_all()
    elif cmd == "intervals":
        from ew.kg import evaluate
        evaluate.intervals()
    elif cmd == "render":
        from ew.kg import render, algorithms_record
        render.build()
        algorithms_record.write()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
