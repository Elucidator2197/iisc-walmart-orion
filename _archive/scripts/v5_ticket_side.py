#!/usr/bin/env python3
"""v5 ticket side (run_all stage 13): retrain on W35-W39 tickets, score on W40-W41. Writes models/v5/ticket_side/
and reports/v5/ticket_side/ only.

  python3 scripts/v5_ticket_side.py [--run DIR]

Labels (each ticket-side model has its own; the PC-only v5 rules - store-device removal, physical-damage flag - apply
to the prediction model only):
  * text model, P(hardware root cause): the fix-based target of v4 (labels.resolution_target on the fix section:
    hardware replaced / repaired, reimage, disk cleanup, driver / patch update, restart = 1; software or access fix = 0;
    other fixes left out). Hardware work on store devices and on physically damaged PCs counts as hardware here.
  * likely fix: the fix category itself (labels.label_incidents resolution, 11 classes; Unresolved left out).
  * similar-ticket search: no label to train; scored by whether the top-3 past tickets had the same fix category.
  * duplicate groups: no label; text similarity >= 0.80, same assignment group and CI class, opened within 3 days;
    scored by recall of ServiceNow parent-incident pairs.
Inputs are ticket title + description only (labels.model_text); work notes and close notes never enter a model.
"""

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.neighbors import NearestNeighbors

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402
from orion_ew.data import store as ST  # noqa: E402
from orion_ew.evaluation import evaluation as EV  # noqa: E402
from orion_ew.labels import labels as L  # noqa: E402
from orion_ew.models import estimators as E  # noqa: E402
from orion_ew.selection import splits as SP  # noqa: E402

OUT = SP.outputs()
MODELS, REPORTS = OUT["models"] / "ticket_side", OUT["reports"] / "ticket_side"
SEED = 42


def text_cfg():
    t = json.loads(OUT["tuned_params"].read_text()) if OUT["tuned_params"].exists() else {}
    return t.get("text_model", C.TEXT_MODEL_CFG), t.get("root_cause", {}).get("mode_b", {}).get("params", {"C": 3})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default=str(ROOT / "runs" / f"{date.today():%Y-%m-%d}_ticket_side"))
    ap.add_argument("--dev", action="store_true", help="development check: train W35-W38, score W39 (never the test weeks)")
    args = ap.parse_args()
    run = Path(args.run)
    global MODELS, REPORTS
    if args.dev:
        MODELS, REPORTS = run / "dev_models", run / "dev_reports"
    run.mkdir(parents=True, exist_ok=True)
    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    t = ST.tickets_v5(labels="v4")          # the ticket side keeps every ticket's own text and fix category
    cut = SP.label_cutoff() + pd.Timedelta(days=1)
    t0, t1 = pd.Timestamp(SP.P["test_days"]["first"]), pd.Timestamp(SP.P["test_days"]["last"]) + pd.Timedelta(days=1)
    if args.dev:
        cut, t0, t1 = pd.Timestamp("2026-09-21"), pd.Timestamp("2026-09-21"), SP.label_cutoff() + pd.Timedelta(days=1)
    tr = t[t["opened_at"] < cut].reset_index(drop=True)
    te = t[(t["opened_at"] >= t0) & (t["opened_at"] < t1)].reset_index(drop=True)
    res = {"train": f"tickets opened up to {SP.label_cutoff().date()} (W35-W39)", "score": "tickets opened 28 Sep - 11 Oct "
           "(W40-W41)", "labels": {
               "text_model": "fix-based hardware root cause (resolution_target: hardware fix = 1, software / access fix = 0); "
                             "store-device and physical-damage hardware work count as hardware",
               "likely_fix": "fix category (resolution, Unresolved left out)",
               "similar_tickets": "no training label; scored on same fix category of the top 3",
               "duplicate_groups": "no label; scored on ServiceNow parent-incident pairs"}}
    # 1. text model
    cfg, lr_b = text_cfg()
    ytr, yte = tr["resolution"].map(L.resolution_target), te["resolution"].map(L.resolution_target)
    a, b = tr[ytr >= 0], te[yte >= 0]
    m = E.build_text(cfg).fit(L.model_text(a).values, ytr[ytr >= 0].to_numpy())
    s = m.predict_proba(L.model_text(b).values)[:, 1]
    auc = EV.auc_with_ci(yte[yte >= 0].to_numpy(), s, n_boot=500)
    joblib.dump({"pipeline": m, "config": cfg, "trained_on": res["train"]}, MODELS / "text_model.joblib", compress=3)
    res["text_model"] = {"config": cfg, "train_tickets": int(len(a)), "train_hardware": int(ytr[ytr >= 0].sum()),
                         "score_tickets": int(len(b)), "roc_auc": auc["value"], "ci": [auc["ci_low"], auc["ci_high"]]}
    print("text model", res["text_model"], flush=True)
    # 2. likely fix (fix category from the ticket text)
    keep_tr = tr["resolution"] != "Unresolved / other"
    keep_te = te["resolution"] != "Unresolved / other"
    a, b = tr[keep_tr], te[keep_te]
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=50000, sublinear_tf=True)
    xa = vec.fit_transform(L.model_text(a).values)
    xb = vec.transform(L.model_text(b).values)
    clf = LogisticRegression(C=lr_b.get("C", 3), class_weight=lr_b.get("class_weight", "balanced"), max_iter=2000)
    clf.fit(xa, a["resolution"])
    proba = clf.predict_proba(xb)
    pred = clf.classes_[proba.argmax(1)]
    top3 = clf.classes_[np.argsort(-proba, 1)[:, :3]]
    common = a["resolution"].value_counts().idxmax()
    common3 = list(a["resolution"].value_counts().index[:3])
    yb = b["resolution"].to_numpy()
    res["likely_fix"] = {"classes": int(len(clf.classes_)), "train_tickets": int(len(a)), "score_tickets": int(len(b)),
                         "macro_f1": float(f1_score(yb, pred, average="macro")),
                         "top1_accuracy": float((pred == yb).mean()),
                         "top3_accuracy": float(np.mean([y in r for y, r in zip(yb, top3)])),
                         "baseline_most_common_fix": common,
                         "baseline_top1_accuracy": float((yb == common).mean()),
                         "baseline_top3_accuracy": float(np.isin(yb, common3).mean()),
                         "baseline_macro_f1": float(f1_score(yb, np.full(len(yb), common), average="macro"))}
    joblib.dump({"vectorizer": vec, "classifier": clf}, MODELS / "likely_fix.joblib", compress=3)
    print("likely fix", {k: v for k, v in res["likely_fix"].items() if k != "classes"}, flush=True)
    # 3. similar-ticket search (fixed tickets only), on a sample of W40-W41 tickets
    rng = np.random.default_rng(SEED)
    q = b.iloc[rng.choice(len(b), size=min(5000, len(b)), replace=False)]
    nn = NearestNeighbors(n_neighbors=3, metric="cosine").fit(xa)
    _, idx = nn.kneighbors(vec.transform(L.model_text(q).values))
    same = (a["resolution"].to_numpy()[idx] == q["resolution"].to_numpy()[:, None])
    prior = a["resolution"].value_counts(normalize=True)
    res["similar_tickets"] = {"queries": int(len(q)), "precision_at_3": float(same.mean()), "hit_at_3": float(same.any(1).mean()),
                              "random_precision": float((q["resolution"].map(prior)).mean())}
    print("similar tickets", res["similar_tickets"], flush=True)
    # 4. duplicate groups on W40-W41 (text >= 0.80, same group and CI class, within 3 days)
    raw = pd.concat([pd.read_parquet(f, columns=["number", "parent_incident", "u_ci_class_name"])
                     for f in sorted(C.TICKETS_STORE.glob("*.parquet"))])
    te2 = te.merge(raw, on="number", how="left", suffixes=("", "_r"))
    xt = TfidfVectorizer(min_df=2, max_features=50000, sublinear_tf=True).fit_transform(L.model_text(te2).values)
    nn2 = NearestNeighbors(n_neighbors=6, metric="cosine").fit(xt)
    dist, nb = nn2.kneighbors(xt)
    grp = te2["assignment_group"].fillna("").to_numpy()
    ci = te2["u_ci_class_name"].fillna("").to_numpy()
    day = te2["opened_at"].to_numpy()
    pairs = set()
    for i in range(len(te2)):
        for d, j in zip(dist[i][1:], nb[i][1:]):
            if 1 - d >= 0.80 and grp[i] == grp[j] and ci[i] == ci[j] and abs((day[i] - day[j]) / np.timedelta64(1, "D")) <= 3:
                pairs.add((min(i, j), max(i, j)))
    num = te2["number"].astype(str).to_numpy()
    pos = {n: i for i, n in enumerate(num)}
    parent = [(pos[c], pos[p]) for c, p in zip(num, te2["parent_incident"].fillna("").astype(str)) if p in pos]
    found = sum((min(a_, b_), max(a_, b_)) in pairs for a_, b_ in parent)
    res["duplicate_groups"] = {"tickets": int(len(te2)), "pairs_found": int(len(pairs)),
                               "tickets_in_a_pair": int(len({i for p in pairs for i in p})),
                               "parent_pairs": int(len(parent)), "parent_pairs_recalled": int(found),
                               "note": "nearest 5 neighbours per ticket checked (approximation of all pairs)"}
    print("duplicate groups", res["duplicate_groups"], flush=True)
    (REPORTS / "results.json").write_text(json.dumps(res, indent=1, default=str))
    (run / "ticket_side.json").write_text(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
