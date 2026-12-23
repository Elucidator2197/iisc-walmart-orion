"""Step 0 / duplicates, level 1: byte-identical files among the data sources (candidates to delete).

Files with the same size are hashed (sha256, streamed, 8 MB chunks); groups with the same hash are identical copies.
Only files of sources with role 'data' are considered. Read-only: nothing is deleted or moved.
Writes DUPLICATE_FILES.csv (one row per file in an identical group) and prints totals.
"""
import csv
import hashlib
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(8 * 1024 * 1024)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    reg = [r for r in load_registry() if r.get("role") == "data"]
    by_size = defaultdict(list)
    sid_of = {}
    for r in reg:
        for f in r["files"]:
            sid_of[f] = r["id"]
            by_size[os.path.getsize(os.path.join(ROOT, f))].append(f)
    cand = {s: fs for s, fs in by_size.items() if len(fs) > 1 and s > 0}
    n_hash = sum(len(v) for v in cand.values())
    log(f"file duplicates: {len(cand)} size groups, {n_hash} files to hash")
    groups = defaultdict(list)
    for s, fs in cand.items():
        check_disk()
        for f in fs:
            groups[(s, sha(os.path.join(ROOT, f)))].append(f)
    dup = {k: v for k, v in groups.items() if len(v) > 1}
    total_extra = 0
    with open(os.path.join(STEP0, "DUPLICATE_FILES.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "size_bytes", "copies_in_group", "path", "source_id", "keep_first_listed"])
        for i, ((s, h), fs) in enumerate(sorted(dup.items(), key=lambda kv: -kv[0][0] * (len(kv[1]) - 1))):
            total_extra += s * (len(fs) - 1)
            for j, f in enumerate(sorted(fs)):
                w.writerow([i + 1, s, len(fs), f, sid_of.get(f, ""), "keep" if j == 0 else "extra copy"])
    print("identical-file groups:", len(dup), "extra copies:", sum(len(v) - 1 for v in dup.values()), "bytes in extra copies:", total_extra)


if __name__ == "__main__":
    main()
