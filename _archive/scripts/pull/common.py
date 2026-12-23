"""Shared helpers for the 22 Oct pull. Writes only to data/incoming/ and runs/2026-10-22_pull/."""

import csv
import gzip
import hashlib
import json
import os
import shutil
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True    # never write .pyc files into folders outside scripts/pull/
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

INCOMING = ROOT / "data" / "incoming"
RUN = ROOT / "runs" / "2026-10-22_pull"
MANIFEST = INCOMING / "PULL_MANIFEST.csv"
STATE = RUN / "state.json"
LOG = RUN / "pull.log"
MIN_FREE_GB = 15.0
CHUNK = 1 << 22
FIELDS = ["source", "table", "pull", "group", "week", "file", "rows", "pcs", "first_day", "last_day", "size_bytes",
          "sha256_gz", "sha256_plain_before_gzip", "verified", "bytes_scanned", "cost_usd", "query_job", "pulled_at",
          "notes"]
_lock = threading.RLock()


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(msg):
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    RUN.mkdir(parents=True, exist_ok=True)
    with _lock, open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def free_gb():
    return shutil.disk_usage(ROOT).free / 1e9


def check_disk(extra_gb=0.0):
    """Stop before free space would fall under the floor."""
    f = free_gb()
    if f - extra_gb < MIN_FREE_GB:
        raise SystemExit(f"STOP: {f:.1f} GB free (need {MIN_FREE_GB} GB + {extra_gb:.1f} GB); nothing more is written")
    return f


def folder_gb(p=INCOMING):
    return sum(f.stat().st_size for f in Path(p).rglob("*") if f.is_file()) / 1e9 if Path(p).exists() else 0.0


def load_state():
    with _lock:
        return json.loads(STATE.read_text()) if STATE.exists() else {}


def update_state(path, value):
    """state['a']['b'] = value for path 'a/b'; written atomically after every change."""
    with _lock:
        s = load_state()
        d = s
        keys = path.split("/")
        for k in keys[:-1]:
            d = d.setdefault(k, {})
        d[keys[-1]] = value
        RUN.mkdir(parents=True, exist_ok=True)
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(s, indent=1, default=str))
        os.replace(tmp, STATE)


def manifest_add(row):
    with _lock:
        INCOMING.mkdir(parents=True, exist_ok=True)
        new = not MANIFEST.exists()
        with open(MANIFEST, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in FIELDS})


QUERY_LOG = RUN / "query_log.csv"
QUERY_FIELDS = ["time", "name", "kind", "dry_run_bytes", "dry_run_cost_usd", "status", "billed_bytes", "billed_cost_usd",
                "job_id", "note"]
USD_PER_TB = 6.25
BUDGET_TOTAL_BYTES = 1e12      # approved for this prompt
BUDGET_PER_QUERY_BYTES = 200e9


def query_log(row):
    with _lock:
        RUN.mkdir(parents=True, exist_ok=True)
        new = not QUERY_LOG.exists()
        with open(QUERY_LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, QUERY_FIELDS)
            if new:
                w.writeheader()
            w.writerow({k: row.get(k, "") for k in QUERY_FIELDS} | {"time": now()})


def billed_total():
    """Bytes billed so far by this prompt (from state; a query counts when it finished)."""
    return float(load_state().get("budget", {}).get("billed_bytes", 0))


def add_billed(b):
    with _lock:
        s = load_state().get("budget", {})
        update_state("budget", {"billed_bytes": float(s.get("billed_bytes", 0)) + float(b)})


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


def compress_plain(plain, gz):
    """Prompt-3 procedure for one plain file: sha256, gzip to .partial, decompress and compare, rename, delete plain."""
    plain, gz = Path(plain), Path(gz)
    if gz.exists():
        raise SystemExit(f"{gz} exists - refusing to overwrite")
    h_plain = sha256_file(plain)
    part = gz.with_name(gz.name + ".partial")
    gz.parent.mkdir(parents=True, exist_ok=True)
    with open(plain, "rb") as src, gzip.open(part, "wb", compresslevel=6) as dst:
        for b in iter(lambda: src.read(CHUNK), b""):
            dst.write(b)
    if sha256_gunzip(part) != h_plain:
        part.unlink()
        raise SystemExit(f"CHECKSUM MISMATCH for {plain}; plain file kept")
    os.replace(part, gz)
    h_gz = sha256_file(gz)
    plain.unlink()
    return h_plain, h_gz


class GzWriter:
    """Streams JSON lines into <final>.partial (gzip) while hashing the plain bytes; close() decompresses the file,
    compares the hash with the plain stream's, then renames it. Same check as compress_plain without a plain copy."""

    def __init__(self, final):
        self.final = Path(final)
        self.part = self.final.with_name(self.final.name + ".partial")
        self.final.parent.mkdir(parents=True, exist_ok=True)
        if self.final.exists():
            raise SystemExit(f"{self.final} exists - refusing to overwrite")
        self.f = gzip.open(self.part, "wb", compresslevel=6)
        self.h = hashlib.sha256()
        self.rows, self.pcs, self.first, self.last = 0, set(), None, None

    def write(self, line, pc=None, days=()):
        b = line.encode("utf-8")
        self.f.write(b)
        self.h.update(b)
        self.rows += 1
        if pc is not None:
            self.pcs.add(pc)
        for day in days:
            if day:
                day = str(day)[:10]
                self.first = day if self.first is None or day < self.first else self.first
                self.last = day if self.last is None or day > self.last else self.last

    def abort(self):
        try:
            self.f.close()
        finally:
            if self.part.exists():
                self.part.unlink()

    def close(self):
        self.f.close()
        h_plain = self.h.hexdigest()
        if sha256_gunzip(self.part) != h_plain:
            self.part.unlink()
            raise SystemExit(f"CHECKSUM MISMATCH for {self.final}; file discarded")
        os.replace(self.part, self.final)
        return {"rows": self.rows, "pcs": len(self.pcs), "first_day": self.first or "", "last_day": self.last or "",
                "size_bytes": self.final.stat().st_size, "sha256_gz": sha256_file(self.final),
                "sha256_plain_before_gzip": h_plain, "verified": "gunzip sha256 == plain sha256"}
