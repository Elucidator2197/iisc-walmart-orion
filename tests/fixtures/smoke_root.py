"""A temporary project root that holds a copy of the real smoke results, for the tests of gates G6 and G7 (AG8).

The root has the five folders the commands use (data/, results/, models/, reports/, docs/). results/ is a copy of the real results/ (the stored smoke rows, predictions and
winner files; the copy is the test's own, nothing is written back). data/ is built so that nothing the commands write can reach the real data: the store, the raw data
and the incoming files are read-only links; every small file of data/cases/ and data/_build/ and the whole of data/features/ are copied; the big coverage tables of
data/cases/ are links (they are only read). The real freeze marker is never copied. configs/ and src/ are the real ones (paths.get_root()), so the code, config and frame
hashes of the copy are the real ones: rows that are stale in the real results/ are stale in the copy.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from ew.core import paths

SMALL_FILE_BYTES = 5 * 1024 * 1024
LINK_WHOLE = ("store", "raw", "incoming")            # read-only inputs of the real data/
NEVER_COPIED = ("freeze.marker",)


def real_data() -> Path:
    return paths.get_root() / "data"


def real_results() -> Path:
    return paths.get_root() / "results"


def build_data(root: Path) -> None:
    """data/ of the temporary root: links for the read-only inputs and the big files, copies of everything a command could write next to them."""
    src, dst = real_data(), root / "data"
    dst.mkdir(parents=True, exist_ok=True)
    for name in LINK_WHOLE:
        if (src / name).exists():
            os.symlink(src / name, dst / name)
    for name in ("_build", "features"):
        if (src / name).is_dir():
            shutil.copytree(src / name, dst / name, symlinks=False)
    if (src / "MANIFEST.csv").is_file():
        shutil.copy2(src / "MANIFEST.csv", dst / "MANIFEST.csv")
    cases = dst / "cases"
    cases.mkdir(parents=True, exist_ok=True)
    for p in sorted((src / "cases").iterdir()):
        if p.name in NEVER_COPIED:
            continue
        if p.is_dir():
            os.symlink(p, cases / p.name)
        elif p.stat().st_size > SMALL_FILE_BYTES:
            os.symlink(p, cases / p.name)
        else:
            shutil.copy2(p, cases / p.name)


def fill_root(root: Path, with_data: bool = True, with_results: bool = True) -> Path:
    """Fill a temporary root that already has its five empty folders (the `temp_root` fixture): the copy of the real results/ and the linked data/."""
    for name in paths.FOLDERS_GUARDED:
        (root / name).mkdir(parents=True, exist_ok=True)
    if with_results and real_results().is_dir():
        shutil.copytree(real_results(), root / "results", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.tmp", "_runner.lock"))
    if with_data:
        build_data(root)
    return root
