"""`python -m ew score-locked` on a temporary root with a synthetic store through W43 and toy frozen models (scale dev; nothing real is read or written): each set is scored
once, a second call is refused, the models are checked against their manifest before anything is read, a failure before the marker burns nothing, a failure after it leaves
a failed row, and the generated text says that the v6 model was scored on these weeks on 23 Oct."""

from __future__ import annotations

import getpass
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from ew.cases import locked as LK
from ew.contest import results
from ew.contest.store import read_rows
from ew.core import config, paths
from ew.freeze import locked_command as LC
from ew.freeze import manifest
from ew.serving import frozen
from tests.conftest import _changes, _real_files
from tests.fixtures.locked_root import SCALE, info, locked_template, root  # noqa: F401  (fixtures)

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")
LCFG = config.load_section("freeze")["locked"]
STORE = paths.get_locked_store_name(SCALE)


def run():
    lines = []
    return LC.run(SCALE, log=lines.append), lines


def snapshot(base: Path):
    return {str(p.relative_to(base)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(base.rglob("*")) if p.is_file()} if base.is_dir() else {}


@pytest.fixture(scope="module")
def scored_template(locked_template, tmp_path_factory):
    """A copy of the filled template on which the command ran once (the state after the first call)."""
    template = tmp_path_factory.mktemp("scored") / "root"
    shutil.copytree(locked_template[0], template)
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.ROOT_ENV, str(template))
    mp.setenv(paths.RESULTS_ROOT_ENV, str(template / "results"))
    mp.setenv(paths.DATA_ROOT_ENV, str(template / "data"))
    lines = []
    try:
        code = LC.run(SCALE, log=lines.append)
    finally:
        mp.undo()
    return template, code, lines


@pytest.fixture()
def scored(temp_root, scored_template):
    shutil.copytree(scored_template[0], temp_root, dirs_exist_ok=True)
    return temp_root, scored_template[1], scored_template[2]


# ---------------------------------------------------------------------------------------------------- refusals before anything is read
def test_a_call_before_the_freeze_is_refused_and_nothing_is_read_or_written(root):
    paths.get_freeze_marker().unlink()
    code, lines = run()
    assert code == 4 and any("not frozen" in ln for ln in lines)
    assert not paths.get_locked_dir(SCALE).exists() and not paths.get_locked_frame_path("test", SCALE).exists() and not paths.get_locked_marker("test", SCALE).exists()


def test_a_model_changed_after_the_freeze_is_refused_before_the_rows_are_built(root, monkeypatch):
    with paths.get_model_path("B", SCALE).open("ab") as fh:
        fh.write(b"x")
    called = []
    monkeypatch.setattr(LK, "build", lambda *a, **k: called.append(1))
    code, lines = run()
    assert code == 4 and any("B/model.joblib does not match its hash" in ln for ln in lines) and not called
    assert not paths.get_locked_marker("test", SCALE).exists() and not paths.get_locked_frame_path("test", SCALE).exists()


def test_a_changed_freeze_record_is_refused_too(root):
    p = paths.get_freeze_record_path(SCALE)
    p.write_text(p.read_text() + " ")
    code, lines = run()
    assert code == 4 and any("freeze_record.json does not match its hash" in ln for ln in lines)


def rewrite_record(**changes):
    """A record that differs from the one the freeze wrote, with a manifest that matches it (what a different freeze would have left)."""
    p = paths.get_freeze_record_path(SCALE)
    body = json.loads(p.read_text())
    body.update(changes)
    p.write_text(json.dumps(body))
    paths.get_models_manifest_path(SCALE).unlink()
    manifest.write_models_manifest(SCALE)


def test_a_freeze_of_another_scale_or_without_gate_g6_or_without_a_model_is_refused(root):
    rewrite_record(scale="smoke")
    assert any("frozen at scale smoke, not at scale dev" in r for r in LC.refusals(SCALE))
    rewrite_record(scale=SCALE, g6={"refused": True})
    assert any("gate G6 passed" in r for r in LC.refusals(SCALE))
    rewrite_record(g6={"refused": False}, variants={"B": {"status": "failed"}})
    assert any("no model was fitted" in r for r in LC.refusals(SCALE))


def test_a_missing_record_is_refused(root):
    paths.get_freeze_record_path(SCALE).unlink()
    assert any("freeze_record.json" in r for r in LC.refusals(SCALE))


# ---------------------------------------------------------------------------------------------------- the first call
def test_the_first_call_scores_both_sets_and_marks_them(scored):
    _, code, lines = scored
    assert code == 0, lines
    for which in ("test", "live"):
        m = json.loads(paths.get_locked_marker(which, SCALE).read_text())
        assert m["set"] == which and m["weeks"] == LCFG[which]["weeks"] and m["state"] == "started" and m["rows"] > 100 and len(m["models_manifest_sha256"]) == 64
        assert paths.get_locked_frame_path(which, SCALE).is_file() and paths.get_locked_counts_path(which, SCALE).is_file()
        s = json.loads(paths.get_locked_file(f"summary_{which}.json", SCALE).read_text())
        assert s["state"] == "finished" and s["failed_models"] == 0 and s["counted_rows_of_set"] == 2 and s["models_scored"] == ["A", "B"]


def test_one_row_per_model_and_set_with_the_full_schema(scored):
    rows = read_rows(STORE)
    assert len(rows) == 6 and set(rows["contest"]) == {"locked_test"} and set(rows["scale"]) == {SCALE} and set(rows["seed"]) == {0}
    for which, stage in (("test", 1), ("live", 2)):
        mine = rows[rows["fold"] == "+".join(LCFG[which]["weeks"])].set_index("candidate")
        assert set(mine.index) == {"A", "A+B", "B"} and set(mine["stage"]) == {stage}
        assert mine.loc["B", "status"] == "ok" and mine.loc["A", "status"] == "ok" and mine.loc["A+B", "status"] == "skipped"
        assert "not fitted at the freeze: not adopted: toy" in mine.loc["A+B", "reason_or_traceback"]
        for c in ("frame_hash", "data_hash", "code_hash", "config_hash"):
            assert mine[c].str.len().eq(64).all(), c
        assert json.loads(mine.loc["B", "packages_json"])["numpy"] and mine.loc["B", "seconds"] >= 0 and mine.loc["B", "peak_mb"] > 0
        assert json.loads(mine.loc["B", "variant_json"]) == {"set": which} and json.loads(mine.loc["B", "params_json"])["resolved"]["calibration"] == "platt"
        assert mine.loc["B", "n_train"] == 400 and mine.loc["B", "n_valid"] > 0 and 0 < mine.loc["B", "n_valid_cases"] < mine.loc["B", "n_valid"]


def test_every_measure_of_a_validation_fold_is_in_the_row_with_the_extra_blocks(scored):
    rows = read_rows(STORE)
    r = rows[(rows["candidate"] == "B") & (rows["fold"] == "+".join(LCFG["test"]["weeks"]))].iloc[0]
    m = json.loads(r.metrics_json)
    for k in ("roc_auc", "pr_auc", "confusion_matrix", "threshold", "tier_high", "tier_elevated", "recall_at_50", "precision_at_50", "false_alarms_per_1000_pc_days_list",
              "fleet_precision_top_share", "rows_scored", "rows_missing", "per_week", "seen", "unseen", "calibrated", "known_problem"):
        assert k in m, k
    assert set(m["per_week"]) == set(LCFG["test"]["weeks"]) and m["seen"]["rows"] + m["unseen"]["rows"] == m["rows_scored"] and 0 <= m["calibrated"]["brier"] <= 1
    assert sum(w["rows"] for w in m["per_week"].values()) == m["rows_scored"]


def test_the_predictions_of_each_ok_row_are_saved_and_the_measure_follows_from_them(scored):
    rows = read_rows(STORE)
    for r in rows[rows["status"] == "ok"].itertuples():
        p = pd.read_parquet(paths.get_prediction_path(STORE, r.key))
        assert len(p) == int(json.loads(r.metrics_json)["rows_scored"]) + int(json.loads(r.metrics_json)["rows_missing"]) and {"pc_key", "ref_day", "label", "score", "risk"} <= set(p.columns)
        ok = p["score"].notna()
        assert abs(roc_auc_score(p["label"][ok], p["score"][ok]) - json.loads(r.metrics_json)["roc_auc"]) < 1e-9
        assert ((p["risk"][ok] >= 0) & (p["risk"][ok] <= 1)).all()


def test_the_saved_predictions_are_what_the_frozen_model_gives_on_the_saved_rows(scored):
    rows = read_rows(STORE)
    r = rows[(rows["candidate"] == "B") & (rows["fold"] == "+".join(LCFG["live"]["weeks"]))].iloc[0]
    p = pd.read_parquet(paths.get_prediction_path(STORE, r["key"]))
    table = pd.read_parquet(paths.get_locked_frame_path("live", SCALE))
    model = joblib.load(paths.get_model_path("B", SCALE))
    np.testing.assert_allclose(p["score"].to_numpy(), model.score_table(table), rtol=1e-9)
    assert list(p["pc_key"]) == list(table["pc_key"])


def test_the_fusion_scores_rows_by_its_log_detector_from_the_weeks_after_w39(scored):
    """A reads the event files of W40 to W43 for these rows: its scores differ from what a model limited to W39 would say (that one declares the rows missing)."""
    rows = read_rows(STORE)
    r = rows[(rows["candidate"] == "A") & (rows["fold"] == "+".join(LCFG["live"]["weeks"]))].iloc[0]
    m = json.loads(r.metrics_json)
    p = pd.read_parquet(paths.get_prediction_path(STORE, r["key"]))
    table = pd.read_parquet(paths.get_locked_frame_path("live", SCALE))
    model = joblib.load(paths.get_model_path("A", SCALE))
    assert m["rows_scored"] == len(table) and p["score"].notna().all()                          # the metric detector scores every row; the average skips a missing log score
    log = model.detectors[1].score(table)                                                         # the stand-in for what the model did: default reading (W39)
    assert np.isnan(log).all()                                                                    # no event day of the window lies before W40 for a live row
    model.reading_through("2026-W43")
    log2 = model.detectors[1].score(table)
    assert np.isfinite(log2).sum() > 0.5 * len(table) and set(np.unique(log2[np.isfinite(log2)])) <= {0.0, 1.0}


def test_locked_rows_count_whatever_the_code_is_later(scored):
    counted = results.counted_rows(STORE, SCALE, hashes=False)
    assert len(counted) == 4 and set(counted["status"]) == {"ok"} and set(counted["candidate"]) == {"A", "B"}
    assert len(results.all_rows(STORE)) == 6


def test_the_generated_text_states_that_the_v6_model_was_scored_on_these_weeks_on_23_oct(scored):
    for which in ("test", "live"):
        text = paths.get_locked_file(f"report_{which}.md", SCALE).read_text()
        assert "The v6 model was scored on these weeks once, on 23 Oct 2026" in text and "not untouched" in text and "second call" in text
        assert ", ".join(LCFG[which]["weeks"]) in text and "skipped" in text and "not fitted at the freeze: not adopted: toy" in text
    rows = read_rows(STORE)
    r = rows[(rows["candidate"] == "B") & (rows["fold"] == "+".join(LCFG["test"]["weeks"]))].iloc[0]
    text = paths.get_locked_file("report_test.md", SCALE).read_text()
    assert f"{json.loads(r.metrics_json)['roc_auc']:.4f}" in text and "## By week" in text and "## Counts behind the rows" in text           # numbers come from the rows
    assert "23 Oct 2026" in json.loads(paths.get_locked_marker("test", SCALE).read_text())["statement"]


def test_the_log_of_the_first_call_ends_with_the_statement(scored):
    _, _, lines = scored
    assert any("scored on these weeks once, on 23 Oct 2026" in ln for ln in lines) and any("B: ok" in ln for ln in lines) and any("A+B: skipped" in ln for ln in lines)


def test_no_saved_text_holds_the_login_name_or_a_ticket_number(scored):
    base = paths.get_locked_dir(SCALE)
    user = getpass.getuser()
    for p in base.rglob("*"):
        if p.is_file() and p.suffix in (".json", ".md", ".csv", ".marker"):
            text = p.read_text()
            assert user not in text, p.name
    assert "INC0" not in paths.get_locked_file("report_test.md", SCALE).read_text()


# ---------------------------------------------------------------------------------------------------- the second call
def test_a_second_call_is_refused_and_changes_nothing(scored):
    base = paths.get_locked_dir(SCALE)
    before = snapshot(base), snapshot(paths.get_cases_dir())
    code, lines = run()
    assert code == 4 and sum("already scored once" in ln for ln in lines) == 2 and any("a second call is refused" in ln for ln in lines)
    assert (snapshot(base), snapshot(paths.get_cases_dir())) == before


def test_a_set_with_a_marker_is_never_redone_the_other_is_scored(root):
    paths.get_locked_dir(SCALE).mkdir(parents=True)
    paths.get_locked_marker("live", SCALE).write_text("{}")
    code, lines = run()
    assert code == 0 and any("live check" in ln and "already scored once" in ln for ln in lines)
    rows = read_rows(STORE)
    assert set(rows["fold"]) == {"+".join(LCFG["test"]["weeks"])} and len(rows) == 3
    assert paths.get_locked_marker("test", SCALE).is_file() and not paths.get_locked_frame_path("live", SCALE).exists()


def test_a_call_that_loses_the_race_for_the_marker_scores_nothing_of_that_set(root, monkeypatch):
    real = manifest.atomic_write_new

    def racy(target, data):
        if Path(target).name == "scored_test.marker":
            raise FileExistsError("another call was first")
        real(target, data)
    monkeypatch.setattr(manifest, "atomic_write_new", racy)
    code, lines = run()
    assert code == 0 and any("another call marked this set first" in ln for ln in lines)
    assert set(read_rows(STORE)["fold"]) == {"+".join(LCFG["live"]["weeks"])} and not paths.get_locked_frame_path("test", SCALE).exists()


# ---------------------------------------------------------------------------------------------------- failures
def test_a_failure_while_building_the_rows_leaves_a_note_and_no_marker_and_the_next_call_works(root, monkeypatch):
    real = LK.build
    monkeypatch.setattr(LK, "build", lambda *a, **k: (_ for _ in ()).throw(ValueError("toy build failure")))
    with pytest.raises(ValueError, match="toy build failure"):
        run()
    notes = sorted(paths.get_locked_dir(SCALE).glob("failed_test_*.json"))
    assert len(notes) == 1 and "toy build failure" in json.loads(notes[0].read_text())["error"] and json.loads(notes[0].read_text())["marker_written"] is False
    assert not paths.get_locked_marker("test", SCALE).exists() and not paths.get_locked_frame_path("test", SCALE).exists() and not read_rows(STORE).shape[0]
    monkeypatch.setattr(LK, "build", real)
    code, _ = run()
    assert code == 0 and len(read_rows(STORE)) == 6


def test_a_model_lacking_a_column_of_the_rows_stops_before_the_marker(root, monkeypatch):
    real = joblib.load

    def load(path):
        m = real(path)
        if isinstance(m, frozen.FrozenRisk):
            m.columns = m.columns + ["not_a_column"]
        return m
    monkeypatch.setattr(LC.joblib, "load", load)
    with pytest.raises(ValueError, match="lack column"):
        run()
    assert not paths.get_locked_marker("test", SCALE).exists() and len(list(paths.get_locked_dir(SCALE).glob("failed_test_*.json"))) == 1


def test_a_model_that_fails_while_scoring_leaves_a_failed_row_the_others_are_scored_and_the_marker_stays(root, monkeypatch):
    def boom(self, table):
        raise RuntimeError("toy scoring failure")
    monkeypatch.setattr(frozen.FrozenRisk, "score_table", boom)
    code, lines = run()
    assert code == 1
    rows = read_rows(STORE)
    failed = rows[rows["status"] == "failed"]
    assert set(failed["candidate"]) == {"B"} and len(failed) == 2 and all("toy scoring failure" in t for t in failed["reason_or_traceback"])
    assert all(getpass.getuser() not in t for t in failed["reason_or_traceback"])
    assert set(rows[rows["status"] == "ok"]["candidate"]) == {"A"} and paths.get_locked_marker("test", SCALE).is_file() and paths.get_locked_marker("live", SCALE).is_file()
    assert run()[0] == 4                                                                           # whatever happened, a second call is refused


def test_a_model_that_scores_no_row_is_a_failed_row_with_its_reason(root, monkeypatch):
    monkeypatch.setattr(frozen.FrozenRisk, "score_table", lambda self, table: np.full(len(table), np.nan))
    code, _ = run()
    rows = read_rows(STORE)
    assert code == 1 and set(rows[rows["status"] == "failed"]["candidate"]) == {"B"} and any("no row of the set has a score" in t for t in rows["reason_or_traceback"])


# ---------------------------------------------------------------------------------------------------- the command line
def cli(argv, env):
    return subprocess.run([PY, "-m", "ew"] + argv, cwd=str(ROOT), env=env, capture_output=True, text=True)


def test_the_cli_refuses_a_scoring_on_the_real_folders_from_a_test():
    before = _real_files()
    for argv in (["score-locked"], ["score-locked", "--scale", "dev"], ["score-locked", "--scale", "smoke"]):
        r = cli(argv, {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"})
        assert r.returncode == 3 and "refused" in r.stderr, (argv, r.returncode, r.stderr[-300:])
    assert not _changes(before, _real_files())


def test_the_cli_on_an_empty_temporary_root_is_refused_because_nothing_is_frozen(temp_root):
    env = {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", paths.ROOT_ENV: str(temp_root), paths.RESULTS_ROOT_ENV: str(temp_root / "results"), paths.DATA_ROOT_ENV: str(temp_root / "data")}
    r = cli(["score-locked"], env)
    assert r.returncode == 4 and "not frozen" in r.stdout, (r.returncode, r.stdout[-300:], r.stderr[-300:])
    assert not (temp_root / "results" / "locked_test").exists()


def test_the_cli_help_names_the_command():
    r = cli(["score-locked", "--help"], {"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"})
    assert r.returncode == 0 and "--scale" in r.stdout
