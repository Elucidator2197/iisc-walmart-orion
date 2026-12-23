"""Step 0 / A1: walk the project and list every file that could hold data.

Read-only. Writes docs/eda/step0/_work/files_walk.csv (one row per file, metadata only).
Skipped on purpose (not data): .venv, .git, .secrets (credentials), __pycache__, .pytest_cache,
.vscode, .wibey, .streamlit, src/tests/app code trees (py/yaml/md/txt are only counted, not listed).
"""
import csv
import os
import re
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
OUT = os.path.join(ROOT, "docs/eda/step0/_work")
os.makedirs(OUT, exist_ok=True)

SKIP_DIRS = {".venv", ".git", ".secrets", "__pycache__", ".pytest_cache", ".vscode", ".wibey", ".streamlit",
             "node_modules", "site-packages"}
# exclude our own output folder
SKIP_PREFIX = ("docs/eda/step0",)
DATA_EXT = {".parquet", ".csv", ".tsv", ".json", ".jsonl", ".gz", ".npy", ".npz", ".pkl", ".pickle", ".joblib",
            ".xlsx", ".xls", ".db", ".sqlite", ".duckdb", ".feather", ".arrow", ".orc", ".h5", ".txt", ".log",
            ".done", ".sample", ".bak", ".sha256", ".png", ".md", ".yaml", ".yml", ".py", ".html"}
rows = []
other_counts = {}
t0 = time.time()
for dp, dns, fns in os.walk(ROOT):
    rel = os.path.relpath(dp, ROOT)
    dns[:] = [d for d in dns if d not in SKIP_DIRS]
    if any(rel == p or rel.startswith(p + "/") for p in SKIP_PREFIX):
        dns[:] = []
        continue
    for fn in fns:
        p = os.path.join(dp, fn)
        try:
            st = os.lstat(p)
        except OSError as e:
            rows.append([os.path.relpath(p, ROOT), "", "", "", f"stat error: {e}"])
            continue
        ext = os.path.splitext(fn)[1].lower()
        if fn.endswith(".jsonl.gz"):
            ext = ".jsonl.gz"
        elif fn.endswith(".csv.gz"):
            ext = ".csv.gz"
        relp = os.path.relpath(p, ROOT)
        rows.append([relp, ext, st.st_size, int(st.st_mtime), ""])

with open(os.path.join(OUT, "files_walk.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["path", "ext", "size_bytes", "mtime_epoch", "note"])
    w.writerows(rows)
print("files:", len(rows), "secs:", round(time.time() - t0, 1))
