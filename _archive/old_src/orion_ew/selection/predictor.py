"""Study 2 - Predictor: every algorithm family in estimators.PREDICTOR_FAMILIES, every hyperparameter combination,
week-blocked CV. LightGBM / XGBoost (THESIS_GAPS T25) join when installed and must pass the adoption rule."""

import time

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import blocked_folds
from orion_ew.selection.common import grid_search
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import p_at
from orion_ew.selection.common import params_str
from orion_ew.selection.common import save_json
from orion_ew.selection.common import week_split


def run(ctx):
    ctx.log(f"[tune 2/6] predictor: {len(E.PREDICTOR_FAMILIES)} algorithm families, exhaustive grids"
            + (f" (not installed: {', '.join(E.MISSING_FAMILIES)})" if E.MISSING_FAMILIES else ""))
    lb, mc = ctx.window()
    df = hw_frame(ctx.training_set(lb, mc))
    dev, test, dev_weeks, test_week = week_split(df)
    rep_label, rep_tr, rep_te = SP.report_split(df["week"].to_numpy(), dev, test, test_week)
    d, t = df[dev].reset_index(drop=True), df[rep_te].reset_index(drop=True)
    x, y = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy()
    xt, yt = t[C.FEATURE_COLS].to_numpy(), t["label_hw"].to_numpy()
    xr, yr = df.loc[rep_tr, C.FEATURE_COLS].to_numpy(), df.loc[rep_tr, "label_hw"].to_numpy()   # report-only training
    folds = blocked_folds(d["week"].to_numpy(), dev_weeks)

    families = {}
    for name, (_, _, grid, why) in E.PREDICTOR_FAMILIES.items():
        t0 = time.time()
        make = (lambda n=name: E.MissingAsMissing(E.predictor_pipeline(n))) if SP.VAR.get("missing") == "donor" else \
            (lambda n=name: E.predictor_pipeline(n))           # v6: a reading missing all window is not a signal
        res = grid_search("2_predictor", name, make, grid, x, y, folds,
                          {"auc": "roc_auc", "ap": "average_precision"},
                          meta={"keys": d["host"].to_numpy(), "weeks": d["week"].to_numpy()})  # + fold predictions
        combos = [{"params": E.clean(r["params"]), "cv_auc": r["mean_auc"], "cv_auc_std": r["std_auc"],
                   "cv_ap": r["mean_ap"], "fold_aucs": r["fold_auc"]} for r in res]
        combos.sort(key=lambda c: -np.nan_to_num(c["cv_auc"], nan=-1))
        best = combos[0]
        # Untouched-week score of each family's CV winner - reported, never used for selection.
        model = E.build_predictor({"algorithm": name, "params": best["params"],
                                   **({"missing": "donor"} if SP.VAR.get("missing") == "donor" else {})}).fit(xr, yr)
        s = model.predict_proba(xt)[:, 1]
        families[name] = {"why": why, "combinations": len(combos), "best_params": best["params"],
                          "cv_auc": best["cv_auc"], "cv_auc_std": best["cv_auc_std"], "cv_ap": best["cv_ap"],
                          "test_auc": float(roc_auc_score(yt, s)), "test_ap": float(average_precision_score(yt, s)),
                          "test_p25": p_at(yt, s, 25), "seconds": round(time.time() - t0, 1), "all_combos": combos}
        ctx.log(f"    {name:<26} {len(combos):>3} combos | CV AUC {best['cv_auc']:.4f} | "
                f"untouched-week AUC {families[name]['test_auc']:.4f}")

    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = next((n, f) for n, f in ranked if n not in E.OPTIONAL_FAMILIES)
    # Ground rule 2: a library family replaces the champion only with >= +0.02 CV AUC on EVERY selection week.
    t25 = []
    for n in E.OPTIONAL_FAMILIES:
        if n not in families:
            t25.append({"name": n, "status": f"not installed (pip install {E.MISSING_FAMILIES[n]})"})
            continue
        gains = [a - b for a, b in zip(families[n]["all_combos"][0]["fold_aucs"], champ["all_combos"][0]["fold_aucs"])]
        adopt = (bool(gains) and all(g >= 0.02 for g in gains)) if not SP.v5() else SP.addon_adopt(gains)[0]
        t25.append({"name": n, "status": "adopted" if adopt else "not adopted", "gains": gains,
                    "cv_auc": families[n]["cv_auc"], "test_auc": families[n]["test_auc"]})
    adopted = [r for r in t25 if r["status"] == "adopted"]
    if adopted:
        champ_name = max(adopted, key=lambda r: r["cv_auc"])["name"]
        champ = families[champ_name]
    ctx.decisions["predictor"] = {"algorithm": champ_name, "params": champ["best_params"],
                                  **({"missing": "donor"} if SP.VAR.get("missing") == "donor" else {})}
    prev = families["Random Forest"]["all_combos"]
    prev_cfg = {k: v for k, v in C.PREDICTOR["params"].items()}
    prev_row = next((c for c in prev if c["params"] == prev_cfg), None)
    total = sum(f["combinations"] for f in families.values())

    rep = Report("STUDY 2 - PREDICTOR ALGORITHM + HYPERPARAMETERS",
                 "Which algorithm and settings best rank devices that will file a device-health ticket?",
                 f"Window {lb}d / min coverage {mc}d. {SP.describe()} "
                 f"({len(d):,} devices, {int(y.sum())} positives). Selection by mean CV ROC-AUC. Report column "
                 f"'Test' = {rep_label} ({len(t):,} devices, {int(yt.sum())} positives): reported, never used to choose.")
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
    rep.h("GRADIENT-BOOSTING LIBRARIES (THESIS_GAPS T25)")
    bench = next(n for n, _ in ranked if n not in E.OPTIONAL_FAMILIES)
    for r in t25:
        if "gains" in r:
            rep.add(f"  {r['name']:<27} {r['status']}: CV AUC {r['cv_auc']:.4f}, gain per selection week vs "
                    f"{bench} " + " / ".join(f"{g:+.4f}" for g in r["gains"]) +
                    f" (rule: >= +0.0200 on every week); untouched-week AUC {r['test_auc']:.4f}")
        else:
            rep.add(f"  {r['name']:<27} {r['status']} - not compared")
    rep.h("DECISION")
    rep.para(f"Chosen: {champ_name} ({params_str(champ['best_params'])}) - "
             + ("a gradient-boosting library that passed the adoption rule; " if adopted else
                "highest mean CV AUC among the built-in families; ")
             + f"CV AUC {champ['cv_auc']:.4f}. Its untouched-week AUC is {champ['test_auc']:.4f}.")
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
                              "dev_weeks": dev_weeks, "test_week": test_week, "t25": t25})
    return ctx.decisions["predictor"]
