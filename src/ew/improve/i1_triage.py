"""I1 triage at ticket time (switch I1; a separate stage after early warning, it does not change the alert lists). When a ticket is opened, predict its support team and its fix type from what is known AT OPENING only
(see ew.improve.i1_data for the inputs and for what is left out). Three models per target, chosen on the TRAINING weeks (5 folds by week over W22-W31; every fold fits on all other labelled tickets opened up to W31 and resolved
before the first alert day, 8 Aug):
  text_tfidf_lr   TF-IDF (1-2 word grams) + logistic regression (SGD, log loss) on the opening text
  text_minilm_lr  MiniLM sentence vectors of the opening text + multinomial logistic regression
  stack_lgbm      LightGBM LambdaRank over the 25 best candidate labels of the two text models, with the text scores, the label's share in training, the PC's own last label, the label's share for the PC's hardware model,
                  the readings of the 7 days before opening, the PC's recent tickets and, for the 8-issue tickets, the step-21 learned ranker's score (out-of-fold in training)
Reported on the validation tickets (opened W32-W36): hit@1 and hit@3 of team and fix type for the 8-issue tickets (the set of the step-21 numbers) and for all P tickets, per issue, and the hours of the tickets routed right first time."""

from __future__ import annotations

import json
import time
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ew.improve import i1_data as DA
from ew.improve import settings as S
from ew.improve.base import ImprovementBase, State

FIRST_ALERT = pd.Timestamp("2026-08-08")
FOLD_WEEKS = [[22, 23], [24, 25], [26, 27], [28, 29], [30, 31]]
NCAND = 25
KINDS = ["team", "fix"]
IDX = {"team": "team_idx", "fix": "fix_idx"}


def ranks(s: np.ndarray) -> np.ndarray:
    return np.argsort(np.argsort(-s, axis=1, kind="stable"), axis=1)


def hit_rates(scores: np.ndarray, true: np.ndarray) -> Dict[str, np.ndarray]:
    ok = true >= 0
    r = ranks(scores)
    rt = r[np.arange(len(true)), np.where(ok, true, 0)]
    return {"h1": ok & (rt == 0), "h3": ok & (rt < 3), "rr": np.where(ok, 1.0 / (rt + 1), 0.0)}


class Data:
    def __init__(self, log=S.log):
        self.tk, self.emb, self.w = DA.build(log)
        tk = self.tk
        n = len(tk)
        self.n = n
        self.classes = {"team": list(self.w.target["team"].classes), "fix": list(self.w.target["fixtype"].classes)}
        self.y = {k: tk[IDX[k]].to_numpy(int) for k in KINDS}
        op = tk["open_wk"].to_numpy(int)
        self.wk = op
        self.is8 = tk["any_target"].to_numpy(bool)
        resolved = pd.to_datetime(tk["resolved"])
        self.train_ok = {k: (op <= 31) & (resolved < FIRST_ALERT).to_numpy() & (self.y[k] >= 0) for k in KINDS}
        self.val_ok = {k: (op >= 32) & (op <= 36) & (self.y[k] >= 0) for k in KINDS}
        self.texts: Optional[List[str]] = None
        self._X = None

    def tfidf(self):
        if self._X is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            texts = DA.read_open_texts(list(self.tk["tk"]))
            tr = (self.wk <= 31)
            v = TfidfVectorizer(ngram_range=(1, 2), min_df=5, max_features=150000, sublinear_tf=True, lowercase=True, dtype=np.float32)
            v.fit([t for t, m in zip(texts, tr) if m])
            self._X = v.transform(texts).tocsr()
            del texts
        return self._X


def scores_a(X, y, tr_idx, ev_idx, ncls: int) -> np.ndarray:
    from sklearn.linear_model import SGDClassifier
    present = np.unique(y[tr_idx])
    m = SGDClassifier(loss="log_loss", alpha=1e-5, max_iter=12, tol=None, random_state=0, n_jobs=-1, average=False)
    m.fit(X[tr_idx], y[tr_idx])
    out = np.full((len(ev_idx), ncls), -20.0, dtype=np.float32)
    out[:, m.classes_] = m.decision_function(X[ev_idx]).reshape(len(ev_idx), -1) if len(m.classes_) > 2 else np.column_stack([-m.decision_function(X[ev_idx]), m.decision_function(X[ev_idx])])
    return out


def scores_b(E, y, tr_idx, ev_idx, ncls: int) -> np.ndarray:
    from sklearn.linear_model import LogisticRegression
    m = LogisticRegression(C=10.0, max_iter=120, solver="lbfgs")
    m.fit(E[tr_idx], y[tr_idx])
    out = np.full((len(ev_idx), ncls), -20.0, dtype=np.float32)
    out[:, m.classes_] = m.decision_function(E[ev_idx]).astype(np.float32)
    return out


def text_scores(D: Data, kind: str, log=S.log) -> Dict[str, np.ndarray]:
    """Out-of-fold scores for the labelled tickets of W22-W31 and full-fit scores for the labelled validation tickets, models a and b. Saved."""
    p = DA.d1() / f"textscores_{kind}.npz"
    if p.exists():
        z = np.load(p)
        return {k: z[k] for k in z.files}
    t0 = time.time()
    ncls = len(D.classes[kind])
    y = D.y[kind]
    X, E = D.tfidf(), D.emb
    oof_idx = np.flatnonzero(D.train_ok[kind] & (D.wk >= 22))
    val_idx = np.flatnonzero(D.val_ok[kind])
    out = {"oof_idx": oof_idx, "val_idx": val_idx}
    for name, fn, M in (("a", scores_a, X), ("b", scores_b, E)):
        oof = np.zeros((len(oof_idx), ncls), dtype=np.float32)
        for weeks in FOLD_WEEKS:
            held = np.isin(D.wk[oof_idx], weeks)
            tr = np.flatnonzero(D.train_ok[kind] & ~np.isin(D.wk, weeks))
            oof[held] = fn(M, y, tr, oof_idx[held], ncls)
            log(f"  I1 {kind} model {name}: fold W{weeks[0]}-W{weeks[1]} done ({time.time() - t0:.0f} s)")
        out[f"oof_{name}"] = oof
        tr = np.flatnonzero(D.train_ok[kind])
        out[f"val_{name}"] = fn(M, y, tr, val_idx, ncls)
        log(f"  I1 {kind} model {name}: full fit done ({time.time() - t0:.0f} s)")
    np.savez_compressed(p, **out)
    return out


# ------------------------------------------------------------------------------------------------ the step-21 ranker's scores at ticket level
def ltr_scores(D: Data, kind: str, log=S.log) -> Dict[str, np.ndarray]:
    """Learned-ranker scores (step 21, with PageRank) per 8-issue ticket: out-of-fold for the training tickets (fit on the other four folds), the saved scores for the validation tickets. {tk, score}."""
    p = DA.d1() / f"ltr_{kind}.npz"
    if p.exists():
        z = np.load(p, allow_pickle=True)
        return {k: z[k] for k in z.files}
    from ew import algos
    from ew.compare_v1 import kg as K
    from ew.frame_v3b import settings as FS
    from ew.frame_v3b import tickets as TK
    ak = "fixtype" if kind == "fix" else "team"
    P = K.Prep(lambda m: None, world=D.w)
    order = TK.train_order(FS.load_population())
    tt = TK.block_tickets(FS.load_population(), "train", order).reset_index(drop=True)
    tt = tt[tt["pc"].isin(P.w.base.pc_ix)].reset_index(drop=True)
    assert len(tt) == len(P.train)
    rec = K.chosen("LTR", ak)
    setting = rec["setting"]
    cB2, cB3, cPR = K.chosen("B2", ak), K.chosen("B3", ak), K.chosen("PR", ak)
    ld = lambda m, r, part: np.load(K.sdir("scores") / f"{m}_{r['setting_index']}_{ak}_{part}.npy")
    sB1 = (np.load(K.sdir("scores") / f"B1_0_{ak}_T.npy"), np.load(K.sdir("scores") / f"B1_0_{ak}_V.npy"))
    FT = K.features(P, ak, sB1[0], ld("B2", cB2, "T"), ld("B3", cB3, "T"), ld("PR", cPR, "T"), P.train_q["issue"].to_numpy())
    true = P.train[f"true_{ak}"].to_numpy()
    L = FT.shape[1]
    folds = P.train["fold"].to_numpy()
    known = true >= 0
    S_tr = np.full((len(P.train), L), np.nan, dtype=np.float32)
    for k in range(5):
        tr, te = np.flatnonzero(known & (folds != k)), np.flatnonzero(known & (folds == k))
        X = FT[P.train_qk[tr]].reshape(-1, FT.shape[2])
        y = np.zeros((len(tr), L), dtype=int)
        y[np.arange(len(tr)), true[tr]] = 1
        m = algos.build("kg", "lambdarank", dict(setting), S.SEED).fit({"X": X, "y": y.ravel(), "group": np.full(len(tr), L)})
        S_tr[te] = m.score(FT[P.train_qk[te]].reshape(-1, FT.shape[2])).reshape(len(te), L)
    sv = K.chosen_scores(P, "LTR", ak)
    sel = (P.pairs["issue"] == P.pairs["prim"]).to_numpy()
    tks_val = P.w.ctx.t["tk"].to_numpy()[P.pairs["ticket"].to_numpy()[sel]]
    out = {"tk_train": tt["tk"].to_numpy(), "score_train": S_tr, "tk_val": tks_val, "score_val": sv[P.val_qk[sel]]}
    np.savez_compressed(p, **out)
    log(f"  I1 ranker scores [{kind}] saved: {int(known.sum()):,} training tickets out-of-fold, {int(sel.sum()):,} validation tickets")
    return out


# ------------------------------------------------------------------------------------------------ the stack
Q_COLS = [f"r_{m}" for m in DA.METRICS] + ["r_days", "r_evid41", "r_driver_err", "hist_n30", "hist_n90", "text_len"]


def label_tables(D: Data, kind: str, train_mask: np.ndarray, codes: np.ndarray, n_models: int):
    ncls = len(D.classes[kind])
    y = D.y[kind]
    idx = np.flatnonzero(train_mask)
    prior = np.bincount(y[idx], minlength=ncls).astype(float) + 1.0
    prior /= prior.sum()
    mc = np.zeros((n_models, ncls))
    np.add.at(mc, (codes[idx], y[idx]), 1.0)
    return prior, mc, mc.sum(1)


def build_candidates(D: Data, kind: str, rows: np.ndarray, sa: np.ndarray, sb: np.ndarray, tables, codes: np.ndarray, ltr: Dict[str, np.ndarray], tk_ltr: Dict[str, int]):
    """Candidate matrix for the tickets `rows` (indices into the ticket table): X [n, NCAND, F], the candidate labels [n, NCAND]."""
    prior, mc, nm = tables
    ncls = len(D.classes[kind])
    ra, rb = ranks(sa), ranks(sb)
    comb = ra + rb + 1e-3 * ranks(sa + sb)
    cand = np.argsort(comb, axis=1, kind="stable")[:, :NCAND]
    n = len(rows)
    ar = np.arange(n)[:, None]
    own = D.tk["own_last_team" if kind == "team" else "own_last_fix"].to_numpy(int)[rows]
    m = codes[rows]
    share_m = (mc[m[:, None], cand] + 2.0 * prior[cand]) / (nm[m][:, None] + 2.0)
    qf = D.tk[Q_COLS].to_numpy(float)[rows]
    lt = np.full((n, NCAND), np.nan)
    if ltr:
        pos = np.array([tk_ltr.get(t, -1) for t in D.tk["tk"].to_numpy()[rows]])
        ok = pos >= 0
        if ok.any():
            lt[ok] = ltr["score"][pos[ok][:, None], cand[ok]]
    F = [sa[ar, cand], sb[ar, cand], ra[ar, cand], rb[ar, cand], np.log(prior[cand]), (cand == own[:, None]).astype(float), share_m, lt, np.broadcast_to(np.arange(NCAND), (n, NCAND)).astype(float)]
    X = np.stack(F, axis=2)
    Qb = np.repeat(qf[:, None, :], NCAND, axis=1)
    return np.concatenate([X, Qb, np.repeat(m[:, None, None].astype(float), NCAND, 1)], axis=2).astype(np.float32), cand


def stack_scores(D: Data, kind: str, ts: Dict[str, np.ndarray], lt: Dict[str, np.ndarray], log=S.log) -> Dict[str, np.ndarray]:
    """Out-of-fold scores of the stack for the W22-W31 tickets and full-fit scores for the validation tickets (score matrices [n, classes], -inf outside the candidates). Saved."""
    p = DA.d1() / f"stack_{kind}.npz"
    if p.exists():
        z = np.load(p)
        return {k: z[k] for k in z.files}
    import lightgbm as lgb
    t0 = time.time()
    codes, _ = pd.factorize(D.tk["hw_model"])
    n_models = int(codes.max()) + 1
    ncls = len(D.classes[kind])
    y = D.y[kind]
    oof_idx, val_idx = ts["oof_idx"], ts["val_idx"]
    ltr_tr = {"score": lt["score_train"]}
    tk_tr = {t: i for i, t in enumerate(lt["tk_train"])}
    ltr_va = {"score": lt["score_val"]}
    tk_va = {t: i for i, t in enumerate(lt["tk_val"])}
    # training candidates: each outer fold's tables come from the tickets outside the fold (as the text scores did)
    Xo, Co = np.zeros((len(oof_idx), NCAND, 0), np.float32), None
    parts, cparts = [], []
    for weeks in FOLD_WEEKS:
        held = np.isin(D.wk[oof_idx], weeks)
        tabs = label_tables(D, kind, D.train_ok[kind] & ~np.isin(D.wk, weeks), codes, n_models)
        X, C = build_candidates(D, kind, oof_idx[held], ts["oof_a"][held], ts["oof_b"][held], tabs, codes, ltr_tr, tk_tr)
        parts.append((np.flatnonzero(held), X))
        cparts.append((np.flatnonzero(held), C))
    F = parts[0][1].shape[2]
    Xo = np.zeros((len(oof_idx), NCAND, F), np.float32)
    Co = np.zeros((len(oof_idx), NCAND), int)
    for (ix, X), (_, C) in zip(parts, cparts):
        Xo[ix], Co[ix] = X, C
    yt = np.array([(Co[i] == y[oof_idx[i]]).astype(int) for i in range(len(oof_idx))])
    params = dict(objective="lambdarank", num_leaves=15, learning_rate=0.05, n_estimators=200, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0, n_jobs=-1,
                  lambdarank_truncation_level=3)

    def fit(ix):
        m = lgb.LGBMRanker(**params)
        has = yt[ix].sum(1) > 0
        sel = ix[has]
        m.fit(Xo[sel].reshape(-1, F), yt[sel].ravel(), group=np.full(len(sel), NCAND))
        return m

    def to_matrix(m, X, C):
        sc = m.predict(X.reshape(-1, F)).reshape(len(X), NCAND)
        out = np.full((len(X), ncls), -1e9, dtype=np.float32)
        np.put_along_axis(out, C, sc.astype(np.float32), axis=1)
        return out
    oof = np.full((len(oof_idx), ncls), -1e9, dtype=np.float32)
    for weeks in FOLD_WEEKS:                                   # a second level of folds: the stack itself is evaluated out of fold
        held = np.flatnonzero(np.isin(D.wk[oof_idx], weeks))
        tr = np.flatnonzero(~np.isin(D.wk[oof_idx], weeks))
        m = fit(tr)
        oof[held] = to_matrix(m, Xo[held], Co[held])
    tabs = label_tables(D, kind, D.train_ok[kind], codes, n_models)
    Xv, Cv = build_candidates(D, kind, val_idx, ts["val_a"], ts["val_b"], tabs, codes, ltr_va, tk_va)
    m = fit(np.arange(len(oof_idx)))
    val = to_matrix(m, Xv, Cv)
    recall = float(np.mean([y[val_idx[i]] in Cv[i] for i in range(len(val_idx))]))
    out = {"oof": oof, "val": val, "candidate_recall_validation": np.array(recall)}
    np.savez_compressed(p, **out)
    log(f"  I1 stack [{kind}] done in {time.time() - t0:.0f} s; the true label is among the {NCAND} candidates for {recall:.3f} of the validation tickets")
    return out


# ------------------------------------------------------------------------------------------------ the stage
def paired_rate(a: np.ndarray, b: np.ndarray, pcs: np.ndarray, n_boot: int = 1000, seed: int = 7) -> Tuple[float, float, float]:
    """Mean difference a - b with a 95% interval from resampling PCs (Poisson(1) multipliers)."""
    codes, uniq = pd.factorize(pcs)
    d = a.astype(float) - b.astype(float)
    per = np.bincount(codes, weights=d, minlength=len(uniq))
    cnt = np.bincount(codes, minlength=len(uniq)).astype(float)
    W = np.random.RandomState(seed).poisson(1.0, size=(n_boot, len(uniq))).astype(float)
    est = (W @ per) / np.maximum(W @ cnt, 1)
    return float(d.mean()), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def run_stage(log=S.log) -> Dict:
    od = S.report_dir()
    if (od / "i1_validation_hit_rates.csv").exists():
        return json.loads((od / "i1_summary.json").read_text())
    t0 = time.time()
    D = Data(log)
    tk = D.tk
    rows_hit, rows_choice, rows_issue, rows_route, rows_pair = [], [], [], [], []
    summary: Dict = {"leakage_note": "inputs: opening text, PC profile, readings of the 7 days before opening, past tickets; assignment group, resolution, close notes, close code, category fields, priority, impact, urgency and any later field are NOT used; the description could have been edited after opening (the store cannot tell)"}
    for kind in KINDS:
        ts = text_scores(D, kind, log)
        lt = ltr_scores(D, kind, log)
        sk = stack_scores(D, kind, ts, lt, log)
        oof_i, val_i = ts["oof_idx"], ts["val_idx"]
        y = D.y[kind]
        models = {"text_tfidf_lr": (ts["oof_a"], ts["val_a"]), "text_minilm_lr": (ts["oof_b"], ts["val_b"]), "stack_lgbm": (sk["oof"], sk["val"])}
        is8_oof, is8_val = D.is8[oof_i], D.is8[val_i]
        cv = {}
        for name, (so, sv) in models.items():
            h = hit_rates(so, y[oof_i])
            for sset, m in (("8 issues", is8_oof), ("all P tickets", np.ones(len(oof_i), bool))):
                rows_choice.append({"target": kind, "model": name, "training_tickets": sset, "tickets": int(m.sum()), "hit_at_1": float(h["h1"][m].mean()), "hit_at_3": float(h["h3"][m].mean())})
            cv[name] = float(h["h3"][is8_oof].mean())
        chosen = max(cv, key=lambda k: (cv[k], k))
        summary[f"{kind}_chosen_on_training_weeks"] = {"model": chosen, "cv_hit_at_3_8_issue_tickets": cv}
        # the step-21 ranker on its validation tickets
        pos = {t: i for i, t in enumerate(lt["tk_val"])}
        rk_tk = lt["tk_val"]
        row_of_tk = {t: i for i, t in enumerate(tk["tk"].to_numpy())}
        rk_rows = np.array([row_of_tk.get(t, -1) for t in rk_tk])          # tickets opened after 6 Sep are not in the table (and have no label)
        rk_lab = np.where(rk_rows >= 0, y[np.maximum(rk_rows, 0)], -2)
        rk_ok = rk_lab >= 0
        rk_h = hit_rates(lt["score_val"], rk_lab)
        # evaluation set A: the ranker's tickets (8 issues, known label); set B: every labelled P ticket of the validation weeks
        vpos = {int(r): j for j, r in enumerate(val_i)}
        A_rows = rk_rows[rk_ok]
        A_j = np.array([vpos[int(r)] for r in A_rows if int(r) in vpos])
        A_rows = np.array([r for r in A_rows if int(r) in vpos])
        rk_hA = {k: v[rk_ok][[int(r) in vpos for r in rk_rows[rk_ok]]] for k, v in rk_h.items()}
        pcsA = tk["pc"].to_numpy()[A_rows]
        for name, (so, sv) in list(models.items()) + [("step-21 learned ranker (reference)", (None, None))]:
            for sset in ("8 issues (the step-21 ticket set)", "all P tickets"):
                if name.startswith("step-21"):
                    if sset.startswith("all"):
                        continue
                    h = rk_hA
                    n = len(A_rows)
                    hours_rows = A_rows
                elif sset.startswith("8"):
                    h = hit_rates(sv[A_j], y[A_rows])
                    n = len(A_rows)
                    hours_rows = A_rows
                else:
                    h = hit_rates(sv, y[val_i])
                    n = len(val_i)
                    hours_rows = val_i
                hrs = tk["res_hours"].to_numpy(float)[hours_rows]
                hrs = np.where(np.isnan(hrs), 0.0, hrs)
                rows_hit.append({"target": kind, "model": name, "tickets": sset, "n_tickets": n, "hit_at_1": float(h["h1"].mean()), "hit_at_3": float(h["h3"].mean()), "mrr": float(h["rr"].mean()),
                                 "routed_right_first_time_tickets": int(h["h1"].sum()), "routed_right_first_time_hours": float((hrs * h["h1"]).sum()), "all_hours": float(hrs.sum())})
            if not name.startswith("step-21"):
                h = hit_rates(sv[A_j], y[A_rows])
                for meas in ("h1", "h3"):
                    d, lo, hi = paired_rate(h[meas], rk_hA[meas], pcsA)
                    rows_pair.append({"target": kind, "model": name, "measure": "hit_at_1" if meas == "h1" else "hit_at_3", "minus": "step-21 learned ranker", "difference": d, "lo": lo, "hi": hi, "tickets": len(A_rows)})
                prim = tk["prim"].to_numpy(int)[A_rows]
                for i in range(S.K):
                    m = prim == i
                    if m.sum() < 5:
                        continue
                    rows_issue.append({"target": kind, "model": name, "issue": S.SHORT[i], "tickets": int(m.sum()), "hit_at_1": float(h["h1"][m].mean()), "hit_at_3": float(h["h3"][m].mean()),
                                       "ranker_hit_at_1": float(rk_hA["h1"][m].mean()), "ranker_hit_at_3": float(rk_hA["h3"][m].mean())})
        summary[f"{kind}_stack_candidate_recall_validation"] = float(sk["candidate_recall_validation"])
    pd.DataFrame(rows_choice).to_csv(od / "i1_model_choice_training_weeks.csv", index=False)
    pd.DataFrame(rows_hit).to_csv(od / "i1_validation_hit_rates.csv", index=False)
    pd.DataFrame(rows_issue).to_csv(od / "i1_by_issue.csv", index=False)
    pd.DataFrame(rows_pair).to_csv(od / "i1_paired_vs_ranker.csv", index=False)
    summary["seconds"] = time.time() - t0
    (od / "i1_summary.json").write_text(json.dumps(summary, indent=1, default=float))
    log(f"I1 stage done in {summary['seconds']:.0f} s")
    return summary


class Improvement(ImprovementBase):
    id = "I1"

    def extra(self, st: State):
        st.notes["I1"] = run_stage()


def leak_checks(log=S.log) -> pd.DataFrame:
    """Checks that the opening text does not carry information from after the opening (counts and rates only; texts are read in memory and never written):
      A. validation tickets whose opening text contains a word that belongs to the resolution phase (resolved, closed, close notes, resolution, work note, reassigned, transferred, assignment group)
      B. hit@1 / hit@3 of the stack and of the text models on the tickets WITHOUT such a word, and on the tickets whose opening text is not an exact copy of a training ticket's text (templates the model could only memorise)"""
    od = S.report_dir()
    p = od / "i1_leakage_checks.csv"
    if p.exists():
        return pd.read_csv(p)
    import re
    D = Data(log)
    texts = DA.read_open_texts(list(D.tk["tk"]))
    low = [t.lower() for t in texts]
    words = re.compile(r"resolved|closed|close notes|resolution|work note|reassign|transferred|assignment group")
    has_word = np.array([bool(words.search(t)) for t in low])
    norm = [re.sub(r"\s+", " ", re.sub(r"\d+", "#", t)) for t in low]
    train_set = set(n for n, m in zip(norm, D.train_ok["team"]) if m)
    dup = np.array([n in train_set for n in norm])
    rows = []
    for kind in KINDS:
        ts = text_scores(D, kind, log)
        lt = ltr_scores(D, kind, log)
        sk = stack_scores(D, kind, ts, lt, log)
        val_i = ts["val_idx"]
        y = D.y[kind][val_i]
        for name, sv in (("text_tfidf_lr", ts["val_a"]), ("text_minilm_lr", ts["val_b"]), ("stack_lgbm", sk["val"])):
            h = hit_rates(sv, y)
            for sub, m in (("all labelled validation tickets", np.ones(len(val_i), bool)), ("text has no resolution-phase word", ~has_word[val_i]), ("text has a resolution-phase word", has_word[val_i]),
                           ("text is not a copy of a training text (digits ignored)", ~dup[val_i]), ("text is a copy of a training text", dup[val_i])):
                rows.append({"target": kind, "model": name, "validation_tickets": sub, "tickets": int(m.sum()), "share_of_all": float(m.mean()), "hit_at_1": float(h["h1"][m].mean()) if m.any() else np.nan,
                             "hit_at_3": float(h["h3"][m].mean()) if m.any() else np.nan})
    out = pd.DataFrame(rows)
    out.to_csv(p, index=False)
    return out
