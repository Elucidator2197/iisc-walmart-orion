"""Scoring of every scorable PC on every validation day (3 Aug to 6 Sep 2026; W32-W36) for all model families, in chunks of PCs.

For a chunk of PCs the reading tables are read once for the whole range (21 Jun to 5 Sep), the window statistics of each alert day come from the numba kernels, the static inputs (PROFILE, HISTORY,
PRESENCE, change counts) per week of alert days; the input matrix of a day is imputed once per family and given to the 24 boosters of the family (3 windows x 8 issues). The weekly Saturday models of
step 16 (A3r, A4: refitted on the frame_v3b training rows with the same setting and seed, see `weekly_models`) score the five Saturdays on the same matrices. Only raw scores are kept
(results/direct_daily_v1/scores/chunk<c>/*.npy): float32, rows sorted by alert day. Nothing dated after 6 Sep is read; the test and live weeks are never scored.
"""

from __future__ import annotations

import json
import time
from datetime import timedelta
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import xgboost as xgb

from ew import algos
from ew.direct import data as DT
from ew.direct import pipeline as PL
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import settings as S
from ew.direct_daily import train as TR
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

CHUNK_PCS = 30000
WEEKLY_SETS = {"A3r": ["CORE", "EVENTS", "NEW", "PROFILE"], "A4": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]}
VAL_DAYS = S.days(S.VAL_FIRST, S.VAL_LAST)


def sdir():
    return S.sub("scores")


def wdir(s: str):
    return S.sub(f"models/weekly_{s}")


# ------------------------------------------------------------------------------------------------ weekly Saturday models (step 16, refitted)
def weekly_models(log=S.log) -> None:
    """The weekly Saturday models of step 16 (A3r, A4: XGBoost, the same setting and seed, the same frame_v3b training rows and labels), fitted on inputs built by the SAME code as the daily models
    (ew.direct_daily.features: numba kernels), so that weekly and daily lists differ in cadence and not in numerical detail. (Fitted on the frame builder's inputs the models reproduce the stored
    step-16 scores exactly, but scored on kernel inputs 18% of the rows move by a small amount: a value that sits on a split threshold falls on the other side when the window mean is accumulated in
    float64 instead of float32.) Five out-of-fold fits by the frame's weeks give the isotonic functions (all / last four training weeks). Files: results/direct_daily_v1/models/weekly_<set>/."""
    from ew.direct import data as DT0
    from ew.direct_daily import step0 as S0
    from ew.frame_v3b import rows as RW
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    rows = RW.load_rows(1, "train").reset_index(drop=True)
    pcs = np.array(sorted(rows["pc_key"].unique()))
    X = np.full((len(rows), len(plan.base_names())), np.nan, dtype=np.float32)
    names = plan.base_names()
    for ci in range(int(np.ceil(len(pcs) / 30000))):
        cp = set(pcs[ci * 30000:(ci + 1) * 30000])
        m = rows["pc_key"].isin(cp).to_numpy()
        df = F.build_pairs(plan, con, rows.loc[m, "pc_key"].to_numpy(), pd.DatetimeIndex(rows.loc[m, "ref_day"]), L, with_rc=False)
        X[np.flatnonzero(m)] = df[names].to_numpy(np.float32)
        log(f"weekly models: inputs of chunk {ci + 1} built")
    pos = {n: j for j, n in enumerate(names)}
    folds = FS.fv()["oof_folds"]
    wk = rows["wk"].to_numpy()
    wt = rows["weight"].to_numpy(float)
    for s, groups in WEEKLY_SETS.items():
        d = wdir(s)
        cols = [c for g in groups for c in plan.group_cols[g]]
        Xs = X[:, [pos[c] for c in cols]].astype(float)
        iso = {"all": {}, "last4": {}}
        oof = np.full((len(rows), S.K), np.nan)
        for i in range(S.K):
            y = rows[f"t{i}"].to_numpy(int)
            clf = algos.build("classifier", "xgboost", None, S.SEED).fit(Xs, y)
            clf.booster().save_model(str(d / f"i{i}.ubj"))
            if i == 0:
                np.save(d / "medians.npy", clf.imp.statistics_.astype(np.float32))
            for fold, weeks in folds.items():
                held = np.isin(wk, weeks)
                c2 = algos.build("classifier", "xgboost", None, S.SEED).fit(Xs[~held], y[~held])
                oof[held, i] = c2.predict_proba(Xs[held])
        o = pd.DataFrame({"wk": wk, "weight": wt, **{f"t{i}": rows[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
        for i in range(S.K):
            for variant, weeks in (("all", list(range(22, 32))), ("last4", [28, 29, 30, 31])):
                f = S0.fit_iso(o, i, weeks)
                iso[variant][str(i)] = None if f is None else {"x": f.X_thresholds_.tolist(), "y": f.y_thresholds_.tolist()}
        (d / "columns.json").write_text(json.dumps({"names": cols}))
        (d / "isotonic.json").write_text(json.dumps(iso))
        log(f"weekly models {s}: fitted on kernel inputs with 5 out-of-fold folds")


class Boosters:
    def __init__(self, family: str):
        d = TR.mdir(family)
        meta = json.loads((d / "columns.json").read_text())
        self.names = meta["names"]
        self.native = np.array(meta["native_missing"], dtype=int)
        self.med = np.load(d / "medians.npy")
        self.b: Dict[Tuple[int, int], xgb.Booster] = {}
        for wi, w in enumerate(S.WINDOWS):
            for i in range(S.K):
                p = d / f"w{w}_i{i}.ubj"
                if p.exists():
                    b = xgb.Booster()
                    b.load_model(str(p))
                    b.set_param({"nthread": 12})
                    self.b[(wi, i)] = b


class WeeklyBoosters:
    def __init__(self, s: str):
        d = wdir(s)
        self.names = json.loads((d / "columns.json").read_text())["names"]
        self.native = np.array([], dtype=int)
        self.med = np.load(d / "medians.npy")
        self.b = {}
        for i in range(S.K):
            b = xgb.Booster()
            b.load_model(str(d / f"i{i}.ubj"))
            b.set_param({"nthread": 12})
            self.b[i] = b


def prep(Xs: np.ndarray, med: np.ndarray, native: np.ndarray) -> xgb.DMatrix:
    Xp = np.array(Xs, dtype=np.float32, copy=True)
    miss = np.isnan(Xp)
    if len(native):
        miss[:, native] = False
    r, c = np.nonzero(miss)
    Xp[r, c] = med[c]
    return xgb.DMatrix(Xp, missing=np.nan)


def estimate(n_pcs: int) -> Dict[str, float]:
    return {"chunks": int(np.ceil(n_pcs / CHUNK_PCS)), "seconds": float(np.ceil(n_pcs / CHUNK_PCS) * 35 * 22.0 + 600), "disk_gb": 5.5}


def score_all(families: List[str], log=S.log, only_chunks=None, max_chunks=None) -> None:
    S.check_disk("score")
    u = EL.universe()
    cnt, scor = EL.scorable()
    val = scor[:, EL.VAL_AD0:]                                        # [PC, 35]
    pcs_all = np.flatnonzero(val.any(1))
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    fams = {f: Boosters(f) for f in families}
    wk = {s: WeeklyBoosters(s) for s in WEEKLY_SETS}
    kept_names = json.loads((S.sub("train") / "names.json").read_text())["names"]
    name_pos = {n: j for j, n in enumerate(kept_names)}
    n_chunks = int(np.ceil(len(pcs_all) / CHUNK_PCS))
    e = estimate(len(pcs_all))
    log(f"scoring: {len(pcs_all):,} PCs scorable on at least one validation day in {n_chunks} chunks; families {families}; estimate about {e['seconds'] / 3600:.1f} h and {e['disk_gb']:.1f} GB of disk; free disk {S.free_gb():.1f} GB")
    sat = [j for j, d in enumerate(VAL_DAYS) if d.weekday() == 5]
    first = S.VAL_FIRST - timedelta(days=S.SPAN)
    for ci in range(n_chunks):
        if only_chunks is not None and ci not in only_chunks:
            continue
        if max_chunks is not None and ci >= max_chunks:
            break
        out = sdir() / f"chunk{ci}"
        if (out / "done").exists():
            continue
        out.mkdir(parents=True, exist_ok=True)
        S.check_disk(f"score chunk {ci}")
        t0 = time.time()
        pc_idx = pcs_all[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, S.VAL_LAST - timedelta(days=1))
        t_read = time.time() - t0
        sc_c = val[pc_idx]                                            # [n, 35]
        res_pc, res_ad, res_raw = [], [], {f: [] for f in families}
        res_wk_idx, res_wk = [], {s: [] for s in WEEKLY_SETS}
        row0 = 0
        for wb in range(5):
            days_j = list(range(wb * 7, wb * 7 + 7))
            pairs = [(np.flatnonzero(sc_c[:, j]), j) for j in days_j]
            rows = pd.concat([pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": VAL_DAYS[j]}) for pl, j in pairs], ignore_index=True)
            stat = F.static_features(plan, con, rows, L)
            off = 0
            for pl, j in pairs:
                m = len(pl)
                if m == 0:
                    continue
                d = VAL_DAYS[j]
                end = np.full(m, (d - first).days)
                st = F.window_stats(plan, arrays, pl, end)
                read, rnames = F.assemble(plan, st, m, True)
                sd = stat.iloc[off:off + m]
                off += m
                rpos = {n: k for k, n in enumerate(rnames)}
                X = np.full((m, len(kept_names)), np.nan, dtype=np.float32)
                for n, k in rpos.items():
                    if n in name_pos:
                        X[:, name_pos[n]] = read[:, k]
                for n in sd.columns:
                    if n in name_pos:
                        X[:, name_pos[n]] = sd[n].to_numpy(np.float32)
                res_pc.append(pc_idx[pl].astype(np.int32))
                res_ad.append(np.full(m, EL.VAL_AD0 + j, dtype=np.int16))
                for f, B in fams.items():
                    dm = prep(X[:, [name_pos[n] for n in B.names]], B.med, B.native)
                    R = np.full((m, len(S.WINDOWS), S.K), np.nan, dtype=np.float32)
                    for (wi, i), b in B.b.items():
                        R[:, wi, i] = b.predict(dm)
                    res_raw[f].append(R)
                if j in sat:
                    res_wk_idx.append(len(res_pc) - 1)
                    for s, B in wk.items():
                        dm = prep(X[:, [name_pos[n] for n in B.names]], B.med, B.native)
                        res_wk[s].append(np.column_stack([B.b[i].predict(dm) for i in range(S.K)]).astype(np.float32))
        np.save(out / "pc.npy", np.concatenate(res_pc))
        np.save(out / "ad.npy", np.concatenate(res_ad))
        for f in families:
            np.save(out / f"raw_{f}.npy", np.concatenate(res_raw[f]))
        # Saturday rows for the weekly models: the same pairs, only on Saturdays
        if res_wk_idx:
            sel = np.concatenate([np.full(len(res_pc[k]), True) if k in set(res_wk_idx) else np.full(len(res_pc[k]), False) for k in range(len(res_pc))])
            np.save(out / "weekly_rows.npy", np.flatnonzero(sel).astype(np.int64))
            for s in WEEKLY_SETS:
                np.save(out / f"weekly_{s}.npy", np.concatenate(res_wk[s]))
        (out / "done").write_text(str(time.time() - t0))
        log(f"scoring chunk {ci + 1}/{n_chunks}: {sum(len(x) for x in res_pc):,} PC-days in {time.time() - t0:.0f} s (reading {t_read:.0f} s); free disk {S.free_gb():.1f} GB")
