"""python -m ew.link_v2 <command>   (EW_MIXED_CONTEST=mixed_v2 is set by the package)

  links     steps 1-3: caller rules on the user map for every ticket; check set and extra tickets (results/link_v2/links)
  tables    accuracy, extra tickets and hours, the decision (reports/link_v2)
  render    reports/link_v2/tables.md
  failures  step 6: the hard-failure label, direct A4 on it, tickets after a failure, the score as an input
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "links":
        from ew.link_v2 import link
        link.run()
    elif cmd == "tables":
        from ew.link_v2 import tables
        tables.run()
    elif cmd == "render":
        from ew.link_v2 import render
        render.run()
    elif cmd == "failures":
        from ew.link_v2 import failures
        failures.run(reuse=len(argv) > 1 and argv[1] == "reuse")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
