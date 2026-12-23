# AG4: predictor and evaluation — 25 Oct 2026

## 1. The feature window: which days, and why the plan said 45 (written first, as decided after AG3)

The frame, the window and the reference are unchanged; frame R1 and the 0.7832 reproduction stay as they are.

- **Setting.** `window_days` = 45 and `gap_days` = 3 in `configs/frame.yaml`. The feature window is the days from `reference day - window_days` to `reference day - gap_days`, both days included: `[end - 42, end]` with `end = reference day - 3`. That is 45 - 3 + 1 = **43 calendar days**.
- **Example.** Reference Saturday 26 Sep 2026: the window runs from 12 Aug 2026 (45 days before) to 23 Sep 2026 (3 days before). The first row of the frame (reference 31 Jan 2026) has end day 28 Jan 2026 and starts 17 Dec 2025; the largest coverage found in the frame is 43 days.
- **Eligibility is a second, longer window.** A Saturday-design PC is a candidate row if it has at least 7 days of readings in `[end - 45, end]` (46 days, 48 to 3 days before the reference day). The row is then dropped if the 43-day feature window has fewer than 7 days.
- **Why the plan said 45.** 45 is the look-back distance (how far back the window starts), the number the old code calls `LOOKBACK` and the window study varies (30, 45, 60, 90, 180). The old code derives the span as `LOOKBACK - GAP` and the window as `LOOKBACK - GAP + 1` days. The plan text turned "starts 45 days back" into "45 days that end 3 days before", which reads as 45 days of data. The numbers in every result are unaffected.
- **Plan wording corrected** in `docs/PLAN.md` (sections 1, 2, 2.5, 2.7, 3, 5 and 9): "a window that starts 45 days before the reference day and ends 3 days before it: 43 calendar days". Recorded in `docs/DECISIONS.md` (AG4 decision 2).
- **Effect on later work.** Day-by-day detectors (AG5) read the daily values of this 43-day window. The window study's values (30, 45, 60, 90, 180) are look-backs, so a 30-day look-back is a 28-day window.

## 2. Result
| Check | Result |
|---|---|
| Unit tests | 344 passed, 0 failed (`make test`, about 5 minutes; `results/` stays empty) |
| Family counts | 12 families, 393 settings (1, 4, 32, 16, 72, 16, 48, 48, 24, 36, 48, 48), 87 Tier 1 (1, 4, 12, 4, 8, 4, 6, 12, 4, 8, 8, 16), one reference setting |
| Smoke scoring | the first setting of every family scores the 1% smoke slice through the engine (one fold): 12 rows ok |
| R1 reproduction through the predictor contest (second and last training run) | pass. Folds 0.77359, 0.76697, 0.79609, 0.79602; mean 0.78317 against 0.7832 (difference -0.00003). 107 to 110 s a fold. Identical to the G3 run, digit for digit |
| Frame, window, reference | untouched. Frame hashes in `data/cases/frame_hashes.json` still match (checked by the AG3 gate test) |

## 3. Files written
- `configs/contests/`: `predictor.yaml` (393 settings, machine-expanded), `gap`, `window`, `learning_curve`, `addons` (44 settings), `a_plus_b`, `calibration`, `lists` (18 designs), `macs`, `extras` (21 settings), `issue_type`; `configs/evaluation.yaml` (NAB constants, bootstrap settings).
- `src/ew/predictor/`: `families.py`, `profile.py` (side file), `calibration.py`, `lists.py`, `saved.py` (saved-predictions provider), `post.py` (calibration and list candidates), `studies.py` (gap, window, learning curve and their decisions), `addon_contest.py`, `a_plus_b.py`, `macs.py`, `extras.py`, `issue_type.py`, `contests.py` (registry and runner builder), `reproduce.py`.
- `src/ew/evaluation/`: `metrics.py`, `nab.py`, `significance.py`, `tables.py`, `figures.py`.
- Small changes to earlier code: `core/paths.py` (side file, add-on cache, detector-score folders), `core/config.py` (new optional contest keys, `fold_list`), `contest/runner.py` (`fold_list`), `contest/selector.py` (skips a fold whose metric is NaN), `cases/provider.py` (drops the profile columns, hooks for another device group). Copies of the old versions are in `_archive/AG2_partial/`.
- Tests: `tests/unit/test_evaluation.py`, `test_predictor_families.py`, `test_predictor_post.py`, `test_predictor_contests.py`, `tests/gates/test_g4_predictor.py`, `tests/fixtures/tables.py`.
- Docs: `PLAN.md` wording corrected, `DECISIONS.md` (AG4 decisions and build decisions), `OPEN_QUESTIONS.md` (OQ-26 to OQ-36).
- Outputs: `data/cases/g4_reproduction/` (rows, zstd predictions, status) and `g4_reproduction_summary.json`.

## 4. What the tests prove
- Evaluation: every metric against scikit-learn or a hand-worked example (AUC, PR-AUC, Brier, F1, confusion matrix, best-F1 threshold, tiers, Recall and Precision at 50, false alarms per 1,000 PC-days, lead time, top-k accuracy, MRR); the NAB scorer on a hand-worked stream with an early, a late and two outside detections (raw 0.8332, score 92.279); DeLong against a brute-force U-statistic; bootstrap with 500 resamples.
- Calibration: all 8 methods give probabilities and lower the Brier score of an over-confident score; 10 equal-mass bins; isotonic is monotone; the simpler-within-margin rule and the cut-off methods on hand-worked numbers.
- Lists: 18 designs; weekly and daily hand examples; known-problem rows leave the list; horizon flags.
- Contests on a synthetic store: the predictor in two stages (dev finalists, full scale, seeds 1 and 2 for the best 3); calibration and lists on its saved predictions; gap, window and learning curve with their own frame per variant; add-on groups (an informative group is kept, the constant profile codes are not better than it); the pool top-k; A+B with both score sets, the no-log flag, adopted and not adopted, and the finalist rerun; Macs on a Mac-only frame; all extras (Cox, random survival forest, CNN, GRU, tsfresh, per group); the issue-type head; the profile side file leaves the frame hash unchanged; no code reads the v4 link columns (decision 4).

## 5. Not done and why
- The contests were not run on the real frame at scale (rule 6): only the reference setting (reproduction) and the 12 smoke scorings. Gap, window, learning curve, add-ons, calibration, lists, Macs, extras and the A+B contest are written, tested on a synthetic store and ready; their real runs belong to the runner prompt.
- A+B on real scores waits for the detector scores of AG5 (format in OQ-33).
- `tables.py` and `figures.py` are skeletons (AG8 finishes them).
- Two engine problems found and fixed during the work: a deadlock when the CNN test ran in the same process as scikit-learn and XGBoost (torch now runs on one thread), and the histogram calibrator on scores that are all equal.

## 6. Open questions
OQ-26 to OQ-36 in `docs/OPEN_QUESTIONS.md`. Most important: the NAB constants (OQ-27) must be checked against the paper; the list horizons cannot be told apart on the v6-design validation rows (OQ-29); disk/SMART and battery add-on groups have no table in the store (OQ-30).

## 7. What the next prompt (AG5) needs
- Write detector scores in the format of `ew/predictor/a_plus_b.py` (`ranking.json`, `<contest>/<detector>/<fold>.parquet` with role train/valid, training rows out-of-fold) and save the top 3 of each contest.
- Day-by-day detectors read the 43 daily values of the window (`ew.predictor.extras.window_tensor`); read telemetry only through `ew.cases.features.load_telemetry` (it refuses locked weeks).
- Use `ew.evaluation.metrics.fold_metrics`, `nab.nab_scores` and `significance` for the detector measures; the contest YAMLs need a `thresholds` block.
- `ew.predictor.contests.make_runner(name)` builds a runner for any registered contest; register new ones with `contests.register`.
