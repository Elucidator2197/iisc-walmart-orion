"""Atomic ResultStore for Orion Early Warning contest runs.

Enforces Rule 11 (SAVE EVERYTHING):
- One schema (REQUIRED_COLUMNS); a row that lacks a column, holds a null, or holds bad JSON is refused.
- A row whose frame hash differs from the provider's frame hash is refused.
- Every row is written atomically the moment its job ends (temp file, fsync, rename), so a kill at
  any instant leaves either the whole row or nothing.
- The validation predictions of every ok job (zstd parquet) go to results/<contest>/predictions/<key>.parquet
  and are written before the row, so an ok row always points to an existing file.
- Rows are compacted into rows.parquet.
- A 'failed', 'trimmed' or 'skipped' row is stored under key '<job key>.<status>' (a second failed attempt of the same job
  under '<job key>.failed.2', and so on) so that a later run of the same job is not blocked and no stored row is ever overwritten
  (AG8 decision 2c: only an ok row is a result; a later ok run of the job is the one that counts).
- With a `current` (ew.contest.current.Current) compact() leaves out the rows of other code, settings or frames (they stay in
  the row parts; nothing is deleted).
"""

from __future__ import annotations

import json
import os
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

JSON_COLUMNS = ("params_json", "variant_json", "metrics_json", "packages_json")
PREDICTION_COMPRESSION = "zstd"
PREDICTION_COLUMNS = ("row_key", "pc_key", "ref_day", "label", "score")
VALID_STATUSES: Set[str] = {"ok", "failed", "skipped", "trimmed"}
PLACEHOLDER_STATUSES = ("skipped", "trimmed")
SUFFIXED_STATUSES = ("failed", "skipped", "trimmed")      # every status but ok is stored under '<job key>.<status>'


class FrameHashMismatch(ValueError):
    """Raised when a row's frame hash differs from the provider's frame hash."""


def stored_key(job_key: str, status: str) -> str:
    """Return the key a row is stored under: only an ok row is stored under the job key itself; every other row gets a '.<status>' suffix."""
    return f"{job_key}.{status}" if status in SUFFIXED_STATUSES else job_key


def _atomic_write_bytes(target, data: bytes) -> None:
    tmp = target.with_name(target.name + ".tmp")
    with tmp.open("wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(str(tmp), str(target))


def read_rows(contest: str) -> pd.DataFrame:
    """All stored rows of a contest as a DataFrame, read from the row parts. Writes nothing and creates no folder (readers use this; ResultStore creates the folders
    of a contest that is about to run)."""
    parts_dir = paths.get_rows_parts_dir(contest)
    rows_data: List[Dict[str, Any]] = []
    for p in sorted(parts_dir.glob("*.json")) if parts_dir.is_dir() else []:
        try:
            rows_data.append(json.loads(p.read_text(encoding="utf-8")))
        except Exception:
            continue                       # a part is only ever renamed into place whole; an unreadable one is left untouched
    if not rows_data:
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    return pd.DataFrame(rows_data)[REQUIRED_COLUMNS]


class ResultStore:
    """Manages persistent results, row parts, and predictions for a contest."""

    def __init__(self, contest: str, create: bool = True, current: Any = None):
        self.contest = contest
        self.rows_path = paths.get_rows_path(contest)
        self.parts_dir = paths.get_rows_parts_dir(contest)
        self.predictions_dir = paths.get_predictions_dir(contest)
        if create:
            self.parts_dir.mkdir(parents=True, exist_ok=True)
            self.predictions_dir.mkdir(parents=True, exist_ok=True)
        self.current = current                       # ew.contest.current.Current of this contest; compact() leaves out rows of other hashes
        self._cached_keys: Optional[Set[str]] = None
        self._ok: Dict[str, bool] = {}

    def _get_existing_keys(self) -> Set[str]:
        if self._cached_keys is None:
            self._cached_keys = {p.stem for p in self.parts_dir.glob("*.json")}
        return self._cached_keys

    def contains(self, key: str) -> bool:
        """True if a row is already stored under this exact key."""
        return key in self._get_existing_keys()

    def has_ok(self, job_key: str) -> bool:
        """True if an ok row is stored for this job. A failed, skipped or trimmed row does not make a job done: it is run again by the next run (AG8 decision 2c)."""
        if job_key not in self._get_existing_keys():
            return False
        if job_key not in self._ok:               # the part under the plain job key is an ok row (older failed rows were stored there too: read its status)
            try:
                self._ok[job_key] = str(json.loads(paths.get_row_part_path(self.contest, job_key).read_text(encoding="utf-8")).get("status")) == "ok"
            except Exception:
                self._ok[job_key] = False
        return self._ok[job_key]

    def validate_row(self, row: Dict[str, Any]) -> None:
        """Raise ValueError unless the row satisfies the schema."""
        missing = [c for c in REQUIRED_COLUMNS if c not in row]
        if missing:
            raise ValueError(
                f"Row for contest '{self.contest}' rejected: missing column(s): {', '.join(missing)}"
            )
        nulls = [c for c in REQUIRED_COLUMNS if row[c] is None]
        if nulls:
            raise ValueError(f"Row rejected: null value in column(s): {', '.join(nulls)}")
        status = str(row["status"]).lower()
        if status not in VALID_STATUSES:
            raise ValueError(f"Invalid job status '{status}'; must be one of {sorted(VALID_STATUSES)}")
        for c in JSON_COLUMNS:
            if not isinstance(row[c], str):
                raise ValueError(f"Row rejected: column '{c}' must be JSON text")
            try:
                json.loads(row[c])
            except ValueError:
                raise ValueError(f"Row rejected: column '{c}' is not valid JSON text")
        if status == "ok":
            if not json.loads(row["metrics_json"]):
                raise ValueError("Row rejected: an ok row needs non-empty metrics_json")
        elif status in ("failed", "skipped", "trimmed") and not str(row["reason_or_traceback"]).strip():
            raise ValueError(f"Row rejected: a {status} row needs a reason")

    def add_row(
        self,
        row: Dict[str, Any],
        predictions: Optional[pd.DataFrame] = None,
        *,
        expected_frame_hash: str,
    ) -> None:
        """Validate and write one job row (and its predictions) atomically.

        Raises
        ------
        ValueError
            Missing column, null, bad JSON, bad status, ok row without predictions,
            or an existing row under the same key.
        FrameHashMismatch
            The row's frame hash differs from `expected_frame_hash` (provider.frame_hash).
        """
        self.validate_row(row)
        if str(row["frame_hash"]) != str(expected_frame_hash):
            raise FrameHashMismatch(
                f"Frame hash mismatch: row frame_hash '{row['frame_hash']}' does not match "
                f"expected '{expected_frame_hash}'"
            )

        status = str(row["status"]).lower()
        key = stored_key(str(row["key"]), status)
        if status == "failed":                        # every failed attempt is kept: the next free name is used
            n, base = 2, key
            while self.contains(key):
                key, n = f"{base}.{n}", n + 1
        elif self.contains(key):
            raise ValueError(f"Row key '{key}' is already stored; stored rows are never overwritten")

        if status == "ok":
            if predictions is None or len(predictions) == 0:
                raise ValueError("An ok row needs its validation predictions")
            preds = predictions.copy()
            if "row_key" not in preds.columns:
                preds["row_key"] = str(row["key"])
            lacking = [c for c in PREDICTION_COLUMNS if c not in preds.columns]
            if lacking:
                raise ValueError(f"Predictions lack column(s): {', '.join(lacking)}")
            pred_path = paths.get_prediction_path(self.contest, str(row["key"]))
            tmp_pred = pred_path.with_name(pred_path.name + ".tmp")
            preds.to_parquet(tmp_pred, index=False, compression=PREDICTION_COMPRESSION)
            os.replace(str(tmp_pred), str(pred_path))

        stored = dict(row)
        stored["key"] = key
        part_path = paths.get_row_part_path(self.contest, key)
        _atomic_write_bytes(part_path, json.dumps(stored, indent=2, default=str).encode("utf-8"))
        self._get_existing_keys().add(key)

    def read_rows(self) -> pd.DataFrame:
        """All stored rows as a DataFrame, read from the row parts without writing anything (the readers of `make status`, the API and the dashboard use this)."""
        return read_rows(self.contest)

    def compact(self) -> pd.DataFrame:
        """Consolidate the atomic row parts into rows.parquet (atomic) and return the table. With a `current`, rows of other code, settings or frames are left out
        (they stay in the row parts); the table then holds an empty set of rows rather than keeping an older file that still lists them."""
        df = self.read_rows()
        if df.empty:
            return df
        if self.current is not None:
            from ew.contest import current as CU
            df = CU.fresh(df, self.current).reset_index(drop=True)
        tmp = self.rows_path.with_name(self.rows_path.name + ".tmp")
        df.to_parquet(tmp, index=False)
        os.replace(str(tmp), str(self.rows_path))
        return df

    def load_rows(self) -> pd.DataFrame:
        """Load all stored rows as a DataFrame (compacting first)."""
        return self.compact()
