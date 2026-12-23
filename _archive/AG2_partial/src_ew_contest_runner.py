"""Contest execution engine for Orion Early Warning.

Enforces:
- Strict isolation and execution of jobs in YAML order.
- Skips already recorded job keys (resumability / gate G5).
- Single heavy process lock (fcntl.flock).
- Disk space check before every job.
- Captures failure tracebacks with status='failed' without halting the run.
- Saves all 28 schema columns per row (Rule 11).
- Generates runs audit record in results/_runs/<run_id>.json.
"""

from __future__ import annotations

import fcntl
import json
import os
import platform
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import pandas as pd

from ew.core import disk, hashing, paths, seeds, timing
from ew.contest.candidate import Candidate
from ew.contest.grid import Setting, expand_grid
from ew.contest.provider import DataProvider
from ew.contest.report import generate_contest_report
from ew.contest.selector import evaluate_tie_and_switching, select_finalists, write_winner
from ew.contest.store import REQUIRED_COLUMNS, ResultStore

_ROOT = Path(__file__).resolve().parents[3]


def get_installed_packages_info() -> Dict[str, str]:
    """Return dictionary of core package versions for run tracking."""
    pkgs = [
        "numpy", "pandas", "pyarrow", "scipy", "scikit-learn", "lightgbm",
        "xgboost", "torch", "qdrant-client", "sentence-transformers", "drain3",
        "networkx", "pyyaml", "joblib", "matplotlib", "streamlit", "tornado",
        "lifelines", "tsfresh", "pytest"
    ]
    info = {}
    import importlib.metadata
    for p in pkgs:
        try:
            info[p] = importlib.metadata.version(p)
        except Exception:
            try:
                mod = __import__(p.replace("-", "_"))
                info[p] = getattr(mod, "__version__", "unknown")
            except Exception:
                info[p] = "not_installed"
    return info


class ContestRunner:
    """Manages execution of a contest across stages, scales, folds, and seeds."""

    def __init__(
        self,
        contest: str,
        provider: DataProvider,
        candidates: Dict[str, Candidate],
        project_cfg: Dict[str, Any],
        contest_cfg: Dict[str, Any],
        run_id: Optional[str] = None,
        get_free_func: Optional[Callable[[], float]] = None,
    ):
        self.contest = contest
        self.provider = provider
        self.candidates = candidates
        self.project_cfg = project_cfg
        self.contest_cfg = contest_cfg
        self.run_id = run_id or f"run_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        self.store = ResultStore(contest)
        self.get_free_func = get_free_func

        self.disk_floor_gb = float(self.project_cfg.get("disk_floor_gb", 15.5))
        self.runs_dir = paths.get_runs_dir()
        self.runs_dir.mkdir(parents=True, exist_ok=True)

    def _update_status(
        self,
        status: str,
        current_job: int,
        total_jobs: int,
        last_key: Optional[str] = None,
        scale: str = "smoke",
        stage: int = 1,
    ) -> None:
        """Write current execution state to results/_status.json."""
        status_path = paths.get_status_path()
        status_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "contest": self.contest,
            "run_id": self.run_id,
            "scale": scale,
            "stage": stage,
            "status": status,
            "current_job": current_job,
            "total_jobs": total_jobs,
            "last_key": last_key,
            "updated_at": datetime.now().isoformat(),
        }
        tmp_status = status_path.with_suffix(".tmp.json")
        with tmp_status.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        tmp_status.replace(status_path)

    def run_stage(
        self,
        scale: str = "dev",
        tier: int = 1,
        stage: int = 1,
        variant: Optional[Dict[str, Any]] = None,
        finalist_settings: Optional[List[Dict[str, Any]]] = None,
    ) -> ResultStore:
        """Execute one stage of a contest.

        Parameters
        ----------
        scale : str
            One of 'smoke', 'dev', 'full'.
        tier : int
            Maximum Tier level to run (1 or 2).
        stage : int
            Stage number (1 or 2).
        variant : Dict[str, Any], optional
            Frame variant dictionary.
        finalist_settings : List[Dict[str, Any]], optional
            Explicit finalist configurations to evaluate (used in Stage 2).
        """
        start_time_iso = datetime.now().isoformat()
        packages_info = get_installed_packages_info()
        packages_json_str = hashing.canonical_json(packages_info)
        config_hash_str = hashing.sha256_str(
            hashing.canonical_json(self.project_cfg) + hashing.canonical_json(self.contest_cfg)
        )
        variant_dict = variant or {}
        variant_json_str = hashing.canonical_json(variant_dict)
        frame_hash_str = self.provider.frame_hash(scale=scale, variant=variant_dict)
        data_hash_str = self.provider.data_hash()

        # Folds and seeds resolution based on scale
        scale_cfg = self.project_cfg["scales"].get(scale, {})
        n_folds = int(scale_cfg.get("folds", 1))
        n_seeds = int(scale_cfg.get("seeds", 1))

        all_folds = self.project_cfg["weeks"]["forward_folds"]
        folds = all_folds[:n_folds]

        all_seeds = self.project_cfg["seeds"]
        run_seeds = all_seeds[:n_seeds]

        # Expand grid into candidate settings
        all_settings = expand_grid(self.contest_cfg)
        if finalist_settings is not None:
            # Filter settings to only matching finalists
            active_settings: List[Setting] = []
            for s in all_settings:
                for f_spec in finalist_settings:
                    if s.candidate_name == f_spec["candidate"] and hashing.canonical_json(s.params) == hashing.canonical_json(f_spec["params"]):
                        active_settings.append(s)
                        break
        else:
            # Standard tier filtering
            active_settings = [s for s in all_settings if s.tier <= tier]

        total_jobs = len(active_settings) * len(folds) * len(run_seeds)
        completed_count = 0

        contest_yaml_file = _ROOT / "configs" / "contests" / f"{self.contest}.yaml"

        # Record run initiation in results/_runs/<run_id>.json
        run_record_path = paths.get_run_path(self.run_id)
        run_meta = {
            "run_id": self.run_id,
            "contest": self.contest,
            "scale": scale,
            "stage": stage,
            "tier": tier,
            "started": start_time_iso,
            "status": "running",
            "command": " ".join(sys.argv),
            "project_config": self.project_cfg,
            "contest_config": self.contest_cfg,
            "packages": packages_info,
            "machine": {
                "system": platform.system(),
                "node": platform.node(),
                "release": platform.release(),
                "machine": platform.machine(),
            },
        }
        with run_record_path.open("w", encoding="utf-8") as f:
            json.dump(run_meta, f, indent=2)

        lock_path = paths.get_lock_path()
        lock_path.parent.mkdir(parents=True, exist_ok=True)

        for setting in active_settings:
            cand_name = setting.candidate_name
            if cand_name not in self.candidates:
                continue
            cand_obj = self.candidates[cand_name]

            # Compute code hash for this candidate
            c_hash = hashing.code_hash(cand_obj.source_file, contest_yaml_file)

            for fold in folds:
                for seed in run_seeds:
                    # Check disk floor before every job
                    disk.check_disk(
                        disk_floor_gb=self.disk_floor_gb,
                        get_free_func=self.get_free_func,
                        update_status=True,
                    )

                    j_key = hashing.job_key(
                        contest=self.contest,
                        candidate=cand_name,
                        params=setting.params,
                        fold=fold,
                        seed=seed,
                        scale=scale,
                        frame_hash=frame_hash_str,
                        code_hash=c_hash,
                        variant=variant_dict,
                    )

                    # Resume check: skip already finished job keys
                    if self.store.contains(j_key):
                        completed_count += 1
                        continue

                    job_start_iso = datetime.now().isoformat()

                    # Acquire single heavy process lock
                    with open(lock_path, "w") as lock_file:
                        fcntl.flock(lock_file, fcntl.LOCK_EX)
                        try:
                            # Retrieve data slice
                            train_data, valid_data = self.provider.get(
                                scale=scale, fold=fold, variant=variant_dict
                            )

                            n_train = len(train_data) if hasattr(train_data, "__len__") else 0
                            n_valid = len(valid_data) if hasattr(valid_data, "__len__") else 0
                            n_train_cases = int(train_data["label"].sum()) if hasattr(train_data, "columns") and "label" in train_data else 0
                            n_valid_cases = int(valid_data["label"].sum()) if hasattr(valid_data, "columns") and "label" in valid_data else 0

                            # Measure wall clock and peak memory
                            timer = timing.measure_job()
                            with timer:
                                try:
                                    preds, metrics_dict, resolved_params = cand_obj.fit_score(
                                        train_data, valid_data, setting.params, seed=seed
                                    )
                                    status = "ok"
                                    reason_tb = ""
                                except Exception as exc:
                                    preds = None
                                    metrics_dict = {}
                                    resolved_params = dict(setting.params)
                                    status = "failed"
                                    reason_tb = traceback.format_exc()

                            job_finish_iso = datetime.now().isoformat()

                            # Prepare complete 28-column result row
                            row_record: Dict[str, Any] = {
                                "key": j_key,
                                "run_id": self.run_id,
                                "contest": self.contest,
                                "candidate": cand_name,
                                "family": setting.family,
                                "params_json": hashing.canonical_json(resolved_params),
                                "tier": int(setting.tier),
                                "stage": int(stage),
                                "scale": str(scale),
                                "variant_json": variant_json_str,
                                "fold": str(fold),
                                "seed": int(seed),
                                "n_train": n_train,
                                "n_train_cases": n_train_cases,
                                "n_valid": n_valid,
                                "n_valid_cases": n_valid_cases,
                                "metrics_json": hashing.canonical_json(metrics_dict),
                                "seconds": timer.result.seconds,
                                "peak_mb": timer.result.peak_mb,
                                "status": status,
                                "reason_or_traceback": reason_tb,
                                "frame_hash": frame_hash_str,
                                "data_hash": data_hash_str,
                                "code_hash": c_hash,
                                "config_hash": config_hash_str,
                                "packages_json": packages_json_str,
                                "started": job_start_iso,
                                "finished": job_finish_iso,
                            }

                            # Convert predictions to DataFrame if provided
                            preds_df = None
                            if preds is not None:
                                if isinstance(preds, pd.DataFrame):
                                    preds_df = preds.copy()
                                else:
                                    preds_df = pd.DataFrame(preds)
                                if "row_key" not in preds_df.columns:
                                    preds_df["row_key"] = j_key

                            # Add to ResultStore atomically
                            self.store.add_row(
                                row_record,
                                predictions=preds_df,
                                expected_frame_hash=frame_hash_str,
                            )

                            completed_count += 1
                            self._update_status(
                                status="running",
                                current_job=completed_count,
                                total_jobs=total_jobs,
                                last_key=j_key,
                                scale=scale,
                                stage=stage,
                            )
                        finally:
                            fcntl.flock(lock_file, fcntl.LOCK_UN)

        # Consolidate results
        rows_df = self.store.compact()
        generate_contest_report(self.contest)

        # Rank settings and select winner
        primary_metric = self.contest_cfg.get("metric", "roc_auc")
        ok_rows = rows_df[(rows_df["scale"] == scale) & (rows_df["status"] == "ok")]

        if not ok_rows.empty:
            settings_ranked = []
            for (c_name, p_str), grp in ok_rows.groupby(["candidate", "params_json"]):
                def _val(x):
                    try:
                        return float(json.loads(x).get(primary_metric, 0.0))
                    except Exception:
                        return 0.0
                grp_scores = grp["metrics_json"].apply(_val)
                mean_score = grp_scores.mean()
                s_rank = self.candidates[c_name].simplicity_rank if c_name in self.candidates else 1
                is_ref = grp.iloc[0].get("tier", 1) == 1 and bool(json.loads(p_str).get("reference", False))
                settings_ranked.append({
                    "candidate": c_name,
                    "params": json.loads(p_str),
                    "mean_metric": mean_score,
                    "simplicity_rank": s_rank,
                    "reference": is_ref,
                    "fold_scores": dict(zip(grp["fold"], grp_scores)),
                })

            settings_ranked.sort(key=lambda x: (-x["mean_metric"], x["simplicity_rank"]))
            ref_setting = next((s for s in settings_ranked if s["reference"]), None)

            winner_item, rule_used, tie_flag = evaluate_tie_and_switching(
                settings_ranked, reference_setting=ref_setting
            )
            runner_up_item = settings_ranked[1] if len(settings_ranked) > 1 else None

            write_winner(
                contest=self.contest,
                scale=scale,
                winner_dict=winner_item,
                rule=rule_used,
                tie_flag=tie_flag,
                frame_hash=frame_hash_str,
                code_hash=c_hash,
                runner_up=runner_up_item,
            )

        # Mark run finished
        run_meta["finished"] = datetime.now().isoformat()
        run_meta["status"] = "completed"
        with run_record_path.open("w", encoding="utf-8") as f:
            json.dump(run_meta, f, indent=2)

        self._update_status(
            status="completed",
            current_job=completed_count,
            total_jobs=total_jobs,
            scale=scale,
            stage=stage,
        )

        return self.store

