"""Step 0 / F: privacy scan of docs/eda/step0/.

Two checks on every text file in the output folder (md, csv, json, log, txt):
 1. value check: every candidate string (whole table cell, comma/semicolon item, word-like token incl. . _ - @) is hashed with the
    private salt and looked up among the hashed values of every identifier-like column of every source (PC names, serials,
    ticket numbers, user ids, ...). A hit means a real identifier value appears in the output.
 2. pattern check: ticket numbers (INC/CHG/PRB/RITM/... + digits), e-mail addresses, MAC / IPv4 addresses, 32-hex reference ids.
Hits are reported as file:line plus which column family matched; the matched text itself is NEVER written.
Usage: python -I f1_privacy_scan.py   -> writes PRIVACY_SCAN.md and _work/privacy_hits.csv ; exit code 1 if hits remain.
"""
import csv
import glob
import os
import re
import sys

import duckdb

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402

TEXT_EXT = (".md", ".csv", ".json", ".log", ".txt")
PAT = {
    "ticket-number": re.compile(r"\b(INC|CHG|PRB|RITM|REQ|SCTASK|STASK|CTASK|PTASK|TASK|KB|RFC)\d{5,}\b"),
    "email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "ipv4": re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b"),
    "mac": re.compile(r"\b[0-9A-Fa-f]{2}(:[0-9A-Fa-f]{2}){5}\b"),
    "hex32": re.compile(r"\b[0-9a-f]{32}\b"),
}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@\-]{3,}")
SKIP_FILES = ("PRIVACY_SCAN.md", "privacy_hits.csv")


def main():
    files = [p for p in glob.glob(os.path.join(STEP0, "**", "*"), recursive=True)
             if os.path.isfile(p) and p.endswith(TEXT_EXT) and os.path.basename(p) not in SKIP_FILES and "/scripts/" not in p]
    sl = salt()
    db = duckdb.connect(IDS_DB, read_only=True)
    db.execute("SET memory_limit='12GB'")
    # identifier column keys (from IDENTIFIERS.csv) -> only these families count as sensitive
    idkeys = {}
    idp = os.path.join(STEP0, "IDENTIFIERS.csv")
    if os.path.exists(idp):
        for r in csv.DictReader(open(idp)):
            # real identifier families only: PC/device, ticket or person columns with >= 1000 distinct values (yes/no flags,
            # versions and other labels that merely have id-like names or many values are not identifiers)
            role = r["role_guess"].split("?")[0]
            d = int(r["distinct_hashed_exact"] or 0)
            if role in ("pc/device", "ticket", "user/person") and d >= 1000 and not re.search(r"(version|vendor|publisher|title|incident$)", r["column"], re.I):
                idkeys[f"{r['source_id']}::{r['column']}"] = role
    hits = []
    pat_hits = []
    # candidate extraction
    cands = []   # (file_index, lineno, text)
    for fi, p in enumerate(files):
        with open(p, errors="replace") as f:
            for ln, line in enumerate(f, 1):
                if len(line) > 20000:
                    line = line[:20000]
                for kind, rx in PAT.items():
                    if rx.search(line):
                        if kind == "ipv4" and not re.search(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", line):
                            continue
                        pat_hits.append((os.path.relpath(p, STEP0), ln, kind))
                seen = set()
                for tok in TOKEN.findall(line):
                    t = tok.lower().strip("._-")
                    if len(t) >= 4 and not t.isdigit() and t not in seen:
                        seen.add(t)
                        cands.append((fi, ln, t))
                for cell in re.split(r"[|;,]", line):
                    c = cell.strip().strip("`").lower()
                    if 4 <= len(c) <= 80 and c not in seen:
                        seen.add(c)
                        cands.append((fi, ln, c))
    db.execute("CREATE TEMP TABLE cand (fi INTEGER, ln INTEGER, t VARCHAR)")
    import pandas as pd
    df = pd.DataFrame(cands, columns=["fi", "ln", "t"])
    db.register("cdf", df)
    db.execute("INSERT INTO cand SELECT * FROM cdf")
    db.execute(f"CREATE TEMP TABLE ch AS SELECT fi, ln, t, hash({ql(sl)} || t) AS h, hash({ql(sl)} || lower(trim(split_part(t,'.',1)))) AS hn FROM cand")
    db.execute("CREATE TEMP TABLE idk AS SELECT * FROM (VALUES " + ",".join(f"({ql(k)}, {ql(v)})" for k, v in sorted(idkeys.items())) + ") t(colkey, role)")
    rows = []
    for col in ("h", "hn"):
        rows += db.execute(f"""
            SELECT DISTINCT c.fi, c.ln, split_part(v.colkey,'::',1) AS src, split_part(v.colkey,'::',2) AS col, c.t
            FROM (SELECT DISTINCT fi, ln, t, {col} AS k, (regexp_matches({'split_part(t, chr(46), 1)' if col == 'hn' else 't'}, '[0-9]') AND regexp_matches({'split_part(t, chr(46), 1)' if col == 'hn' else 't'}, '[a-z]')) AS hd, contains(t, ' ') AS hs FROM ch) c
            JOIN (SELECT colkey, {col} AS k FROM vals) v ON v.k = c.k
            JOIN idk ON idk.colkey = v.colkey
            WHERE (idk.role IN ('pc/device', 'ticket') AND c.hd) OR (idk.role = 'user/person' AND (c.hd OR c.hs))""").fetchall()
    rows = list(dict.fromkeys(rows))
    # shapes that are file/week/date/version labels of this project, never identifiers: skipped (the text is never stored)
    BENIGN = re.compile(r"^(20\d\d-?w\d{1,2}(-\d)?|w\d{1,2}|d\d+|r\d+|v\d+(\.\d+)*|\d{4}-\d{2}-\d{2}.*|[a-z]+\d{1,2}|.*__.*|.*\.(csv|json|parquet|md|py|gz|jsonl|log|png).*|stat\d.*|c\d+_.*|t\d+_.*|x\d+.*|e\d+)$")
    def shape(t):
        sh = re.sub(r"[a-z]+", "a", re.sub(r"[0-9]+", "9", t.lower()))
        return f"{sh} (len {len(t)})"
    kept, shapes = [], {}
    for fi, ln, src, col, t in rows:
        if BENIGN.match(t):
            continue
        kept.append((fi, ln, src, col))
        shapes[shape(t)] = shapes.get(shape(t), 0) + 1
    rows = kept
    # aggregate: ignore hits where the matched value is a short generic word that equals a column name of the same file? (kept; reviewed by hand)
    out = os.path.join(WORK, "privacy_hits.csv")
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "line", "kind", "matched_family"])
        for fi, ln, src, col in rows:
            w.writerow([os.path.relpath(files[fi], STEP0), ln, "identifier value", f"{src}::{col}"])
        for fl, ln, kind in pat_hits:
            w.writerow([fl, ln, kind, ""])
    m = ["# Privacy scan of docs/eda/step0/", "", f"- files scanned: {len(files)}; candidate strings checked: {len(cands):,}",
         f"- identifier columns whose hashed values were checked (PC/device, ticket, person; >= 1000 distinct values): {len(idkeys):,}",
         f"- identifier-value hits: **{len(rows)}**; pattern hits (ticket number / e-mail / IPv4 / MAC / 32-hex): **{len(pat_hits)}**",
         "- scanned file types: " + ", ".join(TEXT_EXT) + " (the PNG chart contains only source names and week labels)",
         "- the matched text is never written here; see `_work/privacy_hits.csv` for file:line and the matching column family", ""]
    if shapes:
        m.append("## Shapes of remaining identifier-value hits (a = letters, 9 = digits; the text itself is not stored)")
        m.append("")
        for sh, n in sorted(shapes.items(), key=lambda kv: -kv[1])[:15]:
            m.append(f"- `{sh}`: {n}")
        m.append("")
    if rows or pat_hits:
        m.append("## Hits by file")
        m.append("")
        from collections import Counter
        c = Counter([os.path.relpath(files[fi], STEP0) for fi, _, _, _ in rows] + [x[0] for x in pat_hits])
        for fl, n in c.most_common(60):
            m.append(f"- `{fl}`: {n}")
    else:
        m.append("No hits.")
    open(os.path.join(STEP0, "PRIVACY_SCAN.md"), "w").write("\n".join(m) + "\n")
    print("identifier hits", len(rows), "pattern hits", len(pat_hits))
    sys.exit(1 if (rows or pat_hits) else 0)


if __name__ == "__main__":
    main()
