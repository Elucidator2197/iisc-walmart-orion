#!/usr/bin/env python3
"""Final report of the 22 Oct pull: per source and table the days covered, rows, PCs, bytes scanned and cost; what
failed or was dropped; free disk and project size. Reads PULL_MANIFEST.csv, runs/2026-10-22_pull/state.json and
query_log.csv; writes runs/2026-10-22_pull/REPORT.md and report_by_table.csv. Never touches data/.

  python3 scripts/pull/report.py
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as K  # noqa: E402

import pandas as pd  # noqa: E402


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    out += ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(out)


def du_gb(p):
    r = subprocess.run(["du", "-sk", str(p)], capture_output=True, text=True)
    return int(r.stdout.split()[0]) * 1024 / 1e9 if r.returncode == 0 and r.stdout else float("nan")


def main():
    st = K.load_state()
    m = pd.read_csv(K.MANIFEST, dtype={"pcs": "Int64"}) if K.MANIFEST.exists() else pd.DataFrame(columns=K.FIELDS)
    for c in ("rows", "size_bytes", "bytes_scanned", "cost_usd"):
        m[c] = pd.to_numeric(m[c], errors="coerce")
    tables = st.get("tables", {})
    rows = []
    for (src, table, pull), g in m.groupby(["source", "table", "pull"], dropna=False):
        t = tables.get(table, {})
        n_days = t.get("days_by_pull", {}).get(pull)
        pcs = t.get("pcs_by_pull", {}).get(pull)
        first, last = g["first_day"].dropna().astype(str).min(), g["last_day"].dropna().astype(str).max()
        if n_days is None and first and last and src == "snow":
            n_days = (pd.Timestamp(last) - pd.Timestamp(first)).days + 1
        rows.append({"source": src, "table": table, "pull": pull, "first_day": first, "last_day": last,
                     "days_covered": n_days if n_days is not None else "", "rows": int(g["rows"].sum()),
                     "pcs": pcs if pcs is not None else int(g["pcs"].max() or 0), "files": len(g),
                     "gz_mb": round(g["size_bytes"].sum() / 1e6, 1), "bytes_scanned_gb": round(g["bytes_scanned"].sum() / 1e9, 1),
                     "cost_usd": round(g["cost_usd"].sum(), 2)})
    rep = pd.DataFrame(rows).sort_values(["source", "pull", "table"])
    rep.to_csv(K.RUN / "report_by_table.csv", index=False)
    q = pd.read_csv(K.QUERY_LOG) if K.QUERY_LOG.exists() else pd.DataFrame()
    done = q[q["status"] == "done"] if len(q) else q
    billed = float(done["billed_bytes"].sum()) if len(done) else 0.0
    dry_only = q[q["status"] == "dry run"] if len(q) else q
    failed = {**st.get("failed", {}), **{k: v for k, v in st.get("blocked", {}).items()}}
    L = ["# Pull report, 22 Oct 2026 (data/incoming/ only)", "",
         f"Written {K.now()}. Free disk **{K.free_gb():.1f} GB**; project size **{du_gb(K.ROOT):.1f} GB** "
         f"(data/incoming/ {du_gb(K.INCOMING):.2f} GB, runs/2026-10-22_pull/ {du_gb(K.RUN):.2f} GB).", "",
         f"BigQuery billed in this prompt: **{billed / 1e9:,.0f} GB, ${billed / 1e12 * K.USD_PER_TB:.2f}** "
         f"({len(done)} queries; {len(dry_only)} dry runs, free).", "", "## Per source and table", "", md(rep), ""]
    L += ["## Failed, blocked or dropped", ""]
    L += [f"- {k}: {v}" for k, v in failed.items()] or ["- nothing failed"]
    L += [f"- {k}" for k in st.get("dropped", [])]
    (K.RUN / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
