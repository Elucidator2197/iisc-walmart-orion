"""Study 2 - Predictor: 10 algorithm families, every hyperparameter combination, week-blocked CV."""

import time

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GridSearchCV

from .. import config as C
from .. import estimators as E
from .common import Report, blocked_folds, hw_frame, p_at, params_str, save_json, week_split


def run(ctx):
    ctx.log("[tune 2/6] predictor: 10 algorithm families, exhaustive grids")
    lb, mc = ctx.window()
    df = hw_frame(ctx.training_set(lb, mc))
    dev, test, dev_weeks, test_week = week_split(df)
    d, t = df[dev].reset_index(drop=True), df[test].reset_index(drop=True)
    x, y = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy()
    xt, yt = t[C.FEATURE_COLS].to_numpy(), t["label_hw"].to_numpy()
    folds = blocked_folds(d["week"].to_numpy(), dev_weeks)

    families = {}
    for name, (_, _, grid, why) in E.PREDICTOR_FAMILIES.items():
        t0 = time.time()
        gs = GridSearchCV(E.predictor_pipeline(name), grid or {}, cv=folds, n_jobs=-1, refit=False,
                          scoring={"auc": "roc_auc", "ap": "average_precision"}, error_score=np.nan)
        gs.fit(x, y)
        cv = gs.cv_results_
        combos = []
        for i, p in enumerate(cv["params"]):
            combos.append({"params": E.clean(p), "cv_auc": float(cv["mean_test_auc"][i]),
                           "cv_auc_std": float(cv["std_test_auc"][i]), "cv_ap": float(cv["mean_test_ap"][i]),
                           "fold_aucs": [float(cv[f"split{k}_test_auc"][i]) for k in range(len(folds))]})
        combos.sort(key=lambda c: -np.nan_to_num(c["cv_auc"], nan=-1))
        best = combos[0]
        # Untouched-week score of each family's CV winner - reported, never used for selection.
        model = E.build_predictor({"algorithm": name, "params": best["params"]}).fit(x, y)
        s = model.predict_proba(xt)[:, 1]
        families[name] = {"why": why, "combinations": len(combos), "best_params": best["params"],
                          "cv_auc": best["cv_auc"], "cv_auc_std": best["cv_auc_std"], "cv_ap": best["cv_ap"],
                          "test_auc": float(roc_auc_score(yt, s)), "test_ap": float(average_precision_score(yt, s)),
                          "test_p25": p_at(yt, s, 25), "seconds": round(time.time() - t0, 1), "all_combos": combos}
        ctx.log(f"    {name:<26} {len(combos):>3} combos | CV AUC {best['cv_auc']:.4f} | "
                f"untouched-week AUC {families[name]['test_auc']:.4f}")

    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = ranked[0]
    ctx.decisions["predictor"] = {"algorithm": champ_name, "params": champ["best_params"]}
    prev = families["Random Forest"]["all_combos"]
    prev_cfg = {k: v for k, v in C.PREDICTOR["params"].items()}
    prev_row = next((c for c in prev if c["params"] == prev_cfg), None)
    total = sum(f["combinations"] for f in families.values())

    rep = Report("STUDY 2 - PREDICTOR ALGORITHM + HYPERPARAMETERS",
                 "Which algorithm and settings best rank devices that will file a device-health ticket?",
                 f"Window {lb}d / min coverage {mc}d. Blocked-by-week CV over {', '.join(dev_weeks)} "
                 f"({len(d):,} devices, {int(y.sum())} positives). Selection by mean CV ROC-AUC. Week "
                 f"{test_week} ({len(t):,} devices, {int(yt.sum())} positives) is reported but never used to choose.")
    rep.h("WHAT WAS COMPARED")
    rep.para(f"{len(families)} algorithm families, {total} hyperparameter combinations in total. Every "
             "combination's CV score is listed in 2_predictor_detailed.txt.")
    rep.h("LEADERBOARD (best combination per family, ranked by CV AUC)")
    rep.table([{"name": n, **{k: v for k, v in f.items() if k != "all_combos"}} for n, f in ranked],
              [("Algorithm", "name", 27, None), ("combos", "combinations", 8, "{}"), ("CV AUC", "cv_auc", 9, "{:.4f}"),
               ("± std", "cv_auc_std", 8, "{:.4f}"), ("CV AP", "cv_ap", 8, "{:.4f}"),
               ("Test AUC", "test_auc", 10, "{:.4f}"), ("Test AP", "test_ap", 9, "{:.4f}"),
               ("Test P@25", "test_p25", 11, "{:.0%}"), ("sec", "seconds", 7, "{:.0f}")])
    rep.h("WHY EACH FAMILY WAS A CANDIDATE")
    for n, f in ranked:
        rep.add(f"  {n:<27} {f['why']}")
    rep.h("CHOSEN SETTINGS PER FAMILY")
    for n, f in ranked:
        rep.add(f"  {n:<27} {params_str(f['best_params'])}")
    rep.h("DECISION")
    rep.para(f"Chosen: {champ_name} ({params_str(champ['best_params'])}) - highest mean CV AUC "
             f"{champ['cv_auc']:.4f}. Its untouched-week AUC is {champ['test_auc']:.4f}.")
    if prev_row:
        rep.para(f"Previous product setting (Random Forest, {params_str(prev_cfg)}) scored CV AUC "
                 f"{prev_row['cv_auc']:.4f} in the same grid ({champ['cv_auc'] - prev_row['cv_auc']:+.4f}).")
    rep.para("Caveat: only two development weeks, so each CV estimate rests on two folds; differences under "
             "~0.01 AUC between the top families are within noise.")
    rep.write("2_predictor")

    det = Report("STUDY 2 - PREDICTOR - EVERY COMBINATION", "Full record of all hyperparameter combinations.",
                 "Mean CV ROC-AUC over week-blocked folds; per-fold AUCs shown.")
    det.h("WHAT EACH HYPERPARAMETER MEANS")
    for k, v in E.HYPERPARAM_DOCS.items():
        if k.startswith("clf__"):
            det.add(f"  {k.split('__')[1]:<20} {v}")
    for n, f in ranked:
        det.h(f"{n}  ({f['combinations']} combinations)")
        for i, c in enumerate(f["all_combos"], 1):
            folds_s = " / ".join(f"{a:.3f}" for a in c["fold_aucs"])
            det.add(f"  #{i:<4} AUC {c['cv_auc']:.4f} ± {c['cv_auc_std']:.4f}  AP {c['cv_ap']:.4f}  "
                    f"[folds {folds_s}]  {params_str(c['params'])}")
    det.write("2_predictor", "detailed")
    save_json("2_predictor", {"families": families, "decision": ctx.decisions["predictor"],
                              "dev_weeks": dev_weeks, "test_week": test_week})
    return ctx.decisions["predictor"]
