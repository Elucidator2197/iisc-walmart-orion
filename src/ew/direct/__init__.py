"""The DIRECT architecture, built as a reusable pipeline (direct_v1, 29 Oct 2026): frame -> model -> calibrated scores -> measures.

    config     experiment YAML (configs/experiments/<name>.yaml) + command-line overrides -> one resolved run configuration
    data       the frame of contest frame_v3b for an input set (train and validation blocks only; the test block is refused)
    pipeline   one classifier per issue, the 5 out-of-fold folds by week, isotonic calibration weighted to the whole-fleet rate -> raw and calibrated validation scores
    measures   Tables 1 and 2, early-warning curves, watchlists, split budget, ROC-AUC, average precision, Brier score (on the validation Saturdays W32-W36 only)
    registry   results/runs/<run_id>/ and results/runs/index.parquet / index.csv (counts only; a dashboard reads the index alone)
    search     the generic random search over the grid of configs/algorithms.yaml with 5-fold-by-week cross-validation on the training weeks
    run        one experiment end to end; the command is `python -m ew.run --experiment <name>`
    report     the direct_v1 tables from the registered runs
The MIXED architecture (detectors, then a fusion classifier) and the knowledge graph (KG) plug into the same interfaces (ew.algos.base). Test weeks W37-W41 and live weeks W42-W43 are never read.
"""
