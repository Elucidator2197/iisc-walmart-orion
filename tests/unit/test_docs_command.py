"""Tests of `python -m ew docs` (AG8): the command writes STUDIES.md and DATA_CATALOG.md on a temporary root (never on the real folders: those refusals are in
test_real_folders_refused.py), prints a summary of counts, exits 0 when nothing is wrong and 1 when a study is unreadable, a check fails or configs/studies.yaml has a problem,
and writes a smoke or dev scale into docs/_<scale>/."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from ew.core import paths
from ew.report import docs_command as CMD
from ew.report import docs_studies as DS

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")


def put_store(root):
    path = root / "data" / "store" / "fleet" / "pcs.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.table({"pc_key": ["k1", "k2"], "model": ["m1", None]}), path)


def write_winner(contest, body, scale):
    path = paths.get_winner_path(contest, scale)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body), encoding="utf-8")


def test_a_full_run_on_a_temporary_root_writes_both_documents_and_exits_zero(temp_root, capsys):
    put_store(temp_root)
    assert CMD.run("full") == 0
    out = capsys.readouterr().out
    n = len(DS.settings()["studies"])
    assert f"docs scale=full: studies {n} (read 0, not run {n}, unreadable 0)" in out
    assert "data catalog: 1 tables, 2 columns, 1 files read, 0 locked-week file(s) not opened" in out and "checks: passed" in out
    for p in (paths.get_studies_doc_path("full"), paths.get_studies_keys_path("full"), paths.get_studies_index_path("full"), paths.get_data_catalog_path(),
              paths.get_data_catalog_tables_path(), paths.get_data_catalog_columns_path()):
        assert p.is_file() and str(p).startswith(str(temp_root)), p


def test_the_summary_counts_are_those_of_the_saved_files(temp_root):
    put_store(temp_root)
    out = CMD.build("full")
    assert out.ok and out.studies["studies"] == len(DS.settings()["studies"]) and out.studies["not_run"] == out.studies["studies"]
    assert out.catalog == {"tables": 1, "columns": 2, "files": 1, "locked_not_opened": 0, "changed": True}
    lines = CMD.summary(out)
    assert lines[0].startswith("docs scale=full: studies ") and f"{out.studies['numbers']} numbers recorded" in lines[0]
    assert lines[1] == "data catalog: 1 tables, 2 columns, 1 files read, 0 locked-week file(s) not opened" and lines[2] == "checks: passed"


def test_an_unreadable_winner_file_makes_the_command_exit_one_and_is_named(temp_root, capsys):
    put_store(temp_root)
    write_winner("predictor", {"unexpected": 1}, "full")
    assert CMD.run("full") == 1
    out = capsys.readouterr().out
    assert "unreadable 1" in out and "study predictor is unreadable" in out and "checks: " in out and "passed" not in out.split("checks:")[1]


def test_a_smoke_run_writes_into_the_smoke_folder_and_reads_the_smoke_winner(temp_root):
    put_store(temp_root)
    write_winner("fusion", {"best_fusion_all_rows": {"setting": {"inputs": "top1", "method": "average"},
                                                     "all_rows": {"mean_auc": 0.8, "mean_best_single_auc": 0.8, "gain": 0.0, "better_folds": 0, "folds": 1, "passed": False}},
                            "passed_all_rows": False, "rule": {"min_gain": 0.02, "folds_better": 3}, "note": "n"}, "smoke")
    assert CMD.run("smoke") == 0
    assert (temp_root / "docs" / "_smoke" / "STUDIES.md").is_file() and not (temp_root / "docs" / "STUDIES.md").exists()
    assert "winner_smoke.json" in (temp_root / "docs" / "_smoke" / "STUDIES.md").read_text(encoding="utf-8")
    assert paths.get_data_catalog_path().is_file()                                  # the catalog is of the store and has no scale


def test_a_missing_store_is_a_problem_at_the_full_scale_only(temp_root):
    full = CMD.build("full")
    assert not full.ok and full.catalog is None and any("DATA_CATALOG: there is no store to catalogue" in p for p in full.problems)
    smoke = CMD.build("smoke")
    assert smoke.ok and smoke.catalog is None
    assert "data catalog: not written (no store)" in CMD.summary(smoke)


def test_a_problem_of_configs_studies_refuses_before_anything_is_written(temp_root, monkeypatch, capsys):
    monkeypatch.setattr(DS, "problems", lambda cfg=None: ["gap is in run_order but has no entry in configs/studies.yaml"])
    assert CMD.run("full") == 1
    out = capsys.readouterr().out
    assert "docs refused: configs/studies.yaml has 1 problem(s)" in out and "gap is in run_order" in out
    assert not paths.get_studies_doc_path("full").exists() and not paths.get_data_catalog_path().exists()


def test_a_second_run_changes_nothing(temp_root):
    put_store(temp_root)
    assert CMD.build("full").studies["changed"] is True
    again = CMD.build("full")
    assert again.ok and again.studies["changed"] is False and again.catalog["changed"] is False


def test_the_cli_runs_on_a_temporary_root_and_prints_the_summary(temp_root):
    """A child process with EW_ROOT (the guard lets it start) writes only under the temporary root."""
    put_store(temp_root)
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", paths.ROOT_ENV: str(temp_root), paths.RESULTS_ROOT_ENV: str(temp_root / "results"), paths.DATA_ROOT_ENV: str(temp_root / "data")}
    r = subprocess.run([PY, "-m", "ew", "docs", "--scale", "smoke"], cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
    assert r.stdout.startswith("docs scale=smoke: studies ") and "data catalog: 1 tables, 2 columns" in r.stdout and "checks: passed" in r.stdout
    assert (temp_root / "docs" / "_smoke" / "STUDIES.md").is_file() and (temp_root / "docs" / "DATA_CATALOG.md").is_file()


def test_the_help_of_the_cli_names_the_docs_command():
    r = subprocess.run([PY, "-m", "ew", "docs", "--help"], cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
    assert r.returncode == 0 and "--scale" in r.stdout and "full,dev,smoke" in r.stdout.replace("{", "").replace("}", "").replace(" ", "")
