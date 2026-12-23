"""B6 - Text classification evaluation: macro / micro precision, recall and F1, confusion matrices, and an error
sample.

  * Root cause, mode B (new ticket: ticket text + telemetry when monitored): the method chosen by study 7, memory
    built from W35 + W36, scored once on W37 (the same path as `root_cause.md`).
  * Issue type: issue types are derived from ticket text by keyword rules, so a text classifier for them would be
    circular. The issue-type head evaluated here is the T28 telemetry head (trained on W35 + W36 device-health
    tickets, scored on W37), against the most-common-class baseline.
Macro / micro scores with 95% bootstrap CIs (resampling tickets); per class precision and recall with Wilson CIs.
For single-label classes micro precision = micro recall = micro F1 = accuracy.
Error analysis: 30 random misclassified W37 root-cause tickets with heuristic tags (a human must confirm them).
Run: python3 -m orion_ew.evaluation.text_eval
"""

import json
import re
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support

from orion_ew.common import config as C
from orion_ew.evaluation import evaluation as EV
from orion_ew.features import features as F
from orion_ew.models import issue_type as IT
from orion_ew.labels import labels as L
from orion_ew.explain import memory as MEM
from orion_ew.evaluation.ablation import selection_folds
from orion_ew.features.logs import mask
from orion_ew.selection import root_cause as RC
from orion_ew.selection.common import week_split
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg

RESULTS = _paths("evaluation.text_eval")["RESULTS"]
N_BOOT, N_ERRORS = _cfg("evaluation", "text_eval")["N_BOOT"], _cfg("evaluation", "text_eval")["N_ERRORS"]
GENERIC = _cfg("evaluation", "text_eval")["GENERIC"]
MIN_DF = _cfg("evaluation", "text_eval")["MIN_DF"]
TOKEN = _cfg("evaluation", "text_eval")["TOKEN"]
WORD = _cfg("evaluation", "text_eval")["WORD"]   # skips placeholders such as <NUM>


def safe_text(t, df):
    """Mask numbers / GUIDs / paths (logs.mask), e-mails, mixed letter-digit IDs and any word used in fewer than
    MIN_DF tickets (names of people, devices, stores are rare words)."""
    t = re.sub(r"\S+@\S+", "<EMAIL>", t)
    t = re.sub(r"\b(?=\w*\d)(?=\w*[A-Za-z])\w+\b", "<ID>", t)
    t = mask(t)
    return WORD.sub(lambda m: m.group(0) if df.get(m.group(0).lower(), 0) >= MIN_DF else "<WORD>", t)


def scores(y, pred, classes):
    out = {}
    for avg in ("macro", "micro"):
        p, r, f, _ = precision_recall_fscore_support(y, pred, labels=classes, average=avg, zero_division=0)
        out.update({f"{avg} precision": p, f"{avg} recall": r, f"{avg} F1": f})
    return out


def overall(y, pred, base, classes, n_boot, rng):
    pt, bt = scores(y, pred, classes), scores(y, base, classes)
    boots = []
    for _ in range(n_boot):
        i = rng.integers(0, len(y), len(y))
        boots.append(scores(y[i], pred[i], classes))
    boots = pd.DataFrame(boots)
    rows = []
    for k in pt:
        lo, hi = np.percentile(boots[k], [2.5, 97.5])
        rows.append({"metric": k, "model": f"{pt[k]:.3f} ({lo:.3f}-{hi:.3f})", "most-common-class baseline":
                     f"{bt[k]:.3f}"})
    return pd.DataFrame(rows)


def per_class(y, pred, classes):
    p, r, f, s = precision_recall_fscore_support(y, pred, labels=classes, zero_division=0)
    rows = []
    for i, c in enumerate(classes):
        tp, npred = int(((pred == c) & (y == c)).sum()), int((pred == c).sum())
        plo, phi = EV.wilson_ci(tp, npred) if npred else (np.nan, np.nan)
        rlo, rhi = EV.wilson_ci(tp, int(s[i])) if s[i] else (np.nan, np.nan)
        rows.append({"class": c, "support": int(s[i]), "predicted": npred,
                     "precision": f"{p[i]:.3f} ({plo:.3f}-{phi:.3f})" if npred else "-",
                     "recall": f"{r[i]:.3f} ({rlo:.3f}-{rhi:.3f})" if s[i] else "-", "F1": round(f[i], 3)})
    return pd.DataFrame(rows)


def short_names(classes):
    return {c: c.split(" /")[0].split(" (")[0][:18] for c in classes}


def root_cause_part(log, n_boot, rng):
    study = json.loads((C.TUNING_OUT / "7_root_cause_results.json").read_text())
    store = F.TelemetryStore()
    cases, x_b, _ = MEM.build_cases(store, L.label_incidents(pd.read_parquet(C.INCIDENTS)), C.LOOKBACK,
                                    C.MIN_COVERAGE)
    dev, test, dev_weeks, test_week = week_split(cases)
    chosen = next(r for r in study["boards"]["B"] if r["label"] == study["extra"]["B"]["chosen"])
    classes = np.array(sorted(cases["root_cause"].unique()))
    y = cases.loc[test, "root_cause"].to_numpy()
    sc = RC.method_scores(chosen["cfg"], "B", cases[dev], x_b[dev], cases[test], x_b[test], classes)
    prior = RC.class_prior(cases.loc[dev, "root_cause"].to_numpy(), classes)
    pred = classes[sc.argmax(1)]
    base = classes[np.full(len(y), prior.argmax())]
    log(f"  root cause (mode B): {len(y):,} {test_week} tickets, {len(classes)} classes")
    ov = overall(y, pred, base, classes, n_boot, rng)
    pc = per_class(y, pred, classes)
    present = [c for c in classes if (y == c).any() or (pred == c).any()]
    sn = short_names(present)
    cm = pd.DataFrame(confusion_matrix(y, pred, labels=present), index=[sn[c] for c in present],
                      columns=[sn[c] for c in present])
    # error sample
    rank = np.argsort(-sc, axis=1)
    pos_true = np.array([int(np.flatnonzero(classes[rank[i]] == y[i])[0]) + 1 for i in range(len(y))])
    train_n = cases.loc[dev, "root_cause"].value_counts()
    text = cases.loc[test, "text"].fillna("").astype(str).to_numpy()
    df = Counter(w for t in cases["text"].fillna("").astype(str) for w in set(TOKEN.findall(t.lower())))
    wrong = np.flatnonzero(pred != y)
    pick = np.sort(rng.choice(wrong, min(N_ERRORS, len(wrong)), replace=False))
    err = []
    for i in pick:
        t = safe_text(text[i][:200], df)
        tags = []
        if pos_true[i] <= 3:
            tags.append(f"near miss (true cause ranked {pos_true[i]})")
        else:
            tags.append(f"far miss (true cause ranked {pos_true[i]})")
        if len(t.split()) <= 6 or any(g in t.lower()[:60] for g in GENERIC):
            tags.append("short or generic text")
        if train_n.get(y[i], 0) < 20:
            tags.append(f"rare cause ({train_n.get(y[i], 0)} training tickets)")
        if pred[i] == base[0]:
            tags.append("predicted the most common cause")
        if y[i] == "Unresolved / other" or pred[i] == "Unresolved / other":
            tags.append("'other' label involved")
        err.append({"#": len(err) + 1, "ticket text (masked, first 90 chars)": t[:90].replace("|", "/"),
                    "true cause": y[i], "predicted": pred[i], "heuristic tags (to confirm by hand)": "; ".join(tags)})
    err = pd.DataFrame(err)
    tag_counts = pd.Series([t.split(" (")[0] for e in err["heuristic tags (to confirm by hand)"]
                            for t in e.split("; ")]).value_counts()
    acc = float((pred == y).mean())
    return dict(ov=ov, pc=pc, cm=cm, err=err, tags=tag_counts, n=len(y), week=test_week, dev=dev_weeks,
                method=chosen["label"], acc=acc, wrong=len(wrong))


def issue_type_part(log, n_boot, rng):
    meta = json.loads((RESULTS / "issue_type.json").read_text()) if (RESULTS / "issue_type.json").exists() else {}
    train = pd.read_parquet(C.TRAINING_SET)
    pos = train[(train["label_hw"] == 1) & (train["source"] != "feedback")].reset_index(drop=True)
    y = pos["issue_type"].astype(str).to_numpy()
    folds, test = selection_folds(pos)
    best = meta.get("chosen") or "telemetry + profile, class_weight=None"
    feat, cw = IT.CANDIDATES[best]
    x = IT.matrix(pos, feat)
    _, tr, te = folds[-1]
    model = IT.build(feat, cw).fit(x[tr], y[tr])
    pred = model.predict(x[te])
    classes = np.array(sorted(set(y)))
    base = np.full(te.sum(), pd.Series(y[tr]).value_counts().index[0])
    log(f"  issue type (T28 head '{best}'): {int(te.sum())} {test} device-health tickets")
    sn = short_names(classes)
    cm = pd.DataFrame(confusion_matrix(y[te], pred, labels=classes), index=[sn[c] for c in classes],
                      columns=[sn[c] for c in classes])
    return dict(ov=overall(y[te], pred, base, classes, n_boot, rng), pc=per_class(y[te], pred, classes), cm=cm,
                n=int(te.sum()), week=test, best=best, adopted=meta.get("adopted"))


def write(rc, it):
    L = ["# B6 - Text classification evaluation (root cause, issue type)", "",
         "*Macro scores average the classes equally (rare classes count as much as common ones); micro scores pool "
         "all tickets (for one label per ticket, micro P = micro R = micro F1 = accuracy). 95% CIs: bootstrap over "
         f"tickets ({N_BOOT} resamples) for macro / micro; Wilson for per-class precision and recall. Baseline: "
         "always predict the most common class of the training weeks.*", "",
         f"## 1. Root cause from a new ticket (mode B: ticket text + telemetry when monitored), {rc['week']}", "",
         f"Method chosen by study 7: {rc['method']}. Memory = {'+'.join(rc['dev'])} tickets; {rc['n']:,} {rc['week']} "
         "tickets with a known root cause scored once. Same path as `root_cause.md` (top-k accuracy and McNemar "
         "tests are there).", "", EV._md(rc["ov"], index=False), "", "**Per class**", "",
         EV._md(rc["pc"], index=False), "", "**Confusion matrix** (rows = true cause, columns = predicted)", "",
         EV._md(rc["cm"]), "",
         "## 2. Issue type (5 classes)", "",
         "Issue types are derived from the ticket text by keyword rules (`labels.py`), so a text classifier for "
         "them would only relearn the rules (circular). The issue-type head evaluated here is the T28 telemetry "
         f"head ({it['best']}; adopted under ground rule 2: {it['adopted']}), trained on W35 + W36 device-health "
         f"tickets and scored once on {it['n']} {it['week']} tickets.", "", EV._md(it["ov"], index=False), "",
         "**Per class**", "", EV._md(it["pc"], index=False), "", "**Confusion matrix**", "", EV._md(it["cm"]), "",
         f"## 3. Error analysis: {len(rc['err'])} random misclassified root-cause tickets ({rc['week']})", "",
         f"{rc['wrong']:,} of {rc['n']:,} tickets are misclassified (accuracy {rc['acc']:.3f}). Tags are heuristic "
         "(rank of the true cause, text length / generic words, class size, 'other' label) and **need a human "
         "check**. Ticket text is masked: numbers, IDs, e-mails and every word used in fewer than "
         f"{MIN_DF} tickets (people, devices, stores) are replaced.", "",
         "Tag counts: " + ", ".join(f"{k} {v}" for k, v in rc["tags"].items()) + ".", "",
         EV._md(rc["err"], index=False), "",
         "## Reading", "",
         f"- Root cause: macro F1 {rc['ov'].set_index('metric').at['macro F1', 'model']} vs baseline "
         f"{rc['ov'].set_index('metric').at['macro F1', 'most-common-class baseline']}; micro F1 (accuracy) "
         f"{rc['ov'].set_index('metric').at['micro F1', 'model']}. Common causes are learned well; rare causes "
         "pull the macro score down.",
         f"- Issue type (telemetry head): macro F1 {it['ov'].set_index('metric').at['macro F1', 'model']} vs "
         f"baseline {it['ov'].set_index('metric').at['macro F1', 'most-common-class baseline']}; telemetry "
         "separates disk problems best and the other types poorly.", ""]
    (RESULTS / "text_eval.md").write_text("\n".join(L), encoding="utf-8")
    rc["err"].to_csv(RESULTS / "text_eval_errors.csv", index=False)


def run(log=print, n_boot=N_BOOT):
    RESULTS.mkdir(parents=True, exist_ok=True)
    log("[B6] text classification evaluation")
    rng = np.random.default_rng(C.RANDOM_STATE)
    rc = root_cause_part(log, n_boot, rng)
    it = issue_type_part(log, n_boot, rng)
    write(rc, it)
    log(f"  wrote {RESULTS.relative_to(C.ROOT)}/text_eval.md (+ text_eval_errors.csv)")


if __name__ == "__main__":
    run()
