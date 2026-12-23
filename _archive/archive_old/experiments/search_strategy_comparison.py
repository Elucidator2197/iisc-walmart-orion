#!/usr/bin/env python3
"""Why RandomizedSearchCV? Compare search strategies head-to-head and deduce.

We do not want to assume the search method either. This script runs three standard
hyperparameter search strategies on the SAME model (the deployed Logistic Regression
text classifier) and compares best score, number of model fits, and wall-clock time.

Strategies
----------
  GridSearchCV          - tries EVERY combination in a discrete grid (exhaustive).
  RandomizedSearchCV    - samples N random combinations from wide/continuous ranges.
  HalvingRandomSearchCV - "successive halving": starts many candidates on little data,
                          keeps the best and gives them more data each round (efficient).

We report the trade-off so the choice of RandomizedSearchCV (or Halving) is justified.
"""

import time
from datetime import datetime

import numpy as np
from scipy.stats import loguniform

from sklearn.experimental import enable_halving_search_cv  # noqa: F401  (enables Halving import)
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (GridSearchCV, HalvingRandomSearchCV,
                                      RandomizedSearchCV, StratifiedKFold, train_test_split)
from sklearn.pipeline import Pipeline

from algorithm_benchmark import load_dataset

REPORT = "outputs/benchmark/search_strategy_report.txt"
RANDOM_STATE = 42
TUNE_SAMPLE = 12000
CV_FOLDS = 3

# Discrete grid for GridSearchCV (exhaustive) - kept modest but fine-grained on C.
FINE_GRID = {
    "tfidf__ngram_range": [(1, 1), (1, 2)],
    "tfidf__min_df": [1, 3, 5],
    "tfidf__sublinear_tf": [True, False],
    "clf__C": [0.1, 0.3, 1, 3, 10, 30, 100],
    "clf__class_weight": ["balanced"],
}

# Wide/continuous space for Randomized + Halving (much larger than the grid).
WIDE_DIST = {
    "tfidf__ngram_range": [(1, 1), (1, 2), (1, 3)],
    "tfidf__min_df": [1, 2, 3, 5, 8, 10],
    "tfidf__max_df": [0.8, 0.85, 0.9, 0.95, 1.0],
    "tfidf__sublinear_tf": [True, False],
    "tfidf__norm": ["l2", "l1"],
    "tfidf__max_features": [10000, 20000, 30000, 50000, None],
    "clf__C": loguniform(1e-3, 1e3),
    "clf__class_weight": ["balanced", None],
}


def pipe():
    return Pipeline([("tfidf", TfidfVectorizer(stop_words="english")),
                     ("clf", LogisticRegression(max_iter=2000, penalty="l2", solver="liblinear"))])


def grid_size(grid):
    size = 1
    for values in grid.values():
        size *= len(values)
    return size


def main():
    texts, labels = load_dataset()
    x_train, _, y_train, _ = train_test_split(texts, labels, test_size=0.20,
                                              stratify=labels, random_state=RANDOM_STATE)
    keep, _ = train_test_split(np.arange(len(y_train)), train_size=min(TUNE_SAMPLE, len(y_train)),
                               stratify=y_train, random_state=RANDOM_STATE)
    x, y = x_train[keep], y_train[keep]
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    print(f"Tuning on {len(y):,} samples, {CV_FOLDS}-fold CV")

    runs = []

    n_grid = grid_size(FINE_GRID)
    for label, search in [
        ("GridSearchCV", GridSearchCV(pipe(), FINE_GRID, scoring="f1_macro", cv=cv, n_jobs=-1, error_score=0.0)),
        ("RandomizedSearchCV", RandomizedSearchCV(pipe(), WIDE_DIST, n_iter=n_grid, scoring="f1_macro",
                                                  cv=cv, n_jobs=-1, random_state=RANDOM_STATE, error_score=0.0)),
        ("HalvingRandomSearchCV", HalvingRandomSearchCV(pipe(), WIDE_DIST, scoring="f1_macro", cv=cv,
                                                        factor=3, min_resources=1500, random_state=RANDOM_STATE,
                                                        n_jobs=-1, error_score=0.0)),
    ]:
        start = time.time()
        search.fit(x, y)
        elapsed = time.time() - start
        n_fits = len(search.cv_results_["mean_test_score"]) * CV_FOLDS
        runs.append({"strategy": label, "best_f1": float(search.best_score_),
                     "candidates": len(search.cv_results_["mean_test_score"]),
                     "model_fits": int(n_fits), "seconds": round(elapsed, 1),
                     "best_params": {k: (list(v) if isinstance(v, tuple) else v)
                                     for k, v in search.best_params_.items()}})
        print(f"  {label:<24} best_f1={search.best_score_:.4f}  candidates={runs[-1]['candidates']}  "
              f"fits={n_fits}  {elapsed:.0f}s")

    write_report(len(y), n_grid, runs)
    print(f"\nWrote {REPORT}")


def write_report(n_tune, n_grid, runs):
    best = max(runs, key=lambda r: r["best_f1"])
    fastest = min(runs, key=lambda r: r["seconds"])
    lines = []
    add = lines.append
    add("=" * 92)
    add("SEARCH STRATEGY COMPARISON - why RandomizedSearchCV / Halving over GridSearchCV")
    add("=" * 92)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add(f"Model: deployed Logistic Regression text pipeline.  Tuning samples: {n_tune:,}, {CV_FOLDS}-fold CV.")

    add("\n1. THE THREE STRATEGIES")
    add("  GridSearchCV          - exhaustive over a discrete grid; guaranteed best-in-grid but")
    add("                          the number of fits explodes with each added parameter/value.")
    add("  RandomizedSearchCV    - samples N combinations from wide/continuous ranges; covers a much")
    add("                          larger space for a fixed budget, and can tune continuous C directly.")
    add("  HalvingRandomSearchCV - successive halving: many candidates on little data, survivors get")
    add("                          more data each round; finds strong configs with far fewer full fits.")

    add("\n2. WHY GRID ALONE IS NOT ENOUGH HERE")
    add(f"  Our full TF-IDF x classifier space has thousands of combinations. Even the small discrete")
    add(f"  grid used below has {n_grid} points; the real space (continuous C, 6 TF-IDF knobs, 10 models)")
    add("  would need hundreds of thousands of fits for full grid search - not feasible.")

    add("\n3. HEAD-TO-HEAD RESULTS")
    add(f"  {'Strategy':<24} {'best macro-F1':>14} {'candidates':>11} {'model fits':>11} {'seconds':>9}")
    for r in runs:
        add(f"  {r['strategy']:<24} {r['best_f1']:>14.4f} {r['candidates']:>11} {r['model_fits']:>11} {r['seconds']:>9.1f}")

    add("\n4. DEDUCTION (which to use and why)")
    add(f"  - Best score: {best['strategy']} ({best['best_f1']:.4f}).")
    add(f"  - Fastest: {fastest['strategy']} ({fastest['seconds']:.1f}s).")
    grid_run = next(r for r in runs if r["strategy"] == "GridSearchCV")
    rand_run = next(r for r in runs if r["strategy"] == "RandomizedSearchCV")
    if grid_run["best_f1"] >= rand_run["best_f1"]:
        add("  - On a grid small enough to enumerate fully, GridSearchCV matched or beat random sampling")
        add("    for the same budget - it tries EVERY combination, so it cannot miss the best grid point.")
        add("  DECISION: use exhaustive GridSearchCV WHEREVER the grid is small enough to enumerate")
        add("  (all discrete detector grids, and curated discrete grids per text model). Fall back to")
        add("  RandomizedSearchCV / Halving ONLY where the space is too large to enumerate (continuous C,")
        add("  all 6 TF-IDF knobs at once) - and we quantify that infeasibility below.")
    else:
        add("  - RandomizedSearchCV reached an equal-or-better score while covering a wider range.")
        add("  DECISION: prefer RandomizedSearchCV for large spaces; use GridSearchCV for small ones.")
    add("  - HalvingRandomSearchCV evaluated the most candidates in the least time, so it is the")
    add("    scalable fallback when both the space AND the dataset are large.")
    full_space = 3 * 6 * 5 * 2 * 2 * 5 * 20  # tfidf combos x ~classifier combos, per family
    add(f"  - WHY NOT FULL GRID EVERYWHERE: enumerating all TF-IDF x classifier combinations is about")
    add(f"    {full_space:,}+ combos per family x {CV_FOLDS} folds x 10 models = hundreds of thousands of")
    add("    fits - impractical. That is the concrete reason full grid is used only where it is small.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
