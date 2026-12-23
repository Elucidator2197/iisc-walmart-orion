"""python -m ew.compare_v1 <command>   (EW_MIXED_CONTEST=mixed_v2 is set by the package; every command is resumable: what is saved is skipped)

  kg           part 1: the knowledge-graph methods (tuning on the training weeks, validation of every setting)
  detectors    part 2: the detectors of the mixed architecture
  classifiers  part 3: the classifiers (direct and mixed fusion) [stage 0 = settings 0-3, stage 1 = settings 4-7]
  tables       the comparison tables, the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "kg":
        from ew.compare_v1 import kg
        kg.run()
    elif cmd == "detectors":
        from ew.compare_v1 import det
        det.run(argv[1:])
    elif cmd == "classifiers":
        from ew.compare_v1 import clf
        clf.run(argv[1:])
    elif cmd == "tables":
        from ew.compare_v1 import render
        render.run(argv[1:])
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
