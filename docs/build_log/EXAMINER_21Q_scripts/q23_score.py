"""21-Q items 2 and 3, stage 2 (validation Saturdays W32-W36 only, 8 Aug .. 5 Sep): raw scores of every scorable PC on each Saturday from four model sets, one chunk of 30,000 PCs at a time.

  CUR       the weekly A4 boosters of direct_daily_v1 (results/direct_daily_v1/models/weekly_A4, fitted on weeks 1-10): the current design
  A4_w1_6   A4 fitted on weeks 1-6                      (results/examiner_21q/models/A4_w1_6)
  HIST      ticket history only                         (results/examiner_21q/models/HIST)
  HISTPROF  history + PC profile                        (results/examiner_21q/models/HISTPROF)
The inputs are built exactly as ew.direct_daily.score.score_all builds them (numba kernels, static features of the Saturday), for the five Saturdays only; one thread. Output: results/examiner_21q/scores/chunk<c>.npz.
Run:  OMP_NUM_THREADS=1 PYTHONPATH=src nice -n 19 .venv/bin/python docs/build_log/EXAMINER_21Q_scripts/q23_score.py [max_chunks]"""
import json
import sys
import time
from datetime import timedelta

sys.path.insert(0, "docs/build_log/EXAMINER_21Q_scripts")
import numpy as np
import pandas as pd
import xgboost as xgb

from q_common import RES, log, need_disk
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

K = DS.K
CHUNK = 30000
MODELS = {"CUR": DS.sub("models/weekly_A4"), "A4_w1_6": RES / "models" / "A4_w1_6", "HIST": RES / "models" / "HIST", "HISTPROF": RES / "models" / "HISTPROF"}


class M:
    def __init__(self, d):
        self.names = json.loads((d / "columns.json").read_text())["names"]
        self.med = np.load(d / "medians.npy")
        self.b = []
        for i in range(K):
            b = xgb.Booster()
            b.load_model(str(d / f"i{i}.ubj"))
            b.set_param({"nthread": 1})
            self.b.append(b)

    def predict(self, X, pos):
        Xs = X[:, [pos[n] for n in self.names]]
        dm = SCR.prep(Xs, self.med, np.array([], dtype=int))
        return np.column_stack([b.predict(dm) for b in self.b]).astype(np.float32)


def main(max_chunks=None):
    need_disk(6)
    plan = F.Plan(1)
    pos = {n: j for j, n in enumerate(plan.base_names())}
    models = {k: M(d) for k, d in MODELS.items()}
    u = EL.universe()
    cnt, scor = EL.scorable()
    val = scor[:, EL.VAL_AD0:]
    days = SCR.VAL_DAYS
    sat = [j for j, d in enumerate(days) if d.weekday() == 5]
    assert [str(days[j].date()) for j in sat] == ["2026-08-08", "2026-08-15", "2026-08-22", "2026-08-29", "2026-09-05"]
    pcs_all = np.flatnonzero(val[:, sat].any(1))
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    con.execute("SET threads=1; SET memory_limit='6GB'")
    first = DS.VAL_FIRST - timedelta(days=DS.SPAN)
    n_ch = int(np.ceil(len(pcs_all) / CHUNK))
    log(f"scoring {len(pcs_all):,} PCs on the 5 Saturdays in {n_ch} chunks")
    d_out = RES / "scores"
    d_out.mkdir(exist_ok=True)
    for ci in range(n_ch):
        if max_chunks is not None and ci >= max_chunks:
            break
        f = d_out / f"chunk{ci}.npz"
        if f.exists():
            continue
        need_disk(5)
        t0 = time.time()
        pc_idx = pcs_all[ci * CHUNK:(ci + 1) * CHUNK]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, DS.VAL_LAST - timedelta(days=1))
        t_read = time.time() - t0
        sc_c = val[pc_idx]
        out = {k: [] for k in MODELS}
        res_pc, res_sat = [], []
        for si, j in enumerate(sat):
            pl = np.flatnonzero(sc_c[:, j])
            m = len(pl)
            if m == 0:
                continue
            d = days[j]
            end = np.full(m, (d - first).days)
            st = F.window_stats(plan, arrays, pl, end)
            read, rnames = F.assemble(plan, st, m, False)
            rows = pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": d})
            stat = F.static_features(plan, con, rows, L)
            df = pd.concat([pd.DataFrame(read, columns=rnames), stat], axis=1)
            X = df[plan.base_names()].to_numpy(np.float32)
            for k, mo in models.items():
                out[k].append(mo.predict(X, pos))
            res_pc.append(pc_idx[pl].astype(np.int32))
            res_sat.append(np.full(m, si, dtype=np.int8))
        np.savez_compressed(f, pc=np.concatenate(res_pc), sat=np.concatenate(res_sat), **{k: np.concatenate(v) for k, v in out.items()})
        log(f"chunk {ci + 1}/{n_ch}: {sum(len(x) for x in res_pc):,} PC-Saturdays in {time.time() - t0:.0f} s (reading {t_read:.0f} s)")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else None)
