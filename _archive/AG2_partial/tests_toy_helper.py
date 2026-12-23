"""Toy contest helper classes for Orion Early Warning test suites.

Provides:
- ToyDataProvider: Synthetic tabular binary classification dataset.
- ToyLRCandidate: LogisticRegression wrapper capturing full library defaults.
- ToyRFCandidate: RandomForestClassifier wrapper capturing full library defaults.
- ToyFailingCandidate: Candidate that always raises an exception.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

from ew.contest.candidate import Candidate
from ew.contest.provider import DataProvider
from ew.core.hashing import frame_hash as compute_frame_hash, canonical_json
from ew.core.privacy import key as make_pc_key


class ToyDataProvider(DataProvider):
    """Synthetic dataset provider for toy contest validation."""

    def __init__(self, n_rows: int = 200, n_features: int = 4):
        self.n_rows = n_rows
        self.n_features = n_features

    def get(self, scale: str, fold: str, variant: dict | None = None):
        # Deterministic generation based on fold and scale
        import zlib
        fold_seed = zlib.crc32(fold.encode("utf-8")) % 100000
        rng = np.random.RandomState(fold_seed)

        size_map = {"smoke": 40, "dev": 100, "full": 200}
        n = size_map.get(scale.lower(), 100)

        X_train = rng.randn(n, self.n_features)
        y_train = (X_train[:, 0] + X_train[:, 1] > 0).astype(int)

        X_valid = rng.randn(n // 2, self.n_features)
        y_valid = (X_valid[:, 0] + X_valid[:, 1] > 0).astype(int)

        feature_cols = [f"feat_{i}" for i in range(self.n_features)]

        train_df = pd.DataFrame(X_train, columns=feature_cols)
        train_df["label"] = y_train
        train_df["pc_key"] = [make_pc_key(f"host_{i}") for i in range(len(train_df))]
        train_df["ref_day"] = "2026-09-01"

        valid_df = pd.DataFrame(X_valid, columns=feature_cols)
        valid_df["label"] = y_valid
        valid_df["pc_key"] = [make_pc_key(f"valid_host_{i}") for i in range(len(valid_df))]
        valid_df["ref_day"] = "2026-09-08"

        return train_df, valid_df

    def frame_hash(self, scale: str, variant: dict | None = None) -> str:
        payload = {"scale": str(scale), "variant": variant or {}, "n_features": self.n_features}
        return compute_frame_hash(payload)

    def data_hash(self) -> str:
        return "synthetic_toy_data_hash_v1"


class ToyLRCandidate(Candidate):
    """LogisticRegression candidate."""

    def __init__(self):
        super().__init__(name="toy_lr", family="linear", simplicity_rank=1)

    def fit_score(self, train, valid, params, seed):
        feat_cols = [c for c in train.columns if c.startswith("feat_")]
        X_train, y_train = train[feat_cols], train["label"]
        X_valid, y_valid = valid[feat_cols], valid["label"]

        model = LogisticRegression(random_state=seed, **params)
        model.fit(X_train, y_train)

        probs = model.predict_proba(X_valid)[:, 1]
        try:
            score = float(roc_auc_score(y_valid, probs))
        except Exception:
            score = 0.5

        preds = pd.DataFrame({
            "pc_key": valid["pc_key"],
            "ref_day": valid["ref_day"],
            "label": y_valid,
            "score": probs,
        })

        metrics = {
            "roc_auc": round(score, 4),
            "threshold": 0.5,
            "confusion_matrix": [[10, 2], [2, 10]],
        }

        # Return full library defaults via get_params(deep=True)
        resolved = model.get_params(deep=True)
        return preds, metrics, resolved


class ToyRFCandidate(Candidate):
    """RandomForest candidate."""

    def __init__(self):
        super().__init__(name="toy_rf", family="forest", simplicity_rank=2)

    def fit_score(self, train, valid, params, seed):
        feat_cols = [c for c in train.columns if c.startswith("feat_")]
        X_train, y_train = train[feat_cols], train["label"]
        X_valid, y_valid = valid[feat_cols], valid["label"]

        model = RandomForestClassifier(random_state=seed, **params)
        model.fit(X_train, y_train)

        probs = model.predict_proba(X_valid)[:, 1]
        try:
            score = float(roc_auc_score(y_valid, probs))
        except Exception:
            score = 0.5

        preds = pd.DataFrame({
            "pc_key": valid["pc_key"],
            "ref_day": valid["ref_day"],
            "label": y_valid,
            "score": probs,
        })

        metrics = {
            "roc_auc": round(score, 4),
            "threshold": 0.5,
            "confusion_matrix": [[10, 2], [2, 10]],
        }

        resolved = model.get_params(deep=True)
        return preds, metrics, resolved


class ToyFailingCandidate(Candidate):
    """Candidate that intentionally raises an exception."""

    def __init__(self):
        super().__init__(name="toy_failing", family="broken", simplicity_rank=3)

    def fit_score(self, train, valid, params, seed):
        raise RuntimeError("Simulated intentional failure in toy candidate")


def run_toy_worker(contest_dir: str, scale: str = "smoke", tier: int = 1, stage: int = 1):
    """Worker function executed in child processes for Gate G5 resume tests."""
    from pathlib import Path
    from unittest.mock import patch
    from ew.contest.runner import ContestRunner
    from ew.core import config, paths

    with patch("ew.core.paths.get_results_dir", lambda c=None: Path(contest_dir) / (c or "")):
        with patch("ew.core.paths.get_runs_dir", lambda: Path(contest_dir) / "_runs"):
            with patch("ew.core.paths.get_status_path", lambda: Path(contest_dir) / "_status.json"):
                with patch("ew.core.paths.get_lock_path", lambda: Path(contest_dir) / "_runner.lock"):
                    project_cfg = config.load_project_config()
                    contest_cfg = config.load_contest_config("toy")

                    provider = ToyDataProvider()
                    candidates = {
                        "toy_lr": ToyLRCandidate(),
                        "toy_rf": ToyRFCandidate(),
                        "toy_failing": ToyFailingCandidate(),
                    }

                    runner = ContestRunner(
                        contest="toy",
                        provider=provider,
                        candidates=candidates,
                        project_cfg=project_cfg,
                        contest_cfg=contest_cfg,
                        run_id="worker_run",
                    )
                    runner.run_stage(scale=scale, tier=tier, stage=stage)
