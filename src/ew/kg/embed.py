"""Embeds the text of every P ticket resolved before 7 Sep 2026 with the `embedder` plug-in (all-MiniLM-L6-v2, local). Output (results/kg_v1/vectors/): vectors.npy float32 [n, 384] normalised,
vector_index.parquet (row in tickets.parquet, tk, resolved day number). The text is read inside and not written anywhere."""

from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from ew import algos
from ew.kg import settings as S
from ew.kg import tickets as T


def vdir():
    return S.sub("vectors")


def run(limit: int = 0, log=S.log):
    S.check_disk("embedding")
    t0 = time.time()
    t, texts = T.load(with_text=True)
    ok = (t["resolved"].notna() & (t["resolved"] < S.END_VAL)).to_numpy() & np.array([len(x) > 0 for x in texts])
    rows = np.flatnonzero(ok)
    if limit:
        rows = rows[:limit]
    emb = algos.build("embedder", "minilm", None, S.SEED).fit()
    log(f"embedding {len(rows):,} tickets resolved before 7 Sep (of {len(t):,} P tickets opened before 7 Sep; {int((~ok).sum()):,} without text or resolved later); model {emb.params['model']}; "
        f"estimate about {len(rows) / 250 / 60:.0f} min, {len(rows) * 384 * 4 / 1e6:.0f} MB of disk; free disk {S.free_gb():.1f} GB")
    out = np.zeros((len(rows), 384), dtype=np.float32)
    step = 4000
    for a in range(0, len(rows), step):
        b = min(len(rows), a + step)
        out[a:b] = emb.encode([texts[i] for i in rows[a:b]])
        log(f"  {b:,} / {len(rows):,} ({time.time() - t0:.0f} s)")
    name = "sample" if limit else "full"
    np.save(vdir() / f"vectors_{name}.npy", out)
    day0 = pd.Timestamp("2026-01-01")
    idx = pd.DataFrame({"row": rows, "tk": t["tk"].to_numpy()[rows], "day": (t["resolved"].iloc[rows] - day0).dt.total_seconds().to_numpy() / 86400.0})
    idx.to_parquet(vdir() / f"vector_index_{name}.parquet", index=False)
    rec = {"embedder": emb.resolved_params(), "library_versions": emb.library_versions(), "tickets_embedded": int(len(rows)), "seconds": time.time() - t0, "day_zero": str(day0.date())}
    (vdir() / f"embedding_{name}.json").write_text(json.dumps(rec, indent=1))
    log(f"embedded {len(rows):,} tickets in {time.time() - t0:.0f} s; embedding size {out.shape[1]}; free disk {S.free_gb():.1f} GB")
    return rec
