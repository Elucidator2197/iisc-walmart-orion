"""python -m ew.tiers_v1 <command>   (EW_MIXED_CONTEST=mixed_v2 is set by the package)
  fixes    the 5 most common fixes per issue (step 19 fix label) and the largest incident groups
  tiers    tiers T, A, R on the whole fleet for direct and mixed (reads configs/alert_tiers.yaml)
  reasons  readable reasons (reading inputs + PC context) for every tier-T and tier-R alert of the direct architecture
  risk     fleet risk by hardware model, chassis type and age band (W22-W36)
  tables   reports/tiers_v1/tables.md and the ALGORITHMS record
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "fixes":
        from ew.tiers_v1 import fixes
        fixes.run()
    elif cmd == "tiers":
        from ew.tiers_v1 import tiers
        tiers.run()
    elif cmd == "reasons":
        from ew.tiers_v1 import reasons
        reasons.run()
    elif cmd == "risk":
        from ew.tiers_v1 import risk
        risk.run()
    elif cmd == "tables":
        from ew.tiers_v1 import render, algorithms_record
        render.run()
        algorithms_record.write()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
