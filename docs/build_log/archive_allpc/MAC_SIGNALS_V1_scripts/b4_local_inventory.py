"""B4: what the local copies hold, by table folder and column NAME only (no value is printed or written).
Reads, for each table folder of data/raw/orion and of the pull / add-on folders of data/features, the column names of up to 3 sample files (first, middle, last by name):
parquet -> file schema; jsonl.gz / jsonl -> keys of the first record; csv -> header. Only explicit folders are walked (never the project root).
Output: results/mac_signals_v1/_tmp/b4_local_inventory.csv (scratch) with folder, file counts, week range and the union of column names.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b4_local_inventory.py"""

import csv
import gzip
import json
import os
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

ROOT = common.ROOT
OUT = ROOT / "results" / "mac_signals_v1" / "_tmp" / "b4_local_inventory.csv"

ROOTS = [
    "data/raw/orion",
    "data/features/backfill_vpn1_raw",
    "data/features/backfill_vpn1_tables",
    "data/features/backfill_vpn2_raw",
    "data/features/backfill_vpn2_tables",
    "data/features/addon_tables",
    "data/features/addons",
    "data/features/fix_extra",
    "data/features/log_availability",
    "data/store/fleet",                 # pcs / pcs_base / profile_history / telemetry (the 'extra' folder is read below, one table per sub-folder)
    "data/store/fleet/extra",
    "data/incoming",
]
SKIP = {("data/store/fleet", "extra"), ("data/store/fleet", "_build.json")}
EXT = (".parquet", ".jsonl.gz", ".jsonl", ".csv", ".csv.gz", ".json.gz")
WEEK = re.compile(r"(20\d\d-W\d\d)")


def names_of(path: Path):
    p = str(path)
    try:
        if p.endswith(".parquet"):
            return list(pq.read_schema(p).names)
        if p.endswith(".jsonl.gz") or p.endswith(".json.gz"):
            with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        obj = json.loads(line)
                        return list(obj.keys()) if isinstance(obj, dict) else []
            return []
        if p.endswith(".jsonl"):
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        obj = json.loads(line)
                        return list(obj.keys()) if isinstance(obj, dict) else []
            return []
        if p.endswith(".csv"):
            with open(p, encoding="utf-8", errors="replace") as f:
                return next(csv.reader(f))
        if p.endswith(".csv.gz"):
            with gzip.open(p, "rt", encoding="utf-8", errors="replace") as f:
                return next(csv.reader(f))
    except Exception as e:      # noqa: BLE001
        return [f"<unreadable: {type(e).__name__}>"]
    return []


rows = []
for root in ROOTS:
    base = ROOT / root
    if not base.is_dir():
        print("missing folder:", root)
        continue
    for ent in sorted(os.scandir(base), key=lambda e: e.name):
        if (root, ent.name) in SKIP:
            continue
        if not ent.is_dir():
            files = [Path(ent.path)] if ent.name.endswith(EXT) else []
            folder = "(files directly in the folder)"
            if files:
                cols = []
                for f in files[:3]:
                    for c in names_of(f):
                        if c not in cols:
                            cols.append(c)
                rows.append([root, ent.name, 1, "file", "", "", ";".join(cols)])
            continue
        files, weeks = [], set()
        for dp, dn, fn in os.walk(ent.path):
            for n in fn:
                if n.endswith(EXT):
                    files.append(Path(dp) / n)
                    m = WEEK.search(str(Path(dp) / n))
                    if m:
                        weeks.add(m.group(1))
        files.sort()
        sample = [files[0], files[len(files) // 2], files[-1]] if files else []
        cols = []
        for f in dict.fromkeys(sample):
            for c in names_of(f):
                if c not in cols:
                    cols.append(c)
        types = sorted({("parquet" if str(f).endswith(".parquet") else "jsonl" if ".jsonl" in str(f) else "csv" if ".csv" in str(f) else "json") for f in files})
        rows.append([root, ent.name, len(files), "+".join(types), min(weeks) if weeks else "", max(weeks) if weeks else "", ";".join(cols)])

OUT.parent.mkdir(parents=True, exist_ok=True)
with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["root", "folder", "n_files", "types", "first_week", "last_week", "columns"])
    w.writerows(rows)
print(f"{len(rows)} folders described -> scratch csv")
