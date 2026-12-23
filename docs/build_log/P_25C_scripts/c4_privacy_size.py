"""25-C check (d) (and sizes): privacy scan of every file in dashboard_site/ (data/ included) and the size of the folder and of each file.
Scans: hashed PC keys, the 205 raw team names and every raw hardware-model name of the registry (searched as text in every file), operating-system names, language words, ticket-number patterns, e-mail addresses,
calendar dates and week codes, absolute paths. Reports counts only; no hit text is written for a name.
    .venv/bin/python docs/build_log/P_25C_scripts/c4_privacy_size.py
Writes reports/p_25c/privacy_scan.csv and sizes.csv.
"""
import csv, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
import pandas as pd
SITE = ROOT / "dashboard_site"; REP = ROOT / "reports" / "p_25c"
files = sorted(p for p in SITE.rglob("*") if p.is_file())
texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in files}
from ew.core import paths
reg = pd.read_parquet(paths.get_fleet_store() / "pcs.parquet", columns=["model", "chassis_type"])
models = sorted({str(m).strip() for m in reg["model"].dropna().unique() if len(str(m).strip()) >= 5})
teams = json.loads((ROOT / "reports" / "p_25b" / "scores" / "classes.json").read_text())["team"]
PAT = {
    "pc_key (pc_ + 12 hex)": re.compile(r"pc_[0-9a-f]{12}"),
    "operating-system name": re.compile(r"\b(windows|macos|mac os|linux|android|ios|chromeos)\b", re.I),
    "language word": re.compile(r"\b(language|english|spanish|portuguese|french|german|chinese|japanese|korean|hindi)\b", re.I),
    "ticket number (INC/CS/TASK/RITM + digits)": re.compile(r"\b(INC|CS|SCTASK|TASK|RITM|CHG)\d{5,}\b"),
    "e-mail address": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "calendar date (yyyy-mm-dd)": re.compile(r"\b20\d\d-\d\d-\d\d\b"),
    "month name with a day": re.compile(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b", re.I),
    "week code (W22-W44, 2026-Wnn)": re.compile(r"\b(2026-)?W[2-4]\d\b"),
    "absolute path": re.compile(r"(/Users/|/private/|/var/folders|file:///)"),
    "secrets/token words": re.compile(r"(\.secrets|api[_-]?key|password|passwd|bearer )", re.I),
}
rows = []
for name, rx in PAT.items():
    # the stylesheet and script are code: a word such as "password" there would still count
    hits = {str(p.relative_to(SITE)): len(rx.findall(t)) for p, t in texts.items() if rx.search(t)}
    rows.append({"scan": name, "files_with_hits": len(hits), "total_hits": sum(hits.values()), "where": json.dumps(hits)})
for label, names in (("raw team name (205, searched as text)", teams), ("raw hardware-model name (registry, searched as text)", models)):
    found = {}
    for n in names:
        for p, t in texts.items():
            if n in t:
                found[str(p.relative_to(SITE))] = found.get(str(p.relative_to(SITE)), 0) + 1
    rows.append({"scan": label, "files_with_hits": len(found), "total_hits": sum(found.values()), "where": json.dumps(found), "names_searched": len(names)})
with open(REP / "privacy_scan.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["scan", "files_with_hits", "total_hits", "names_searched", "where"]); w.writeheader(); [w.writerow(r) for r in rows]
for r in rows: print(f"{r['scan']:60s} files {r['files_with_hits']}  hits {r['total_hits']}  {r['where'][:140] if r['total_hits'] else ''}")
sizes = [{"file": str(p.relative_to(SITE)), "bytes": p.stat().st_size, "MB": round(p.stat().st_size / 1e6, 3)} for p in files]
sizes.append({"file": "(whole folder)", "bytes": sum(s["bytes"] for s in sizes), "MB": round(sum(s["bytes"] for s in sizes) / 1e6, 3)})
with open(REP / "sizes.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["file", "bytes", "MB"]); w.writeheader(); w.writerows(sizes)
for s in sizes: print(f"{s['file']:28s} {s['bytes']:>10,} bytes  {s['MB']} MB")
print("files scanned:", len(files), "; models searched:", len(models))
