#!/usr/bin/env python3
"""Orion Early Warning - the whole project in one fixed order (docs/RUNBOOK.md).

  python run_all.py --dry-run                       # print the plan (stages, commands, inputs, outputs, checks)
  python run_all.py                                 # run every stage not finished yet (resumes after a crash)
  python run_all.py --from examples --to train_freeze
  python run_all.py --only input_groups
  python run_all.py --redo label                    # run a finished stage again
  python run_all.py --fresh                         # forget finished stages and start over
  python run_all.py --pull [--pull-approved]        # include the BigQuery / ServiceNow pull (dry run unless approved)

Every stage runs its commands in order, writes its log and status to a new dated folder runs/<date>_<stage>/, records
the data/ files it wrote in data/MANIFEST.csv, then runs its check; a failed command or check stops the run. Finished
stages are kept in runs/run_all/state.json, so a re-run continues with the first stage not finished. The pull stage is
skipped unless --pull is given, and without --pull-approved it only dry-runs the queries (prints bytes and cost).
Stages marked PLANNED have no implementation yet; the run stops there with a clear message.
Only the pull stage (writes new pulls) and the incoming stage (files them into data/raw/) touch data/incoming/.
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = sys.executable
STATE = ROOT / "runs" / "run_all" / "state.json"
MANIFEST = ROOT / "data" / "MANIFEST.csv"
MIN_FREE_GB = 15


def py(*args):
    return [PY, *args]


# ----------------------------------------------------------------------------------------------------- checks
def _json(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else None


def check_setup(run):
    s = _json(run / "setup.json")
    return bool(s) and s["ok"], "imports, configs, salt file and free disk" + ("" if s and s["ok"] else f": {s}")


def check_store(run):
    r = subprocess.run(py("scripts/check_data_store.py"), cwd=ROOT, capture_output=True, text=True)
    (run / "check_data_store.log").write_text(r.stdout + r.stderr)
    return r.returncode == 0, "scripts/check_data_store.py exit code 0"


def check_link(run):
    import pyarrow.parquet as pq
    files = sorted((ROOT / "data" / "tickets").glob("*.parquet"))
    ok = bool(files) and all("pc_key_v5" in pq.read_schema(f).names for f in files) and \
        (ROOT / "data" / "_build" / "pc_keys.json").exists()
    return ok, "every data/tickets file has pc_key_v5 and data/_build/pc_keys.json exists"


def check_label(run):
    t = sorted(p.name for p in (ROOT / "data" / "tickets").glob("*.parquet"))
    lab = sorted(p.name for p in (ROOT / "data" / "tickets" / "labels").glob("*.parquet"))
    return t == lab and (run / "counts.json").exists(), "one labels file per ticket week, both versions; counts.json"


def check_splits(run):
    c = _json(run / "counts.json") or {}
    ok = all(v == "passed" for v in c.get("leak_check", {}).values()) and c.get("leak_check") and \
        all(v.startswith("stopped") for v in c.get("leak_check_self_test", {}).values())
    return bool(ok), "leak check passed on training and tuning frames; its self-test stopped both injected leaks"


def check_examples(run):
    s = _json(run / "examples.json") or {}
    weeks = {r["week"] for r in s.get("per_week_role", [])}
    need = {f"2026-W{w}" for w in range(35, 42)}
    return need <= weeks, "examples written for W35-W41 (training rows leak-checked by the script)"


def check_groups(run):
    reps = [p for p in run.glob("*.json") if "group" in (_json(p) or {})]
    feat = ROOT / "data" / "features"
    ok = len(reps) >= 15 and all(len(list((feat / _json(p)["group"]).glob("*.parquet"))) >= 7 for p in reps)
    return ok, "15 groups, each with a file per example week and a report"


def check_tuning(run):
    p = ROOT / "artifacts" / "v5" / "tuned_params.json"
    return p.exists() and p.stat().st_mtime >= run.stat().st_mtime - 5, "artifacts/v5/tuned_params.json written by this run"


def check_train(run):
    m = ROOT / "artifacts" / "model.joblib"
    return m.exists() and m.stat().st_mtime >= run.stat().st_mtime - 5 and any((ROOT / "artifacts" / "frozen").iterdir()), \
        "artifacts/model.joblib written by this run and a freeze in artifacts/frozen/"


def check_files(*paths):
    def f(run):
        missing = [p for p in paths if not (ROOT / p).exists()]
        return not missing, "outputs exist" + (f" (missing: {missing})" if missing else "")
    return f


def check_rc(run):
    return True, "every command exited with code 0"


# ----------------------------------------------------------------------------------------------------- stages
# cmd entries: (argv, skip_if_exists) - {run} is replaced by the stage's run folder
STAGES = [
    {"name": "setup", "title": "Setup", "cmds": [("internal:setup", None)],
     "inputs": ["requirements.txt", "configs/*.yaml", ".secrets/anon_salt (existence only)"],
     "outputs": ["runs/<date>_setup/setup.json"], "check": check_setup, "time": "< 1 min"},
    {"name": "pull", "title": "Pull (BigQuery / ServiceNow)", "optional": True,
     "cmds": [(py("scripts/pull/snow_pull.py", "--plan"), None), (py("scripts/pull/orion_pull.py", "plan"), None)],
     "cmds_approved": [(py("scripts/pull/snow_pull.py"), None), (py("scripts/pull/orion_pull.py", "run"), None)],
     "inputs": ["configs/bigquery.yaml, configs/servicenow.yaml, .secrets/"],
     "outputs": ["data/incoming/ (new pulls)", "runs/<date>_pull/"], "check": check_rc,
     "time": "dry run < 5 min; real pull hours (needs a dry run, a cost estimate and approval first)"},
    {"name": "incoming", "title": "File incoming data", "cmds": [(py("scripts/move_raw_to_store.py", "--incoming"), None)],
     "inputs": ["data/incoming/ (finished pulls)"], "outputs": ["data/raw/<source>/<table>/<week>/", "data/raw/_move_log.csv"],
     "manifest": ["data/raw"], "check": check_store, "time": "~5 min (renames, sha256 before and after)"},
    {"name": "store", "title": "Weekly store",
     "cmds": [(py("scripts/build_data_store.py", "--only", "telemetry,extra,tickets"), None)],
     "inputs": ["data/raw/"], "outputs": ["data/daily/telemetry/", "data/daily/extra/<table>/", "data/tickets/<week>.parquet",
                                          "data/_build/*.json"],
     "manifest": ["data/daily", "data/tickets", "data/_build"], "check": check_store, "time": "~30-60 min"},
    {"name": "link", "title": "Link (PC keys, ticket -> PC)", "cmds": [(py("scripts/build_data_store.py", "--only", "pc_keys"), None)],
     "inputs": ["data/daily/", "data/tickets/"], "outputs": ["data/daily/pcs.parquet", "pc_key columns", "data/_build/pc_keys.json"],
     "manifest": ["data/daily/pcs.parquet", "data/tickets", "data/_build/pc_keys.json"], "check": check_link, "time": "~5-10 min"},
    {"name": "label", "title": "Label (v4 and v5 per ticket)", "cmds": [(py("scripts/build_labels_v5.py", "--out", "{run}"), None)],
     "inputs": ["data/tickets/", "configs/labels.yaml"], "outputs": ["data/tickets/labels/<week>.parquet", "docs/LABELS.md",
                                                                      "{run}/counts.json"],
     "manifest": ["data/tickets/labels"], "check": check_label, "time": "~3 min"},
    {"name": "splits", "title": "Roles and splits", "cmds": [(py("scripts/build_splits.py", "--dry-run", "--out", "{run}"), None)],
     "inputs": ["configs/splits.yaml", "data/"], "outputs": ["{run}/counts.json (counts, folds, leak check)"],
     "check": check_splits, "time": "~2 min"},
    {"name": "examples", "title": "Examples", "cmds": [(py("scripts/build_examples.py", "--out", "{run}"), None)],
     "inputs": ["data/", "configs/splits.yaml"], "outputs": ["data/examples/<week>.parquet", "{run}/examples.json"],
     "manifest": ["data/examples"], "check": check_examples, "time": "~2 min"},
    {"name": "input_groups", "title": "Input groups",
     "cmds": [(py("-m", "orion_ew.features.logs"), "artifacts/log_templates.parquet"),
              (py("scripts/build_features.py", "--run", "{run}"), None),
              (py("scripts/estimate_text_links.py", "--out", "{run}/text_links.json"), None),
              (py("scripts/write_features_doc.py", "--run", "{run}"), None)],
     "inputs": ["data/daily/extra/", "data/tickets/", "artifacts/log_events.parquet (S1 templates; built if missing)"],
     "outputs": ["data/features/<group>/<week>.parquet", "docs/FEATURES.md", "{run}/<group>.json"],
     "manifest": ["data/features"], "check": check_groups, "time": "~5 min (+ ~30 min if the S1 templates are rebuilt)"},
    {"name": "choose_settings", "title": "Choose settings (tuning on the v5 forward folds, then add-on contests)",
     "cmds": [(["run_tuning.py", "--no-apply"], None), (py("scripts/v5_addon_contests.py", "--run", "{run}"), None)],
     "inputs": ["data/ (v5 readers, cut at 27 Sep)", "configs/splits.yaml", "data/features/"],
     "outputs": ["outputs/tuning_v5/", "artifacts/v5/tuned_params.json", "artifacts/v5/addons.json"],
     "check": check_tuning, "time": "~1-2 h (smoke run first: ORION_SMOKE=1 run_tuning.py)"},
    {"name": "train_freeze", "title": "Train and freeze (v5)",
     "cmds": [(py("scripts/v5_production.py", "train_freeze", "--run", "{run}"), None)],
     "inputs": ["artifacts/v5/tuned_params.json", "artifacts/v5/addons.json", "training examples W35-W39"],
     "outputs": ["models/v5/<date>/ (model, settings, card, MANIFEST.md with sha256)", "models/v5/CURRENT.json"],
     "check": check_files("models/v5/CURRENT.json"), "time": "~10-20 min"},
    {"name": "locked_test", "title": "Locked test and live check (scored once)",
     "cmds": [(py("scripts/v5_production.py", "locked_test", "--run", "{run}"), None)],
     "inputs": ["frozen v5 model", "examples W40-W41 (locked) and W42-W43 (live)", "models/v4/ (reference)"],
     "outputs": ["reports/v5/locked_test/<date>/ (results.json, predictions.parquet)", "reports/v5/locked_test/SCORED.json"],
     "check": check_files("reports/v5/locked_test/SCORED.json"), "time": "~10-20 min"},
    {"name": "ticket_side", "title": "Ticket side (text model, likely fix, similar tickets, duplicate groups) on v5 weeks",
     "cmds": [(py("scripts/v5_ticket_side.py", "--run", "{run}"), None)],
     "inputs": ["data/tickets/ (W35-W39 train, W40-W41 score)", "ticket-side hardware label"],
     "outputs": ["models/v5/ticket_side/", "reports/v5/ticket_side/"], "check": check_files("reports/v5/ticket_side/results.json"),
     "time": "~10-20 min"},
    {"name": "research", "title": "Knowledge graph on v5 (RQ3); RQ1 / RQ2 kept from v4 unless rerun",
     "cmds": [(py("scripts/v5_kg.py", "--run", "{run}"), None)],
     "inputs": ["examples", "data/daily/extra (drivers, apps)", "tickets (fix section)"],
     "outputs": ["reports/v5/kg/"], "check": check_files("reports/v5/kg/results.json"), "time": "~10-30 min"},
    {"name": "daily_scoring", "title": "Daily scoring (v5 alert list)",
     "cmds": [(py("scripts/v5_production.py", "daily", "--run", "{run}"), None)],
     "inputs": ["frozen v5 model", "latest telemetry"], "outputs": ["reports/v5/alerts.parquet", "reports/v5/daily/"],
     "check": check_files("reports/v5/alerts.parquet"), "time": "~5 min"},
    {"name": "monitoring", "title": "Monitoring (v5)", "cmds": [(py("scripts/v5_production.py", "monitoring", "--run", "{run}"), None)],
     "inputs": ["alerts", "training examples"], "outputs": ["reports/v5/monitoring/"],
     "check": check_files("reports/v5/monitoring/MONITORING.md"), "time": "~5 min"},
    {"name": "reports", "title": "Reports (v5)",
     "cmds": [(py("scripts/v5_report.py", "--run", "{run}"), None), (py("scripts/build_selection_register.py"), None)],
     "inputs": ["every earlier output"], "outputs": ["docs/RESULTS_v5.md", "docs/thesis/MENTOR_SETTINGS.md"],
     "check": check_files("docs/RESULTS_v5.md"), "time": "~5 min (privacy scan: Prompt 9)"},
]
CHECKS = {   # what each stage's check verifies (docs/RUNBOOK.md)
    "setup": "packages import, configs present, salt file present (never read), at least 15 GB free",
    "pull": "every command exits 0 (dry run: bytes and cost printed; nothing pulled without --pull-approved)",
    "incoming": "scripts/check_data_store.py passes after filing (checksums, layout, manifest)",
    "store": "scripts/check_data_store.py passes",
    "link": "every data/tickets file has pc_key_v5; data/_build/pc_keys.json exists",
    "label": "one labels file per ticket week (both versions); counts.json written",
    "splits": "leak check passed on training and tuning frames; its self-test stops both injected leaks",
    "examples": "examples written for W35-W41; training rows leak-checked",
    "input_groups": "15 groups, each with a file per example week and a report",
    "choose_settings": "artifacts/v5/tuned_params.json written by this run (and artifacts/v5/addons.json)",
    "train_freeze": "models/v5/CURRENT.json points at a new freeze with checksums (never artifacts/)",
    "locked_test": "reports/v5/locked_test/SCORED.json exists (locked test and live check scored once)",
    "ticket_side": "reports/v5/ticket_side/results.json written",
    "research": "reports/v5/kg/results.json written",
    "daily_scoring": "reports/v5/alerts.parquet written",
    "monitoring": "reports/v5/monitoring/MONITORING.md written",
    "reports": "docs/RESULTS_v5.md written (privacy scan: Prompt 9)",
}
# Fleet variants (v6, and v6r = the reproduction run of Prompt 12): same stage order; the fleet's own group builder,
# the fleet tuning script (predictor studies + settings file) and the variant's own output folders in the checks.
VARIANT = os.environ.get("ORION_VARIANT", "")
if VARIANT.startswith("v6"):
    sys.path.insert(0, str(ROOT / "src"))
    from orion_ew.selection import splits as _SP                   # noqa: E402
    _O = _SP.outputs()
    _rel = lambda p: Path(p).relative_to(ROOT).as_posix()          # noqa: E731
    STATE = ROOT / "runs" / "run_all" / f"state_{VARIANT}.json"

    def check_examples(run):                                       # noqa: F811
        s = _json(run / "examples.json") or {}
        roles = {r["role"] for r in s.get("per_week_role", [])}
        return {"train", "test", "live"} <= roles, "examples written (train, test, live)"

    def check_groups(run):                                         # noqa: F811
        reps = [p for p in run.glob("*.json") if "group" in (_json(p) or {})]
        return len(reps) >= 14, "the 14 fleet input groups written, each with a report"

    def check_tuning(run):                                         # noqa: F811
        p = _O["tuned_params"]
        return p.exists() and p.stat().st_mtime >= run.stat().st_birthtime - 5, f"{_rel(p)} written by this run"

    _over = {
        "input_groups": {"cmds": [(py("scripts/build_features_fleet.py", "--run", "{run}"), None)],
                         "outputs": [_rel(_O["features"]) + "/<group>/<week>.parquet", "{run}/<group>.json"],
                         "manifest": [], "check": check_groups},
        "examples": {"outputs": [_rel(_O["examples"]) + "/<week>.parquet", "{run}/examples.json"], "manifest": [],
                     "check": check_examples},
        "choose_settings": {"cmds": [(["scripts/v6_tune.sh", "{run}/tuning"], None),
                                     (py("scripts/v5_addon_contests.py", "--run", "{run}"), None)],
                            "outputs": [_rel(_O["tuning"]), _rel(_O["tuned_params"])], "check": check_tuning},
        "train_freeze": {"check": check_files(_rel(_O["models"] / "CURRENT.json"))},
        "locked_test": {"check": check_files(_rel(_O["locked_test"] / "SCORED.json"))},
    }
    for _s in STAGES:
        _s.update(_over.get(_s["name"], {}))
for _s in STAGES:
    _s["check_text"] = CHECKS[_s["name"]]
NAMES = [s["name"] for s in STAGES]


# ----------------------------------------------------------------------------------------------------- helpers
def load_state(fresh=False):
    if fresh or not STATE.exists():
        return {"created": datetime.now().isoformat(timespec="seconds"), "stages": {}}
    return json.loads(STATE.read_text())


def save_state(st):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=1))
    tmp.replace(STATE)                           # atomic: a crash never leaves a half-written state


def new_run_dir(name):
    base = ROOT / "runs" / f"{date.today():%Y-%m-%d}_{VARIANT + '_' if VARIANT.startswith('v6') else ''}{name}"
    d, i = base, 2
    while d.exists():                            # never reuse a dated folder
        d, i = Path(f"{base}_{i}"), i + 1
    d.mkdir(parents=True)
    return d


def setup(run):
    import importlib
    res = {"python": sys.version.split()[0], "imports": {}, "configs": {}, "salt_file_present":
           (ROOT / ".secrets" / "anon_salt").exists()}
    for m in ("pandas", "numpy", "sklearn", "duckdb", "pyarrow", "yaml", "openpyxl"):
        try:
            importlib.import_module(m)
            res["imports"][m] = "ok"
        except Exception as e:                   # noqa: BLE001
            res["imports"][m] = f"missing: {e}"
    for c in ("paths", "splits", "labels", "features", "model", "serving"):
        res["configs"][c] = (ROOT / "configs" / f"{c}.yaml").exists()
    res["free_gb"] = round(shutil.disk_usage(ROOT).free / 1e9, 1)
    res["ok"] = (all(v == "ok" for v in res["imports"].values()) and all(res["configs"].values())
                 and res["salt_file_present"] and res["free_gb"] >= MIN_FREE_GB)
    (run / "setup.json").write_text(json.dumps(res, indent=1))
    return 0 if res["ok"] else 1


def sha256(p, chunk=1 << 22):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def update_manifest(paths, stage, run, since):
    """Upsert data/MANIFEST.csv rows for the files under `paths` (data/ only, never data/incoming/) written since the
    stage started; other rows are kept as they are."""
    if not MANIFEST.exists() or not paths:
        return 0
    rows = list(csv.DictReader(open(MANIFEST)))
    fields = list(rows[0].keys()) if rows else []
    by_path = {r["path"]: r for r in rows}
    n = 0
    for p in paths:
        p = ROOT / p
        files = [p] if p.is_file() else (sorted(x for x in p.rglob("*") if x.is_file()) if p.exists() else [])
        for f in files:
            rel = f.relative_to(ROOT).as_posix()
            if rel.startswith("data/incoming/") or f == MANIFEST or f.stat().st_mtime < since - 1:
                continue
            r = by_path.get(rel, {k: "" for k in fields})
            r.update({"path": rel, "layer": r.get("layer") or rel.split("/")[1], "format": f.suffix,
                      "size_bytes": str(f.stat().st_size), "sha256": sha256(f),
                      "notes": f"run_all stage {stage} ({run.relative_to(ROOT).as_posix()})"})
            by_path[rel] = r
            n += 1
    with open(MANIFEST, "w", newline="") as fh:
        w = csv.DictWriter(fh, fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(by_path.values(), key=lambda r: (r["layer"], r["path"])))
    return n


def plan(stages, st, a):
    print(f"run_all plan ({len(stages)} stages; state: {STATE.relative_to(ROOT)})\n")
    for s in stages:
        done = st["stages"].get(s["name"], {}).get("status")
        flag = ("SKIP (pull not asked; use --pull)" if s.get("optional") and not a.pull else
                "PLANNED - not implemented yet" if s.get("planned") else
                "done - will be skipped (use --redo)" if done == "done" and s["name"] not in a.redo else "to run")
        print(f"[{NAMES.index(s['name']) + 1:2d}] {s['name']:<16} {s['title']}  ->  {flag}")
        cmds = s["cmds_approved"] if s.get("optional") and a.pull_approved else s["cmds"]
        for c, skip in cmds:
            line = c if isinstance(c, str) else " ".join(x.replace(PY, "python") for x in c)
            print(f"       $ {line}" + (f"   (skipped if {skip} exists)" if skip else ""))
        print(f"       inputs:  {', '.join(s['inputs'])}")
        print(f"       outputs: {', '.join(s['outputs'])}   + runs/<date>_{s['name']}/ (log, status)")
        print(f"       check:   {s['check_text']}"
              f"; typical time {s['time']}" + (f"\n       note:    {s['note']}" if s.get("note") else ""))
    print("\nNothing was run (dry run).")


def runbook():
    """docs/RUNBOOK.md from STAGES (python run_all.py --runbook)."""
    L = ["# Runbook", "",
         "*Generated by `python run_all.py --runbook` from the stage table in `run_all.py`; edit the table, not this "
         "file.*", "",
         "One entry point runs the whole project in a fixed order: `python run_all.py`. Every stage runs its commands, "
         "writes `runs/<date>_<stage>/stage.log` and `status.json` (a new dated folder each time), records the `data/` "
         "files it wrote in `data/MANIFEST.csv`, then runs its check. A failed command or check stops the run; "
         "finished stages are kept in `runs/run_all/state.json`, so running again resumes at the first unfinished "
         "stage.", "",
         "| what | command |", "|---|---|",
         "| print the plan, run nothing | `python run_all.py --dry-run` |",
         "| run everything not finished yet (resume after a crash) | `python run_all.py` |",
         "| a range of stages | `python run_all.py --from examples --to train_freeze` |",
         "| one stage | `python run_all.py --only input_groups` |",
         "| run a finished stage again | `python run_all.py --redo label` |",
         "| forget finished stages | `python run_all.py --fresh` |",
         "| include the pull (dry run: bytes and cost only) | `python run_all.py --only pull --pull` |",
         "| really pull (after dry run, cost estimate and approval) | `python run_all.py --only pull --pull-approved` |", "",
         "Rules the runner enforces: it stops if less than 15 GB is free; the pull stage is skipped unless asked and only "
         "dry-runs without `--pull-approved`; only the `pull` stage (writes) and the `incoming` stage (files into `data/raw/`) touch `data/incoming/`; stages marked PLANNED "
         "stop the run with a message until they are built.", "",
         "## Stages", ""]
    for i, s in enumerate(STAGES, 1):
        cmds = [c if isinstance(c, str) else " ".join(x.replace(PY, "python") for x in c) for c, _ in s["cmds"]]
        skips = [f" (skipped if `{k}` exists)" if k else "" for _, k in s["cmds"]]
        L += [f"### {i}. {s['title']} (`{s['name']}`)" + ("  - PLANNED" if s.get("planned") else "")
              + ("  - optional" if s.get("optional") else ""), "",
              "| | |", "|---|---|",
              "| command | " + "<br>".join(f"`{c}`{k}" for c, k in zip(cmds, skips)) + " |"]
        if s.get("cmds_approved"):
            L.append("| with `--pull-approved` | " + "<br>".join(
                "`" + " ".join(x.replace(PY, "python") for x in c) + "`" for c, _ in s["cmds_approved"]) + " |")
        L += [f"| inputs | {', '.join(s['inputs'])} |",
              f"| outputs | {', '.join(s['outputs'])}; `runs/<date>_{s['name']}/` (stage.log, status.json) |",
              f"| manifest | {', '.join(s.get('manifest', [])) or '-'} |",
              f"| check | {s['check_text']} |", f"| typical time | {s['time']} |"]
        if s.get("note"):
            L.append(f"| note | {s['note']} |")
        L.append("")
    rep = _json(ROOT / "reports" / "v6" / "reproduction.json")
    L += ["## Fleet variants (v6) and measured times", "",
          "`ORION_VARIANT=v6 python run_all.py --from examples --to locked_test` runs the uniform-fleet model: the fleet "
          "group builder (`scripts/build_features_fleet.py`), the fleet tuning (`scripts/v6_tune.sh`: window, predictor, "
          "onset, profile and calibration studies, then `scripts/v6_settings.py`), and the variant's own folders, state "
          "file (`runs/run_all/state_<variant>.json`) and run folders (`runs/<date>_<variant>_<stage>/`). The fleet store "
          "itself is built by `scripts/build_fleet_store.py` (before the examples stage). `ORION_VARIANT=v6r` is the "
          "reproduction run of 23 Oct into new dated folders.", ""]
    if rep and rep.get("stage_seconds"):
        L += ["Measured on the reproduction run of 23 Oct (MacBook, 12 cores, 38 GB RAM):", "",
              "| stage | measured time | check | run folder |", "|---|---:|---|---|"]
        for k, v in rep["stage_seconds"].items():
            L.append(f"| {k} | {v['seconds'] / 60:.1f} min | {'passed' if v['check_ok'] else 'FAILED'} | `{v['run_dir']}` |")
        L.append("")
    L += ["## Notes", "",
          "- `{run}` in a command is the stage's own `runs/<date>_<stage>/` folder.",
          "- Stages 11-17 run v5 (23 Oct): they write only to `models/v5/`, `reports/v5/` and dated `runs/` folders, "
          "never over v4 files in `artifacts/` or `outputs/`. v4 stays selectable: `LABEL_VERSION: v4` "
          "(configs/labels.yaml), `PROTOCOL: v4` (configs/splits.yaml), `SERVING_VERSION: v4` (configs/serving.yaml, "
          "dashboard and API); the v4 pipeline itself is `run_pipeline.py`.",
          "- Tuning: `ORION_SMOKE=1 python run_tuning.py --no-apply` first (one setting per study, fold 1, its own "
          "folders), then the full run; `--resume <run folder>` continues a crashed run (grid settings are saved one by "
          "one in `<run>/_progress/`).",
          "- Typical times are rough, from runs on this laptop (M-series Mac, 8 threads).",
          "- Older entry points still work and are what the stages call: `run_pipeline.py` (serving pipeline, now with "
          "`--to`), `run_tuning.py` (selection studies)."]
    (ROOT / "docs" / "RUNBOOK.md").write_text("\n".join(L) + "\n")
    print("docs/RUNBOOK.md written")


def run_stage(s, a, st):
    run = new_run_dir(s["name"])
    since = time.time()
    st["stages"][s["name"]] = {"status": "running", "run_dir": run.relative_to(ROOT).as_posix(),
                               "started": datetime.now().isoformat(timespec="seconds")}
    save_state(st)
    logf = open(run / "stage.log", "w")
    cmds = s["cmds_approved"] if s.get("optional") and a.pull_approved else s["cmds"]
    status = {"stage": s["name"], "commands": []}
    env = {**os.environ, "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}{os.pathsep}" + os.environ.get("PYTHONPATH", "")}
    for c, skip in cmds:
        if skip and (ROOT / skip).exists():
            status["commands"].append({"cmd": c, "skipped": f"{skip} exists"})
            continue
        t0 = time.time()
        if c == "internal:setup":
            rc = setup(run)
        else:
            argv = [x.replace("{run}", str(run)) for x in c]
            if argv[0].endswith(".sh"):
                argv = ["/bin/zsh", *argv]
            elif argv[0].endswith(".py") and not argv[0].startswith(PY):
                argv = [PY, *argv]
            print(f"  $ {' '.join(argv)}", flush=True)
            rc = subprocess.run(argv, cwd=ROOT, env=env, stdout=logf, stderr=subprocess.STDOUT).returncode
        status["commands"].append({"cmd": c, "rc": rc, "seconds": round(time.time() - t0, 1)})
        if rc != 0:
            return fail(s, st, run, status, f"command failed (exit {rc}): {c}; log {run / 'stage.log'}")
    n = update_manifest(s.get("manifest", []), s["name"], run, since)
    ok, what = s["check"](run)
    status.update({"check": what, "check_ok": bool(ok), "manifest_rows_updated": n})
    if not ok:
        return fail(s, st, run, status, f"check failed: {what}")
    status["finished"] = datetime.now().isoformat(timespec="seconds")
    (run / "status.json").write_text(json.dumps(status, indent=1, default=str))
    st["stages"][s["name"]].update({"status": "done", "finished": status["finished"]})
    save_state(st)
    print(f"[{s['name']}] done: {what}")
    return True


def fail(s, st, run, status, msg):
    status["error"] = msg
    (run / "status.json").write_text(json.dumps(status, indent=1, default=str))
    st["stages"][s["name"]].update({"status": "failed", "error": msg})
    save_state(st)
    print(f"[{s['name']}] STOPPED - {msg}")
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--from", dest="start", choices=NAMES, default=NAMES[0])
    ap.add_argument("--to", dest="stop", choices=NAMES, default=NAMES[-1])
    ap.add_argument("--only", choices=NAMES)
    ap.add_argument("--redo", action="append", default=[], choices=NAMES, help="run a finished stage again")
    ap.add_argument("--fresh", action="store_true", help="forget finished stages")
    ap.add_argument("--pull", action="store_true", help="include the pull stage (dry run of the queries)")
    ap.add_argument("--pull-approved", action="store_true", help="really pull (after a dry run, cost estimate, approval)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan only")
    ap.add_argument("--runbook", action="store_true", help="write docs/RUNBOOK.md from the stage table and exit")
    a = ap.parse_args()
    if a.runbook:
        return runbook()
    a.pull = a.pull or a.pull_approved
    stages = [s for s in STAGES if s["name"] == a.only] if a.only else \
        STAGES[NAMES.index(a.start):NAMES.index(a.stop) + 1]
    st = load_state(a.fresh and not a.dry_run)
    if a.dry_run:
        return plan(stages, st, a)
    for s in stages:
        if s.get("optional") and not a.pull:
            print(f"[{s['name']}] skipped (use --pull)")
            continue
        if st["stages"].get(s["name"], {}).get("status") == "done" and s["name"] not in a.redo:
            print(f"[{s['name']}] already done ({st['stages'][s['name']]['run_dir']}) - skipped")
            continue
        if s.get("planned"):
            sys.exit(f"[{s['name']}] STOPPED - {s['note']}")
        free = shutil.disk_usage(ROOT).free / 1e9
        if free < MIN_FREE_GB:
            sys.exit(f"[{s['name']}] STOPPED - only {free:.1f} GB free (minimum {MIN_FREE_GB} GB)")
        print(f"[{s['name']}] {s['title']}", flush=True)
        if not run_stage(s, a, st):
            sys.exit(1)
    print("run_all: finished")


if __name__ == "__main__":
    main()
