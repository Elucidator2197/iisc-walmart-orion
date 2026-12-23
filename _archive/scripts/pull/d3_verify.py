#!/usr/bin/env python3
"""Prompt D3 check: re-read every file of the D3 pulls listed in the two manifests (data/incoming/PULL_MANIFEST_D3_orion.csv and
PULL_MANIFEST_D3.csv) and compare with what was recorded at write time:
  - sha256 of the .gz file == manifest sha256_gz
  - number of lines after gunzip == manifest rows
  - unique hosts and days (Orion files; read from the JSON text, no data rows printed or stored)
Writes runs/2026-10-24_D3/verify_files.csv (one row per file) and verify_queries.csv (one row per pull and table, unions over weeks).
Read-only on data/incoming; writes only into runs/2026-10-24_D3/."""
import csv
import hashlib
import re
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
INC = ROOT / "data" / "incoming"
P_DAY = re.compile(rb'"day":"([0-9]{4}-[0-9]{2}-[0-9]{2})"')
P_HOST = re.compile(rb'"host":"([^"]*)"')


def one(args):
    rel, sha_rec, rows_rec, source = args
    p = INC / rel
    if not p.exists():
        return {"file": rel, "exists": False}
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""):
            h.update(b)
    hosts, days, lines, tail = set(), set(), 0, b""
    d = zlib.decompressobj(31)
    with open(p, "rb") as f:
        while True:
            raw = f.read(1 << 24)
            if not raw:
                break
            chunk = tail + d.decompress(raw)
            i = chunk.rfind(b"\n")
            body, tail = chunk[:i + 1], chunk[i + 1:]
            lines += body.count(b"\n")
            if source == "orion" and body:
                hosts.update(P_HOST.findall(body))
                days.update(P_DAY.findall(body))
        tail += d.flush()
    if tail.strip():
        lines += tail.count(b"\n") + (0 if tail.endswith(b"\n") else 1)
    hosts = {int.from_bytes(hashlib.blake2b(x, digest_size=8).digest(), "big") for x in hosts}      # stable across worker processes
    return {"file": rel, "exists": True, "sha_ok": h.hexdigest() == sha_rec, "rows_counted": lines, "rows_manifest": int(rows_rec),
            "rows_ok": lines == int(rows_rec), "size_bytes": p.stat().st_size, "hosts": hosts, "days": {x.decode() for x in days}}


def main():
    jobs, meta = [], {}
    for mf, src in ((INC / "PULL_MANIFEST_D3_orion.csv", "orion"), (INC / "PULL_MANIFEST_D3.csv", "snow")):
        if not mf.exists():
            continue
        m = pd.read_csv(mf, dtype=str, keep_default_na=False)
        for r in m.itertuples():
            if r.file in meta:
                continue
            meta[r.file] = (src, r.pull, r.table, r.week)
            jobs.append((r.file, r.sha256_gz, r.rows, src))
    out, agg = [], {}
    with ProcessPoolExecutor(8) as ex:
        for res in ex.map(one, jobs, chunksize=1):
            src, pull, table, week = meta[res["file"]]
            row = {"source": src, "pull": pull, "table": table, "week": week, "file": res["file"], "exists": res["exists"]}
            if res["exists"]:
                row |= {k: res[k] for k in ("sha_ok", "rows_counted", "rows_manifest", "rows_ok", "size_bytes")}
                row |= {"hosts": len(res["hosts"]), "days": len(res["days"])}
                a = agg.setdefault((src, pull, table), {"files": 0, "rows": 0, "bytes": 0, "hosts": set(), "days": set(), "bad": 0})
                a["files"] += 1
                a["rows"] += res["rows_counted"]
                a["bytes"] += res["size_bytes"]
                a["hosts"] |= res["hosts"]
                a["days"] |= res["days"]
                a["bad"] += int(not (res["sha_ok"] and res["rows_ok"]))
            else:
                a = agg.setdefault((src, pull, table), {"files": 0, "rows": 0, "bytes": 0, "hosts": set(), "days": set(), "bad": 0})
                a["bad"] += 1
            out.append(row)
            print(f"verified {len(out)}/{len(jobs)}", file=sys.stderr, end="\r")
    keys = ["source", "pull", "table", "week", "file", "exists", "sha_ok", "rows_counted", "rows_manifest", "rows_ok", "size_bytes", "hosts", "days"]
    with open(RUN / "verify_files.csv", "w", newline="") as f:
        w = csv.DictWriter(f, keys)
        w.writeheader()
        w.writerows(out)
    with open(RUN / "verify_queries.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["source", "pull", "table", "files", "rows", "bytes", "unique_hosts", "unique_days", "files_failing"])
        for (src, pull, table), a in sorted(agg.items()):
            w.writerow([src, pull, table, a["files"], a["rows"], a["bytes"], len(a["hosts"]) or "", len(a["days"]) or "", a["bad"]])
    bad = sum(a["bad"] for a in agg.values())
    print(f"\n{len(out)} files checked, {bad} failing (sha256 or line count)")


if __name__ == "__main__":
    main()
