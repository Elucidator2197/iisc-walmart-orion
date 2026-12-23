"""A figure of the report (gate G7): a figure builder returns a `FigureResult` = the numbers it draws as a Table (cells with the rows behind them) and a function that draws them.
The writer saves the table as CSV with its sidecar first, reads that CSV back, and draws the PNG from what was read, so every plotted number is in a saved file and has its
rows. The PNG carries no date and no library version, so a rebuild on the same results gives the same bytes and is not rewritten. Settings: `dpi` and `figure_size` of
configs/report.yaml. Paths come from ew.core.paths.
"""

from __future__ import annotations

import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                 # noqa: E402  (the backend must be set first)
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402

from ew.report import write as W                # noqa: E402
from ew.report.table import Table               # noqa: E402


@dataclass
class FigureResult:
    """What a figure builder returns."""
    table: Table                                              # the numbers drawn
    draw: Callable[[pd.DataFrame, "plt.Figure"], None]        # draws the saved numbers onto an empty figure


def numbers(df: pd.DataFrame, column: str) -> np.ndarray:
    """A column of the saved CSV as floats (text such as n/a becomes NaN)."""
    return pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)


def render_png(result: FigureResult, df: pd.DataFrame, title: str, size: Sequence[float], dpi: int) -> bytes:
    """Draw the figure from the saved frame and return the PNG bytes (no software or time stamp in the file)."""
    fig = plt.figure(figsize=(float(size[0]), float(size[1])))
    try:
        result.draw(df, fig)
        fig.suptitle(title)
        fig.tight_layout(rect=(0, 0, 1, 0.95))
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=int(dpi), metadata={"Software": None})
        return buf.getvalue()
    finally:
        plt.close(fig)


def write_figure(result: FigureResult, title: str, png_path: Path, csv_path: Path, keys_path: Path, decimals: int, size: Sequence[float], dpi: int) -> Dict[str, Any]:
    """Write the data CSV, its sidecar and the PNG; returns what the manifest records."""
    info = W.write_table_files(result.table, csv_path, keys_path, decimals)
    saved = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    changed = W.write_if_changed(png_path, render_png(result, saved, title, size, dpi))
    info["files"] = list(info["files"]) + [png_path]
    info["changed"] = bool(info["changed"] or changed)
    return info
