#!/usr/bin/env python3
"""Signal A - EXHAUSTIVE grid tuning of every candidate algorithm (student-friendly).

Project rule: try every possible combination wherever it is computationally feasible.
So here we use GridSearchCV (which evaluates EVERY point in the grid) instead of random
sampling. The search-strategy choice itself is justified empirically in
search_strategy_report.txt (GridSearchCV matched/beat random on enumerable grids).

Where a full grid would be too large to enumerate (continuous C across all 6 TF-IDF
knobs x 10 models = hundreds of thousands of fits), we keep a curated-but-COMPLETE
discrete grid: every combination of the listed values is tried. The number of
combinations per algorithm is printed so the cost is transparent.
"""

import json
import time
from datetime import datetime

import numpy as np

from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import (LogisticRegression, PassiveAggressiveClassifier,
                                  RidgeClassifier, SGDClassifier)
from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

from algorithm_benchmark import load_dataset

REPORT = "outputs/signals/signal_a_tuning_report.txt"
RESULTS_JSON = "outputs/signals/signal_a_tuning_results.json"
RANDOM_STATE = 42
TUNE_SAMPLE = 12000
# KNN / Decision Tree / Random Forest are O(n^2)-ish here, so exhaustive grid search on
# 12k rows is impractical. They tune on a smaller subsample (documented in the report);
# the winner is still refit and scored on the FULL train/test split like every model.
HEAVY_SAMPLE = 4000
HEAVY_MODELS = {"K-Nearest Neighbors", "Decision Tree", "Random Forest"}
CV_FOLDS = 3

# Shared TF-IDF grid - kept lean so the FULL cross-product with each classifier grid
# stays enumerable. Every combination of these values is tried (exhaustive).
TFIDF_GRID = {
    "tfidf__ngram_range": [(1, 1), (1, 2)],
    "tfidf__min_df": [1, 5],
    "tfidf__sublinear_tf": [True, False],
    "tfidf__max_features": [30000, 50000],
}

HYPERPARAM_DOCS = {
    "tfidf__ngram_range": "How many neighbouring words to group (1=single words, up to 2-word phrases).",
    "tfidf__min_df": "Ignore terms appearing in fewer than this many tickets (drops rare noise).",
    "tfidf__sublinear_tf": "Use log(term frequency) so one repeated word does not dominate.",
    "tfidf__max_features": "Cap on vocabulary size (keep the most informative terms).",
    "svd__n_components": "Compress sparse TF-IDF into this many dense dimensions (needed by tree/KNN).",
    "clf__alpha": "Smoothing (NB) or regularisation strength (SGD/Ridge): higher = simpler model.",
    "clf__fit_prior": "Whether to learn class prior probabilities from the data.",
    "clf__norm": "ComplementNB: whether to normalise the learned weights.",
    "clf__n_neighbors": "KNN: how many nearest tickets vote on the label.",
    "clf__weights": "KNN: treat neighbours equally, or weight closer ones more.",
    "clf__metric": "KNN: distance measure between tickets.",
    "clf__max_depth": "Tree depth limit: deeper = more complex, higher overfit risk.",
    "clf__min_samples_leaf": "Minimum tickets per leaf: larger = smoother, less overfit.",
    "clf__criterion": "Tree split quality measure (gini or entropy).",
    "clf__C": "Inverse regularisation strength: higher C = fit training data harder.",
    "clf__penalty": "Type of regularisation (l1 = sparse features, l2 = small weights).",
    "clf__class_weight": "Whether to up-weight the minority class to fight imbalance.",
    "clf__loss": "The error function the model minimises.",
    "clf__n_estimators": "Random Forest: number of trees (more = stabler, slower).",
}


def build_pipeline(estimator, needs_svd):
    steps = [("tfidf", TfidfVectorizer(stop_words="english"))]
    if needs_svd:
        steps.append(("svd", TruncatedSVD(random_state=RANDOM_STATE)))
    steps.append(("clf", estimator))
    return Pipeline(steps)


def families():
    """Return {name: (estimator, needs_svd, classifier_grid, why)}. Grids are DISCRETE."""
    C_FINE = [0.03, 0.1, 0.3, 1, 3, 10, 30, 100]
    ALPHA_FINE = [0.001, 0.01, 0.1, 0.3, 1, 3, 10]
    return {
        "Multinomial NB": (MultinomialNB(), False,
            {"clf__alpha": ALPHA_FINE, "clf__fit_prior": [True, False]},
            "Classic fast text baseline."),
        "Complement NB": (ComplementNB(), False,
            {"clf__alpha": ALPHA_FINE, "clf__norm": [True, False]},
            "Naive Bayes variant for imbalanced text."),
        "K-Nearest Neighbors": (KNeighborsClassifier(), True,
            {"svd__n_components": [100, 200], "clf__n_neighbors": [15, 25, 45],
             "clf__weights": ["uniform", "distance"], "clf__metric": ["cosine", "euclidean"]},
            "Simple 'similar tickets share labels' baseline."),
        "Decision Tree": (DecisionTreeClassifier(random_state=RANDOM_STATE), True,
            {"svd__n_components": [100, 200], "clf__max_depth": [20, 40, None],
             "clf__min_samples_leaf": [1, 5], "clf__criterion": ["gini", "entropy"],
             "clf__class_weight": ["balanced", None]},
            "Interpretable non-linear rule splits."),
        "Logistic Regression": (LogisticRegression(max_iter=2000, solver="liblinear"), False,
            {"clf__C": C_FINE, "clf__penalty": ["l1", "l2"], "clf__class_weight": ["balanced", None]},
            "Interpretable, gives probabilities (deploy candidate)."),
        "Linear SVM": (LinearSVC(), False,
            {"clf__C": C_FINE, "clf__loss": ["hinge", "squared_hinge"], "clf__class_weight": ["balanced", None]},
            "Strong high-dimensional text classifier."),
        "SGD": (SGDClassifier(max_iter=2000, random_state=RANDOM_STATE), False,
            {"clf__loss": ["log_loss", "hinge", "modified_huber"], "clf__alpha": [1e-6, 1e-5, 1e-4, 1e-3],
             "clf__penalty": ["l2", "l1", "elasticnet"], "clf__class_weight": ["balanced", None]},
            "Online linear model, scales to huge data."),
        "Passive Aggressive": (PassiveAggressiveClassifier(max_iter=2000, random_state=RANDOM_STATE), False,
            {"clf__C": C_FINE, "clf__loss": ["hinge", "squared_hinge"], "clf__class_weight": ["balanced", None]},
            "Fast online linear learner for text."),
        "Ridge": (RidgeClassifier(), False,
            {"clf__alpha": [0.01, 0.03, 0.1, 0.3, 1, 3, 10, 30, 100], "clf__class_weight": ["balanced", None]},
            "Regularised linear classifier."),
        "Random Forest": (RandomForestClassifier(n_jobs=-1, random_state=RANDOM_STATE), True,
            {"svd__n_components": [100, 200], "clf__n_estimators": [200, 400],
             "clf__max_depth": [20, 40, None], "clf__min_samples_leaf": [1, 5],
             "clf__class_weight": ["balanced", "balanced_subsample"]},
            "Non-linear ensemble on reduced features."),
    }


def clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}


def top_configs(search, k=5):
    results = search.cv_results_
    order = np.argsort(-results["mean_test_score"])[:k]
    return [{"mean_cv_f1_macro": float(results["mean_test_score"][i]),
             "std_cv_f1_macro": float(results["std_test_score"][i]),
             "params": clean(results["params"][i])} for i in order]


def main():
    print("Loading dataset...")
    texts, labels = load_dataset()
    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.20, stratify=labels, random_state=RANDOM_STATE)
    keep, _ = train_test_split(np.arange(len(y_train)), train_size=min(TUNE_SAMPLE, len(y_train)),
                               stratify=y_train, random_state=RANDOM_STATE)
    x_tune, y_tune = x_train[keep], y_train[keep]
    print(f"  {len(labels):,} samples | train {len(y_train):,} | test {len(y_test):,} | tune {len(y_tune):,}")

    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    heavy_keep, _ = train_test_split(np.arange(len(y_tune)), train_size=min(HEAVY_SAMPLE, len(y_tune)),
                                     stratify=y_tune, random_state=RANDOM_STATE)
    x_heavy, y_heavy = x_tune[heavy_keep], y_tune[heavy_keep]
    family_results = {}
    for name, (estimator, needs_svd, clf_grid, why) in families().items():
        grid = {**TFIDF_GRID, **clf_grid}
        fit_x, fit_y = (x_heavy, y_heavy) if name in HEAVY_MODELS else (x_tune, y_tune)
        search = GridSearchCV(build_pipeline(estimator, needs_svd), grid, scoring="f1_macro",
                              cv=cv, n_jobs=-1, error_score=0.0)
        start = time.time()
        search.fit(fit_x, fit_y)
        elapsed = time.time() - start
        n_candidates = len(search.cv_results_["mean_test_score"])
        best = search.best_estimator_
        best.fit(x_train, y_train)
        test_f1 = float(f1_score(y_test, best.predict(x_test), average="macro"))
        family_results[name] = {
            "why_candidate": why, "combinations_tried": int(n_candidates),
            "model_fits": int(n_candidates * CV_FOLDS),
            "tune_rows": int(len(fit_y)),
            "best_cv_f1_macro": float(search.best_score_), "test_f1_macro": test_f1,
            "best_params": clean(search.best_params_), "top_configs": top_configs(search),
            "search_seconds": round(elapsed, 1),
        }
        print(f"  [{name:<20}] combos={n_candidates:<5} tunedCV={search.best_score_:.4f} "
              f"test={test_f1:.4f} ({elapsed:.0f}s)")

    write_report(len(labels), len(y_train), len(y_test), len(y_tune), family_results)
    with open(RESULTS_JSON, "w", encoding="utf-8") as output:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"), "search": "GridSearchCV (exhaustive)",
                   "cv_folds": CV_FOLDS, "tune_sample": len(y_tune), "families": family_results},
                  output, indent=2, default=str)
    print(f"\nWrote {REPORT}")
    print(f"Wrote {RESULTS_JSON}")


def write_report(total, n_train, n_test, n_tune, family_results):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_f1_macro"], reverse=True)
    total_fits = sum(r["model_fits"] for _, r in ranked)
    lines = []
    add = lines.append
    add("=" * 96)
    add("SIGNAL A - EXHAUSTIVE GRID TUNING (GridSearchCV, every combination)")
    add("=" * 96)
    add(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    add("\n1. SEARCH METHOD (justified in search_strategy_report.txt)")
    add("  GridSearchCV evaluates EVERY combination in each grid. On enumerable grids it matched or")
    add("  beat random search, so we use it here. Where full enumeration is infeasible we keep a")
    add("  curated-but-complete discrete grid; the combination count per model is shown below.")

    add("\n2. SETUP")
    add(f"  Samples: {total:,} (train {n_train:,} / test {n_test:,}); tuning subsample {n_tune:,}")
    add(f"  {CV_FOLDS}-fold CV, scoring=macro-F1, seed {RANDOM_STATE}")
    add(f"  Total model fits across all algorithms: {total_fits:,}")

    add("\n3. WHAT EVERY HYPERPARAMETER MEANS")
    for key, doc in HYPERPARAM_DOCS.items():
        add(f"  {key:<24} {doc}")

    add("\n4. SHARED TF-IDF GRID (every combination tried)")
    for key, values in TFIDF_GRID.items():
        add(f"  {key:<24} {values}")

    add("\n5. LEADERBOARD (ranked by held-out test macro-F1)")
    add(f"  {'Algorithm':<22} {'combos':>7} {'fits':>7} {'CV F1':>7} {'Test F1':>8}")
    for name, res in ranked:
        add(f"  {name:<22} {res['combinations_tried']:>7} {res['model_fits']:>7} "
            f"{res['best_cv_f1_macro']:>7.4f} {res['test_f1_macro']:>8.4f}")

    add("\n6. PER-ALGORITHM: GRID SIZE + CHOSEN HYPERPARAMETERS (with meaning)")
    for name, res in ranked:
        add(f"\n  >> {name}   (every one of {res['combinations_tried']} combinations tried; "
            f"tuned CV={res['best_cv_f1_macro']:.4f}, test={res['test_f1_macro']:.4f}, {res['search_seconds']}s)")
        add(f"     why candidate: {res['why_candidate']}")
        add("     chosen hyperparameters:")
        for key, value in res["best_params"].items():
            add(f"        {key} = {value}")
            if key in HYPERPARAM_DOCS:
                add(f"            -> {HYPERPARAM_DOCS[key]}")

    winner, wres = ranked[0]
    deploy = "Logistic Regression"
    dres = family_results[deploy]
    add("\n7. DECISION (with reasoning)")
    add(f"  Best tuned test macro-F1: {winner} ({wres['test_f1_macro']:.4f}).")
    add(f"  Deploy candidate: {deploy} (tuned test macro-F1 {dres['test_f1_macro']:.4f}).")
    add("  - Every algorithm was tuned by trying every combination in its grid, so the ranking")
    add("    compares each at its exhaustively-found best, not with assumed defaults.")
    if winner == deploy:
        add("  - Logistic Regression is both the top scorer AND interpretable with probabilities -> deploy it.")
    else:
        gap = wres["test_f1_macro"] - dres["test_f1_macro"]
        add(f"  - {winner} scores highest, but Logistic Regression is within {gap:.3f} and is interpretable")
        add("    with native probabilities the fusion stage needs -> deploy Logistic Regression, keep")
        add(f"    {winner} as the accuracy-ceiling reference.")

    with open(REPORT, "w", encoding="utf-8") as report:
        report.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
