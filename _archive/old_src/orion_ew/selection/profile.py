"""Study 10 - Device profile: does knowing the device's model, make, chassis and OS add to its telemetry?

Motivation: in the core results report (T15) a baseline that only knows each hardware model's ticket rate in the
training weeks out-ranked the telemetry model. Profile attributes are static and known at prediction time.
They are target-encoded inside the predictor (sklearn TargetEncoder, cross-fitted during fit, so a training row
never sees its own label). Protocol: train on one development week, test on the other, both ways. Adopt only if
telemetry + profile gains >= +0.02 mean AUC AND wins on both weeks. The untouched week is reported once.
"""

import time

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from orion_ew.evaluation import baselines as BL
from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.selection import predictions as PR
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import p_at
from orion_ew.selection.common import save_json
from orion_ew.selection.common import week_split
from orion_ew.selection.onset import paired_diff_ci
from orion_ew.common.config import module_settings as _cfg

MIN_GAIN = _cfg("selection", "profile")["MIN_GAIN"]


def run(ctx):
    ctx.log("[tune 10] device profile: telemetry vs telemetry + target-encoded profile")
    t0 = time.time()
    lb, mc = ctx.window()
    pred = ctx.decisions.get("predictor", C.PREDICTOR)
    df = hw_frame(ctx.training_set(lb, mc))
    y, wk = df["label_hw"].to_numpy(), df["week"].to_numpy()
    dev, test, dev_weeks, test_week = week_split(df)
    tel, prof = df[C.FEATURE_COLS].to_numpy(), df[C.PROFILE_COLS].to_numpy()
    sets = {"Telemetry (135)": (tel, False), "Telemetry + profile (139)": (np.hstack([tel, prof]), True),
            "Profile only (4)": (prof, True)}
    if SP.v5():   # 4 forward folds; report fold = W35-W38 -> W39 (validation, not a test)
        folds, final = SP.fold_masks(wk), SP.final_split(wk)
    else:         # v4 exactly as before: W35 <-> W36, untouched W37
        folds = [(f"{a} -> {b}", wk == a, wk == b) for a, b in ((dev_weeks[0], dev_weeks[1]), (dev_weeks[1], dev_weeks[0]))]
        final = (f"{'+'.join(dev_weeks)} -> {test_week} (untouched)", dev, test)
    nf = len(folds)
    hw = df["host"].map(ctx.devices.drop_duplicates("host").set_index("host")["model"]).to_numpy()

    hosts = df["host"].to_numpy()
    rows, scores = [], {}
    for name, (x, use_prof) in sets.items():
        row = {"set": name}
        for i, (label, tr, te) in enumerate(folds + [final]):
            s = E.build_predictor(pred, profile=use_prof).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
            scores[(name, i)] = s
            key = "test" if i == len(folds) else f"fold{i}"
            row[f"{key}_auc"] = float(roc_auc_score(y[te], s))
            row[f"{key}_ap"] = float(average_precision_score(y[te], s))
            row[f"{key}_p25"] = p_at(y[te], s, 25)
            PR.save_fold_predictions(hosts[te], s, y[te], label, wk[te], "10_profile", name)
        row["dev_auc"] = float(np.mean([row[f"fold{i}_auc"] for i in range(nf)]))
        rows.append(row)
        ctx.log(f"    {name:<26} dev AUC " + " / ".join(f"{row[f'fold{i}_auc']:.4f}" for i in range(nf))
                + f" | report {row['test_auc']:.4f}")
    base = {"set": "Baseline: hardware-model ticket rate"}
    for i, (label, tr, te) in enumerate(folds + [final]):
        s = BL.scores(df[tr], df[te], y[tr], hw[tr], hw[te])["base_hw_model_rate"]
        key = "test" if i == len(folds) else f"fold{i}"
        base.update({f"{key}_auc": float(roc_auc_score(y[te], s)), f"{key}_ap": float(average_precision_score(y[te], s)),
                     f"{key}_p25": p_at(y[te], s, 25)})
    base["dev_auc"] = float(np.mean([base[f"fold{i}_auc"] for i in range(nf)]))
    rows.append(base)

    b, o = rows[0], rows[1]
    gain = o["dev_auc"] - b["dev_auc"]
    if SP.v5():   # add-on rule: mean gain >= +0.02 AND better on >= 3 of the 4 validation weeks
        adopt, gain, both, _ = SP.addon_adopt([o[f"fold{i}_auc"] - b[f"fold{i}_auc"] for i in range(nf)], MIN_GAIN)
    else:
        both = o["fold0_auc"] > b["fold0_auc"] and o["fold1_auc"] > b["fold1_auc"]
        adopt = bool(gain >= MIN_GAIN and both)
    ci = paired_diff_ci(y[final[2]], scores[("Telemetry (135)", nf)], scores[("Telemetry + profile (139)", nf)])
    decision = {"profile": adopt}
    ctx.decisions.setdefault("features", {}).update(decision)
    ctx.log(f"    gain {gain:+.4f} (needs +{MIN_GAIN}), "
            + (f"better on {both} of {nf} weeks" if SP.v5() else f"wins both weeks: {both}") + " -> "
            f"{'ADOPT device-profile features' if adopt else 'keep telemetry only'}")

    rep = Report("STUDY 10 - DEVICE PROFILE (MODEL, MAKE, CHASSIS, OS)",
                 "Does adding the device's static profile to its telemetry improve the prediction?",
                 f"{len(df):,} devices ({int(y.sum())} positives). Profile = 4 attributes, target-encoded inside the "
                 f"predictor (cross-fitted). " + (f"{SP.describe()}. Adopt only if "
                 f"{SP.addon_adopt([0.0] * nf)[3]}. Report columns = {final[0]}." if SP.v5() else
                 f"Selection: train on one of {', '.join(dev_weeks)}, test on the other, both "
                 f"ways. Adopt only if mean AUC gain >= +{MIN_GAIN} AND better on both weeks. {test_week} untouched."))
    rep.h("WHY THIS STUDY")
    rep.para("The core results report found that a baseline knowing only each hardware model's ticket rate out-ranked "
             "the telemetry model. Part of that came from a live-caption ticket campaign on one model (now relabelled "
             "as software), but some hardware models are genuinely more ticket-prone. Telemetry describes the device's "
             "state; the profile describes what kind of device it is. They should be complementary.")
    rep.h("RESULTS")
    fold_cols = [((lab.split(" -> ")[0].replace("2026-", "") + "->" + lab.split(" -> ")[1].replace("2026-", ""))
                  if not SP.v5() else "->" + lab.split(" -> ")[1].replace("2026-", ""), f"fold{i}_auc", 10, "{:.4f}")
                 for i, lab in enumerate([f[0] for f in folds])]
    rep.table(rows, [("Feature set", "set", 38, None), *fold_cols, ("dev mean", "dev_auc", 10, "{:.4f}"),
                     ("W39 fold" if SP.v5() else "untouched", "test_auc", 10, "{:.4f}"), ("AP", "test_ap", 8, "{:.4f}"),
                     ("P@25", "test_p25", 7, "{:.0%}")])
    rep.para(("W39-fold (validation) AUC" if SP.v5() else "Untouched-week AUC") + f" difference (telemetry + profile minus telemetry): 95% CI [{ci[0]:+.4f}, {ci[1]:+.4f}].")
    rep.h("DECISION")
    rule_txt = (f"better on {both} of {nf} validation weeks (required 3). " if SP.v5() else f"better on both weeks: {both}. ")
    rep.para(f"Mean development gain {gain:+.4f} (required +{MIN_GAIN}); {rule_txt}"
             + ("ADOPTED: the predictor uses telemetry + device profile." if adopt
                else "NOT ADOPTED: telemetry only; the result is recorded."))
    rep.para("Caveat: a profile-driven score ranks ticket-prone device TYPES, not a device getting worse. The dashboard "
             "shows telemetry drivers separately, and the profile's share of importance is reported in the model card.")
    rep.para(f"Runtime {(time.time() - t0) / 60:.1f} min.")
    rep.write("10_profile")
    save_json("10_profile", {"rows": rows, "gain": gain, "wins_both_weeks": both, "decision": decision,
                             "test_auc_diff_ci": ci, "dev_weeks": dev_weeks, "test_week": test_week})
    return decision
