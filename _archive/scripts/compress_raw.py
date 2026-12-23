#!/usr/bin/env python3
"""Lossless gzip of the plain .jsonl raw pulls in data/raw/, one file at a time, checksum-verified.

The one allowed change to raw files (the content does not change, only its encoding). Per file:
  1. sha256 of the plain file;
  2. write <name>.jsonl.gz.partial (gzip level 6);
  3. decompress the .partial and check its sha256 equals the plain file's - stop at the first mismatch;
  4. rename to <name>.jsonl.gz, give it the plain file's modification time (caches keyed on raw-file times stay valid);
  5. only then remove the plain file.
Both checksums go to data/raw/_compress_log.csv (and from there to data/MANIFEST.csv).

  python3 scripts/compress_raw.py --list                 # plain .jsonl files left
  python3 scripts/compress_raw.py --sample N             # compress N sample files (different sources), report ratio
  python3 scripts/compress_raw.py --all                  # compress every remaining plain .jsonl file
"""

import argparse
import csv
import gzip
import hashlib
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import config as C  # noqa: E402

LOG = C.RAW / "_compress_log.csv"
FIELDS = ["plain_path", "gz_path", "bytes_plain", "bytes_gz", "ratio", "sha256_plain", "sha256_gz",
          "sha256_decompressed", "seconds", "compressed_at"]
CHUNK = 1 << 22


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def sha256_gunzip(p):
    h = hashlib.sha256()
    with gzip.open(p, "rb") as f:
        for b in iter(lambda: f.read(CHUNK), b""):
            h.update(b)
    return h.hexdigest()


def plain_files():
    return sorted(C.RAW.rglob("*.jsonl"), key=lambda p: str(p))


def compress(p, log=print):
    t0 = time.time()
    gz, part = p.with_name(p.name + ".gz"), p.with_name(p.name + ".gz.partial")
    if gz.exists():
        sys.exit(f"{gz} exists - refusing to overwrite")
    h_plain = sha256_file(p)
    with open(p, "rb") as src, gzip.open(part, "wb", compresslevel=6) as dst:
        for b in iter(lambda: src.read(CHUNK), b""):
            dst.write(b)
    h_back = sha256_gunzip(part)
    if h_back != h_plain:
        part.unlink()
        sys.exit(f"CHECKSUM MISMATCH after decompressing {part}; plain file kept, nothing removed")
    st = p.stat()
    os.rename(part, gz)
    os.utime(gz, (st.st_atime, st.st_mtime))
    home = C.DATA.parent                     # log paths relative to the data home ($ORION_HOME or the project root)
    row = {"plain_path": str(p.relative_to(home)), "gz_path": str(gz.relative_to(home)), "bytes_plain": st.st_size,
           "bytes_gz": gz.stat().st_size, "ratio": round(gz.stat().st_size / st.st_size, 4), "sha256_plain": h_plain,
           "sha256_gz": sha256_file(gz), "sha256_decompressed": h_back, "seconds": round(time.time() - t0, 1),
           "compressed_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    new = not LOG.exists()
    with open(LOG, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    p.unlink()                                            # only now: the .gz is verified
    log(f"  {row['plain_path']}: {st.st_size / 1e9:.2f} GB -> {row['bytes_gz'] / 1e9:.3f} GB "
        f"(ratio {row['ratio']:.3f}, {row['seconds']} s)")
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--sample", type=int)
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    files = plain_files()
    print(f"{len(files)} plain .jsonl files, {sum(f.stat().st_size for f in files) / 1e9:.2f} GB")
    if a.list:
        for f in files:
            print(" ", f.relative_to(ROOT), f"{f.stat().st_size / 1e9:.3f} GB")
    if a.sample:
        picks, seen = [], set()
        for f in sorted(files, key=lambda f: f.stat().st_size):    # smallest file of each source/pull first
            key = (f.parts[-4] if "orion" in f.parts else "snow", f.name.split(".")[0])
            if key[1] not in seen and len(picks) < a.sample and f.stat().st_size > 50e6:
                picks.append(f)
                seen.add(key[1])
        rows = [compress(f) for f in picks]
        print(f"sample ratio (bytes gz / plain): {sum(r['bytes_gz'] for r in rows) / sum(r['bytes_plain'] for r in rows):.4f}")
    if a.all:
        for f in files:
            compress(f)
        print("all plain .jsonl files compressed")


if __name__ == "__main__":
    main()
