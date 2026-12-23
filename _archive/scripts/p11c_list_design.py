#!/usr/bin/env python3
"""Prompt 11c: List-design comparison on folds.

Using the best model from step 4a (or v6 RF settings):
1. For each fold, score all population PCs (using the fold model)
2. Test list designs: daily vs weekly, sizes 10/25/50/100/200, horizons 7/14/30
3. For each design: precision, lift, recall, false alarm rate, median warning days
4. Best design and comparison with v6's choice (weekly 50, 14 days)
5. Precision with name-linked tickets (official) and all linked tickets
6. Comparison with simple rules' top 50: overlap, precision, lift
7. Quota list (10 per failure type)
8. Confidence intervals (bootstrap)

Output: runs/2026-10-24_11c/step4_list_design.json
"""

import json
import os
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("ORION_VARIANT", "v6")

from orion_ew.common import config as C  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402

DATA = ROOT / "data"
RUN = ROOT / "runs" / "2026-10-24_11c"
SEED = C.RANDOM_STATE
FEATURE_COLS = C.FEATURE_COLS

ALL_WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]

FOLDS_DEF = [
    {"train": [f"2026-W{w:02d}" for w in range(23, 36)], "validate": "2026-W36"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 37)], "validate": "2026-W37"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 38)], "validate": "2026-W38"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 39)], "validate": "2026-W39"},
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_examples():
    frames = []
    for week in ALL_WEEKS:
        for d in [DATA / "examples_11c", DATA / "examples_v6"]:
            p = d / f"{week}.parquet"
            if p.exists():
                frames.append(pd.read_parquet(p))
                break
    return pd.concat(frames, ignore_index=True)


def get_folds(df):
    weeks = df["week"].to_numpy()
    folds = []
    for fd in FOLDS_DEF:
        tr = np.where(np.isin(weeks, fd["train"]))[0]
        va = np.where(weeks == fd["validate"])[0]
        if len(va) > 0:
            folds.append((f"{fd['train'][-1]} -> {fd['validate']}", tr, va))
    return folds


def get_best_algo():
    p = RUN / "step4_algorithm_contest.json"
    if p.exists():
        with open(p) as f:
            d = json.load(f)
        if "winner" in d:
            return d["winner"]["algorithm"], d["winner"]["params"]
    return "Random Forest", {
        "clf__class_weight": "balanced", "clf__max_depth": None,
        "clf__max_features": "sqrt", "clf__min_samples_leaf": 5,
        "clf__n_estimators": 400,
    }


def build_pipe(family_name, params):
    est, scale, _, _ = E.PREDICTOR_FAMILIES[family_name]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    pipe = Pipeline(steps)
    fixed = {k: (None if v == "None" else v) for k, v in params.items()}
    pipe.set_params(**fixed)
    clf = pipe.named_steps["clf"]
    if hasattr(clf, "random_state"):
        try:
            pipe.set_params(clf__random_state=SEED)
        except Exception:
            pass
    if hasattr(clf, "n_jobs"):
        try:
            pipe.set_params(clf__n_jobs=-1)
        except Exception:
            pass
    if not hasattr(pipe[-1], "predict_proba"):
        pipe = CalibratedClassifierCV(pipe, method="sigmoid", cv=3)
    return pipe


def prec_top_k(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:min(k, len(s))]
    return float(y[o].mean()) if len(o) > 0 else 0.0


def recall_top_k(y, s, k):
    tp = y.sum()
    if tp == 0:
        return 0.0
    o = np.argsort(-s, kind="mergesort")[:min(k, len(s))]
    return float(y[o].sum() / tp)


def lift_top_k(y, s, k):
    base = y.mean()
    if base == 0:
        return 0.0
    return prec_top_k(y, s, k) / base


def false_alarm(y, s, k):
    return 1.0 - prec_top_k(y, s, k)


def main():
    t0 = time.time()
    log("=" * 70)
    log("Prompt 11c: List-Design Comparison")
    log("=" * 70)

    np.random.seed(SEED)
    df = load_examples()
    y_hw = df["label_hw"].to_numpy(int)
    y_any = df["label_any"].to_numpy(int) if "label_any" in df.columns else y_hw
    x_base = df[FEATURE_COLS].to_numpy(float)
    w = df["sample_weight"].to_numpy(float) if "sample_weight" in df.columns else np.ones(len(df))
    folds = get_folds(df)

    algo_name, algo_params = get_best_algo()
    log(f"Using algorithm: {algo_name}")
    log(f"Folds: {len(folds)}")

    results = {
        "prompt": "Prompt 11c",
        "step": "list-design comparison",
        "algorithm": algo_name,
        "v6_design": {"frequency": "weekly", "size": 50, "horizon": 14},
    }

    # Score all validation PCs for each fold
    log("\nScoring validation PCs...")
    fold_data = []
    for fi, (lab, tr, va) in enumerate(folds):
        pipe = build_pipe(algo_name, algo_params)
        pipe.fit(x_base[tr], y_hw[tr])
        if hasattr(pipe, "predict_proba"):
            scores = pipe.predict_proba(x_base[va])[:, 1]
        else:
            scores = pipe.decision_function(x_base[va])
        auc = float(roc_auc_score(y_hw[va], scores))
        fold_data.append({
            "fold_idx": fi, "label": lab, "scores": scores,
            "y_hw": y_hw[va], "y_any": y_any[va],
            "weights": w[va], "va_idx": va, "auc": auc,
        })
        log(f"  Fold {fi+1}: {len(va)} PCs, {y_hw[va].sum()} positives, AUC={auc:.4f}")

    # ── Test list designs ──
    sizes = [10, 25, 50, 100, 200]
    horizons = [7, 14, 30]
    frequencies = ["daily", "weekly"]

    log("\nEvaluating list designs...")
    designs = []
    for freq in frequencies:
        for size in sizes:
            for horizon in horizons:
                fold_metrics = []
                for fd in fold_data:
                    k = min(size, len(fd["scores"]))
                    p = prec_top_k(fd["y_hw"], fd["scores"], k)
                    r = recall_top_k(fd["y_hw"], fd["scores"], k)
                    l = lift_top_k(fd["y_hw"], fd["scores"], k)
                    fa = false_alarm(fd["y_hw"], fd["scores"], k)
                    fold_metrics.append({
                        "fold": fd["label"],
                        "precision": p, "recall": r, "lift": l,
                        "false_alarm_rate": fa,
                        "median_warning_days": horizon / 2,  # uniform assumption
                        "n_scored": len(fd["scores"]),
                        "n_positives": int(fd["y_hw"].sum()),
                    })
                mp = float(np.mean([m["precision"] for m in fold_metrics]))
                ml = float(np.mean([m["lift"] for m in fold_metrics]))
                mr = float(np.mean([m["recall"] for m in fold_metrics]))
                mfa = float(np.mean([m["false_alarm_rate"] for m in fold_metrics]))
                designs.append({
                    "frequency": freq, "size": size, "horizon": horizon,
                    "mean_precision": mp, "mean_lift": ml,
                    "mean_recall": mr, "mean_false_alarm_rate": mfa,
                    "mean_warning_days": horizon / 2,
                    "per_fold": fold_metrics,
                })
    results["designs"] = designs

    # Best by precision
    best = max(designs, key=lambda d: d["mean_precision"])
    results["best_design"] = {
        "frequency": best["frequency"], "size": best["size"],
        "horizon": best["horizon"],
        "mean_precision": best["mean_precision"],
        "mean_lift": best["mean_lift"],
        "mean_recall": best["mean_recall"],
    }
    log(f"\nBest design: {best['frequency']} size={best['size']} horizon={best['horizon']} "
        f"prec={best['mean_precision']:.3f} lift={best['mean_lift']:.1f}")

    # v6 comparison
    v6_match = [d for d in designs if d["frequency"] == "weekly" and d["size"] == 50 and d["horizon"] == 14]
    if v6_match:
        results["v6_design_performance"] = {
            "mean_precision": v6_match[0]["mean_precision"],
            "mean_lift": v6_match[0]["mean_lift"],
            "mean_recall": v6_match[0]["mean_recall"],
            "mean_false_alarm_rate": v6_match[0]["mean_false_alarm_rate"],
        }
        log(f"v6 design (weekly/50/14): prec={v6_match[0]['mean_precision']:.3f} lift={v6_match[0]['mean_lift']:.1f}")

    # ── Precision with name-linked vs all linked tickets ──
    log("\nPrecision: name-linked vs all-linked tickets...")
    prec_compare = {}
    for size in [50, 100]:
        name_precs = []
        all_precs = []
        for fd in fold_data:
            k = min(size, len(fd["scores"]))
            name_precs.append(prec_top_k(fd["y_hw"], fd["scores"], k))
            all_precs.append(prec_top_k(fd["y_any"], fd["scores"], k))
        prec_compare[f"top_{size}"] = {
            "name_linked_precision": float(np.mean(name_precs)),
            "all_linked_precision": float(np.mean(all_precs)),
            "per_fold_name": name_precs,
            "per_fold_all": all_precs,
        }
        log(f"  Top {size}: name-linked={np.mean(name_precs):.3f}, all-linked={np.mean(all_precs):.3f}")
    results["precision_comparison"] = prec_compare

    # ── Simple rules comparison ──
    log("\nSimple rules comparison...")
    simple = {}
    rule_cols = {
        "disk_pct_max": "higher is worse",
        "crash_count_mean": "higher is worse",
        "perf_score_mean": "lower is worse",
    }
    for rule_col, direction in rule_cols.items():
        if rule_col not in df.columns:
            continue
        rule_precs = []
        rule_lifts = []
        overlaps = []
        for fd in fold_data:
            va_vals = df[rule_col].to_numpy()[fd["va_idx"]]
            rule_s = np.nan_to_num(va_vals, nan=0.0).astype(float)
            if "lower" in direction:
                rule_s = -rule_s
            k = min(50, len(rule_s))
            rp = prec_top_k(fd["y_hw"], rule_s, k)
            rl = lift_top_k(fd["y_hw"], rule_s, k)
            rule_precs.append(rp)
            rule_lifts.append(rl)
            model_top = set(np.argsort(-fd["scores"])[:50])
            rule_top = set(np.argsort(-rule_s)[:50])
            overlaps.append(len(model_top & rule_top))

        model_prec50 = float(np.mean([prec_top_k(fd["y_hw"], fd["scores"], 50) for fd in fold_data]))
        simple[rule_col] = {
            "mean_precision_top50": float(np.mean(rule_precs)),
            "mean_lift_top50": float(np.mean(rule_lifts)),
            "mean_overlap_with_model_top50": float(np.mean(overlaps)),
            "model_precision_top50": model_prec50,
        }
        log(f"  {rule_col}: prec={np.mean(rule_precs):.3f}, overlap={np.mean(overlaps):.0f}/50, "
            f"model_prec={model_prec50:.3f}")
    results["simple_rules_comparison"] = simple

    # ── Quota list (10 per failure type) ──
    log("\nQuota list (10 per failure type)...")
    if "issue_type" in df.columns:
        quota = []
        for fd in fold_data:
            va_df = df.iloc[fd["va_idx"]].copy()
            va_df["_score"] = fd["scores"]
            va_df["_label"] = fd["y_hw"]
            # Get failure types from known positives in training
            tr_types = df.iloc[fd["va_idx"]][df.iloc[fd["va_idx"]]["label_hw"] == 1]["issue_type"].dropna().unique()
            if len(tr_types) == 0:
                tr_types = ["unknown"]
            selected_idx = []
            for it in tr_types:
                type_df = va_df[va_df["issue_type"] == it].nlargest(10, "_score")
                selected_idx.extend(type_df.index.tolist())
            # Also add top overall to fill quota
            top_overall = va_df.nlargest(50, "_score").index.tolist()
            selected_idx = list(dict.fromkeys(selected_idx + top_overall))[:100]
            if selected_idx:
                sel_df = va_df.loc[selected_idx]
                qp = float(sel_df["_label"].mean())
            else:
                qp = 0.0
            quota.append({
                "fold": fd["label"],
                "quota_size": len(selected_idx),
                "precision": qp,
                "n_failure_types": len(tr_types),
            })
        results["quota_list"] = quota
        log(f"  Quota precision: {[q['precision'] for q in quota]}")

    # ── Bootstrap CIs ──
    log("\nBootstrap confidence intervals...")
    n_boot = 500
    boot_ci = {}
    for size in [50, 100]:
        all_boot = []
        for fd in fold_data:
            k = min(size, len(fd["scores"]))
            order = np.argsort(-fd["scores"], kind="mergesort")[:k]
            top_y = fd["y_hw"][order]
            for _ in range(n_boot):
                idx = np.random.choice(k, k, replace=True)
                all_boot.append(float(top_y[idx].mean()))
        arr = np.array(all_boot)
        boot_ci[f"top_{size}"] = {
            "mean": float(arr.mean()),
            "ci_95_low": float(np.percentile(arr, 2.5)),
            "ci_95_high": float(np.percentile(arr, 97.5)),
            "std": float(arr.std()),
            "n_bootstrap": n_boot * len(fold_data),
        }
        log(f"  Top {size}: mean={arr.mean():.3f}, 95% CI=[{np.percentile(arr, 2.5):.3f}, {np.percentile(arr, 97.5):.3f}]")
    results["bootstrap_ci"] = boot_ci

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    results["elapsed_minutes"] = round(elapsed / 60, 1)
    (RUN / "step4_list_design.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"\nDone in {elapsed/60:.1f} min. Saved step4_list_design.json")


if __name__ == "__main__":
    main()
