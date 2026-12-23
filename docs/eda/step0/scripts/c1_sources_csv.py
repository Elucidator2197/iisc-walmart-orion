"""Step 0 / A: write SOURCES.csv (one row per source), FILES.csv (one row per file) and dict/INDEX.md.

Everything is taken from the file walk (a1), the registry (a2) and the per-source stats written by b1/b2.
"""
import csv
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *  # noqa: F401,F403,E402


def main():
    reg = load_registry()
    walk = {r["path"]: r for r in csv.DictReader(open(os.path.join(WORK, "files_walk.csv")))}
    sid_of = {}
    for r in reg:
        for f in r["files"]:
            sid_of[f] = r["id"]
    with open(os.path.join(STEP0, "FILES.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["path", "source_id", "ext", "size_bytes", "modified_date"])
        for p, r in sorted(walk.items()):
            w.writerow([p, sid_of.get(p, "(not a data file)"), r["ext"], r["size_bytes"],
                        dt.datetime.fromtimestamp(int(r["mtime_epoch"])).strftime("%Y-%m-%d")])
    rows = []
    for r in reg:
        sp = os.path.join(WORK, "stats", f"{r['id']}.json")
        st = json.load(open(sp)) if os.path.exists(sp) else {}
        ds = st.get("date_summary") or {}
        pd_col = st.get("primary_date")
        s = ds.get(pd_col, {}) if pd_col else {}
        rows.append({
            "source_id": r["id"], "zone": r["zone"], "role": r["role"], "is_archive_or_old": r["archive"], "location": r["group_dir"],
            "format": r["ext"], "n_files": r["n_files"], "size_bytes": r["bytes"],
            "rows": st.get("rows", ""), "columns": st.get("ncols", ""),
            "modified_first": dt.datetime.fromtimestamp(r["mtime_min"]).strftime("%Y-%m-%d"),
            "modified_last": dt.datetime.fromtimestamp(r["mtime_max"]).strftime("%Y-%m-%d"),
            "one_row_is": (st.get("one_row") or "")[:300],
            "primary_date_col": pd_col or "", "first_date": s.get("first", ""), "last_date": s.get("last", ""),
            "weeks_without_rows": len(s.get("missing_weeks", [])) if s else "",
            "profile_status": ("error: " + st["error"][:150]) if st.get("error") else ("ok" if st else ("derived output, not profiled" if r["role"] == "derived" else "not run")),
            "dict_file": f"dict/{r['id']}.md" if r["role"] == "data" else "",
            "script": "scripts/b2_profile_other.py" if r["fmt"] in ("json", "npy", "xlsx", "sqlite", "model") else "scripts/b1_profile.py",
        })
    with open(os.path.join(STEP0, "SOURCES.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    # index
    zones = {}
    for r in rows:
        zones.setdefault(r["zone"], []).append(r)
    m = ["# Dictionary index", "", f"{len(rows)} sources. One md + columns.csv (+ weeks.csv for tables) per source.", ""]
    for z, rs in sorted(zones.items()):
        m.append(f"## {z} ({len(rs)})")
        m.append("")
        m.append("| source | format | files | rows | one row is | first .. last |")
        m.append("|---|---|---:|---:|---|---|")
        for r in sorted(rs, key=lambda x: x["source_id"])[:400]:
            m.append(f"| [{r['source_id']}]({r['source_id']}.md) | {r['format']} | {r['n_files']} | {fmt_int(r['rows']) if r['rows'] != '' else ''} | {md_escape(r['one_row_is'][:90])} | {r['first_date'][:10]} .. {r['last_date'][:10]} |")
        if len(rs) > 400:
            m.append(f"| ... {len(rs) - 400} more in SOURCES.csv | | | | | |")
        m.append("")
    open(os.path.join(DICT, "INDEX.md"), "w").write("\n".join(m))
    print("sources", len(rows), "ok", sum(1 for r in rows if r["profile_status"] == "ok"),
          "errors", sum(1 for r in rows if r["profile_status"].startswith("error")),
          "not run", sum(1 for r in rows if r["profile_status"] == "not run"))


if __name__ == "__main__":
    main()
