"""Means over seeds and folds with the keys of the rows behind them, and the Cells the builders put in tables (gate G7).

The rule is the one of ew.contest.selector.setting_table: the value of a fold is the mean over seeds of a metric; the value of a setting is the mean over folds. A row with no
value for the metric (a fold that cannot be scored) is left out and is not cited. A metric is a dotted path into the stored metrics (`tier_high.tp`), `col.<name>` for a column of
the stored row (`col.seconds`, `col.n_valid`), or a sum or difference of such paths with spaces around the sign (`roc_auc - best_single_auc_all_rows`).
Nothing here reads results/: it works on the parsed rows of ew.report.sources.
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import config
from ew.report.cell import Cell, cell

_TERMS = re.compile(r"\s+([+-])\s+")
_CFG = config.load_section("report")["report"]
COUNT_METRICS = set(_CFG["count_metrics"])             # metrics that count things: a mean of them is written with `count_decimals` decimals
COUNT_DECIMALS = int(_CFG["count_decimals"])


def decimals_for(metric: str) -> Optional[int]:
    """The decimals of a mean of this metric: `count_decimals` when every term of the expression counts things, else None (the report's decimals)."""
    terms = [t for i, t in enumerate(_TERMS.split(metric.strip())) if i % 2 == 0]
    return COUNT_DECIMALS if terms and all(t.split(".")[-1] in COUNT_METRICS for t in terms) else None


def _lookup(d: Any, path: str) -> Any:
    cur = d
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _usable(v: Any) -> bool:
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, (bool, np.bool_)) and math.isfinite(float(v))


def value_of(row: Any, expr: str) -> Optional[float]:
    """The value of a metric expression for one row (a namedtuple of itertuples or a Series); None when any term is missing or not a finite number."""
    parts = _TERMS.split(expr.strip())
    total, sign = 0.0, 1.0
    for i, part in enumerate(parts):
        if i % 2 == 1:
            sign = 1.0 if part == "+" else -1.0
            continue
        if part.startswith("col."):
            v = row[part[4:]] if isinstance(row, pd.Series) else getattr(row, part[4:], None)
        elif part.startswith("setting."):                      # a value of the row's setting (a hyper-parameter), e.g. setting.C (EXTENDED_GRIDS: the edge_winners table)
            st = row["setting"] if isinstance(row, pd.Series) else getattr(row, "setting", None)
            v = st.get(part[8:]) if isinstance(st, dict) else None
        else:
            m = row["m"] if isinstance(row, pd.Series) else row.m
            v = _lookup(m, part)
        if not _usable(v):
            return None
        total += sign * float(v)
    return total


def valued(rows: pd.DataFrame, metric: str) -> List[Tuple[Any, float]]:
    """[(row, value)] of the rows that have a value for the metric."""
    out = []
    for r in rows.itertuples(index=False):
        v = value_of(r, metric)
        if v is not None:
            out.append((r, v))
    return out


def fold_means(rows: pd.DataFrame, metric: str) -> Dict[str, Tuple[float, List[str]]]:
    """{fold: (mean over seeds, cites)} of a metric, folds in order."""
    per: Dict[str, List[Tuple[float, str]]] = {}
    for r, v in valued(rows, metric):
        per.setdefault(str(r.fold), []).append((v, r.cite))
    return {f: (float(np.mean([v for v, _ in vs])), [c for _, c in vs]) for f, vs in sorted(per.items())}


def mean_over_folds(rows: pd.DataFrame, metric: str) -> Optional[Tuple[float, List[str], int]]:
    """(mean over folds of the fold means, cites of every row that contributed, number of folds), or None when no row has a value."""
    fm = fold_means(rows, metric)
    if not fm:
        return None
    cites = [c for _, cs in fm.values() for c in cs]
    return float(np.mean([v for v, _ in fm.values()])), cites, len(fm)


def mean_cell(rows: pd.DataFrame, metric: str, how: Optional[str] = None, decimals: Optional[int] = None) -> Optional[Cell]:
    """The mean over folds (of the mean over seeds) of a metric as a Cell; None when the rows have no value for it. `decimals` overrides the decimals of the metric."""
    got = mean_over_folds(rows, metric)
    if got is None:
        return None
    value, cites, n = got
    return cell(value, cites, how or f"mean over {n} fold(s) of the mean over seeds of {metric}", "mean_folds", metric, decimals if decimals is not None else decimals_for(metric))


def mean_rows_cell(rows: pd.DataFrame, metric: str, how: Optional[str] = None) -> Optional[Cell]:
    """The plain mean over rows of a metric (a time or a size) as a Cell."""
    vs = valued(rows, metric)
    if not vs:
        return None
    return cell(float(np.mean([v for _, v in vs])), [r.cite for r, _ in vs], how or f"mean over the stored rows of {metric}", "mean_rows", metric, decimals_for(metric))


def sum_cell(rows: pd.DataFrame, metric: str, how: Optional[str] = None) -> Optional[Cell]:
    vs = valued(rows, metric)
    if not vs:
        return None
    total = float(np.sum([v for _, v in vs]))
    value: Any = int(round(total)) if all(float(v).is_integer() for _, v in vs) else total
    return cell(value, [r.cite for r, _ in vs], how or f"sum over the stored rows of {metric}", "sum", metric)


def count_cell(rows: pd.DataFrame, how: str) -> Optional[Cell]:
    """The number of rows as a Cell; None for no row."""
    if rows is None or len(rows) == 0:
        return None
    return cell(len(rows), list(rows["cite"]), how, "count")


def extreme_cell(rows: pd.DataFrame, metric: str, which: str, how: Optional[str] = None) -> Optional[Cell]:
    vs = valued(rows, metric)
    if not vs:
        return None
    pick = (max if which == "max" else min)(vs, key=lambda t: t[1])
    value: Any = pick[1]
    return cell(value, [r.cite for r, _ in vs], how or f"{which} over the stored rows of {metric}", which, metric, decimals_for(metric))


def value_cell(row: Any, metric: str, how: Optional[str] = None) -> Optional[Cell]:
    """The value of one stored row as a Cell (a fold of a single run, a time, a size)."""
    v = value_of(row, metric)
    if v is None:
        return None
    if isinstance(row, pd.Series):
        c = row["cite"]
    else:
        c = row.cite
    as_int = float(v).is_integer() and decimals_for(metric) is not None
    return cell(int(v) if as_int else v, [c], how or f"{metric} of this stored row", "value", metric)


# ------------------------------------------------------------------------------------------------ settings
def setting_text(setting: Dict[str, Any]) -> str:
    """A setting as text: key=value pairs, sorted by key; (default) when there are none. Never a bare number."""
    if not setting:
        return "(default)"
    return ", ".join(f"{k}={_val(v)}" for k, v in sorted(setting.items()))


def _val(v: Any) -> str:
    if v is None:
        return "none"
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, (list, tuple)):
        return "(" + " ".join(_val(x) for x in v) + ")"
    return str(v)


def setting_stats(rows: pd.DataFrame, metric: str) -> List[Dict[str, Any]]:
    """One entry per (candidate, setting) among the rows: its rows, the mean over folds of `metric`, its fold means, cites and flags; best first (higher mean, then lower
    simplicity rank, then the setting text), the order of ew.contest.selector.rank."""
    if rows is None or len(rows) == 0:
        return []
    out: List[Dict[str, Any]] = []
    for (cand, sid), g in rows.groupby(["candidate", "sid"], sort=False):
        got = mean_over_folds(g, metric)
        if got is None:
            continue
        mean, cites, n = got
        first = g.iloc[0]
        out.append({"candidate": cand, "family": str(first["family"]), "sid": sid, "setting": first["setting"], "ref": bool(g["ref"].any()), "rank": int(first["rank"]),
                    "rows": g, "mean": mean, "folds": n, "fold_means": fold_means(g, metric), "cites": cites})
    return sorted(out, key=lambda e: (-round(e["mean"], 12), e["rank"], e["sid"]))


def best_setting(rows: pd.DataFrame, metric: str, candidate: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """The best setting of the rows (of one candidate when given) by the mean over folds of `metric`."""
    if candidate is not None and len(rows):
        rows = rows[rows["candidate"] == candidate]
    s = setting_stats(rows, metric)
    return s[0] if s else None


def of_setting(rows: pd.DataFrame, candidate: str, sid: str) -> pd.DataFrame:
    """The rows of one candidate and one setting (the setting as canonical JSON)."""
    if rows is None or len(rows) == 0:
        return rows
    return rows[(rows["candidate"] == candidate) & (rows["sid"] == sid)]


def folds_of(rows: pd.DataFrame) -> List[str]:
    return sorted({str(f) for f in rows["fold"]}) if rows is not None and len(rows) else []


def at_fold(rows: pd.DataFrame, fold: str) -> pd.DataFrame:
    return rows[rows["fold"].astype(str) == fold] if rows is not None and len(rows) else rows


def first_seed(rows: pd.DataFrame, seed: int) -> pd.DataFrame:
    """The rows of one seed (the lowest seed present when `seed` has no row): predictions are drawn and bracketed from one seed so the reader can follow them."""
    if rows is None or len(rows) == 0:
        return rows
    have = sorted({int(s) for s in rows["seed"]})
    use = seed if seed in have else have[0]
    return rows[rows["seed"].astype(int) == use]
