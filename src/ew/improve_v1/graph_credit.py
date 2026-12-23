"""Item 2 of step 22: does the graph add anything? The step-21 learned ranker (LightGBM LambdaRank on the B1, B2, B3 and PageRank scores) refitted WITHOUT the PageRank score (same setting per target,
same training queries, same folds, same seed), against the ranker with it: hit@1, hit@3, MRR given the true issue (fix types and team), end-to-end tickets and hours (direct A4 and mixed F3: named in the top 3
AND the actual label in the ranker's top 3), all paired (1,000 resamples of PCs). Also B3 and PageRank alone for reference."""

from __future__ import annotations

import time
from typing import Dict, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kg as K
from ew.compare_v1 import kg_eval as KE
from ew.improve_v1 import reg
from ew.improve_v1 import settings as S
from ew.kg_v2 import evaluate as E2

NO_PR = [0, 1, 2, 4, 5, 7, 8]            # feature columns kept: drop share(PR) = 3 and rank(PR) = 6 (see K.features)
METHODS = ["B3", "PR", "LTR", "LTRNOPR", "BUILT"]


def refit(P: K.Prep, kind: str, log=S.log) -> Tuple[np.ndarray, Dict]:
    rec = K.chosen("LTR", kind)
    setting = rec["setting"]
    cB2, cB3, cPR = K.chosen("B2", kind), K.chosen("B3", kind), K.chosen("PR", kind)
    ld = lambda m, r, part: np.load(K.sdir("scores") / f"{m}_{r['setting_index']}_{kind}_{part}.npy")
    sB1 = (np.load(K.sdir("scores") / f"B1_0_{kind}_T.npy"), np.load(K.sdir("scores") / f"B1_0_{kind}_V.npy"))
    FT = K.features(P, kind, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), ld("PR", cPR, "T"), P.train_q["issue"].to_numpy())[:, :, NO_PR]
    FV = K.features(P, kind, sB1[1], ld("B2", cB2, "V"), ld("B3", cB3, "V"), ld("PR", cPR, "V"), P.val_q["issue"].to_numpy())[:, :, NO_PR]
    true = P.train[f"true_{kind}"].to_numpy()
    L = FT.shape[1]
    folds = P.train["fold"].to_numpy()
    known = true >= 0
    counts = []
    for k in range(5):
        tr, te = np.flatnonzero(known & (folds != k)), np.flatnonzero(known & (folds == k))
        X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
        y = np.zeros((len(tr), L), dtype=int)
        y[np.arange(len(tr)), true[tr]] = 1
        m = algos.build("kg", "lambdarank", dict(setting), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
        sc = m.score(FT[P.train_qk[te]].reshape(-1, FT.shape[2])).reshape(len(te), L)
        counts.append(int(E2.hit_arrays(sc, true[te])["h3"].sum()))
    tr = np.flatnonzero(known)
    X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
    y = np.zeros((len(tr), L), dtype=int)
    y[np.arange(len(tr)), true[tr]] = 1
    t1 = time.time()
    m = algos.build("kg", "lambdarank", dict(setting), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
    sV = m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)
    info = {"kind": kind, "setting": setting, "features_kept": "B1 share, B2 share, B3 own-last flag, B1 rank, B2 rank, issue, number of B3 flags (PageRank share and rank dropped)",
            "cv_top3_tickets_without_pagerank": int(sum(counts)), "cv_top3_tickets_with_pagerank": int(rec["cv_top3_tickets"]), "cv_tickets_with_a_label": int(known.sum()), "fit_seconds": time.time() - t1}
    log(f"  ranker without PageRank [{kind}] {setting}: cv top-3 {sum(counts)} (with PageRank {rec['cv_top3_tickets']}) of {int(known.sum())}")
    return sV, info


def run(log=S.log) -> None:
    S.check_disk("graph credit")
    od = S.report_dir()
    if (od / "graph_credit_summary.csv").exists():
        log("graph credit: saved, skipped")
        return
    t0 = time.time()
    log(f"graph credit: ranker refit without the PageRank score for 2 targets (6 fits each) + paired tables; estimate about 10 min, 0.1 GB of disk; free disk {S.free_gb():.1f} GB")
    P = K.Prep(log)
    scores, infos = {}, []
    for kind in K.KINDS:
        sV, info = refit(P, kind, log)
        np.save(S.sub("kg") / f"LTRNOPR_{kind}_V.npy", sV)
        infos.append(info)
        scores[(kind, "LTRNOPR")] = sV
        for m in ("B3", "PR", "LTR"):
            scores[(kind, m)] = K.chosen_scores(P, m, kind)
        scores[(kind, "BUILT")] = K.built_scores(P, kind)
    KE.METHODS = METHODS
    a, ap = KE.given_true_issue(P, scores)
    b, bp = KE.end_to_end(P, scores)
    keep = lambda d, cols: d[(d["a"].isin(["LTR", "LTRNOPR"])) & (d["b"].isin(["LTR", "LTRNOPR"]))] if "a" in d else d
    a = a[a["issue"] == "TOTAL"]
    a.to_csv(od / "graph_credit_given_true_issue.csv", index=False)
    ap[(ap["a"].isin(["LTR", "LTRNOPR", "PR"])) & (ap["b"].isin(["LTR", "LTRNOPR", "B3"]))].to_csv(od / "graph_credit_given_true_issue_paired.csv", index=False)
    b.to_csv(od / "graph_credit_end_to_end.csv", index=False)
    bp[(bp["a"].isin(["LTR", "LTRNOPR", "PR"])) & (bp["b"].isin(["LTR", "LTRNOPR", "B3"]))].to_csv(od / "graph_credit_end_to_end_paired.csv", index=False)
    pd.DataFrame(infos).to_csv(od / "graph_credit_summary.csv", index=False)
    e = b[(b["architecture"] == "direct") & (b["algorithm"] == "LTRNOPR")]
    for kind in K.KINDS:
        r = e[e["target"] == kind].iloc[0]
        reg.register(f"improve_v1_graph_credit_{kind}", {"parts": {"kg": "lambdarank without the PageRank score"}, "variant": {"target": kind, "ranker": "LTR - PageRank feature"}},
                     {"scorable_tickets": float(r["scorable_tickets_with_a_known_label"]), "top3_tickets": float(r["top3_tickets"]), "top3_hours": float(r["top3_hours"]), "right_fix_top3": float(r["right3_top3_tickets"]),
                      "right_fix_top1": float(r["right3_top1_tickets"])})
    log(f"graph credit done in {time.time() - t0:.0f} s")
