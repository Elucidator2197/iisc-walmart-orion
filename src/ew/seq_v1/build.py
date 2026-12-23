"""Builds the sequence tensors of seq_v1: for every frame row (PC, Saturday S) of the train and validation blocks, a [43 days, channels] matrix for the 43 days ending S-1 (frame_v3b window, gap 1).

Channels: ew.seq_v1.channels (66 count channels as log(1 + count), missing day = 0, plus 5 'day present' channels). The tables are read with the frame's readers (markers and limits as in the frame), a chunk of PCs
at a time. Output (results/seq_v1/tensors/): X.npy float16 [rows, 43, 66], P.npy uint8 [rows, 43, 5], rows.parquet (pc_key, ref_day, wk, block, weight, labels t0..t7, in the order of the arrays), scaler.json
(mean and standard deviation of every count channel over the TRAINING rows W22-W31 only). Only readings up to 5 Sep 2026 are read; no test or live row exists here.
"""

from __future__ import annotations

import json
import time
from typing import Any, Dict, List, Tuple

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct_daily import features as DF
from ew.frame_v3b import features as FE
from ew.frame_v3b import rows as RW
from ew.frame_v3b import settings as ST
from ew.frame_v3b import static as SC
from ew.seq_v1 import channels as CH
from ew.seq_v1 import settings as S

SLAB = 21
CHUNK = 40000


def tdir():
    return S.sub("tensors")


def load_rows() -> pd.DataFrame:
    parts = []
    for blk in ("train", "validation"):
        r = RW.load_rows(1, blk).reset_index(drop=True)
        r["block"] = blk
        parts.append(r)
    R = pd.concat(parts, ignore_index=True)
    R["ref_day"] = pd.to_datetime(R["ref_day"])
    return R


def connect(pc_keys: np.ndarray):
    tmp = S.sub("_tmp")
    con = duckdb.connect()
    con.execute(f"SET memory_limit='8GB'; SET threads=8; SET temp_directory='{tmp}'; SET max_temp_directory_size='6GB'; SET preserve_insertion_order=false")
    con.register("pcs_df", pd.DataFrame({"pc_key": pc_keys}))
    con.execute("CREATE OR REPLACE TEMP TABLE pcs AS SELECT * FROM pcs_df")
    return con


def read_table(con, plan, sn: str, cols: List[str], pcs: pd.Index, first: pd.Timestamp, last: pd.Timestamp) -> np.ndarray:
    """float32 [PC, column, day first..last] of the columns of a daily table (NaN where a PC has no row that day)."""
    n_days = (last - first).days + 1
    A = np.full((len(pcs), len(cols), n_days), np.nan, dtype=np.float32)
    cidx = np.arange(len(cols))
    sp = plan.specs[sn]
    lo = first
    while lo <= last:
        hi = min(lo + pd.Timedelta(days=SLAB - 1), last)
        df = FE.read_days(con, sp, cols, lo, hi, "pcs")
        if len(df):
            i = pcs.get_indexer(df["pc_key"])
            o = (pd.to_datetime(df["day"]) - first).dt.days.to_numpy()
            ok = (i >= 0) & (o >= 0) & (o < n_days)
            A[i[ok][:, None], cidx[None, :], o[ok][:, None]] = df[cols].to_numpy(dtype=np.float32)[ok]
        del df
        lo = hi + pd.Timedelta(days=1)
    return A


def read_changes(con, pcs: pd.Index, first: pd.Timestamp, last: pd.Timestamp) -> np.ndarray:
    """float32 [PC, 2, day]: names changed per PC per day (apps, drivers); 0 on a covered day without a change row, missing on a day the table does not cover (the driver table has no 27 Jul 2026)."""
    f1 = paths.get_root() / "data" / "features"
    base = paths.get_root() / "data" / "incoming" / "fleet_names"
    hk = SC.host_map()
    n_days = (last - first).days + 1
    A = np.zeros((len(pcs), 2, n_days), dtype=np.float32)
    srcs = [(0, f1 / "backfill_vpn2_tables" / "apps_changes.parquet", "pc_key"), (1, f1 / "backfill_vpn1_tables" / "drivers_changes.parquet", "pc_key"), (1, base / "drivers_changes.parquet", "host")]
    for ch, path, key in srcs:
        d = con.execute(f"SELECT {key} AS k, CAST(date AS DATE) AS day, length(changed_names) - length(replace(changed_names, '|', '')) + 1 AS n FROM read_parquet('{path}') "
                        f"WHERE CAST(date AS DATE) BETWEEN DATE '{first.date()}' AND DATE '{last.date()}'").df()
        if key == "host":
            d["k"] = d["k"].map(hk)
            d = d.dropna(subset=["k"])
        d = d.groupby(["k", "day"], as_index=False)["n"].sum()
        i = pcs.get_indexer(d["k"])
        o = (pd.to_datetime(d["day"]) - first).dt.days.to_numpy()
        ok = (i >= 0) & (o >= 0) & (o < n_days)
        A[i[ok], ch, o[ok]] += d["n"].to_numpy(np.float32)[ok]
    gap = (pd.Timestamp("2026-07-27") - first).days
    if 0 <= gap < n_days:
        A[:, 1, gap] = np.nan
    return A


def run(limit: int = 0, log=S.log) -> Dict[str, Any]:
    t0 = time.time()
    S.check_disk("sequence tensors")
    R = load_rows()
    if limit:
        R = R.sample(limit, random_state=0).reset_index(drop=True)
    ch, pr = CH.channel_list()
    F, NP = len(ch), len(pr)
    first = ST.window(R["ref_day"].min(), 1)[0]
    last = ST.window(R["ref_day"].max(), 1)[1]
    pcs_all = np.array(sorted(R["pc_key"].unique()))
    log(f"sequences: {len(R):,} rows ({int((R['block'] == 'train').sum()):,} train, {int((R['block'] == 'validation').sum()):,} validation), {len(pcs_all):,} PCs, {F} count channels + {NP} present channels, days {first.date()} .. {last.date()}; "
        f"estimate about 6 min, {len(R) * 43 * (F * 2 + NP) / 1e9:.2f} GB of disk; free disk {S.free_gb():.1f} GB")
    d = tdir()
    X = np.lib.format.open_memmap(d / ("X_sample.npy" if limit else "X.npy"), mode="w+", dtype=np.float16, shape=(len(R), S.SEQ_DAYS, F))
    P = np.lib.format.open_memmap(d / ("P_sample.npy" if limit else "P.npy"), mode="w+", dtype=np.uint8, shape=(len(R), S.SEQ_DAYS, NP))
    start = ((R["ref_day"] - pd.Timedelta(days=S.SEQ_DAYS) - first).dt.days).to_numpy()
    assert start.min() >= 0
    idx = start[:, None] + np.arange(S.SEQ_DAYS)[None, :]
    plan = DF.Plan(1)
    tables = list(CH.TABLES)
    col_slot: Dict[str, List[int]] = {}
    for j, (t, c) in enumerate(ch):
        col_slot.setdefault(t, []).append(j)
    pres_slot = {"system_events": 0, "events": 1, "crash": 2, "drverr": 3, "changes": 4}
    for ci in range(int(np.ceil(len(pcs_all) / CHUNK))):
        chunk = pcs_all[ci * CHUNK:(ci + 1) * CHUNK]
        pcs = pd.Index(chunk)
        con = connect(chunk)
        sel = np.flatnonzero(R["pc_key"].isin(set(chunk)).to_numpy())
        loc = pcs.get_indexer(R["pc_key"].to_numpy()[sel])
        for sn in tables:
            cols = [c for t, c in ch if t == sn]
            A = read_changes(con, pcs, first, last) if sn == "changes" else read_table(con, plan, sn, cols, pcs, first, last)
            slot = col_slot[sn]
            W = A[loc[:, None, None], np.arange(len(cols))[None, None, :], idx[sel][:, :, None]]           # [rows, 43, cols]
            miss = np.isnan(W)
            V = np.log1p(np.maximum(np.where(miss, 0.0, W), 0.0)).astype(np.float16)
            X[sel[:, None, None], np.arange(S.SEQ_DAYS)[None, :, None], np.array(slot)[None, None, :]] = V
            if sn in pres_slot:
                P[sel, :, pres_slot[sn]] = (~miss.all(2)).astype(np.uint8)
            del A, W, miss, V
        con.close()
        log(f"  chunk {ci + 1}: {len(sel):,} rows ({time.time() - t0:.0f} s)")
    X.flush(), P.flush()
    # scaler on the training rows only
    tr = np.flatnonzero((R["block"] == "train").to_numpy())
    mu, sd = np.zeros(F), np.zeros(F)
    s1, s2, n = np.zeros(F), np.zeros(F), 0
    for a in range(0, len(tr), 5000):
        v = np.asarray(X[tr[a:a + 5000]], dtype=np.float64).reshape(-1, F)
        s1 += v.sum(0)
        s2 += (v ** 2).sum(0)
        n += v.shape[0]
    mu = s1 / n
    sd = np.sqrt(np.maximum(s2 / n - mu ** 2, 0.0))
    sd = np.where(sd < 1e-6, 1.0, sd)
    R.drop(columns=[]).to_parquet(d / ("rows_sample.parquet" if limit else "rows.parquet"), index=False)
    (d / "scaler.json").write_text(json.dumps({"names": CH.names()[:F], "mean": mu.tolist(), "std": sd.tolist(), "training_rows": len(tr)}))
    log(f"sequence tensors written in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    return {"rows": len(R), "channels": F}
