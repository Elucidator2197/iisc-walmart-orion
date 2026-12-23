"""Out-of-fold scores of the choice days (W28-W31: 6 Jul - 2 Aug 2026), for A4 only: the daily 7-day models and the weekly Saturday models.

Every choice made in this step (which issue gets which cadence, the budget shares, X of M2 and M3) is made on these days, never on validation. A PC-day of week 28 or 29 is scored by the models of fold oof4
(fitted without weeks 28-29), of week 30 or 31 by the models of fold oof5 (fitted without weeks 30-31), so no model has seen the weeks it scores. The fold models of step 17 were not kept (only
their out-of-fold predictions on the sampled training rows), so the 16 daily and 16 weekly fold fits are repeated here with the same code, rows, setting and seed; the daily ones are checked against the
saved out-of-fold predictions (models/A4_base/oof.npy) and the weekly ones against the saved last-four-weeks isotonic functions (models/weekly_A4/isotonic.json). Only raw scores are kept.
Files: results/direct_mix_v1/choice/models/, results/direct_mix_v1/choice/chunk<c>/ (pc, ad, raw7, sat_raw).
"""

from __future__ import annotations

import json
import time
from datetime import timedelta
from typing import Dict, Tuple

import numpy as np
import pandas as pd
import xgboost as xgb

from ew import algos
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.direct_daily import step0 as S0
from ew.direct_daily import train as TR
from ew.direct_mix import settings as S
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

CHUNK_PCS = 30000
WI7 = DS.WINDOWS.index(7)


def cdir():
    return S.sub("choice")


def mdl():
    return S.sub("choice/models")


# ------------------------------------------------------------------------------------------------ fold models
def fit_daily(log=S.log) -> Dict[str, float]:
    """Daily 7-day A4 models of folds oof4 and oof5 (the fits of train.train_family for window 7); max |difference| to the saved out-of-fold predictions per fold."""
    X, names, groups, tr, Y = TR.load_matrix()
    cols = TR.family_columns("A4_base", names, groups)
    d = TR.mdir("A4_base")
    med = np.load(d / "medians.npy")
    Xp = TR.impute_matrix(np.asarray(X[:, cols], dtype=np.float32), med, np.array([], dtype=int))
    st = TR.setting()
    ok = tr["ok_w7"].to_numpy()
    wk = tr["wk"].to_numpy()
    saved = np.load(d / "oof.npy", mmap_mode="r")
    diffs: Dict[str, float] = {}
    for fold in ("oof4", "oof5"):
        t0 = time.time()
        held = ok & np.isin(wk, DS.OOF_FOLDS[fold])
        trn = ok & ~np.isin(wk, DS.OOF_FOLDS[fold])
        dm = xgb.DMatrix(Xp[trn], missing=np.nan)
        dh = xgb.DMatrix(Xp[held], missing=np.nan)
        hi = np.flatnonzero(held)
        worst = 0.0
        for i in range(S.K):
            y = Y[trn, WI7, i].astype(float)
            dm.set_label(y)
            b = xgb.train(TR.booster_params(st, y), dm, num_boost_round=int(st["n_estimators"]))
            b.save_model(str(mdl() / f"daily_{fold}_i{i}.ubj"))
            worst = max(worst, float(np.abs(b.predict(dh) - np.asarray(saved[hi, WI7, i])).max()))
        diffs[fold] = worst
        log(f"choice daily models {fold}: 8 fits on {int(trn.sum()):,} rows in {time.time() - t0:.0f} s; max |difference| to the saved out-of-fold predictions {worst:.2e}")
    return diffs


def fit_weekly(log=S.log) -> Dict[str, float]:
    """Weekly Saturday A4 models of folds oof4 and oof5 on the frame_v3b training rows with inputs from the same kernel code as the daily models (as score.weekly_models); the out-of-fold isotonic
    function of the last four training weeks is compared with the saved one."""
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    rows = RW.load_rows(1, "train").reset_index(drop=True)
    pcs = np.array(sorted(rows["pc_key"].unique()))
    names = plan.base_names()
    X = np.full((len(rows), len(names)), np.nan, dtype=np.float32)
    t0 = time.time()
    for ci in range(int(np.ceil(len(pcs) / CHUNK_PCS))):
        cp = set(pcs[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS])
        m = rows["pc_key"].isin(cp).to_numpy()
        df = F.build_pairs(plan, con, rows.loc[m, "pc_key"].to_numpy(), pd.DatetimeIndex(rows.loc[m, "ref_day"]), L, with_rc=False)
        X[np.flatnonzero(m)] = df[names].to_numpy(np.float32)
        log(f"choice weekly models: inputs of chunk {ci + 1} built ({time.time() - t0:.0f} s)")
    pos = {n: j for j, n in enumerate(names)}
    cols = json.loads((SCR.wdir("A4") / "columns.json").read_text())["names"]
    Xs = X[:, [pos[c] for c in cols]].astype(float)
    folds = FS.fv()["oof_folds"]
    wk = rows["wk"].to_numpy()
    oof = np.full((len(rows), S.K), np.nan)
    for fold in ("oof4", "oof5"):
        t1 = time.time()
        held = np.isin(wk, folds[fold])
        for i in range(S.K):
            y = rows[f"t{i}"].to_numpy(int)
            clf = algos.build("classifier", "xgboost", None, DS.SEED).fit(Xs[~held], y[~held])
            clf.booster().save_model(str(mdl() / f"weekly_{fold}_i{i}.ubj"))
            if i == 0:
                np.save(mdl() / f"weekly_{fold}_medians.npy", clf.imp.statistics_.astype(np.float32))
            oof[held, i] = clf.predict_proba(Xs[held])
        log(f"choice weekly models {fold}: 8 fits in {time.time() - t1:.0f} s")
    o = pd.DataFrame({"wk": wk, "weight": rows["weight"].to_numpy(float), **{f"t{i}": rows[f"t{i}"].to_numpy() for i in range(S.K)}, **{f"oof_{i}": oof[:, i] for i in range(S.K)}})
    saved = json.loads((SCR.wdir("A4") / "isotonic.json").read_text())["last4"]
    worst = 0.0
    for i in range(S.K):
        f = S0.fit_iso(o, i, [28, 29, 30, 31])
        s = saved[str(i)]
        if f is None or s is None:
            continue
        x1, y1, x2, y2 = np.array(f.X_thresholds_), np.array(f.y_thresholds_), np.array(s["x"]), np.array(s["y"])
        worst = max(worst, np.inf if len(x1) != len(x2) else float(max(np.abs(x1 - x2).max(), np.abs(y1 - y2).max())))
    log(f"choice weekly models: the refitted last-four-weeks isotonic functions differ from the saved ones by at most {worst:.2e}")
    return {"isotonic_max_abs_difference": worst}


# ------------------------------------------------------------------------------------------------ scoring of the choice days
def load_models() -> Tuple[Dict, Dict, Dict, np.ndarray]:
    daily, weekly, med_w = {}, {}, {}
    for fold in ("oof4", "oof5"):
        for i in range(S.K):
            b = xgb.Booster()
            b.load_model(str(mdl() / f"daily_{fold}_i{i}.ubj"))
            b.set_param({"nthread": 12})
            daily[(fold, i)] = b
            b = xgb.Booster()
            b.load_model(str(mdl() / f"weekly_{fold}_i{i}.ubj"))
            b.set_param({"nthread": 12})
            weekly[(fold, i)] = b
        med_w[fold] = np.load(mdl() / f"weekly_{fold}_medians.npy")
    return daily, weekly, med_w, np.load(TR.mdir("A4_base") / "medians.npy")


def score_choice_days(log=S.log, max_chunks=None) -> None:
    S.check_disk("choice scoring")
    u = EL.universe()
    cnt, scor = EL.scorable()
    sc = scor[:, S.CHOICE_AD0:S.CHOICE_AD0 + len(S.CHOICE_DAYS)]
    pcs_all = np.flatnonzero(sc.any(1))
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    daily, weekly, med_w, med_d = load_models()
    kept = json.loads((DS.sub("train") / "names.json").read_text())["names"]
    name_pos = {n: j for j, n in enumerate(kept)}
    names_d = json.loads((TR.mdir("A4_base") / "columns.json").read_text())["names"]
    names_w = json.loads((SCR.wdir("A4") / "columns.json").read_text())["names"]
    first = S.CHOICE_FIRST - timedelta(days=DS.SPAN)
    last = S.CHOICE_LAST - timedelta(days=1)
    n_chunks = int(np.ceil(len(pcs_all) / CHUNK_PCS))
    log(f"choice scoring: {len(pcs_all):,} PCs scorable on at least one of the 28 choice days in {n_chunks} chunks; estimate about {n_chunks * 2.5:.0f} min and 0.4 GB of disk; free disk {S.free_gb():.1f} GB")
    for ci in range(n_chunks):
        if max_chunks is not None and ci >= max_chunks:
            break
        out = cdir() / f"chunk{ci}"
        if (out / "done").exists():
            continue
        out.mkdir(parents=True, exist_ok=True)
        S.check_disk(f"choice chunk {ci}")
        t0 = time.time()
        pc_idx = pcs_all[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, last)
        t_read = time.time() - t0
        sc_c = sc[pc_idx]
        res_pc, res_ad, res_d, res_w = [], [], [], []
        for wb in range(len(S.CHOICE_DAYS) // 7):
            pairs = [(np.flatnonzero(sc_c[:, j]), j) for j in range(wb * 7, wb * 7 + 7)]
            rows = pd.concat([pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": S.CHOICE_DAYS[j]}) for pl, j in pairs], ignore_index=True)
            stat = F.static_features(plan, con, rows, L)
            off = 0
            for pl, j in pairs:
                m = len(pl)
                if m == 0:
                    continue
                d = S.CHOICE_DAYS[j]
                fold = S.FOLD_OF_WEEK[int(d.isocalendar().week)]
                end = np.full(m, (d - first).days)
                st = F.window_stats(plan, arrays, pl, end)
                read, rnames = F.assemble(plan, st, m, True)
                sd = stat.iloc[off:off + m]
                off += m
                rpos = {n: k for k, n in enumerate(rnames)}
                X = np.full((m, len(kept)), np.nan, dtype=np.float32)
                for n, k in rpos.items():
                    if n in name_pos:
                        X[:, name_pos[n]] = read[:, k]
                for n in sd.columns:
                    if n in name_pos:
                        X[:, name_pos[n]] = sd[n].to_numpy(np.float32)
                res_pc.append(pc_idx[pl].astype(np.int32))
                res_ad.append(np.full(m, S.CHOICE_AD0 + j, dtype=np.int16))
                dm = SCR.prep(X[:, [name_pos[n] for n in names_d]], med_d, np.array([], dtype=int))
                res_d.append(np.column_stack([daily[(fold, i)].predict(dm) for i in range(S.K)]).astype(np.float32))
                if S.is_saturday(d):
                    dw = SCR.prep(X[:, [name_pos[n] for n in names_w]], med_w[fold], np.array([], dtype=int))
                    res_w.append(np.column_stack([weekly[(fold, i)].predict(dw) for i in range(S.K)]).astype(np.float32))
        np.save(out / "pc.npy", np.concatenate(res_pc))
        np.save(out / "ad.npy", np.concatenate(res_ad))
        np.save(out / "raw7.npy", np.concatenate(res_d))
        np.save(out / "sat_raw.npy", np.concatenate(res_w))
        (out / "done").write_text(str(time.time() - t0))
        log(f"choice scoring chunk {ci + 1}/{n_chunks}: {sum(len(x) for x in res_pc):,} PC-days in {time.time() - t0:.0f} s (reading {t_read:.0f} s); free disk {S.free_gb():.1f} GB")


class ChoiceRaw:
    """Raw out-of-fold scores of the choice days, read day by day (memory-mapped). Alert day j = 0..27 (Monday 6 Jul = 0)."""

    def __init__(self):
        self.chunks = [c for c in sorted(cdir().glob("chunk*"), key=lambda p: int(p.name[5:])) if (c / "done").exists()]
        self.pc = [np.load(c / "pc.npy", mmap_mode="r") for c in self.chunks]
        self.ad = [np.load(c / "ad.npy", mmap_mode="r") for c in self.chunks]
        self.raw = [np.load(c / "raw7.npy", mmap_mode="r") for c in self.chunks]
        self.sat = [np.load(c / "sat_raw.npy", mmap_mode="r") for c in self.chunks]
        n = len(S.CHOICE_DAYS)
        self.off = [np.searchsorted(np.asarray(a), np.arange(S.CHOICE_AD0, S.CHOICE_AD0 + n + 1)) for a in self.ad]
        self.soff = []
        for a in self.ad:
            sa = np.asarray(a)
            sa = sa[sa % 7 == 5]
            self.soff.append(np.searchsorted(sa, np.arange(S.CHOICE_AD0, S.CHOICE_AD0 + n + 1)))

    def day(self, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(p[o[j]:o[j + 1]]) for p, o in zip(self.pc, self.off)])

    def day_raw(self, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(r[o[j]:o[j + 1]]) for r, o in zip(self.raw, self.off)])

    def sat_raw(self, j: int) -> np.ndarray:
        return np.concatenate([np.asarray(r[o[j]:o[j + 1]]) for r, o in zip(self.sat, self.soff)])
