"""25-C check (a), part 1: weeks 11-15 byte for byte as in the 25-B site. Compares every file of dashboard_site/ (rebuilt) with the copy made before the rebuild (reports/p_25c/dashboard_site_25b/).
    .venv/bin/python docs/build_log/P_25C_scripts/c1_checks.py
Writes reports/p_25c/files_vs_25b.csv (sha256 and size of each file in both, same or different) and prints the verdict for the five validation week files.
"""
import csv, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
NEW, OLD = ROOT / "dashboard_site", ROOT / "reports" / "p_25c" / "dashboard_site_25b"
REP = ROOT / "reports" / "p_25c"
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
names = sorted({str(p.relative_to(d)) for d in (NEW, OLD) for p in d.rglob("*") if p.is_file()})
rows = []
for n in names:
    a, b = OLD / n, NEW / n
    rows.append({"file": n, "in_25b": a.exists(), "in_new": b.exists(), "bytes_25b": a.stat().st_size if a.exists() else "", "bytes_new": b.stat().st_size if b.exists() else "",
                 "sha256_25b": h(a)[:16] if a.exists() else "", "sha256_new": h(b)[:16] if b.exists() else "", "identical": a.exists() and b.exists() and a.read_bytes() == b.read_bytes()})
with open(REP / "files_vs_25b.csv", "w", newline="") as f:
    w = csv.DictWriter(f, list(rows[0].keys())); w.writeheader(); w.writerows(rows)
for r in rows:
    print(f"{r['file']:26s} {'identical' if r['identical'] else 'DIFFERENT'}  {r['bytes_25b']} -> {r['bytes_new']}")
val = [r for r in rows if r["file"] in [f"data/week_{n}.js" for n in range(11, 16)]]
print("weeks 11-15 byte-identical:", len(val) == 5 and all(r["identical"] for r in val))
