"""Unit tests for ew.core.paths."""

from pathlib import Path
from ew.core import paths


def test_paths_construction():
    contest = "toy_contest"
    run_id = "run_20261025_001"
    key = "abcd1234ef56"

    res_dir = paths.get_results_dir(contest)
    assert res_dir.name == contest
    assert res_dir.parent.name == "results"

    assert paths.get_rows_path(contest) == res_dir / "rows.parquet"
    assert paths.get_row_part_path(contest, key) == res_dir / "_rows" / f"{key}.json"
    assert paths.get_winner_path(contest, "full") == res_dir / "winner.json"
    assert paths.get_winner_path(contest, "smoke") == res_dir / "winner_smoke.json"
    assert paths.get_winner_path(contest, "dev") == res_dir / "winner_dev.json"
    assert paths.get_report_path(contest) == res_dir / "report.md"
    assert paths.get_prediction_path(contest, key) == res_dir / "predictions" / f"{key}.parquet"

    assert paths.get_status_path() == paths.get_results_dir() / "_status.json"
    assert paths.get_run_path(run_id) == paths.get_runs_dir() / f"{run_id}.json"
    assert paths.get_lock_path() == paths.get_results_dir() / "_runner.lock"

