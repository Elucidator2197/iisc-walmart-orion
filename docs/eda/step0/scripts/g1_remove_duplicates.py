"""Remove the duplicates identified in Step 0 (user-approved). Dry run by default; pass --apply to delete.

Scope (and nothing else):
  1. 16 files under _archive/ that are byte-identical to a live copy elsewhere (hash re-checked now, live copy must exist).
  2. the directory data/store/tickets/_by_folder (resume cache of build_ticket_store; identical tickets verified in Step 0).
Not touched: identical copies between data/incoming and data/raw (code and test fixtures read both).
Writes docs/eda/step0/REMOVED_DUPLICATES.csv with every path removed.
"""
import csv
import hashlib
import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
STEP0 = os.path.join(ROOT, "docs/eda/step0")
APPLY = "--apply" in sys.argv


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(8 * 1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()


def main():
    rows = list(csv.DictReader(open(os.path.join(STEP0, "DUPLICATE_FILES.csv"))))
    groups = {}
    for r in rows:
        groups.setdefault(r["group"], []).append(r["path"])
    todo, refused = [], []
    for g, paths in groups.items():
        arch = [p for p in paths if p.startswith("_archive/")]
        live = [p for p in paths if not p.startswith("_archive/")]
        if not arch or not live:
            continue
        for a in arch:
            ap = os.path.join(ROOT, a)
            lp = os.path.join(ROOT, live[0])
            if not (os.path.isfile(ap) and os.path.isfile(lp)) or os.path.islink(ap):
                refused.append((a, "missing or link"))
                continue
            if os.path.getsize(ap) != os.path.getsize(lp) or sha(ap) != sha(lp):
                refused.append((a, "not identical to live copy now"))
                continue
            todo.append((a, live[0], os.path.getsize(ap)))
    bf = os.path.join(ROOT, "data/store/tickets/_by_folder")
    bf_files = []
    if os.path.isdir(bf) and not os.path.islink(bf):
        for dp, _, fns in os.walk(bf):
            for fn in fns:
                bf_files.append(os.path.join(dp, fn))
    bf_size = sum(os.path.getsize(f) for f in bf_files)
    live_weeks = [f for f in os.listdir(os.path.join(ROOT, "data/store/tickets")) if f.startswith("2026-W") and f.endswith(".parquet")]
    print(f"archive files to remove: {len(todo)}, {sum(t[2] for t in todo) / 1e6:.1f} MB; refused: {len(refused)}")
    print(f"_by_folder: {len(bf_files)} files, {bf_size / 1e6:.1f} MB; live weekly ticket files present: {len(live_weeks)}")
    for a, why in refused:
        print("REFUSED", a, why)
    if not APPLY:
        print("dry run: nothing deleted")
        return
    if len(live_weeks) < 30:
        print("abort: live weekly ticket store looks incomplete")
        sys.exit(2)
    removed = []
    for a, live, size in todo:
        os.remove(os.path.join(ROOT, a))
        removed.append((a, size, f"identical to {live}"))
    for f in bf_files:
        removed.append((os.path.relpath(f, ROOT), os.path.getsize(f), "data/store/tickets/_by_folder resume cache"))
    if bf_files:
        shutil.rmtree(bf)
    with open(os.path.join(STEP0, "REMOVED_DUPLICATES.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path_removed", "size_bytes", "reason"])
        w.writerows(removed)
    print(f"removed {len(removed)} files, {sum(r[1] for r in removed) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
