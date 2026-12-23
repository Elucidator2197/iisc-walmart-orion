"""Numbers read from the files of results/ that are not stored rows (gate G7): the columns of a CSV file (the EDA checks) and a value of a JSON file (a winner file, the
graph counts). The builders make their Cells with these functions and gate G7 repeats the same functions on the cited file, so a number and its check cannot differ.

CSV operations (the cell's `op`, its `metric` is the column): csv_count (rows; `metric` may be `column=value` to count the rows where that column holds the value), csv_true
(rows where a column is True), csv_max, csv_min, csv_max_abs (the largest absolute value). JSON: a dotted pointer, lists as name[3] (`settings[2].mcnemar_p`).
Nothing here writes anything.
"""

from __future__ import annotations

import re
from typing import Any, Optional

import pandas as pd

from ew.report.cell import Cell, cell

_SEGMENT = re.compile(r"^([^\[\]]+)((?:\[\d+\])*)$")


def csv_value(df: pd.DataFrame, op: str, metric: str = "") -> Optional[float]:
    """The value of a CSV operation; None when the column holds no number (an empty or all-missing column)."""
    if op == "csv_count":
        if not metric:
            return int(len(df))
        column, value = metric.split("=", 1)
        return int((df[column].astype(str) == value).sum())
    if op == "csv_true":
        return int((df[metric].astype(str).str.lower() == "true").sum())
    x = pd.to_numeric(df[metric], errors="coerce").dropna()
    if x.empty:
        return None
    if op == "csv_max":
        return float(x.max())
    if op == "csv_min":
        return float(x.min())
    if op == "csv_max_abs":
        return float(x.abs().max())
    raise ValueError(f"unknown CSV operation {op!r}")


def csv_cell(df: Optional[pd.DataFrame], relative: str, op: str, metric: str, how: str) -> Optional[Cell]:
    """A Cell of a CSV operation citing `csv:<relative>`; None when the file is missing or the column holds no number."""
    if df is None:
        return None
    try:
        v = csv_value(df, op, metric)
    except KeyError:
        return None
    return None if v is None else cell(v, [f"csv:{relative}"], how, op, metric)


def pointer_value(obj: Any, pointer: str) -> Any:
    """The value a dotted pointer names inside parsed JSON; KeyError / IndexError when it names nothing."""
    cur = obj
    for seg in pointer.split("."):
        m = _SEGMENT.match(seg)
        if not m:
            raise KeyError(f"bad pointer segment {seg!r} in {pointer!r}")
        cur = cur[m.group(1)]
        for i in re.findall(r"\[(\d+)\]", m.group(2)):
            cur = cur[int(i)]
    return cur


def file_cell(obj: Any, relative: str, pointer: str, how: str) -> Optional[Cell]:
    """A Cell of a number of a JSON file, citing `file:<relative>#<pointer>`; None when the pointer names no finite number."""
    try:
        v = pointer_value(obj, pointer)
    except (KeyError, IndexError, TypeError):
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v or v in (float("inf"), float("-inf")):
        return None
    return cell(v, [f"file:{relative}#{pointer}"], how, "file", pointer)
