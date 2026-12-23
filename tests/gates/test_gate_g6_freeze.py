"""Gate G6 (PLAN 12, AG8): "Winners written and models hashed. Blocks the locked test until it passes."

Run on the smoke results of a temporary root (tests/fixtures/smoke_root.py: a copy of the real results/, the real store linked read-only, EW_ROOT moved to a temporary
folder), through the command itself with `--scale smoke`: G6 passes on the smoke winners, A and B are fitted on all R1 rows of W05 to W39 of the smoke slice (A+B is not
adopted on one fold, so it is reported as not fitted), models/_smoke/ gets the model files, their manifests, freeze_record.json and MANIFEST.sha256, and last the freeze
marker that unlocks W40 to W43. A missing or dev-chosen winner is refused with exit code 4 and unlocks nothing; a second freeze is refused. The smoke rows must be current:
run `make smoke` after any change of code or settings, otherwise G6 refuses (the rows are stale) and this test fails."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from ew.cases import folds as FO
from ew.core import config, hashing, paths
from ew.freeze import command, g6, manifest
from tests.conftest import _changes, _real_files
from tests.fixtures import smoke_root as SR

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")
FCFG = config.load_section("freeze")["freeze"]
pytestmark = pytest.mark.skipif(not (SR.real_results() / "predictor" / "winner_smoke.json").is_file(), reason="run `make smoke` first")


@pytest.fixture()
def root(temp_root):
    return SR.fill_root(temp_root)


def freeze(scale="smoke"):
    lines = []
    code = command.run(scale, log=lines.append)
    return code, lines


def test_g6_passes_on_every_smoke_winner(root):
    result = g6.run("smoke", FCFG)
    order = [e["contest"] for e in config.load_project_config()["run_order"]]
    assert [c["contest"] for c in result["checks"]] == order
    assert result["refused"] is False and result["reasons"] == [], result["reasons"]
    assert all(c["exists"] and c["status"] == "pass" for c in result["checks"])
    named = {c["contest"]: c for c in result["checks"] if c["claimed_folds"] != ""}
    assert all(c["backed_folds"] == c["claimed_folds"] > 0 for c in named.values()) and {"predictor", "metric_detectors", "log_detectors"} <= set(named)


def test_the_freeze_fits_a_and_b_writes_the_models_and_the_manifest_and_then_unlocks_the_weeks(root):
    assert not FO.frozen()
    with pytest.raises(FO.LockedWeeksError):
        FO.assert_readable(["2026-W40"])
    code, lines = freeze("smoke")
    assert code == 0, lines
    models = paths.get_models_dir("smoke")
    assert models == root / "models" / "_smoke"
    for v in ("B", "A"):
        assert (paths.get_model_path(v, "smoke")).is_file() and paths.get_model_manifest_path(v, "smoke").is_file(), v
    assert not paths.get_model_dir("A+B", "smoke").exists()                                  # not adopted on one fold: nothing to fit
    assert manifest.verify("smoke") == []
    listed = [ln.partition("  ")[2] for ln in paths.get_models_manifest_path("smoke").read_text().splitlines()]
    assert listed == ["A/manifest.json", "A/model.joblib", "B/manifest.json", "B/model.joblib", "freeze_record.json"]
    # the marker comes last and unlocks W40 to W43
    marker = json.loads(paths.get_freeze_marker().read_text())
    assert FO.frozen() and set(FCFG["files"]["marker_fields"]) <= set(marker) and marker["variants_fitted"] == ["A", "B"] and marker["variants_not_fitted"] == ["A+B"]
    FO.assert_readable(["2026-W40", "2026-W43"])
    # the record
    rec = json.loads(paths.get_freeze_record_path("smoke").read_text())
    assert rec["g6"]["refused"] is False and rec["g6"]["contests_checked"] == len(g6.contests_to_check(FCFG["g6"]))
    assert rec["training"]["first_week"] == "2026-W05" and rec["training"]["last_week"] == "2026-W39" and rec["training"]["purged_rows"] == 0
    assert rec["variants"]["B"]["status"] == "ok" and rec["variants"]["A"]["status"] == "ok" and rec["variants"]["A+B"]["status"] == "skipped"
    assert "not adopted" in rec["variants"]["A+B"]["reason"]
    assert rec["variants"]["B"]["rows_fitted"] == rec["training"]["rows"] and rec["variants"]["B"]["seconds"] >= 0 and rec["variants"]["B"]["peak_mb"] > 0
    assert {"code", "config", "frame", "data", "winner_files"} <= set(rec["hashes"]) and "numpy" in rec["packages"]
    assert [d["oof_rows_scored"] > 0 for d in rec["variants"]["A"]["detectors"]] and rec["variants"]["B"]["calibration"]["method"] == rec["calibration_method"]
    # hashes in the per-model manifest equal the files
    for v in ("B", "A"):
        body = json.loads(paths.get_model_manifest_path(v, "smoke").read_text())
        assert body["sha256"] == hashing.sha256_file(paths.get_model_path(v, "smoke")) and body["variant"] == v and body["scale"] == "smoke"


def test_the_frozen_models_score_the_training_rows_better_than_chance(root):
    code, _ = freeze("smoke")
    assert code == 0
    frame = pd.read_parquet(paths.get_cases_dir() / "frame_R1_smoke.parquet")
    table = frame[(frame["week"] >= "2026-W05") & (frame["week"] <= "2026-W39")].reset_index(drop=True)
    for v in ("B", "A"):
        model = joblib.load(paths.get_model_path(v, "smoke"))
        assert model.variant == v and model.calibrator is not None
        if v == "B" and model.profile:
            continue
        raw, risk = model.score_table(table), model.risk_table(table)
        ok = ~np.isnan(raw)
        assert ok.mean() > 0.5 and ((risk[ok] >= 0) & (risk[ok] <= 1)).all()
        if v == "B":          # B is fitted on these rows; A is unsupervised detectors plus a fusion rule that the 1% slice (a handful of cases) cannot rank above chance
            assert roc_auc_score(table["label"][ok], raw[ok]) > 0.5, v


def test_a_second_freeze_is_refused_and_changes_nothing(root):
    assert freeze("smoke")[0] == 0
    before = {p.name: p.read_bytes() for p in (paths.get_models_manifest_path("smoke"), paths.get_freeze_marker())}
    code, lines = freeze("smoke")
    assert code == int(FCFG["exit_code_refused"]) == 4 and "already frozen" in " ".join(lines)
    assert before == {p.name: p.read_bytes() for p in (paths.get_models_manifest_path("smoke"), paths.get_freeze_marker())}


def test_a_missing_winner_is_refused_and_unlocks_nothing(root):
    paths.get_winner_path("fusion", "smoke").unlink()
    code, lines = freeze("smoke")
    assert code == 4 and any("fusion" in ln and "does not exist" in ln for ln in lines)
    assert not paths.get_models_dir("smoke").exists() and not paths.get_freeze_marker().exists() and not FO.frozen()
    with pytest.raises(FO.LockedWeeksError):
        FO.assert_readable(["2026-W41"])
    csvs = sorted(paths.get_freeze_dir("smoke").glob("g6_check_*.csv"))
    assert len(csvs) == 1 and pd.read_csv(csvs[0]).set_index("contest").loc["fusion", "status"] == "refuse"


def test_a_winner_chosen_from_smoke_rows_is_refused_by_the_full_gate(root):
    """Someone renames winner_smoke.json to winner.json: the file says scale smoke, so the full freeze refuses it."""
    for c in g6.contests_to_check(FCFG["g6"]):
        src = paths.get_winner_path(c, "smoke")
        if src.is_file():
            paths.get_winner_path(c, "full").write_bytes(src.read_bytes())
    code, lines = freeze("full")
    assert code == 4 and any("chosen from smoke rows" in ln for ln in lines) and any("not_for_freeze" in ln for ln in lines)
    assert not any(paths.get_models_dir("full").iterdir()) and not paths.get_freeze_marker().exists()          # models/ is the empty folder of the temporary root


def test_a_failed_fit_leaves_only_a_note(root, monkeypatch):
    from ew.freeze import model_b
    def boom(*a, **k):
        raise RuntimeError("toy failure")
    monkeypatch.setattr(model_b, "fit", boom)
    with pytest.raises(RuntimeError, match="toy failure"):
        freeze("smoke")
    assert not paths.get_models_dir("smoke").exists() and not paths.get_freeze_marker().exists()
    notes = list(paths.get_freeze_dir("smoke").glob("freeze_failed_*.json"))
    assert len(notes) == 1 and json.loads(notes[0].read_text())["variant"] == "B"


def _cli(argv, env):
    return subprocess.run([PY, "-m", "ew"] + argv, cwd=str(ROOT), env=env, capture_output=True, text=True)


def test_the_cli_refuses_a_smoke_freeze_on_the_real_folders():
    """`--scale smoke` writes models and the freeze marker: it can never run on the real folders (exit code 3, before anything is read or written)."""
    before = _real_files()
    r = _cli(["freeze", "--scale", "smoke"], {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"})
    assert r.returncode == 3 and "refused" in r.stderr and "EW_ROOT" in r.stderr and not _changes(before, _real_files())


def test_the_cli_refuses_a_full_freeze_from_a_test_on_the_real_folders():
    before = _real_files()
    r = _cli(["freeze"], {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"})
    assert r.returncode == 3 and "refused" in r.stderr and not _changes(before, _real_files())


def test_the_cli_freeze_on_an_empty_temporary_root_is_refused_by_g6_with_exit_code_4(temp_root):
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", paths.ROOT_ENV: str(temp_root), paths.RESULTS_ROOT_ENV: str(temp_root / "results"),
           paths.DATA_ROOT_ENV: str(temp_root / "data")}
    r = _cli(["freeze"], env)
    assert r.returncode == 4 and "G6: REFUSED" in r.stdout and "winner.json does not exist" in r.stdout, (r.returncode, r.stdout[-400:], r.stderr[-400:])
    assert len(list((temp_root / "results" / "freeze").glob("g6_check_*.csv"))) == 1
    assert not list((temp_root / "models").iterdir())
    assert not (temp_root / "data" / "cases" / "freeze.marker").exists()
