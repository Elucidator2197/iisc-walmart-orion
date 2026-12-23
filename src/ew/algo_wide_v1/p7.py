"""Part 7 of algo_wide_v1: triage when the ticket opens (I1). Main R = the right support team first time (hit@1 of the team, 8-issue tickets), guard = the right fix type in the top 3.
Text models: TF-IDF (word 1-2 grams or character 3-5 grams; min df {2,5}; max features {50k,200k}) with a logistic model (SGD, log loss; C maps to alpha = 1/(C x training tickets)); MiniLM and mpnet sentence
vectors with a multinomial logistic regression (C {0.1,1,10}). Stacker: LightGBM LambdaRank over the 25 best candidate labels of the best TF-IDF and best embedding model (leaves {15,31,63} x lr {0.03,0.1} x min
child {20,50}). Owner's cut: a fixed random subset of the combinations (TF-IDF 6 of 24, embeddings all 6, stacker 4 of 12 + the current). Settings are chosen on the 5 training folds (opening weeks W22-W31, labelled
tickets resolved before 8 Aug); validation tickets (opened W32-W36) are scored once per chosen model. The current I1 (improve_v2 stack) is the reference; its noise band = 5 seeds of the stacker."""

from __future__ import annotations

import itertools
import json
import pickle
import subprocess
import sys
import time
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ew.algo_wide_v1 import decide as DC
from ew.algo_wide_v1 import engine as EN
from ew.algo_wide_v1 import settings as S

NCAND = 25
TF_GRID = {"analyzer": ["word", "char"], "min_df": [2, 5], "max_features": [50000, 200000], "C": [0.1, 1, 10]}
EMB_GRID = {"emb": ["minilm", "mpnet"], "C": [0.1, 1, 10]}
ST_GRID = {"num_leaves": [15, 31, 63], "learning_rate": [0.03, 0.1], "min_child_samples": [20, 50]}
CURRENT_STACK = {"num_leaves": 15, "learning_rate": 0.05, "min_child_samples": 50}
N_TF, N_ST = 6, 4


def d7():
    return S.sub("p7")


def full(grid):
    keys = list(grid)
    return [dict(zip(keys, v)) for v in itertools.product(*[grid[k] for k in keys])]


def draw(grid, n):
    a = full(grid)
    perm = np.random.RandomState(0).permutation(len(a))
    return [a[i] for i in sorted(perm[:n])]


def mpnet_child(texts, log):
    p = d7() / "emb_mpnet.npy"
    if p.exists():
        return np.load(p)
    code = ("import pickle,sys,numpy as np\nfrom sentence_transformers import SentenceTransformer\ntexts=pickle.load(sys.stdin.buffer)\n"
            "m=SentenceTransformer('sentence-transformers/all-mpnet-base-v2',device='cpu')\n"
            "out=m.encode(texts,batch_size=64,normalize_embeddings=True,show_progress_bar=False).astype(np.float32)\n"
            "sys.stdout.buffer.write(pickle.dumps(out))\n")
    t0 = time.time()
    r = subprocess.run([sys.executable, "-W", "ignore", "-I", "-c", code], input=pickle.dumps(list(texts)), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    if r.returncode != 0:
        raise RuntimeError(f"mpnet encoder exited with {r.returncode}")
    out = pickle.loads(r.stdout)
    np.save(p, out)
    log(f"  p7 mpnet: {len(texts):,} texts in {time.time() - t0:.0f} s")
    return out


def build(log=S.log):
    """The ticket table of improve_v2 (read only), the opening texts (memory), MiniLM vectors (re-encoded: the saved ones were deleted) and mpnet vectors; the I1 Data object is built on top."""
    from ew.compare_v1 import kgw as KW
    from ew.improve import i1_data as DA
    from ew.improve import i1_triage as TR
    tk = pd.read_parquet(DA.d1() / "tickets.parquet")
    texts = DA.read_open_texts(list(tk["tk"]))
    p = d7() / "emb_minilm.npy"
    if p.exists():
        emb = np.load(p)
    else:
        emb = DA.encode_child(texts, log)
        np.save(p, emb)
    w = KW.World(log)
    DA.build = lambda log=None: (tk, emb, w)
    D = TR.Data(log)
    return D, texts


def tfidf_matrix(D, texts, cfg):
    from sklearn.feature_extraction.text import TfidfVectorizer
    tr = D.wk <= 31
    v = TfidfVectorizer(analyzer="word" if cfg["analyzer"] == "word" else "char_wb", ngram_range=(1, 2) if cfg["analyzer"] == "word" else (3, 5), min_df=cfg["min_df"], max_features=cfg["max_features"],
                        sublinear_tf=True, lowercase=True, dtype=np.float32)
    v.fit([t for t, m in zip(texts, tr) if m])
    return v.transform(texts).tocsr()


def fit_scores(kind_model, M, y, tr_idx, ev_idx, ncls, C):
    if kind_model == "tfidf":
        from sklearn.linear_model import SGDClassifier
        m = SGDClassifier(loss="log_loss", alpha=1.0 / (C * len(tr_idx)), max_iter=12, tol=None, random_state=0, n_jobs=1)
        m.fit(M[tr_idx], y[tr_idx])
        out = np.full((len(ev_idx), ncls), -20.0, dtype=np.float32)
        d = m.decision_function(M[ev_idx])
        out[:, m.classes_] = d.reshape(len(ev_idx), -1) if len(m.classes_) > 2 else np.column_stack([-d, d])
        return out
    from sklearn.linear_model import LogisticRegression
    m = LogisticRegression(C=C, max_iter=120, solver="lbfgs")
    m.fit(M[tr_idx], y[tr_idx])
    out = np.full((len(ev_idx), ncls), -20.0, dtype=np.float32)
    out[:, m.classes_] = m.decision_function(M[ev_idx]).astype(np.float32)
    return out


def _task(kind_model, M, y, tr, ev, ncls, C, tag):
    from threadpoolctl import threadpool_limits
    with threadpool_limits(limits=1):
        return tag, fit_scores(kind_model, M, y, tr, ev, ncls, C)


def run_text(D, texts, E_mpnet, cfgs, kinds, log=S.log):
    from ew.improve.i1_triage import FOLD_WEEKS, hit_rates
    store = EN.Store("p7", "text")
    rows = {}
    for ci, cfg in cfgs:
        key = f"{cfg.get('analyzer', cfg.get('emb'))}_{ci}"
        if store.has(key):
            rows[key] = store.get(key)
            continue
        t0 = time.time()
        if "analyzer" in cfg:
            M, km = tfidf_matrix(D, texts, cfg), "tfidf"
        else:
            M, km = (D.emb if cfg["emb"] == "minilm" else E_mpnet), "emb"
        res = {"cfg": cfg, "model": km}
        for kind in kinds:
            y = D.y[kind]
            ncls = len(D.classes[kind])
            oof_idx = np.flatnonzero(D.train_ok[kind] & (D.wk >= 22))
            val_idx = np.flatnonzero(D.val_ok[kind])
            tasks = []
            for weeks in FOLD_WEEKS:
                held = np.isin(D.wk[oof_idx], weeks)
                tr = np.flatnonzero(D.train_ok[kind] & ~np.isin(D.wk, weeks))
                tasks.append((f"f{weeks[0]}", oof_idx[held], tr, np.flatnonzero(held)))
            tasks.append(("full", val_idx, np.flatnonzero(D.train_ok[kind]), None))
            outs = Parallel(n_jobs=S.WORKERS, backend="loky")(delayed(_task)(km, M, y, tr, ev, ncls, cfg["C"], tag) for tag, ev, tr, _ in tasks)
            oof = np.zeros((len(oof_idx), ncls), dtype=np.float32)
            for (tag, ev, tr, pos), (_, sc) in zip(tasks, outs):
                if tag == "full":
                    val = sc
                else:
                    oof[pos] = sc
            h = hit_rates(oof, y[oof_idx])
            is8 = D.is8[oof_idx]
            res[kind] = {"cv_hit1_8": float(h["h1"][is8].mean()), "cv_hit3_8": float(h["h3"][is8].mean()), "cv_hit1_all": float(h["h1"].mean())}
            np.savez_compressed(d7() / f"scores_{key}_{kind}.npz", oof=oof, val=val, oof_idx=oof_idx, val_idx=val_idx)
        res["seconds"] = time.time() - t0
        store.put(key, res)
        rows[key] = res
        log(f"  p7 text {key} {cfg}: team cv hit@1 {res['team']['cv_hit1_8']:.3f}, fix cv hit@3 {res['fix']['cv_hit3_8']:.3f} ({res['seconds']:.0f} s)")
    return rows


def run(log=S.log):
    from ew.improve import i1_data as DA
    from ew.improve import i1_triage as TR
    st = EN.Store("p7", "_final")
    if st.has("final"):
        return st.get("final")
    t0 = time.time()
    D, texts = build(log)
    E_mp = mpnet_child(texts, log)
    kinds = ["team", "fix"]
    tf = [(i, c) for i, c in enumerate(draw(TF_GRID, N_TF))]
    em = [(100 + i, c) for i, c in enumerate(full(EMB_GRID))]
    rows = run_text(D, texts, E_mp, tf + em, kinds, log)
    best = {}
    for fam, pref in (("tfidf", "word"), ("tfidf", "char")):
        pass
    tfk = [k for k, r in rows.items() if r["model"] == "tfidf"]
    emk = [k for k, r in rows.items() if r["model"] == "emb"]
    best["a"] = max(tfk, key=lambda k: rows[k]["team"]["cv_hit1_8"])
    best["b"] = max(emk, key=lambda k: rows[k]["team"]["cv_hit1_8"])
    log(f"p7 best text models: tfidf {best['a']} {rows[best['a']]['cfg']}, embedding {best['b']} {rows[best['b']]['cfg']}")
    out = {"text": rows, "best": best}
    # the stack with each stacker setting, on the best two text models of each target (chosen for the team target)
    stk = {}
    settings = [("cur", CURRENT_STACK)] + [(f"s{i}", s) for i, s in enumerate(draw(ST_GRID, N_ST))]
    ref = {}
    for kind in kinds:
        za = np.load(d7() / f"scores_{best['a']}_{kind}.npz")
        zb = np.load(d7() / f"scores_{best['b']}_{kind}.npz")
        ts = {"oof_idx": za["oof_idx"], "val_idx": za["val_idx"], "oof_a": za["oof"], "val_a": za["val"], "oof_b": zb["oof"], "val_b": zb["val"]}
        lt = dict(np.load(DA.d1() / f"ltr_{kind}.npz", allow_pickle=True))
        for sid, sset in settings:
            key = f"{sid}_{kind}"
            p = d7() / f"stack_{key}.npz"
            if p.exists():
                continue
            sk = stack_with(D, kind, ts, lt, sset, seed=0, log=log)
            np.savez_compressed(p, **sk)
        if kind == "team":
            pass
    out["stack_settings"] = {sid: s for sid, s in settings}
    fin, df = finish(D, out, log)
    out["finish"] = fin
    st.put("final", out)
    log(f"p7 text + stack done in {(time.time() - t0) / 3600:.2f} h")
    return out


def stack_with(D, kind, ts, lt, sset, seed, log=S.log):
    """The stack of ew.improve.i1_triage.stack_scores with the LightGBM settings of `sset` (and a seed); nothing is read from or written to improve_v2."""
    import lightgbm as lgb
    from ew.improve import i1_triage as TR
    codes, _ = pd.factorize(D.tk["hw_model"])
    n_models = int(codes.max()) + 1
    ncls = len(D.classes[kind])
    y = D.y[kind]
    oof_idx, val_idx = ts["oof_idx"], ts["val_idx"]
    ltr_tr = {"score": lt["score_train"]}
    tk_tr = {t: i for i, t in enumerate(lt["tk_train"])}
    ltr_va = {"score": lt["score_val"]}
    tk_va = {t: i for i, t in enumerate(lt["tk_val"])}
    parts, cparts = [], []
    for weeks in TR.FOLD_WEEKS:
        held = np.isin(D.wk[oof_idx], weeks)
        tabs = TR.label_tables(D, kind, D.train_ok[kind] & ~np.isin(D.wk, weeks), codes, n_models)
        X, C = TR.build_candidates(D, kind, oof_idx[held], ts["oof_a"][held], ts["oof_b"][held], tabs, codes, ltr_tr, tk_tr)
        parts.append((np.flatnonzero(held), X))
        cparts.append((np.flatnonzero(held), C))
    F = parts[0][1].shape[2]
    Xo = np.zeros((len(oof_idx), NCAND, F), np.float32)
    Co = np.zeros((len(oof_idx), NCAND), int)
    for (ix, X), (_, C) in zip(parts, cparts):
        Xo[ix], Co[ix] = X, C
    yt = np.array([(Co[i] == y[oof_idx[i]]).astype(int) for i in range(len(oof_idx))])
    params = dict(objective="lambdarank", n_estimators=200, subsample=0.8, subsample_freq=1, colsample_bytree=0.8, verbose=-1, random_state=seed, n_jobs=S.WORKERS, lambdarank_truncation_level=3, **sset)

    def fit(ix):
        m = lgb.LGBMRanker(**params)
        sel = ix[yt[ix].sum(1) > 0]
        m.fit(Xo[sel].reshape(-1, F), yt[sel].ravel(), group=np.full(len(sel), NCAND))
        return m

    def to_matrix(m, X, C):
        sc = m.predict(X.reshape(-1, F)).reshape(len(X), NCAND)
        out = np.full((len(X), ncls), -1e9, dtype=np.float32)
        np.put_along_axis(out, C, sc.astype(np.float32), axis=1)
        return out
    oof = np.full((len(oof_idx), ncls), -1e9, dtype=np.float32)
    for weeks in TR.FOLD_WEEKS:
        held = np.flatnonzero(np.isin(D.wk[oof_idx], weeks))
        tr = np.flatnonzero(~np.isin(D.wk[oof_idx], weeks))
        oof[held] = to_matrix(fit(tr), Xo[held], Co[held])
    tabs = TR.label_tables(D, kind, D.train_ok[kind], codes, n_models)
    Xv, Cv = TR.build_candidates(D, kind, val_idx, ts["val_a"], ts["val_b"], tabs, codes, ltr_va, tk_va)
    val = to_matrix(fit(np.arange(len(oof_idx))), Xv, Cv)
    return {"oof": oof, "val": val}


def eval_sets(D, lt, kind, val_idx):
    """Validation tickets of the step-21 ticket set (8 issues, known label) with their position in `val_idx`."""
    tk = D.tk
    row_of = {t: i for i, t in enumerate(tk["tk"].to_numpy())}
    rows = np.array([row_of.get(t, -1) for t in lt["tk_val"]])
    ok = rows >= 0
    ok[ok] = D.y[kind][rows[ok]] >= 0
    vpos = {int(r): j for j, r in enumerate(val_idx)}
    A = np.array([r for r in rows[ok] if int(r) in vpos], dtype=int)
    j = np.array([vpos[int(r)] for r in A], dtype=int)
    return A, j


def finish(D, out, log=S.log):
    from ew.algo_wide_v1.p3 import paired_ci
    from ew.improve import i1_data as DA
    from ew.improve import i1_triage as TR
    fin = {}
    cand_scores: Dict[str, Dict[str, np.ndarray]] = {}
    sets = {}
    for kind in ("team", "fix"):
        lt = dict(np.load(DA.d1() / f"ltr_{kind}.npz", allow_pickle=True))
        # best stacker setting by the training folds (team: hit@1, fix: hit@3, 8-issue tickets)
        best_s, best_v = None, -1
        zs = {}
        for sid in out["stack_settings"]:
            z = np.load(d7() / f"stack_{sid}_{kind}.npz")
            ta = np.load(d7() / f"scores_{out['best']['a']}_{kind}.npz")
            h = TR.hit_rates(z["oof"], D.y[kind][ta["oof_idx"]])
            v = float((h["h1"] if kind == "team" else h["h3"])[D.is8[ta["oof_idx"]]].mean())
            zs[sid] = (z, v)
            if v > best_v and sid != "cur":
                best_s, best_v = sid, v
        cur_v = zs["cur"][1]
        pick = best_s if best_v > cur_v else "cur"
        ta = np.load(d7() / f"scores_{out['best']['a']}_{kind}.npz")
        val_idx = ta["val_idx"]
        A, j = eval_sets(D, lt, kind, val_idx)
        sets[kind] = (A, j, val_idx)
        cs = {"tfidf": np.load(d7() / f"scores_{out['best']['a']}_{kind}.npz")["val"], "embedding": np.load(d7() / f"scores_{out['best']['b']}_{kind}.npz")["val"], "stack": zs[pick][0]["val"]}
        cur = np.load(DA.d1() / f"stack_{kind}.npz")["val"]
        cand_scores[kind] = {**cs, "_current": cur}
        fin[f"{kind}_stack_pick"] = {"picked": pick, "cv": {k: v[1] for k, v in zs.items()}, "setting": out["stack_settings"][pick]}
        # the current's validation scores are on the current val_idx (same rule, same tickets): checked by length
        assert cur.shape[0] == len(val_idx), (cur.shape, len(val_idx))
    # hits
    def hv(kind, name, meas):
        A, j, vi = sets[kind]
        h = TR.hit_rates(cand_scores[kind][name][j], D.y[kind][A])
        return h[meas].astype(float), D.tk["pc"].to_numpy()[A]
    # noise band: the current stack refitted with 5 seeds (team, then fix) on its own text scores
    seeds = {}
    for kind in ("team", "fix"):
        lt = dict(np.load(DA.d1() / f"ltr_{kind}.npz", allow_pickle=True))
        zc = np.load(DA.d1() / f"textscores_{kind}.npz")
        ts = {"oof_idx": zc["oof_idx"], "val_idx": zc["val_idx"], "oof_a": zc["oof_a"], "val_a": zc["val_a"], "oof_b": zc["oof_b"], "val_b": zc["val_b"]}
        vals = []
        A, j, vi = sets[kind]
        for sd in range(5):
            sk = stack_with(D, kind, ts, lt, CURRENT_STACK, sd, log)
            h = TR.hit_rates(sk["val"][j], D.y[kind][A])
            vals.append(float((h["h1"] if kind == "team" else h["h3"]).sum()))
        seeds[kind] = {"values": vals, "band": max(vals) - min(vals)}
        log(f"  p7 current stack, 5 seeds [{kind}]: {vals}")
    rows = []
    for name in ("tfidf", "embedding", "stack"):
        r = {"name": name}
        a, pcs = hv("team", name, "h1")
        b, _ = hv("team", "_current", "h1")
        d, lo, hi = paired_ci(a, b, pcs)
        r.update({"R_hits": float(a.sum()), "R_diff": d, "R_lo": lo, "R_hi": hi})
        a, pcs = hv("fix", name, "h3")
        b, _ = hv("fix", "_current", "h3")
        d, lo, hi = paired_ci(a, b, pcs)
        r.update({"F_hits": float(a.sum()), "F_diff": d, "F_lo": lo, "F_hi": hi})
        rows.append(r)
    df = DC.apply(rows, "R", "F", seeds["team"]["band"], ["R"])
    df["current_R_hits"] = float(hv("team", "_current", "h1")[0].sum())
    df["current_F_hits"] = float(hv("fix", "_current", "h3")[0].sum())
    df["n_team_tickets"] = len(sets["team"][0])
    df["n_fix_tickets"] = len(sets["fix"][0])
    df["noise_band_R"] = seeds["team"]["band"]
    df["noise_band_F"] = seeds["fix"]["band"]
    df.to_csv(S.report_dir() / "decision_p7.csv", index=False)
    fin["seeds"] = seeds
    return fin, df
