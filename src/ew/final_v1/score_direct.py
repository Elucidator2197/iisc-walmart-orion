"""The frozen direct A4 model (saved weekly boosters, no refit) scores every eligible PC on every Saturday of a list; chunks of PCs, resumable.

Same code path as ew.direct_daily.score.score_all (readings -> window summaries -> static inputs -> boosters -> isotonic last 4 training weeks), run for an arbitrary list of Saturdays.
Eligible = 7 or more days with a telemetry row in the 43 days ending the day before the Saturday. Output: results/final_v1/scores/<set>/chunk<c>.parquet (raw and calibrated chance per issue).
"""

from __future__ import annotations

import json
import time
from datetime import timedelta
from typing import List

import duckdb
import numpy as np
import pandas as pd

from ew.core import paths
from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.final_v1 import lift
from ew.final_v1 import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

CHUNK_PCS = 30000


def eligibility(sats: List[pd.Timestamp], u: pd.Index, log=S.log) -> np.ndarray:
    """bool [PC, Saturday]: 7 or more days with readings in the 43 days ending the day before the Saturday."""
    d0 = min(sats) - timedelta(days=S.SPAN)
    d1 = max(sats) - timedelta(days=1)
    n_days = (d1 - d0).days + 1
    w0, w1 = int(d0.isocalendar().week), int(d1.isocalendar().week)
    files = sorted(str(x) for x in (paths.get_fleet_store() / "telemetry").glob("2026-W*.parquet") if w0 <= int(x.stem[6:8]) <= w1)
    con = duckdb.connect()
    con.execute("SET threads=2")
    con.register("u_df", pd.DataFrame({"pc_key": u, "i": np.arange(len(u), dtype=np.int32)}))
    r = con.execute(f"SELECT u.i AS i, CAST(date_diff('day', DATE '{d0.date()}', t.d) AS INTEGER) AS d FROM (SELECT DISTINCT pc_key, CAST(date AS DATE) AS d FROM read_parquet({files}) "
                    f"WHERE CAST(date AS DATE) BETWEEN DATE '{d0.date()}' AND DATE '{d1.date()}') t JOIN u_df u USING (pc_key)").fetchnumpy()
    R = np.zeros((len(u), n_days), dtype=bool)
    R[r["i"], r["d"]] = True
    out = np.zeros((len(u), len(sats)), dtype=bool)
    for j, s in enumerate(sats):
        a = (s - timedelta(days=S.SPAN) - d0).days
        out[:, j] = R[:, a:a + S.SPAN].sum(1) >= S.MIN_DAYS
    log(f"eligibility: {[int(out[:, j].sum()) for j in range(len(sats))]} PCs per Saturday")
    return out


def run(name: str, sats: List[pd.Timestamp], log=S.log) -> None:
    S.check_disk("score_direct")
    if name.endswith("_v2"):
        lift.apply(sats)                                  # read caps lifted (ew.final_v1.lift); the first run (name without _v2) used the old caps
    out_dir = S.sub("scores", name)
    u = EL.universe()
    elig_f = out_dir / "eligible.npy"
    if elig_f.exists():
        elig = np.load(elig_f)
    else:
        elig = eligibility(sats, u, log)
        np.save(elig_f, elig)
    pcs_all = np.flatnonzero(elig.any(1))
    n_chunks = int(np.ceil(len(pcs_all) / CHUNK_PCS))
    log(f"score_direct {name}: {len(sats)} Saturdays, {len(pcs_all):,} PCs in {n_chunks} chunks; free disk {S.free_gb():.1f} GB")
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    B = SCR.WeeklyBoosters("A4")
    cal = AL.Calibrators("last4")
    kept_names = json.loads((DS.sub("train") / "names.json").read_text())["names"]
    name_pos = {n: j for j, n in enumerate(kept_names)}
    first = min(sats) - timedelta(days=S.SPAN)
    last = max(sats) - timedelta(days=1)
    for ci in range(n_chunks):
        f_out = out_dir / f"chunk{ci}.parquet"
        if f_out.exists():
            continue
        S.check_disk(f"chunk {ci}")
        t0 = time.time()
        pc_idx = pcs_all[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, last)
        t_read = time.time() - t0
        frames = []
        for j, s in enumerate(sats):
            pl = np.flatnonzero(elig[pc_idx, j])
            m = len(pl)
            if m == 0:
                continue
            rows = pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": s})
            stat = F.static_features(plan, con, rows, L)
            end = np.full(m, (s - first).days)
            st = F.window_stats(plan, arrays, pl, end)
            read, rnames = F.assemble(plan, st, m, True)
            rpos = {n: k for k, n in enumerate(rnames)}
            X = np.full((m, len(kept_names)), np.nan, dtype=np.float32)
            for n, k in rpos.items():
                if n in name_pos:
                    X[:, name_pos[n]] = read[:, k]
            for n in stat.columns:
                if n in name_pos:
                    X[:, name_pos[n]] = stat[n].to_numpy(np.float32)
            dm = SCR.prep(X[:, [name_pos[n] for n in B.names]], B.med, B.native)
            raw = np.column_stack([B.b[i].predict(dm) for i in range(S.K)]).astype(np.float32)
            c = cal.cal_weekly("A4", raw)
            frames.append(pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "day": s, **{f"raw_{i}": raw[:, i] for i in range(S.K)}, **{f"p7d_issue{i}": c[:, i] for i in range(S.K)}}))
        pd.concat(frames, ignore_index=True).to_parquet(f_out, index=False, compression="zstd")
        log(f"score_direct {name}: chunk {ci + 1}/{n_chunks} in {time.time() - t0:.0f} s (reading {t_read:.0f} s); free disk {S.free_gb():.1f} GB")
    log(f"score_direct {name}: done")


def compare_validation(name: str = "validation", log=S.log) -> dict:
    """The reproduction check: the new validation scores against results/direct_daily_v1/recommended/validation_scores.parquet."""
    new = pd.concat([pd.read_parquet(p) for p in sorted(S.sub("scores", name).glob("chunk*.parquet"))], ignore_index=True)
    old = pd.read_parquet(paths.get_results_dir("direct_daily_v1") / "recommended" / "validation_scores.parquet")
    cols = [f"p7d_issue{i}" for i in range(S.K)]
    new["day"], old["day"] = pd.to_datetime(new["day"]).astype("datetime64[ns]"), pd.to_datetime(old["day"]).astype("datetime64[ns]")
    a = new.set_index(["pc_key", "day"])[cols].sort_index()
    b = old.set_index(["pc_key", "day"])[cols].sort_index()
    same_rows = a.index.equals(b.index)
    diff = float(np.nanmax(np.abs(a.to_numpy(np.float64) - b.to_numpy(np.float64)))) if same_rows else float("nan")
    res = {"rows_new": int(len(a)), "rows_old": int(len(b)), "same_rows": bool(same_rows), "max_abs_diff": diff,
           "share_rows_exact": float((a.to_numpy() == b.to_numpy()).all(1).mean()) if same_rows else float("nan")}
    (S.report_dir() / ("part0_direct_reproduction.json" if name == "validation" else f"part0_direct_reproduction_{name}.json")).write_text(json.dumps(res, indent=1))
    log(f"reproduction: {res}")
    return res
