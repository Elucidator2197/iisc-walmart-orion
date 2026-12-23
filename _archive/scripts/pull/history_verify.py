#!/usr/bin/env python3
"""Verify the files of one or more pulls against data/incoming/PULL_MANIFEST.csv (size, gzip sha256, decompressed sha256 == plain
stream sha256, row count) and list leftover .partial / plain files.   python3 scripts/pull/history_verify.py fleet_history fleet_users"""

import gzip
import hashlib
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
INC = ROOT / "data" / "incoming"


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
    return r["file"], bad, n


def main():
    pulls = sys.argv[1:]
    m = pd.read_csv(INC / "PULL_MANIFEST.csv", dtype=str)
    m = m[m.pull.isin(pulls)]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(chk, m.to_dict("records"), chunksize=1))
    bad = [x for x in res if x[1]]
    left = [os.path.join(d, f) for p in pulls for d, _, fs in os.walk(INC / p) for f in fs if f.endswith((".partial", ".jsonl"))]
    print(f"pulls {pulls}: files {len(m)}, rows {sum(x[2] for x in res):,}, mismatches {len(bad)} {bad[:3]}, leftover partial/plain {len(left)}")
    sys.exit(1 if bad or left else 0)


if __name__ == "__main__":
    main()
