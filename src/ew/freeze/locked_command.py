"""`python -m ew score-locked [--scale full|dev|smoke]` (PLAN 7.7): each frozen model is scored once on the locked test (W40 to W41) and once on the live check (W42 to W43).

Order, for each of the two sets that has no marker yet:
  1. checks that need no locked data: the freeze marker and models/MANIFEST.sha256 (every model file must match its hash), the freeze record (same scale, gate G6 passed, at
     least one model fitted), the free disk; any failure is a refusal (exit code 4) and nothing is read or written;
  2. the rows of the set are built (ew.cases.locked: tickets of W35 to W43, readings up to telemetry_end) and every model's columns are checked against them; a failure here
     leaves one note (results/locked_test/failed_<set>_<time>.json) and no marker: nothing was scored;
  3. results/locked_test/scored_<set>.marker is created exclusively: from this moment the set counts as scored, and a second call is refused whatever happens next;
  4. the rows and their counts are saved (data/cases/locked_<set>.parquet and counts CSV), each model is scored (raw score and calibrated probability), and one row per model
     with its predictions goes to results/locked_test (a model that fails gets a failed row with its traceback, a model not fitted at the freeze a skipped row);
  5. results/locked_test/summary_<set>.json and report_<set>.md are written, and the report states that the v6 model was scored on these weeks on 23 Oct 2026.
Nothing is chosen on these weeks and nothing is fitted. A scale other than full never runs on the real folders (the guard refuses it): it exists so that tests can check the whole
command on a temporary root with a synthetic store. Settings: configs/freeze.yaml (locked).
"""

from __future__ import annotations

import json
import time
import traceback
from datetime import datetime
from typing import Any, Callable, Dict, List

import joblib
import numpy as np
import pandas as pd

from ew.cases import folds as FO
from ew.cases import frame as FR
from ew.cases import locked as LK
from ew.contest import results
from ew.contest.store import ResultStore
from ew.core import config, disk, hashing, paths, timing
from ew.core.privacy import scrub_text
from ew.freeze import locked_metrics, locked_rows, locked_text, manifest
from ew.orchestrate import guard

SETS = ("test", "live")
ORDER = ("B", "A+B", "A")


def _guard(scale: str) -> None:
    if scale == "full":
        guard.require_temp_root("score-locked")
    else:
        guard.require_temp_root_always(f"score-locked --scale {scale}")


def refusals(scale: str) -> List[str]:
    """Why the locked test cannot start (an empty list = it can). Reads only the freeze marker, the model files, their manifest and the freeze record: no locked data."""
    if not FO.frozen():
        return ["the models are not frozen: run `python -m ew freeze` first (the freeze marker does not exist)"]
    out = [f"models/{p}" for p in manifest.verify(scale)]
    rec_path = paths.get_freeze_record_path(scale)
    if not rec_path.is_file():
        return out + ["models/freeze_record.json does not exist"]
    rec = json.loads(rec_path.read_text(encoding="utf-8"))
    if rec.get("scale") != scale:
        out.append(f"the models were frozen at scale {rec.get('scale')}, not at scale {scale}")
    if (rec.get("g6") or {}).get("refused") is not False:
        out.append("the freeze record does not say that gate G6 passed")
    if not any(v.get("status") == "ok" for v in (rec.get("variants") or {}).values()):
        out.append("no model was fitted at the freeze")
    return out


def load_models(scale: str, record: Dict[str, Any]) -> Dict[str, Any]:
    """The frozen models that were fitted, loaded after manifest.verify found every file equal to its hash (the files are ours, written by the freeze)."""
    return {v: joblib.load(paths.get_model_path(v, scale)) for v in ORDER if (record.get("variants") or {}).get(v, {}).get("status") == "ok"}


def reading_week(lcfg: Dict[str, Any]) -> str:
    """The week of telemetry_end: the last week the frozen detectors may read event files from."""
    return str(FR.iso_week_label([lcfg["telemetry_end"]])[0])


def check_columns(models: Dict[str, Any], table: pd.DataFrame) -> None:
    """Every column a B or A+B model reads (but does not compute itself) must be in the table; checked before the marker, so a missing column burns nothing."""
    for v, m in models.items():
        computed = {d.column for d in getattr(m, "detectors", [])}
        lacking = [c for c in getattr(m, "columns", []) if c not in table.columns and c not in computed]
        if lacking:
            raise ValueError(f"the rows of the set lack column(s) the {v} model reads: {lacking[:5]}")


def _note(scale: str, which: str, exc: BaseException) -> None:
    body = {"set": which, "scale": scale, "failed_at": datetime.now().isoformat(), "error": f"{type(exc).__name__}: {scrub_text(str(exc))}",
            "traceback": scrub_text(traceback.format_exc()), "marker_written": False}
    manifest.atomic_write_new(paths.get_locked_file(f"failed_{which}_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json", scale), json.dumps(body, indent=2).encode("utf-8"))


def _score_one(model: Any, table: pd.DataFrame, thresholds: Dict[str, Any], weeks: List[str]):
    raw = model.score_table(table)
    risk = model.calibrate(raw)
    return raw, risk, locked_metrics.measures(table, raw, risk, thresholds, weeks)


def score_set(which: str, scale: str, fcfg: Dict[str, Any], lcfg: Dict[str, Any], project: Dict[str, Any], record: Dict[str, Any], models: Dict[str, Any], run_id: str,
              log: Callable[[str], None]) -> int:
    """Build, mark, save and score one set. Returns the number of models that failed (0 when every model has an ok or skipped row); -1 when the marker already existed."""
    spec = lcfg[which]
    started = locked_rows.now()
    try:
        table, counts = LK.build(which, scale, lcfg, (fcfg["train_first_week"], fcfg["train_last_week"]), log=log)
        check_columns(models, table)
    except BaseException as exc:
        _note(scale, which, exc)
        raise
    ctx = locked_rows.SetContext(which, scale, lcfg, record, table, project, fcfg, run_id)
    marker = {"set": which, "label": spec["label"], "weeks": spec["weeks"], "scale": scale, "state": lcfg["marker_state"]["started"], "started": started, "run_id": run_id,
              "rows": ctx.rows, "cases": ctx.cases, "frame_hash": ctx.frame_hash, "models_manifest_sha256": hashing.sha256_file(paths.get_models_manifest_path(scale)),
              "statement": " ".join(str(lcfg["statement"]).split())}
    try:
        manifest.atomic_write_new(paths.get_locked_marker(which, scale), json.dumps(marker, indent=2).encode("utf-8"))
    except FileExistsError:
        log(f"{spec['label']}: another call marked this set first; nothing is repeated")
        return -1
    LK.save(table, counts, which, scale)
    store = ResultStore(paths.get_locked_store_name(scale))
    thresholds = config.load_contest_config(lcfg["thresholds_from"])["thresholds"]
    failed = 0
    for rank, variant in enumerate(ORDER, 1):
        t0 = locked_rows.now()
        if variant not in models:
            why = (record.get("variants") or {}).get(variant, {}).get("reason") or "no model file"
            store.add_row(locked_rows.make_row(ctx, variant, rank, "skipped", None, 0.0, 0.0, f"not fitted at the freeze: {why}", t0, locked_rows.now()), None,
                          expected_frame_hash=ctx.frame_hash)
            log(f"  {variant}: skipped (not fitted at the freeze)")
            continue
        preds, metrics, reason, status = None, None, "", "ok"
        n_valid = n_cases = 0
        with timing.measure_job() as timer:
            try:
                raw, risk, metrics = _score_one(models[variant], table, thresholds, spec["weeks"])
                preds = locked_rows.predictions(table, raw, risk)
                scored = ~np.isnan(raw)
                n_valid, n_cases = int(scored.sum()), int(table["label"].to_numpy(int)[scored].sum())
            except Exception:
                status, reason, metrics, preds = "failed", scrub_text(traceback.format_exc()), None, None
                failed += 1
        store.add_row(locked_rows.make_row(ctx, variant, rank, status, metrics, timer.seconds, timer.peak_mb, reason, t0, locked_rows.now(), n_valid, n_cases), preds,
                      expected_frame_hash=ctx.frame_hash)
        log(f"  {variant}: {status}" + (f" (ROC-AUC {metrics['roc_auc']:.4f} on {n_valid} rows)" if status == "ok" else ""))
    rows = store.compact()
    counted = results.counted_rows(paths.get_locked_store_name(scale), scale, hashes=False)
    summary = {**marker, "state": lcfg["marker_state"]["finished"], "finished": locked_rows.now(), "models_scored": sorted(v for v in models),
               "rows_in_store": int(len(rows)), "counted_rows_of_set": int(len(counted[counted["fold"] == locked_rows.fold_label(spec)])),
               "failed_models": failed, "counts_csv": paths.get_locked_counts_path(which, scale).name, "frame_file": paths.get_locked_frame_path(which, scale).name}
    manifest.atomic_write_new(paths.get_locked_file(f"summary_{which}.json", scale), json.dumps(summary, indent=2, default=str).encode("utf-8"))
    locked_text.write(which, scale, lcfg, rows, counts, ctx.frame_hash)
    return failed


def run(scale: str = "full", log: Callable[[str], None] = print) -> int:
    """Run the locked test and the live check. Returns 0 (scored), 1 (a model failed), 4 (refused: not frozen, models changed, or both sets were scored before)."""
    project = config.load_project_config()
    cfg = config.load_section("freeze")
    fcfg, lcfg = cfg["freeze"], cfg["locked"]
    refused = int(fcfg["exit_code_refused"])
    _guard(scale)
    disk.check_disk(float(project["disk_floor_gb"]))
    todo = [w for w in SETS if not paths.get_locked_marker(w, scale).exists()]
    for w in SETS:
        if w not in todo:
            log(f"{lcfg[w]['label']} ({', '.join(lcfg[w]['weeks'])}): already scored once (scored_{w}.marker exists); nothing is repeated")
    if not todo:
        log("refused: the locked test and the live check were each scored once; a second call is refused")
        return refused
    why = refusals(scale)
    if why:
        for r in why:
            log(f"refused: {r}")
        return refused
    record = json.loads(paths.get_freeze_record_path(scale).read_text(encoding="utf-8"))
    models = load_models(scale, record)
    for m in models.values():
        m.reading_through(reading_week(lcfg))
    run_id = "locked_" + time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    failed = 0
    for which in todo:
        log(f"{lcfg[which]['label']} ({', '.join(lcfg[which]['weeks'])}):")
        n = score_set(which, scale, fcfg, lcfg, project, record, models, run_id, log)
        failed += max(n, 0)
    log(f"scored: {', '.join(lcfg[w]['label'] for w in todo)} (reports: results/locked_test/report_<set>.md)")
    log(" ".join(str(lcfg["statement"]).split()))
    return 1 if failed else 0
