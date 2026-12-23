"""Writing the files of a report. A generated file is replaced atomically and only when its content changed, so building the report twice on the same results leaves
every file, and its modification time, as it was (AG8 decision: reports and generated documents are derived from the saved results; the history is `make snapshot`).
The table of a report goes out as two CSV files, the table and its sidecar; a figure as a PNG, the CSV of the numbers it draws and that CSV's sidecar.
Every path comes from ew.core.paths.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Union

from ew.report.table import Table


def write_if_changed(path: Path, data: Union[bytes, str]) -> bool:
    """Write the bytes (or UTF-8 text) to `path` through a temporary file; returns False and touches nothing when the file already holds exactly this content."""
    blob = data.encode("utf-8") if isinstance(data, str) else data
    if path.is_file() and path.read_bytes() == blob:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("wb") as f:
        f.write(blob)
        f.flush()
        os.fsync(f.fileno())
    os.replace(str(tmp), str(path))
    return True


def csv_bytes(df) -> bytes:
    """The CSV text of a text frame (LF line ends, no index)."""
    return df.to_csv(index=False, lineterminator="\n").encode("utf-8")


def write_table_files(table: Table, csv_path: Path, keys_path: Path, decimals: int) -> Dict[str, Any]:
    """Write the table and its sidecar; returns what the manifest records: rows, numeric cells, cited rows, the two paths."""
    changed = write_if_changed(csv_path, csv_bytes(table.frame(decimals)))
    changed = write_if_changed(keys_path, csv_bytes(table.sidecar(decimals))) or changed
    return {"rows": len(table.rows), "numeric_cells": table.numeric_cells(), "cited_rows": len(table.cited()), "files": [csv_path, keys_path], "changed": changed}
