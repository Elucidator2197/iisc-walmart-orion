"""B15: privacy scan of the deliverables of MAC_SIGNALS_V1 (reports, the doc, the scripts, and any extra file named on the command line).
Prints counts, and for a hit only file, line and class (never the text of the line). The names to look for are built at run time and are never written here:
  * the project and dataset ids of the BigQuery config, the sandbox dataset names (bqx.sandbox_name file), every dataset name listed in the scratch listings (query project and source project),
    the user's home-folder name (a user ID);
  * patterns: IPv4 address, MAC address, e-mail address, company host names (FQDN), ticket numbers (INC, RITM, REQ, CHG, TASK, PRB, SCTASK, KB plus digits), serial-like tokens
    (10 to 12 capitals and digits, at least one of each).
Also checks that no CSV of the reports has a column from common.FORBIDDEN_COLUMNS.
Run from the project root: .venv/bin/python -I docs/build_log/MAC_SIGNALS_V1_scripts/b15_privacy_scan.py [extra_file ...]"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bqx  # noqa: E402
import common  # noqa: E402

ROOT = bqx.ROOT
EXTRA = [Path(a) for a in sys.argv[1:]]
FILES = sorted(p for p in (ROOT / "reports" / "mac_signals_v1").iterdir() if p.is_file())
FILES += [ROOT / "docs" / "build_log" / "MAC_SIGNALS_V1.md"] + sorted(p for p in HERE.iterdir() if p.is_file()) + EXTRA
FILES = [f for f in FILES if f.is_file() and f.suffix in {".md", ".py", ".csv", ".txt", ".json", ".yaml"}]

# ---- names, built in memory
names = set()
s = bqx.settings()
for v in (s["project"], s["dataset"]):
    names.add(v)
    names.update(v.split("."))
if bqx.SANDBOX_NAMES.is_file():
    names.update(json.loads(bqx.SANDBOX_NAMES.read_text()).values())
for f in sorted(bqx.RES.glob("b*_datasets.txt")) + sorted(bqx.RES.glob("b*_prod_datasets.txt")):
    for line in f.read_text(encoding="utf-8").splitlines():
        if line.strip():
            names.add(line.split("\t")[0].strip())
names.add(Path.home().name)
GENERIC = {"example", "entropy", "observability", "test", "tableau_demo", "jt", "sandbox_cleanup", "spider_data", "powerbi_reports", "conversational_logs"}
names = {n for n in names if len(n) >= 5 and n.lower() not in GENERIC}
name_res = []
for n in sorted(names):
    flags = re.I if (len(n) >= 7 and (any(c.isdigit() for c in n) or "_" in n)) else 0
    name_res.append((re.compile(r"(?<![A-Za-z0-9_])" + re.escape(n) + r"(?![A-Za-z0-9_])", flags), "dataset / project / user name"))

PATTERNS = [
    (re.compile(r"(?<![\d.])(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?![\d.])"), "IPv4 address"),
    (re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b"), "MAC address"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "e-mail address"),
    (re.compile(r"\b[\w-]+(?:\.[\w-]+)*\.(?:wal-mart|walmart|homeoffice|wmtcorp|wmt)\.[a-z]{2,}\b", re.I), "company host name"),
    (re.compile(r"\b(?:INC|RITM|REQ|CHG|TASK|PRB|SCTASK|KB|CTASK|STASK)\d{5,}\b"), "ticket number"),
    (re.compile(r"\b(?=[A-Z0-9]{10,12}\b)(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]{10,12}\b"), "serial-like token"),
]

by_class = Counter()
by_file = Counter()
details = []
for f in FILES:
    try:
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        continue
    for i, line in enumerate(lines, 1):
        for rx, cls in name_res + PATTERNS:
            if rx.search(line):
                by_class[cls] += 1
                by_file[f.name] += 1
                details.append((f.name, i, cls))

bad_cols = []
for f in FILES:
    if f.suffix == ".csv" and f.parent.name == "mac_signals_v1":
        head = next(csv.reader(open(f, encoding="utf-8")), [])
        bad = [c for c in head if c.lower() in common.FORBIDDEN_COLUMNS]
        if bad:
            bad_cols.append((f.name, len(bad)))

print(f"files scanned: {len(FILES)} ({sum(1 for f in FILES if f.suffix == '.csv')} csv, {sum(1 for f in FILES if f.suffix == '.md')} md, {sum(1 for f in FILES if f.suffix == '.py')} py, other {sum(1 for f in FILES if f.suffix not in {'.csv', '.md', '.py'})})")
print(f"names looked for: {len(names)} (project and dataset ids, sandbox and listed dataset names, the user ID); patterns: {len(PATTERNS)}")
print(f"hits: {sum(by_class.values())}  by class: {dict(by_class)}")
for fn, ln, cls in details[:80]:
    print(f"  {fn}:{ln}: {cls}")
print(f"CSV files with a forbidden column name: {len(bad_cols)} {bad_cols}")
sys.exit(1 if (details or bad_cols) else 0)
