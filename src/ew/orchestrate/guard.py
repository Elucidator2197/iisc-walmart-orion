"""Test guard (AG8 decision 3): a test can never run `plan`, `smoke`, `run`, `freeze`, `score-locked` or `report` against the real project folders.

The commands call `require_temp_root(<command>)` first. When the process is a test (pytest is running, or the variable EW_UNDER_TEST is 1, or pytest is one of the
parent processes: a CLI test starts the command in a child process with an environment of its own), the call checks the five folders the commands read and write:
data/, results/, models/, reports/ and docs/. If any of them still points at the real project folder it raises `RealFolderRefused` (the CLI prints the reason and exits
with code 3) and nothing is started. A test moves all five at once with one environment variable, EW_ROOT, set to an empty temporary folder (the `temp_root` fixture in
tests/conftest.py); EW_RESULTS_ROOT and EW_DATA_ROOT may point at other temporary folders. Outside a test the guard does nothing: `make plan`, `make smoke` and `make run`
work on the real folders as before. There is no switch to turn the guard off. Only folder names are printed, never absolute paths.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable, Dict, List

from ew.core import paths

UNDER_TEST_ENV = "EW_UNDER_TEST"
EXIT_CODE = 3          # the CLI exit code of a refused command


class RealFolderRefused(RuntimeError):
    """A test tried to run a command on the real data/, results/, models/, reports/ or docs/ folder."""


def _folder_getters() -> Dict[str, Callable[[], Path]]:
    return {"data": paths.get_data_dir, "results": paths.get_results_dir, "models": paths.get_models_dir,
            "reports": paths.get_reports_dir, "docs": paths.get_docs_dir}


def _inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def real_folders() -> List[str]:
    """Names of the guarded folders that resolve inside the real project folder, in the order data, results, models, reports, docs."""
    root = paths.get_root()
    return [name for name, get in _folder_getters().items() if _inside(get(), root / name)]


def _tokens_name_pytest(tokens: List[str]) -> bool:
    for i, t in enumerate(tokens):
        base = os.path.basename(t)
        if base in ("pytest", "py.test") or (t == "-m" and i + 1 < len(tokens) and tokens[i + 1] == "pytest"):
            return True
    return False


def _a_parent_is_pytest() -> bool:
    """True when a parent process of this one is pytest. A test that starts the CLI with a clean environment is found this way."""
    try:
        import psutil
        for parent in psutil.Process().parents():
            try:
                if _tokens_name_pytest(parent.cmdline()):
                    return True
            except Exception:
                continue
    except Exception:
        return False
    return False


def under_test() -> bool:
    """True when called from a test: pytest running in this process, EW_UNDER_TEST=1, or pytest among the parent processes."""
    return "PYTEST_CURRENT_TEST" in os.environ or os.environ.get(UNDER_TEST_ENV) == "1" or _a_parent_is_pytest()


def require_temp_root(command: str) -> None:
    """Refuse (RealFolderRefused) when this is a test and any of data/, results/, models/, reports/ or docs/ is the real folder. Nothing happens outside a test."""
    if not under_test():
        return
    bad = real_folders()
    if bad:
        raise RealFolderRefused(
            f"`{command}` refused: it was called by a test and these folders are the real project folders: {', '.join(bad)}. A test must run it on a temporary root: "
            f"set {paths.ROOT_ENV} to an empty temporary folder (the `temp_root` fixture in tests/conftest.py does this). Nothing was started or written.")


def require_temp_root_always(command: str) -> None:
    """Refuse (RealFolderRefused) when any of the five folders is the real folder, test or not. For the commands that exist only to check the code on small results
    (a smoke or dev scale freeze, scoring or report): a smoke freeze would write models and the freeze marker that unlocks the locked weeks, so it can never run on the
    real folders."""
    bad = real_folders()
    if bad:
        raise RealFolderRefused(
            f"`{command}` refused: this scale is for checking the code on a temporary root, and these folders are the real project folders: {', '.join(bad)}. "
            f"Set {paths.ROOT_ENV} to an empty temporary folder. Nothing was started or written.")
