"""`python -m ew freeze [--scale full|dev|smoke]` (PLAN 7.7, gate G6).

Order: refuse if already frozen; check gate G6 (refused: exit code 4 and nothing is fitted or written but the check CSV); load the R1 rows of W05 to W39; fit the detectors
that feed A and A+B (final detector and out-of-fold scores); fit B, A+B (only if adopted) and A; fit each variant's calibrator on its own saved validation predictions;
only then write models/<variant>/model.joblib and manifest.json, models/freeze_record.json, models/MANIFEST.sha256, and last the freeze marker that unlocks W40 to W43.
A failure before the writes leaves nothing but results/freeze/freeze_failed_<time>.json. A scale other than full never runs on the real folders (the guard refuses it): it
exists so that tests can check the whole command on the smoke results of a temporary root. Settings: configs/freeze.yaml.
"""

from __future__ import annotations

import json
import time
import traceback
from datetime import datetime
from typing import Any, Callable, Dict, List

from ew.cases import frame as FR
from ew.cases import provider as P
from ew.contest.runner import get_installed_packages_info
from ew.core import config, disk, hashing, paths, timing
from ew.core.privacy import scrub_text
from ew.freeze import calibrate, detector_fit, g6, manifest, model_a, model_ab, model_b, training_rows, winners
from ew.orchestrate import guard


def already_frozen(scale: str) -> bool:
    return paths.get_models_manifest_path(scale).is_file() or paths.get_freeze_marker().is_file()


def served_variant(scale: str) -> Any:
    p = paths.get_variants_winner_path(scale)
    return json.loads(p.read_text(encoding="utf-8")).get("served") if p.is_file() else None


def _guard(scale: str) -> None:
    if scale == "full":
        guard.require_temp_root("freeze")
    else:
        guard.require_temp_root_always(f"freeze --scale {scale}")


def _write_failure(scale: str, variant: str, exc: BaseException) -> None:
    base = paths.get_freeze_dir(scale)
    base.mkdir(parents=True, exist_ok=True)
    body = {"scale": scale, "variant": variant, "failed_at": datetime.now().isoformat(), "error": f"{type(exc).__name__}: {scrub_text(str(exc))}",
            "traceback": scrub_text(traceback.format_exc())}
    manifest.atomic_write_new(base / f"freeze_failed_{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json", json.dumps(body, indent=2).encode("utf-8"))


def _detectors_needed(plans: Dict[str, winners.Plan]) -> List[winners.DetectorRef]:
    seen, out = set(), []
    for v in ("A+B", "A"):
        if plans[v].adopted:
            for ref in plans[v].detectors:
                if (ref.contest, ref.detector_id) not in seen:
                    seen.add((ref.contest, ref.detector_id))
                    out.append(ref)
    return out


def run(scale: str = "full", log: Callable[[str], None] = print) -> int:
    """Run the freeze. Returns the exit code: 0 frozen, the refusal code (4) when refused, 1 on a failure."""
    project = config.load_project_config()
    fcfg = config.load_section("freeze")["freeze"]
    refused = int(fcfg["exit_code_refused"])
    _guard(scale)
    disk.check_disk(float(project["disk_floor_gb"]))
    if already_frozen(scale):
        log("refused: the models are already frozen (models/ or the freeze marker exists); nothing is overwritten")
        return refused
    check = g6.run(scale, fcfg)
    csv = g6.write_csv(check, fcfg)
    log(f"G6: {'REFUSED' if check['refused'] else 'passed'} for scale {scale} ({len(check['checks'])} winners checked; check saved in results/freeze/{csv.name})")
    if check["refused"]:
        for reason in check["reasons"]:
            log(f"  refused: {reason}")
        return refused
    started, variant = datetime.now().isoformat(), "-"
    seed = int(fcfg["seed"])
    try:
        plans = winners.load_plans(scale, fcfg)
        train, counts = training_rows.load(scale, fcfg)
        method = calibrate.method_of(scale, fcfg)
        options = calibrate.options_of(scale, fcfg)
        fitted: Dict[Any, detector_fit.Fitted] = {}
        for ref in _detectors_needed(plans):
            variant = f"detector {ref.detector_id}"
            fitted[(ref.contest, ref.detector_id)] = detector_fit.fit(ref, train, seed)
            log(f"  fitted {ref.detector_id} ({fitted[(ref.contest, ref.detector_id)].seconds:.1f} s)")
        models: Dict[str, Any] = {}
        records: Dict[str, Dict[str, Any]] = {}
        for variant in ("B", "A+B", "A"):
            plan = plans[variant]
            if not plan.adopted:
                records[variant] = {"status": "skipped", "reason": plan.reason, "source_contest": plan.contest}
                log(f"  {variant}: not fitted ({plan.reason})")
                continue
            used = [fitted[(r.contest, r.detector_id)] for r in plan.detectors]
            with timing.measure_job() as timer:
                if variant == "B":
                    obj = model_b.fit(plan, train, fcfg["production"], seed)
                elif variant == "A+B":
                    obj = model_ab.fit(plan, train, used, fcfg["production"], seed)
                else:
                    obj = model_a.fit(plan, train, used, seed)
                cal, cal_info = calibrate.fit(variant, plan.contest, scale, method, int(fcfg["calibration"]["seed"]), options)
                obj.calibrator = cal
            models[variant] = obj
            records[variant] = {"status": "ok", "reason": "", "source_contest": plan.contest, "family": plan.family, "winner_setting": plan.params,
                                "score_set": plan.score_set or None, "inputs": plan.inputs or None, "seconds": timer.seconds, "peak_mb": timer.peak_mb,
                                "rows_fitted": counts["rows"], "cases_fitted": counts["cases"], "calibration": cal_info, "fit": obj.meta,
                                "detectors": [f.record() for f in used]}
            log(f"  {variant}: fitted in {timer.seconds:.1f} s")
    except BaseException as exc:                                   # nothing was written yet but this note
        _write_failure(scale, variant, exc)
        raise
    files: Dict[str, Any] = {}
    compress = int(fcfg["files"]["joblib_compress"])
    for variant, obj in models.items():
        manifest.save_model(variant, obj, scale, compress)
        info = {k: v for k, v in records[variant].items() if k not in ("status", "reason")}
        manifest.write_model_manifest(variant, scale, {"scale": scale, "statement": fcfg["statement"], **info})
        files[variant] = paths.get_model_path(variant, scale).relative_to(paths.get_models_dir(scale)).as_posix()
    winners_hash = {c["contest"]: hashing.sha256_file(paths.get_winner_path(c["contest"], scale)) for c in check["checks"]}
    record = {"scale": scale, "started": started, "finished": datetime.now().isoformat(), "statement": fcfg["statement"], "g6": {"check_csv": csv.name, "refused": False,
              "contests_checked": len(check["checks"])}, "training": counts, "calibration_method": method, "variants": records, "model_files": files,
              "hashes": {"code": manifest.code_hash(), "config": hashing.config_hash(project, fcfg), "winner_files": winners_hash,
                         "frame": FR.frame_hash(P.scale_settings(FR.FrameSettings(), scale), scale), "data": FR.data_identity()},
              "packages": get_installed_packages_info(), "seed": seed, "served_variant": served_variant(scale)}
    manifest.atomic_write_new(paths.get_freeze_record_path(scale), json.dumps(record, indent=2, default=str).encode("utf-8"))
    mpath = manifest.write_models_manifest(scale)
    marker = {"frozen_at": datetime.now().isoformat(), "scale": scale, "manifest_sha256": hashing.sha256_file(mpath), "served_variant": served_variant(scale),
              "variants_fitted": sorted(models), "variants_not_fitted": sorted(v for v in records if v not in models), "statement": fcfg["statement"]}
    manifest.write_marker(marker)
    log(f"frozen: {', '.join(sorted(models))}; manifest {mpath.name}; the freeze marker unlocks W40 to W43")
    return 0
