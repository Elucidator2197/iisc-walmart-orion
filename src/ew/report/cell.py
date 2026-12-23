"""A number in a report (gate G7): a `Cell` holds the value, the stored rows it was worked out from (their keys), a sentence saying how, and, where the working is simple,
the operation that gate G7 repeats on those rows (`op`, `metric`).

Citations (`keys`), all of them resolved by ew.report.verify:
  <contest>:<key prefix>       a stored row of results/<contest>/ (the first `key_chars` characters of its key; a prefix that names two rows is refused)
  file:<path under results/>#<pointer>   a number of a JSON file of results/ (a winner file, graph_counts.json); the pointer is dotted, lists as name[3]
  csv:<path under results/>    a CSV file of results/ as a whole (the EDA checks); the operation names the column
Operations the gate repeats: mean_folds (mean over folds of the mean over seeds of a metric), mean_rows, sum, count, min, max, value (the one cited row), file, csv_count,
csv_true, csv_max, csv_min, csv_max_abs (ew.report.files); "" = a number worked out from several of these (a ratio, a rank, an interval, a test): the gate checks that its
rows exist and count, not its value. A metric may be a dotted path (`tier_high.tp`) or a sum or difference of paths written with spaces around the sign (`roc_auc - best_single_auc_all_rows`).
`NotBuilt` is what a builder raises when results/ does not hold what its table or figure needs; its message is the reason shown in the manifest and in docs/RESULTS.md.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, Optional, Tuple, Union

import numpy as np

from ew.core import config

_CFG = config.load_section("report")["report"]
REPORT_DECIMALS = int(_CFG["decimals"])
SMALL_DIGITS = int(_CFG["small_value_digits"])            # digits after the point of a number written in scientific form (a p-value of 7e-9 is not written 0.0000)

OPS = ("mean_folds", "mean_rows", "sum", "count", "min", "max", "value", "file", "csv_count", "csv_true", "csv_max", "csv_min", "csv_max_abs", "")


class NotBuilt(Exception):
    """A table or figure that cannot be built from what results/ holds. The message is the reason; nothing is filled in by hand."""


@dataclass(frozen=True)
class Cell:
    """One number of a table: value, the rows behind it, how it was worked out, and the operation gate G7 repeats (see the module text)."""
    value: Union[int, float]
    keys: Tuple[str, ...]
    how: str
    op: str = ""
    metric: str = ""
    decimals: Optional[int] = None          # None = the report's decimals; a count that is averaged is written with fewer


def number(value) -> Union[int, float]:
    """A plain Python int or float from a numpy or Python number; a bool, NaN or infinity is refused (write the text n/a instead)."""
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.integer, np.floating)):
        raise TypeError(f"a number cell needs a number, got {type(value).__name__}")
    if isinstance(value, (int, np.integer)):
        return int(value)
    v = float(value)
    if not math.isfinite(v):
        raise ValueError("a number cell cannot hold NaN or infinity: write the text n/a")
    return v


def cell(value, keys: Iterable[str], how: str, op: str = "", metric: str = "", decimals: Optional[int] = None) -> Cell:
    """A checked Cell: a finite number, at least one cited row, a known operation. Duplicated keys are cited once, in order."""
    ks = tuple(dict.fromkeys(str(k) for k in keys))
    if not ks:
        raise ValueError("a number in a report needs the stored rows it comes from: no key given")
    if op not in OPS:
        raise ValueError(f"unknown operation {op!r}")
    if op and not metric and op not in ("count", "csv_count"):
        raise ValueError(f"operation {op!r} needs a metric")
    return Cell(number(value), ks, how, op, metric, decimals)


def format_number(value: Union[int, float], decimals: int) -> str:
    """The text of a number in a table: an integer as it is, any other number with `decimals` decimals (no negative zero). With the report's own decimals, a number that
    is not zero but smaller than the last decimal is written in scientific form (`7.45e-09`), so a small p-value is not shown as zero."""
    if isinstance(value, int):
        return str(value)
    if decimals == REPORT_DECIMALS and value != 0.0 and abs(value) < 10.0 ** (-decimals):
        return f"{value:.{SMALL_DIGITS}e}"
    text = f"{value:.{decimals}f}"
    return text[1:] if text.startswith("-") and float(text) == 0.0 else text


def matches_text(text: str, value: Union[int, float]) -> bool:
    """True when a table text is `value` written at the precision the text itself shows (decimals of a fixed number, mantissa digits of a scientific one)."""
    t = str(text).strip()
    if not is_number_text(t):
        return False
    low = t.lower()
    if "e" in low:
        mantissa = low.split("e")[0]
        digits = len(mantissa.split(".")[1]) if "." in mantissa else 0
        return f"{float(value):.{digits}e}" == low
    digits = len(low.split(".")[1]) if "." in low else 0
    shown = f"{float(value):.{digits}f}"
    shown = shown[1:] if shown.startswith("-") and float(shown) == 0.0 else shown
    return shown == low


def is_number_text(text: str) -> bool:
    """True when a table cell reads as a finite number (the cells gate G7 checks)."""
    try:
        return math.isfinite(float(text))
    except (TypeError, ValueError):
        return False
