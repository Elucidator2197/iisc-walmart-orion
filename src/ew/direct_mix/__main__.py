"""python -m ew.direct_mix <val-scores|choice-fit|choice-score|choose|validate|finalize>"""

import sys

from ew.direct_mix import settings as S


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    S.log(f"command: python -m ew.direct_mix {' '.join(sys.argv[1:])}")
    from ew.direct_mix import run
    if cmd == "val-scores":
        run.val_scores()
    elif cmd == "choice-fit":
        run.choice_fit()
    elif cmd == "choice-score":
        run.choice_score()
    elif cmd == "choose":
        run.choose()
    elif cmd == "validate":
        run.validate()
    elif cmd == "finalize":
        from ew.direct_mix import finalize
        finalize.run()
    else:
        sys.exit(f"unknown command '{cmd}'")


if __name__ == "__main__":
    main()
