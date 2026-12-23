"""Unit tests for ew.core.disk."""

import json
from pathlib import Path
import pytest

from ew.core.disk import check_disk, DiskSpaceError, get_free_disk_gb
from ew.core import paths


def test_get_free_disk_gb():
    free = get_free_disk_gb(".")
    assert free > 0.0


def test_check_disk_sufficient():
    # Injected 50 GB free, floor 15.5 GB
    free = check_disk(disk_floor_gb=15.5, get_free_func=lambda: 50.0)
    assert free == 50.0


from unittest.mock import patch

def test_check_disk_insufficient(tmp_path):
    status_file = tmp_path / "mock_status.json"
    with patch.object(paths, "get_status_path", return_value=status_file):
        # Injected 10 GB free, floor 15.5 GB
        with pytest.raises(DiskSpaceError, match="below floor 15.50 GB"):
            check_disk(disk_floor_gb=15.5, get_free_func=lambda: 10.0, update_status=True)

    assert status_file.is_file()
    data = json.loads(status_file.read_text())
    assert data["status"] == "stopped"
    assert "below floor" in data["reason"]
    assert data["free_gb"] == 10.0
