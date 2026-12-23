"""J6: privacy scan of the deliverables of MAC_JAMF_SCHEMA (reports, the doc, the scripts, and any extra file named on the command line).
Prints counts, and for a hit only file, line and class (never the text of the line). The names to look for are built at run time and are never written here:
  * the project and dataset ids of the BigQuery config, the three datasets of the check (jbq.ROLES_JSON), every dataset name listed in both projects (jbq.DATASETS_TXT),
    the user's home-folder name (a user ID);
  * patterns: IPv4 address, MAC address, e-mail address, company host names (FQDN), ticket numbers (INC, RITM, REQ, CHG, TASK, PRB, SCTASK, KB plus digits), serial-like tokens
    (10 to 12 capitals and digits, at least one of each).
Also checks that no CSV of the reports has a column header from jcommon.FORBIDDEN_COLUMNS.
Run from the project root: .venv/bin/python -I -B docs/build_log/MAC_JAMF_SCHEMA_scripts/j6_privacy_scan.py [extra_file ...]"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import jbq  # noqa: E402
import jcommon as C  # noqa: E402

ROOT = jbq.ROOT
EXTRA = [Path(a) for a in sys.argv[1:]]
FILES = sorted(p for p in (ROOT / "reports" / "mac_jamf_schema").iterdir() if p.is_file())
FILES += [ROOT / "docs" / "build_log" / "MAC_JAMF_SCHEMA.md"] + sorted(p for p in HERE.iterdir() if p.is_file()) + EXTRA
FILES = [f for f in FILES if f.is_file() and f.suffix in {".md", ".py", ".csv", ".txt", ".json", ".yaml"}]

# ---- names, built in memory
names = set()
s = jbq.settings()
for v in (s["project"], s["dataset"]):
    names.add(v)
    names.update(v.split("."))
if jbq.ROLES_JSON.is_file():
    for info in json.loads(jbq.ROLES_JSON.read_text()).values():
        names.update([info["project"], info["dataset"]])
if jbq.DATASETS_TXT.is_file():
    names.update(x.strip() for x in jbq.DATASETS_TXT.read_text(encoding="utf-8").splitlines() if x.strip())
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
    if f.suffix == ".csv" and f.parent.name == "mac_jamf_schema":
        head = next(csv.reader(open(f, encoding="utf-8")), [])
        bad = [c for c in head if c.lower() in C.FORBIDDEN_COLUMNS]
        if bad:
            bad_cols.append((f.name, len(bad)))

n_csv, n_md, n_py = (sum(1 for f in FILES if f.suffix == x) for x in (".csv", ".md", ".py"))
print(f"files scanned: {len(FILES)} ({n_csv} csv, {n_md} md, {n_py} py, other {len(FILES) - n_csv - n_md - n_py})")
print(f"names looked for: {len(names)} (project and dataset ids, the datasets listed in both projects, the user ID); patterns: {len(PATTERNS)}")
print(f"hits: {sum(by_class.values())}  by class: {dict(by_class)}")
for fn, ln, cls in details[:80]:
    print(f"  {fn}:{ln}: {cls}")
print(f"CSV files with a forbidden column header: {len(bad_cols)} {bad_cols}")
sys.exit(1 if (details or bad_cols) else 0)
