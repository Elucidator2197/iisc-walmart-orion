"""Atomic ResultStore for Orion Early Warning contest runs.

Enforces Rule 11 (SAVE EVERYTHING):
- Validates that every row satisfies the 28-column schema.
- Rejects rows with mismatched frame hashes.
- Writes rows atomically the instant each job finishes.
- Saves validation predictions for every job to results/<contest>/predictions/<key>.parquet.
- Supports atomic compaction to rows.parquet.
- Safe against process kills (SIGKILL/SIGTERM) at any instant.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import pandas as pd

from ew.core import paths

REQUIRED_COLUMNS: List[str] = [
    "key",
    "run_id",
    "contest",
    "candidate",
    "family",
    "params_json",
    "tier",
    "stage",
    "scale",
    "variant_json",
    "fold",
    "seed",
    "n_train",
    "n_train_cases",
    "n_valid",
    "n_valid_cases",
    "metrics_json",
    "seconds",
    "peak_mb",
    "status",
    "reason_or_traceback",
    "frame_hash",
    "data_hash",
    "code_hash",
    "config_hash",
    "packages_json",
    "started",
    "finished",
]

VALID_STATUSES: Set[str] = {"ok", "failed", "skipped", "trimmed"}


class ResultStore:
    """Manages persistent results, row parts, and predictions for a contest."""

    def __init__(self, contest: str):
        self.contest = contest
        self.results_dir = paths.get_results_dir(contest)
        self.rows_path = paths.get_rows_path(contest)
        self.parts_dir = paths.get_rows_parts_dir(contest)
        self.predictions_dir = paths.get_predictions_dir(contest)

        self.parts_dir.mkdir(parents=True, exist_ok=True)
        self.predictions_dir.mkdir(parents=True, exist_ok=True)

        self._cached_keys: Optional[Set[str]] = None

    def _get_existing_keys(self) -> Set[str]:
        """Return set of all job keys already recorded."""
        if self._cached_keys is not None:
            return self._cached_keys

        keys: Set[str] = set()
        # 1. From compacted parquet
        if self.rows_path.is_file():
            try:
                df = pd.read_parquet(self.rows_path, columns=["key"])
                keys.update(df["key"].astype(str).tolist())
            except Exception:
                pass

        # 2. From individual atomic json parts
        if self.parts_dir.is_dir():
            for p in self.parts_dir.glob("*.json"):
                keys.add(p.stem)

        self._cached_keys = keys
        return keys

    def contains(self, key: str) -> bool:
        """Check whether a job key is already stored."""
        return key in self._get_existing_keys()

    def add_row(
        self,
        row: Dict[str, Any],
        predictions: Optional[pd.DataFrame] = None,
        expected_frame_hash: Optional[str] = None,
    ) -> None:
        """Validate and write a job result row atomically.

        Raises
        ------
        ValueError
            If required columns are missing, status is invalid, or frame_hash mismatches.
        """
        # Validate schema
        missing_cols = [c for c in REQUIRED_COLUMNS if c not in row]
        if missing_cols:
            raise ValueError(
                f"Row for contest '{self.contest}' rejected: missing column(s): {', '.join(missing_cols)}"
            )

        status = str(row["status"]).lower()
        if status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid job status '{status}'; must be one of {sorted(VALID_STATUSES)}"
            )

        # Integrity check: frame_hash must match provider
        if expected_frame_hash is not None:
            row_frame_hash = str(row["frame_hash"])
            if row_frame_hash != str(expected_frame_hash):
                raise ValueError(
                    f"Frame hash mismatch: row frame_hash '{row_frame_hash}' does not match expected '{expected_frame_hash}'"
                )

        key = str(row["key"])

        # Save predictions if present
        if predictions is not None and len(predictions) > 0:
            pred_path = paths.get_prediction_path(self.contest, key)
            tmp_pred = pred_path.with_suffix(".tmp.parquet")
            predictions.to_parquet(tmp_pred, index=False)
            os.replace(str(tmp_pred), str(pred_path))

        # Write atomic row part
        part_path = paths.get_row_part_path(self.contest, key)
        tmp_part = part_path.with_suffix(".tmp.json")
        with tmp_part.open("w", encoding="utf-8") as f:
            json.dump(row, f, indent=2, default=str)
        os.replace(str(tmp_part), str(part_path))

        if self._cached_keys is not None:
            self._cached_keys.add(key)

    def compact(self) -> pd.DataFrame:
        """Consolidate all atomic row parts into rows.parquet atomically."""
        rows_data: List[Dict[str, Any]] = []

        if self.parts_dir.is_dir():
            for p in sorted(self.parts_dir.glob("*.json")):
                try:
                    with p.open("r", encoding="utf-8") as f:
                        row = json.load(f)
                        rows_data.append(row)
                except Exception:
                    pass

        if not rows_data and self.rows_path.is_file():
            return pd.read_parquet(self.rows_path)

        if not rows_data:
            empty_df = pd.DataFrame(columns=REQUIRED_COLUMNS)
            return empty_df

        df = pd.DataFrame(rows_data)
        # Ensure correct column ordering
        for c in REQUIRED_COLUMNS:
            if c not in df.columns:
                df[c] = None
        df = df[REQUIRED_COLUMNS]

        # Write atomically
        tmp_parquet = self.rows_path.with_suffix(".tmp.parquet")
        df.to_parquet(tmp_parquet, index=False)
        os.replace(str(tmp_parquet), str(self.rows_path))
        return df

    def load_rows(self) -> pd.DataFrame:
        """Load all stored rows as a DataFrame, compacting if necessary."""
        return self.compact()

