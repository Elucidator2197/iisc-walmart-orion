#!/usr/bin/env python3
"""Reusable EXHAUSTIVE tuning harness for numeric-feature classification.

Given (X, y, feature_names) it tunes every candidate algorithm with GridSearchCV over a
good hyperparameter range, records EVERY combination's cross-validated score, evaluates
finalists on a held-out test set, and writes a summary report + a detailed per-combination
report so the final choice is fully justified.

Used by the monthly re-tuning of Signals B and C (and any numeric task).
"""

import csv
import json
import time
from datetime import datetime

import numpy as np

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

RANDOM_STATE = 42
CV_FOLDS = 4

HYPERPARAM_DOCS = {
    "clf__C": "Inverse regularisation strength: higher C = fit training data harder.",
    "clf__penalty": "Type of regularisation (l1 = sparse features, l2 = small weights).",
    "clf__class_weight": "Up-weight the minority class to fight imbalance.",
    "clf__loss": "The error function the model minimises.",
    "clf__alpha": "Regularisation strength (SGD): higher = simpler model.",
    "clf__n_neighbors": "KNN: how many nearest devices vote on the label.",
    "clf__weights": "KNN: weight neighbours equally or by closeness.",
    "clf__metric": "KNN: distance measure between devices.",
    "clf__max_depth": "Tree depth limit: deeper = more complex, higher overfit risk.",
    "clf__min_samples_leaf": "Minimum devices per leaf: larger = smoother.",
    "clf__criterion": "Tree split quality measure.",
    "clf__n_estimators": "Number of trees (more = stabler, slower).",
    "clf__max_features": "How many features each tree split may consider.",
    "clf__learning_rate": "Gradient boosting step size: smaller = slower but often better.",
    "clf__max_iter": "Boosting: number of boosting iterations (trees).",
    "clf__l2_regularization": "Boosting: penalty on leaf values to reduce overfit.",
    "clf__var_smoothing": "Naive Bayes: variance added for numerical stability.",
}


def _pipe(estimator, scale):
    steps = [("scale", StandardScaler())] if scale else []
    steps.append(("clf", estimator))
    return Pipeline(steps)


def families():
    C = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]
    return {
        "Baseline (most frequent)": (DummyClassifier(strategy="most_frequent"), False, {}, "Sanity floor."),
        "Gaussian NB": (GaussianNB(), True, {"clf__var_smoothing": [1e-9, 1e-8, 1e-7, 1e-6]},
            "Fast probabilistic baseline."),
        "Logistic Regression": (LogisticRegression(max_iter=2000, solver="liblinear"), True,
            {"clf__C": C, "clf__penalty": ["l1", "l2"], "clf__class_weight": ["balanced", None]},
            "Interpretable, gives probabilities."),
        "Linear SVM": (LinearSVC(), True, {"clf__C": C, "clf__class_weight": ["balanced", None]},
            "Strong linear margin classifier."),
        "SGD": (SGDClassifier(max_iter=2000, random_state=RANDOM_STATE), True,
            {"clf__loss": ["log_loss", "hinge", "modified_huber"], "clf__alpha": [1e-5, 1e-4, 1e-3, 1e-2],
             "clf__penalty": ["l2", "l1", "elasticnet"], "clf__class_weight": ["balanced", None]},
            "Online linear model, scales well."),
        "K-Nearest Neighbors": (KNeighborsClassifier(), True,
            {"clf__n_neighbors": [5, 15, 25, 45], "clf__weights": ["uniform", "distance"],
             "clf__metric": ["euclidean", "manhattan"]}, "Similar devices share outcomes."),
        "Decision Tree": (DecisionTreeClassifier(random_state=RANDOM_STATE), False,
            {"clf__max_depth": [5, 10, 20, None], "clf__min_samples_leaf": [1, 5, 20],
             "clf__criterion": ["gini", "entropy"], "clf__class_weight": ["balanced", None]},
            "Interpretable non-linear splits."),
        "Random Forest": (RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE), False,
            {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
             "clf__min_samples_leaf": [1, 5], "clf__max_features": ["sqrt", 0.3],
             "clf__class_weight": ["balanced", "balanced_subsample"]}, "Strong non-linear ensemble."),
        "Extra Trees": (ExtraTreesClassifier(n_jobs=-1, random_state=RANDOM_STATE), False,
            {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
             "clf__min_samples_leaf": [1, 5], "clf__class_weight": ["balanced", "balanced_subsample"]},
            "Randomised forest, strong on tabular."),
        "Hist Gradient Boosting": (HistGradientBoostingClassifier(random_state=RANDOM_STATE), False,
            {"clf__learning_rate": [0.03, 0.1, 0.3], "clf__max_iter": [200, 400],
             "clf__max_depth": [None, 6, 12], "clf__l2_regularization": [0.0, 1.0]},
            "Gradient-boosted trees, top tabular performer."),
    }


def _clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}


def run(x, y, feature_names, title, report, detailed, results_json):
    """Run the full exhaustive tuning and write reports. Returns family_results dict."""
    print(f"{title}: {x.shape[0]:,} rows x {x.shape[1]} features "
          f"({int(y.sum()):,} positive / {int((y == 0).sum()):,} negative)")
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.30, stratify=y, random_state=RANDOM_STATE)
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)

    family_results = {}
    rf_importances = None
    for name, (estimator, scale, grid, why) in families().items():
        search = GridSearchCV(_pipe(estimator, scale), grid, scoring="roc_auc", cv=cv, n_jobs=-1, error_score=0.0)
        start = time.time()
        search.fit(x_train, y_train)
        elapsed = time.time() - start
        best = search.best_estimator_
        if hasattr(best, "predict_proba"):
            scores = best.predict_proba(x_test)[:, 1]
        elif hasattr(best, "decision_function"):
            scores = best.decision_function(x_test)
        else:
            scores = best.predict(x_test)
        family_results[name] = {
            "why": why, "combinations_tried": len(search.cv_results_["mean_test_score"]),
            "cv_roc_auc": float(search.best_score_),
            "test_roc_auc": float(roc_auc_score(y_test, scores)),
            "test_pr_auc": float(average_precision_score(y_test, scores)),
            "best_params": _clean(search.best_params_), "seconds": round(elapsed, 1),
            "all_combos": sorted(
                [{"params": _clean(p), "cv_roc_auc": float(m), "cv_std": float(s)}
                 for p, m, s in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"],
                                    search.cv_results_["std_test_score"])],
                key=lambda c: c["cv_roc_auc"], reverse=True),
        }
        if name == "Random Forest":
            rf_importances = sorted(zip(feature_names, best.named_steps["clf"].feature_importances_),
                                    key=lambda kv: kv[1], reverse=True)
        print(f"  [{name:<24}] combos={family_results[name]['combinations_tried']:<4} "
              f"testAUC={family_results[name]['test_roc_auc']:.3f} ({elapsed:.0f}s)")

    _write_summary(title, x.shape, int(y.sum()), int((y == 0).sum()), family_results, rf_importances, report)
    _write_detailed(title, family_results, detailed)
    with open(results_json, "w", encoding="utf-8") as out:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"), "families": family_results},
                  out, indent=2, default=str)
    return family_results


def _write_summary(title, shape, n_pos, n_neg, family_results, rf_importances, path):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_roc_auc"], reverse=True)
    lines = [f"{'=' * 92}", title, "=" * 92, f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}"]
    lines.append(f"\nData: {shape[0]:,} rows x {shape[1]} features ({n_pos:,} positive / {n_neg:,} negative)")
    lines.append(f"Search: GridSearchCV (exhaustive), {CV_FOLDS}-fold CV, scoring=ROC-AUC.")
    lines.append("\nWHAT EVERY HYPERPARAMETER MEANS")
    for k, d in HYPERPARAM_DOCS.items():
        lines.append(f"  {k:<22} {d}")
    lines.append("\nLEADERBOARD (held-out test ROC-AUC)")
    lines.append(f"  {'Algorithm':<24} {'combos':>7} {'CV AUC':>8} {'Test AUC':>9} {'PR-AUC':>8}")
    for name, r in ranked:
        lines.append(f"  {name:<24} {r['combinations_tried']:>7} {r['cv_roc_auc']:>8.3f} "
                     f"{r['test_roc_auc']:>9.3f} {r['test_pr_auc']:>8.3f}")
    lines.append("\nCHOSEN HYPERPARAMETERS PER ALGORITHM")
    for name, r in ranked:
        lines.append(f"\n  >> {name} (test ROC-AUC={r['test_roc_auc']:.3f}, {r['combinations_tried']} combos)")
        for k, v in r["best_params"].items():
            lines.append(f"        {k} = {v}")
    if rf_importances:
        lines.append("\nTOP FEATURES (Random Forest importance)")
        for name, imp in rf_importances[:15]:
            lines.append(f"  {name:<26} {imp:.4f}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _write_detailed(title, family_results, path):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_roc_auc"], reverse=True)
    lines = [f"{'=' * 100}", f"{title} - DETAILED PER-COMBINATION TRACE", "=" * 100,
             f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
             "Every hyperparameter combination tried with its 4-fold CV ROC-AUC (best-first)."]
    for name, r in ranked:
        lines.append("\n" + "=" * 100)
        lines.append(f"{name}   -   {len(r['all_combos'])} combinations   -   "
                     f"best CV={r['cv_roc_auc']:.4f}, test ROC-AUC={r['test_roc_auc']:.4f}")
        lines.append(f"why considered: {r['why']}")
        lines.append("-" * 100)
        lines.append(f"  {'rank':>4} {'CV ROC-AUC':>16}  hyperparameters")
        for i, combo in enumerate(r["all_combos"], 1):
            params = ", ".join(f"{k.replace('clf__','')}={v}" for k, v in combo["params"].items()) or "(defaults)"
            marker = "  <== CHOSEN" if i == 1 else ""
            lines.append(f"  {i:>4} {combo['cv_roc_auc']:>9.4f}\u00b1{combo['cv_std']:<5.3f}  {params}{marker}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
