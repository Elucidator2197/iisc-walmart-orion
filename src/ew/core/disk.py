"""Disk space watchdog for Orion Early Warning.

Enforces Rule 6: Stops the runner cleanly if available disk falls below disk_floor_gb (15.5 GB).
On breach, writes the termination reason to results/_status.json before halting.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Callable, Optional, Union

from ew.core import paths


class DiskSpaceError(RuntimeError):
    """Raised when available disk space is below the configured threshold."""
    pass


def get_free_disk_gb(path: Union[Path, str] = ".") -> float:
    """Return free disk space in Gigabytes (GiB) for the filesystem containing path."""
    usage = shutil.disk_usage(str(path))
    return usage.free / (1024.0 ** 3)


def check_disk(
    disk_floor_gb: float = 15.5,
    path: Union[Path, str] = ".",
    get_free_func: Optional[Callable[[], float]] = None,
    update_status: bool = True,
) -> float:
    """Verify that available disk space satisfies the required floor.

    Parameters
    ----------
    disk_floor_gb : float
        Minimum required free space in GB (default: 15.5).
    path : Path or str
        Filesystem location to measure.
    get_free_func : Callable[[], float], optional
        Injected function for testing that returns simulated free GB.
    update_status : bool
        If True, writes a status record to results/_status.json upon breach.

    Returns
    -------
    float
        The measured free disk space in GB.

    Raises
    ------
    DiskSpaceError
        If available disk space is less than disk_floor_gb.
    """
    if get_free_func is not None:
        free_gb = float(get_free_func())
    else:
        free_gb = get_free_disk_gb(path)

    if free_gb < disk_floor_gb:
        reason = f"Free disk space {free_gb:.2f} GB is below floor {disk_floor_gb:.2f} GB"
        if update_status:
            status_path = paths.get_status_path()
            status_path.parent.mkdir(parents=True, exist_ok=True)
            status_data = {
                "status": "stopped",
                "reason": reason,
                "free_gb": round(free_gb, 3),
                "floor_gb": round(disk_floor_gb, 3),
            }
            # Write atomically via temp file
            tmp_status = status_path.with_suffix(".tmp")
            with tmp_status.open("w", encoding="utf-8") as f:
                json.dump(status_data, f, indent=2)
            tmp_status.replace(status_path)

        raise DiskSpaceError(reason)

    return free_gb

