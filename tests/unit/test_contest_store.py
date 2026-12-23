"""Unit tests for ResultStore: schema (test j), frame hash (test i), placeholders (test l), atomicity."""

import json

import pytest

from ew.contest.store import REQUIRED_COLUMNS, FrameHashMismatch, ResultStore
from ew.core import paths
from tests.toy.rows import make_predictions, make_row


def _store():
    return ResultStore("toy")


def test_schema_has_the_columns_of_rule_11():
    assert REQUIRED_COLUMNS == [
        "key", "run_id", "contest", "candidate", "family", "params_json", "tier", "stage", "scale",
        "variant_json", "fold", "seed", "n_train", "n_train_cases", "n_valid", "n_valid_cases",
        "metrics_json", "seconds", "peak_mb", "status", "reason_or_traceback", "frame_hash",
        "data_hash", "code_hash", "config_hash", "packages_json", "started", "finished",
    ]


@pytest.mark.parametrize("col", REQUIRED_COLUMNS)
def test_row_missing_any_column_is_refused(col):
    row = make_row()
    del row[col]
    with pytest.raises(ValueError, match="missing column"):
        _store().add_row(row, make_predictions(), expected_frame_hash="fh_valid")
    assert not list(paths.get_rows_parts_dir("toy").glob("*.json"))


def test_null_and_bad_json_and_bad_status_are_refused():
    s = _store()
    r = make_row(); r["seconds"] = None
    with pytest.raises(ValueError, match="null"):
        s.add_row(r, make_predictions(), expected_frame_hash="fh_valid")
    r = make_row(); r["metrics_json"] = "{not json"
    with pytest.raises(ValueError, match="JSON"):
        s.add_row(r, make_predictions(), expected_frame_hash="fh_valid")
    r = make_row(); r["status"] = "weird"
    with pytest.raises(ValueError, match="status"):
        s.add_row(r, make_predictions(), expected_frame_hash="fh_valid")


def test_ok_row_without_predictions_is_refused():
    with pytest.raises(ValueError, match="predictions"):
        _store().add_row(make_row(), None, expected_frame_hash="fh_valid")


def test_row_with_other_frame_hash_is_rejected_and_nothing_written():
    with pytest.raises(FrameHashMismatch):
        _store().add_row(make_row(frame_hash="other"), make_predictions(), expected_frame_hash="fh_valid")
    assert not list(paths.get_rows_parts_dir("toy").glob("*.json"))
    assert not list(paths.get_predictions_dir("toy").glob("*"))


def test_ok_row_writes_predictions_file_named_by_key():
    s = _store()
    s.add_row(make_row(key="abc"), make_predictions("abc"), expected_frame_hash="fh_valid")
    assert paths.get_prediction_path("toy", "abc").is_file()
    assert s.contains("abc")
    df = s.load_rows()
    assert list(df["key"]) == ["abc"]
    assert paths.get_rows_path("toy").is_file()


def test_stored_row_is_never_overwritten():
    s = _store()
    s.add_row(make_row(key="abc"), make_predictions("abc"), expected_frame_hash="fh_valid")
    with pytest.raises(ValueError, match="already stored"):
        s.add_row(make_row(key="abc"), make_predictions("abc"), expected_frame_hash="fh_valid")


@pytest.mark.parametrize("status", ["trimmed", "skipped", "failed"])
def test_trimmed_skipped_failed_rows_are_stored_with_reason(status):
    s = _store()
    s.add_row(make_row(key="j1", status=status), None, expected_frame_hash="fh_valid")
    df = s.load_rows()
    assert list(df["status"]) == [status]
    assert "for a test" in df.iloc[0]["reason_or_traceback"]


def test_placeholder_does_not_block_the_real_job():
    s = _store()
    s.add_row(make_row(key="j1", status="trimmed"), None, expected_frame_hash="fh_valid")
    assert not s.contains("j1")                    # the job itself is still to be run
    s.add_row(make_row(key="j1"), make_predictions("j1"), expected_frame_hash="fh_valid")
    assert sorted(s.load_rows()["status"]) == ["ok", "trimmed"]


def test_failed_row_without_reason_is_refused():
    row = make_row(status="failed")
    row["reason_or_traceback"] = ""
    with pytest.raises(ValueError, match="reason"):
        _store().add_row(row, None, expected_frame_hash="fh_valid")


def test_leftover_temp_file_from_a_kill_is_ignored():
    s = _store()
    (paths.get_rows_parts_dir("toy") / "half.json.tmp").write_text('{"key": "half"')
    s2 = ResultStore("toy")
    assert not s2.contains("half")
    assert s2.load_rows().empty
