#!/usr/bin/env python3
"""F2 - Final freeze: rerun every thesis report in dependency order and snapshot them to outputs/thesis/results_final/.

Steps (each a subprocess, logged to results_final/logs/<step>.log; the run stops at the first failure):
  1  regenerate     scripts/regenerate_results.py (15 reports: rq1_core ... model_card)
  2  s1_logs        orion_ew.logs                      only if the raw log files changed since S1 last ran
  3  s2_anomaly     orion_ew.log_anomaly               (S2 + F4 sections; keeps the B3 sections)
  4  b3_lstm        orion_ew.log_lstm_grid --report-only (B3 sections from the saved grid; no refit)
  4  s3_fusion      orion_ew.log_fusion                (S3)
  5  s3_prosp       orion_ew.log_fusion --prospective  (F5)
  6  s4_kg          orion_ew.kg_impact                 (S4)
  7  s4_examples    orion_ew.kg_examples               (F7)
  8  s5_vectordb    orion_ew.vectordb                  (S5)
  9  s5_threshold   orion_ew.vectordb --threshold-curve (F8)
  10 retrieval      orion_ew.retrieval_eval            (T34)
  11 m1             orion_ew.beyond_type
  12 m3             orion_ew.linkability
  13 m5             orion_ew.frozen_eval               (M5 + F3 wording)
  14 f6_fleet       orion_ew.fleet_new_weeks           (needs M5 predictions)
  15 m8             orion_ew.error_analysis
  16 d10_d11        scripts/d10_d11_study.py
  17 b6_text        orion_ew.evaluation.text_eval      (B6; run by hand before the October 2026 restructure)
  18 b1_anomaly     research.rq2_fusion.metric_anomaly (B1; needs the M5 predictions and S2 scores)
  19 b8_outcomes    orion_ew.evaluation.outcomes       (B8; needs the B1 device-days)
  20 b7_api         orion_ew.serving.api --check       (B7 API smoke test; every endpoint once)
Then results/ (+ model_card.md, FROZEN_MODEL.md, RESULTS_CHANGELOG.md, monitoring report) is copied to
results_final/ with MANIFEST.md: model and tuned-params hashes, data cut-offs, and the run date of every report.
Nothing here retunes or changes a model setting.

Usage:
  python3 scripts/freeze_results.py --dry-run     # print the plan only
  python3 scripts/freeze_results.py               # run (after the gold labels are done)
  python3 scripts/freeze_results.py --force       # replace an existing results_final/
"""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from orion_ew.common import config as C  # noqa: E402
from orion_ew.common.config import module_paths as _paths, module_settings as _cfg  # noqa: E402

RESULTS = _paths("scripts.freeze_results")["RESULTS"]
FINAL = _paths("scripts.freeze_results")["FINAL"]
PRE = _paths("scripts.freeze_results")["PRE"]   # snapshot before the freeze; the changelog compares against it
S1_STAMP = _paths("scripts.freeze_results")["S1_STAMP"]
MIN_FREE_GB = _cfg("scripts", "freeze_results")["MIN_FREE_GB"]
PY = sys.executable

STEPS = [
    ("regenerate", [PY, "scripts/regenerate_results.py", "--changelog", "--baseline", PRE.name, "--title",
                    "Final freeze", "--reason", "Final freeze run (scripts/freeze_results.py); no setting changed."],
     "15 thesis reports (rq1_core ... model_card); headline changes -> RESULTS_CHANGELOG.md"),
    ("s1_logs", [PY, "-m", "orion_ew.features.logs"], "S1 log templates (only if raw logs changed)"),
    ("s2_anomaly", [PY, "-m", "research.rq1_log_anomaly.log_anomaly"], "S2 RQ1 + F4"),
    ("b3_lstm", [PY, "-m", "research.rq1_log_anomaly.log_lstm_grid", "--report-only"], "B3 LSTM grid sections (from the saved grid)"),
    ("s3_fusion", [PY, "-m", "research.rq2_fusion.log_fusion"], "S3 RQ2"),
    ("s3_prosp", [PY, "-m", "research.rq2_fusion.log_fusion", "--prospective"], "F5 RQ2 on W38-W41"),
    ("s4_kg", [PY, "-m", "research.rq3_knowledge_graph.kg_impact"], "S4 RQ3"),
    ("s4_examples", [PY, "-m", "research.rq3_knowledge_graph.kg_examples"], "F7 KG factors + why-chains"),
    ("s5_vectordb", [PY, "-m", "orion_ew.ticketside.vectordb"], "S5 vector DB + grouping"),
    ("s5_threshold", [PY, "-m", "orion_ew.ticketside.vectordb", "--threshold-curve"], "F8 grouping threshold curve"),
    ("retrieval", [PY, "-m", "orion_ew.evaluation.retrieval_eval"], "T34 retrieval"),
    ("m1", [PY, "-m", "orion_ew.evaluation.beyond_type"], "M1 beyond device type"),
    ("m3", [PY, "-m", "orion_ew.evaluation.linkability"], "M3 linkability"),
    ("m5", [PY, "-m", "orion_ew.evaluation.frozen_eval"], "M5 frozen model on W38-W41 (+ F3)"),
    ("f6_fleet", [PY, "-m", "orion_ew.evaluation.fleet_new_weeks"], "F6 fleet numbers on W38-W41"),
    ("m8", [PY, "-m", "orion_ew.evaluation.error_analysis"], "M8 error analysis"),
    ("d10_d11", [PY, "scripts/d10_d11_study.py"], "D10 / D11 before-after"),
    ("b6_text", [PY, "-m", "orion_ew.evaluation.text_eval"], "B6 text classification evaluation"),
    ("b1_anomaly", [PY, "-m", "research.rq2_fusion.metric_anomaly"], "B1 unsupervised metric anomaly baselines"),
    ("b8_outcomes", [PY, "-m", "orion_ew.evaluation.outcomes"], "B8 operational outcomes"),
    ("b7_api", [PY, "-m", "orion_ew.serving.api", "--check"], "B7 API check (every endpoint once)"),
]
EXTRA_FILES = [C.THESIS_OUT / "model_card.md", C.THESIS_OUT / "FROZEN_MODEL.md",
               C.ROOT / "outputs" / "RESULTS_CHANGELOG.md", C.ROOT / "outputs" / "monitoring" / "report.md"]


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def log_inputs():
    """Fingerprint of the raw log files S1 reads (path, size, mtime)."""
    from orion_ew.features import logs
    files = []
    for kind in (logs.SYS, logs.DET):
        files += logs.sources(kind)
    return {p: [os.path.getsize(p), int(os.path.getmtime(p))] for p in sorted(files)}


def s1_needed():
    events = C.ARTIFACTS / "log_events.parquet"
    if not events.exists():
        return True, "log_events.parquet missing"
    now = log_inputs()
    if S1_STAMP.exists():
        old = json.loads(S1_STAMP.read_text())
        return (now != old, "raw log files changed since the last S1 run" if now != old else
                "raw log files unchanged (fingerprint match)")
    newest = max((m for _, m in now.values()), default=0)
    changed = newest > os.path.getmtime(events)
    return changed, ("a raw log file is newer than log_events.parquet" if changed else
                     "no raw log file is newer than log_events.parquet")


def cutoffs():
    import pyarrow.parquet as pq
    import pandas as pd
    tel = pd.read_parquet(C.TELEMETRY, columns=["date"])["date"]
    inc = pd.read_parquet(C.INCIDENTS, columns=["opened_at"])["opened_at"]
    tr = pd.read_parquet(C.TRAINING_SET, columns=["week", "label_hw"])
    return {"telemetry": f"{tel.min():%Y-%m-%d} .. {tel.max():%Y-%m-%d}",
            "tickets_opened": f"{inc.min():%Y-%m-%d} .. {inc.max():%Y-%m-%d}",
            "label_end": C.LABEL_END, "label_weeks": ", ".join(sorted(tr["week"].unique())),
            "selection_weeks": "2026-W35, 2026-W36", "locked_week": "2026-W37",
            "prospective_weeks": "2026-W38 .. 2026-W41 (W41 partial)",
            "devices_with_telemetry": pq.ParquetFile(C.DEVICES).metadata.num_rows,
            "training_rows": len(tr), "device_health_positives": int(tr["label_hw"].sum())}


def plan():
    need, why = s1_needed()
    free = shutil.disk_usage(ROOT).free / 1e9
    print(f"Final freeze plan ({datetime.now():%Y-%m-%d %H:%M})")
    print(f"  output folder : {FINAL.relative_to(ROOT)}" + ("  (EXISTS - needs --force)" if FINAL.exists() else ""))
    print(f"  disk free     : {free:.1f} GB (stop below {MIN_FREE_GB} GB)")
    print(f"  model         : {C.MODEL.name} sha256 {sha256(C.MODEL)[:16]}...")
    print(f"  tuned params  : {C.TUNED.name} sha256 {sha256(C.TUNED)[:16]}...")
    print(f"  cut-offs      : {json.dumps(cutoffs())}")
    print("  steps:")
    for i, (name, cmd, what) in enumerate(STEPS, 1):
        skip = name == "s1_logs" and not need
        rel = " ".join(c if c != PY else "python3" for c in cmd)
        print(f"    {i:>2}. {name:<13} {'SKIP' if skip else 'RUN '}  {rel:<52} {what}"
              + (f"  [{why}]" if name == "s1_logs" else ""))
    print(f"  then copy {RESULTS.relative_to(ROOT)}/ + {len(EXTRA_FILES)} extra files -> "
          f"{FINAL.relative_to(ROOT)}/ and write MANIFEST.md")
    print(f"  before step 1: snapshot {RESULTS.relative_to(ROOT)}/ -> {PRE.relative_to(ROOT)}/ (changelog baseline)")
    print("  not included yet: T30 / T31 (gold-label reports; they need the labelled CSVs first)")
    return need


def run(force):
    if FINAL.exists() and not force:
        sys.exit(f"{FINAL} exists; use --force to replace it")
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < MIN_FREE_GB:
        sys.exit(f"only {free:.1f} GB free; need {MIN_FREE_GB} GB")
    need_s1 = plan()
    if PRE.exists():
        shutil.rmtree(PRE)
    shutil.copytree(RESULTS, PRE)
    print(f"  snapshot {RESULTS.relative_to(ROOT)}/ -> {PRE.relative_to(ROOT)}/ (changelog baseline)")
    logs_dir = C.THESIS_OUT / "freeze_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "HF_HUB_OFFLINE": "1",
           # src/ holds the package, the project root holds research/ (python -m needs both on the path)
           "PYTHONPATH": os.pathsep.join([str(ROOT / "src"), str(ROOT)] + ([os.environ["PYTHONPATH"]]
                                                                             if os.environ.get("PYTHONPATH") else []))}
    env.pop("ORION_IGNORE_TUNED", None)
    status = {}
    for name, cmd, _ in STEPS:
        if name == "s1_logs" and not need_s1:
            status[name] = {"status": "skipped (inputs unchanged)"}
            continue
        t0 = time.time()
        print(f"[{datetime.now():%H:%M:%S}] {name} ...", flush=True)
        with open(logs_dir / f"{name}.log", "w") as out:
            rc = subprocess.run(cmd, cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT).returncode
        status[name] = {"status": "ok" if rc == 0 else f"FAILED (exit {rc})", "seconds": round(time.time() - t0),
                        "finished": f"{datetime.now():%Y-%m-%d %H:%M:%S}"}
        print(f"    {status[name]['status']} in {status[name]['seconds']}s", flush=True)
        if name == "s1_logs" and rc == 0:
            S1_STAMP.write_text(json.dumps(log_inputs()))
        if rc != 0:
            sys.exit(f"stopped: {name} failed, see {logs_dir / (name + '.log')}")
    snapshot(status, logs_dir)


def snapshot(status, logs_dir):
    if FINAL.exists():
        shutil.rmtree(FINAL)
    shutil.copytree(RESULTS, FINAL)
    for f in EXTRA_FILES:
        if f.exists():
            shutil.copy2(f, FINAL / f.name)
    shutil.copytree(logs_dir, FINAL / "logs")
    files = sorted(p for p in FINAL.rglob("*") if p.is_file() and p.parent == FINAL)
    lines = ["# Final results manifest", "",
             f"Frozen {datetime.now():%Y-%m-%d %H:%M:%S} by `scripts/freeze_results.py`.", "",
             "## Model and settings", "",
             f"- `artifacts/{C.MODEL.name}` sha256 `{sha256(C.MODEL)}`",
             f"- `artifacts/{C.TUNED.name}` sha256 `{sha256(C.TUNED)}`",
             f"- frozen 13 Sep model `artifacts/frozen/2026-09-13/model.joblib` sha256 "
             f"`{sha256(C.ARTIFACTS / 'frozen' / '2026-09-13' / 'model.joblib')}`", "",
             "## Data cut-offs", "", *[f"- {k}: {v}" for k, v in cutoffs().items()], "",
             "## Steps", "", "| step | status | seconds | finished |", "|---|---|---:|---|",
             *[f"| {k} | {v['status']} | {v.get('seconds', '')} | {v.get('finished', '')} |" for k, v in status.items()],
             "", "## Reports (run date = file modification time)", "", "| file | run date | bytes |", "|---|---|---:|",
             *[f"| {p.name} | {datetime.fromtimestamp(p.stat().st_mtime):%Y-%m-%d %H:%M} | {p.stat().st_size:,} |"
               for p in files], ""]
    (FINAL / "MANIFEST.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"Done: {FINAL.relative_to(ROOT)}/ ({len(files)} files) + MANIFEST.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print the plan only")
    ap.add_argument("--force", action="store_true", help="replace an existing results_final/")
    a = ap.parse_args()
    if a.dry_run:
        plan()
        print("Dry run only: nothing was run or written.")
        return
    run(a.force)


if __name__ == "__main__":
    main()
