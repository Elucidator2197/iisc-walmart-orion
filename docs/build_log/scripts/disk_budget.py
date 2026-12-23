"""STEP 3C check 11: disk per job by contest and scale (measured from stored rows and prediction files, estimated where no row of that scale exists), the disk each round needs
(jobs of docs/build_log/ROUNDS_BUDGET.csv, K = 8, high estimate) and the total against the free space above the disk floor. Writes docs/build_log/READINESS_disk.csv and
READINESS_disk_folders.csv and prints the summary. Run: PYTHONPATH=src .venv/bin/python docs/build_log/scripts/disk_budget.py [--results DIR]"""

from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from ew.core import config  # noqa: E402

GB = 1e9
TICKET = {"label_classifier", "fix_classifier", "issue_type", "vectordb", "retrieval", "duplicates", "kg", "ticket_triage"}
DIRS = [ROOT / "results"] + ([Path(sys.argv[sys.argv.index("--results") + 1])] if "--results" in sys.argv else [])


def measured() -> pd.DataFrame:
    rows = []
    for base in DIRS:
        for c in sorted(os.listdir(base)):
            d = base / c
            if not d.is_dir() or c.startswith("_"):
                continue
            logs = sum(os.path.getsize(f) for f in glob.glob(str(base / "_runs" / f"{c}_*.json")))
            n_all = max(1, len(glob.glob(str(d / "_rows" / "*.json"))))
            for f in glob.glob(str(d / "_rows" / "*.json")):
                r = json.load(open(f))
                if r.get("status") != "ok":
                    continue
                pf = d / "predictions" / f"{r['key']}.parquet"
                rows.append(dict(contest=c, scale=r["scale"], row_b=os.path.getsize(f), pred_b=pf.stat().st_size if pf.exists() else 0, log_b=logs / n_all, n_valid=r.get("n_valid") or 0))
    return pd.DataFrame(rows)


def valid_rows_per_fold() -> float:
    f = pd.read_parquet(ROOT / "data" / "cases" / "frame_R1.parquet", columns=["week"])
    folds = config.load_project_config()["weeks"]["forward_folds"]
    return float(f[f["week"].isin(folds)].groupby("week").size().mean())


def table(m: pd.DataFrame) -> pd.DataFrame:
    vr = valid_rows_per_fold()
    g = m.groupby(["contest", "scale"]).agg(jobs_measured=("row_b", "size"), row_b=("row_b", "mean"), pred_b=("pred_b", "mean"), log_b=("log_b", "mean"), n_valid=("n_valid", "mean")).reset_index()
    big = g[(g.scale != "smoke") & (g.contest.isin(set(g[g.scale != "smoke"].contest) - TICKET))]
    per_row_big = float((big.pred_b / big.n_valid.clip(lower=1)).median()) if len(big) else 16.0         # predictions bytes per validation row, from the jobs measured at dev and full
    log_med = float(g.log_b.median())
    out = []
    for c in sorted(set(m["contest"]) | set(config.load_project_config()["run_order"] and [e["contest"] for e in config.load_project_config()["run_order"]])):
        for sc in ("smoke", "dev", "full"):
            r = g[(g.contest == c) & (g.scale == sc)]
            if len(r):
                r = r.iloc[0]
                out.append(dict(contest=c, scale=sc, basis="measured", jobs_measured=int(r.jobs_measured), kb_per_job=(r.row_b + r.pred_b + r.log_b) / 1024, valid_rows=r.n_valid))
                continue
            s = g[(g.contest == c) & (g.scale == "smoke")]
            if len(s) and c not in TICKET and sc != "smoke":
                s = s.iloc[0]
                out.append(dict(contest=c, scale=sc, basis=f"estimated: the row of the smoke job + {per_row_big:.1f} bytes per validation row (median of the jobs measured at dev and full) x {vr:,.0f} rows of a fold + the median run log",
                                jobs_measured=0, kb_per_job=(s.row_b + per_row_big * vr + log_med) / 1024, valid_rows=vr))
            elif len(s) and sc != "smoke":
                s = s.iloc[0]
                out.append(dict(contest=c, scale=sc, basis="estimated: the smoke job (ticket contests score tens of tickets a fold at every scale)", jobs_measured=0,
                                kb_per_job=(s.row_b + s.pred_b + s.log_b) / 1024, valid_rows=s.n_valid))
    return pd.DataFrame(out)


def folders() -> pd.DataFrame:
    out = subprocess.run(["du", "-k", "-d", "3", "."], cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    rows = [(int(a) * 1024, b) for a, b in (l.split("\t", 1) for l in out if "\t" in l) if b != "."]
    df = pd.DataFrame(rows, columns=["bytes", "folder"]).sort_values("bytes", ascending=False)
    # keep the 15 largest folders that are not just the parent of a larger listed one
    keep, seen = [], []
    for r in df.itertuples():
        if any(s.startswith(r.folder + "/") and b > 0.9 * r.bytes for s, b in zip(df.folder, df.bytes)) and r.folder.count("/") < 3:
            pass
        keep.append(r)
    df = pd.DataFrame(keep).head(15)
    df["gb"] = (df["bytes"] / GB).round(2)
    return df


def main() -> int:
    kb = table(measured())
    kb.to_csv(ROOT / "docs" / "build_log" / "READINESS_disk_per_job.csv", index=False)
    b = pd.read_csv(ROOT / "docs" / "build_log" / "ROUNDS_BUDGET.csv")
    t = b[(~b.contest.str.contains("TOTAL")) & (b.scenario == "K=8") & (b["round"].isin(["R0", "R1", "R2", "R3", "R4"]))].copy()
    scale_of = {"R0": "dev", "R1": "dev", "R2": "dev", "R3": "dev", "R4": "full"}
    nodev = {e["contest"] for e in config.load_project_config()["run_order"] if not e.get("dev")}

    def per_job(r):
        sc = "full" if (r["round"] == "R4" or r.contest in nodev) else "dev"
        k = kb[(kb.contest == r.contest) & (kb.scale == sc)]
        if not len(k):
            k = kb[(kb.contest == r.contest)]
        return float(k.kb_per_job.iloc[0]) if len(k) else 150.0
    t["kb_per_job"] = t.apply(per_job, axis=1)
    t["gb_high"] = t.jobs_high * t.kb_per_job * 1024 / GB
    t["gb_low"] = t.jobs_low * t.kb_per_job * 1024 / GB
    rounds = t.groupby("round")[["jobs_low", "jobs_high", "gb_low", "gb_high"]].sum()
    jobs_gb = float(rounds.gb_high.sum())
    extras = {  # estimates of what a round writes besides rows and predictions (basis in READINESS.md)
        "frame variants of gap and window (dev 33 MB + full 70 MB per variant, 51 variants)": 51 * 0.103 * 0.6,
        "detector score files for fusion (3 contests x 5 settings x 11 folds x 3 MB)": 3 * 5 * 11 * 3 / 1024,
        "Drain template events, full tag (20 pairs x about 0.3 GB)": 20 * 0.3,
        "ticket embeddings (210,000 tickets x 384 x 4 bytes)": 0.32,
        "fix_classifier extra-metric daily tables and add-on tables": 0.5,
    }
    need = jobs_gb + sum(extras.values())
    du = shutil.disk_usage(ROOT)
    free_gb, floor = du.free / GB, 15.5
    avail = free_gb - floor
    print(rounds.round(2).to_string())
    print(f"rows + predictions + run logs: {jobs_gb:.2f} GB; other: " + "; ".join(f"{k} {v:.2f}" for k, v in extras.items()))
    print(f"total need {need:.2f} GB; +20% = {need * 1.2:.2f} GB; free {free_gb:.2f} GB; floor {floor} GB; free above floor {avail:.2f} GB; PASS={avail >= need * 1.2}")
    no_seq = need - float(t[t.contest == "seq_detectors"].gb_high.sum()) - 20 * 0.3
    print(f"without seq_detectors (jobs and its Drain events): {no_seq:.2f} GB; +20% = {no_seq * 1.2:.2f} GB; PASS={avail >= no_seq * 1.2}")
    rounds.assign(**{"gb_extra_total": need - jobs_gb}).to_csv(ROOT / "docs" / "build_log" / "READINESS_disk.csv")
    f = folders()
    f.to_csv(ROOT / "docs" / "build_log" / "READINESS_disk_folders.csv", index=False)
    print(f[["gb", "folder"]].to_string(index=False))
    return 0 if avail >= need * 1.2 else 1


if __name__ == "__main__":
    sys.exit(main())
