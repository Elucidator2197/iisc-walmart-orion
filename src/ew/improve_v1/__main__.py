"""python -m ew.improve_v1 <command>   (every command is resumable: what is saved is skipped; no test week W37-W41 and no live week W42-W43 is read or scored)

  variants     the named variants that need no new data (python -m ew.improve_v1 variants noise,curve,...)
  part2        learning curve companions: coverage, windows, extra_weeks, refit
  bigger       variants with more rows: s3_double, l4_all
  s7           S7: fix-type label from other text representations
  part4        Part 4: the silent-crash stream
  report       tables of every saved variant against BASE
  cheap        S8 hours, S9 budget curve, L3 per-issue budgets (no refit)
  part1        part 1: why tickets are missed (no model fitting)
  graph        item 2: the step-21 learned ranker without the PageRank score, against the ranker with it
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "graph":
        from ew.improve_v1 import graph_credit
        graph_credit.run()
    elif cmd == "variants":
        from ew.improve_v1 import variants
        from ew.improve_v1 import settings as S
        names = argv[1].split(",") if len(argv) > 1 else list(variants.GROUPS)
        S.log(f"variants {names}: about 5 min per fit of BASE size (48 XGBoost fits), 8 GB of memory, 0.2 GB of disk per variant; free disk {S.free_gb():.1f} GB")
        variants.run(names)
    elif cmd == "part2":
        from ew.improve_v1 import part2
        from ew.improve_v1 import settings as S
        names = argv[1].split(",") if len(argv) > 1 else ["coverage", "windows", "extra_weeks", "refit"]
        S.log(f"part 2 {names}: input rebuilds 2 x about 4 min per window and 2 more for the extra weeks, fits about 5 min each; free disk {S.free_gb():.1f} GB")
        part2.run(names)
    elif cmd == "bigger":
        from ew.improve_v1 import bigger
        from ew.improve_v1 import settings as S
        names = argv[1].split(",") if len(argv) > 1 else ["s3_double", "l4_all"]
        S.log(f"bigger {names}: row builds of several minutes and fits of 6 to 60 min; free disk {S.free_gb():.1f} GB")
        bigger.run(names)
    elif cmd == "s7":
        from ew.improve_v1 import s7
        s7.run()
    elif cmd == "part4":
        from ew.improve_v1 import part4
        part4.run()
    elif cmd == "report":
        from ew.improve_v1 import report
        report.run()
    elif cmd == "cheap":
        from ew.improve_v1 import cheap
        cheap.run()
    elif cmd == "part1":
        from ew.improve_v1 import why_missed
        why_missed.run()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
