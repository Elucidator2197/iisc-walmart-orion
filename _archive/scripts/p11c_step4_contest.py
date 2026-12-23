#!/usr/bin/env python3
"""Prompt 11c Step 4a: Algorithm contest on extended data (W23-W39).

Uses the v6 grid (393 settings across 12 families) on the 4 expanding folds,
with 135 baseline features. The pool extras (top 25 per fold) are added where
available (W35-W39 rows have them, W23-W34 rows get NaN -> median imputed).

For efficiency: we use build_predictor() from the codebase where possible and
batch the grid evaluation.

Output: runs/2026-10-24_11c/step4_algorithm_contest.json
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
RUN.mkdir(parents=True, exist_ok=True)

SEED = C.RANDOM_STATE
FEATURE_COLS = C.FEATURE_COLS

# All weeks
ALL_WEEKS = [f"2026-W{w:02d}" for w in range(23, 40)]

# Expanding folds: train on everything up to validation week
FOLDS_DEF = [
    {"train": [f"2026-W{w:02d}" for w in range(23, 36)], "validate": "2026-W36"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 37)], "validate": "2026-W37"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 38)], "validate": "2026-W38"},
    {"train": [f"2026-W{w:02d}" for w in range(23, 39)], "validate": "2026-W39"},
]


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def load_examples():
    """Load examples from W23-W39."""
    frames = []
    for week in ALL_WEEKS:
        for d in [DATA / "examples_11c", DATA / "examples_v6"]:
            p = d / f"{week}.parquet"
            if p.exists():
                frames.append(pd.read_parquet(p))
                break
    df = pd.concat(frames, ignore_index=True)
    log(f"Loaded {len(df)} rows, {df['label_hw'].sum()} positives across {len(frames)} weeks")
    return df


def get_folds(df):
    weeks = df["week"].to_numpy()
    folds = []
    for fd in FOLDS_DEF:
        tr = np.where(np.isin(weeks, fd["train"]))[0]
        va = np.where(weeks == fd["validate"])[0]
        if va.sum() > 0:
            label = f"{fd['train'][-1]} -> {fd['validate']}"
            folds.append((label, tr, va))
    return folds


def load_pool_for_v6_rows(df):
    """Load the 7C pool extras. Only W35-W39 rows have data; others are NaN."""
    feat_dir = DATA / "features_v6"
    key_cols = ["host", "ref_date", "role"]
    pieces = []
    for g in sorted(p.name for p in feat_dir.iterdir() if p.is_dir()):
        parts = sorted((feat_dir / g).glob("*.parquet"))
        if not parts:
            continue
        x = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        x["ref_date"] = pd.to_datetime(x["ref_date"])
        x = x.drop(columns=["week"], errors="ignore").drop_duplicates(key_cols)
        feat_cols = [c for c in x.columns if c not in key_cols]
        merged = df[key_cols].merge(x, on=key_cols, how="left")
        v = merged[feat_cols].to_numpy(float)
        v[~np.isfinite(v)] = np.nan
        pieces.append(v)
    if not pieces:
        return np.zeros((len(df), 0))
    pool = np.column_stack(pieces)
    log(f"Pool: {pool.shape[1]} extras, non-NaN fraction={np.isfinite(pool).mean():.2f}")
    return pool


def importance_top_k(x_base, x_pool, y, tr_idx, k=25):
    """Select top k pool features by impurity importance on training data."""
    from sklearn.ensemble import RandomForestClassifier
    x_all = np.column_stack([x_base[tr_idx], x_pool[tr_idx]])
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    x_imp = imp.fit_transform(x_all)
    rf = RandomForestClassifier(
        n_estimators=200, max_features="sqrt", min_samples_leaf=5,
        class_weight="balanced", n_jobs=-1, random_state=SEED
    )
    rf.fit(x_imp, y[tr_idx])
    order = np.argsort(-rf.feature_importances_[x_base.shape[1]:])
    return order[:k]


def build_pipe(family_name, params):
    """Build a pipeline for the given algorithm and params."""
    est, scale, _, _ = E.PREDICTOR_FAMILIES[family_name]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    pipe = Pipeline(steps)
    fixed = {}
    for k, v in params.items():
        if v == "None":
            fixed[k] = None
        else:
            fixed[k] = v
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


def score_fold(pipe, x_tr, y_tr, x_va, y_va):
    try:
        pipe.fit(x_tr, y_tr)
        if hasattr(pipe, "predict_proba"):
            s = pipe.predict_proba(x_va)[:, 1]
        else:
            s = pipe.decision_function(x_va)
        return float(roc_auc_score(y_va, s)), float(average_precision_score(y_va, s)), s
    except Exception as e:
        log(f"    ERROR: {e}")
        return None, None, None


def prec_top(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:k]
    return float(y[o].mean())


def main():
    t0_all = time.time()
    log("=" * 70)
    log("Prompt 11c Step 4a: Algorithm Contest")
    log("=" * 70)

    np.random.seed(SEED)
    df = load_examples()
    y = df["label_hw"].to_numpy(int)
    x_base = df[FEATURE_COLS].to_numpy(float)
    folds = get_folds(df)
    log(f"Folds: {len(folds)}")
    for lab, tr, va in folds:
        log(f"  {lab}: train={len(tr)}, val={len(va)}, pos_tr={y[tr].sum()}, pos_va={y[va].sum()}")

    # Load pool and select top 25 per fold
    log("\nLoading extra feature pool...")
    x_pool = load_pool_for_v6_rows(df)

    log("Selecting top-25 extras per fold...")
    fold_top_k = {}
    for fi, (lab, tr, va) in enumerate(folds):
        top_k = importance_top_k(x_base, x_pool, y, tr, k=25)
        fold_top_k[fi] = top_k
        log(f"  Fold {fi+1}: selected {len(top_k)} extras")

    # Load v6 grid
    with open(ROOT / "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json") as f:
        v6_data = json.load(f)

    total_combos = sum(len(v6_data["families"][f]["all_combos"]) for f in v6_data["families"])
    log(f"\nAlgorithm grid: {total_combos} settings across {len(v6_data['families'])} families")

    results = {
        "prompt": "Prompt 11c",
        "step": "4a: algorithm contest",
        "data": f"extended W23-W39, {len(df)} rows, {y.sum()} positives",
        "features": f"135 baseline + top 25 extras per fold from {x_pool.shape[1]}-feature pool",
        "window": "45/7",
        "folds": len(folds),
        "total_settings": total_combos,
        "families": {},
    }

    done = 0
    progress_path = RUN / "step4a_progress.json"

    for family_name in v6_data["families"]:
        ft0 = time.time()
        fam_data = v6_data["families"][family_name]
        combos = fam_data["all_combos"]
        log(f"\n--- {family_name} ({len(combos)} combos) ---")

        fam_result = {
            "why": fam_data.get("why", ""),
            "combinations": len(combos),
            "all_combos": [],
        }

        for ci, combo in enumerate(combos):
            params = combo["params"]
            fold_aucs, fold_aps = [], []
            ct0 = time.time()

            for fi, (lab, tr, va) in enumerate(folds):
                top_k = fold_top_k[fi]
                x_tr = np.column_stack([x_base[tr], x_pool[tr][:, top_k]])
                x_va = np.column_stack([x_base[va], x_pool[va][:, top_k]])
                pipe = build_pipe(family_name, params)
                auc, ap, _ = score_fold(pipe, x_tr, y[tr], x_va, y[va])
                if auc is not None:
                    fold_aucs.append(auc)
                    fold_aps.append(ap)

            ct = round(time.time() - ct0, 1)
            if fold_aucs:
                combo_res = {
                    "params": params,
                    "cv_auc": float(np.mean(fold_aucs)),
                    "cv_auc_std": float(np.std(fold_aucs)),
                    "cv_ap": float(np.mean(fold_aps)),
                    "fold_aucs": fold_aucs,
                    "seconds": ct,
                }
            else:
                combo_res = {"params": params, "cv_auc": None, "cv_auc_std": None,
                             "cv_ap": None, "fold_aucs": [], "seconds": ct}
            fam_result["all_combos"].append(combo_res)
            done += 1
            if done % 10 == 0:
                log(f"    {done}/{total_combos} done")

        # Family best
        valid = [c for c in fam_result["all_combos"] if c["cv_auc"] is not None]
        if valid:
            best = max(valid, key=lambda c: c["cv_auc"])
            fam_result["best_params"] = best["params"]
            fam_result["cv_auc"] = best["cv_auc"]
            fam_result["cv_auc_std"] = best["cv_auc_std"]
            fam_result["cv_ap"] = best["cv_ap"]
            fam_result["best_fold_aucs"] = best["fold_aucs"]
        else:
            fam_result["best_params"] = {}
            fam_result["cv_auc"] = None
        fam_result["seconds"] = round(time.time() - ft0, 1)
        results["families"][family_name] = fam_result
        if fam_result["cv_auc"] is not None:
            log(f"  BEST {family_name}: AUC={fam_result['cv_auc']:.4f} in {fam_result['seconds']:.0f}s")

        # Save progress
        progress_path.write_text(json.dumps(
            {"done": done, "total": total_combos, "elapsed_min": round((time.time()-t0_all)/60, 1),
             "families_done": list(results["families"].keys())}, indent=1))

    # Overall ranking
    valid_fams = {k: v for k, v in results["families"].items() if v.get("cv_auc") is not None}
    ranking = sorted(valid_fams.items(), key=lambda kv: kv[1]["cv_auc"], reverse=True)
    results["ranking"] = [{"algorithm": k, "cv_auc": v["cv_auc"], "cv_auc_std": v.get("cv_auc_std")}
                           for k, v in ranking]
    if ranking:
        wn, wv = ranking[0]
        results["winner"] = {"algorithm": wn, "cv_auc": wv["cv_auc"], "cv_auc_std": wv.get("cv_auc_std"),
                              "cv_ap": wv.get("cv_ap"), "params": wv["best_params"],
                              "fold_aucs": wv.get("best_fold_aucs", [])}
        log(f"\nWINNER: {wn} AUC={wv['cv_auc']:.4f}")
        for i, (k, v) in enumerate(ranking[:5]):
            log(f"  #{i+1}: {k} AUC={v['cv_auc']:.4f}")

    # v6 comparison
    results["v6_comparison"] = {}
    for fname in v6_data["families"]:
        v6_auc = v6_data["families"][fname]["cv_auc"]
        our = results["families"].get(fname, {}).get("cv_auc")
        if our is not None and v6_auc is not None:
            results["v6_comparison"][fname] = {"v6_auc": v6_auc, "11c_auc": our, "delta": round(our - v6_auc, 4)}

    elapsed = round(time.time() - t0_all, 1)
    results["elapsed_seconds"] = elapsed
    results["elapsed_minutes"] = round(elapsed / 60, 1)
    results["total_fits"] = done * len(folds)
    (RUN / "step4_algorithm_contest.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"\nDone in {elapsed/60:.1f} min. Saved step4_algorithm_contest.json")


if __name__ == "__main__":
    main()
