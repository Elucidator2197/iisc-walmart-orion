#!/usr/bin/env python3
"""Prompt D3: add what actually happened to runs/2026-10-24_D3/plan.csv (columns ran, billed_gb, billed_usd, rows_kept, weeks, gz_gb, unique_pcs,
unique_days, status). Reads state_bq_D3.json (done/<query>, jobs/<query>) and verify_queries.csv (after d3_verify.py). Safe to re-run:
the plan columns stay, the result columns are rewritten. The first plan is kept as plan_v1_first_run.csv."""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from d3_specs import SPECS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "runs" / "2026-10-24_D3"
GB = 1e9
RES_COLS = ["ran", "billed_gb", "billed_usd", "rows_kept", "weeks", "gz_gb", "unique_pcs", "unique_days", "result_status"]


def main():
    p = pd.read_csv(RUN / "plan.csv", dtype=str, keep_default_na=False)
    p = p[[c for c in p.columns if c not in RES_COLS]]
    st = json.loads((RUN / "state_bq_D3.json").read_text())
    done, jobs = st.get("done", {}), st.get("jobs", {})
    ap = RUN / "approvals_D3.json"
    approved = set(json.loads(ap.read_text())) if ap.exists() else set()
    vq = RUN / "verify_queries.csv"
    ver = pd.read_csv(vq, dtype=str, keep_default_na=False) if vq.exists() else pd.DataFrame(columns=["pull", "table", "unique_hosts", "unique_days"])
    out = {c: [] for c in RES_COLS}
    for r in p.itertuples():
        d, j, sp = done.get(r.query, {}), jobs.get(r.query, {}), SPECS.get(r.query, {})
        billed = d.get("billed_bytes") or j.get("billed_bytes_recorded") or 0
        if r.kind == "domain":
            ran = (RUN / "domains" / f"{r.query}_raw.json").exists()
            vals = ["yes" if ran else "no", round(float(billed) / GB, 2) if ran else "", round(float(billed) / 1e12 * 6.25, 3) if ran else "", "", "", "", "", "",
                    "done (result in runs/2026-10-24_D3/domains)" if ran else "not run"]
        elif d and d.get("skipped") and not d.get("billed_bytes") and not d.get("weeks"):
            # not started (disk guard or user decision): nothing billed, nothing written
            sk = str(d["skipped"])
            appr = "approved 25 Oct; " if r.query in approved else ""
            stat = sk if sk.startswith(("waiting", "deferred")) else (f"waiting for disk ({appr}guard at {str(d.get('checked', ''))[:16]}: may write {d.get('room_gb', '?')} GB, "
                                                                  f"needs {d.get('needed_gb', '?')} GB)")
            vals = ["no", 0.0, 0.0, "", "", "", "", "", stat]
        elif d:
            v = ver[(ver.pull == sp.get("pull")) & (ver.table == sp.get("table"))]
            stat = "complete" if d.get("complete") else ("PARTIAL: " + str(d.get("stopped") or d.get("skipped") or d.get("failed") or "")[:240])
            vals = ["yes", round(float(d.get("billed_bytes", 0)) / GB, 2), round(float(d.get("billed_bytes", 0)) / 1e12 * 6.25, 3), d.get("rows_kept", ""),
                    len(d.get("weeks", [])), round(float(d.get("gz_bytes", 0)) / GB, 3), v.iloc[0].unique_hosts if len(v) else "", v.iloc[0].unique_days if len(v) else "", stat]
        else:
            vals = ["no", "", "", "", "", "", "", "", "waits for approval (phase B)" if r.phase == "B" else "not run"]
        for c, x in zip(RES_COLS, vals):
            out[c].append(x)
    for c in RES_COLS:
        p[c] = out[c]
    p.to_csv(RUN / "plan.csv", index=False)
    ran = p[p.ran == "yes"]
    print(f"{len(p)} queries, {len(ran)} ran; billed {pd.to_numeric(ran.billed_gb, errors='coerce').sum():,.1f} GB; "
          f"gz written {pd.to_numeric(ran.gz_gb, errors='coerce').sum():.2f} GB")


if __name__ == "__main__":
    main()
