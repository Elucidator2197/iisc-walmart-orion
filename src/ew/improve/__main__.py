"""python -m ew.improve <command>   (every command is resumable: what is saved is skipped; no test week W37-W41 and no live week W42-W43 is read or scored)

  check              the switches-off check (every improvement off == BASE, maximum difference 0)
  run [I2 I5@x ...]  one run with the named improvements on (no names = BASE); the CLI form is python -m ew.run --experiment improve_v2_base --improve I2=on
  i4data             build the low-reading universe and its inputs (I4) without fitting
  i1                 the triage stage (I1) on its own
  decide             the decision rule on the single-improvement runs
  together           run the kept model improvements together
  report             tables of everything saved
"""
import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "check":
        from ew.improve import check
        r = check.run()
        return 0 if r["all_zero"] else 3
    if cmd == "run":
        from ew.improve import pipeline as PI
        PI.run([a for a in argv[1:]])
        return 0
    if cmd == "i4data":
        from ew.improve import i4_low_reading as I4
        low = I4.Low()
        print(len(low.tr), len(low.va))
        return 0
    if cmd == "i1":
        from ew.improve import i1_triage
        i1_triage.run_stage()
        return 0
    if cmd == "i1leak":
        from ew.improve import i1_triage
        print(i1_triage.leak_checks().round(3).to_string(index=False))
        return 0
    if cmd == "decide":
        from ew.improve import decide
        decide.run()
        return 0
    if cmd == "together":
        from ew.improve import decide
        from ew.improve import pipeline as PI
        d = decide.run()
        if d["kept_model_improvements"]:
            PI.run(d["kept_model_improvements"])
        return 0
    if cmd == "report":
        from ew.improve import report
        report.run()
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
