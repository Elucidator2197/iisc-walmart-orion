#!/usr/bin/env python3
"""Privacy scan: every shared or shareable text file (configs/privacy.yaml scan:) checked for hostnames, serial
numbers, ticket numbers, values of the personal columns, e-mail / IP / MAC addresses, BigQuery names, the local user
name and absolute paths. Never-share files (configs/privacy.yaml never_share) are skipped - they must not leave this
laptop at all. Prints counts only, never the values. Exit code 1 if anything is found.

  python3 scripts/privacy_scan.py                     # default targets
  python3 scripts/privacy_scan.py --path DIR_OR_FILE  # also / instead scan these (e.g. an export folder)
  python3 scripts/privacy_scan.py --out runs/<date>_privacy_scan/report.md
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from orion_ew.common import privacy as P  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", action="append", default=[])
    ap.add_argument("--only-paths", action="store_true", help="scan only --path, not the default targets")
    ap.add_argument("--out")
    a = ap.parse_args()
    files = [] if a.only_paths else P.default_targets(ROOT)
    for p in a.path:
        p = Path(p)
        files += sorted(x for x in p.rglob("*") if x.is_file()) if p.is_dir() else [p]
    per, total = P.scan_files(files, ROOT)
    found = sum(total.values())
    lines = [f"# Privacy scan {datetime.now():%Y-%m-%d %H:%M}", "",
             f"{len(files)} files scanned; never-share files skipped: {', '.join(P.settings()['never_share'])}.", "",
             "| kind | count |", "|---|---:|", *[f"| {k} | {v} |" for k, v in total.items()], "",
             f"**Total findings: {found}**", ""]
    if per:
        lines += ["| file | findings |", "|---|---|", *[f"| `{f}` | {r} |" for f, r in per.items()], ""]
    text = "\n".join(lines)
    print(text)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text)
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
