"""Unit test: import ew works with PYTHONPATH=src."""

import sys
from pathlib import Path


def test_import_ew() -> None:
    """ew package imports without error."""
    import ew  # noqa: F401
    assert hasattr(ew, "__file__")


def test_import_ew_core_moves() -> None:
    """ew.core.moves imports and exposes move_all and undo."""
    from ew.core.moves import move_all, undo
    assert callable(move_all)
    assert callable(undo)


def test_import_ew_main() -> None:
    """ew.__main__ imports without error."""
    import ew.__main__  # noqa: F401

