"""Whole-fleet detector pass of mixed_v2 (robust z-score with a sane scale, `robust_zscore_capped`).

Same readings, families, peers (317,948 PCs, hardware model), alert days (25 May .. 6 Sep) and nothing read after 6 Sep as in ew.mixed.scores (mixed_v1). Differences: count columns
(configs/mixed_v2_columns.yaml) are replaced by log(1 + value); the scale of a column distance is the largest of the PC's own MAD, the peer MAD and a column minimum (25th percentile of the non-zero own
MADs of the column over the scorable PC-days of the 70 training days, whole fleet); both distance modes (own, own and peer) are run at once and the 3 largest distances of every family are kept
(clipped at 10, quantised to uint16), so that the family score of every setting of the grid follows without another pass. Output (results/mixed_v2/scores_top/):
  top_own.npy, top_both.npy  uint16 [12 families, PC rows, 105 alert days, 3]       pc_index.npy   universe position of each PC row
  scorable.npy               bool [PC rows, 105]                                  col_min.json   scale minimum of each column (and the fallback flag)
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
import yaml

from ew import algos
from ew.core import paths
from ew.direct_daily import features as F
from ew.mixed import scores as SC1
from ew.mixed import settings as S

TRAIN_DAYS = S.VAL_AD0                      # 70 training alert days (25 May .. 2 Aug)


def tdir():
    return S.sub("scores_top")


def count_columns() -> Dict[str, List[str]]:
    spec = algos.spec("detector", "robust_zscore_capped")
    f = paths.get_root() / spec["fixed"]["count_columns_file"]
    return yaml.safe_load(f.read_text(encoding="utf-8"))["counts"]


def estimate(n_pcs: int, n_tables: int) -> Dict[str, float]:
    return {"seconds": 30.0 * 60, "ram_gb": 17.0, "disk_gb": 2 * 12 * n_pcs * 105 * 3 * 2 / 1e9 + 0.1}


def run(limit: Optional[int] = None, only: Optional[List[str]] = None, out_name: str = "", log=S.log) -> Dict[str, Any]:
    S.check_disk("family scores v2")
    t0 = time.time()
    plan = F.Plan(1)
    cf = SC1.column_family()
    fam = SC1.family_keys()
    cnt = count_columns()
    for sn in plan.spec_names:
        miss = [c for c in plan.cols[sn] if c not in cf.get(sn, {})]
        if miss:
            raise ValueError(f"table {sn}: columns not in a family: {miss}")
    for sn, cs in cnt.items():
        have = plan.cols.get(sn, SC1.CHANGE_COLS if sn == "changes" else [])
        bad = [c for c in cs if c not in have]
        if bad:
            raise ValueError(f"count columns of {sn} not in the table: {bad}")
    u, sel, scor, codes, n_models = SC1.universe_info(limit)
    order, seg, max_seg = SC1.segments(codes, n_models)
    n_tab = len(plan.spec_names) + 1
    est = estimate(len(sel), n_tab)
    log(f"family scores v2: {len(sel):,} PCs, {n_models} hardware models, {n_tab} tables, {len(fam)} families, {sum(len(v) for v in cnt.values())} count columns; estimate about {est['seconds'] / 60:.0f} min, "
        f"about {est['ram_gb']:.0f} GB of memory, {est['disk_gb']:.1f} GB of disk; free disk {S.free_gb():.1f} GB")
    pcs = pd.Index(u[sel])
    con = SC1.connect(pcs.to_numpy())
    det = algos.build("detector", "robust_zscore_capped", None, S.SEED)
    top_own = det.new_top(len(fam), len(sel), S.N_AD)
    top_both = det.new_top(len(fam), len(sel), S.N_AD)
    tcs = np.arange(S.N_AD, dtype=np.int64) + S.OWN_DAYS
    tr_ok = np.ascontiguousarray(scor[:, :TRAIN_DAYS])
    pct = float(det.params["col_min_percentile"])
    from ew.algos.detector.robust_zscore_capped import column_minimum
    tables = [(sn, plan.cols[sn]) for sn in plan.spec_names] + [("changes", SC1.CHANGE_COLS)]
    timing, colmin_rec = [], []
    for sn, cols in tables:
        if only and sn not in only:
            continue
        S.check_disk(f"table {sn}")
        t1 = time.time()
        A = SC1.read_changes(con, pcs) if sn == "changes" else SC1.read_table(con, plan, sn, pcs)
        t_read = time.time() - t1
        t2 = time.time()
        is_cnt = [c in set(cnt.get(sn, [])) for c in cols]
        for j, flag in enumerate(is_cnt):
            if flag:
                A[:, j, :] = np.log1p(np.maximum(A[:, j, :], 0.0))
        # column minimum: the 25th percentile of the non-zero own MADs over the scorable PC-days of the training days
        cmin = np.zeros(len(cols))
        for j, c in enumerate(cols):
            m = det.own_mad_column(np.ascontiguousarray(A[:, j, :]), tcs[:TRAIN_DAYS], tr_ok)
            cmin[j], n_nz, fb = column_minimum(m, pct)
            colmin_rec.append({"table": sn, "column": c, "family": fam[cf[sn][c]], "count_column": bool(is_cnt[j]), "col_min": float(cmin[j]), "non_zero_mads": n_nz, "fallback_used": bool(fb),
                               "scorable_pc_days": int(tr_ok.sum())})
            del m
        t_min = time.time() - t2
        PM, PD, PN = det.peer_stats(A, tcs, order, seg, max_seg)
        col_fam = np.array([cf[sn][c] for c in cols], dtype=np.int64)
        det.score_series(A, tcs, PM, PD, PN, codes, col_fam, cmin, top_own, top_both)
        t_calc = time.time() - t2 - t_min
        timing.append({"table": sn, "columns": len(cols), "read_s": t_read, "col_min_s": t_min, "compute_s": t_calc})
        log(f"  {sn}: {len(cols)} columns, read {t_read:.0f} s, column minimums {t_min:.0f} s, peers and distances {t_calc:.0f} s; free disk {S.free_gb():.1f} GB")
        del A, PM, PD, PN
    con.close()
    d = tdir()
    name = out_name or ("sample" if limit else "full")
    np.save(d / f"top_own_{name}.npy", top_own)
    np.save(d / f"top_both_{name}.npy", top_both)
    np.save(d / f"pc_index_{name}.npy", sel.astype(np.int64))
    np.save(d / f"scorable_{name}.npy", scor)
    (d / f"col_min_{name}.json").write_text(json.dumps({"columns": colmin_rec, "resolved": det.resolved_params(), "timing": timing,
                                                         "alert_days": [str((S.TRAIN_FIRST + pd.Timedelta(days=int(k))).date()) for k in range(S.N_AD)]}, indent=1))
    log(f"top-3 distances written: {top_own.shape} x 2, {time.time() - t0:.0f} s in all; free disk {S.free_gb():.1f} GB")
    return {"shape": top_own.shape, "seconds": time.time() - t0}
