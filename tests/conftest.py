"""Test fixtures: every test writes results into its own temporary folder (EW_RESULTS_ROOT), never into the real results/. A test that runs `plan`, `smoke`,
`run`, `freeze`, `score-locked` or `report` uses the `temp_root` fixture: one temporary root, selected by EW_ROOT, that holds data/, results/, models/, reports/ and
docs/ (the commands refuse to start on the real folders when called from a test: ew.orchestrate.guard). The session fails if any file of the real results/, models/ or
reports/ folders, the freeze marker or a generated document was written, changed or removed while the tests ran (AG2 decision 7, AG8 decision 3)."""

from __future__ import annotations

import shutil

import pytest

from ew.core import paths, privacy


@pytest.fixture(autouse=True)
def results_root(tmp_path, monkeypatch):
    root = tmp_path / "results"
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(root))
    privacy.get_salt.cache_clear()
    return root


@pytest.fixture()
def temp_root(tmp_path, monkeypatch):
    """A temporary project root selected by the environment variable EW_ROOT: data/, results/, models/, reports/ and docs/ are folders under it (all empty).

    Every test that runs plan, smoke, run, freeze, score-locked or report (Python or CLI) uses this fixture; without it the commands are refused. EW_RESULTS_ROOT
    and EW_DATA_ROOT are pointed at the same folders so that no other setting can send the test to the real data or results."""
    root = tmp_path / "root"
    for name in paths.FOLDERS_GUARDED:
        (root / name).mkdir(parents=True)
    monkeypatch.setenv(paths.ROOT_ENV, str(root))
    monkeypatch.setenv(paths.RESULTS_ROOT_ENV, str(root / "results"))
    monkeypatch.setenv(paths.DATA_ROOT_ENV, str(root / "data"))
    privacy.get_salt.cache_clear()
    return root


ALLOWED_RESULTS_FILES = {"nab_constants.json", "log_availability_by_label.csv", "log_counts_matched.csv", "log_text_restricted_checks.csv", "log_text_matched.csv", "log_counts_sensitivity.csv", "log_counts_sensitivity_smoke.csv"}      # written once on purpose (AG4 decision 1, AG6 decision 2); not test outputs
WATCHED_FOLDERS = ("results", "models", "reports")
WATCHED_FILES = ("data/cases/freeze.marker", "docs/RESULTS.md", "docs/STUDIES.md", "docs/STUDIES.keys.csv", "docs/STUDIES.index.csv", "docs/DATA_CATALOG.md",
                 "docs/data_catalog_tables.csv", "docs/data_catalog_columns.csv")      # the freeze marker and the documents `make report` and `make docs` generate


def _real_files():
    """{path: (mtime_ns, size)} of every file of the real results/, models/ and reports/ folders (except the results files written on purpose), the freeze marker and
    the generated documents."""
    root = paths.get_root()
    out = {}
    for sub in WATCHED_FOLDERS:
        base = root / sub
        if base.is_dir():
            for p in base.rglob("*"):
                if p.is_file() and not (sub == "results" and p.name in ALLOWED_RESULTS_FILES):
                    st = p.stat()
                    out[str(p)] = (st.st_mtime_ns, st.st_size)
    for rel in WATCHED_FILES:
        f = root / rel
        if f.is_file():
            st = f.stat()
            out[str(f)] = (st.st_mtime_ns, st.st_size)
    return out


_real_results_files = _real_files          # the name the AG2 guard test (tests/unit/test_results_guard.py) imports


def _changes(before, now):
    """New, changed and removed files between two `_real_files()` readings, as ['new <path>', 'changed <path>', 'removed <path>']."""
    return ([f"new {p}" for p in now if p not in before] + [f"changed {p}" for p in now if p in before and now[p] != before[p]]
            + [f"removed {p}" for p in before if p not in now])


_RESULTS_AT_START = {}


def pytest_sessionstart(session):
    """The real results/ may hold the output of `make smoke` or `make run` (AG7): only files that are new, changed or removed during the session count."""
    _RESULTS_AT_START.clear()
    _RESULTS_AT_START.update(_real_files())


def pytest_sessionfinish(session, exitstatus):
    """Fail the whole run if any test wrote, changed or removed a file in the real results/, models/ or reports/ (AG2 decision 7, AG8 decision 3)."""
    left = _changes(_RESULTS_AT_START, _real_files())
    if left:
        print(f"\nFAIL: {len(left)} file(s) of the real results/, models/ or reports/ were written, changed or removed by the tests, e.g. {left[0]}")
        session.exitstatus = 1


@pytest.fixture(autouse=True, scope="module")
def real_folders_unchanged_by_this_module():
    """Fail the module (an error at its last test) when a test of it wrote, changed or removed a file of the real results/, models/ or reports/ folders."""
    before = _real_files()
    yield
    left = _changes(before, _real_files())
    assert not left, f"{len(left)} file(s) of the real folders changed while this module ran, e.g. {left[:3]}"


@pytest.fixture(autouse=True, scope="module")
def first_plan_guard(request):
    """Round 2, step 0b: a test module that sets FIRST_PLAN_CALENDAR = True tests the code of a first-plan contest on a synthetic store whose weeks are the first plan's (folds W36-W39, as the code
    itself names them). Inside such a module the guard's lock lists are the first plan's (tests/fixtures/first_plan_guard.py). The real guard and the real configuration are not changed."""
    if not getattr(request.module, "FIRST_PLAN_CALENDAR", False):
        yield
        return
    from tests.fixtures import first_plan_guard as G
    undo = G.enable()
    yield
    undo()


@pytest.fixture(scope="module")
def fixture_store(tmp_path_factory):
    """A tiny synthetic store under a temporary EW_DATA_ROOT (module scope)."""
    from tests.fixtures.store import make_store
    root = tmp_path_factory.mktemp("data")
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.DATA_ROOT_ENV, str(root))
    info = make_store(root)
    info["root"] = root
    yield info
    mp.undo()


def _build_report_master(tmp_path_factory, name: str, **kwargs):
    """Write the synthetic results of tests/fixtures/report_root.py once into a temporary root; returns (root, facts). Each test copies them into its own temp_root."""
    from tests.fixtures import report_root
    root = tmp_path_factory.mktemp(name)
    for folder in paths.FOLDERS_GUARDED:
        (root / folder).mkdir()
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.ROOT_ENV, str(root))
    mp.setenv(paths.RESULTS_ROOT_ENV, str(root / "results"))
    mp.setenv(paths.DATA_ROOT_ENV, str(root / "data"))
    try:
        facts = report_root.build(paths.get_results_dir(), **kwargs)
    finally:
        mp.undo()
    return root, facts


@pytest.fixture(scope="session")
def report_master(tmp_path_factory):
    return _build_report_master(tmp_path_factory, "report_master")


@pytest.fixture(scope="session")
def report_master_rule(tmp_path_factory):
    """The same results, but the fix classifier's winner is the simple rule itself and the locked test has not run."""
    return _build_report_master(tmp_path_factory, "report_master_rule", fix_winner="most_common_fix", with_locked=False)


@pytest.fixture(scope="session")
def report_master_reported(report_master):
    """The report built once on the master results (full scale, rows counted by status); returns the master root. The report's files are in the master's reports/ and docs/."""
    from ew.core import config
    from ew.report import command
    from ew.report.sources import Sources
    from tests.fixtures import report_root
    root, _ = report_master
    mp = pytest.MonkeyPatch()
    mp.setenv(paths.ROOT_ENV, str(root))
    mp.setenv(paths.RESULTS_ROOT_ENV, str(root / "results"))
    mp.setenv(paths.DATA_ROOT_ENV, str(root / "data"))
    try:
        cfg = config.load_section("report")
        out = command.build("full", src=Sources("full", cfg["report"], reasons_of=report_root.counted_by_status), cfg=cfg)
        assert out.ok, "the report of the synthetic results must pass gate G7"
    finally:
        mp.undo()
    return root


@pytest.fixture()
def built_report(report_master_reported, report_master, temp_root):
    """A temporary root that holds the synthetic results and the report built from them (reports/, docs/RESULTS.md), for the tests that read or damage the report."""
    for folder in ("results", "reports", "docs"):
        shutil.copytree(report_master_reported / folder, temp_root / folder, dirs_exist_ok=True)
    return report_master[1]


@pytest.fixture()
def built(report_master, temp_root):
    """A temporary root whose results/ holds the synthetic results of the report tests (reports/ and docs/ empty); returns the facts."""
    master, facts = report_master
    shutil.copytree(master / "results", temp_root / "results", dirs_exist_ok=True)
    return facts


@pytest.fixture()
def built_rule(report_master_rule, temp_root):
    master, facts = report_master_rule
    shutil.copytree(master / "results", temp_root / "results", dirs_exist_ok=True)
    return facts
