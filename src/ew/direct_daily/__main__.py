"""python -m ew.direct_daily <weekly|score|report>: weekly = refit the step-16 weekly models; score = score the validation days (resumable); report = alerts, tables."""

import sys

from ew.direct_daily import settings as S


def main() -> None:
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    S.log(f"command: python -m ew.direct_daily {' '.join(sys.argv[1:])}")
    if cmd == "weekly":
        from ew.direct_daily import score
        score.weekly_models()
    elif cmd == "score":
        from ew.direct_daily import report, score
        mx = int(sys.argv[2]) if len(sys.argv) > 2 else None
        score.score_all(report.FAMILIES, max_chunks=mx)
    elif cmd == "report":
        from ew.direct_daily import report
        if len(sys.argv) > 2 and sys.argv[2] == "all":
            report.run(variant="all", subdir="sensitivity_calibration_all_weeks")
        else:
            report.run()
    else:
        sys.exit(f"unknown command '{cmd}'")


if __name__ == "__main__":
    main()
