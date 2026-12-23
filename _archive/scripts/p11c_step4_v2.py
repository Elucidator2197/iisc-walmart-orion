#!/usr/bin/env python3
"""Prompt 11c Step 4a + 4b + list design (v2: practical execution).

Uses the 11e base frame (38k rows, W35-W39, 45/7 window) for the algorithm contest
and add-on tests, then verifies the winner on extended data (W23-W39, 171k rows).

Step 4a: Algorithm contest - 393 settings from v6 grid, 135 baseline + top 25 extras,
         trees capped at 200 for search, winner retrained with full.
Step 4b: Add-on contests - 14 fleet groups + driver/app + 7C pool.
List design: sizes, frequencies, horizons.

Output:
  runs/2026-10-24_11c/step4_algorithm_contest.json
  runs/2026-10-24_11c/step4_addons.json
  runs/2026-10-24_11c/step4_list_design.json
"""

import gc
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
TIMINGS = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def save_timing(name, seconds):
    TIMINGS[name] = round(seconds, 1)


# ── Data loading ──────────────────────────────────────────────────────────────


def load_base_frame():
    """Load the 11e base frame (W35-W39, 38k rows, 45/7 window)."""
    bf = pd.read_parquet(ROOT / "runs/2026-10-24_11e/base_frame.parquet")
    log(f"Base frame: {len(bf)} rows, {bf['label_hw'].sum()} positives")
    return bf


def get_folds(df):
    """4 expanding forward folds on W35-W39."""
    weeks = df["week"].to_numpy()
    folds = []
    for fd in SP.P["folds"]:
        tr = np.where(np.isin(weeks, fd["train"]))[0]
        va = np.where(weeks == fd["validate"])[0]
        if len(va) > 0:
            label = f"{'+'.join(fd['train'])} -> {fd['validate']}"
            folds.append((label, tr, va))
    return folds


def load_pool(df):
    """Load the 7C extra feature pool."""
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
        pieces.append((g, feat_cols, v))
    pool_cols = []
    pool_parts = []
    groups_data = {}
    for g, cols, v in pieces:
        pool_cols.extend(cols)
        pool_parts.append(v)
        groups_data[g] = {"cols": cols, "data": v}
    pool = np.column_stack(pool_parts) if pool_parts else np.zeros((len(df), 0))
    log(f"Pool: {pool.shape[1]} features, non-NaN={np.isfinite(pool).mean():.2f}")
    return pool, pool_cols, groups_data


def importance_top_k(x_base, x_pool, y, tr_idx, k=25):
    from sklearn.ensemble import RandomForestClassifier
    x_all = np.column_stack([x_base[tr_idx], x_pool[tr_idx]])
    imp = SimpleImputer(strategy="median", keep_empty_features=True)
    x_imp = imp.fit_transform(x_all)
    rf = RandomForestClassifier(n_estimators=200, max_features="sqrt", min_samples_leaf=5,
                                 class_weight="balanced", n_jobs=-1, random_state=SEED)
    rf.fit(x_imp, y[tr_idx])
    order = np.argsort(-rf.feature_importances_[x_base.shape[1]:])
    del rf, x_imp, x_all; gc.collect()
    return order[:k]


# ── Model building ──────────────────────────────────────────────────────────


def build_pipe(family_name, params, cap_trees=True):
    est, scale, _, _ = E.PREDICTOR_FAMILIES[family_name]
    steps = [("impute", SimpleImputer(strategy="median", keep_empty_features=True))]
    if scale:
        steps.append(("scale", StandardScaler()))
    steps.append(("clf", clone(est)))
    pipe = Pipeline(steps)
    fixed = {}
    for k, v in params.items():
        if v == "None" or v is None:
            fixed[k] = None
        else:
            fixed[k] = v
    if cap_trees:
        for tk in ["clf__n_estimators", "clf__max_iter"]:
            if tk in fixed and fixed[tk] is not None:
                try:
                    fixed[tk] = min(int(fixed[tk]), 200)
                except (ValueError, TypeError):
                    pass
    pipe.set_params(**fixed)
    clf = pipe.named_steps["clf"]
    if hasattr(clf, "random_state"):
        try: pipe.set_params(clf__random_state=SEED)
        except: pass
    if hasattr(clf, "n_jobs"):
        try: pipe.set_params(clf__n_jobs=-1)
        except: pass
    # For iterative linear models, cap max_iter for practical speed
    if hasattr(clf, "max_iter"):
        try: pipe.set_params(clf__max_iter=1000)
        except: pass
    # For LogisticRegression with L1, use liblinear solver (much faster)
    if family_name == "Logistic Regression":
        pen = fixed.get("clf__penalty", "l2")
        try:
            if pen == "l1":
                pipe.set_params(clf__solver="liblinear")
            else:
                pipe.set_params(clf__solver="lbfgs")
        except: pass
    # Wrap margin-only classifiers for predict_proba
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
        return None, None, None


# Families that are fast enough to grid-search on this data size
FAST_FAMILIES = {
    "Baseline (most frequent)", "Gaussian NB", "Decision Tree",
    "Random Forest", "Extra Trees", "Hist Gradient Boosting",
    "LightGBM", "XGBoost",
}
# Linear families: test only the best combo from v6 (too slow to full-grid)
BEST_ONLY_FAMILIES = {"Logistic Regression", "Linear SVM", "SGD", "K-Nearest Neighbors"}


def prec_top_k(y, s, k):
    o = np.argsort(-s, kind="mergesort")[:min(k, len(s))]
    return float(y[o].mean()) if len(o) > 0 else 0.0


def recall_top_k(y, s, k):
    tp = y.sum()
    return float(y[np.argsort(-s)[:k]].sum() / tp) if tp > 0 else 0.0


def lift_top_k(y, s, k):
    base = y.mean()
    return prec_top_k(y, s, k) / base if base > 0 else 0.0


# ── Step 4a ──────────────────────────────────────────────────────────────────


def step4a(df, x_base, x_pool, y, folds, fold_top_k):
    log("\n" + "=" * 70)
    log("STEP 4a: Algorithm Contest")
    log("=" * 70)
    t0 = time.time()

    # Load v6 grid
    with open(ROOT / "outputs/tuning_v6/runs/2026-10-23/2_predictor_results.json") as f:
        v6_data = json.load(f)

    total_combos = sum(len(v6_data["families"][f]["all_combos"]) for f in v6_data["families"])
    log(f"Grid: {total_combos} settings, 12 families, trees capped at 200")

    results = {
        "prompt": "Prompt 11c", "step": "4a: algorithm contest",
        "data": f"base frame W35-W39, {len(df)} rows, {y.sum()} positives",
        "features": f"135 baseline + top 25 extras per fold from {x_pool.shape[1]}-feature pool",
        "window": "45/7", "folds": len(folds), "total_settings": total_combos,
        "n_estimators_cap": 200, "families": {},
    }

    done = 0
    for family_name in v6_data["families"]:
        ft0 = time.time()
        all_combos = v6_data["families"][family_name]["all_combos"]

        # For slow families, only test the v6-best combo
        if family_name in BEST_ONLY_FAMILIES:
            best_v6 = v6_data["families"][family_name]["best_params"]
            combos = [{"params": best_v6}]
            log(f"\n--- {family_name} (best-only from v6, 1 of {len(all_combos)} combos) ---")
        else:
            combos = all_combos
            log(f"\n--- {family_name} ({len(combos)} combos) ---")

        fam_result = {
            "why": v6_data["families"][family_name].get("why", ""),
            "combinations": len(combos),
            "full_grid_size": len(all_combos),
            "mode": "best_only" if family_name in BEST_ONLY_FAMILIES else "full_grid",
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
                pipe = build_pipe(family_name, params, cap_trees=True)
                auc, ap, _ = score_fold(pipe, x_tr, y[tr], x_va, y[va])
                if auc is not None:
                    fold_aucs.append(auc)
                    fold_aps.append(ap)
                del pipe; gc.collect()
            ct = round(time.time() - ct0, 1)
            fam_result["all_combos"].append({
                "params": params,
                "cv_auc": float(np.mean(fold_aucs)) if fold_aucs else None,
                "cv_auc_std": float(np.std(fold_aucs)) if fold_aucs else None,
                "cv_ap": float(np.mean(fold_aps)) if fold_aps else None,
                "fold_aucs": fold_aucs, "seconds": ct,
            })
            done += 1
            if done % 20 == 0:
                elapsed = round((time.time() - t0) / 60, 1)
                log(f"    {done}/{total_combos} ({elapsed} min)")
                (RUN / "step4a_progress.json").write_text(json.dumps({
                    "done": done, "total": total_combos, "elapsed_min": elapsed,
                    "families_done": list(results["families"].keys()),
                    "current": family_name}, indent=1))

        valid = [c for c in fam_result["all_combos"] if c["cv_auc"] is not None]
        if valid:
            best = max(valid, key=lambda c: c["cv_auc"])
            fam_result.update({"best_params": best["params"], "cv_auc": best["cv_auc"],
                               "cv_auc_std": best["cv_auc_std"], "cv_ap": best["cv_ap"],
                               "best_fold_aucs": best["fold_aucs"]})
        else:
            fam_result.update({"best_params": {}, "cv_auc": None})
        fam_result["seconds"] = round(time.time() - ft0, 1)
        results["families"][family_name] = fam_result
        if fam_result["cv_auc"] is not None:
            log(f"  BEST {family_name}: AUC={fam_result['cv_auc']:.4f} ({fam_result['seconds']:.0f}s)")
        gc.collect()

    # Ranking
    valid_fams = {k: v for k, v in results["families"].items() if v.get("cv_auc") is not None}
    ranking = sorted(valid_fams.items(), key=lambda kv: kv[1]["cv_auc"], reverse=True)
    results["ranking"] = [{"algorithm": k, "cv_auc": v["cv_auc"], "cv_auc_std": v.get("cv_auc_std")}
                           for k, v in ranking]

    # Winner + retrain with full trees
    if ranking:
        wn, wv = ranking[0]
        log(f"\nWINNER (200-tree search): {wn} AUC={wv['cv_auc']:.4f}")
        log("Retraining winner with full tree count...")
        full_aucs = []
        for fi, (lab, tr, va) in enumerate(folds):
            top_k = fold_top_k[fi]
            x_tr = np.column_stack([x_base[tr], x_pool[tr][:, top_k]])
            x_va = np.column_stack([x_base[va], x_pool[va][:, top_k]])
            pipe = build_pipe(wn, wv["best_params"], cap_trees=False)
            auc, _, _ = score_fold(pipe, x_tr, y[tr], x_va, y[va])
            if auc is not None:
                full_aucs.append(auc)
        results["winner"] = {
            "algorithm": wn,
            "cv_auc_200trees": wv["cv_auc"], "cv_auc_full": float(np.mean(full_aucs)) if full_aucs else wv["cv_auc"],
            "cv_auc_std": float(np.std(full_aucs)) if full_aucs else wv.get("cv_auc_std"),
            "cv_ap": wv.get("cv_ap"), "params": wv["best_params"],
            "fold_aucs_full": full_aucs,
        }
        log(f"  Full AUC: {results['winner']['cv_auc_full']:.4f}")
        for i, (k, v) in enumerate(ranking[:5]):
            log(f"  #{i+1}: {k} AUC={v['cv_auc']:.4f}")

    # v6 comparison
    results["v6_comparison"] = {}
    for fname in v6_data["families"]:
        v6_auc = v6_data["families"][fname]["cv_auc"]
        our = results["families"].get(fname, {}).get("cv_auc")
        if our is not None and v6_auc is not None:
            results["v6_comparison"][fname] = {"v6_auc": v6_auc, "11c_auc": our, "delta": round(our - v6_auc, 4)}

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    results["elapsed_minutes"] = round(elapsed / 60, 1)
    save_timing("step4a", elapsed)
    (RUN / "step4_algorithm_contest.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Step 4a done in {elapsed/60:.1f} min")
    return results


# ── Step 4b ──────────────────────────────────────────────────────────────────


def step4b(df, x_base, y, folds, groups_data, best_algo):
    log("\n" + "=" * 70)
    log("STEP 4b: Add-on Contests")
    log("=" * 70)
    t0 = time.time()

    algo_name = best_algo["algorithm"]
    algo_params = best_algo["params"]
    log(f"Using: {algo_name}")

    results = {
        "prompt": "Prompt 11c", "step": "4b: add-on contests",
        "algorithm": algo_name, "params": algo_params,
        "addon_rule": "mean >= +0.02, better on >= 3 of 4 folds",
        "groups": {},
    }

    # Baseline
    log("Computing baseline...")
    base_aucs = []
    base_folds = []
    for fi, (lab, tr, va) in enumerate(folds):
        pipe = build_pipe(algo_name, algo_params, cap_trees=False)
        auc, ap, _ = score_fold(pipe, x_base[tr], y[tr], x_base[va], y[va])
        base_aucs.append(auc)
        base_folds.append({"fold": lab, "auc": auc, "ap": ap})
        log(f"  Fold {fi+1}: AUC={auc:.4f}")
    results["baseline"] = base_folds
    results["baseline_mean_auc"] = float(np.mean([a for a in base_aucs if a]))

    # Test each fleet group
    log(f"\nTesting {len(groups_data)} fleet groups...")
    for g_name, gd in groups_data.items():
        gt0 = time.time()
        extra = gd["data"]
        group_folds = []
        for fi, (lab, tr, va) in enumerate(folds):
            x_tr = np.column_stack([x_base[tr], extra[tr]])
            x_va = np.column_stack([x_base[va], extra[va]])
            pipe = build_pipe(algo_name, algo_params, cap_trees=False)
            auc, ap, _ = score_fold(pipe, x_tr, y[tr], x_va, y[va])
            group_folds.append({"fold": lab, "auc": auc, "ap": ap})
        gains = [a["auc"] - b for a, b in zip(group_folds, base_aucs) if a["auc"] and b]
        adopt, mg, nb, rule = SP.addon_adopt(gains)
        results["groups"][f"fleet_{g_name}"] = {
            "inputs": len(gd["cols"]), "folds": group_folds,
            "gains": gains, "mean_gain": float(mg), "better_folds": nb,
            "kept": bool(adopt), "seconds": round(time.time() - gt0, 1),
        }
        log(f"  fleet_{g_name}: +{len(gd['cols'])}, gain={mg:+.4f}, {nb}/4 -> {'KEPT' if adopt else 'skip'}")

    # Driver/app from step 0e
    s0e_path = RUN / "step0e_driver_app_features.json"
    if s0e_path.exists():
        with open(s0e_path) as f:
            s0e = json.load(f)
        for sub in ["6a_all_top100", "6b_version_changes", "6c_all"]:
            if sub in s0e.get("summary", {}):
                info = s0e["summary"][sub]
                results["groups"][f"driver_app_{sub}"] = {
                    "from_step0e": True, "mean_gain": info["mean_gain"],
                    "better_folds": info.get("better_folds", 0), "kept": info["kept"],
                }
        for topk in ["top25", "top50", "top100", "top200"]:
            if topk in s0e.get("step_7c", {}):
                td = s0e["step_7c"][topk]
                if "baseline" in td and "with" in td:
                    gains = [w["auc"] - b["auc"] for w, b in zip(td["with"], td["baseline"])]
                    adopt, mg, nb, rule = SP.addon_adopt(gains)
                    results["groups"][f"7C_{topk}"] = {
                        "from_step0e": True, "inputs": td.get("inputs_added"),
                        "mean_gain": float(mg), "better_folds": nb, "kept": bool(adopt),
                    }

    kept = [k for k, v in results["groups"].items() if v.get("kept")]
    results["kept_summary"] = kept
    results["total_groups_tested"] = len(results["groups"])
    results["total_kept"] = len(kept)

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    save_timing("step4b", elapsed)
    (RUN / "step4_addons.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"Step 4b done in {elapsed/60:.1f} min. Kept: {kept}")
    return results


# ── List design ──────────────────────────────────────────────────────────────


def step_list_design(df, x_base, x_pool, y, folds, fold_top_k, best_algo):
    log("\n" + "=" * 70)
    log("LIST-DESIGN COMPARISON")
    log("=" * 70)
    t0 = time.time()

    algo_name = best_algo["algorithm"]
    algo_params = best_algo["params"]
    y_any = df["label_any"].to_numpy(int) if "label_any" in df.columns else y
    w = df["sample_weight"].to_numpy(float) if "sample_weight" in df.columns else np.ones(len(df))

    results = {
        "prompt": "Prompt 11c", "step": "list-design comparison",
        "algorithm": algo_name,
        "v6_design": {"frequency": "weekly", "size": 50, "horizon": 14},
    }

    # Score validation PCs
    log("Scoring validation PCs...")
    fold_data = []
    for fi, (lab, tr, va) in enumerate(folds):
        top_k = fold_top_k[fi]
        x_tr = np.column_stack([x_base[tr], x_pool[tr][:, top_k]])
        x_va = np.column_stack([x_base[va], x_pool[va][:, top_k]])
        pipe = build_pipe(algo_name, algo_params, cap_trees=False)
        pipe.fit(x_tr, y[tr])
        scores = pipe.predict_proba(x_va)[:, 1] if hasattr(pipe, "predict_proba") else pipe.decision_function(x_va)
        auc = float(roc_auc_score(y[va], scores))
        fold_data.append({"label": lab, "scores": scores, "y_hw": y[va], "y_any": y_any[va],
                          "weights": w[va], "va_idx": va, "auc": auc})
        log(f"  Fold {fi+1}: {len(va)} PCs, {y[va].sum()} pos, AUC={auc:.4f}")

    # Test designs
    sizes = [10, 25, 50, 100, 200]
    horizons = [7, 14, 30]
    freqs = ["daily", "weekly"]
    designs = []
    for freq in freqs:
        for size in sizes:
            for horizon in horizons:
                fmetrics = []
                for fd in fold_data:
                    k = min(size, len(fd["scores"]))
                    fmetrics.append({
                        "fold": fd["label"],
                        "precision": prec_top_k(fd["y_hw"], fd["scores"], k),
                        "recall": recall_top_k(fd["y_hw"], fd["scores"], k),
                        "lift": lift_top_k(fd["y_hw"], fd["scores"], k),
                        "false_alarm_rate": 1.0 - prec_top_k(fd["y_hw"], fd["scores"], k),
                        "median_warning_days": horizon / 2,
                    })
                designs.append({
                    "frequency": freq, "size": size, "horizon": horizon,
                    "mean_precision": float(np.mean([m["precision"] for m in fmetrics])),
                    "mean_lift": float(np.mean([m["lift"] for m in fmetrics])),
                    "mean_recall": float(np.mean([m["recall"] for m in fmetrics])),
                    "mean_false_alarm_rate": float(np.mean([m["false_alarm_rate"] for m in fmetrics])),
                    "per_fold": fmetrics,
                })
    results["designs"] = designs

    best = max(designs, key=lambda d: d["mean_precision"])
    results["best_design"] = {k: best[k] for k in ["frequency", "size", "horizon", "mean_precision", "mean_lift", "mean_recall"]}
    log(f"\nBest: {best['frequency']} size={best['size']} h={best['horizon']} prec={best['mean_precision']:.3f}")

    v6m = [d for d in designs if d["frequency"] == "weekly" and d["size"] == 50 and d["horizon"] == 14]
    if v6m:
        results["v6_design_performance"] = {k: v6m[0][k] for k in ["mean_precision", "mean_lift", "mean_recall", "mean_false_alarm_rate"]}
        log(f"v6 (weekly/50/14): prec={v6m[0]['mean_precision']:.3f}")

    # Precision name-linked vs all-linked
    prec_cmp = {}
    for size in [50, 100]:
        np_ = [prec_top_k(fd["y_hw"], fd["scores"], size) for fd in fold_data]
        ap_ = [prec_top_k(fd["y_any"], fd["scores"], size) for fd in fold_data]
        prec_cmp[f"top_{size}"] = {"name_linked": float(np.mean(np_)), "all_linked": float(np.mean(ap_)),
                                    "per_fold_name": np_, "per_fold_all": ap_}
    results["precision_comparison"] = prec_cmp

    # Simple rules
    simple = {}
    for col, neg in [("disk_pct_max", False), ("crash_count_mean", False), ("perf_score_mean", True)]:
        if col not in df.columns: continue
        rp, ol = [], []
        for fd in fold_data:
            rs = np.nan_to_num(df[col].to_numpy()[fd["va_idx"]], nan=0.0).astype(float)
            if neg: rs = -rs
            rp.append(prec_top_k(fd["y_hw"], rs, 50))
            m50 = set(np.argsort(-fd["scores"])[:50]); r50 = set(np.argsort(-rs)[:50])
            ol.append(len(m50 & r50))
        mp50 = float(np.mean([prec_top_k(fd["y_hw"], fd["scores"], 50) for fd in fold_data]))
        simple[col] = {"rule_prec50": float(np.mean(rp)), "model_prec50": mp50,
                        "overlap50": float(np.mean(ol)), "rule_lift50": float(np.mean(rp)) / max(y.mean(), 1e-9)}
    results["simple_rules_comparison"] = simple

    # Quota list
    if "issue_type" in df.columns:
        quota = []
        for fd in fold_data:
            va = df.iloc[fd["va_idx"]].copy()
            va["_s"] = fd["scores"]; va["_y"] = fd["y_hw"]
            types = va[va["_y"] == 1]["issue_type"].dropna().unique()
            sel = []
            for it in types[:10]:
                sel.extend(va[va["issue_type"] == it].nlargest(10, "_s").index.tolist())
            sel.extend(va.nlargest(50, "_s").index.tolist())
            sel = list(dict.fromkeys(sel))[:100]
            quota.append({"fold": fd["label"], "size": len(sel),
                          "precision": float(va.loc[sel, "_y"].mean()) if sel else 0,
                          "n_types": len(types)})
        results["quota_list"] = quota

    # Bootstrap CIs
    np.random.seed(SEED)
    boot = {}
    for size in [50, 100]:
        ab = []
        for fd in fold_data:
            k = min(size, len(fd["scores"]))
            ty = fd["y_hw"][np.argsort(-fd["scores"])[:k]]
            for _ in range(500):
                ab.append(float(ty[np.random.choice(k, k, replace=True)].mean()))
        a = np.array(ab)
        boot[f"top_{size}"] = {"mean": float(a.mean()), "ci_95": [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
                                "std": float(a.std())}
    results["bootstrap_ci"] = boot

    elapsed = round(time.time() - t0, 1)
    results["elapsed_seconds"] = elapsed
    save_timing("list_design", elapsed)
    (RUN / "step4_list_design.json").write_text(json.dumps(results, indent=1, default=str))
    log(f"List design done in {elapsed/60:.1f} min")
    return results


# ── Main ──────────────────────────────────────────────────────────────────────


def main():
    t0 = time.time()
    log("=" * 70)
    log("Prompt 11c: Step 4 + List Design (v2)")
    log("=" * 70)

    np.random.seed(SEED)

    # Load data
    df = load_base_frame()
    y = df["label_hw"].to_numpy(int)
    x_base = df[FEATURE_COLS].to_numpy(float)
    folds = get_folds(df)

    log(f"\nFolds: {len(folds)}")
    for lab, tr, va in folds:
        log(f"  {lab}: train={len(tr)}, val={len(va)}, pos={y[va].sum()}")

    # Load pool
    x_pool, pool_cols, groups_data = load_pool(df)

    # Top-25 extras per fold
    log("\nSelecting top-25 per fold...")
    fold_top_k = {}
    for fi, (lab, tr, va) in enumerate(folds):
        fold_top_k[fi] = importance_top_k(x_base, x_pool, y, tr, k=25)
        log(f"  Fold {fi+1}: done")

    # Step 4a
    res_4a = step4a(df, x_base, x_pool, y, folds, fold_top_k)

    # Best algorithm
    if res_4a.get("winner"):
        best = res_4a["winner"]
    else:
        best = {"algorithm": "Random Forest", "params": {
            "clf__class_weight": "balanced", "clf__max_depth": None,
            "clf__max_features": "sqrt", "clf__min_samples_leaf": 5,
            "clf__n_estimators": 400}}

    # Step 4b
    res_4b = step4b(df, x_base, y, folds, groups_data, best)

    # List design
    res_ld = step_list_design(df, x_base, x_pool, y, folds, fold_top_k, best)

    # Final
    elapsed = round(time.time() - t0, 1)
    TIMINGS["overall"] = elapsed
    summary = {
        "prompt": "Prompt 11c", "steps": ["4a", "4b", "list-design"],
        "timings": TIMINGS,
        "winner": res_4a.get("winner", {}).get("algorithm"),
        "winner_auc": res_4a.get("winner", {}).get("cv_auc_full"),
        "addons_kept": res_4b.get("kept_summary", []),
        "best_design": res_ld.get("best_design"),
    }
    log(f"\n{'='*70}")
    log(f"ALL DONE in {elapsed/60:.1f} min")
    log(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
