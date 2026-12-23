#!/usr/bin/env python3
"""Prompt 11e: checks of the inputs that passed the add-on rule in step 7 (fleet folds only).

1. Which untested device_daily_detail column carries step 7D's gain: each column's inputs alone (add-on contest).
2. Seeds: the passing candidates (7A, 7D, 7D device_daily_detail, 7C top 25 / top 200) and the baseline, rerun with
   Random Forest seeds 1 and 2 (seed 42 in the main runs): is the gain stable?
3. Which inputs step 7C's training-week selection picks: the top 200 per fold, with names, grouped by source.
Writes runs/2026-10-24_11e/11e_kept_checks.json.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import p11e_common as P  # noqa: E402
import p11e_step6_names as S6  # noqa: E402
import p11e_step7_near_misses as S7  # noqa: E402
import p11e_steps234 as S234  # noqa: E402
from orion_ew.common import config as C  # noqa: E402
from orion_ew.features import features as F  # noqa: E402


def pool(f):
    """Step 7C's candidate pool with names: static extras + the per-fold function (its names come from it)."""
    groups = sorted(p.name for p in S7.FEAT.iterdir() if p.is_dir())
    G = {g: S7.group(f, g) for g in groups}
    U = pd.read_parquet(P.RUN / "step7_untested_features.parquet")
    x2 = [F.feature_matrix(P.store(), f["host"].tolist(), f["end_day"].tolist(), k)[0] for k in (3, 7, 14)]
    rec = pd.DataFrame(np.column_stack(x2), columns=[f"recent{k}d__{c}" for k in (3, 7, 14) for c in C.FEATURE_COLS])
    rat = np.load(P.RUN / "step7_ratio_inputs.npy")
    rn = [f"ratio__{m}__{s}" for m in ("crash_per_uptime_day", "events_per_uptime_day", "sys_errors_per_uptime_day",
                                       "disk_free_share", "mem_pressure_per_use") for s in C.STATS]
    static = pd.concat([G[g] for g in groups] + [rec, U, pd.DataFrame(rat, columns=rn)], axis=1)
    X = static.to_numpy(float)
    X[~np.isfinite(X)] = np.nan
    names = list(static.columns)
    s6 = json.loads((P.RUN / "11e_step6_names.json").read_text())
    s6r = json.loads((P.RUN / "11e_step6_names_rates_crossfit.json").read_text())
    best_os = max((k for k in s6 if k.startswith("os builds")), key=lambda k: s6[k]["mean_gain"])
    best_rate = max((k for k in s6r if k.startswith("rates")), key=lambda k: s6r[k]["mean_gain"])
    n_os, cut, m_ = int(best_os.split()[-1]), int(best_rate.split()[2]), int(best_rate.split()[4])
    b = S6.os_builds(f)
    zfn = S234.z_extra(f, 20)
    zn = [f"modelz__{m}_{s}" for m in C.METRICS for s in ("last", "slope")]

    def per_fold(tr):
        top = list(pd.Series(b[tr]).dropna().value_counts().head(n_os).index)
        osf = np.column_stack([(b == v).astype(float) for v in top])
        return np.column_stack([zfn(tr), S6.rates(f, tr, cut, m_), osf]), zn + [f"rate__{a}" for a in S6.ATTR] + \
            [f"osbuild__{v}" for v in top]
    return X, names, per_fold, G, U


def source(n):
    for p in ("recent3d", "recent7d", "recent14d", "ratio", "modelz", "rate", "osbuild", "untested"):
        if n.startswith(p + "__"):
            return p if p != "untested" else "untested__" + n.split("__")[1]
    return n.split("__")[0]


def main():
    t = P.Timer("11e kept checks")
    f = P.base_frame()
    P.baseline(f)
    res = {}
    X, names, per_fold, G, U = pool(f)
    # 1. device_daily_detail untested columns one by one
    t1 = P.Timer("11e kept checks 1 untested device_daily_detail columns")
    dd = [c for c in U.columns if c.split("__")[1] == "device_daily_detail"]
    for col in sorted({c.split("__")[2] for c in dd}):
        cs = [c for c in dd if c.split("__")[2] == col]
        res[f"device_daily_detail {col}"] = P.contest(f, U[cs].to_numpy(float), f"untested_dd_{col}", "11e kept checks",
                                                      f"untested device_daily_detail column {col} alone ({len(cs)} inputs)")
    t1.done()
    # 3. what 7C's selection picks (top 200 per fold), with names
    t3 = P.Timer("11e kept checks 3 selected inputs")
    x0 = f[C.FEATURE_COLS].to_numpy(float)
    y = f["label_hw"].to_numpy(int)
    sel = {}
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.impute import SimpleImputer
    for lab, tr, va in P.folds(f):
        pf, pn = per_fold(tr)
        Xf, nf = np.column_stack([X, pf]), names + pn
        xx = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x0, Xf])[tr])
        rf = RandomForestClassifier(n_estimators=400, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                    n_jobs=-1, random_state=P.SEED).fit(xx, y[tr])
        imp = rf.feature_importances_[x0.shape[1]:]
        o = np.argsort(-imp)[:200]
        sel[lab] = [{"input": nf[i], "importance": float(imp[i]), "source": source(nf[i])} for i in o]
    res["selected_top200"] = sel
    by_src = {lab: pd.Series([x["source"] for x in v]).value_counts().to_dict() for lab, v in sel.items()}
    res["selected_top200_by_source"] = by_src
    common = set.intersection(*[{x["input"] for x in v} for v in sel.values()])
    res["selected_in_all_4_folds"] = sorted(common)
    P.add_rows([P.row("11e kept checks", "7C top-200 selection: inputs per source", f"source {s}", lab, "count", n, "",
                      "runs/2026-10-24_11e/11e_kept_checks.json") for lab, d in by_src.items() for s, n in d.items()])
    t3.done()
    # 2. seeds 1 and 2
    t2 = P.Timer("11e kept checks 2 seeds")
    s6 = json.loads((P.RUN / "11e_step6_names.json").read_text())
    s6r = json.loads((P.RUN / "11e_step6_names_rates_crossfit.json").read_text())
    best_os = max((k for k in s6 if k.startswith("os builds")), key=lambda k: s6[k]["mean_gain"])
    best_rate = max((k for k in s6r if k.startswith("rates")), key=lambda k: s6r[k]["mean_gain"])
    n_os, cut, m_ = int(best_os.split()[-1]), int(best_rate.split()[2]), int(best_rate.split()[4])
    b = S6.os_builds(f)
    stat_a = np.column_stack([G["profile"].to_numpy(float), G["versions"].to_numpy(float)])

    def extra_a(tr):
        top = pd.Series(b[tr]).dropna().value_counts().head(n_os).index
        return np.column_stack([stat_a, np.column_stack([(b == v).astype(float) for v in top]), S6.rates(f, tr, cut, m_)])

    def topk(k):
        cache = {}

        def fn(tr):
            pf, _ = per_fold(tr)
            Xf = np.column_stack([X, pf])
            key = int(tr.sum())
            if key not in cache:
                xx = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(np.column_stack([x0, Xf])[tr])
                rf = RandomForestClassifier(n_estimators=400, max_features="sqrt", min_samples_leaf=5, class_weight="balanced",
                                            n_jobs=-1, random_state=42).fit(xx, y[tr])     # selection as in step 7 (seed 42)
                cache[key] = np.argsort(-rf.feature_importances_[x0.shape[1]:])
            return Xf[:, cache[key][:k]]
        return fn
    cands = {"7A profile+versions+names": extra_a, "7D untested columns": lambda tr: U.to_numpy(float),
             "7D device_daily_detail only": lambda tr: U[dd].to_numpy(float), "7C top 25": topk(25), "7C top 200": topk(200)}
    seeds = {}
    for sd in (1, 2):
        P.SEED = sd
        bl = []
        for lab, tr, va in P.folds(f):
            s = P.fit_predict(x0[tr], y[tr], x0[va])
            bl.append(float(roc_auc_score(y[va], s)))
        seeds[f"seed {sd}"] = {"baseline": bl}
        for name, fn in cands.items():
            w = []
            for lab, tr, va in P.folds(f):
                ex = fn(tr)
                s = P.fit_predict(np.column_stack([x0, ex])[tr], y[tr], np.column_stack([x0, ex])[va])
                w.append(float(roc_auc_score(y[va], s)))
            g = [a - c for a, c in zip(w, bl)]
            adopt, mean, nb, rule = P.SP.addon_adopt(g)
            seeds[f"seed {sd}"][name] = {"with": w, "gains": g, "mean_gain": mean, "better": nb, "passes": bool(adopt)}
            P.add_rows([P.row("11e kept checks", f"seed check: {name}", f"Random Forest seed {sd}", f"fold {i + 1}", "auc_gain", gg,
                              "passes" if adopt else "fails", "runs/2026-10-24_11e/11e_kept_checks.json", seed=sd)
                        for i, gg in enumerate(g)]
                       + [P.row("11e kept checks", f"seed check: {name}", f"Random Forest seed {sd}", "mean of 4 folds", "auc_gain",
                                mean, "passes" if adopt else "fails", "runs/2026-10-24_11e/11e_kept_checks.json", seed=sd)])
            P.log(f"seed {sd} {name}: gains {[round(x, 4) for x in g]} mean {mean:+.4f} better {nb}/4")
    P.SEED = 42
    res["seeds"] = seeds
    t2.done()
    P.save("11e_kept_checks", res)
    t.done()


if __name__ == "__main__":
    main()
