"""AG8 decision 3: no CLI or unit test can run `plan`, `smoke` or `run` against the real data and results folders.

A test moves the project to a temporary root with one environment variable (EW_ROOT; the `temp_root` fixture). Called from a test without it, every command refuses
(ew.orchestrate.guard) before it starts anything. Every test here runs with the things a command would start replaced by functions that fail the test, so a broken
guard cannot start a real run, and every test fails if a file of the real results/, models/ or reports/ folders differs from what it was before the test.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from ew.core import paths
from ew.orchestrate import guard, plan, progress, smoke, steps
from tests.conftest import _changes, _real_files

ROOT = Path(__file__).resolve().parents[2]
PY = str(ROOT / ".venv" / "bin" / "python")
ALL_FIVE = ["data", "results", "models", "reports", "docs"]


class Started(AssertionError):
    """Raised by the stand-ins: the command got past the guard on the real folders."""


@pytest.fixture(autouse=True)
def real_folders_unchanged_by_each_test():
    before = _real_files()
    yield
    left = _changes(before, _real_files())
    assert not left, f"the real results/, models/ or reports/ differ from before the test: {left[:3]}"


@pytest.fixture()
def nothing_may_start(monkeypatch):
    """Replace everything a command starts or writes first by a function that fails the test."""
    def started(*a, **k):
        raise Started("a command got past the guard and started work on the real folders")
    monkeypatch.setattr(plan, "probe_contest", started)
    monkeypatch.setattr(progress, "update", started)
    monkeypatch.setattr(steps, "KINDS", {k: started for k in steps.KINDS})           # what steps.run_one dispatches to
    monkeypatch.delenv(paths.SCORES_SCOPE_ENV, raising=False)                          # run_one sets this one; monkeypatch restores it
    import ew.data.gate as gate
    monkeypatch.setattr(gate, "run_gate", started)


@pytest.fixture()
def real_folders(monkeypatch):
    """Nothing redirected: data/, results/, models/, reports/ and docs/ resolve to the real project folders."""
    for var in (paths.ROOT_ENV, paths.RESULTS_ROOT_ENV, paths.DATA_ROOT_ENV):
        monkeypatch.delenv(var, raising=False)


# ---------------------------------------------------------------------------------------------------- the guard itself
def test_a_test_is_recognised_and_the_five_real_folders_are_named_when_nothing_is_redirected(real_folders):
    assert guard.under_test()
    assert guard.real_folders() == ALL_FIVE


def test_the_autouse_redirect_alone_moves_results_but_not_the_other_four_folders(monkeypatch):
    monkeypatch.delenv(paths.ROOT_ENV, raising=False)
    monkeypatch.delenv(paths.DATA_ROOT_ENV, raising=False)
    assert guard.real_folders() == ["data", "models", "reports", "docs"]


def test_ew_root_moves_all_five_folders_under_the_temporary_root(temp_root):
    assert guard.real_folders() == []
    for name, folder in (("data", paths.get_data_dir()), ("results", paths.get_results_dir()), ("models", paths.get_models_dir()),
                         ("reports", paths.get_reports_dir()), ("docs", paths.get_docs_dir())):
        assert folder == temp_root / name, name
    assert paths.get_freeze_marker() == temp_root / "data" / "cases" / "freeze.marker"
    assert paths.get_build_log_dir() == temp_root / "docs" / "build_log"
    guard.require_temp_root("plan")                                   # no refusal


def test_ew_root_alone_moves_the_folders_when_no_other_variable_is_set(monkeypatch, tmp_path):
    for var in (paths.RESULTS_ROOT_ENV, paths.DATA_ROOT_ENV):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv(paths.ROOT_ENV, str(tmp_path / "only_ew_root"))
    assert guard.real_folders() == [] and paths.get_results_dir("c") == tmp_path / "only_ew_root" / "results" / "c"
    assert paths.get_model_path("A+B") == tmp_path / "only_ew_root" / "models" / "A_plus_B" / "model.joblib"


def test_a_redirect_into_the_real_folder_is_still_refused(monkeypatch):
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(paths.get_root() / "results" / "sub"))
    assert "results" in guard.real_folders()


def test_the_refusal_names_the_folders_and_the_variable_and_prints_no_path(real_folders):
    with pytest.raises(guard.RealFolderRefused) as e:
        guard.require_temp_root("smoke")
    msg = str(e.value)
    assert "`smoke` refused" in msg and "data, results, models, reports, docs" in msg and paths.ROOT_ENV in msg and "Nothing was started" in msg
    assert str(paths.get_root()) not in msg and "/Users/" not in msg


def test_outside_a_test_the_guard_does_nothing(real_folders, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(guard, "_a_parent_is_pytest", lambda: False)
    assert not guard.under_test()
    guard.require_temp_root("run")                                    # the real `make run` is not affected


def test_the_variable_ew_under_test_marks_a_process_as_a_test(real_folders, monkeypatch):
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(guard, "_a_parent_is_pytest", lambda: False)
    monkeypatch.setenv(guard.UNDER_TEST_ENV, "1")
    assert guard.under_test()
    with pytest.raises(guard.RealFolderRefused):
        guard.require_temp_root("plan")


def test_pytest_is_found_in_a_command_line():
    assert guard._tokens_name_pytest(["/x/.venv/bin/python", "-m", "pytest", "tests"])
    assert guard._tokens_name_pytest(["/x/.venv/bin/pytest", "-q"]) and guard._tokens_name_pytest(["py.test"])
    assert not guard._tokens_name_pytest(["/x/.venv/bin/python", "-m", "ew", "run", "--tier", "1"])
    assert not guard._tokens_name_pytest(["/x/pytest_projects/.venv/bin/python", "-m", "ew", "smoke"])


# ---------------------------------------------------------------------------------------------------- the Python entry points
@pytest.mark.parametrize("name, call", [
    ("plan", lambda: plan.run()),
    ("smoke", lambda: smoke.run()),
    ("run", lambda: __import__("ew.orchestrate.run_all", fromlist=["run"]).run(tier=1)),
    ("run tier 2", lambda: __import__("ew.orchestrate.run_all", fromlist=["run"]).run(tier=2)),
    ("smoke one contest", lambda: steps.run_one("gap", "smoke")),
    ("run one contest", lambda: steps.run_one("predictor", "run", tier=1)),
])
def test_plan_smoke_and_run_refuse_the_real_data_and_results_from_python(name, call, real_folders, nothing_may_start):
    """`steps.run_one` is the real one here (it has its own guard: `smoke` and `run` call it for every contest); only what it would start is replaced."""
    with pytest.raises(guard.RealFolderRefused):
        call()


def test_the_entry_points_start_with_the_guard():
    """The guard is the first statement of every entry point (so no setting, file or lock is touched before it)."""
    import inspect
    from ew.orchestrate import run_all
    for fn in (plan.run, smoke.run, run_all.run, steps.run_one):
        first = [ln.strip() for ln in inspect.getsource(fn).splitlines() if ln.strip() and not ln.strip().startswith(('"""', "#", "def "))][0]
        assert first.startswith("guard.require_temp_root("), (fn.__module__, first)


# ---------------------------------------------------------------------------------------------------- the CLI
def _cli_in_process(argv, monkeypatch, capsys):
    from ew import __main__ as cli
    monkeypatch.setattr(sys, "argv", ["ew"] + argv)
    with pytest.raises(SystemExit) as e:
        cli.main()
    return e.value.code, capsys.readouterr().err


@pytest.mark.parametrize("argv", [["plan"], ["smoke"], ["run"], ["run", "--tier", "2"], ["run", "data", "--gate"]])
def test_the_cli_refuses_plan_smoke_run_and_the_data_gate_on_the_real_folders(argv, real_folders, nothing_may_start, monkeypatch, capsys):
    code, err = _cli_in_process(argv, monkeypatch, capsys)
    assert code == guard.EXIT_CODE == 3 and "refused" in err and "EW_ROOT" in err


_CHILD = """
import sys
from ew.orchestrate import plan, progress, steps
import ew.data.gate as gate
def started(*a, **k):
    raise SystemExit(99)                      # reached only when the guard did not refuse: stops here, nothing is written
plan.probe_contest = started
progress.update = started
steps.KINDS = {k: started for k in steps.KINDS}
gate.run_gate = started
sys.argv = ["ew"] + sys.argv[1:]
from ew.__main__ import main
main()
"""


@pytest.mark.parametrize("argv", [["plan"], ["smoke"], ["run"], ["run", "data", "--gate"]])
def test_a_child_process_with_a_clean_environment_started_by_a_test_is_refused_too(argv):
    """The CLI tests start `python -m ew` with an environment of their own (no EW_ROOT, no pytest variable): pytest among the parent processes is enough."""
    before = _real_files()
    r = subprocess.run([PY, "-c", _CHILD] + argv, cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"}, capture_output=True, text=True)
    assert r.returncode == 3 and "refused" in r.stderr, (r.returncode, r.stderr[-500:])
    assert not _changes(before, _real_files())


def test_the_variable_ew_under_test_is_enough_in_a_child_process():
    r = subprocess.run([PY, "-c", _CHILD, "plan"], cwd=str(ROOT), env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin", guard.UNDER_TEST_ENV: "1"}, capture_output=True, text=True)
    assert r.returncode == 3 and "refused" in r.stderr


def test_the_cli_runs_on_a_temporary_root(temp_root, monkeypatch, capsys):
    """With EW_ROOT the commands start; they write only under the temporary root. `only` names no contest, so nothing heavy runs."""
    from ew import __main__ as cli
    monkeypatch.setattr(sys, "argv", ["ew", "smoke", "--only", "no_such_contest"])
    with pytest.raises(SystemExit) as e:
        cli.main()
    assert e.value.code == 0
    assert (temp_root / "results" / "_smoke.json").is_file() and paths.get_smoke_path() == temp_root / "results" / "_smoke.json"


def test_python_entry_points_run_on_a_temporary_root_and_write_only_there(temp_root):
    from ew.orchestrate import run_all
    rec = smoke.run(only=["no_such_contest"], log=lambda *a: None)
    assert rec["failed"] == [] and (temp_root / "results" / "_smoke.json").is_file()
    out = run_all.run(tier=1, only=["no_such_contest"], log=lambda *a: None)
    assert out["contests"] == {} and out["halted_at"] is None
    assert all(str(p).startswith(str(temp_root)) for p in (paths.get_smoke_path(), paths.get_status_path(), paths.get_plan_path()))


# ---------------------------------------------------------------------------------------------------- the session guard
def test_the_real_folder_check_sees_new_changed_and_removed_files():
    before = {"a": (1, 10), "b": (2, 20), "c": (3, 30)}
    now = {"a": (1, 10), "b": (9, 20), "d": (4, 40)}
    assert _changes(before, before) == []
    assert sorted(_changes(before, now)) == ["changed b", "new d", "removed c"]


def test_the_session_guard_watches_results_models_reports_the_freeze_marker_and_the_generated_documents():
    from tests import conftest
    assert conftest.WATCHED_FOLDERS == ("results", "models", "reports")
    assert set(conftest.WATCHED_FILES) == {"data/cases/freeze.marker", "docs/RESULTS.md", "docs/STUDIES.md", "docs/STUDIES.keys.csv", "docs/STUDIES.index.csv", "docs/DATA_CATALOG.md",
                                           "docs/data_catalog_tables.csv", "docs/data_catalog_columns.csv"}
    real = _real_files()
    assert any("/results/" in p for p in real) and not any(p.endswith("nab_constants.json") for p in real)


# ---------------------------------------------------------------------------------------------------- AG8: freeze and score-locked
@pytest.fixture()
def freeze_and_scoring_may_not_start(monkeypatch):
    """Replace what `freeze` and `score-locked` would read first or write by functions that fail the test (a broken guard then cannot touch the real models or locked weeks)."""
    from ew.cases import locked as LK
    from ew.freeze import g6, manifest, training_rows
    def started(*a, **k):
        raise Started("freeze or score-locked got past the guard on the real folders")
    monkeypatch.setattr(g6, "run", started)
    monkeypatch.setattr(training_rows, "load", started)
    monkeypatch.setattr(LK, "build", started)
    for name in ("save_model", "write_model_manifest", "write_models_manifest", "write_marker", "atomic_write_new"):
        monkeypatch.setattr(manifest, name, started)


@pytest.mark.parametrize("scale", ["full", "dev", "smoke"])
def test_freeze_refuses_the_real_folders_from_python_at_every_scale(scale, real_folders, freeze_and_scoring_may_not_start):
    from ew.freeze import command
    with pytest.raises(guard.RealFolderRefused):
        command.run(scale)


@pytest.mark.parametrize("scale", ["full", "dev", "smoke"])
def test_score_locked_refuses_the_real_folders_from_python_at_every_scale(scale, real_folders, freeze_and_scoring_may_not_start):
    from ew.freeze import locked_command
    with pytest.raises(guard.RealFolderRefused):
        locked_command.run(scale)


@pytest.mark.parametrize("argv", [["freeze"], ["freeze", "--scale", "smoke"], ["freeze", "--scale", "dev"], ["score-locked"], ["score-locked", "--scale", "smoke"],
                                  ["score-locked", "--scale", "dev"]])
def test_the_cli_refuses_freeze_and_score_locked_on_the_real_folders(argv, real_folders, freeze_and_scoring_may_not_start, monkeypatch, capsys):
    code, err = _cli_in_process(argv, monkeypatch, capsys)
    assert code == guard.EXIT_CODE == 3 and "refused" in err and "EW_ROOT" in err


def test_a_smoke_or_dev_scale_is_refused_on_the_real_folders_even_when_called_by_a_program(real_folders, monkeypatch, freeze_and_scoring_may_not_start):
    """`require_temp_root_always` does not look at whether a test is running: a smoke freeze would write the marker that unlocks the locked weeks."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(guard, "_a_parent_is_pytest", lambda: False)
    from ew.freeze import command, locked_command
    for call in (lambda: command.run("smoke"), lambda: locked_command.run("dev")):
        with pytest.raises(guard.RealFolderRefused):
            call()


# ---------------------------------------------------------------------------------------------------- AG8: report, docs and privacy-scan
@pytest.fixture()
def report_docs_and_scan_may_not_start(monkeypatch):
    """Replace what `report`, `docs` and `privacy-scan` would build or write by functions that fail the test (a broken guard then cannot write reports/ or docs/ of the real folders)."""
    from ew.evaluation import privacy_scan
    from ew.report import command, docs_catalog, docs_command, docs_studies
    from ew.report import write as W

    def started(*a, **k):
        raise Started("report, docs or privacy-scan got past the guard on the real folders")
    monkeypatch.setattr(command, "build", started)
    monkeypatch.setattr(docs_command, "build", started)
    monkeypatch.setattr(docs_studies, "write", started)
    monkeypatch.setattr(docs_catalog, "write", started)
    monkeypatch.setattr(privacy_scan, "run", started)
    monkeypatch.setattr(W, "write_if_changed", started)


@pytest.mark.parametrize("scale", ["full", "dev", "smoke"])
def test_report_and_docs_refuse_the_real_folders_from_python_at_every_scale(scale, real_folders, report_docs_and_scan_may_not_start):
    from ew.report import command, docs_command
    for run in (command.run, docs_command.run):
        with pytest.raises(guard.RealFolderRefused):
            run(scale)


def test_privacy_scan_refuses_the_real_folders_from_python(real_folders, report_docs_and_scan_may_not_start):
    from ew.evaluation import privacy_scan
    with pytest.raises(guard.RealFolderRefused):
        privacy_scan.main()
    with pytest.raises(guard.RealFolderRefused):
        privacy_scan.main(["docs"], only_paths=True)


@pytest.mark.parametrize("argv", [["report"], ["report", "--scale", "smoke"], ["report", "--scale", "dev"], ["docs"], ["docs", "--scale", "smoke"], ["docs", "--scale", "dev"],
                                  ["privacy-scan"], ["privacy-scan", "--only-paths", "--path", "docs"]])
def test_the_cli_refuses_report_docs_and_privacy_scan_on_the_real_folders(argv, real_folders, report_docs_and_scan_may_not_start, monkeypatch, capsys):
    code, err = _cli_in_process(argv, monkeypatch, capsys)
    assert code == guard.EXIT_CODE == 3 and "refused" in err and "EW_ROOT" in err


def test_a_smoke_or_dev_report_or_docs_is_refused_on_the_real_folders_even_when_called_by_a_program(real_folders, monkeypatch, report_docs_and_scan_may_not_start):
    """A smoke report or document of the real folders would put numbers that only show the code runs beside the real ones."""
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.setattr(guard, "_a_parent_is_pytest", lambda: False)
    from ew.report import command, docs_command
    for call in (lambda: command.run("smoke"), lambda: command.run("dev"), lambda: docs_command.run("smoke"), lambda: docs_command.run("dev")):
        with pytest.raises(guard.RealFolderRefused):
            call()


def test_report_and_docs_start_with_the_guard():
    """The guard is the first statement of the report and docs commands (so nothing is read or written before it)."""
    import inspect
    from ew.report import command, docs_command
    for fn in (command.run, docs_command.run):
        first = [ln.strip() for ln in inspect.getsource(fn).splitlines() if ln.strip() and not ln.strip().startswith(('"""', "#", "def "))][0]
        assert first.startswith("_guard("), (fn.__module__, first)
