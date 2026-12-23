"""Unit tests for ew.__main__ snapshot command.

Tests:
- snapshot creates the folder and a MANIFEST.sha256
- a second call with the same name in the same minute refuses (folder exists)
"""

import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

import ew.__main__ as main_mod


def _run_snapshot(snap_dir_parent: Path, name: str) -> None:
    """Patch _ROOT to a temp project tree and run cmd_snapshot."""
    # Build a minimal project tree
    (snap_dir_parent / "src" / "ew").mkdir(parents=True)
    (snap_dir_parent / "src" / "ew" / "__init__.py").write_text("")
    (snap_dir_parent / "configs").mkdir()
    (snap_dir_parent / "configs" / "project.yaml").write_text("# stub\n")
    (snap_dir_parent / "tests").mkdir()
    (snap_dir_parent / "Makefile").write_text("# stub\n")
    (snap_dir_parent / "README.md").write_text("# stub\n")
    docs = snap_dir_parent / "docs"
    docs.mkdir()
    (docs / "PLAN.md").write_text("# stub\n")
    (docs / "DECISIONS.md").write_text("# stub\n")
    (snap_dir_parent / "_snapshots").mkdir()

    args = type("A", (), {"name": name})()
    with patch.object(main_mod, "_ROOT", snap_dir_parent):
        main_mod.cmd_snapshot(args)


def test_snapshot_creates_folder_and_manifest() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        _run_snapshot(td, "test_snap")
        snaps = list((td / "_snapshots").iterdir())
        assert len(snaps) == 1
        snap = snaps[0]
        assert snap.is_dir()
        manifest = snap / "MANIFEST.sha256"
        assert manifest.exists()
        lines = manifest.read_text().strip().splitlines()
        assert len(lines) > 0
        for line in lines:
            digest, fname = line.split("  ", 1)
            assert len(digest) == 64  # sha256 hex


def test_snapshot_refuses_duplicate_name_same_minute() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        _run_snapshot(td, "dup_snap")

        # Second call with same name in same minute should fail
        args = type("A", (), {"name": "dup_snap"})()
        with patch.object(main_mod, "_ROOT", td):
            with pytest.raises(SystemExit) as exc_info:
                main_mod.cmd_snapshot(args)
        assert exc_info.value.code == 1

