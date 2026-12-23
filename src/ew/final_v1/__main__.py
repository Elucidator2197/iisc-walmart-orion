"""python -m ew.final_v1 <command>

  score-direct validation|test     score the frozen direct A4 model on the Saturdays of the set (test only after the validation reproduction passed)
  compare-direct                   compare the new validation scores with the saved ones
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    from ew.final_v1 import settings as S
    cmd = argv[0]
    if cmd == "score-direct":
        from ew.final_v1 import score_direct as SD
        which = argv[1]
        assert which in ("validation", "test", "validation_v2", "test_v2")
        SD.run(which, S.VALIDATION if which.startswith("validation") else S.TEST)
    elif cmd == "compare-direct":
        from ew.final_v1 import score_direct as SD
        SD.compare_validation(argv[1] if len(argv) > 1 else "validation")
    elif cmd == "block1":
        from ew.final_v1 import block1
        block1.run(argv[1])
    elif cmd == "stale-cost":
        from ew.final_v1 import stale_cost
        stale_cost.run(int(argv[1]))
    elif cmd == "completeness":
        from ew.final_v1 import completeness
        completeness.run()
    elif cmd == "block2":
        from ew.final_v1 import block2
        if argv[1] == "gate":
            block2.gate()
        else:
            block2.run(argv[1])
    else:
        print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
