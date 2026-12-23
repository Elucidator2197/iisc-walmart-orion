"""Unit tests for ew.core.moves.

Tests:
- dry_run=True changes nothing on disk
- dry_run=False moves the source to the destination
- undo() restores the original location
"""

import csv
import os
import shutil
import tempfile
from pathlib import Path

import pytest

# Make sure the project src is on sys.path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from ew.core.moves import move_all, undo


def _make_plan_csv(tmp: Path, pairs: list[tuple[str, str]]) -> Path:
    plan = tmp / "plan.csv"
    with plan.open("w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["from", "to"])
        w.writeheader()
        for src, dst in pairs:
            w.writerow({"from": str(src), "to": str(dst)})
    return plan


def test_dry_run_changes_nothing() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "source_dir"
        src.mkdir()
        (src / "file.txt").write_text("hello")
        dst = td / "dest_dir"
        plan = _make_plan_csv(td, [(src, dst)])

        results = move_all(plan, dry_run=True)
        assert len(results) == 1
        assert results[0]["status"] == "dry_run"
        # Nothing moved
        assert src.exists()
        assert not dst.exists()


def test_real_run_moves() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "source_dir"
        src.mkdir()
        (src / "file.txt").write_text("hello")
        dst = td / "dest_dir"
        plan = _make_plan_csv(td, [(src, dst)])
        log = td / "MOVES.csv"

        results = move_all(plan, dry_run=False, moves_log=log)
        assert len(results) == 1
        assert results[0]["status"] == "ok"
        assert not src.exists()
        assert dst.exists()
        assert (dst / "file.txt").read_text() == "hello"


def test_undo_restores() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "original"
        src.mkdir()
        (src / "data.txt").write_text("data")
        dst = td / "moved"
        plan = _make_plan_csv(td, [(src, dst)])
        log = td / "MOVES.csv"

        # Move it
        move_all(plan, dry_run=False, moves_log=log)
        assert dst.exists()
        assert not src.exists()

        # Undo using the temp MOVES.csv that move_all wrote
        result = undo(log)
        # At least the last entry was our move
        assert any(r["status"] == "ok" for r in result)
        # src should be back (dst moved back to src)
        assert src.exists()


def test_refuses_missing_source() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "does_not_exist"
        dst = td / "dest"
        plan = _make_plan_csv(td, [(src, dst)])
        with pytest.raises(ValueError, match="SOURCE MISSING"):
            move_all(plan, dry_run=True)


def test_refuses_existing_target() -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        src = td / "source"
        src.mkdir()
        dst = td / "dest"
        dst.mkdir()  # already exists
        plan = _make_plan_csv(td, [(src, dst)])
        with pytest.raises(ValueError, match="TARGET EXISTS"):
            move_all(plan, dry_run=True)

