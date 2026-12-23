"""Contest execution engine for Orion Early Warning.

What it does:
- Expands the YAML grid into jobs (setting x fold x seed) and runs them in YAML order.
- Skips every job that has an ok row stored (resume, gate G5); a job whose row is failed, skipped or trimmed is run again by the next run (AG8 decision 2c) but
  not twice in the same run; one heavy job at a time (file lock).
- Checks free disk before every job; a breach stops the run cleanly and writes the reason to
  results/_status.json.
- A failing job is stored with status failed and its (scrubbed) traceback; the run goes on.
- A job that cannot run (missing package or candidate) is stored as skipped, a job cut by the time
  budget as trimmed; both carry the reason and are never dropped.
- Writes one row per job (rule 11) and updates results/_status.json after every job.
- Writes results/_runs/<run_id>.json: command, times, copies of the YAML files used, packages, machine.
- run_two_stages: stage 1 (Tier 1, dev scale) -> finalists -> stage 2 (finalists at full scale)
  -> extra seeds for the best settings -> Tier 2 queue for families whose dev screen was not trusted.
"""

from __future__ import annotations

import fcntl
import importlib.metadata
import importlib.util
import json
import os
import platform
import sys
import time
import traceback
from contextlib import contextmanager
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd

from ew.contest import selector
from ew.contest.candidate import Candidate, Skip
from ew.contest.current import Current
from ew.contest.grid import Setting, expand_grid
from ew.contest.provider import DataProvider
from ew.contest.report import generate_contest_report
from ew.contest.store import FrameHashMismatch, ResultStore
from ew.core import disk, hashing, paths, timing
from ew.core.privacy import scrub_text

PACKAGES = [
    "numpy", "pandas", "pyarrow", "scipy", "scikit-learn", "lightgbm", "xgboost", "torch",
    "qdrant-client", "sentence-transformers", "drain3", "networkx", "pyyaml", "joblib",
    "psutil", "shap", "pytest",
]


def get_installed_packages_info() -> Dict[str, str]:
    """Return the version of each tracked package ('not_installed' if absent)."""
    info = {}
    for p in PACKAGES:
        try:
            info[p] = importlib.metadata.version(p)
        except importlib.metadata.PackageNotFoundError:
            info[p] = "not_installed"
    return info


def setting_id(candidate: str, params: Dict[str, Any]) -> str:
    """Stable identity of one grid setting (same form the selector uses)."""
    return hashing.canonical_json({"candidate": candidate, "setting": params})


class RunStopped(RuntimeError):
    """Internal signal that the run was stopped cleanly (disk floor)."""


class ContestRunner:
    """Runs one contest across stages, scales, folds and seeds."""

    def __init__(
        self,
        contest: str,
        provider: DataProvider,
        candidates: Dict[str, Candidate],
        project_cfg: Dict[str, Any],
        contest_cfg: Dict[str, Any],
        run_id: Optional[str] = None,
        get_free_func: Optional[Callable[[], float]] = None,
        clock: Callable[[], float] = time.monotonic,
        readonly: bool = False,
    ):
        self.readonly = readonly          # a readonly runner only works out the current hashes: no folder, run record or row is written, and no job can run
        self.contest = contest
        self.provider = provider
        self.candidates = candidates
        self.project_cfg = project_cfg
        self.contest_cfg = contest_cfg
        self.run_id = run_id or f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.get_free_func = get_free_func
        self.clock = clock
        self.store = ResultStore(contest, create=not readonly)
        self.disk_floor_gb = float(project_cfg["disk_floor_gb"])
        self.rules = selector.rules_from_config(project_cfg, contest_cfg)
        self.started_iso = datetime.now().isoformat()
        self.stages_log: List[Dict[str, Any]] = []
        self.stop_reason: Optional[str] = None
        self._packages = get_installed_packages_info()
        self._config_hash = hashing.config_hash(project_cfg, contest_cfg)
        root = paths.get_root()
        self._project_yaml = root / "configs" / "project.yaml"
        self._contest_yaml = root / "configs" / "contests" / f"{contest}.yaml"
        self._code_hash_cache: Dict[str, str] = {}
        self._failed_this_run: set = set()
        self.store.current = self.current()
        if not readonly:
            paths.get_runs_dir().mkdir(parents=True, exist_ok=True)
            self._write_run_record("running")

    def current(self) -> Current:
        """The current code, config and frame hash of this contest: a stored row counts only when it has them (ew.contest.current)."""
        return Current(self.contest, self._code_hash, self._config_hash,
                       lambda scale, variant: self.provider.frame_hash(scale=scale, variant=variant))

    # ------------------------------------------------------------------ records
    @staticmethod
    def _thread_settings() -> dict:
        """Thread settings in force (AG5 decision 6): deep models stay on one thread; the time table of the plan reads these."""
        out = {"cpu_count": os.cpu_count(), "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS"),
               "MKL_NUM_THREADS": os.environ.get("MKL_NUM_THREADS")}
        torch = sys.modules.get("torch")
        if torch is not None:
            out["torch_num_threads"] = int(torch.get_num_threads())
            out["torch_num_interop_threads"] = int(torch.get_num_interop_threads())
        return out

    def _write_run_record(self, status: str, finished: Optional[str] = None) -> None:
        def _text(p) -> str:
            return p.read_text(encoding="utf-8") if p.is_file() else ""

        record = {
            "run_id": self.run_id,
            "contest": self.contest,
            "command": scrub_text(" ".join(sys.argv)),
            "started": self.started_iso,
            "finished": finished,
            "status": status,
            "stop_reason": self.stop_reason,
            "project_yaml": _text(self._project_yaml),
            "contest_yamls": {self.contest: _text(self._contest_yaml)},
            "project_config": self.project_cfg,
            "contest_config": self.contest_cfg,
            "packages": self._packages,
            "machine": {
                "system": platform.system(),
                "release": platform.release(),
                "machine": platform.machine(),
                "python": platform.python_version(),
                "cpu_count": os.cpu_count(),
            },
            "threads": self._thread_settings(),
            "stages": self.stages_log,
        }
        path = paths.get_run_path(self.run_id)
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(record, indent=2, default=str), encoding="utf-8")
        tmp.replace(path)

    def _update_status(self, status: str, scale: str, stage: int, done: int, total: int,
                       last_key: Optional[str] = None, reason: Optional[str] = None) -> None:
        path = paths.get_status_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "contest": self.contest,
            "run_id": self.run_id,
            "scale": scale,
            "stage": stage,
            "status": status,
            "reason": reason,
            "current_job": done,
            "total_jobs": total,
            "last_key": last_key,
            "updated_at": datetime.now().isoformat(),
        }
        tmp = path.with_name(path.name + ".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(path)

    # ---------------------------------------------------------------- resolution
    def scale_cfg(self, scale: str) -> Dict[str, Any]:
        """Project scale settings, overridden by the contest YAML `scales` block."""
        cfg = dict(self.project_cfg["scales"].get(scale, {}))
        cfg.update((self.contest_cfg.get("scales") or {}).get(scale, {}))
        return cfg

    def folds_and_seeds(self, scale: str):
        cfg = self.scale_cfg(scale)
        folds = list(cfg["fold_list"]) if cfg.get("fold_list") else \
            list(self.project_cfg["weeks"]["forward_folds"])[: int(cfg.get("folds", 1))]
        seeds = list(self.project_cfg["seeds"])[: int(cfg.get("seeds", 1))]
        return folds, seeds

    def extra_seeds(self, scale: str) -> List[int]:
        """Seeds beyond the base seeds, for the best settings (final_candidate_seeds)."""
        cfg = self.scale_cfg(scale)
        _, base = self.folds_and_seeds(scale)
        total = int(cfg.get("final_candidate_seeds", len(base)))
        return list(self.project_cfg["seeds"])[len(base):total]

    def _code_hash(self, name: str) -> str:
        if name not in self._code_hash_cache:
            cand = self.candidates.get(name)
            source = cand.source_file if cand is not None else self._contest_yaml
            self._code_hash_cache[name] = hashing.code_hash(source, self._contest_yaml)
        return self._code_hash_cache[name]

    @contextmanager
    def _heavy_lock(self):
        lock_path = paths.get_lock_path()
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "a") as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fh, fcntl.LOCK_UN)

    # ------------------------------------------------------------------ one row
    def _base_row(self, key, setting: Setting, scale, stage, variant_json, fold, seed,
                  frame_hash, data_hash, code_hash) -> Dict[str, Any]:
        now = datetime.now().isoformat()
        return {
            "key": key, "run_id": self.run_id, "contest": self.contest,
            "candidate": setting.candidate_name, "family": setting.family,
            "params_json": hashing.canonical_json({
                "setting": setting.params, "resolved": {},
                "reference": bool(setting.reference), "simplicity_rank": int(setting.simplicity_rank),
            }),
            "tier": int(setting.tier), "stage": int(stage), "scale": str(scale),
            "variant_json": variant_json, "fold": str(fold), "seed": int(seed),
            "n_train": 0, "n_train_cases": 0, "n_valid": 0, "n_valid_cases": 0,
            "metrics_json": "{}", "seconds": 0.0, "peak_mb": 0.0, "status": "ok",
            "reason_or_traceback": "", "frame_hash": frame_hash, "data_hash": data_hash,
            "code_hash": code_hash, "config_hash": self._config_hash,
            "packages_json": hashing.canonical_json(self._packages),
            "started": now, "finished": now,
        }

    @staticmethod
    def _counts(df: Any) -> Tuple[int, int]:
        if hasattr(df, "columns") and "label" in df.columns:
            return len(df), int(df["label"].sum())
        return (len(df) if hasattr(df, "__len__") else 0), 0

    def _run_one(self, setting: Setting, cand: Candidate, row: Dict[str, Any], scale: str,
                 fold: str, seed: int, variant: Dict[str, Any]):
        """Run fit_score for one job; fill the row in place; return the predictions frame or None."""
        metric = self.rules["metric"]
        row["started"] = datetime.now().isoformat()
        preds_df = None
        with self._heavy_lock():
            timer = timing.measure_job()
            with timer:
                try:
                    train, valid = self.provider.get(scale=scale, fold=fold, variant=variant)
                    row["n_train"], row["n_train_cases"] = self._counts(train)
                    row["n_valid"], row["n_valid_cases"] = self._counts(valid)
                    if row["n_valid"] == 0:          # (a contest without training data, like the duplicate groups, has an empty train table on purpose)
                        raise Skip(f"no rows to score in this fold at scale {scale} (validation 0, train {row['n_train']})")
                    preds, metrics, resolved = cand.fit_score(train, valid, setting.params, seed=seed)
                    if metric not in metrics:
                        raise ValueError(f"fit_score returned no metric '{metric}'")
                    preds_df = preds.copy() if isinstance(preds, pd.DataFrame) else pd.DataFrame(preds)
                    body = json.loads(row["params_json"])
                    body["resolved"] = resolved
                    row["params_json"] = hashing.canonical_json(body)
                    row["metrics_json"] = hashing.canonical_json(metrics)
                    row["status"] = "ok"
                except Skip as exc:
                    preds_df = None
                    row["status"] = "skipped"
                    row["reason_or_traceback"] = f"not judged: {exc}"
                except Exception:
                    preds_df = None
                    row["status"] = "failed"
                    row["reason_or_traceback"] = scrub_text(traceback.format_exc())
        row["seconds"] = timer.result.seconds
        row["peak_mb"] = timer.result.peak_mb
        row["finished"] = datetime.now().isoformat()
        return preds_df

    # ----------------------------------------------------------------- the loop
    def run_jobs(
        self,
        settings: List[Setting],
        scale: str,
        stage: int,
        seeds: Optional[List[int]] = None,
        variant: Optional[Dict[str, Any]] = None,
        max_seconds: Optional[float] = None,
        folds: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """Run every (setting, fold, seed) job that has no ok row yet. Returns counts for this call.

        max_seconds: time budget; jobs that would start after it are stored as 'trimmed'.
        folds: run these folds instead of the folds of the scale (the timing probe of `make plan` runs one fold; the YAML is not changed for it).
        """
        if self.readonly:
            raise RuntimeError("a readonly runner cannot run jobs")
        variant = variant or {}
        variant_json = hashing.canonical_json(variant)
        scale_folds, base_seeds = self.folds_and_seeds(scale)
        folds = list(folds) if folds is not None else scale_folds
        run_seeds = list(seeds) if seeds is not None else base_seeds
        frame_hash = self.provider.frame_hash(scale=scale, variant=variant)
        data_hash = self.provider.data_hash()

        jobs = [(s, f, sd) for s in settings for f in folds for sd in run_seeds]
        stats = {"total": len(jobs), "ran": 0, "resumed": 0, "failed": 0, "skipped": 0,
                 "trimmed": 0, "stopped": False}
        t0 = self.clock()
        done = 0

        for setting, fold, seed in jobs:
            try:
                disk.check_disk(self.disk_floor_gb, get_free_func=self.get_free_func, update_status=False)
            except disk.DiskSpaceError as exc:
                self.stop_reason = str(exc)
                self._update_status("stopped", scale, stage, done, len(jobs), reason=self.stop_reason)
                stats["stopped"] = True
                break

            name = setting.candidate_name
            cand = self.candidates.get(name)
            code_hash = self._code_hash(name)
            key = hashing.job_key(
                contest=self.contest, candidate=name, params=setting.params, fold=fold,
                seed=seed, scale=scale, frame_hash=frame_hash, code_hash=code_hash, variant=variant, config_hash=self._config_hash,
            )
            if self.store.has_ok(key) or key in self._failed_this_run:      # done (an ok row), or already tried and failed in this run (not tried twice)
                stats["resumed"] += 1
                done += 1
                continue

            row = self._base_row(key, setting, scale, stage, variant_json, fold, seed,
                                 frame_hash, data_hash, code_hash)
            preds_df = None

            missing = []
            if cand is None:
                missing = [f"candidate '{name}' is not registered"]
            else:
                missing = [f"package '{p}' is not installed" for p in cand.requires
                           if importlib.util.find_spec(p) is None] + list(cand.unavailable())

            if missing:
                row["status"], row["reason_or_traceback"] = "skipped", "; ".join(missing)
            elif max_seconds is not None and (self.clock() - t0) >= max_seconds:
                row["status"] = "trimmed"
                row["reason_or_traceback"] = f"time budget of {max_seconds} s used up before this job"
            else:
                preds_df = self._run_one(setting, cand, row, scale, fold, seed, variant)

            status = row["status"]
            if status in ("skipped", "trimmed"):
                from ew.contest.store import stored_key
                if self.store.contains(stored_key(key, status)):
                    done += 1
                    continue
            try:
                self.store.add_row(row, predictions=preds_df,
                                   expected_frame_hash=self.provider.frame_hash(scale=scale, variant=variant))
            except FrameHashMismatch as exc:
                self.stop_reason = str(exc)
                self._update_status("stopped", scale, stage, done, len(jobs), key, self.stop_reason)
                self._write_run_record("stopped", datetime.now().isoformat())
                raise

            if status == "failed":
                self._failed_this_run.add(key)
            stats["ran" if status == "ok" else status] += 1
            done += 1
            self._update_status("running", scale, stage, done, len(jobs), key)

        self.stages_log.append({"stage": stage, "scale": scale, "seeds": run_seeds,
                                "settings": len(settings), **stats})
        return stats

    # ------------------------------------------------------------------ helpers
    def _finish(self, scale: str, stage: int, stopped: bool) -> pd.DataFrame:
        rows = self.store.compact()
        generate_contest_report(self.contest, self.rules, self.current())
        done_status = "stopped" if stopped else "completed"
        if not stopped:
            self._update_status("completed", scale, stage, len(rows), len(rows))
        self._write_run_record(done_status, datetime.now().isoformat())
        return rows

    def run_stage(
        self,
        scale: str = "dev",
        tier: int = 1,
        stage: int = 1,
        variant: Optional[Dict[str, Any]] = None,
        max_seconds: Optional[float] = None,
    ) -> ResultStore:
        """Run all settings up to `tier` at one scale, then report and write that scale's winner file."""
        settings = [s for s in expand_grid(self.contest_cfg) if s.tier <= tier]
        stats = self.run_jobs(settings, scale, stage, variant=variant, max_seconds=max_seconds)
        rows = self._finish(scale, stage, stats["stopped"])
        selector.build_winner(self.contest, rows, scale, self.rules, self.current())
        return self.store

    def run_two_stages(
        self,
        variant: Optional[Dict[str, Any]] = None,
        stage1_seconds: Optional[float] = None,
        stage2_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Stage 1 (Tier 1, dev) -> finalists -> stage 2 (full) -> extra seeds -> Tier 2 queue."""
        metric, fin = self.rules["metric"], self.rules["finalists"]
        all_settings = expand_grid(self.contest_cfg)
        by_id = {setting_id(s.candidate_name, s.params): s for s in all_settings}
        summary: Dict[str, Any] = {"stopped": False}

        s1 = self.run_jobs([s for s in all_settings if s.tier == 1], "dev", 1,
                           variant=variant, max_seconds=stage1_seconds)
        if s1["stopped"]:
            self._finish("dev", 1, True)
            return {**summary, "stopped": True}

        cur = self.current()
        dev_table = selector.setting_table(self.store.compact(), "dev", metric, cur)
        finalists = selector.select_finalists(
            dev_table, fin["per_family"], fin["within_noise"], fin["max_per_family"], fin["include_reference"])
        fin_ids = {s["setting_id"] for fam in finalists.values() for s in fam}
        fin_settings = [by_id[i] for i in (setting_id(s.candidate_name, s.params) for s in all_settings)
                        if i in fin_ids]
        summary["finalists"] = sorted(fin_ids)

        s2 = self.run_jobs(fin_settings, "full", 2, variant=variant, max_seconds=stage2_seconds)
        if s2["stopped"]:
            self._finish("full", 2, True)
            return {**summary, "stopped": True}

        full_table = selector.setting_table(self.store.compact(), "full", metric, cur)
        top = selector.rank(full_table)[: fin["top_for_seeds"]]
        extra = self.extra_seeds("full")
        if extra and top:
            s3 = self.run_jobs([by_id[t["setting_id"]] for t in top], "full", 2, seeds=extra,
                               variant=variant, max_seconds=stage2_seconds)
            if s3["stopped"]:
                self._finish("full", 2, True)
                return {**summary, "stopped": True}

        screen = selector.family_screen(dev_table, selector.setting_table(self.store.compact(), "full", metric, cur))
        untrusted = sorted(f for f, v in screen.items() if v["verdict"] == "untrusted")
        summary["untrusted_families"] = untrusted
        queue = [s for s in all_settings if s.family in untrusted]
        if queue:
            s4 = self.run_jobs(queue, "full", 2, variant=variant, max_seconds=stage2_seconds)
            if s4["stopped"]:
                self._finish("full", 2, True)
                return {**summary, "stopped": True}

        rows = self._finish("full", 2, False)
        selector.build_winner(self.contest, rows, "dev", self.rules, cur)
        selector.build_winner(self.contest, rows, "full", self.rules, cur)
        generate_contest_report(self.contest, self.rules, cur)
        return summary
