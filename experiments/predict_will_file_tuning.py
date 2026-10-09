#!/usr/bin/env python3
"""Early-Warning predictor - EXHAUSTIVE tuning of every algorithm (student-friendly).

Same rigorous process as Signals A/B/C: try every candidate algorithm, search its
hyperparameters exhaustively with GridSearchCV over good ranges, document every knob,
and pick the winner on held-out performance. Task = predict will-file-incident from
enriched pre-incident temporal features (150 features). Primary metric = ROC-AUC
(this is a ranking / early-warning task); we also report PR-AUC (classes are imbalanced).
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

DATASET = "data/temporal_dataset.csv"
REPORT = "outputs/predict/predict_will_file_tuning_report.txt"
DETAILED = "outputs/predict/predict_will_file_detailed_report.txt"
RESULTS_JSON = "outputs/predict/predict_will_file_tuning_results.json"
RANDOM_STATE = 42
CV_FOLDS = 4

HYPERPARAM_DOCS = {
    "clf__C": "Inverse regularisation strength: higher C = fit training data harder.",
    "clf__penalty": "Type of regularisation (l1 = sparse features, l2 = small weights).",
    "clf__class_weight": "Up-weight the minority (will-file) class to fight imbalance.",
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


def load_dataset():
    with open(DATASET, encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = [list(map(float, r)) for r in reader]
    data = np.array(rows, dtype=float)
    return data[:, 1:], data[:, 0].astype(int), header[1:]


def pipe(estimator, scale):
    steps = [("scale", StandardScaler())] if scale else []
    steps.append(("clf", estimator))
    return Pipeline(steps)


def families():
    """{name: (estimator, scale, grid, why)}. Grids are discrete and searched exhaustively."""
    C = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]
    return {
        "Baseline (most frequent)": (DummyClassifier(strategy="most_frequent"), False, {}, "Sanity floor."),
        "Gaussian NB": (GaussianNB(), True, {"clf__var_smoothing": [1e-9, 1e-8, 1e-7, 1e-6]},
            "Fast probabilistic baseline for numeric features."),
        "Logistic Regression": (LogisticRegression(max_iter=2000, solver="liblinear"), True,
            {"clf__C": C, "clf__penalty": ["l1", "l2"], "clf__class_weight": ["balanced", None]},
            "Interpretable, gives probabilities."),
        "Linear SVM": (LinearSVC(), True,
            {"clf__C": C, "clf__class_weight": ["balanced", None]},
            "Strong linear margin classifier."),
        "SGD": (SGDClassifier(max_iter=2000, random_state=RANDOM_STATE), True,
            {"clf__loss": ["log_loss", "hinge", "modified_huber"], "clf__alpha": [1e-5, 1e-4, 1e-3, 1e-2],
             "clf__penalty": ["l2", "l1", "elasticnet"], "clf__class_weight": ["balanced", None]},
            "Online linear model, scales well."),
        "K-Nearest Neighbors": (KNeighborsClassifier(), True,
            {"clf__n_neighbors": [5, 15, 25, 45], "clf__weights": ["uniform", "distance"],
             "clf__metric": ["euclidean", "manhattan"]},
            "Similar devices share outcomes."),
        "Decision Tree": (DecisionTreeClassifier(random_state=RANDOM_STATE), False,
            {"clf__max_depth": [5, 10, 20, None], "clf__min_samples_leaf": [1, 5, 20],
             "clf__criterion": ["gini", "entropy"], "clf__class_weight": ["balanced", None]},
            "Interpretable non-linear splits."),
        "Random Forest": (RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE), False,
            {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
             "clf__min_samples_leaf": [1, 5], "clf__max_features": ["sqrt", 0.3],
             "clf__class_weight": ["balanced", "balanced_subsample"]},
            "Strong non-linear ensemble."),
        "Extra Trees": (ExtraTreesClassifier(n_jobs=-1, random_state=RANDOM_STATE), False,
            {"clf__n_estimators": [200, 400], "clf__max_depth": [10, 20, None],
             "clf__min_samples_leaf": [1, 5], "clf__class_weight": ["balanced", "balanced_subsample"]},
            "Randomised forest, often strong on tabular."),
        "Hist Gradient Boosting": (HistGradientBoostingClassifier(random_state=RANDOM_STATE), False,
            {"clf__learning_rate": [0.03, 0.1, 0.3], "clf__max_iter": [200, 400],
             "clf__max_depth": [None, 6, 12], "clf__l2_regularization": [0.0, 1.0]},
            "Gradient-boosted trees, top tabular performer."),
    }


def clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}


def main():
    x, y, feature_names = load_dataset()
    print(f"Dataset: {x.shape[0]:,} rows x {x.shape[1]} features "
          f"({int(y.sum()):,} will-file / {int((y == 0).sum()):,} clean)")
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.30, stratify=y, random_state=RANDOM_STATE)
    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)

    family_results = {}
    best_rf_importances = None
    for name, (estimator, scale, grid, why) in families().items():
        search = GridSearchCV(pipe(estimator, scale), grid, scoring="roc_auc", cv=cv, n_jobs=-1, error_score=0.0)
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
            "best_params": clean(search.best_params_), "seconds": round(elapsed, 1),
            "all_combos": sorted(
                [{"params": clean(p), "cv_roc_auc": float(m), "cv_std": float(s)}
                 for p, m, s in zip(search.cv_results_["params"],
                                    search.cv_results_["mean_test_score"],
                                    search.cv_results_["std_test_score"])],
                key=lambda c: c["cv_roc_auc"], reverse=True),
        }
        if name == "Random Forest":
            best_rf_importances = sorted(zip(feature_names, best.named_steps["clf"].feature_importances_),
                                         key=lambda kv: kv[1], reverse=True)
        print(f"  [{name:<24}] combos={family_results[name]['combinations_tried']:<4} "
              f"cvAUC={search.best_score_:.3f} testAUC={family_results[name]['test_roc_auc']:.3f} ({elapsed:.0f}s)")

    write_report(x.shape, int(y.sum()), int((y == 0).sum()), len(y_train), len(y_test),
                 family_results, best_rf_importances)
    write_detailed_report(family_results)
    with open(RESULTS_JSON, "w", encoding="utf-8") as out:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"),
                   "families": family_results}, out, indent=2, default=str)
    print(f"\nWrote {REPORT}")
    print(f"Wrote {DETAILED}")


def write_report(shape, n_pos, n_neg, n_train, n_test, family_results, rf_importances):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_roc_auc"], reverse=True)
    lines = []
    add = lines.append
    add("=" * 96)
    add("EARLY-WARNING PREDICTOR - EXHAUSTIVE TUNING (every algorithm)")
    add("=" * 96)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. TASK & DATA")
    add("  Predict will-file-incident from enriched pre-incident temporal features.")
    add(f"  {shape[0]:,} devices x {shape[1]} features ({n_pos:,} will-file / {n_neg:,} clean).")
    add(f"  Train/test: {n_train:,}/{n_test:,} (stratified, seed {RANDOM_STATE}).")
    add("  Search: GridSearchCV (exhaustive), 4-fold CV, scoring=ROC-AUC. Also report PR-AUC.")

    add("\n2. WHAT EVERY HYPERPARAMETER MEANS")
    for key, doc in HYPERPARAM_DOCS.items():
        add(f"  {key:<22} {doc}")

    add("\n3. LEADERBOARD (ranked by held-out test ROC-AUC)")
    add(f"  {'Algorithm':<24} {'combos':>7} {'CV AUC':>8} {'Test AUC':>9} {'Test PR-AUC':>12}")
    for name, r in ranked:
        add(f"  {name:<24} {r['combinations_tried']:>7} {r['cv_roc_auc']:>8.3f} "
            f"{r['test_roc_auc']:>9.3f} {r['test_pr_auc']:>12.3f}")

    add("\n4. CHOSEN HYPERPARAMETERS PER ALGORITHM")
    for name, r in ranked:
        add(f"\n  >> {name} (every one of {r['combinations_tried']} combos tried; "
            f"test ROC-AUC={r['test_roc_auc']:.3f}, {r['seconds']}s)")
        add(f"     why: {r['why']}")
        for key, value in r["best_params"].items():
            add(f"        {key} = {value}")
            if key in HYPERPARAM_DOCS:
                add(f"            -> {HYPERPARAM_DOCS[key]}")

    if rf_importances:
        add("\n5. TOP DEGRADATION FEATURES (Random Forest importance)")
        for name, imp in rf_importances[:15]:
            add(f"  {name:<22} {imp:.4f}")

    winner, wr = ranked[0]
    add("\n6. DECISION")
    add(f"  Best: {winner} (test ROC-AUC {wr['test_roc_auc']:.3f}, PR-AUC {wr['test_pr_auc']:.3f}).")
    add("  Every algorithm was tuned exhaustively over its grid, so this compares each at its best.")
    if wr["test_roc_auc"] >= 0.75:
        add("  This is a usable early-warning model: it ranks soon-to-file devices well above healthy ones.")
    elif wr["test_roc_auc"] >= 0.68:
        add("  Moderate early-warning model - useful as a triage flag feeding a human, not autonomous action.")
    else:
        add("  Signal is weak even tuned; treat as a supporting feature, not a standalone predictor.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


def write_detailed_report(family_results):
    """List EVERY hyperparameter combination tried, with its cross-validated ROC-AUC."""
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_roc_auc"], reverse=True)
    lines = []
    add = lines.append
    add("=" * 100)
    add("EARLY-WARNING PREDICTOR - DETAILED PER-COMBINATION TUNING TRACE")
    add("=" * 100)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    add("For each algorithm: every hyperparameter combination tried and its 4-fold CV ROC-AUC")
    add("(mean +/- std), sorted best-first. The top row of each block is the chosen configuration.")

    for name, r in ranked:
        add("\n" + "=" * 100)
        add(f"{name}   -   {len(r['all_combos'])} combinations   -   "
            f"best CV={r['cv_roc_auc']:.4f}, held-out test ROC-AUC={r['test_roc_auc']:.4f}, PR-AUC={r['test_pr_auc']:.4f}")
        add(f"why considered: {r['why']}")
        add("-" * 100)
        add(f"  {'rank':>4} {'CV ROC-AUC':>16}  hyperparameters")
        for i, combo in enumerate(r["all_combos"], 1):
            params = ", ".join(f"{k.replace('clf__','')}={v}" for k, v in combo["params"].items()) or "(defaults)"
            marker = "  <== CHOSEN" if i == 1 else ""
            add(f"  {i:>4} {combo['cv_roc_auc']:>9.4f}±{combo['cv_std']:<5.3f}  {params}{marker}")

    with open(DETAILED, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
