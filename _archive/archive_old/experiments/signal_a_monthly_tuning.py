#!/usr/bin/env python3
"""Signal A (text) - EXHAUSTIVE re-tuning on the NEW monthly incidents (detailed report).

Reuses the exhaustive per-algorithm grids from signal_a_tuning, but reads the monthly
incidents and records EVERY hyperparameter combination's CV macro-F1 for a detailed,
justifiable report.
"""

import csv
import glob
import json
import time
from datetime import datetime

import numpy as np

from sklearn.metrics import f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split

import signal_a_tuning as sat  # reuse families(), build_pipeline, TFIDF_GRID, HYPERPARAM_DOCS

MONTHLY_GLOB = "data/monthly_pull/snow_incidents_week_*.jsonl"
REPORT = "outputs/signals/signal_a_monthly_report.txt"
DETAILED = "outputs/signals/signal_a_monthly_detailed.txt"
RESULTS_JSON = "outputs/signals/signal_a_monthly_results.json"
RANDOM_STATE = 42
CV_FOLDS = 3
TUNE_SAMPLE = 12000
HEAVY_SAMPLE = 4000
HEAVY_MODELS = {"K-Nearest Neighbors", "Decision Tree", "Random Forest"}

HW_RES_KW = {"reboot", "replaced", "swap", "hardware", "nic", "cable", "rma", "whole unit",
             "power cycle", "reimag", "rebuild", "reseat", "battery"}
SW_RES_KW = {"reset password", "cleared cache", "updated", "configured", "reinstall", "permission",
             "access grant", "enrollment", "guided user", "resolved by caller", "unlocked",
             "license", "profile", "certificate"}


def resolution_label(close_notes):
    text = (close_notes or "").lower()
    if not text.strip():
        return None
    hw = sum(1 for k in HW_RES_KW if k in text)
    sw = sum(1 for k in SW_RES_KW if k in text)
    if hw > sw and hw > 0:
        return "hardware"
    if sw > hw and sw > 0:
        return "software"
    return None


def load_monthly():
    texts, labels = [], []
    for path in glob.glob(MONTHLY_GLOB):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    inc = json.loads(line)
                except json.JSONDecodeError:
                    continue
                label = resolution_label(inc.get("close_notes"))
                if not label:
                    continue
                text = (inc.get("short_description", "") + " " + inc.get("description", "")).strip()
                if text:
                    texts.append(text)
                    labels.append(label)
    return np.array(texts, dtype=object), np.array(labels)


def clean(params):
    return {k: (list(v) if isinstance(v, tuple) else v) for k, v in params.items()}


def main():
    print("Loading monthly incidents...")
    texts, labels = load_monthly()
    print(f"  {len(labels):,} labeled ({int((labels=='hardware').sum()):,} HW / {int((labels=='software').sum()):,} SW)")

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.20, stratify=labels, random_state=RANDOM_STATE)
    keep, _ = train_test_split(np.arange(len(y_train)), train_size=min(TUNE_SAMPLE, len(y_train)),
                               stratify=y_train, random_state=RANDOM_STATE)
    x_tune, y_tune = x_train[keep], y_train[keep]
    heavy_keep, _ = train_test_split(np.arange(len(y_tune)), train_size=min(HEAVY_SAMPLE, len(y_tune)),
                                     stratify=y_tune, random_state=RANDOM_STATE)
    x_heavy, y_heavy = x_tune[heavy_keep], y_tune[heavy_keep]

    cv = StratifiedKFold(n_splits=CV_FOLDS, shuffle=True, random_state=RANDOM_STATE)
    family_results = {}
    for name, (estimator, needs_svd, clf_grid, why) in sat.families().items():
        grid = {**sat.TFIDF_GRID, **clf_grid}
        fit_x, fit_y = (x_heavy, y_heavy) if name in HEAVY_MODELS else (x_tune, y_tune)
        search = GridSearchCV(sat.build_pipeline(estimator, needs_svd), grid, scoring="f1_macro",
                              cv=cv, n_jobs=-1, error_score=0.0)
        start = time.time()
        search.fit(fit_x, fit_y)
        elapsed = time.time() - start
        best = search.best_estimator_
        best.fit(x_train, y_train)
        test_f1 = float(f1_score(y_test, best.predict(x_test), average="macro"))
        family_results[name] = {
            "why": why, "combinations_tried": len(search.cv_results_["mean_test_score"]),
            "cv_f1_macro": float(search.best_score_), "test_f1_macro": test_f1,
            "best_params": clean(search.best_params_), "seconds": round(elapsed, 1),
            "all_combos": sorted(
                [{"params": clean(p), "cv_f1_macro": float(m), "cv_std": float(s)}
                 for p, m, s in zip(search.cv_results_["params"], search.cv_results_["mean_test_score"],
                                    search.cv_results_["std_test_score"])],
                key=lambda c: c["cv_f1_macro"], reverse=True),
        }
        print(f"  [{name:<22}] combos={family_results[name]['combinations_tried']:<4} "
              f"cvF1={search.best_score_:.3f} testF1={test_f1:.3f} ({elapsed:.0f}s)")

    write_summary(len(labels), family_results)
    write_detailed(family_results)
    with open(RESULTS_JSON, "w", encoding="utf-8") as out:
        json.dump({"generated": datetime.now().isoformat(timespec="seconds"), "families": family_results},
                  out, indent=2, default=str)
    print(f"\nWrote {REPORT}\nWrote {DETAILED}")


def write_summary(total, family_results):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_f1_macro"], reverse=True)
    lines = ["=" * 92, "SIGNAL A (TEXT) - MONTHLY RE-TUNE (exhaustive)", "=" * 92,
             f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}", f"Labeled monthly incidents: {total:,}",
             "Search: GridSearchCV (exhaustive), 3-fold CV, scoring=macro-F1.",
             "\nWHAT EVERY HYPERPARAMETER MEANS"]
    for k, d in sat.HYPERPARAM_DOCS.items():
        lines.append(f"  {k:<24} {d}")
    lines.append("\nLEADERBOARD (held-out test macro-F1)")
    lines.append(f"  {'Algorithm':<22} {'combos':>7} {'CV F1':>7} {'Test F1':>8}")
    for name, r in ranked:
        lines.append(f"  {name:<22} {r['combinations_tried']:>7} {r['cv_f1_macro']:>7.4f} {r['test_f1_macro']:>8.4f}")
    lines.append("\nCHOSEN HYPERPARAMETERS PER ALGORITHM")
    for name, r in ranked:
        lines.append(f"\n  >> {name} (test macro-F1={r['test_f1_macro']:.4f})")
        for k, v in r["best_params"].items():
            lines.append(f"        {k} = {v}")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def write_detailed(family_results):
    ranked = sorted(family_results.items(), key=lambda kv: kv[1]["test_f1_macro"], reverse=True)
    lines = ["=" * 100, "SIGNAL A (TEXT) MONTHLY - DETAILED PER-COMBINATION TRACE", "=" * 100,
             f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
             "Every hyperparameter combination tried with its 3-fold CV macro-F1 (best-first)."]
    for name, r in ranked:
        lines.append("\n" + "=" * 100)
        lines.append(f"{name}   -   {len(r['all_combos'])} combinations   -   "
                     f"best CV={r['cv_f1_macro']:.4f}, test macro-F1={r['test_f1_macro']:.4f}")
        lines.append(f"why considered: {r['why']}")
        lines.append("-" * 100)
        lines.append(f"  {'rank':>4} {'CV macro-F1':>16}  hyperparameters")
        for i, combo in enumerate(r["all_combos"], 1):
            params = ", ".join(f"{k.replace('clf__','').replace('tfidf__','tfidf.').replace('svd__','svd.')}={v}"
                               for k, v in combo["params"].items())
            marker = "  <== CHOSEN" if i == 1 else ""
            lines.append(f"  {i:>4} {combo['cv_f1_macro']:>9.4f}\u00b1{combo['cv_std']:<5.3f}  {params}{marker}")
    with open(DETAILED, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
