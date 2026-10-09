"""Study 3 - Signal A text model: 7 algorithms x TF-IDF settings, tested on UNSEEN ticket templates.

Many SNOW tickets come from catalog templates ("NCR - Windows Hardware - Whole Unit
Replacement"). A random split lets the model see the same template in train and test, which
inflates scores. Here CV folds and the final test hold out whole templates, and the random-split
score is reported next to it so the memorisation gap is visible.
"""

import time

import numpy as np
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit, train_test_split

from .. import config as C
from .. import estimators as E
from .. import labels as L
from .common import Report, params_str, save_json

TUNE_SAMPLE = 15000
FOLDS = 3


def run(ctx):
    ctx.log("[tune 3/6] text model (Signal A): 7 families x TF-IDF grid, template-held-out CV")
    _, x, y, groups = L.text_dataset(ctx.inc)
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=C.RANDOM_STATE).split(x, y, groups))
    rng = np.random.default_rng(C.RANDOM_STATE)
    tune = rng.choice(tr, size=min(TUNE_SAMPLE, len(tr)), replace=False)
    xs, ys, gs_ = x[tune], y[tune], groups[tune]
    folds = list(GroupKFold(n_splits=FOLDS).split(xs, ys, gs_))
    top_templates = float(np.unique(groups, return_counts=True)[1].max() / len(groups))

    families = {}
    for name, (_, grid, why) in E.TEXT_FAMILIES.items():
        t0 = time.time()
        gsearch = GridSearchCV(E.text_pipeline(name), {**E.TFIDF_GRID, **grid}, cv=folds, n_jobs=-1, refit=False,
                               scoring={"auc": "roc_auc", "f1": "f1_macro"}, error_score=np.nan)
        gsearch.fit(xs, ys)
        cv = gsearch.cv_results_
        combos = sorted([{"params": E.clean(p), "cv_auc": float(cv["mean_test_auc"][i]),
                          "cv_auc_std": float(cv["std_test_auc"][i]), "cv_f1": float(cv["mean_test_f1"][i])}
                         for i, p in enumerate(cv["params"])], key=lambda c: -np.nan_to_num(c["cv_auc"], nan=-1))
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
    xr_tr, xr_te, yr_tr, yr_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=C.RANDOM_STATE)
    rs = E.build_text(cfg).fit(xr_tr, yr_tr).predict_proba(xr_te)[:, 1]
    random_auc = float(roc_auc_score(yr_te, rs))
    ctx.decisions["text_model"] = cfg

    rep = Report("STUDY 3 - SIGNAL A TEXT MODEL",
                 "Which text model best predicts a hardware root cause from the ticket's words - on ticket "
                 "templates it has never seen?",
                 f"{len(y):,} tickets labeled by how they were fixed (hardware fix vs software fix). 20% of ticket "
                 f"TEMPLATES held out for the final test. {FOLDS}-fold GroupKFold by template on a "
                 f"{len(ys):,}-ticket tuning sample. Selection by mean CV ROC-AUC.")
    rep.h("WHY TEMPLATE-HELD-OUT")
    rep.para(f"The previous 0.99 AUC came from a random split. There are {len(np.unique(groups)):,} distinct "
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
                         "n_templates": int(len(np.unique(groups)))})
    return cfg
