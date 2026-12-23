"""python -m ew.mixed <command>

  scores              the family scores of the whole fleet, every alert day (about 15 min; results/mixed_v1/scores/)
  saturday            PROFILE and HISTORY of every scorable PC on the five validation Saturdays
  run <experiment>... the fusion experiments (same as python -m ew.run --experiment mixed_v1_F3)
  report_frame        Part 1 checks, naming, mixed against direct, early warning on the frame, ROC-AUC, quick check
  report_fleet        whole-fleet alert simulation: Saturday lists, daily triggers, both within one budget, days of warning, "why"
mixed_v2 (set EW_MIXED_CONTEST=mixed_v2):
  scores_v2           the whole-fleet pass of the capped detector (both distance modes; results/mixed_v2/scores_top/)
  grid_v2             the 8-setting grid on the training weeks (5-fold-by-week cross-validation of F3), registered; prints the chosen setting
  chosen_v2 C K dist  family scores of the chosen setting (results/mixed_v2/scores/) and the share of PC-days at the cap
No command reads a test week (W37-W41) or a live week (W42-W43); none runs freeze or score-locked.
"""

import sys


def main(argv):
    if not argv:
        print(__doc__)
        return 0
    cmd, rest = argv[0], argv[1:]
    if cmd == "scores":
        from ew.mixed import scores
        scores.run()
    elif cmd == "saturday":
        from ew.mixed import features
        features.build_saturday_inputs()
    elif cmd == "run":
        from ew.mixed import run
        for e in rest:
            run.run_experiment(e)
    elif cmd == "report_frame":
        from ew.mixed import report
        report.report_frame()
    elif cmd == "scores_v2":
        from ew.mixed import scores_v2
        scores_v2.run()
    elif cmd == "grid_v2":
        from ew.mixed import grid_v2
        g = grid_v2.run_grid()
        grid_v2.register_grid(g, grid_v2.chosen(g)["setting"])
        print(g.to_string())
    elif cmd == "chosen_v2":
        from ew.mixed import grid_v2
        grid_v2.write_chosen(int(rest[0]), int(rest[1]), rest[2])
    elif cmd == "trigger_v2":
        from ew.mixed import grid_v2
        grid_v2.write_trigger_scores(int(rest[0]), int(rest[1]), rest[2])
    elif cmd == "report_fleet":
        from ew.mixed import report
        report.report_fleet()
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
