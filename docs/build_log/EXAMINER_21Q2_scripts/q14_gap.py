"""21-Q2 item 14: the 1-day gap against the 3-day gap in the frame of the thesis tables (sampled rows, 1,359 scorable validation tickets, BASE = direct A4 of improve_v1).
The same 71,631 training rows and 65,943 validation rows; only the end of the reading window moves (1 day before the Saturday against 3 days). Inputs are built with the kernels of direct_daily_v1 for BOTH gaps
(a control, gap1_kernel, shows what the kernels alone change against the frame builder's inputs of BASE). Everything else as BASE: XGBoost step-16 setting (one thread), seed 0, isotonic on the out-of-fold scores of W28-W31.
Training weeks W22-W31 and validation W32-W36 only.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q2_scripts/q14_gap.py [inputs|fit]"""
import json
import sys
import time
from datetime import timedelta

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
import numpy as np
import pandas as pd

from q_common import log, need_disk
from ew import algos
from ew.direct_daily import features as F
from ew.direct_daily import settings as DS
from ew.frame_v3b import static as SC
from ew.frame_v3b import settings as FS

from pathlib import Path
RES2 = Path("results/examiner_21q2")
RES2.mkdir(parents=True, exist_ok=True)
plan = F.Plan(1)
NAMES = plan.base_names()


def build(rows: pd.DataFrame, gap: int):
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    con.execute("SET threads=1; SET memory_limit='6GB'")
    pcs = np.array(sorted(rows["pc_key"].unique()))
    X = np.full((len(rows), len(NAMES)), np.nan, dtype=np.float32)
    n_ch = int(np.ceil(len(pcs) / 30000))
    for ci in range(n_ch):
        t = time.time()
        cp = set(pcs[ci * 30000:(ci + 1) * 30000])
        m = rows["pc_key"].isin(cp).to_numpy()
        ix = np.flatnonzero(m)
        pk = rows.loc[m, "pc_key"].to_numpy()
        days = pd.DatetimeIndex(rows.loc[m, "ref_day"])
        uniq, local = np.unique(pk, return_inverse=True)
        first = days.min() - timedelta(days=DS.SPAN + gap - 1)
        arrays = F.load_arrays(con, plan, uniq, first, days.max() - timedelta(days=gap))
        end = (days - first).days.to_numpy() - (gap - 1)
        st = F.window_stats(plan, arrays, local, end)
        read, rn = F.assemble(plan, st, len(pk), False)
        stat = F.static_features(plan, con, pd.DataFrame({"pc_key": pk, "ref_day": days}), L, gap=gap)
        df = pd.concat([pd.DataFrame(read, columns=rn), stat], axis=1)
        X[ix] = df[NAMES].to_numpy(np.float32)
        log(f"gap {gap}: chunk {ci + 1}/{n_ch}, {len(ix):,} rows, {time.time() - t:.0f} s")
    return X


def inputs():
    need_disk(8)
    from ew.direct import data as DT
    A4 = ["CORE", "EVENTS", "NEW", "PRESENCE", "PROFILE", "HISTORY"]
    tr = DT.load_block(1, "train", A4)[["pc_key", "ref_day"]]
    va = DT.load_block(1, "validation", A4)[["pc_key", "ref_day"]]
    for gap in (3, 1):
        for blk, rows in (("train", tr), ("validation", va)):
            f = RES2 / f"X_{blk}_gap{gap}.npy"
            if f.exists() or (gap == 1 and blk == "train" and (Path("results/examiner_21q/train_X.npy")).exists()):
                continue
            np.save(f, build(rows, gap))


def fit():
    from ew.improve_v1 import core as C
    from ew.improve_v1 import settings as IS
    C.vdir = lambda name: (lambda p: (p.mkdir(parents=True, exist_ok=True), p)[1])(RES2 / "variants" / name)
    b = C.base()
    cols = list(b.cols)
    params = dict(algos.resolve_params("classifier", "xgboost", "default"))
    params["n_jobs"] = 1
    out = {}
    for name, gap in (("gap3", 3), ("gap1_kernel", 1)):
        d = C.vdir(name)
        if (d / "result.json").exists():
            continue
        Xt = np.load(RES2 / f"X_train_gap{gap}.npy") if not (gap == 1 and not (RES2 / "X_train_gap1.npy").exists()) else np.load("results/examiner_21q/train_X.npy")
        Xv = np.load(RES2 / f"X_validation_gap{gap}.npy")
        pos = {n: j for j, n in enumerate(NAMES)}
        tr, va = b.tr.copy(), b.va.copy()
        # the rows of train_X.npy are those of RW.load_rows(1, "train") = b.tr; replace the 924 inputs by name
        tr[cols] = Xt[:, [pos[c] for c in cols]]
        va[cols] = Xv[:, [pos[c] for c in cols]]
        res = C.fit_variant(name, train=tr, valid=va, cols=cols, params=params, description=f"direct A4, reading window ending {gap} day(s) before the Saturday, kernel inputs", register=False)
        out[name] = res
    print(json.dumps({k: {x: v[x] for x in v if x.startswith(("h3_tickets", "c1_tickets", "c5_tickets", "vs_base_h3_tickets", "vs_base_c1_tickets", "vs_base_c5_tickets"))} for k, v in out.items()}, indent=1, default=float))


if __name__ == "__main__":
    inputs() if (len(sys.argv) > 1 and sys.argv[1] == "inputs") else fit()
