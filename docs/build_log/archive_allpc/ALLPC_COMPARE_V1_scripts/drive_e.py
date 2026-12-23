"""allpc_compare_v1 driver E: C14 mixed design (detectors -> family scores -> fusion classifier) against the direct design.
Detectors work on the window summaries of the frame (not on daily values): robust z-score and CUSUM (build-up) with fleet baselines from the healthy training rows, ECOD, Isolation Forest, LOF (after PCA to 8), autoencoder (MLP).
12 families = the reading tables of the frame. Settings per detector are REDUCED (4 / 2 / 1 / 3 / 2 / 2) and chosen by stability: mean Spearman correlation of the scores of three fits (one per fold's training rows) on a common evaluation set.
Fusion: F1 = 12 family scores, F2 = F1 + profile, F3 = F2 + history; XGBoost step-16 setting unless stated. Run: drive_e.py detect | fuse"""
import json, sys, time, copy, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "docs/build_log/ALLPC_COMPARE_V1_scripts"))
import multiprocessing as mp
import numpy as np, pandas as pd
from scipy.stats import spearmanr
import kit as KT, runner as R, common2 as K, structs as S

SET = {"rz": [{"agg": "max", "cap": 5}, {"agg": "top3", "cap": 5}, {"agg": "top10", "cap": 5}, {"agg": "top10", "cap": 10}], "cusum": [{"agg": "top3", "cap": 5}, {"agg": "top10", "cap": 5}],
       "ecod": [{}], "iforest": [{"n": 100, "feat": 1.0}, {"n": 300, "feat": 1.0}, {"n": 300, "feat": 0.5}], "lof": [{"k": 20}, {"k": 50}], "ae": [{"h": (32, 8, 32)}, {"h": (64, 16, 64)}]}
FIT_N = {"lof": 8000, "ae": 12000}
_G = {}


def families(F):
    fam = {}
    for c in F.groups["CORE"] + F.groups["EVENTS"] + F.groups["NEW"]:
        if c.startswith("core__"):
            f = "core"
        elif c.startswith("ev__"):
            f = "events"
        elif c.startswith("se__"):
            f = "system_events"
        elif c.startswith("hc_"):
            f = "changes"
        else:
            f = re.match(r"nw_([a-z0-9_]+?)__", c).group(1)
        fam.setdefault(f, []).append(c)
    return fam


def prep(A, med, scale):
    Z = (A - med) / scale
    return np.clip(np.nan_to_num(Z, nan=0.0, posinf=10, neginf=-10), -10, 10).astype(np.float32)


def score_task(t):
    fam, det, p, fit_idx, sc_idx = t
    X = _G["X"][:, _G["cols"][fam]]
    A = X[fit_idx]
    med = np.nanmedian(A, axis=0)
    med = np.where(np.isnan(med), 0.0, med)
    mad = np.nanmedian(np.abs(A - med), axis=0) * 1.4826
    sd = np.nanstd(A, axis=0)
    scale = np.where(mad > 1e-9, mad, np.where(sd > 1e-9, sd, 1.0))
    B = X[sc_idx]
    if det in ("rz", "cusum"):
        if det == "cusum":
            names = _G["names"][fam]
            core = fam == "core"
            if core:
                cj = [j for j, n in enumerate(names) if n.endswith("_cusum")]
                A2, B2 = A[:, cj], B[:, cj]
            else:
                mx = [j for j, n in enumerate(names) if n.endswith("_max")]
                mean_of = {n[:-4]: j for j, n in enumerate(names) if n.endswith("_mean")}
                pairs = [(j, mean_of[names[j][:-4]]) for j in mx if names[j][:-4] in mean_of]
                if not pairs:
                    return fam, np.zeros(len(sc_idx), np.float32)
                A2 = np.column_stack([A[:, a] - A[:, b] for a, b in pairs]); B2 = np.column_stack([B[:, a] - B[:, b] for a, b in pairs])
            m2 = np.nanmedian(A2, axis=0); m2 = np.where(np.isnan(m2), 0, m2)
            s2 = np.nanmedian(np.abs(A2 - m2), axis=0) * 1.4826
            s2 = np.where(s2 > 1e-9, s2, np.where(np.nanstd(A2, axis=0) > 1e-9, np.nanstd(A2, axis=0), 1.0))
            Z = np.abs(prep(B2, m2, s2))
        else:
            Z = np.abs(prep(B, med, scale))
        Z = np.minimum(Z, p["cap"])
        Zs = -np.sort(-Z, axis=1)
        k = {"max": 1, "top3": 3, "top10": 10}[p["agg"]]
        return fam, Zs[:, :min(k, Zs.shape[1])].mean(axis=1).astype(np.float32)
    Af, Bf = prep(A, med, scale), prep(B, med, scale)
    rng = np.random.RandomState(0)
    if det in FIT_N and len(Af) > FIT_N[det]:
        Af = Af[rng.choice(len(Af), FIT_N[det], replace=False)]
    if det == "ecod":
        from pyod.models.ecod import ECOD
        m = ECOD().fit(Af)
        return fam, m.decision_function(Bf).astype(np.float32)
    if det == "iforest":
        from sklearn.ensemble import IsolationForest
        m = IsolationForest(n_estimators=p["n"], max_samples=min(4096, len(Af)), max_features=p["feat"], random_state=0, n_jobs=1).fit(Af)
        return fam, (-m.score_samples(Bf)).astype(np.float32)
    if det == "lof":
        from sklearn.decomposition import PCA
        from sklearn.neighbors import LocalOutlierFactor
        pca = PCA(n_components=min(8, Af.shape[1]), random_state=0).fit(Af)
        m = LocalOutlierFactor(n_neighbors=p["k"], novelty=True, n_jobs=1).fit(pca.transform(Af))
        out = np.zeros(len(Bf), np.float32)
        for a in range(0, len(Bf), 20000):
            out[a:a + 20000] = -m.score_samples(pca.transform(Bf[a:a + 20000]))
        return fam, out
    if det == "ae":
        from sklearn.neural_network import MLPRegressor
        m = MLPRegressor(hidden_layer_sizes=tuple(p["h"]), max_iter=25, early_stopping=False, random_state=0, batch_size=512).fit(Af, Af)
        return fam, ((m.predict(Bf) - Bf) ** 2).mean(axis=1).astype(np.float32)
    raise ValueError(det)


def _init_worker(path, cols, names):
    _G.clear()
    _G.update(X=np.load(path, mmap_mode="r"), cols=cols, names=names)


def run_scores(F, fam, det, p, fit_idx, sc_idx, nproc=None):
    """Workers are spawned (fresh interpreters) and read the inputs from a memory-mapped file: forked workers hang once the parent has used BLAS / OpenMP threads."""
    xp = K.RES / "frame" / "base" / "X_f32.npy"
    if not xp.exists():
        np.save(xp, F.X)
    cols = {f: F.colidx(c) for f, c in fam.items()}
    names = {f: c for f, c in fam.items()}
    tasks = [(f, det, p, fit_idx, sc_idx) for f in fam]
    with mp.get_context("spawn").Pool(nproc or KT.adaptive_nproc(), initializer=_init_worker, initargs=(str(xp), cols, names)) as pool:
        res = dict(pool.map(score_task, tasks, chunksize=1))
    return np.column_stack([res[f] for f in fam])


def fit_rows(F, fold):
    (tlo, thi), _ = KT.FOLDS[fold]
    tr = F.sel(tlo, thi, KT.TRAIN_RATIO)
    h = tr[F.rank[tr] >= 0]
    rng = np.random.RandomState(1)
    return tr, h[rng.permutation(len(h))[:20000]]


def detect():
    F = KT.frame("base")
    fam = families(F)
    K.log(f"C14 families: { {f: len(c) for f, c in fam.items()} }")
    _, (clo, chi) = KT.FOLDS["fold3"]
    ck3 = F.sel(clo, chi, KT.CHECK_RATIO)
    ev = ck3[np.random.RandomState(2).permutation(len(ck3))[:4000]]
    out = KT.SC.parent / "c14_stability.json" if False else K.RES / "c14_stability.json"
    stab = json.loads(out.read_text()) if out.exists() else {}
    for det, plist in SET.items():
        for j, p in enumerate(plist):
            key = f"{det}#{j}"
            if key in stab:
                continue
            t0 = time.time()
            S_ = []
            for fold in ("fold1", "fold2", "fold3"):
                tr, fit = fit_rows(F, fold)
                S_.append(run_scores(F, fam, det, p, fit, ev))
            cors = []
            for fi in range(len(fam)):
                for a, b in ((0, 1), (0, 2), (1, 2)):
                    cors.append(spearmanr(S_[a][:, fi], S_[b][:, fi]).correlation)
            stab[key] = {"det": det, "params": p, "stability": float(np.nanmean(cors)), "seconds": time.time() - t0}
            out.write_text(json.dumps(stab, default=str))
            K.log(f"C14 stability {key} {p}: {stab[key]['stability']:.4f} ({stab[key]['seconds']:.0f} s)")
    best = {}
    for det in SET:
        c = [(v["stability"], k) for k, v in stab.items() if v["det"] == det]
        best[det] = max(c)[1]
    (K.RES / "c14_best.json").write_text(json.dumps(best))
    # final family scores per detector and fold (fit rows of the fold; score the training rows at ratio 20 and the check rows at ratio 50)
    for det, key in best.items():
        p = stab[key]["params"]
        for fold in ("fold1", "fold2", "fold3"):
            f = K.RES / "c14_scores" / f"{det}_{fold}.npy"
            if f.exists():
                continue
            f.parent.mkdir(exist_ok=True)
            (tlo, thi), (clo, chi) = KT.FOLDS[fold]
            tr, fit = fit_rows(F, fold)
            ck = F.sel(clo, chi, KT.CHECK_RATIO)
            allr = np.concatenate([tr, ck])
            sc = run_scores(F, fam, det, p, fit, allr)
            M = np.full((len(F.rows), len(fam)), np.nan, np.float32)
            M[allr] = sc
            np.save(f, M)
            K.log(f"C14 family scores {det} {fold} saved")


def fuse(sets=("F3",), dets=None, clf=("xgb", {}, "step-16 XGBoost"), tag=""):
    F = KT.frame("base")
    W = R.worlds("base")
    fam = families(F)
    best = json.loads((K.RES / "c14_best.json").read_text())
    g = F.groups
    for det in (dets or list(best)):
        for st in sets:
            cand = f"mixed {det} {st} {clf[2]}{tag}"
            for fold in ("fold1", "fold2", "fold3"):
                pj = {"det": det, "set": st, "clf": clf[0], **clf[1]}
                key = KT.setting_key("C14_mixed", cand, pj, fold)
                if key in KT.load_scores("C14_mixed"):
                    continue
                M = np.load(K.RES / "c14_scores" / f"{det}_{fold}.npy")
                F2 = copy.copy(F)
                F2.X = np.hstack([F.X, M])
                base_n = F.X.shape[1]
                ci = list(base_n + np.arange(M.shape[1]))
                if st in ("F2", "F3"):
                    ci += list(F.colidx(g["PROFILE"] + g["PLATFORM"]))
                if st == "F3":
                    ci += list(F.colidx(g["HISTORY"]))
                r = KT.fold_fit(F2, fold, np.array(ci), clf[0], dict(clf[1]), 0, KT.TRAIN_RATIO, None, 4)
                S.record("C14_mixed", cand, pj, fold, W[fold].vectors(r["cal"]), W[fold], r["fit_seconds"], len(ci), len(r["tr"]))
                del F2


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "detect":
        detect()
    elif a == "fuse":
        fuse(sets=tuple(sys.argv[2].split(",")) if len(sys.argv) > 2 else ("F3",))
