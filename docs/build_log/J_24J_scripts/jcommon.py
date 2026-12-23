"""24-J: the I1 stack of ew.improve.i1_triage with the SAME settings, as one function with explicit training / evaluation sets (so the same code runs on validation and on the test weeks). Nothing of ew.improve is edited:
text_scores / stack_scores of the original are tied to its Data class and to the validation weeks; here the candidate construction (build_candidates, label_tables, ranks, hit_rates, scores_a, scores_b, NCAND) is IMPORTED unchanged and only
the loop around it is copied (the second-level out-of-fold scores of the stack are not needed for the report and are skipped)."""
import os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("EW_MIXED_CONTEST", "mixed_v2")
import numpy as np, pandas as pd
from ew.improve import i1_triage as T

NCAND = T.NCAND
PARAMS = dict(objective="lambdarank", num_leaves=15, learning_rate=0.05, n_estimators=200, min_child_samples=50, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=0, n_jobs=-1, lambdarank_truncation_level=3)


class DD:
    """What build_candidates / label_tables read: tk (table with hw_model, own_last_*, the reading and history columns, tk), classes, y, wk."""
    def __init__(self, tk, classes, y, wk):
        self.tk, self.classes, self.y, self.wk = tk, classes, y, wk


def stack_fit_predict(D, kind, train_ok, fold_weeks, oof_idx, oof_a, oof_b, ltr_tr, ev_idx, ev_a, ev_b, ltr_ev, log=print):
    """Fit the LambdaRank stack on the out-of-fold candidate matrices of `oof_idx` (tables of each outer fold from the labelled tickets outside the fold) and score `ev_idx` (tables from all labelled training tickets).
    ltr_tr / ltr_ev = {'score': [n, classes], 'tk': [n]} ranker scores (rows looked up by ticket key; missing = NaN). Returns the score matrix [len(ev_idx), classes] (-1e9 outside the 25 candidates), the candidate recall and the candidates."""
    import lightgbm as lgb
    codes, _ = pd.factorize(D.tk["hw_model"]); n_models = int(codes.max()) + 1
    ncls = len(D.classes[kind]); y = D.y[kind]
    tk_tr = {t: i for i, t in enumerate(ltr_tr["tk"])}; tk_ev = {t: i for i, t in enumerate(ltr_ev["tk"])}
    parts = []
    for weeks in fold_weeks:
        held = np.isin(D.wk[oof_idx], weeks)
        tabs = T.label_tables(D, kind, train_ok & ~np.isin(D.wk, weeks), codes, n_models)
        X, C = T.build_candidates(D, kind, oof_idx[held], oof_a[held], oof_b[held], tabs, codes, {"score": ltr_tr["score"]}, tk_tr)
        parts.append((np.flatnonzero(held), X, C))
    F = parts[0][1].shape[2]
    Xo = np.zeros((len(oof_idx), NCAND, F), np.float32); Co = np.zeros((len(oof_idx), NCAND), int)
    for ix, X, C in parts:
        Xo[ix], Co[ix] = X, C
    yt = np.array([(Co[i] == y[oof_idx[i]]).astype(int) for i in range(len(oof_idx))])
    has = yt.sum(1) > 0
    m = lgb.LGBMRanker(**PARAMS)
    m.fit(Xo[has].reshape(-1, F), yt[has].ravel(), group=np.full(int(has.sum()), NCAND))
    tabs = T.label_tables(D, kind, train_ok, codes, n_models)
    Xv, Cv = T.build_candidates(D, kind, ev_idx, ev_a, ev_b, tabs, codes, {"score": ltr_ev["score"]}, tk_ev)
    sc = m.predict(Xv.reshape(-1, F)).reshape(len(Xv), NCAND)
    out = np.full((len(Xv), ncls), -1e9, dtype=np.float32)
    np.put_along_axis(out, Cv, sc.astype(np.float32), axis=1)
    recall = float(np.mean([y[ev_idx[i]] in Cv[i] for i in range(len(ev_idx)) if y[ev_idx[i]] >= 0]))
    log(f"  stack [{kind}]: {len(oof_idx):,} training rows ({int(has.sum()):,} with the label among the candidates), {len(ev_idx):,} scored; recall {recall:.3f}")
    return out, recall, m


def boot_diff(a, b, pcs, n_boot=1000, seed=7):
    """a - b per ticket, summed: count difference and its 95% interval from PC resamples (Poisson(1) multipliers, seed 7); also the same as a rate over the tickets."""
    codes, uniq = pd.factorize(pcs)
    d = a.astype(float) - b.astype(float)
    per = np.bincount(codes, weights=d, minlength=len(uniq)); cnt = np.bincount(codes, minlength=len(uniq)).astype(float)
    W = np.random.RandomState(seed).poisson(1.0, size=(n_boot, len(uniq))).astype(float)
    s = W @ per; r = s / np.maximum(W @ cnt, 1)
    return dict(diff_tickets=float(d.sum()), diff_lo=float(np.percentile(s, 2.5)), diff_hi=float(np.percentile(s, 97.5)), diff_points=100 * float(d.mean()), pts_lo=100 * float(np.percentile(r, 2.5)), pts_hi=100 * float(np.percentile(r, 97.5)))
