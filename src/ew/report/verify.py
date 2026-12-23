"""Gate G7: every number in a report table or figure has the stored rows behind it. The check reads what `make report` saved (the manifest, each data CSV and its sidecar) and
the results of results/, and nothing else; it does not trust the builders.

For every built item: (1) every cell of the data CSV that reads as a number has exactly one sidecar entry (same row, column and text), and every sidecar entry points at such a
cell; (2) every key of an entry names exactly one stored row of the contest (`<contest>:<key prefix>`, at the scales the item may cite), a JSON file and pointer
(`file:<path>#<pointer>`) or a CSV file (`csv:<path>`), and a row cited by a results table counts (status ok, current hashes) while a row cited by a table of jobs may have any
status of the current hashes; (3) the operation of the entry (mean over folds, mean, sum, count, min, max, value, file, csv) is repeated on the cited rows or file and must give
the number shown at the precision shown. An entry with no operation (a ratio, a rank, an interval, a test) is checked for (1) and (2) only.
Files of reports/tables and reports/figures that the manifest does not list are reported as orphans and never deleted. The result is one line per item and one line per failure,
saved as reports/g7_check.csv (ew.core.paths.get_report_check_path). Settings: configs/report.yaml.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

from ew.core import paths
from ew.report import aggregate as AG
from ew.report import files as FL
from ew.report.cell import is_number_text, matches_text
from ew.report.manifest import BUILT
from ew.report.sources import Sources
from ew.report.table import KEY_SEPARATOR

CHECK_COLUMNS = ["kind", "id", "status", "numeric_cells", "sidecar_entries", "cited_keys", "rederived", "failures", "row", "column", "reason"]
OK, FAIL, ORPHAN = "ok", "fail", "orphan"


class Resolver:
    """Finds the stored row a citation names, at the scales an item may cite."""

    def __init__(self, src: Sources):
        self.src = src
        self._frames: Dict[Tuple[str, Tuple[str, ...]], pd.DataFrame] = {}
        self._index: Dict[Tuple[str, Tuple[str, ...]], Dict[str, List[int]]] = {}

    def _frame(self, store: str, scales: Tuple[str, ...]) -> pd.DataFrame:
        k = (store, scales)
        if k not in self._frames:
            if store == self.src.locked_store():
                parts = [self.src.locked(only_ok=False)]
            else:
                parts = [self.src.everything(store, sc) for sc in scales]
            parts = [p for p in parts if len(p)]
            f = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["cite", "reason"])
            idx: Dict[str, List[int]] = defaultdict(list)
            for i, c in enumerate(f["cite"]):
                idx[c].append(i)
            self._frames[k], self._index[k] = f, idx
        return self._frames[k]

    def row(self, key: str, scales: Tuple[str, ...], uses: str) -> Tuple[Optional[pd.Series], str]:
        """(the stored row, "") or (None, why not)."""
        store = key.rsplit(":", 1)[0]
        f = self._frame(store, scales)
        hits = self._index[(store, scales)].get(key, [])
        if not hits:
            return None, f"no stored row {key} in {store} at scale {'/'.join(scales)}"
        if len(hits) > 1:
            return None, f"the key {key} names {len(hits)} rows"
        r = f.iloc[hits[0]]
        reason = str(r["reason"])
        if uses == "counted" and reason != "":
            return None, f"the row {key} does not count: {reason}"
        if uses == "stored" and reason.endswith("hash differs"):
            return None, f"the row {key} is of other hashes: {reason}"
        return r, ""


def rederive(op: str, metric: str, rows: List[pd.Series]) -> Tuple[Optional[float], str]:
    """The number an operation gives on the cited rows; (None, why) when a cited row has no value for the metric."""
    vals: List[Tuple[pd.Series, float]] = []
    for r in rows:
        v = AG.value_of(r, metric)
        if v is None:
            return None, f"the cited row {r['cite']} has no value for {metric}"
        vals.append((r, v))
    if not vals:
        return None, "no cited row"
    nums = [v for _, v in vals]
    if op == "mean_folds":
        per: Dict[str, List[float]] = defaultdict(list)
        for r, v in vals:
            per[str(r["fold"])].append(v)
        return float(np.mean([np.mean(x) for x in per.values()])), ""
    if op == "mean_rows":
        return float(np.mean(nums)), ""
    if op == "sum":
        return float(np.sum(nums)), ""
    if op == "min":
        return float(np.min(nums)), ""
    if op == "max":
        return float(np.max(nums)), ""
    if op == "value":
        return (nums[0], "") if len(nums) == 1 else (None, f"a value cell cites {len(nums)} rows")
    return None, f"operation {op!r} cannot be repeated on rows"


class ItemCheck:
    """The checks of one built item."""

    def __init__(self, kind: str, item: pd.Series, scale: str, resolver: Resolver, src: Sources):
        self.kind, self.item, self.scale, self.resolver, self.src = kind, item, scale, resolver, src
        self.failures: List[Dict[str, str]] = []
        self.entries = self.cited = self.derived = 0

    def fail(self, row: Any, column: Any, reason: str) -> None:
        self.failures.append({"row": str(row), "column": str(column), "reason": reason})

    def run(self) -> None:
        base = paths.get_report_dir(self.scale)
        data_path, keys_path = base / self.item["data_file"], base / self.item["keys_file"]
        for p, what in ((data_path, "data file"), (keys_path, "sidecar file")):
            if not p.is_file():
                self.fail("", "", f"the {what} {p.name} is missing")
                return
        data = pd.read_csv(data_path, dtype=str, keep_default_na=False)
        side = pd.read_csv(keys_path, dtype=str, keep_default_na=False)
        numeric = {(str(i), c): data.at[i, c] for i in data.index for c in data.columns if data.at[i, c].strip() != "" and is_number_text(data.at[i, c])}
        entries: Dict[Tuple[str, str], pd.Series] = {}
        for _, e in side.iterrows():
            k = (str(e["row"]), str(e["column"]))
            if k in entries:
                self.fail(*k, "two sidecar entries for one cell")
            entries[k] = e
        self.entries = len(entries)
        for k, text in numeric.items():
            if k not in entries:
                self.fail(*k, f"numeric cell {text!r} has no sidecar entry")
        scales = tuple(self.item["scales"].split(";")) if self.item["scales"] else (self.scale,)
        seen_keys: Dict[str, None] = {}
        for k, e in entries.items():
            if k not in numeric:
                self.fail(*k, "a sidecar entry points at a cell that is not a number")
                continue
            if numeric[k] != str(e["value"]):
                self.fail(*k, f"the table shows {numeric[k]!r} but the sidecar says {e['value']!r}")
            keys = [x for x in str(e["keys"]).split(KEY_SEPARATOR) if x]
            if not keys:
                self.fail(*k, "the entry cites no key")
                continue
            seen_keys.update(dict.fromkeys(keys))
            self._entry(k, e, keys, scales, numeric[k])
        self.cited = len(seen_keys)

    def _entry(self, k: Tuple[str, str], e: pd.Series, keys: List[str], scales: Tuple[str, ...], shown: str) -> None:
        op, metric = str(e["op"]), str(e["metric"])
        rows: List[pd.Series] = []
        resolvable = True
        for key in keys:
            if key.startswith("file:"):
                path, _, pointer = key[5:].partition("#")
                body = self.src.json_file(path)
                if body is None:
                    self.fail(*k, f"the file {path} is not in results/")
                    resolvable = False
                    continue
                try:
                    value = FL.pointer_value(body, pointer)
                except (KeyError, IndexError, TypeError):
                    self.fail(*k, f"{path} has nothing at {pointer}")
                    resolvable = False
                    continue
                if op == "file":
                    self.derived += 1
                    if not (isinstance(value, (int, float)) and not isinstance(value, bool) and matches_text(shown, value)):
                        self.fail(*k, f"the file {path} holds {value!r} at {pointer}, the table shows {shown!r}")
            elif key.startswith("csv:"):
                path = key[4:]
                df = self.src.csv_file(path)
                if df is None:
                    self.fail(*k, f"the file {path} is not in results/")
                    resolvable = False
                    continue
                if op.startswith("csv_"):
                    self.derived += 1
                    try:
                        value = FL.csv_value(df, op, metric)
                    except KeyError:
                        self.fail(*k, f"{path} has no column for {metric!r}")
                        continue
                    if value is None or not matches_text(shown, value):
                        self.fail(*k, f"{op} of {metric!r} in {path} is {value!r}, the table shows {shown!r}")
            else:
                r, why = self.resolver.row(key, scales, str(self.item["uses"]))
                if r is None:
                    self.fail(*k, why)
                    resolvable = False
                else:
                    rows.append(r)
        if op in ("mean_folds", "mean_rows", "sum", "min", "max", "value") and resolvable and rows:
            self.derived += 1
            value, why = rederive(op, metric, rows)
            if value is None:
                self.fail(*k, why)
            elif not matches_text(shown, value):
                self.fail(*k, f"{op} of {metric} over the cited rows is {value!r}, the table shows {shown!r}")
        elif op == "count" and resolvable and rows:
            self.derived += 1
            if not matches_text(shown, len(rows)):
                self.fail(*k, f"{len(rows)} rows are cited, the table shows {shown!r}")


def orphans(scale: str, manifest: pd.DataFrame) -> List[str]:
    """Files of reports/tables and reports/figures that no built item of the manifest lists (never deleted)."""
    base = paths.get_report_dir(scale)
    listed = set()
    for c in ("data_file", "keys_file", "image_file"):
        listed.update(x for x in manifest[c] if x)
    out = []
    for folder in (paths.get_report_tables_dir(scale), paths.get_report_figures_dir(scale)):
        if folder.is_dir():
            out += [p.relative_to(base).as_posix() for p in sorted(folder.iterdir()) if p.is_file() and p.relative_to(base).as_posix() not in listed and not p.name.endswith(".tmp")]
    return out


def verify(scale: str, src: Sources, manifest: pd.DataFrame) -> pd.DataFrame:
    """The G7 check of a report: one line per built item (status ok or fail, the counts) and one line per failure and per orphan file."""
    resolver = Resolver(src)
    lines: List[Dict[str, Any]] = []
    for _, item in manifest.iterrows():
        if item["status"] != BUILT:
            continue
        chk = ItemCheck(str(item["kind"]), item, scale, resolver, src)
        chk.run()
        lines.append({"kind": item["kind"], "id": item["id"], "status": FAIL if chk.failures else OK, "numeric_cells": item["numeric_cells"], "sidecar_entries": chk.entries,
                      "cited_keys": chk.cited, "rederived": chk.derived, "failures": len(chk.failures), "row": "", "column": "", "reason": ""})
        lines += [{"kind": item["kind"], "id": item["id"], "status": FAIL, "numeric_cells": "", "sidecar_entries": "", "cited_keys": "", "rederived": "", "failures": "", **f}
                  for f in chk.failures]
    for name in orphans(scale, manifest):
        lines.append({"kind": "file", "id": name, "status": ORPHAN, "numeric_cells": "", "sidecar_entries": "", "cited_keys": "", "rederived": "", "failures": "", "row": "", "column": "",
                      "reason": "not listed in the manifest; left in place (nothing is deleted)"})
    return pd.DataFrame(lines, columns=CHECK_COLUMNS, dtype=str).fillna("")


def passed(check: pd.DataFrame) -> bool:
    """True when no item failed."""
    return not (check["status"] == FAIL).any() if len(check) else True
