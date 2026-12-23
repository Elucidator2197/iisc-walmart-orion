# AG5 build log: detectors and fusion (variant A)

## What was built
- **L0** (`docs/build_log/L0.md`, `L0_counts/`): schemas, row counts, weeks, PC counts and the source chosen per log detector; the same choice is the `source` field in `configs/contests/log_detectors.yaml`. Finding: raw text covers 28,426 PCs, the plan's 16,078 is not reproducible (OQ-37); part of the text was selected by tickets and is not used.
- **Metric detectors** (`src/ew/detectors/metric/`, one file each): Isolation Forest, PCA, unusual-readings count, CUSUM, own-normal robust z-score, EWMA, LOF, one-class SVM, autoencoder (76 settings, 22 Tier 1). Fit on healthy rows of training weeks only; rule C6 for missing readings.
- **Log detectors** (`src/ew/detectors/log/`): Drain3 template events, count PCA / IF / LOF, Markov, LSTM (one thread, CPU), two simple rules (119 settings, 21 Tier 1). Three labels (critical event, ticket 3-9 days, R1 label decides).
- **Fusion** (`src/ew/fusion/`, one file per method, 10 methods, 49 settings, 32 Tier 1). Pass rule: +0.02 and better on 3 of 4 folds against the best single detector, on both populations.
- **Scores** (`ew/detectors/scores.py`): out-of-fold scores (5 groups by salted hash) for the top 3 settings, in the `a_plus_b.py` format; `ranking.json` and `index.json`.
- **Wiring**: `ew/detectors/run.py` (run_detectors, run_fusion), factories in `ew/predictor/contests.py`, `threads` block in the run record, `get_*` path functions.
- **AG4 decisions applied**: `results/nab_constants.json` (below), tied list designs (`post.tied_groups`, `decide_lists`), PLAN gaps rows for disk/SMART and battery, A+B score format and loader test, OOF rule test, one-thread deep models, decisions in `docs/DECISIONS.md`.
- Fix in `ew/evaluation/nab.py`: a case row with no ticket date no longer crashes the stream builder.

## Tests (386 passed in the full run, 8 min)
- `tests/unit/test_detectors_metric.py` (17): hand-worked CUSUM, z-score, EWMA; one finite score per row for the six row detectors; C6 never fills zero; fitting sees healthy training rows only and a random validation set leaves the fitted object identical.
- `tests/unit/test_detector_scores.py` (7): OOF groups disjoint and hash-decided; every training row scored once; no-leak on the daily tensor; AG5-written file read by the AG4 A+B loader (keys, columns, row counts); thread record.
- `tests/unit/test_detectors_log_fusion.py` (14): Markov hand-worked (order 1 and 2), noisy-OR, geometric mean, average; learned combiners unchanged when validation labels are shuffled; counts equal 7-day sums and ignore days after the window end; Drain masks; tied groups.
- `tests/unit/test_detector_contests.py` (2): metric contest end to end (winner.json with top1/top3, score files, ranking) and fusion contest on saved score files.
- `tests/gates/test_g5_detectors.py` (2): all 9 metric and all 7 log candidates score the 1% smoke slice through the engine, one fold.

## Not done
- No full-scale runs (rule 7): no detector or fusion winner exists yet, no score files at full scale.
- Full 72-setting LSTM grid not run; Mac log detectors not run (OQ-42); `events_tag: full` Drain build not run.
- Markov on the smoke slice scored 16 of 85 rows (the rest have no text), by design.

## Open questions added
OQ-37 to OQ-42 in `docs/OPEN_QUESTIONS.md`.

## Next prompt needs
The user runs, one heavy process at a time: build the full template events, then the metric and log contests (`run_detectors`), then fusion (`run_fusion`); then the A+B real run. The user also checks `results/nab_constants.json` against the NAB repository.

## results/nab_constants.json
```json
{
  "source": "recalled, unverified",
  "note": "written from the published method (Lavin and Ahmad, 2015) without network access; the user checks the values against the NAB repository before any thesis table uses them. Do not change them.",
  "sigmoid": "2 / (1 + exp(slope * y)) - 1",
  "sigmoid_slope": 5.0,
  "window_days": 14,
  "window_rule": "the window_days days ending on the day of a linked Orion-related ticket (a choice of this project)",
  "profiles": {
    "standard": {
      "a_tp": 1.0,
      "a_fp": 0.11,
      "a_fn": 1.0
    },
    "reward_low_fp_rate": {
      "a_tp": 1.0,
      "a_fp": 0.22,
      "a_fn": 1.0
    },
    "reward_low_fn_rate": {
      "a_tp": 1.0,
      "a_fp": 0.11,
      "a_fn": 2.0
    }
  },
  "normalisation": "100 * (raw - null) / (perfect - null); null = -A_FN per window; perfect = A_TP * sigma(-1) per window",
  "threshold_fraction": 0.05,
  "config_file": "configs/evaluation.yaml"
}
```
