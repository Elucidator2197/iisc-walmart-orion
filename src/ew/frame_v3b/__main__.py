"""Command line of contest frame_v3b (frame_v3 plus the step-0 fixes of direct_v1: Wi-Fi from wireless rows only, battery limits): python -m ew.frame_v3b <rows|inputs|grid|select|oof|gap3|measures|gapcompare|fleet|repro|charts|audit> [gap]. No command runs freeze or score-locked, reads a
reading dated W37 or later, or scores a test or live week."""

from __future__ import annotations

import sys
import traceback

from ew.core.privacy import scrub_text
from ew.frame_v3b import settings as ST


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else ""
    gap = int(argv[1]) if len(argv) > 1 and argv[1].isdigit() else int(ST.fv()["gap_days"])
    ST.log(scrub_text(f"command: python -m ew.frame_v3b {' '.join(argv)}"))
    ST.check_disk(cmd)
    if cmd == "rows":
        from ew.frame_v3b import build
        build.build_rows(gap)
    elif cmd == "inputs":
        from ew.frame_v3b import build
        build.build_inputs(gap)
        if gap == int(ST.fv()["gap_days"]):
            import shutil
            from ew.frame_v3b import rows as RW
            shutil.copy(RW.gap_dir(gap) / "inputs_table.csv", ST.build_log_dir() / "FRAME_V3B_INPUTS.csv")
    elif cmd == "compare":
        from ew.frame_v3b import compare
        compare.changed_columns(gap).to_csv(ST.build_log_dir() / "FRAME_V3B_CHANGED_COLUMNS.csv", index=False)
        compare.decisions(gap).to_csv(ST.build_log_dir() / "FRAME_V3B_DECISIONS.csv", index=False)
    elif cmd == "grid":
        from ew.frame_v3b import run
        run.stage_grid()
    elif cmd == "select":
        from ew.frame_v3b import run
        w = run.World(gap)
        d = run.select_best(w, gap)
        d.to_csv(ST.report_dir() / ("selection_all_settings.csv" if gap == 1 else f"selection_all_settings_gap{gap}.csv"), index=False)
        ST.log("screened candidates (mean ROC-AUC over the issues, best 3 per arm and algorithm):\n" + d[d["screened"]][["arm", "algo", "scaling", "setting", "mean_roc_auc_over_issues", "raw_top3_named"]].to_string(index=False))
    elif cmd == "select2":
        import pandas as pd
        from ew.frame_v3b import run
        w = run.World(gap)
        d = run.final_select(w, pd.read_csv(ST.report_dir() / "selection_all_settings.csv"), gap)
        d.to_csv(ST.report_dir() / "selection_all_settings.csv", index=False)
        d[d["is_best"]].drop(columns=["skey"]).to_csv(ST.report_dir() / "selection_best_settings.csv", index=False)
        ST.log("best per arm and algorithm (calibrated top-3 tickets named):\n" + d[d["is_best"]][["arm", "algo", "scaling", "setting", "cal_top3_named", "cal_top1_named", "mean_roc_auc_over_issues"]].to_string(index=False))
    elif cmd == "oof":
        import pandas as pd
        from ew.frame_v3b import run
        best = pd.read_csv(ST.report_dir() / "selection_all_settings.csv")
        run.stage_oof(best, gap)
    elif cmd == "gap3":
        import pandas as pd
        from ew.frame_v3b import run
        best = pd.read_csv(ST.report_dir() / "selection_all_settings.csv")
        run.stage_gap3(best)
    elif cmd == "measures":
        from ew.frame_v3b import report
        res = report.run_measures(gap)
        names = {"t1": "table1_tickets_and_hours_by_block.csv", "t2": "table2_named_correctly.csv", "t3": "table3_differences.csv", "m1": "m1_fleet_flag_curve.csv", "m2": "m2_watchlists_per_issue.csv",
                 "m3": "m3_rules_watchlists_per_issue.csv", "m4": "m4_roc_auc_average_precision.csv", "rel": "calibration_reliability.csv", "bri": "calibration_brier.csv",
                 "follow": "followup_tickets.csv", "best": "best_settings_used.csv"}
        for k, n in names.items():
            res[k].drop(columns=[c for c in ("skey",) if c in res[k].columns]).to_csv(ST.report_dir() / n, index=False)
        ST.log("measures written to reports/frame_v3b/")
    elif cmd == "gapcompare":
        import pandas as pd
        from ew.frame_v3b import checks
        best = pd.read_csv(ST.report_dir() / "selection_all_settings.csv")
        checks.gap_compare(best).to_csv(ST.report_dir() / "gap1_vs_gap3.csv", index=False)
    elif cmd == "fleet":
        import pandas as pd
        from ew.frame_v3b import fleet, run
        best = pd.read_csv(ST.report_dir() / "selection_all_settings.csv")
        w = run.World(gap)
        cals = run.calibrated(w, best[best["is_best"]], gap)
        fleet.run_m6(w, best, cals, gap).to_csv(ST.report_dir() / "m6_full_fleet_check.csv", index=False)
    elif cmd == "repro":
        from ew.frame_v3b import checks
        checks.reproduce_round1().to_csv(ST.report_dir() / "reproduction_of_round1_best_setting.csv", index=False)
    elif cmd == "charts":
        from ew.frame_v3b import charts
        charts.run()
    elif cmd == "audit":
        from ew.frame_v3b import audit
        ST.log(f"audit: {audit.run()}")
    else:
        ST.stop(f"unknown or not yet built command '{cmd}'")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        ST.log("FAILED with an unexpected error:\n" + scrub_text(traceback.format_exc()))
        ST.stop("a step failed for a reason not foreseen by the build; stopped for review")
