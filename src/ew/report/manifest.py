"""The manifest of a report (gate G7): one line per table and figure of configs/report.yaml, in the order of the file, with its status (built, or not built and why), the rows,
numeric cells and cited rows it holds, the rule for the rows it may cite (`uses`, `scales`), the note the builder wrote under the table (the text docs/RESULTS.md prints: a
builder may add generated text to the note of configs/report.yaml, e.g. the locked-test statement) and its files (relative to the report folder). It holds no date, so a
rebuild on the same results gives the same bytes. Written by ew.report.command, read by ew.report.verify and ew.report.results_md. The path comes from ew.core.paths.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ew.core import paths
from ew.report import write as W

COLUMNS = ["kind", "id", "title", "thesis", "status", "reason", "note", "uses", "scales", "rows", "numeric_cells", "cited_rows", "data_file", "keys_file", "image_file"]
BUILT, NOT_BUILT = "built", "not built"


def _rel(path: Path, base: Path) -> str:
    return path.relative_to(base).as_posix()


def entry(kind: str, spec: Dict[str, Any], scale: str, status: str, reason: str = "", table: Optional[Any] = None, info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """The manifest line of one item. `info` is what ew.report.write.write_table_files (or ew.report.figure.write_figure) returned for a built item."""
    base = paths.get_report_dir(scale)
    row: Dict[str, Any] = {c: "" for c in COLUMNS}
    note = table.note if table is not None else spec.get("note", "")
    row.update(kind=kind, id=spec["id"], title=spec["title"], thesis=spec.get("thesis", ""), status=status, reason=" ".join(str(reason).split()), note=" ".join(str(note).split()))
    if status == BUILT and table is not None and info is not None:
        files = [Path(p) for p in info["files"]]
        row.update(uses=table.uses, scales=";".join(table.scales or (scale,)), rows=info["rows"], numeric_cells=info["numeric_cells"], cited_rows=info["cited_rows"],
                   data_file=_rel(files[0], base), keys_file=_rel(files[1], base), image_file=_rel(files[2], base) if len(files) > 2 else "")
    return row


def frame(rows: List[Dict[str, Any]]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=COLUMNS, dtype=str)


def write(scale: str, rows: List[Dict[str, Any]]) -> bool:
    """Write reports/report_manifest.csv (only when its content changed); returns True when it was written."""
    return W.write_if_changed(paths.get_report_manifest_path(scale), W.csv_bytes(frame(rows)))


def read(scale: str) -> pd.DataFrame:
    """The manifest of a scale as text (empty frame when none was written)."""
    p = paths.get_report_manifest_path(scale)
    return pd.read_csv(p, dtype=str, keep_default_na=False) if p.is_file() else frame([])
