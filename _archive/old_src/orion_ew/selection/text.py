"""Study 3 - Signal A text model: 7 algorithms x TF-IDF settings, tested on UNSEEN ticket templates.

Many SNOW tickets come from catalog templates ("NCR - Windows Hardware - Whole Unit
Replacement"). A random split lets the model see the same template in train and test, which
inflates scores. V3 (12 Oct): selection uses only the selection weeks, as two cross-week folds (W35 -> W36 and
W36 -> W35), each validated on templates the training week did not contain. The locked week (W37) is scored once
with the chosen setting, on its unseen templates. Tickets after LABEL_END are never used. The random-split score
(selection weeks only) is reported next to it so the memorisation gap is visible.
"""

import time

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

from orion_ew.common import config as C
from orion_ew.models import estimators as E
from orion_ew.labels import labels as L
from orion_ew.selection import splits as SP
from orion_ew.selection.common import grid_search
from orion_ew.selection.common import Report
from orion_ew.selection.common import params_str
from orion_ew.selection.common import save_json
from orion_ew.selection.common import ticket_week
from orion_ew.common.config import module_settings as _cfg

TUNE_SAMPLE = _cfg("selection", "text")["TUNE_SAMPLE"]


def selection_data(inc):
    """Text dataset + the study-3 split: (x, y, groups, sel, lock, tune, folds). `folds` index into x[tune]:
    W35 -> W36 and W36 -> W35, each validated on templates the training week did not contain. `lock` = locked-week
    tickets on templates unseen in the selection weeks."""
    lab, x, y, groups = L.text_dataset(inc)
    wk = ticket_week(lab["opened_at"]).to_numpy()
    if SP.v5():   # development tickets (opened by the label cut-off); report = W39 on templates unseen in W35-W38
        sel = np.flatnonzero(SP.ticket_selection_mask(lab["opened_at"]))
        last = SP.P["folds"][-1]
        lock = sel[wk[sel] == last["validate"]]
        lock = lock[~np.isin(groups[lock], np.unique(groups[sel[np.isin(wk[sel], last["train"])]]))]
    else:
        sel = np.flatnonzero(np.isin(wk, C.SELECTION_WEEKS))
        lock = np.flatnonzero(wk == C.LOCKED_WEEK)
        lock = lock[~np.isin(groups[lock], np.unique(groups[sel]))]
    rng = np.random.default_rng(C.RANDOM_STATE)
    tune = np.sort(rng.choice(sel, size=min(TUNE_SAMPLE, len(sel)), replace=False))
    gs_, ws = groups[tune], wk[tune]
    folds = []
    from orion_ew.selection.common import smoke
    pairs = ([(f["train"], f["validate"]) for f in (SP.P["folds"][:1] if smoke() else SP.P["folds"])] if SP.v5()
             else [([a], b) for a, b in (C.SELECTION_WEEKS, C.SELECTION_WEEKS[::-1])])
    for a, b in pairs:   # validate on templates the training weeks did not contain
        tr = np.flatnonzero(np.isin(ws, a))
        te = np.flatnonzero((ws == b) & ~np.isin(gs_, np.unique(gs_[tr])))
        folds.append((tr, te))
    return x, y, groups, sel, lock, tune, folds


def report_train(inc, sel):
    """Training tickets of the report-only score: v4 all selection tickets (as before); v5 those of W35-W38."""
    if not SP.v5():
        return sel
    lab, *_ = L.text_dataset(inc)
    wk = ticket_week(lab["opened_at"]).to_numpy()
    return sel[np.isin(wk[sel], SP.P["folds"][-1]["train"])]


def run(ctx):
    ctx.log("[tune 3] text model (Signal A): 7 families x TF-IDF grid, W35 <-> W36 folds on unseen templates")
    x, y, groups, sel, te, tune, folds = selection_data(ctx.inc)
    xs, ys = x[tune], y[tune]
    tr = report_train(ctx.inc, sel)
    top_templates = float(np.unique(groups[sel], return_counts=True)[1].max() / len(sel))

    families = {}
    for name, (_, grid, why) in E.TEXT_FAMILIES.items():
        t0 = time.time()
        res = grid_search("3_text", name, lambda n=name: E.text_pipeline(n), {**E.TFIDF_GRID, **grid}, xs, ys, folds,
                          {"auc": "roc_auc", "f1": "f1_macro"})                # saved after every setting
        combos = sorted([{"params": E.clean(r["params"]), "cv_auc": r["mean_auc"], "cv_auc_std": r["std_auc"],
                          "cv_f1": r["mean_f1"]} for r in res], key=lambda c: -np.nan_to_num(c["cv_auc"], nan=-1))
        best = combos[0]
        cfg = {"algorithm": name, "params": best["params"]}
        s = E.build_text(cfg).fit(x[tr], y[tr]).predict_proba(x[te])[:, 1]
        families[name] = {"why": why, "combinations": len(combos), "best_params": best["params"],
                          "cv_auc": best["cv_auc"], "cv_auc_std": best["cv_auc_std"], "cv_f1": best["cv_f1"],
                          "unseen_template_auc": float(roc_auc_score(y[te], s)),
                          "unseen_template_f1": float(f1_score(y[te], (s >= 0.5).astype(int), average="macro")),
                          "seconds": round(time.time() - t0, 1), "all_combos": combos}
        ctx.log(f"    {name:<20} {len(combos):>3} combos | CV AUC (unseen templates) {best['cv_auc']:.4f} | "
                f"held-out AUC {families[name]['unseen_template_auc']:.4f}")

    ranked = sorted(families.items(), key=lambda kv: -np.nan_to_num(kv[1]["cv_auc"], nan=-1))
    champ_name, champ = ranked[0]
    cfg = {"algorithm": champ_name, "params": champ["best_params"]}
    xr_tr, xr_te, yr_tr, yr_te = train_test_split(x[sel], y[sel], test_size=0.2, stratify=y[sel],
                                                  random_state=C.RANDOM_STATE)
    rs = E.build_text(cfg).fit(xr_tr, yr_tr).predict_proba(xr_te)[:, 1]
    random_auc = float(roc_auc_score(yr_te, rs))
    ctx.decisions["text_model"] = cfg

    rep = Report("STUDY 3 - SIGNAL A TEXT MODEL",
                 "Which text model best predicts a hardware root cause from the ticket's words - on ticket "
                 "templates it has never seen?",
                 f"{len(sel):,} selection-week tickets labeled by how they were fixed (hardware fix vs software "
                 "fix). " + (f"Folds: {SP.describe()}; each validated on templates the training weeks did not "
                 f"contain ({len(ys):,}-ticket tuning sample). Report: the W39 fold, {len(te):,} tickets on templates "
                 "unseen in W35-W38. Selection by mean CV ROC-AUC." if SP.v5() else
                 f"Folds: {C.SELECTION_WEEKS[0]} -> {C.SELECTION_WEEKS[1]} and back, each validated on "
                 f"templates the training week did not contain ({len(ys):,}-ticket tuning sample). Locked week "
                 f"{C.LOCKED_WEEK}: {len(te):,} tickets on unseen templates, scored once. Selection by mean CV "
                 "ROC-AUC."))
    rep.h("WHY TEMPLATE-HELD-OUT")
    rep.para(f"The previous 0.99 AUC came from a random split. There are {len(np.unique(groups[sel])):,} distinct "
             f"templates (the largest covers {top_templates:.1%} of tickets); with a random split the same template "
             "appears in train and test, so the model can memorise templates. Holding templates out measures real "
             "generalisation to new ticket wording.")
    rep.h("LEADERBOARD (best combination per family)")
    rep.table([{"name": n, **{k: v for k, v in f.items() if k != "all_combos"}} for n, f in ranked],
              [("Algorithm", "name", 22, None), ("combos", "combinations", 8, "{}"),
               ("CV AUC", "cv_auc", 9, "{:.4f}"), ("± std", "cv_auc_std", 8, "{:.4f}"), ("CV F1", "cv_f1", 8, "{:.4f}"),
               ("Held-out AUC", "unseen_template_auc", 14, "{:.4f}"), ("Held-out F1", "unseen_template_f1", 13, "{:.4f}"),
               ("sec", "seconds", 6, "{:.0f}")])
    rep.h("CHOSEN SETTINGS PER FAMILY")
    for n, f in ranked:
        rep.add(f"  {n:<22} {params_str(f['best_params'])}")
    rep.h("MEMORISATION GAP (chosen model)")
    rep.table([{"split": "Random split (templates shared)", "auc": random_auc},
               {"split": "Unseen templates (honest)", "auc": champ["unseen_template_auc"]}],
              [("Evaluation", "split", 36, None), ("ROC-AUC", "auc", 10, "{:.4f}")])
    rep.h("DECISION")
    rep.para(f"Chosen: {champ_name} ({params_str(champ['best_params'])}). Honest AUC on unseen templates "
             f"{champ['unseen_template_auc']:.4f}; random-split AUC {random_auc:.4f}. Quote the unseen-template "
             "number as the text model's real skill.")
    rep.write("3_text")

    det = Report("STUDY 3 - TEXT MODEL - EVERY COMBINATION", "Full record.", "Mean CV ROC-AUC, template-held-out.")
    det.h("WHAT EACH HYPERPARAMETER MEANS")
    for k, v in E.HYPERPARAM_DOCS.items():
        det.add(f"  {k.split('__')[1]:<20} {v}")
    for n, f in ranked:
        det.h(f"{n}  ({f['combinations']} combinations)")
        for i, c in enumerate(f["all_combos"], 1):
            det.add(f"  #{i:<4} AUC {c['cv_auc']:.4f} ± {c['cv_auc_std']:.4f}  F1 {c['cv_f1']:.4f}  "
                    f"{params_str(c['params'])}")
    det.write("3_text", "detailed")
    save_json("3_text", {"families": families, "decision": cfg, "random_split_auc": random_auc,
                         "n_templates": int(len(np.unique(groups[sel]))), "selection_tickets": int(len(sel)),
                         "locked_unseen_template_tickets": int(len(te))})
    return cfg
