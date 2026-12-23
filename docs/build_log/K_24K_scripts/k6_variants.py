"""24-K: variants of the kept direct model on the WEEKLY frame (every eligible PC of each validation Saturday; 1,346 scorable tickets).
Same pipeline as ew.direct_daily.score.weekly_models / ew.final_v1.score_direct, no setting changed:
  training rows = frame_v3b rows W22-W31 with inputs built by the kernels (F.build_pairs), fitted without weights, 8 issues x (5 out-of-fold fits + 1 full fit), isotonic on the out-of-fold scores of W28-W31 (rows weighted), seed 0 unless a seed is the variant.
REFITS (all listed in K_24K.md): every variant below except 'A4_saved' (saved weekly boosters) and 'A3r_saved' (saved weekly boosters).
Stages: python k6_variants.py prep | fit <wave> | score <wave> | eval     (resumable; outputs models/k_24k/variants/<name>/, models/k_24k/scores/<name>/chunk*.parquet, reports/k_24k/item_variants_*.csv)"""
import os, sys, time, json, shutil, pickle
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; os.chdir(ROOT); sys.path.insert(0, str(ROOT / "src"))
os.environ["EW_MIXED_CONTEST"] = "mixed_v2"
import numpy as np, pandas as pd, joblib
from ew import algos
from ew.direct_daily import features as F, score as SCR, settings as DS, eligible as EL, alerts as AL, step0 as S0
from ew.final_v1 import settings as S, lift, score_direct as SD
from ew.frame_v3b import settings as FS, static as SC, rows as RW
T0 = time.time(); lg = lambda m: print(f"[{time.time()-T0:6.0f} s] {m}", flush=True)
MOD = ROOT / "models/k_24k"; VD = MOD / "variants"; SDIR = MOD / "scores"; OUT = ROOT / "reports/k_24k"
for d in (VD, SDIR): d.mkdir(parents=True, exist_ok=True)
assert shutil.disk_usage(ROOT).free / 1e9 >= 5
K = 8
plan = F.Plan(1)
G = {"READ": ["CORE", "EVENTS", "NEW"], "PROFILE": ["PROFILE"], "HISTORY": ["HISTORY"], "PH": ["PROFILE", "HISTORY"], "A4": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]}
def cols_of(groups): return [c for g in groups for c in plan.group_cols[g]]
# name: (groups, classifier plug, setting for compare_v1 plugs or None, seed, healthy_half)
VARIANTS = {
    "A4_seed1": ("A4", "xgboost", None, 1, False), "A4_seed2": ("A4", "xgboost", None, 2, False), "A4_seed3": ("A4", "xgboost", None, 3, False), "A4_seed4": ("A4", "xgboost", None, 4, False),
    "sig_readings_only": ("READ", "xgboost", None, 0, False), "sig_profile_only": ("PROFILE", "xgboost", None, 0, False), "sig_history_only": ("HISTORY", "xgboost", None, 0, False), "sig_profile_history": ("PH", "xgboost", None, 0, False),
    "healthy_half": ("A4", "xgboost", None, 0, True),
    "alg_random_forest": ("A4", "random_forest", ("RF", 3), 0, False), "alg_xgboost_retuned": ("A4", "xgboost_es", ("XGB", 3), 0, False), "alg_lightgbm": ("A4", "lightgbm", ("LGBM", 1), 0, False), "alg_mlp": ("A4", "mlp", ("MLP", 3), 0, False),
    "alg_logistic_regression": ("A4", "logistic_saga", ("LR", 0), 0, False),
}
WAVES = {1: ["A4_seed1", "A4_seed2", "A4_seed3", "A4_seed4", "sig_readings_only", "sig_profile_only", "sig_history_only", "sig_profile_history", "healthy_half"],
         2: ["alg_lightgbm", "alg_random_forest", "alg_xgboost_retuned", "alg_mlp"], 3: ["alg_logistic_regression"]}


def prep():
    if (MOD / "weekly_train_X.npy").exists():
        return
    P = FS.load_population(); L = SC.long_tickets(P, SC.open_forever(P)); con = F.connect()
    rows = RW.load_rows(1, "train").reset_index(drop=True); pcs = np.array(sorted(rows["pc_key"].unique())); names = plan.base_names()
    X = np.full((len(rows), len(names)), np.nan, dtype=np.float32)
    for ci in range(int(np.ceil(len(pcs) / 30000))):
        cp = set(pcs[ci * 30000:(ci + 1) * 30000]); m = rows["pc_key"].isin(cp).to_numpy()
        df = F.build_pairs(plan, con, rows.loc[m, "pc_key"].to_numpy(), pd.DatetimeIndex(rows.loc[m, "ref_day"]), L, with_rc=False)
        X[np.flatnonzero(m)] = df[names].to_numpy(np.float32); lg(f"train inputs chunk {ci + 1}")
    np.save(MOD / "weekly_train_X.npy", X); rows.to_parquet(MOD / "weekly_train_rows.parquet", index=False); (MOD / "weekly_train_names.json").write_text(json.dumps(names))
    lg("train matrix saved")


def load_train():
    X = np.load(MOD / "weekly_train_X.npy", mmap_mode="r"); rows = pd.read_parquet(MOD / "weekly_train_rows.parquet"); names = json.loads((MOD / "weekly_train_names.json").read_text())
    return X, rows, {n: j for j, n in enumerate(names)}


def build_clf(plug, spec, seed, cols):
    if spec is None:
        return algos.build("classifier", plug, None, seed)
    from ew.compare_v1 import clf as CL
    algo, si = spec; setting = CL.settings_of(algo)[si] if hasattr(CL, "settings_of") else None
    params = CL.setting_params(algo, setting, "direct", cols)
    return algos.build("classifier", plug, params, seed)


def fit(name):
    d = VD / name
    if (d / "done.json").exists():
        return
    d.mkdir(exist_ok=True); groups, plug, spec, seed, half = VARIANTS[name]
    X, rows, pos = load_train(); cols = cols_of(G[groups]); Xs = np.asarray(X[:, [pos[c] for c in cols]], dtype=float)
    wk = rows["wk"].to_numpy(); wt = rows["weight"].to_numpy(float); folds = FS.fv()["oof_folds"]
    keepr = np.ones(len(rows), bool)
    if half:                                                    # healthy rows 10 per case: every second healthy row dropped (deterministic), weights of the kept ones doubled
        healthy = ~rows[[f"t{i}" for i in range(K)]].to_numpy(bool).any(1); rng = np.random.RandomState(0)
        drop = healthy & (rng.rand(len(rows)) < 0.5); keepr = ~drop; wt = np.where(healthy, wt * 2.0, wt)
    Xs, wk, wt, rws = Xs[keepr], wk[keepr], wt[keepr], rows[keepr].reset_index(drop=True)
    oof = np.full((len(rws), K), np.nan); models = {}; t0 = time.time()
    JOBS = int(os.environ.get("K6_JOBS", "1")); fl = list(folds.items())
    Y = [rws[f"t{i}"].to_numpy(int) for i in range(K)]
    def task(i, f):                                              # one of the 48 independent fits of an issue (f = fold index or -1 for the full fit)
        if f < 0:
            return i, f, build_clf(plug, spec, seed, cols).fit(Xs, Y[i]), None
        held = np.isin(wk, fl[f][1])
        if not (held.any() and (~held).any()):
            return i, f, None, None
        return i, f, None, (held, build_clf(plug, spec, seed, cols).fit(Xs[~held], Y[i][~held]).predict_proba(Xs[held]))
    jobs = [(i, f) for i in range(K) for f in [-1] + list(range(len(fl)))]
    if JOBS > 1:
        from joblib import Parallel, delayed
        results = Parallel(n_jobs=JOBS, backend="loky")(delayed(task)(i, f) for i, f in jobs)
    else:
        results = []
        for i, f in jobs:
            results.append(task(i, f))
            if f == len(fl) - 1:
                lg(f"[{name}] issue {i} done ({time.time() - t0:.0f} s)")
    for i, f, m, o_ in results:
        if m is not None:
            models[i] = m
        if o_ is not None:
            oof[o_[0], i] = o_[1]
    o = pd.DataFrame({"wk": wk, "weight": wt, **{f"t{i}": rws[f"t{i}"].to_numpy() for i in range(K)}, **{f"oof_{i}": oof[:, i] for i in range(K)}})
    iso = {}
    for i in range(K):
        f = S0.fit_iso(o, i, [28, 29, 30, 31]); iso[str(i)] = None if f is None else {"x": f.X_thresholds_.tolist(), "y": f.y_thresholds_.tolist()}
    joblib.dump(models, d / "models.joblib"); (d / "isotonic.json").write_text(json.dumps(iso)); (d / "columns.json").write_text(json.dumps(cols))
    (d / "done.json").write_text(json.dumps({"name": name, "groups": groups, "plug": plug, "spec": spec, "seed": seed, "healthy_half": half, "n_rows": int(len(rws)), "n_inputs": len(cols), "seconds": time.time() - t0}))
    lg(f"[{name}] fitted and saved ({time.time() - t0:.0f} s)")


def score(names):
    sats = list(pd.to_datetime(["2026-08-08", "2026-08-15", "2026-08-22", "2026-08-29", "2026-09-05"]))
    lift.apply(sats)
    u = EL.universe(); elig = np.load(ROOT / "results/final_v1/scores/validation_v2/eligible.npy"); pcs_all = np.flatnonzero(elig.any(1)); n_chunks = int(np.ceil(len(pcs_all) / SD.CHUNK_PCS))
    todo = [n for n in names if not (SDIR / n / "done").exists()]
    if not todo:
        return
    M = {}
    for n in todo:
        (SDIR / n).mkdir(exist_ok=True)
        if n in ("A3r_saved", "A4_saved"):
            M[n] = ("saved", SCR.WeeklyBoosters(n.split("_")[0]), AL.Calibrators("last4"), n.split("_")[0])
        else:
            d = VD / n; M[n] = ("fit", joblib.load(d / "models.joblib"), json.loads((d / "isotonic.json").read_text()), json.loads((d / "columns.json").read_text()))
    P = FS.load_population(); L = SC.long_tickets(P, SC.open_forever(P)); con = F.connect()
    kept_names = json.loads((DS.sub("train") / "names.json").read_text())["names"]; name_pos = {n: j for j, n in enumerate(kept_names)}
    first = min(sats) - pd.Timedelta(days=S.SPAN); last = max(sats) - pd.Timedelta(days=1)
    for ci in range(n_chunks):
        if all((SDIR / n / f"chunk{ci}.parquet").exists() for n in todo):
            continue
        t0 = time.time(); pc_idx = pcs_all[ci * SD.CHUNK_PCS:(ci + 1) * SD.CHUNK_PCS]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, last); frames = {n: [] for n in todo}
        for j, s in enumerate(sats):
            pl = np.flatnonzero(elig[pc_idx, j]); m = len(pl)
            if m == 0:
                continue
            rws = pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": s}); stat = F.static_features(plan, con, rws, L)
            end = np.full(m, (s - first).days); st = F.window_stats(plan, arrays, pl, end); read, rnames = F.assemble(plan, st, m, True); rpos = {n_: k for k, n_ in enumerate(rnames)}
            X = np.full((m, len(kept_names)), np.nan, dtype=np.float32)
            for n_, k in rpos.items():
                if n_ in name_pos:
                    X[:, name_pos[n_]] = read[:, k]
            for n_ in stat.columns:
                if n_ in name_pos:
                    X[:, name_pos[n_]] = stat[n_].to_numpy(np.float32)
            keys = u[pc_idx[pl]].to_numpy()
            for n in todo:
                mm = M[n]
                if mm[0] == "saved":
                    B, cal = mm[1], mm[2]; dm = SCR.prep(X[:, [name_pos[c] for c in B.names]], B.med, B.native)
                    raw = np.column_stack([B.b[i].predict(dm) for i in range(K)]).astype(np.float32); c = cal.cal_weekly(mm[3], raw)
                else:
                    models, iso, cols = mm[1], mm[2], mm[3]; Xs = X[:, [name_pos[c_] for c_ in cols]].astype(float)
                    raw = np.column_stack([models[i].predict_proba(Xs) for i in range(K)]).astype(np.float32)
                    c = np.column_stack([AL.Calibrators.apply(iso[str(i)], raw[:, i]) for i in range(K)])
                frames[n].append(pd.DataFrame({"pc_key": keys, "day": s, **{f"raw_{i}": raw[:, i] for i in range(K)}, **{f"cal_{i}": c[:, i] for i in range(K)}}))
        for n in todo:
            pd.concat(frames[n], ignore_index=True).to_parquet(SDIR / n / f"chunk{ci}.parquet", index=False, compression="zstd")
        lg(f"score chunk {ci + 1}/{n_chunks} for {len(todo)} variants in {time.time() - t0:.0f} s")
    for n in todo:
        (SDIR / n / "done").write_text("ok")


if __name__ == "__main__":
    a = sys.argv[1]
    if a == "prep":
        prep()
    elif a == "fit":
        for n in WAVES[int(sys.argv[2])]:
            fit(n)
    elif a == "score":
        score(WAVES[int(sys.argv[2])] + (["A3r_saved", "A4_saved"] if int(sys.argv[2]) == 1 else []))
