"""Study 5 - Signal fusion: how should ticket text and telemetry be combined?

Ground truth: tickets on monitored devices whose close notes show a hardware-type fix (1) or a
software-type fix (0). Both input signals are OUT-OF-FOLD - the text score comes from a text model
that never saw the ticket, the telemetry score from a predictor that never saw the device - so the
fusion layer is trained on the same kind of scores it will meet in production.

16 methods are compared over 5 x 5 repeated cross-validation grouped by device (a device never
sits in both train and test). Selection uses the one-standard-error rule: among methods whose mean
AUC is within one standard error of the best, take the simplest.
V3 (12 Oct): only tickets opened in the selection weeks are used, and the telemetry predictor inside the study is
trained on selection-week rows only, so the locked week (and anything after LABEL_END) never enters the choice.
"""

import joblib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.features import features as F
from orion_ew.ticketside import fusion as FU
from orion_ew.labels import labels as L
from orion_ew.selection import splits as SP
from orion_ew.selection.common import Report
from orion_ew.selection.common import hw_frame
from orion_ew.selection.common import save_json
from orion_ew.selection.common import ticket_week
from orion_ew.common.config import module_settings as _cfg

REPEATS, FOLDS = _cfg("selection", "fusion_study")["REPEATS"], _cfg("selection", "fusion_study")["FOLDS"]
SENSITIVITY = _cfg("selection", "fusion_study")["SENSITIVITY"]
PREVIOUS = _cfg("selection", "fusion_study")["PREVIOUS"]


def text_oof(x, y, groups, cfg, grouped):
    s = np.zeros(len(y))
    split = (GroupKFold(n_splits=5).split(x, y, groups) if grouped
             else StratifiedKFold(n_splits=5, shuffle=True, random_state=C.RANDOM_STATE).split(x, y))
    for tr, te in split:
        s[te] = E.build_text(cfg).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
    return s


def telemetry_oof(ctx, tickets, pred_cfg):
    lb, mc = ctx.window()
    train = hw_frame(ctx.training_set(lb, mc))
    train = train[train["week"].isin(SP.selection_weeks())].reset_index(drop=True)   # v4: W35-W36; v5: W35-W39
    ends = [F.to_day(t) for t in tickets["opened_at"]]
    x, cov = F.feature_matrix(ctx.store, tickets["host"].tolist(), ends, lb - C.GAP)
    ok = cov >= max(1, mc // 2)
    s = np.full(len(tickets), np.nan)
    hosts = tickets["host"].to_numpy()
    for _, te in GroupKFold(n_splits=5).split(x, groups=hosts):
        fold_hosts = set(hosts[te])
        keep = ~train["host"].isin(fold_hosts).to_numpy()
        m = E.build_predictor(pred_cfg).fit(train.loc[keep, C.FEATURE_COLS].to_numpy(), train.loc[keep, "label_hw"])
        te_ok = te[ok[te]]
        if len(te_ok):
            s[te_ok] = m.predict_proba(x[te_ok])[:, 1]
    return s


def _fusion_out():
    """v5 writes its own fusion model (artifacts/v5/); v4 the production file, as before."""
    out = SP.outputs()["fusion"]
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def repeated_group_folds(hosts):
    uniq = np.unique(hosts)
    out = []
    for r in range(REPEATS):
        perm = np.random.default_rng(C.RANDOM_STATE + r).permutation(uniq)
        fold_of = {h: i % FOLDS for i, h in enumerate(perm)}
        f = np.array([fold_of[h] for h in hosts])
        out += [(np.flatnonzero(f != k), np.flatnonzero(f == k)) for k in range(FOLDS)]
    return out


def cv_eval(a, b, y, folds):
    per = {m.name: {"auc": [], "ap": [], "brier": [], "p50": [], "w": []} for m in FU.candidates()}
    curve = {float(w): [] for w in FU.W_GRID}
    for tr, te in folds:
        for m in FU.candidates():
            m.fit(a[tr], b[tr], y[tr])
            s = np.clip(m.score(a[te], b[te]), 0, 1)
            rec = per[m.name]
            rec["auc"].append(roc_auc_score(y[te], s))
            rec["ap"].append(average_precision_score(y[te], s))
            rec["brier"].append(float(np.mean((s - y[te]) ** 2)))
            rec["p50"].append(float(y[te][np.argsort(-s)][:50].mean()))
            rec["w"].append(m.w)
        for w in FU.W_GRID:
            curve[float(w)].append(roc_auc_score(y[te], w * a[te] + (1 - w) * b[te]))
    return per, curve


def summarise(per):
    rows = []
    prev = np.array(per[PREVIOUS]["auc"])
    text = np.array(per["Text only (Signal A)"]["auc"])
    for m in FU.candidates():
        r = per[m.name]
        auc = np.array(r["auc"])
        ws = [w for w in r["w"] if w is not None]
        rows.append({"method": m.name, "family": m.family, "source": m.source, "complexity": m.complexity,
                     "auc": float(auc.mean()), "auc_std": float(auc.std()), "auc_se": float(auc.std() / np.sqrt(len(auc))),
                     "ap": float(np.mean(r["ap"])), "brier": float(np.mean(r["brier"])), "p50": float(np.mean(r["p50"])),
                     "vs_previous": float((auc - prev).mean()), "wins_vs_previous": int((auc > prev).sum()),
                     "vs_text": float((auc - text).mean()), "wins_vs_text": int((auc > text).sum()),
                     "w_mean": float(np.mean(ws)) if ws else None, "w_std": float(np.std(ws)) if ws else None})
    return sorted(rows, key=lambda r: -r["auc"])


def one_se_choice(rows):
    best = rows[0]
    near = [r for r in rows if r["auc"] >= best["auc"] - best["auc_se"]]
    return min(near, key=lambda r: (r["complexity"], -r["auc"]))


def run(ctx):
    ctx.log("[tune 5/6] fusion: 16 methods, 5x5 device-grouped CV, weight curve, sensitivity, robustness")
    text_cfg = ctx.decisions.get("text_model", C.TEXT_MODEL_CFG)
    pred_cfg = ctx.decisions.get("predictor", C.PREDICTOR)
    lab, x, y_all, groups = L.text_dataset(ctx.inc)
    sel = SP.ticket_selection_mask(lab["opened_at"])   # v4: W35-W36 tickets; v5: W35-W39, opened by the cut-off
    lab, x, y_all, groups = lab[sel], x[sel], y_all[sel], groups[sel]
    ctx.log("    out-of-fold text scores (random folds = production-like; template folds = stress test)")
    t_rand = text_oof(x, y_all, groups, text_cfg, grouped=False)
    t_tmpl = text_oof(x, y_all, groups, text_cfg, grouped=True)
    lab = lab.assign(text_random=t_rand, text_template=t_tmpl, y=y_all).reset_index(drop=True)
    tickets = lab[lab["host"].isin(ctx.store.index)].reset_index(drop=True)
    ctx.log(f"    out-of-fold telemetry scores for {len(tickets):,} tickets on monitored devices")
    tickets["telemetry"] = telemetry_oof(ctx, tickets, pred_cfg)
    d = tickets.dropna(subset=["telemetry"]).reset_index(drop=True)
    a, at, b, y = (d["text_random"].to_numpy(), d["text_template"].to_numpy(), d["telemetry"].to_numpy(),
                   d["y"].to_numpy().astype(int))
    if SP.v5():   # the 4 forward folds by ticket week (train on earlier weeks, validate on the next)
        dwk = ticket_week(d["opened_at"]).to_numpy()
        folds = [(tr, va) for _, tr, va in ((lab_, np.flatnonzero(t_), np.flatnonzero(v_))
                                            for lab_, t_, v_ in SP.fold_masks(dwk))]
    else:
        folds = repeated_group_folds(d["host"].to_numpy())

    per, curve = cv_eval(a, b, y, folds)
    rows = summarise(per)
    chosen = one_se_choice(rows)
    per_t, curve_t = cv_eval(at, b, y, folds)
    rows_t = summarise(per_t)
    chosen_t = one_se_choice(rows_t)

    final = FU.by_name(chosen["method"]).fit(a, b, y)
    base_w = final.w if final.w is not None else FU.GridWeight().fit(a, b, y).w
    sens = []
    for dlt in SENSITIVITY:
        w = float(np.clip(base_w * (1 + dlt), 0, 1))
        aucs = [roc_auc_score(y[te], w * a[te] + (1 - w) * b[te]) for _, te in folds]
        sens.append({"change": dlt, "w_text": w, "auc": float(np.mean(aucs)), "auc_std": float(np.std(aucs))})
    curve_rows = [{"w_text": w, "auc": float(np.mean(v)), "auc_std": float(np.std(v)),
                   "auc_template_text": float(np.mean(curve_t[w]))} for w, v in curve.items()]
    best_w = max(curve_rows, key=lambda r: r["auc"])
    prev_row = next(r for r in rows if r["method"] == PREVIOUS)
    signal = {"n_tickets": int(len(d)), "n_devices": int(d["host"].nunique()), "hardware_share": float(y.mean()),
              "text_auc": float(roc_auc_score(y, a)), "text_template_auc": float(roc_auc_score(y, at)),
              "telemetry_auc": float(roc_auc_score(y, b)), "spearman": float(spearmanr(a, b).correlation)}

    joblib.dump({"fusion": final, "name": chosen["method"], "description": final.describe(), "tuned": True,
                 "cv_auc": chosen["auc"], "cv_auc_std": chosen["auc_std"], "previous_cv_auc": prev_row["auc"]},
                _fusion_out())
    ctx.decisions["fusion"] = {"method": chosen["method"], "description": final.describe()}

    rep = Report("STUDY 5 - SIGNAL FUSION (TEXT + TELEMETRY)",
                 "How should Signal A (ticket text) and the telemetry risk be combined into one triage score - "
                 "and on what basis do we choose the weights?",
                 f"{signal['n_tickets']:,} tickets on {signal['n_devices']:,} monitored devices with a known fix type "
                 f"({signal['hardware_share']:.0%} hardware). Both signals out-of-fold. {REPEATS}x{FOLDS} repeated CV "
                 f"grouped by device ({len(folds)} folds). One-standard-error rule for selection."
                 if not SP.v5() else f"{SP.describe()} ({len(folds)} folds, ticket weeks). One-standard-error rule.")
    rep.h("THE TWO SIGNALS ON THEIR OWN")
    rep.table([{"s": "Text (Signal A), production-like", "auc": signal["text_auc"]},
               {"s": "Text, on unseen templates (stress test)", "auc": signal["text_template_auc"]},
               {"s": "Telemetry risk", "auc": signal["telemetry_auc"]}],
              [("Signal", "s", 44, None), ("ROC-AUC", "auc", 10, "{:.4f}")])
    rep.para(f"Rank correlation between the two signals: {signal['spearman']:.3f} (low = they carry different "
             "information, which is when fusion can help).")
    rep.h("WHAT WAS COMPARED (16 methods)")
    for m in FU.candidates():
        rep.add(f"  {m.name:<36} [{m.family}] {m.source}")
    rep.h(f"LEADERBOARD (mean over {len(folds)} {'forward' if SP.v5() else 'device-grouped'} folds)")
    rep.table(rows, [("Method", "method", 37, None), ("AUC", "auc", 8, "{:.4f}"), ("± std", "auc_std", 8, "{:.4f}"),
                     ("AP", "ap", 8, "{:.4f}"), ("Brier", "brier", 8, "{:.4f}"), ("P@50", "p50", 7, "{:.0%}"),
                     ("Δ vs prev", "vs_previous", 10, "{:+.4f}"), ("wins/25", "wins_vs_previous", 9, "{}"),
                     ("w_text", "w_mean", 8, "{:.2f}")])
    rep.para("Δ vs prev / wins/25 = paired comparison with the previous product rule (AUC-proportional weights) on "
             "the same folds. w_text = average learned text weight for weight-based methods. Brier is only "
             "meaningful for methods that output calibrated probabilities (calibrated averages, stacking).")
    rep.h("WEIGHT CURVE: fused = w x text + (1 - w) x telemetry")
    rep.table(curve_rows, [("w_text", "w_text", 9, "{:.2f}"), ("AUC", "auc", 9, "{:.4f}"), ("± std", "auc_std", 9, "{:.4f}"),
                           ("AUC (text stress-test)", "auc_template_text", 24, "{:.4f}")])
    rep.para(f"Best fixed weight on average: w_text = {best_w['w_text']:.2f} (AUC {best_w['auc']:.4f}). w = 1.00 is "
             "text only, w = 0.00 is telemetry only.")
    rep.h("SENSITIVITY: move the chosen text weight by ±5 / 10 / 15 %")
    rep.table(sens, [("Change", "change", 9, "{:+.0%}"), ("w_text", "w_text", 9, "{:.3f}"), ("AUC", "auc", 9, "{:.4f}"),
                     ("± std", "auc_std", 9, "{:.4f}")])
    spread = max(s["auc"] for s in sens) - min(s["auc"] for s in sens)
    rep.para(f"AUC moves by at most {spread:.4f} across ±15% - " +
             ("the result is robust to the exact weight." if spread < 0.005 else "the weight matters; keep it tuned."))
    rep.h("ROBUSTNESS: same study with a weaker text signal (templates never seen)")
    rep.table(rows_t[:8], [("Method", "method", 37, None), ("AUC", "auc", 8, "{:.4f}"), ("± std", "auc_std", 8, "{:.4f}"),
                           ("w_text", "w_mean", 8, "{:.2f}")])
    rep.para(f"Winner under the stress test: {chosen_t['method']}. " +
             ("Same choice as the main study - the decision does not depend on how strong the text model is."
              if chosen_t["method"] == chosen["method"] else
              "Different from the main study - the best method depends on text strength; see decision notes."))
    rep.h("DECISION")
    rep.para(f"Chosen: {chosen['method']} -> {final.describe()}. Mean CV AUC {chosen['auc']:.4f} ± "
             f"{chosen['auc_std']:.4f} (best overall: {rows[0]['method']} {rows[0]['auc']:.4f}; anything within one "
             f"standard error {rows[0]['auc_se']:.4f} counts as a tie, and ties go to the simplest method).")
    rep.para(f"Previous rule ({PREVIOUS}) scored {prev_row['auc']:.4f}; chosen method is "
             f"{chosen['auc'] - prev_row['auc']:+.4f} and beats it on {chosen['wins_vs_previous']}/{len(folds)} folds. Text only "
             f"scored {next(r['auc'] for r in rows if r['method'] == 'Text only (Signal A)'):.4f}.")
    rep.para("Why the previous rule was not enough: it sets weights from each signal's stand-alone AUC, which ignores "
             "how much the signals overlap and is computed on a different target (device-level risk vs ticket "
             "root cause). Learning the weight directly on the triage target is what this study does.")
    rep.write("5_fusion")

    det = Report("STUDY 5 - FUSION - EVERY FOLD", "Per-fold record of every method.", "5x5 device-grouped CV.")
    for m in FU.candidates():
        r = per[m.name]
        det.h(m.name)
        for i, (au, ap, br, p5, w) in enumerate(zip(r["auc"], r["ap"], r["brier"], r["p50"], r["w"]), 1):
            det.add(f"  fold {i:>2} (repeat {(i - 1) // FOLDS + 1})  AUC {au:.4f}  AP {ap:.4f}  Brier {br:.4f}  "
                    f"P@50 {p5:.0%}" + (f"  w_text {w:.2f}" if w is not None else ""))
    det.write("5_fusion", "detailed")
    save_json("5_fusion", {"signals": signal, "leaderboard": rows, "per_fold": per, "weight_curve": curve_rows,
                           "sensitivity": sens, "stress_test_leaderboard": rows_t, "stress_test_choice": chosen_t["method"],
                           "decision": ctx.decisions["fusion"]})
    return ctx.decisions["fusion"]
