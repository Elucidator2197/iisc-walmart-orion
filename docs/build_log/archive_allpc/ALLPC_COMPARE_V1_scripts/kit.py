"""allpc_compare_v1: the comparison kit. Frames (rows, inputs, open issues, scored tickets), per-issue fits in parallel (one thread per fit, fork), isotonic calibration on the out-of-fold scores of the last 4
training weeks, the ticket measures (named in the top 3 / top 1, caught by the fleet list at 0.25 / 1 / 5%), resumable score storage and paired PC-resampled intervals.

Measures per scored ticket (the ticket's PC has a row on the alert Saturday): h3 = an issue of the ticket is among the 3 highest calibrated chances of the row (issues the PC has open at S are never
offered); h1 = it is the highest; c025 / c1 / c5 = the fleet list (one issue per PC: the highest chance among the issues not open; per Saturday the rows with the highest key until their weights reach the
share of that Saturday's eligible PCs) flags the PC for an issue of the ticket. Hours = resolved minus opened, uncapped. Intervals: 1,000 resamples of PCs (Poisson(1) multipliers), paired.
"""
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from sklearn.isotonic import IsotonicRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common2 as K

SPL = yaml.safe_load((K.ROOT / "configs" / "split_allpc.yaml").read_text())
ISSUES = list(yaml.safe_load((K.ROOT / "configs" / "issues_allpc.yaml").read_text())["issues"])
NI = len(ISSUES)
FOLDS = {"fold1": (tuple(SPL["folds"]["fold1"]["train"]), tuple(SPL["folds"]["fold1"]["check"])),
         "fold2": (tuple(SPL["folds"]["fold2"]["train"]), tuple(SPL["folds"]["fold2"]["check"])),
         "fold3": (tuple(SPL["folds"]["fold3"]["train"]), tuple(SPL["folds"]["fold3"]["check"]))}
TRAIN_RATIO = 20
NPROC = 11                                  # parallel fits (owner 2 Nov: no memory cap)


def adaptive_nproc() -> int:
    """11 workers while the disk has room for swap; fewer when free disk falls (swap files live on the same disk), so that the run slows down instead of reaching the floor."""
    g = K.free_gb()
    return NPROC if g >= 12 else (6 if g >= 9 else 3)
CHECK_RATIO = 50
NRES = 1000
SC = K.RES / "scores"
VEC = K.RES / "vectors"
for p in (SC, VEC):
    p.mkdir(parents=True, exist_ok=True)

_FR = {}


class Frame:
    def __init__(self, name):
        d = K.RES / "frame" / name
        self.name = name
        self.rows = pd.read_parquet(d / "rows.parquet")
        X = pd.read_parquet(d / "X_raw.parquet")
        self.cols = list(X.columns)
        self.X = np.ascontiguousarray(X.to_numpy(np.float32))
        del X
        self.open = np.load(d / "open.npy")
        self.tick = pd.read_parquet(d / "tickets.parquet")
        meta = json.loads((d / "columns.json").read_text())
        self.groups = meta["groups"]
        self.wk = self.rows["wk"].to_numpy()
        self.Y = np.column_stack([self.rows[f"t{i}"].to_numpy(np.int8) for i in range(NI)])
        self.rank = self.rows["rank"].to_numpy()
        self.ncs = self.rows["n_case_st"].to_numpy()
        self.nhs = self.rows["n_heal_st"].to_numpy()
        self.sat = pd.to_datetime(self.rows["ref_day"]).to_numpy()
        self.pc = self.rows["pc_key"].to_numpy()
        self.colpos = {c: j for j, c in enumerate(self.cols)}

    def sel(self, lo, hi, ratio):
        """Row positions of weeks lo..hi: all cases and the healthy rows kept at `ratio` healthy per case."""
        m = (self.wk >= lo) & (self.wk <= hi) & ((self.rank < 0) | (self.rank < ratio * self.ncs))
        return np.flatnonzero(m)

    def weight(self, idx, ratio):
        kept = np.minimum(self.nhs[idx], ratio * self.ncs[idx])
        w = np.where(self.rank[idx] < 0, 1.0, self.nhs[idx] / np.maximum(kept, 1))
        return w

    def colidx(self, names):
        return np.array([self.colpos[c] for c in names if c in self.colpos], dtype=int)


def frame(name="base") -> Frame:
    if name not in _FR:
        t = time.time()
        _FR.clear()
        _FR[name] = Frame(name)
        K.log(f"frame {name} loaded: {_FR[name].X.shape[0]:,} rows x {_FR[name].X.shape[1]} inputs ({time.time() - t:.0f} s)")
    return _FR[name]


# ------------------------------------------------------------------------------------------------ input sets
STAT_SUFFIX = ["mean", "min", "max", "std", "first", "last", "delta", "slope", "cusum", "trend", "ndays"]


def input_set(F: Frame, name: str, drop_stat=None):
    g = F.groups
    reading = g["CORE"] + g["EVENTS"] + g["NEW"]
    sets = {"A1": g["PROFILE"] + g["PLATFORM"], "A2": g["HISTORY"], "A3": reading + g["PRESENCE"] + g["PROFILE"] + g["PLATFORM"], "A3r": reading + g["PROFILE"] + g["PLATFORM"],
            "A4": reading + g["PRESENCE"] + g["PROFILE"] + g["PLATFORM"] + g["HISTORY"], "A4_noPRES": reading + g["PROFILE"] + g["PLATFORM"] + g["HISTORY"],
            "A4_noNEW": g["CORE"] + g["EVENTS"] + g["PRESENCE"] + g["PROFILE"] + g["PLATFORM"] + g["HISTORY"]}
    cols = sets[name]
    if drop_stat:
        rd = set(reading)
        cols = [c for c in cols if not (c in rd and c.endswith("_" + drop_stat))]
    return F.colidx(cols)


# ------------------------------------------------------------------------------------------------ models
def model_for(fam, p, y, seed, sw_present=False):
    pos, neg = float(y.sum()), float((y == 0).sum())
    spw = neg / max(pos, 1.0) * float(p.get("spw_mult", 1.0)) if p.get("balance", "spw") == "spw" else 1.0
    if fam == "xgb":
        from xgboost import XGBClassifier
        kw = dict(n_estimators=int(p.get("n_estimators", 200)), learning_rate=p.get("learning_rate", 0.03), max_depth=int(p.get("max_depth", 3)), min_child_weight=p.get("min_child_weight", 1),
                  subsample=p.get("subsample", 0.8), colsample_bytree=p.get("colsample_bytree", 1.0), reg_lambda=p.get("reg_lambda", 1.0), tree_method="hist", n_jobs=1, random_state=seed, scale_pos_weight=spw,
                  eval_metric="logloss")
        if p.get("es"):
            kw.update(n_estimators=2000, early_stopping_rounds=50, eval_metric="auc")
        return XGBClassifier(**kw)
    if fam == "lgbm":
        from lightgbm import LGBMClassifier
        kw = dict(n_estimators=int(p.get("n_estimators", 2000)), learning_rate=p["learning_rate"], num_leaves=int(p["num_leaves"]), min_child_samples=int(p["min_child_samples"]), colsample_bytree=p["colsample_bytree"],
                  subsample=p["subsample"], subsample_freq=1, reg_lambda=p["reg_lambda"], n_jobs=1, random_state=seed, scale_pos_weight=spw, verbose=-1)
        return LGBMClassifier(**kw)
    if fam == "cat":
        from catboost import CatBoostClassifier
        return CatBoostClassifier(depth=int(p["depth"]), learning_rate=p["learning_rate"], l2_leaf_reg=p["l2_leaf_reg"], iterations=int(p["iterations"]), thread_count=1, verbose=0, random_seed=seed, scale_pos_weight=spw)
    if fam == "rf":
        from sklearn.ensemble import RandomForestClassifier
        return RandomForestClassifier(n_estimators=int(p["n_estimators"]), max_depth=p.get("max_depth"), min_samples_leaf=int(p["min_samples_leaf"]), max_features=p["max_features"],
                                      class_weight=None if p.get("class_weight") == "none" else "balanced_subsample", n_jobs=1, random_state=seed)
    if fam == "lr":
        from sklearn.linear_model import LogisticRegression
        pen = p["penalty"]
        if pen == "l2":
            return LogisticRegression(C=p["C"], penalty="l2", solver="lbfgs", max_iter=300, class_weight=None if p.get("class_weight") == "none" else "balanced")
        kw = dict(C=p["C"], solver="saga", max_iter=150, tol=1e-3, class_weight=None if p.get("class_weight") == "none" else "balanced")
        if pen == "l1":
            return LogisticRegression(penalty="l1", **kw)
        return LogisticRegression(penalty="elasticnet", l1_ratio=float(pen[4:]), **kw)
    if fam == "mlp":
        from sklearn.neural_network import MLPClassifier
        return MLPClassifier(hidden_layer_sizes=tuple(p["hidden"]), alpha=p["alpha"], learning_rate_init=p["learning_rate"], batch_size=512, max_iter=40, early_stopping=True, n_iter_no_change=4,
                             random_state=seed)
    raise ValueError(fam)


def needs_impute(fam):
    return fam in ("rf", "lr", "mlp")


def fit_predict(fam, p, seed, Xtr, ytr, swtr, Xp_list):
    """Fit one binary model; return the chances of each matrix of Xp_list."""
    if needs_impute(fam):
        med = np.nanmedian(Xtr, axis=0)
        med = np.where(np.isnan(med), 0.0, med)

        def prep(A):
            A = np.where(np.isnan(A), med[None, :], A)
            return A
        Xtr = prep(Xtr)
        Xp_list = [prep(A) for A in Xp_list]
        if fam in ("lr", "mlp"):
            mu, sd = Xtr.mean(0), Xtr.std(0)
            sd = np.where(sd > 0, sd, 1.0)
            Xtr = (Xtr - mu) / sd
            Xp_list = [(A - mu) / sd for A in Xp_list]
            Xtr, Xp_list = np.clip(Xtr, -8, 8).astype(np.float32), [np.clip(A, -8, 8).astype(np.float32) for A in Xp_list]
    if fam == "mlp":                                                # oversample the positives to 20% of the rows (sklearn's MLP has no class weights)
        pos = np.flatnonzero(ytr == 1)
        neg = np.flatnonzero(ytr == 0)
        want = int(0.2 * len(neg) / 0.8)
        rep = max(1, int(np.ceil(want / max(len(pos), 1))))
        idx = np.concatenate([neg] + [pos] * min(rep, 30))
        Xtr, ytr = Xtr[idx], ytr[idx]
        swtr = None
    m = model_for(fam, p, ytr, seed)
    kw = {} if swtr is None or fam in ("mlp",) else {"sample_weight": swtr}
    if fam in ("xgb", "lgbm") and p.get("es"):
        rng = np.random.RandomState(seed)
        va = rng.rand(len(ytr)) < 0.1
        if fam == "xgb":
            m.fit(Xtr[~va], ytr[~va], eval_set=[(Xtr[va], ytr[va])], verbose=False, **({"sample_weight": swtr[~va]} if swtr is not None else {}))
        else:
            import lightgbm as lgb
            m.fit(Xtr[~va], ytr[~va], eval_set=[(Xtr[va], ytr[va])], eval_metric="auc", callbacks=[lgb.early_stopping(50, verbose=False)], **({"sample_weight": swtr[~va]} if swtr is not None else {}))
    else:
        m.fit(Xtr, ytr, **kw)
    return [m.predict_proba(A)[:, 1].astype(np.float32) for A in Xp_list]


_G = {}


def _work(task):
    i, tr_idx, pred_idx, key = task
    G = _G
    t0 = time.time()
    ytr = G["Y"][tr_idx, i].astype(int)
    if ytr.sum() < 3 or (ytr == 0).sum() < 3:
        return key, i, np.full(len(pred_idx), np.nan, np.float32), 0.0
    sw = G["sw"][tr_idx] if G["sw"] is not None else None
    if G.get("balanced"):
        sw = np.where(ytr == 1, (ytr == 0).sum() / max(1, ytr.sum()), 1.0)
    out = fit_predict(G["fam"], G["p"], G["seed"], G["X"][tr_idx], ytr, sw, [G["X"][pred_idx]])[0]
    return key, i, out, time.time() - t0


def run_tasks(tasks, nproc):
    ctx = mp.get_context("fork")
    with ctx.Pool(nproc) as pool:
        return list(pool.imap_unordered(_work, tasks, chunksize=1))


# ------------------------------------------------------------------------------------------------ one fold
def sample_weights(F: Frame, idx, mode, p_ratio, weeks_end):
    """Training sample weights for the modes of C6 (None = none; the class balance is the scale_pos_weight inside the model)."""
    w = F.weight(idx, p_ratio)
    if mode in (None, "spw"):
        return None
    if mode == "frame":
        return w / w.mean()
    if mode.startswith("recency"):
        hl = float(mode.split("_")[1])
        age = (weeks_end - F.wk[idx]).astype(float)
        return 0.5 ** (age / hl)
    return None


def fold_fit(F: Frame, fold: str, colidx, fam="xgb", p=None, seed=0, ratio=TRAIN_RATIO, wmode=None, cal_weeks=4, nproc=None, issues=None, log=None, tlo_override=None, thi_shift=0):
    """Fits the per-issue models of one fold and returns the calibrated chances of its check rows.
    Returns dict: cal [n_check, NI], raw, check_idx, oof_idx, oof_cal (calibrated OOF chances of the last cal_weeks training weeks), fit_seconds."""
    p = dict(p or {})
    (tlo, thi), (clo, chi) = FOLDS[fold]
    thi = thi - int(thi_shift)                    # purge: the last `thi_shift` training weeks are left out (their labels reach into the check weeks)
    nproc = nproc or adaptive_nproc()
    tr = F.sel(tlo if tlo_override is None else int(tlo_override), thi, ratio)
    ck = F.sel(clo, chi, CHECK_RATIO)
    cols = np.asarray(colidx)
    rows_all = np.concatenate([tr, ck])
    Xs = np.ascontiguousarray(F.X[np.ix_(rows_all, cols)])
    pos_tr = np.arange(len(tr))
    pos_ck = len(tr) + np.arange(len(ck))
    wk_tr = F.wk[tr]
    pairs = []
    wks = sorted(set(wk_tr))
    last = wks[-cal_weeks:]
    for j in range(0, cal_weeks, 2):
        pairs.append(last[j:j + 2])
    sw = sample_weights(F, rows_all, wmode, ratio, thi)
    if wmode in ("frame", "balanced"):
        p["balance"] = "none"
    _G.clear()
    _G.update(X=Xs, Y=F.Y[rows_all], sw=sw, fam=fam, p=p, seed=seed, balanced=(wmode == "balanced"))
    tasks = []
    for i in (range(NI) if issues is None else issues):
        tasks.append((i, pos_tr, pos_ck, ("full", i)))
        for q, pr in enumerate(pairs):
            held = np.isin(wk_tr, pr)
            tasks.append((i, pos_tr[~held], pos_tr[held], ("oof", i, q)))
    # larger fits first
    t0 = time.time()
    res = run_tasks(tasks, nproc)
    raw = np.full((len(ck), NI), np.nan, np.float32)
    oof = np.full((len(tr), NI), np.nan, np.float32)
    secs = 0.0
    for key, i, out, s in res:
        secs += s
        if key[0] == "full":
            raw[:, i] = out
        else:
            held = np.isin(wk_tr, pairs[key[2]])
            oof[held, i] = out
    _G.clear()
    return calibrate(F, tr, ck, raw, oof, cal_weeks, ratio, secs, time.time() - t0)


def calibrate(F, tr, ck, raw, oof, cal_weeks, ratio, secs, wall, mode="isotonic", per_issue_mode=None):
    wk_tr = F.wk[tr]
    last = sorted(set(wk_tr))[-cal_weeks:]
    use = np.isin(wk_tr, last)
    w = F.weight(tr, ratio)
    cal = np.full(raw.shape, np.nan, np.float32)
    oofc = np.full((len(tr), NI), np.nan, np.float32)
    for i in range(NI):
        m = per_issue_mode[i] if per_issue_mode is not None else mode
        s, y = oof[use, i], F.Y[tr][use, i]
        ok = ~np.isnan(s)
        if m == "none" or ok.sum() < 10 or y[ok].sum() < 3:
            cal[:, i] = raw[:, i]
            oofc[use, i] = oof[use, i]
            continue
        if m == "platt":
            from sklearn.linear_model import LogisticRegression
            lr = LogisticRegression(C=1e6, max_iter=500).fit(np.log(np.clip(s[ok], 1e-6, 1 - 1e-6) / (1 - np.clip(s[ok], 1e-6, 1 - 1e-6)))[:, None], y[ok], sample_weight=w[use][ok])
            f = lambda a: lr.predict_proba(np.log(np.clip(a, 1e-6, 1 - 1e-6) / (1 - np.clip(a, 1e-6, 1 - 1e-6)))[:, None])[:, 1]
        else:
            iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(s[ok], y[ok], sample_weight=w[use][ok])
            f = iso.predict
        good = ~np.isnan(raw[:, i])
        cal[good, i] = f(raw[good, i])
        o = np.flatnonzero(use)[ok]
        oofc[o, i] = f(oof[o, i])
    return {"cal": cal, "raw": raw, "oof": oof, "oof_cal": oofc, "tr": tr, "ck": ck, "fit_seconds": secs, "wall_seconds": wall, "cal_weeks": cal_weeks}


# ------------------------------------------------------------------------------------------------ measures
class World:
    """The check rows of a fold, its scored tickets and the list machinery."""

    def __init__(self, F: Frame, ck, lo, hi):
        self.F, self.ck = F, ck
        self.sat = F.sat[ck]
        self.w = F.weight(ck, CHECK_RATIO)
        self.open = F.open[ck]
        self.n_el = {s: float(self.w[self.sat == s].sum()) for s in np.unique(self.sat)}
        self.idx = {s: np.flatnonzero(self.sat == s) for s in self.n_el}
        pos = np.full(len(F.rows), -1, int)
        pos[ck] = np.arange(len(ck))
        T = F.tick[(F.tick["wk"] >= lo) & (F.tick["wk"] <= hi)].reset_index(drop=True)
        T["r"] = np.where(T["row"] >= 0, pos[np.clip(T["row"].to_numpy(), 0, None)], -1)
        self.t = T
        self.has = T["r"].to_numpy() >= 0
        self.r0 = np.where(self.has, T["r"].to_numpy(), 0)
        self.flags = np.column_stack([T[f"t{i}"].to_numpy() for i in range(NI)])
        self.hours = T["hours"].to_numpy(float)
        self.pcs = pd.factorize(T["pc"])[0]

    def flagged(self, key, share):
        f = np.zeros(len(self.w))
        for s, idx in self.idx.items():
            order = idx[np.argsort(-key[idx], kind="mergesort")]
            order = order[np.isfinite(key[order])]
            if not len(order):
                continue
            budget = share / 100.0 * self.n_el[s]
            cum = np.cumsum(self.w[order])
            full = cum <= budget
            f[order[full]] = 1.0
            nxt = np.flatnonzero(~full)
            if len(nxt):
                j = nxt[0]
                prev = cum[j - 1] if j > 0 else 0.0
                f[order[j]] = max(0.0, min(1.0, (budget - prev) / self.w[order[j]]))
        return f

    def masked(self, cal):
        return np.where(self.open | np.isnan(cal), -np.inf, cal)

    def vectors(self, cal):
        M = self.masked(cal)
        order = np.argsort(-M, axis=1, kind="mergesort")
        R = np.empty_like(order)
        np.put_along_axis(R, order, np.arange(M.shape[1])[None, :].repeat(len(M), 0), axis=1)
        r = R[self.r0]
        h3 = (((self.flags & (r < 3)).any(1)) & self.has).astype(float)
        h1 = (((self.flags & (r == 0)).any(1)) & self.has).astype(float)
        named = np.argmax(M, axis=1)
        key = M[np.arange(len(M)), named]
        ok = self.flags[np.arange(len(self.r0)), named[self.r0]] & self.has
        out = {"h3": h3, "h1": h1}
        for k, sh in (("c025", 0.25), ("c1", 1.0), ("c5", 5.0)):
            out[k] = np.where(self.has, self.flagged(key, sh)[self.r0], 0.0) * ok
        return out

    def per_issue_vectors(self, cal, shares):
        """Per-issue lists: issue i gets shares[total][i] % of the eligible PCs; a ticket is caught when a list of one of its issues flags its PC."""
        M = self.masked(cal)
        out = {}
        for total, name in ((0.25, "c025"), (1.0, "c1"), (5.0, "c5")):
            sh = shares[total]
            caught = np.zeros(len(self.r0))
            for i in range(NI):
                if sh[i] > 0:
                    f = self.flagged(M[:, i], sh[i])
                    caught = np.maximum(caught, np.where(self.has, self.flags[:, i] * f[self.r0], 0.0))
            out[name] = caught
        return out


GRID = np.arange(0, 5.0 + 1e-9, 0.025)


def training_yield(F, tr, oof_cal, ratio, use_weeks):
    """[issues, len(GRID)]: positive training rows of the issue caught by its own top-share list, summed over the Saturdays of the OOF weeks."""
    out = np.zeros((NI, len(GRID)))
    sat = F.sat[tr]
    w = F.weight(tr, ratio)
    wk = F.wk[tr]
    for s in np.unique(sat[np.isin(wk, use_weeks)]):
        idx = np.flatnonzero(sat == s)
        n = w[idx].sum()
        for i in range(NI):
            sc = np.where(F.open[tr][idx, i] | np.isnan(oof_cal[idx, i]), -np.inf, oof_cal[idx, i])
            order = np.argsort(-sc, kind="mergesort")
            o = idx[order]
            o = o[np.isfinite(sc[order])]
            cum = np.cumsum(w[o]) / n * 100.0
            pos = np.cumsum(F.Y[tr][o, i].astype(float))
            j = np.searchsorted(cum, GRID, side="right")
            out[i] += np.where(j > 0, pos[np.clip(j - 1, 0, max(len(pos) - 1, 0))], 0.0)
    return out


def allocate(Y, total):
    step = GRID[1] - GRID[0]
    pos = np.zeros(NI, int)
    for _ in range(int(round(total / step))):
        gain = np.array([(Y[i, pos[i] + 1] - Y[i, pos[i]]) if pos[i] + 1 < Y.shape[1] else -1.0 for i in range(NI)])
        pos[np.argmax(gain)] += 1
    return pos * step


def worlds(F: Frame):
    out = {}
    for fold, (tr, ck) in FOLDS.items():
        out[fold] = World(F, F.sel(ck[0], ck[1], CHECK_RATIO), ck[0], ck[1])
    return out


# ------------------------------------------------------------------------------------------------ storage and intervals
def setting_key(choice, cand, params, fold, seed=0):
    return hashlib.sha1(json.dumps([choice, cand, params, fold, seed], sort_keys=True, default=str).encode()).hexdigest()[:16]


def load_scores(choice):
    p = SC / f"{choice}.jsonl"
    if not p.exists():
        return {}
    out = {}
    for line in p.read_text().splitlines():
        r = json.loads(line)
        out[r["key"]] = r
    return out


def save_score(choice, rec):
    with open(SC / f"{choice}.jsonl", "a") as f:
        f.write(json.dumps(rec, default=float) + "\n")


def save_vectors(key, vec, extra=None):
    np.savez_compressed(VEC / f"{key}.npz", **{k: v.astype(np.float32) for k, v in vec.items()})


def load_vectors(key):
    z = np.load(VEC / f"{key}.npz")
    return {k: z[k] for k in z.files}


def summarize(vec, W: World):
    sc = W.has
    return {f"{k}": float((v * sc).sum()) for k, v in vec.items()} | {"scorable": int(sc.sum())}


def resample_matrix(pcs_by_fold, nres=NRES, seed=7):
    """Poisson(1) multipliers per PC (shared by all folds and candidates, so differences are paired)."""
    rng = np.random.RandomState(seed)
    allpc = pd.Index(pd.unique(np.concatenate(list(pcs_by_fold.values()))))
    M = rng.poisson(1.0, size=(len(allpc), nres)).astype(np.float32)
    return allpc, M


class Pair:
    """Paired intervals over the tickets of the 3 folds pooled."""

    def __init__(self, worlds_):
        self.pc_all, self.M = resample_matrix({f: w.t["pc"].to_numpy() for f, w in worlds_.items()})
        self.pcrow = {f: self.pc_all.get_indexer(w.t["pc"].to_numpy()) for f, w in worlds_.items()}
        self.worlds = worlds_

    def pooled(self, vec_by_fold, key="h3"):
        """(sum, lo, hi) of the vector `key` pooled over the folds."""
        tot = np.zeros(NRES)
        s = 0.0
        for f, vec in vec_by_fold.items():
            v = vec[key]
            s += float(v.sum())
            tot += v.astype(np.float32) @ self.M[self.pcrow[f]]
        return s, float(np.percentile(tot, 2.5)), float(np.percentile(tot, 97.5))

    def diff(self, a_by_fold, b_by_fold, key="h3"):
        tot = np.zeros(NRES)
        s = 0.0
        for f in a_by_fold:
            v = (a_by_fold[f][key] - b_by_fold[f][key])
            s += float(v.sum())
            tot += v.astype(np.float32) @ self.M[self.pcrow[f]]
        return s, float(np.percentile(tot, 2.5)), float(np.percentile(tot, 97.5))
