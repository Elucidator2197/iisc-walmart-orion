"""python -m ew.improve.i8_mac <command>   (resumable; no test W37-W41 or live W42-W43 week is read or scored)

  check      the I8-off check (Windows output equals BASE with I8 off)
  audit      the scope audit (report only)
  rows       Mac rows and labels
  frame      Mac inputs and input rules
  models     Mac arms, baselines, pooled arm, measures
  combined   the combined weekly list
  pooled     the pooled Windows + Mac arm
  tables     Mac tables (headline, paired, per issue)
  register   registry rows and experiment configs of mac_v1
  decide     the adoption rule and the decision
  i1         triage hit rates on Mac tickets (no refit)
  report     tables
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "check":
        from ew.improve.i8_mac import check
        r = check.run()
        return 0 if r["all_zero"] else 3
    if cmd == "audit":
        from ew.improve.i8_mac import audit
        audit.run()
        return 0
    if cmd == "rows":
        from ew.improve.i8_mac import rows
        rows.run()
        return 0
    if cmd == "frame":
        from ew.improve.i8_mac import frame
        frame.run()
        return 0
    if cmd == "models":
        from ew.improve.i8_mac import models
        models.run(argv[1:])
        return 0
    if cmd == "allpc-frame":
        from ew.improve.i8_mac import allpc_frame
        allpc_frame.run()
        return 0
    if cmd == "allpc":
        from ew.improve.i8_mac import allpc_run
        allpc_run.main(argv[1:])
        return 0
    if cmd == "pooled":
        from ew.improve.i8_mac import pooled
        pooled.run()
        return 0
    if cmd == "tables":
        from ew.improve.i8_mac import tables
        tables.run()
        return 0
    if cmd == "combined":
        from ew.improve.i8_mac import combined
        combined.run()
        return 0
    if cmd == "register":
        from ew.improve.i8_mac import register
        register.run()
        return 0
    if cmd == "decide":
        from ew.improve.i8_mac import decide
        decide.run()
        return 0
    if cmd == "i1":
        from ew.improve.i8_mac import i1_mac
        i1_mac.run()
        return 0
    if cmd == "report":
        from ew.improve.i8_mac import report
        report.run()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
