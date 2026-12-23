"""Study 1 - Telemetry window: how much history to use and how much data a device must have."""

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.selection import predictions as PR
from orion_ew.selection.common import Report
from orion_ew.selection.common import blocked_folds
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import save_json
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_settings as _cfg

LOOKBACKS = _cfg("selection", "windows")["LOOKBACKS"]
MIN_COVERAGES = _cfg("selection", "windows")["MIN_COVERAGES"]


def run(ctx):
    ctx.log("[tune 1/6] telemetry window sweep")
    rows = []
    from orion_ew.selection.common import smoke
    from orion_ew.selection import splits as SP
    wv = SP.VAR.get("windows") or {}               # v6: 14 / 30 / 45 x 3 / 7, Random Forest and Extra Trees
    lbs, mcs = wv.get("lookbacks", LOOKBACKS), wv.get("min_coverages", MIN_COVERAGES)
    algos = {a: {"algorithm": a, "params": p} for a, p in (wv.get("algorithms") or {}).items()} or {None: None}
    miss = {"missing": "donor"} if SP.VAR.get("missing") == "donor" else {}
    grid = [(30, 3)] if smoke() else [(lb, mc) for lb in lbs for mc in mcs]   # smoke: v4's best
    for lb, mc in grid:
      for alg, cfg in algos.items():
        if True:
            if mc > lb - C.GAP:
                continue
            df = hw_frame(ctx.training_set(lb, mc))
            dev, _, dev_weeks, _ = week_split(df)
            d = df[dev].reset_index(drop=True)
            x, y, wk = d[C.FEATURE_COLS].to_numpy(), d["label_hw"].to_numpy(), d["week"].to_numpy()
            hosts = d["host"].to_numpy()
            aucs, aps = [], []
            for fi, (tr, va) in enumerate(blocked_folds(wk, dev_weeks)):
                c = {**(cfg or C.PREDICTOR), **miss} if (cfg or miss) else None
                s = E.build_predictor(c).fit(x[tr], y[tr]).predict_proba(x[va])[:, 1]
                aucs.append(roc_auc_score(y[va], s))
                aps.append(average_precision_score(y[va], s))
                PR.save_fold_predictions(hosts[va], s, y[va], f"fold_{fi}", wk[va],
                                         "1_windows", f"lb{lb}_mc{mc}" + (f"_{alg}" if alg else ""))
            rows.append({"lookback": lb, "min_coverage": mc, "algorithm": alg or C.PREDICTOR["algorithm"],
                         "devices": int(len(d)), "positives": int(y.sum()),
                         "cv_auc": float(np.mean(aucs)), "cv_auc_std": float(np.std(aucs)),
                         "cv_ap": float(np.mean(aps)), "fold_aucs": [float(a) for a in aucs]})
            ctx.log(f"    lookback {lb:>2}d, min coverage {mc:>2}d, {rows[-1]['algorithm']} -> CV AUC {rows[-1]['cv_auc']:.4f}")

    rows.sort(key=lambda r: -r["cv_auc"])
    best = rows[0]
    ctx.decisions["window"] = {"lookback": best["lookback"], "min_coverage": best["min_coverage"]}
    baseline = next((r for r in rows if r["lookback"] == 30 and r["min_coverage"] == 7), best)

    rep = Report("STUDY 1 - TELEMETRY WINDOW", "How many days of history should each device window use, and how "
                 "many days of data must a device have to be scored?",
                 "Device-health target. Blocked-by-week CV on the development weeks (latest week untouched). "
                 f"Model fixed to the pre-tuning default ({C.PREDICTOR['algorithm']}) so only the window varies.")
    rep.h("WHAT WAS COMPARED")
    rep.para(f"Lookback {LOOKBACKS} days x minimum coverage {MIN_COVERAGES} days = {len(rows)} valid combinations. "
             "Longer lookback sees slower degradation; higher minimum coverage keeps only well-monitored devices "
             "(cleaner signal, fewer devices).")
    rep.h("LEADERBOARD (every combination)")
    rep.table(rows, [("Lookback", "lookback", 10, "{}d"), ("Min cov", "min_coverage", 9, "{}d"),
                     ("Devices", "devices", 9, "{:,}"), ("Positives", "positives", 11, "{:,}"),
                     ("CV AUC", "cv_auc", 9, "{:.4f}"), ("± std", "cv_auc_std", 8, "{:.4f}"),
                     ("CV AP", "cv_ap", 8, "{:.4f}")])
    rep.h("DECISION")
    rep.para(f"Chosen: lookback {best['lookback']} days, minimum coverage {best['min_coverage']} days "
             f"(CV AUC {best['cv_auc']:.4f}). Previous product setting 30d / 7d scored {baseline['cv_auc']:.4f} "
             f"({best['cv_auc'] - baseline['cv_auc']:+.4f}).")
    rep.write("1_windows")
    save_json("1_windows", {"rows": rows, "decision": ctx.decisions["window"]})
    return ctx.decisions["window"]
