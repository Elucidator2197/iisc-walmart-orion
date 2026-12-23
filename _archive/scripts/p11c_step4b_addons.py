#!/usr/bin/env python3
"""Prompt 11c Step 4b: Add-on contests.

Test each add-on group with the best algorithm from step 4a (or v6 RF settings
if step 4a hasn't completed).

Groups tested:
- Each of the 14 fleet extra groups
- Driver/app presence (6a_all_top100)
- Driver/app version changes (6b)
- Driver/app ticket-rate versions (6c)
- Profile
- The 7C pool with top-K selection

Apply the add-on rule: +0.02 mean gain, 3/4 folds better.

Output: runs/2026-10-24_11c/step4_addons.json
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
from orion_ew.selection import splits as SP  # noqa: E402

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
    """Get the best algorithm from step 4a, or fallback to v6 RF."""
    p = RUN / "step4_algorithm_contest.json"
    if p.exists():
        with open(p) as f:
            d = json.load(f)
        if "winner" in d:
            return d["winner"]["algorithm"], d["winner"]["params"]
    # Fallback: v6 RF settings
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


def test_addon(algo_name, algo_params, x_base, extra, y, folds, baseline_aucs):
    """Test an addon group. Returns dict with gains, adoption decision, etc."""
    fold_results = []
    for fi, (lab, tr, va) in enumerate(folds):
        x_tr = np.column_stack([x_base[tr], extra[tr]])
        x_va = np.column_stack([x_base[va], extra[va]])
        pipe = build_pipe(algo_name, algo_params)
        try:
            pipe.fit(x_tr, y[tr])
            if hasattr(pipe, "predict_proba"):
                s = pipe.predict_proba(x_va)[:, 1]
            else:
                s = pipe.decision_function(x_va)
            auc = float(roc_auc_score(y[va], s))
            ap = float(average_precision_score(y[va], s))
        except Exception as e:
            auc, ap = None, None
        fold_results.append({"fold": lab, "auc": auc, "ap": ap})

    gains = []
    for a, b in zip(fold_results, baseline_aucs):
        if a["auc"] is not None and b is not None:
            gains.append(a["auc"] - b)
    adopt, mean_gain, n_better, rule = SP.addon_adopt(gains)
    return {
        "folds": fold_results,
        "gains": gains,
        "mean_gain": float(mean_gain),
        "better_folds": n_better,
        "kept": bool(adopt),
        "rule": rule,
    }


def main():
    t0 = time.time()
    log("=" * 70)
    log("Prompt 11c Step 4b: Add-on Contests")
    log("=" * 70)

    np.random.seed(SEED)
    df = load_examples()
    y = df["label_hw"].to_numpy(int)
    x_base = df[FEATURE_COLS].to_numpy(float)
    folds = get_folds(df)

    algo_name, algo_params = get_best_algo()
    log(f"Using algorithm: {algo_name}")

    results = {
        "prompt": "Prompt 11c",
        "step": "4b: add-on contests",
        "algorithm": algo_name,
        "params": algo_params,
        "addon_rule": "mean >= +0.02, better on >= 3 of 4 folds",
        "groups": {},
    }

    # Baseline with best algo on 135 inputs
    log("\nComputing baseline...")
    baseline_aucs = []
    baseline_folds = []
    for fi, (lab, tr, va) in enumerate(folds):
        pipe = build_pipe(algo_name, algo_params)
        pipe.fit(x_base[tr], y[tr])
        if hasattr(pipe, "predict_proba"):
            s = pipe.predict_proba(x_va := x_base[va])[:, 1]
        else:
            s = pipe.decision_function(x_va := x_base[va])
        auc = float(roc_auc_score(y[va], s))
        ap = float(average_precision_score(y[va], s))
        baseline_aucs.append(auc)
        baseline_folds.append({"fold": lab, "auc": auc, "ap": ap})
        log(f"  Fold {fi+1}: AUC={auc:.4f}")
    results["baseline"] = baseline_folds
    results["baseline_mean_auc"] = float(np.mean(baseline_aucs))

    # ── Test each of the 14 fleet extra groups ──
    feat_dir = DATA / "features_v6"
    key_cols = ["host", "ref_date", "role"]
    groups = sorted(p.name for p in feat_dir.iterdir() if p.is_dir())

    log(f"\nTesting {len(groups)} fleet feature groups...")
    for g_name in groups:
        gt0 = time.time()
        parts = sorted((feat_dir / g_name).glob("*.parquet"))
        if not parts:
            continue
        x = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        x["ref_date"] = pd.to_datetime(x["ref_date"])
        x = x.drop(columns=["week"], errors="ignore").drop_duplicates(key_cols)
        feat_cols = [c for c in x.columns if c not in key_cols]
        merged = df[key_cols].merge(x, on=key_cols, how="left")
        extra = merged[feat_cols].to_numpy(float)
        extra[~np.isfinite(extra)] = np.nan

        res = test_addon(algo_name, algo_params, x_base, extra, y, folds, baseline_aucs)
        res["inputs"] = len(feat_cols)
        res["seconds"] = round(time.time() - gt0, 1)
        results["groups"][f"fleet_{g_name}"] = res
        log(f"  fleet_{g_name}: +{len(feat_cols)} inputs, gain={res['mean_gain']:+.4f}, "
            f"{res['better_folds']}/4 -> {'KEPT' if res['kept'] else 'not kept'} ({res['seconds']:.0f}s)")

    # ── Driver/app results from step 0e ──
    s0e_path = RUN / "step0e_driver_app_features.json"
    if s0e_path.exists():
        with open(s0e_path) as f:
            s0e = json.load(f)
        for sub in ["6a_all_top100", "6b_version_changes", "6c_all"]:
            if sub in s0e.get("summary", {}):
                info = s0e["summary"][sub]
                results["groups"][f"driver_app_{sub}"] = {
                    "from_step0e": True,
                    "mean_gain": info["mean_gain"],
                    "better_folds": info.get("better_folds", 0),
                    "kept": info["kept"],
                    "note": "Results from step 0e (driver/app features), not re-tested here",
                }
                log(f"  driver_app_{sub}: gain={info['mean_gain']:+.4f}, kept={info['kept']} (from step 0e)")
        # 7C pool results
        for topk in ["top25", "top50", "top100", "top200"]:
            if topk in s0e.get("step_7c", {}):
                td = s0e["step_7c"][topk]
                if "baseline" in td and "with" in td:
                    with_aucs = [f["auc"] for f in td["with"]]
                    base_aucs = [f["auc"] for f in td["baseline"]]
                    gains = [w - b for w, b in zip(with_aucs, base_aucs)]
                    adopt, mg, nb, rule = SP.addon_adopt(gains)
                    results["groups"][f"7C_pool_{topk}"] = {
                        "from_step0e": True,
                        "inputs": td.get("inputs_added", 0),
                        "mean_gain": float(mg),
                        "better_folds": nb,
                        "kept": bool(adopt),
                    }
                    log(f"  7C_pool_{topk}: gain={mg:+.4f}, kept={adopt} (from step 0e)")

    # ── Summary ──
    kept = [k for k, v in results["groups"].items() if v.get("kept")]
    results["kept_summary"] = kept
    results["total_groups_tested"] = len(results["groups"])
    results["total_kept"] = len(kept)

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    results["elapsed_minutes"] = round(elapsed / 60, 1)
    (RUN / "step4_addons.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"\nDone in {elapsed/60:.1f} min. Saved step4_addons.json")
    log(f"Groups kept: {kept}")


if __name__ == "__main__":
    main()
