"""Unit tests for ResultStore schema, frame hash validation, and prediction storage."""

import json
from pathlib import Path
import pandas as pd
import pytest

from ew.contest.store import REQUIRED_COLUMNS, ResultStore
from ew.core import paths
from tests.toy_helper import ToyDataProvider, ToyLRCandidate


def _make_valid_row(key: str = "k1", status: str = "ok", frame_hash: str = "fh_valid") -> dict:
    row = {}
    for col in REQUIRED_COLUMNS:
        row[col] = "test_val"

    row.update({
        "key": key,
        "run_id": "run_001",
        "contest": "toy_store_test",
        "candidate": "toy_lr",
        "family": "linear",
        "params_json": json.dumps({"C": 0.1, "solver": "lbfgs", "tol": 0.0001}),
        "tier": 1,
        "stage": 1,
        "scale": "smoke",
        "variant_json": "{}",
        "fold": "W36",
        "seed": 0,
        "n_train": 100,
        "n_train_cases": 10,
        "n_valid": 50,
        "n_valid_cases": 5,
        "metrics_json": json.dumps({"roc_auc": 0.75}),
        "seconds": 0.12,
        "peak_mb": 15.0,
        "status": status,
        "reason_or_traceback": "",
        "frame_hash": frame_hash,
        "data_hash": "dh_valid",
        "code_hash": "ch_valid",
        "config_hash": "cfg_valid",
        "packages_json": "{}",
        "started": "2026-10-25T12:00:00",
        "finished": "2026-10-25T12:00:01",
    })
    return row


def test_row_schema_missing_column(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: tmp_path / (c or ""))
    store = ResultStore("test_schema")

    valid_row = _make_valid_row()
    # Delete one required column
    del valid_row["metrics_json"]

    with pytest.raises(ValueError, match="missing column"):
        store.add_row(valid_row)


def test_row_frame_hash_mismatch_rejected(tmp_path, monkeypatch):
    """i. A row with another frame hash is rejected."""
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: tmp_path / (c or ""))
    store = ResultStore("test_frame_hash")

    row = _make_valid_row(frame_hash="hash_a")
    with pytest.raises(ValueError, match="Frame hash mismatch"):
        store.add_row(row, expected_frame_hash="hash_b")


def test_job_trimmed_or_skipped_stored_with_reason(tmp_path, monkeypatch):
    """l. A job removed by a trim or a missing package is stored as a row with status
    trimmed or skipped and the reason, never dropped."""
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: tmp_path / (c or ""))
    store = ResultStore("test_trim")

    trimmed_row = _make_valid_row(key="trim_key", status="trimmed")
    trimmed_row["reason_or_traceback"] = "Trimmed due to time budget (window of 180 days)"
    store.add_row(trimmed_row)

    skipped_row = _make_valid_row(key="skip_key", status="skipped")
    skipped_row["reason_or_traceback"] = "Skipped: missing package 'shap'"
    store.add_row(skipped_row)

    df = store.load_rows()
    assert len(df) == 2
    assert "trimmed" in df["status"].values
    assert "skipped" in df["status"].values
    assert "Trimmed due to time budget" in df[df["status"] == "trimmed"]["reason_or_traceback"].iloc[0]


def test_validation_predictions_saved_and_sklearn_defaults(tmp_path, monkeypatch):
    """j & k. Test that validation predictions of every job are saved under
    results/<contest>/predictions/<key>.parquet with row key, PC key, ref day, label, score,
    and that params_json holds library defaults of a scikit-learn model."""
    monkeypatch.setattr(paths, "get_results_dir", lambda c=None: tmp_path / (c or ""))
    store = ResultStore("test_preds")

    # Fit a ToyLRCandidate with minimal grid param {C: 0.1}
    provider = ToyDataProvider()
    train_df, valid_df = provider.get("smoke", "W36")
    cand = ToyLRCandidate()
    grid_params = {"C": 0.1}

    preds_df, metrics, resolved_params = cand.fit_score(train_df, valid_df, grid_params, seed=42)

    # Check that resolved_params has scikit-learn defaults that were NOT in the grid
    assert "penalty" in resolved_params
    assert "tol" in resolved_params
    assert "fit_intercept" in resolved_params

    row = _make_valid_row(key="pred_job_1", frame_hash=provider.frame_hash("smoke"))
    row["params_json"] = json.dumps(resolved_params)
    row["metrics_json"] = json.dumps(metrics)

    store.add_row(row, predictions=preds_df, expected_frame_hash=provider.frame_hash("smoke"))

    pred_file = paths.get_prediction_path("test_preds", "pred_job_1")
    assert pred_file.is_file(), f"Prediction file missing: {pred_file}"

    saved_preds = pd.read_parquet(pred_file)
    for col in ["pc_key", "ref_day", "label", "score"]:
        assert col in saved_preds.columns, f"Missing prediction column {col}"
    assert len(saved_preds) == len(valid_df)

