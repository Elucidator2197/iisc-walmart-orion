"""Guard: no test may write into the real results/ folder (runs after the gates and smoke tests). `make smoke` and `make run` do write there (AG7): the guard
compares the folder with what it held when the session started."""

from tests.conftest import _RESULTS_AT_START, _real_results_files
from ew.core import paths


def test_real_results_folder_is_unchanged_since_the_session_started():
    assert _real_results_files() == _RESULTS_AT_START


def test_results_are_redirected_during_tests(results_root):
    assert paths.get_results_dir("x") == results_root / "x"
    assert results_root != paths.get_root() / "results"
