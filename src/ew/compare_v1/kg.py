"""Part 1 of compare_v1: the knowledge-graph methods.

Algorithms and grids (searched: a random search of 8 settings, the same seed for every algorithm; a grid smaller than 8 is used whole):
  B1 issue popularity                    no setting
  B2 issue + hardware model              minimum count {5, 10, 20}
  B3 the PC's own last fix / team        look-back {90 days, all}
  PR redesigned personalised PageRank    alpha {0.15, 0.3, 0.5}, half-life {none, 30, 90 days}, seed weight on the PC's own past tickets {1, 3, 5}, seed weight on the hardware model {1, 3}
  LTR learned ranker (LightGBM LambdaRank on the B1, B2, B3 and PageRank scores)  num_leaves {15, 31}, learning_rate {0.05, 0.1}, min_data_in_leaf {20, 50}
Targets: the fix types of step 19e without the generic types, and the support team. A setting is chosen PER TARGET by the training weeks only: queries = the training-block tickets with a known label (their first
issue, the alert Saturday of their window), each answered from the tickets resolved BEFORE that Saturday; the five folds are the frame's folds by week (two weeks each); score = tickets whose actual label is in the
method's top 3, summed over the folds. The learned ranker is fitted on the queries of the other four folds. Validation (W32-W36) is scored once for every setting and saved ("not used for choosing").
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew import algos
from ew.compare_v1 import kgw as KW
from ew.compare_v1 import search as SR
from ew.compare_v1 import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import tickets as TK
from ew.kg import evaluate as EV
from ew.kg import query as QU
from ew.kg_v2 import evaluate as E2

GRIDS: Dict[str, Dict[str, List[Any]]] = {
    "B1": {},
    "B2": {"min_tickets": [5, 10, 20]},
    "B3": {"lookback_days": [90, None]},
    "PR": {"alpha": [0.15, 0.3, 0.5], "half_life": [None, 30, 90], "w_hist": [1, 3, 5], "w_model": [1, 3]},
    "LTR": {"num_leaves": [15, 31], "learning_rate": [0.05, 0.1], "min_data_in_leaf": [20, 50]},
}
NAMES = {"B1": "B1 issue popularity", "B2": "B2 issue + hardware model", "B3": "B3 the PC's own last fix / team", "PR": "PR redesigned PageRank", "LTR": "LTR learned ranker (LambdaRank)"}
ORDER = ["B1", "B2", "B3", "PR", "LTR"]
KINDS = KW.KINDS
KIND_NAME = {"fixtype": "fix types (41, generic types dropped)", "team": "support team"}


def settings_of(method: str) -> List[Dict[str, Any]]:
    if method == "B1":
        return [{}]
    return SR.sample_settings(GRIDS[method])


def skey(method: str, setting: Dict[str, Any]) -> str:
    return "default" if not setting else SR.tag(setting)


def sdir(*a):
    return S.sub("kg", *a)


class Prep:
    """The world and the query sets (training and validation)."""

    def __init__(self, log=S.log, world=None):
        self.log = log
        t0 = time.time()
        self.w = world or KW.World(log)
        ctx = self.w.ctx
        base = self.w.base
        # training queries: the training-block tickets, first issue, alert Saturday of the window
        P = FS.load_population()
        order = TK.train_order(P)
        tt = TK.block_tickets(P, "train", order).reset_index(drop=True)
        tt = tt[tt["pc"].isin(base.pc_ix)].reset_index(drop=True)
        trow = ctx.row_of_tk.reindex(tt["tk"].to_numpy()).to_numpy()
        self.train = pd.DataFrame({"pc": tt["pc"].to_numpy(), "issue": tt["prim"].to_numpy().astype(int), "day": pd.to_datetime(tt["sat"]).to_numpy(), "wk": tt["wk"].to_numpy().astype(int)})
        for kind in KINDS:
            tg = self.w.target[kind]
            lab = np.array([tg.labels[int(r)] if r == r else None for r in trow], dtype=object)
            pos = {c: j for j, c in enumerate(tg.classes)}
            self.train[f"true_{kind}"] = np.array([pos.get(x, -1) if x is not None else -2 for x in lab])
        self.train_q = self.train[["pc", "issue", "day"]].drop_duplicates().reset_index(drop=True)
        self.train_qk = self.train.merge(self.train_q.reset_index().rename(columns={"index": "qk"}), on=["pc", "issue", "day"], how="left")["qk"].to_numpy().astype(int)
        folds = FS.fv()["oof_folds"]
        self.fold_of_week = {w_: k for k, ws in enumerate(folds.values()) for w_ in ws}
        self.train["fold"] = self.train["wk"].map(self.fold_of_week)
        # validation: every (ticket, issue) pair of the validation world and the alert queries of the fleet lists
        targets = {k: self.w.target[k] for k in KINDS}
        pairs = E2.all_pairs(ctx)
        pairs = pairs[pairs["pc"].isin(base.pc_ix)].reset_index(drop=True)
        self.pairs = E2.add_truth(ctx, pairs, targets)
        self.info = EV.alert_runs(ctx, log)
        aq = E2.alert_queries(ctx, self.info)
        self.aq = aq[aq["pc"].isin(base.pc_ix)].reset_index(drop=True)
        Q = pd.concat([self.pairs[["pc", "issue", "day"]], self.aq[["pc", "issue", "day"]]]).drop_duplicates().reset_index(drop=True)
        self.val_q = Q
        qi = Q.reset_index().rename(columns={"index": "qk"})
        self.val_qk = self.pairs.merge(qi, on=["pc", "issue", "day"], how="left")["qk"].to_numpy().astype(int)
        self.val_qa = self.aq.merge(qi, on=["pc", "issue", "day"], how="left")["qk"].to_numpy().astype(int)
        log(f"KG queries: training {len(self.train):,} tickets ({len(self.train_q):,} distinct queries), validation {len(self.pairs):,} pairs + {len(self.aq):,} alert queries ({len(Q):,} distinct); "
            f"known labels in training: fix types {int((self.train['true_fixtype'] > -2).sum()):,}, team {int((self.train['true_team'] > -2).sum()):,}; prepared in {time.time() - t0:.0f} s")

    def train_hits(self, kind: str, scores: np.ndarray) -> np.ndarray:
        """Per training ticket: label in the top 3 (False where the label is unknown)."""
        true = self.train[f"true_{kind}"].to_numpy()
        h = E2.hit_arrays(scores[self.train_qk], true)
        return h["h3"]

    def fold_counts(self, kind: str, scores: np.ndarray) -> List[int]:
        h = self.train_hits(kind, scores)
        f = self.train["fold"].to_numpy()
        return [int(h[f == k].sum()) for k in range(5)]


def val_summary(P: Prep, kind: str, scores: np.ndarray) -> Dict[str, Any]:
    sel = (P.pairs["issue"] == P.pairs["prim"]).to_numpy() & P.pairs[f"known_{kind}"].to_numpy()
    true = P.pairs[f"true_{kind}"].to_numpy()[sel]
    h = E2.hit_arrays(scores[P.val_qk[sel]], true)
    return {"tickets": int(sel.sum()), "hit_at_1": float(h["h1"].mean()), "hit_at_3": float(h["h3"].mean()), "mrr": float(h["rr"].mean()), "named_in_top3": int(h["h3"].sum())}


def run_method(P: Prep, method: str, log=S.log) -> None:
    """Scores for every setting and target on the training and the validation queries; the cross-validation counts; the validation summaries. Everything is saved at once per (setting, target)."""
    store = SR.Store("kg", method)
    for si, setting in enumerate(settings_of(method)):
        key = skey(method, setting)
        for kind in KINDS:
            k2 = f"{si}_{key}_{kind}"
            if store.has(k2):
                continue
            t0 = time.time()
            if method == "LTR":
                continue
            sT = P.w.score(method, setting, kind, P.train_q)
            sV = P.w.score(method, setting, kind, P.val_q)
            secs = time.time() - t0
            np.save(sdir("scores") / f"{method}_{si}_{kind}_T.npy", sT)
            np.save(sdir("scores") / f"{method}_{si}_{kind}_V.npy", sV)
            folds = P.fold_counts(kind, sT)
            rec = {"method": method, "setting_index": si, "setting": setting, "kind": kind, "fold_top3_tickets": folds, "cv_top3_tickets": int(sum(folds)), "cv_tickets_with_a_label": int((P.train[f"true_{kind}"] > -2).sum()),
                   "validation_not_used_for_choosing": val_summary(P, kind, sV), "seconds": secs}
            store.put(k2, rec)
            log(f"  {method} setting {si} {key} [{kind}]: cv top-3 {rec['cv_top3_tickets']} of {rec['cv_tickets_with_a_label']}; validation hit@3 {rec['validation_not_used_for_choosing']['hit_at_3']:.3f} ({secs:.0f} s)")


def chosen(method: str, kind: str) -> Dict[str, Any]:
    store = SR.Store("kg", method)
    recs = [store.get(f.stem) for f in sorted(store.dir.glob(f"*_{kind}.json"))]
    best = max(recs, key=lambda r: (r["cv_top3_tickets"], -r["setting_index"]))
    return best


# ------------------------------------------------------------------------------------------------ the learned ranker
def features(P: Prep, kind: str, sB1: np.ndarray, sB2: np.ndarray, sB3: np.ndarray, sPR: np.ndarray, issue: np.ndarray) -> np.ndarray:
    """[queries, labels, features]: shares and ranks of B1, B2, PageRank, the B3 own-last flag, the issue."""
    def share(s):
        s = np.maximum(s, 0)
        return s / np.maximum(s.sum(1, keepdims=True), 1e-12)

    def rank(s):
        return np.argsort(np.argsort(-s, axis=1, kind="stable"), axis=1).astype(np.float32)
    f_b3 = (sB3 >= 5e5).astype(np.float32)
    n, L = sB1.shape
    X = np.stack([share(sB1), share(np.where(sB2 >= 5e5, sB2 - 1e6, sB2)), f_b3, share(sPR), rank(sB1), rank(sB2), rank(sPR), np.repeat(issue[:, None].astype(np.float32), L, 1), np.repeat(f_b3.sum(1, keepdims=True), L, 1)], axis=2)
    return X.astype(np.float32)


def run_ltr(P: Prep, log=S.log) -> None:
    store = SR.Store("kg", "LTR")
    for kind in KINDS:
        cB2, cB3, cPR = chosen("B2", kind), chosen("B3", kind), chosen("PR", kind)
        ld = lambda m, rec, part: np.load(sdir("scores") / f"{m}_{rec['setting_index']}_{kind}_{part}.npy")
        sB1 = (np.load(sdir("scores") / f"B1_0_{kind}_T.npy"), np.load(sdir("scores") / f"B1_0_{kind}_V.npy"))
        FT = features(P, kind, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), ld("PR", cPR, "T"), P.train_q["issue"].to_numpy())
        FV = features(P, kind, sB1[1], ld("B2", cB2, "V"), ld("B3", cB3, "V"), ld("PR", cPR, "V"), P.val_q["issue"].to_numpy())
        true = P.train[f"true_{kind}"].to_numpy()
        L = FT.shape[1]
        folds = P.train["fold"].to_numpy()
        # one training example per training ticket (queries shared by several tickets are repeated: that is what the ticket counts say)
        for si, setting in enumerate(settings_of("LTR")):
            key = skey("LTR", setting)
            k2 = f"{si}_{key}_{kind}"
            if store.has(k2):
                continue
            t0 = time.time()
            counts = []
            known = true >= 0
            for k in range(5):
                tr = np.flatnonzero(known & (folds != k))
                te = np.flatnonzero(known & (folds == k))
                X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
                y = np.zeros((len(tr), L), dtype=int)
                y[np.arange(len(tr)), true[tr]] = 1
                m = algos.build("kg", "lambdarank", {**{kk: setting[kk] for kk in setting}}, S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
                sc = m.score(FT[P.train_qk[te]].reshape(-1, FT.shape[2])).reshape(len(te), L)
                h = E2.hit_arrays(sc, true[te])
                counts.append(int(h["h3"].sum()))
            tr = np.flatnonzero(known)
            X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
            y = np.zeros((len(tr), L), dtype=int)
            y[np.arange(len(tr)), true[tr]] = 1
            t1 = time.time()
            m = algos.build("kg", "lambdarank", dict(setting), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
            fit_s = time.time() - t1
            sV = m.score(FV.reshape(-1, FV.shape[2])).reshape(FV.shape[0], L).astype(np.float32)
            sT = np.zeros((FT.shape[0], L), dtype=np.float32)
            np.save(sdir("scores") / f"LTR_{si}_{kind}_V.npy", sV)
            rec = {"method": "LTR", "setting_index": si, "setting": setting, "kind": kind, "fold_top3_tickets": counts, "cv_top3_tickets": int(sum(counts)), "cv_tickets_with_a_label": int(known.sum()),
                   "validation_not_used_for_choosing": val_summary(P, kind, sV), "seconds": time.time() - t0, "final_fit_seconds": fit_s, "based_on": {"B2": cB2["setting"], "B3": cB3["setting"], "PR": cPR["setting"]}}
            store.put(k2, rec)
            log(f"  LTR setting {si} {key} [{kind}]: cv top-3 {rec['cv_top3_tickets']} of {rec['cv_tickets_with_a_label']}; validation hit@3 {rec['validation_not_used_for_choosing']['hit_at_3']:.3f} ({rec['seconds']:.0f} s)")


def chosen_scores(P: Prep, method: str, kind: str) -> np.ndarray:
    rec = chosen(method, kind)
    return np.load(sdir("scores") / f"{method}_{rec['setting_index']}_{kind}_V.npy")


# ------------------------------------------------------------------------------------------------ the built choice (kg_v2 G1 on the same queries)
def built_scores(P: Prep, kind: str) -> np.ndarray:
    z = np.load(paths_v2() / "scores.npz")
    q2 = pd.read_parquet(paths_v2() / "queries.parquet")
    m = P.val_q.merge(q2.reset_index().rename(columns={"index": "q2"}), on=["pc", "issue", "day"], how="left")["q2"]
    ok = m.notna().to_numpy()
    out = np.full((len(P.val_q), len(P.w.target[kind].classes)), np.nan, dtype=np.float32)
    if kind == "fixtype":
        from ew.kg_v2 import targets as TG2
        c50 = TG2.build(P.w.D)["fixtype"].classes
        cols = [c50.index(c) for c in P.w.target["fixtype"].classes]
        src = z["fixtype__G1"][:, cols]
    else:
        src = z["team__G1"]
    out[ok] = src[m[ok].astype(int).to_numpy()]
    out[~ok] = 0
    return out


def paths_v2():
    from ew.core import paths
    return paths.get_results_dir("kg_v2") / "eval"


def write_reference(P: Prep) -> None:
    """The validation pairs with their true labels and the built KG's scores, for the right-fix columns of the classifier and detector parts (results/compare_v1/kg/reference.npz)."""
    np.savez(sdir() / "reference.npz", pair_ticket=P.pairs["ticket"].to_numpy(), pair_issue=P.pairs["issue"].to_numpy(), pair_qk=P.val_qk, pair_true_fixtype=P.pairs["true_fixtype"].to_numpy(),
             pair_true_team=P.pairs["true_team"].to_numpy(), built_fixtype=built_scores(P, "fixtype"), built_team=built_scores(P, "team"))


def run(log=S.log) -> None:
    t0 = time.time()
    S.check_disk("kg part")
    P = Prep(log)
    log(f"KG part: B1 1, B2 3, B3 2, PR {len(settings_of('PR'))}, LTR {len(settings_of('LTR'))} settings x 2 targets; estimate about 1.5 h, 0.3 GB of disk; free disk {S.free_gb():.1f} GB")
    for m in ("B1", "B2", "B3", "PR"):
        run_method(P, m, log)
    run_ltr(P, log)
    write_reference(P)
    log(f"KG tuning done in {time.time() - t0:.0f} s")
