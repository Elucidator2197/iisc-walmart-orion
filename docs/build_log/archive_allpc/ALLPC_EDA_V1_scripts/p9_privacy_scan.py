"""ALLPC_EDA_V1, part 9: privacy scan of everything this run wrote to docs/, reports/ and configs/.

Looks for: ticket-number patterns (INC / RITM / CHG / SCTASK / REQ followed by digits), the project's salted keys (pc_ / tk_ followed by hex), long hex strings, e-mail addresses, and any word that equals the short
host name of a registry PC (tokens of 5+ characters; the registry host list is read inside the script and never written). Writes only the number of hits per file to reports/allpc_eda_v1/privacy_scan.csv.

Run: .venv/bin/python -I docs/build_log/ALLPC_EDA_V1_scripts/p9_privacy_scan.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pandas as pd

import common as C
import p3_issues as P3

PATTERNS = {"ticket number": re.compile(r"\b(?:INC|RITM|CHG|SCTASK|REQ|PRB)\d{5,}\b", re.I), "salted key": re.compile(r"\b(?:pc|tk)_[0-9a-f]{6,}\b"), "long hex": re.compile(r"\b[0-9a-f]{24,}\b"),
            "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")}


def main() -> None:
    con = C.connect(memory="2GB", threads=2)
    hosts = set(h for h in con.execute(f"SELECT DISTINCT lower(split_part(host, '.', 1)) FROM read_parquet('{C.REG}') WHERE host IS NOT NULL").df().iloc[:, 0] if h and len(h) >= 5)
    generic = P3.dictionary()                       # system dictionary words and the hardware list: a registry host name that equals one is a generic word, counted apart
    files = sorted((C.OUT).glob("*.csv")) + sorted((C.OUT).glob("*.md")) + [C.ROOT / "docs" / "build_log" / "ALLPC_EDA_V1.md", C.ROOT / "configs" / "issue_rules_proposal.yaml",
                                                                          C.ROOT / "configs" / "issues_allpc_proposal.yaml"] + sorted((C.ROOT / "docs" / "build_log" / "ALLPC_EDA_V1_scripts").glob("*.py"))
    rows = []
    for f in files:
        if f.name == "privacy_scan.csv":
            continue
        txt = f.read_text(errors="ignore")
        r = {"file": str(f.relative_to(C.ROOT))}
        for k, rx in PATTERNS.items():
            r[k] = len(rx.findall(txt))
        toks = set(re.findall(r"[a-z0-9\-]{5,}", txt.lower()))
        hit = toks & hosts
        r["registry host names"] = len([t for t in hit if t not in generic and not P3.known(t, generic)])
        r["generic words equal to a host name (reviewed, not names)"] = len(hit) - r["registry host names"]
        rows.append(r)
    out = pd.DataFrame(rows)
    out.to_csv(C.OUT / "privacy_scan.csv", index=False)
    bad = out[(out.drop(columns=["file", "generic words equal to a host name (reviewed, not names)"]) > 0).any(axis=1)]
    C.log(f"{len(out)} files scanned; files with a hit: {len(bad)}")
    if len(bad):
        print(bad.to_string())


if __name__ == "__main__":
    main()
