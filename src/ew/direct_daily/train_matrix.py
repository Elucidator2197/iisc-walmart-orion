"""The input matrix of the daily training rows (stage `matrix`): features of every training (PC, day) pair, chunked by PC; the input rules for the recent-change inputs (not constant, at most 90% empty,
not an exact copy of an earlier column); results/direct_daily_v1/train/X.npy (float32), names.json, rc_decisions.csv."""

from __future__ import annotations

import hashlib
import json
import time

import numpy as np
import pandas as pd

from ew.direct_daily import eligible as EL
from ew.direct_daily import features as F
from ew.direct_daily import settings as S
from ew.frame_v3b import settings as FS
from ew.frame_v3b import static as SC

CHUNK_PCS = 30000


def tdir():
    return S.sub("train")


def build(log=S.log) -> dict:
    S.check_disk("matrix")
    tr = pd.read_parquet(EL.edir() / "train_rows.parquet")
    plan = F.Plan(1)
    P = FS.load_population()
    L = SC.long_tickets(P, SC.open_forever(P))
    con = F.connect()
    names = plan.all_names()
    X = np.full((len(tr), len(names)), np.nan, dtype=np.float32)
    pcs = np.array(sorted(tr["pc_key"].unique()))
    n_chunks = int(np.ceil(len(pcs) / CHUNK_PCS))
    log(f"matrix: {len(tr):,} rows, {len(pcs):,} PCs in {n_chunks} chunks, {len(names)} columns ({len(plan.base_names())} frame inputs + {len(plan.rc_names)} recent-change)")
    for ci in range(n_chunks):
        t0 = time.time()
        cp = set(pcs[ci * CHUNK_PCS:(ci + 1) * CHUNK_PCS])
        m = tr["pc_key"].isin(cp).to_numpy()
        ix = np.flatnonzero(m)
        df = F.build_pairs(plan, con, tr.loc[m, "pc_key"].to_numpy(), pd.DatetimeIndex(tr.loc[m, "day"]), L, with_rc=True)
        X[ix] = df[names].to_numpy(np.float32)
        log(f"matrix chunk {ci + 1}/{n_chunks}: {len(ix):,} rows in {time.time() - t0:.0f} s")
    # input rules for the recent-change inputs
    rec, keep = [], []
    seen = {}
    ri = {n: j for j, n in enumerate(names)}
    for n in names:
        j = ri[n]
        if not n.startswith("rc_"):
            keep.append(n)
            continue
        x = X[:, j]
        share_empty = float(np.isnan(x).mean())
        nun = int(pd.Series(x).dropna().nunique())
        reason = ""
        if nun <= 1:
            reason = "constant (or no value at all)"
        elif share_empty > 0.9:
            reason = "over 90% empty"
        else:
            h = hashlib.md5(pd.util.hash_pandas_object(pd.Series(x), index=False).to_numpy().tobytes()).hexdigest()
            if h in seen:
                reason = f"exact copy of {seen[h]}"
            else:
                seen[h] = n
        rec.append({"input": n, "share_empty": share_empty, "n_unique": nun, "decision": "dropped" if reason else "kept", "reason": reason})
        if not reason:
            keep.append(n)
    kj = [ri[n] for n in keep]
    np.save(tdir() / "X.npy", X[:, kj])
    (tdir() / "names.json").write_text(json.dumps({"names": keep, "groups": {n: plan.group_of(n) for n in keep}}))
    pd.DataFrame(rec).to_csv(tdir() / "rc_decisions.csv", index=False)
    out = {"rows": len(tr), "columns": len(keep), "frame_inputs": len(plan.base_names()), "rc_kept": sum(1 for n in keep if n.startswith("rc_")), "rc_built": len(plan.rc_names)}
    log(f"matrix done: {out}")
    return out


if __name__ == "__main__":
    build()
