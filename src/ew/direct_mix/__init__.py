"""Mixing Saturday and daily alerts in the DIRECT architecture (direct_mix_v1, 31 Oct 2026). Needs the trained models of direct_daily_v1 (they are not changed).

    settings        paths, constants, log, the redirects that keep this step's files out of results/direct_daily_v1/
    choice_scores   out-of-fold scores of every scorable PC on the choice days (W28-W31, 6 Jul - 2 Aug): the fold models of A4 (daily 7-day, weekly) are refitted, the models of step 17 are not touched
    sources         the day-by-day calibrated scores the simulator reads (choice weeks: out-of-fold; validation: the models of step 17)
    simulate        the alert simulator for weekly, daily and the three mixes (M1 per-issue cadence, M2 Saturday + daily top-up, M3 Saturday + daily jumps)
    run             the choices on the choice weeks, the validation run (once per mix), Tables 1 and 2, registry rows, recommended scores
Test weeks W37-W41 and live weeks W42-W43 are never read or scored (no reading dated after 6 Sep 2026 is opened).
"""
