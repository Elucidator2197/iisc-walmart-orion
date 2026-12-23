#!/usr/bin/env python3
"""Re-check every fleet_uniform file against PULL_MANIFEST.csv and write runs/2026-10-23_pull/report_by_table.csv."""

import gzip
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "data" / "incoming"
RUN = ROOT / "runs" / "2026-10-23_pull"


def chk(r):
    p = INC / r["file"]
    hg, h, n = hashlib.sha256(), hashlib.sha256(), 0
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            hg.update(b)
    with gzip.open(p, "rb") as f:
        for line in f:
            h.update(line)
            n += 1
    bad = []
    if p.stat().st_size != int(r["size_bytes"]):
        bad.append("size")
    if hg.hexdigest() != r["sha256_gz"]:
        bad.append("sha_gz")
    if h.hexdigest() != r["sha256_plain_before_gzip"]:
        bad.append("sha_plain")
    if n != int(r["rows"]):
        bad.append("rows")
    return r["file"], bad


def main():
    pull, state, out = (sys.argv[1:4] + [None] * 3)[:3] if len(sys.argv) > 1 else (None, None, None)
    pull, state, out = pull or "fleet_uniform", state or "state.json", out or "report_by_table.csv"
    m = pd.read_csv(INC / "PULL_MANIFEST.csv", dtype=str)
    m = m[m.pull == pull].copy()
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(chk, m.to_dict("records"), chunksize=1))
    bad = [x for x in res if x[1]]
    print("files", len(m), "mismatches", len(bad), bad[:5])
    left = [os.path.join(d, f) for d, _, fs in os.walk(INC / pull) for f in fs if f.endswith((".partial", ".jsonl"))]
    print("leftover partial/plain files", len(left), left[:3])
    print("jsonl.gz on disk", sum(1 for d, _, fs in os.walk(INC / pull) for f in fs if f.endswith(".jsonl.gz")))
    for c in ("rows", "size_bytes", "bytes_scanned", "cost_usd"):
        m[c] = m[c].astype(float)
    st = json.load(open(RUN / state))["tables"]
    g = m.groupby("table").agg(files=("file", "size"), rows=("rows", "sum"), gz_gb=("size_bytes", lambda s: s.sum() / 1e9),
                               scan_gb=("bytes_scanned", lambda s: s.sum() / 1e9), usd=("cost_usd", "sum"),
                               first=("first_day", "min"), last=("last_day", "max")).loc[list(st)]
    g["pcs"] = pd.Series({t: v["pcs"] for t, v in st.items()})
    g["days"] = pd.Series({t: v["days"] for t, v in st.items()})
    g["subset_k_of_1000"] = pd.Series({t: v.get("k", 1000) for t, v in st.items()})
    print(g.round(2).to_string())
    print("TOTAL rows", int(g.rows.sum()), "gz GB", round(g.gz_gb.sum(), 2), "scan GB", round(g.scan_gb.sum(), 1),
          "usd", round(g.usd.sum(), 2))
    g.round(3).to_csv(RUN / out)
    sys.exit(1 if bad or left else 0)


if __name__ == "__main__":
    main()
