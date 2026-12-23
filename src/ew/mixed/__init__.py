"""Contest mixed_v1 (30 Oct 2026): the MIXED architecture, one detector algorithm and one fusion algorithm.

Detectors (no tickets used): a robust z-score per reading family (12 families), computed every day for the whole fleet. Fusion: XGBoost (the step-16 setting), one model per issue, on the 12 family
scores (F1), + PROFILE (F2), + HISTORY (F3); isotonic calibration on the last four training weeks. Event triggers: a family score above a threshold raises an alert on the day. Plug-ins: `ew.algos`
(detector `robust_zscore`, classifier `xgboost` / `logistic_regression`), settings in configs/algorithms.yaml, experiments in configs/experiments/mixed_v1_*.yaml.
Train W22-W31, validation W32-W36; the test weeks W37-W41 and the live weeks W42-W43 are never read or scored.
"""
