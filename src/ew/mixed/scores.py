"""Family scores of the whole fleet, every day (Part 1 of mixed_v1).

For each daily reading table (13 tables + 2 change series) the readings of every PC of the registry population for 26 Apr .. 5 Sep 2026 are read into a dense array [PC, column, day]; the peer
statistics (median, MAD, count per hardware model and day) and the robust z-score distances (ew.algos.detector.robust_zscore) are computed for the 105 alert days 25 May .. 6 Sep (the current value
is the reading of the day before the alert day); each column's distance is offered to the running top-3 of its family. The family score is the mean of the top 3 (missing when no column of the family
has a distance, or when the PC is not scorable that day: fewer than 7 days with readings in the 43 days before the alert day). Nothing dated after 6 Sep is read. Output (results/mixed_v1/scores/):
  family_scores.npy  float32 [PC rows, 105 alert days, 12 families]; pc_index.npy: universe position of each row; families.json: family keys in column order.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Optional, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew import algos
from ew.core import paths
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.frame_v3b import features as FE
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC
from ew.mixed import settings as S

CHANGE_COLS = ["app_changes", "driver_changes"]
SLAB_DAYS = 21


def sdir():
    return S.sub("scores")


def family_keys() -> List[str]:
    return list(S.families_config()["families"].keys())


def column_family() -> Dict[str, Dict[str, int]]:
    """{table: {column: family number}} and the check that every kept column of the plan is in exactly one family."""
    fams = S.families_config()["families"]
    out: Dict[str, Dict[str, int]] = {}
    for fi, (k, spec) in enumerate(fams.items()):
        for t, cols in spec["columns"].items():
            for c in cols:
                if c in out.setdefault(t, {}):
                    raise ValueError(f"column {t}.{c} is in two families")
                out[t][c] = fi
    return out


def universe_info(limit: Optional[int] = None):
    u = EL.universe()
    _, scor = EL.scorable()
    sel = np.flatnonzero(scor.any(1))
    if limit:
        sel = sel[:: max(1, len(sel) // limit)][:limit]
    reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["pc_key", "model"]).drop_duplicates("pc_key").set_index("pc_key")["model"]
    m = reg.reindex(u[sel]).astype("object")
    m = m.where(m.notna() & (m.astype(str).str.strip() != ""), None)
    codes, uniq = pd.factorize(m)                       # -1 = no model recorded: no peer distance
    return u, sel, scor[sel], codes.astype(np.int64), len(uniq)


def segments(codes: np.ndarray, n_models: int):
    order = np.argsort(codes, kind="stable")
    order = order[codes[order] >= 0].astype(np.int64)
    counts = np.bincount(codes[codes >= 0], minlength=n_models)
    seg = np.concatenate([[0], np.cumsum(counts)]).astype(np.int64)
    return order, seg, int(counts.max())


def connect(pc_keys: np.ndarray):
    tmp = S.sub("_tmp")
    con = duckdb.connect()
    con.execute(f"SET memory_limit='10GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='6GB'; SET preserve_insertion_order=false")
    con.register("pcs_df", pd.DataFrame({"pc_key": pc_keys}))
    con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    return con


def read_table(con, plan: "F.Plan", sn: str, pcs: pd.Index) -> np.ndarray:
    """float32 [PC, column, day 26 Apr .. 5 Sep] of the kept columns of a daily table (clipping, markers and limits as in the frame)."""
    sp = plan.specs[sn]
    cols = plan.cols[sn]
    A = np.full((len(pcs), len(cols), S.N_READ), np.nan, dtype=np.float32)
    cidx = np.arange(len(cols))
    lo = S.READ_FIRST
    while lo <= S.READ_LAST:
        hi = min(lo + pd.Timedelta(days=SLAB_DAYS - 1), S.READ_LAST)
        df = FE.read_days(con, sp, cols, lo, hi, "pcs")
        if sp.clip:
            for c in cols:
                df[c] = df[c].where(~(df[c] > plan.caps[c]), plan.caps[c])
        if len(df):
            i = pcs.get_indexer(df["pc_key"])
            o = (pd.to_datetime(df["day"]) - S.READ_FIRST).dt.days.to_numpy()
            ok = (i >= 0) & (o >= 0) & (o < S.N_READ)
            A[i[ok][:, None], cidx[None, :], o[ok][:, None]] = df[cols].to_numpy(dtype=np.float32)[ok]
        del df
        lo = hi + pd.Timedelta(days=1)
    return A


def read_changes(con, pcs: pd.Index) -> np.ndarray:
    """float32 [PC, 2, day]: names changed per PC per day, apps (app_changes) and drivers (driver_changes); 0 on a covered day without a change row, missing on a day the table does not cover
    (the driver table has no 27 Jul 2026)."""
    f1 = paths.get_root() / "data" / "features"
    base = paths.get_root() / "data" / "incoming" / "fleet_names"
    hk = SC.host_map()
    A = np.zeros((len(pcs), 2, S.N_READ), dtype=np.float32)
    lo, hi = S.READ_FIRST.date(), S.READ_LAST.date()
    srcs = [(0, f1 / "backfill_vpn2_tables" / "apps_changes.parquet", "pc_key"), (1, f1 / "backfill_vpn1_tables" / "drivers_changes.parquet", "pc_key"), (1, base / "drivers_changes.parquet", "host")]
    for ch, path, key in srcs:
        d = con.execute(f"SELECT {key} AS k, CAST(date AS DATE) AS day, length(changed_names) - length(replace(changed_names, '|', '')) + 1 AS n FROM read_parquet('{path}') "
                        f"WHERE CAST(date AS DATE) BETWEEN DATE '{lo}' AND DATE '{hi}'").df()
        if key == "host":
            d["k"] = d["k"].map(hk)
            d = d.dropna(subset=["k"])
        d = d.groupby(["k", "day"], as_index=False)["n"].sum()
        i = pcs.get_indexer(d["k"])
        o = (pd.to_datetime(d["day"]) - S.READ_FIRST).dt.days.to_numpy()
        ok = (i >= 0) & (o >= 0) & (o < S.N_READ)
        A[i[ok], ch, o[ok]] += d["n"].to_numpy(np.float32)[ok]
    A[:, 1, (pd.Timestamp("2026-07-27") - S.READ_FIRST).days] = np.nan
    return A


def estimate(n_pcs: int, plan: "F.Plan") -> Dict[str, float]:
    n_cols = sum(len(plan.cols[s]) for s in plan.spec_names) + 2
    return {"seconds": 150.0 * len(plan.spec_names) + 6.0 * n_cols * n_pcs / 330000.0 * 60 / 10, "ram_gb": 14.0, "disk_gb": n_pcs * 105 * 12 * 4 / 1e9 + 0.2}


def run(limit: Optional[int] = None, only: Optional[List[str]] = None, out_name: str = "", log=S.log) -> Dict[str, Any]:
    S.check_disk("family scores")
    t0 = time.time()
    plan = F.Plan(1)
    cf = column_family()
    fam = family_keys()
    for sn in plan.spec_names:
        miss = [c for c in plan.cols[sn] if c not in cf.get(sn, {})]
        if miss:
            raise ValueError(f"table {sn}: columns not in a family: {miss}")
    u, sel, scor, codes, n_models = universe_info(limit)
    order, seg, max_seg = segments(codes, n_models)
    est = estimate(len(sel), plan)
    log(f"family scores: {len(sel):,} PCs, {n_models} hardware models, {len(plan.spec_names)} tables + changes, {len(fam)} families; estimate about {est['seconds'] / 60:.0f} min, about {est['ram_gb']:.0f} GB of memory, "
        f"{est['disk_gb']:.1f} GB of disk; free disk {S.free_gb():.1f} GB")
    pcs = pd.Index(u[sel])
    con = connect(pcs.to_numpy())
    det = algos.build("detector", "robust_zscore", None, S.SEED)
    top = det.new_top(len(fam), len(sel), S.N_AD)
    tcs = np.arange(S.N_AD, dtype=np.int64) + S.OWN_DAYS            # current day = alert day - 1; its index in the array that starts on 26 Apr is the alert-day number + 28
    tables = [(sn, plan.cols[sn]) for sn in plan.spec_names] + [("changes", CHANGE_COLS)]
    timing = []
    for sn, cols in tables:
        if only and sn not in only:
            continue
        S.check_disk(f"table {sn}")
        t1 = time.time()
        A = read_changes(con, pcs) if sn == "changes" else read_table(con, plan, sn, pcs)
        t_read = time.time() - t1
        t2 = time.time()
        PM, PD, PN = det.peer_stats(A, tcs, order, seg, max_seg)
        col_fam = np.array([cf[sn][c] for c in cols], dtype=np.int64)
        det.score_series(A, tcs, PM, PD, PN, codes, col_fam, top)
        t_calc = time.time() - t2
        timing.append({"table": sn, "columns": len(cols), "read_s": t_read, "compute_s": t_calc})
        log(f"  {sn}: {len(cols)} columns, read {t_read:.0f} s, peers and distances {t_calc:.0f} s; free disk {S.free_gb():.1f} GB")
        del A, PM, PD, PN
    con.close()
    F3 = det.family_scores(top)                                   # [PC, 105, 12]
    del top
    F3[~scor] = np.nan
    d = sdir()
    name = out_name or ("family_scores_sample" if limit else "family_scores")
    np.save(d / f"{name}.npy", F3)
    np.save(d / f"{name}_pc_index.npy", sel.astype(np.int64))
    (d / "families.json").write_text(json.dumps({"families": fam, "alert_days": [str((S.TRAIN_FIRST + pd.Timedelta(days=int(k))).date()) for k in range(S.N_AD)], "resolved": det.resolved_params(), "timing": timing}, indent=1))
    log(f"family scores written: {F3.shape}, {time.time() - t0:.0f} s in all; free disk {S.free_gb():.1f} GB")
    return {"shape": F3.shape, "seconds": time.time() - t0}
