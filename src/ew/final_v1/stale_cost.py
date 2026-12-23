"""Optional check of step 22-W: the cost of the stale hygiene and battery tables alone.

The five validation Saturdays are scored again with the same boosters and isotonic maps, but the hygiene and battery readings of the last `cut` days of every window are removed (set to missing):
cut 5 days = the situation of 3 Oct (the tables end 27 Sep, the window ends 2 Oct), cut 12 days = the situation of 10 Oct (window ends 9 Oct). Everything else is as in score_direct.
Output: results/final_v1/scores/validation_cut<cut>/chunk*.parquet (read by Block 1 like any score set).  python -m ew.final_v1 stale-cost <cut>
"""

from __future__ import annotations

import json
import time
from datetime import timedelta

import numpy as np
import pandas as pd

from ew.direct_daily import alerts as AL
from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import score as SCR
from ew.direct_daily import settings as DS
from ew.final_v1 import lift
from ew.final_v1 import score_direct as SD
from ew.final_v1 import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

CUT_TABLES = ("hygiene", "battery")


def run(cut: int, log=S.log) -> None:
    S.check_disk("stale_cost")
    sats = S.VALIDATION
    name = f"validation_cut{cut}"
    lift.apply(sats)
    out_dir = S.sub("scores", name)
    u = EL.universe()
    elig = np.load(S.sub("scores", "validation_v2") / "eligible.npy")                # the same PCs as the validation re-score
    np.save(out_dir / "eligible.npy", elig)
    pcs_all = np.flatnonzero(elig.any(1))
    n_chunks = int(np.ceil(len(pcs_all) / SD.CHUNK_PCS))
    log(f"stale cost {name}: hygiene and battery cut {cut} days before each window end; {len(pcs_all):,} PCs in {n_chunks} chunks; estimate about 18 min, about 1 GB; free disk {S.free_gb():.1f} GB")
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
        pc_idx = pcs_all[ci * SD.CHUNK_PCS:(ci + 1) * SD.CHUNK_PCS]
        arrays = F.load_arrays(con, plan, u[pc_idx].to_numpy(), first, last)
        frames = []
        for j, s in enumerate(sats):
            pl = np.flatnonzero(elig[pc_idx, j])
            m = len(pl)
            if m == 0:
                continue
            end_i = (s - first).days
            arr = dict(arrays)
            for sn in CUT_TABLES:
                if sn in arr:
                    a = arr[sn].copy()
                    a[:, end_i - cut:, :] = np.nan                                  # the last `cut` days of this Saturday's window (and everything after it, never read)
                    arr[sn] = a
            rows = pd.DataFrame({"pc_key": u[pc_idx[pl]].to_numpy(), "ref_day": s})
            stat = F.static_features(plan, con, rows, L)
            end = np.full(m, end_i)
            st = F.window_stats(plan, arr, pl, end)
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
        log(f"stale cost {name}: chunk {ci + 1}/{n_chunks} in {time.time() - t0:.0f} s; free disk {S.free_gb():.1f} GB")
    log(f"stale cost {name}: done")
