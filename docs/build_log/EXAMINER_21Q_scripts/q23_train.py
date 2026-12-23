"""21-Q items 2 and 3, stage 1 (training weeks W22-W31 only): the weekly training rows of frame_v3b with the inputs of direct_daily_v1 (numba kernels, the same code as weekly_models), then the extra models.

  A4_w1_6   the 8 per-issue XGBoost models of A4 fitted on weeks 1-6 (W22-W27); isotonic fitted on their scores of weeks 7-10 (W28-W31), which they never saw ("holdout")
  HIST      ticket history only (49 inputs of group HISTORY): fit on W22-W31, five out-of-fold fits (folds of the frame), isotonic on the out-of-fold scores of W28-W31 ("last4") and W22-W31 ("all")
  HISTPROF  history + PC profile (HISTORY + PROFILE, 112 inputs): the same
Same XGBoost setting, seed 0 and unweighted fit as weekly_models (ew.direct_daily.score). One thread, nice 19. Files: results/examiner_21q/{train_X.npy,train_rows.parquet,models/<name>/}.

Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q23_train.py [X|fit]
"""
import json
import sys
import time

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
import numpy as np
import pandas as pd

from q_common import RES, log, need_disk
from ew import algos
from ew.direct_daily import features as F
from ew.direct_daily import settings as DS
from ew.direct_daily import step0 as S0
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

SEED = DS.SEED
K = DS.K
plan = F.Plan(1)
SETS = {"A4": ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"], "HIST": ["HISTORY"], "HISTPROF": ["PROFILE", "HISTORY"]}


def build_X():
    need_disk(8)
    rows = RW.load_rows(1, "train").reset_index(drop=True)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    con.execute("SET threads=1; SET memory_limit='6GB'")
    names = plan.base_names()
    pcs = np.array(sorted(rows["pc_key"].unique()))
    X = np.full((len(rows), len(names)), np.nan, dtype=np.float32)
    n_ch = int(np.ceil(len(pcs) / 30000))
    for ci in range(n_ch):
        t = time.time()
        cp = set(pcs[ci * 30000:(ci + 1) * 30000])
        m = rows["pc_key"].isin(cp).to_numpy()
        df = F.build_pairs(plan, con, rows.loc[m, "pc_key"].to_numpy(), pd.DatetimeIndex(rows.loc[m, "ref_day"]), L, with_rc=False)
        X[np.flatnonzero(m)] = df[names].to_numpy(np.float32)
        log(f"X chunk {ci + 1}/{n_ch}: {int(m.sum()):,} rows, {time.time() - t:.0f} s")
    np.save(RES / "train_X.npy", X)
    keep = ["pc_key", "ref_day", "wk", "weight"] + [f"t{i}" for i in range(K)]
    rows[keep].to_parquet(RES / "train_rows.parquet", index=False)
    json.dump(names, open(RES / "train_X_names.json", "w"))
    log(f"train_X saved {X.shape}")


def cols_of(groups):
    pos = {n: j for j, n in enumerate(plan.base_names())}
    cols = [c for g in groups for c in plan.group_cols[g]]
    return cols, [pos[c] for c in cols]


def fit_one(Xs, y):
    return algos.build("classifier", "xgboost", {"learning_rate": 0.03, "max_depth": 3, "n_estimators": 200, "n_jobs": 1}, SEED).fit(Xs, y)       # the default setting, one thread (the YAML says n_jobs -1)


def mdir(name):
    p = RES / "models" / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def save_models(d, clfs, cols):
    for i, c in enumerate(clfs):
        c.booster().save_model(str(d / f"i{i}.ubj"))
    np.save(d / "medians.npy", clfs[0].imp.statistics_.astype(np.float32))
    json.dump({"names": cols}, open(d / "columns.json", "w"))


def iso_json(o, weeks):
    out = {}
    for i in range(K):
        f = S0.fit_iso(o, i, weeks)
        out[str(i)] = None if f is None else {"x": f.X_thresholds_.tolist(), "y": f.y_thresholds_.tolist()}
    return out


def fit_all():
    need_disk(6)
    X = np.load(RES / "train_X.npy")
    rows = pd.read_parquet(RES / "train_rows.parquet")
    wk, wt = rows["wk"].to_numpy(), rows["weight"].to_numpy(float)
    folds = FS.fv()["oof_folds"]
    Y = rows[[f"t{i}" for i in range(K)]].to_numpy(int)
    # ---- A4 on weeks 1-6, calibrated on weeks 7-10 (held out)
    d = mdir("A4_w1_6")
    if not (d / "isotonic.json").exists():
        cols, ix = cols_of(SETS["A4"])
        Xs = X[:, ix].astype(float)
        tr = wk <= 27
        clfs, o = [], pd.DataFrame({"wk": wk, "weight": wt, **{f"t{i}": Y[:, i] for i in range(K)}})
        for i in range(K):
            t = time.time()
            c = fit_one(Xs[tr], Y[tr, i])
            clfs.append(c)
            held = ~tr
            s = np.full(len(rows), np.nan)
            s[held] = c.predict_proba(Xs[held])
            o[f"oof_{i}"] = s
            log(f"A4_w1_6 issue {i}: {int(tr.sum()):,} rows, {time.time() - t:.0f} s")
        save_models(d, clfs, cols)
        json.dump({"holdout": iso_json(o, [28, 29, 30, 31])}, open(d / "isotonic.json", "w"))
    # ---- history only, history + profile: full fit + out-of-fold
    for name, groups in (("HIST", ["HISTORY"]), ("HISTPROF", ["PROFILE", "HISTORY"])):
        d = mdir(name)
        if (d / "isotonic.json").exists():
            continue
        cols, ix = cols_of(groups)
        Xs = X[:, ix].astype(float)
        clfs = []
        o = pd.DataFrame({"wk": wk, "weight": wt, **{f"t{i}": Y[:, i] for i in range(K)}})
        for i in range(K):
            t = time.time()
            clfs.append(fit_one(Xs, Y[:, i]))
            s = np.full(len(rows), np.nan)
            for fold, weeks in folds.items():
                held = np.isin(wk, weeks)
                s[held] = fit_one(Xs[~held], Y[~held, i]).predict_proba(Xs[held])
            o[f"oof_{i}"] = s
            log(f"{name} issue {i}: full + 5 folds, {time.time() - t:.0f} s")
        save_models(d, clfs, cols)
        json.dump({"all": iso_json(o, list(range(22, 32))), "last4": iso_json(o, [28, 29, 30, 31])}, open(d / "isotonic.json", "w"))
        o.to_parquet(d / "oof.parquet", index=False)
    log("fits done")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "X"
    build_X() if stage == "X" else fit_all()
