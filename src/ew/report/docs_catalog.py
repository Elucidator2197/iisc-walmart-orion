"""docs/DATA_CATALOG.md (AG8): the schema of every table of the stores of 25 Oct (data/store/), read from the footers of the parquet files and from nothing else: column names, types,
row counts and null counts. No value of any row is read, shown or saved, so no device name, serial number or person reaches the catalog. The weekly files of the locked weeks
(ew.cases.folds.locked_weeks) are not opened before the freeze marker exists; they are counted as not opened. A table is the weekly files of a folder (named like a week) or one parquet
file. The numbers are saved first, in docs/data_catalog_tables.csv and docs/data_catalog_columns.csv (all text, exactly as the document shows it), and the markdown is rendered from
those two files only; `verify` reads the stores again and compares. Settings: configs/catalog.yaml; every path comes from ew.core.paths; files are replaced only when their content changed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from ew.cases import folds as FO
from ew.core import config, paths
from ew.report import write as W
from ew.report.cell import format_number

WEEKLY, SINGLE = "weekly", "single"
TABLE_COLUMNS = ["table", "kind", "files", "first_week", "last_week", "rows", "column_count", "locked_files_not_opened"]
COLUMN_COLUMNS = ["table", "column", "type", "files_with_column", "files_in_table", "rows", "rows_with_statistics", "filled", "share_filled", "statistics"]


def settings() -> Dict[str, Any]:
    return config.load_section("catalog")["catalog"]


def store_root() -> Path:
    """data/store/ (the folder that holds fleet/ and tickets/)."""
    return paths.get_fleet_store().parent


@dataclass
class Footer:
    """What the footer of one parquet file says: its rows and, per column, the type and the null count (None = no statistics, or a column that holds lists or records)."""
    rows: int
    types: Dict[str, str]
    nulls: Dict[str, Optional[int]]


@dataclass
class TableFiles:
    """The files of one table of the store and the weekly files of locked weeks that were left unopened."""
    name: str
    kind: str
    files: List[Path] = field(default_factory=list)
    locked_not_opened: int = 0


def read_footer(path: Path) -> Footer:
    """Rows, column types and null counts from the footer of a parquet file; no row is read."""
    pf = pq.ParquetFile(path)
    try:
        md, schema = pf.metadata, pf.schema_arrow
        flat = [f.name for f in schema if not pa.types.is_nested(f.type)]
        nulls: Dict[str, Optional[int]] = {name: 0 for name in flat}
        for g in range(md.num_row_groups):
            group = md.row_group(g)
            seen = set()
            for c in range(group.num_columns):
                chunk = group.column(c)
                name = chunk.path_in_schema
                if name not in nulls:
                    continue
                seen.add(name)
                st = chunk.statistics
                if st is None or not st.has_null_count or nulls[name] is None:
                    nulls[name] = None
                else:
                    nulls[name] = int(nulls[name]) + int(st.null_count)
            for name in flat:
                if name not in seen:
                    nulls[name] = None
        return Footer(int(md.num_rows), {f.name: str(f.type) for f in schema}, {f.name: nulls.get(f.name) for f in schema})
    finally:
        pf.close()


def find_tables(store: Path, cfg: Dict[str, Any]) -> List[TableFiles]:
    """The tables under `store`: the weekly files of a folder are one table, every other parquet file is a table of its own. A weekly file of a locked week is not opened
    before the freeze marker exists (it is counted)."""
    weekly = re.compile(cfg["file_stem_weeks"])
    locked = set() if FO.frozen() else set(FO.locked_weeks())
    by_folder: Dict[str, List[Path]] = {}
    for f in sorted(store.rglob("*.parquet")):
        by_folder.setdefault(f.parent.relative_to(store).as_posix(), []).append(f)
    out: List[TableFiles] = []
    for folder, files in by_folder.items():
        prefix = "" if folder == "." else folder + "/"
        weekly_table = TableFiles(f"{prefix}{cfg['week_placeholder']}.parquet", WEEKLY)
        for f in files:
            if not weekly.match(f.stem):
                out.append(TableFiles(f"{prefix}{f.name}", SINGLE, [f]))
            elif f.stem in locked:
                weekly_table.locked_not_opened += 1
            else:
                weekly_table.files.append(f)
        if weekly_table.files or weekly_table.locked_not_opened:
            out.append(weekly_table)
    return sorted(out, key=lambda t: t.name)


def _column_row(table: str, name: str, a: Dict[str, Any], files_in_table: int, cfg: Dict[str, Any]) -> List[str]:
    """One line of the columns file from the totals of one column over the files of its table."""
    share = format_number(a["filled"] / a["stat_rows"], int(cfg["decimals"])) if a["stat_rows"] else cfg["na_text"]
    scope = cfg["scope_words"]["all" if a["stat_files"] == a["files"] else "none" if a["stat_files"] == 0 else "some"]
    return [table, name, cfg["type_separator"].join(a["types"]), str(a["files"]), str(files_in_table), str(a["rows"]), str(a["stat_rows"]), str(a["filled"]), share, scope]


def scan(store: Optional[Path] = None, cfg: Optional[Dict[str, Any]] = None) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Read the footers of every table of the store; returns the tables frame and the columns frame (all text, as saved). An absent store gives two empty frames."""
    cfg = cfg or settings()
    store = store or store_root()
    table_rows: List[List[str]] = []
    column_rows: List[List[str]] = []
    for t in (find_tables(store, cfg) if store.is_dir() else []):
        footers = [read_footer(f) for f in t.files]
        totals: Dict[str, Dict[str, Any]] = {}
        for ft in footers:
            for name, typ in ft.types.items():
                a = totals.setdefault(name, {"types": [], "files": 0, "rows": 0, "stat_files": 0, "stat_rows": 0, "filled": 0})
                if typ not in a["types"]:
                    a["types"].append(typ)
                a["files"] += 1
                a["rows"] += ft.rows
                nulls = ft.nulls[name]
                if nulls is not None:
                    a["stat_files"] += 1
                    a["stat_rows"] += ft.rows
                    a["filled"] += ft.rows - nulls
        stems = sorted(f.stem for f in t.files) if t.kind == WEEKLY else []
        table_rows.append([t.name, t.kind, str(len(footers)), stems[0] if stems else "", stems[-1] if stems else "", str(sum(ft.rows for ft in footers)), str(len(totals)),
                           str(t.locked_not_opened)])
        column_rows += [_column_row(t.name, name, a, len(footers), cfg) for name, a in totals.items()]
    return pd.DataFrame(table_rows, columns=TABLE_COLUMNS, dtype=str), pd.DataFrame(column_rows, columns=COLUMN_COLUMNS, dtype=str)


def _cell(text: str) -> str:
    return str(text).replace("|", "\\|")


def render(tables: pd.DataFrame, columns: pd.DataFrame, cfg: Optional[Dict[str, Any]] = None) -> str:
    """The text of DATA_CATALOG.md, from the two saved frames only."""
    cfg = cfg or settings()
    out = ["# Data catalog", "", " ".join(str(cfg["header"]).split()), "", " ".join(str(cfg["tables_note"]).split()), "", "## Tables", ""]
    if tables.empty:
        out += ["No parquet file was found in the store.", ""]
    else:
        out += ["| table | kind | files | weeks | rows | columns | locked-week files not opened |", "|---|---|---|---|---|---|---|"]
        out += [f"| `{t.table}` | {t.kind} | {t.files} | {t.first_week + ' to ' + t.last_week if t.first_week else '-'} | {t.rows} | {t.column_count} | {t.locked_files_not_opened} |"
                for t in tables.itertuples(index=False)] + [""]
    out += ["## Columns", ""]
    for t in tables.itertuples(index=False):
        mine = columns[columns["table"] == t.table]
        locked = f" {t.locked_files_not_opened} file(s) of locked weeks were not opened." if t.locked_files_not_opened != "0" else ""
        out += [f"### `{t.table}`", "", f"{t.files} file(s), {t.rows} rows, {t.column_count} columns.{locked}", ""]
        if mine.empty:
            out += ["No file of this table was opened.", ""]
            continue
        out += ["| column | type | in files | share filled | statistics |", "|---|---|---|---|---|"]
        out += [f"| `{c.column}` | {_cell(c.type)} | {c.files_with_column} of {c.files_in_table} | {c.share_filled} | {c.statistics} |" for c in mine.itertuples(index=False)] + [""]
    return "\n".join(out).rstrip() + "\n"


def write(store: Optional[Path] = None, cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Write docs/data_catalog_tables.csv, docs/data_catalog_columns.csv and docs/DATA_CATALOG.md (only when their content changed); returns the counts."""
    cfg = cfg or settings()
    tables, columns = scan(store, cfg)
    changed = W.write_if_changed(paths.get_data_catalog_tables_path(), W.csv_bytes(tables))
    changed = W.write_if_changed(paths.get_data_catalog_columns_path(), W.csv_bytes(columns)) or changed
    changed = W.write_if_changed(paths.get_data_catalog_path(), render(tables, columns, cfg)) or changed
    return {"tables": len(tables), "columns": len(columns), "files": int(tables["files"].astype(int).sum()) if len(tables) else 0,
            "locked_not_opened": int(tables["locked_files_not_opened"].astype(int).sum()) if len(tables) else 0, "changed": changed}


def _first_difference(now: str, saved: str) -> int:
    a, b = now.splitlines(), saved.splitlines()
    return next((i + 1 for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)) + 1)


def verify(store: Optional[Path] = None, cfg: Optional[Dict[str, Any]] = None) -> List[str]:
    """Read the stores again and compare with the two saved files, then render the document from the saved files and compare with the saved document; the list of what
    differs (empty = the catalog is the stores' catalog). A file that does not exist is a failure."""
    cfg = cfg or settings()
    saved = {"tables": paths.get_data_catalog_tables_path(), "columns": paths.get_data_catalog_columns_path()}
    doc = paths.get_data_catalog_path()
    missing = [p.name for p in (*saved.values(), doc) if not p.is_file()]
    if missing:
        return [f"{name} does not exist: run python -m ew docs" for name in missing]
    tables, columns = scan(store, cfg)
    failures: List[str] = []
    for key, frame in (("tables", tables), ("columns", columns)):
        now, text = W.csv_bytes(frame).decode("utf-8"), saved[key].read_text(encoding="utf-8")
        if now != text:
            failures.append(f"{saved[key].name} differs from a fresh read of the stores (first difference at line {_first_difference(now, text)})")
    read = {k: pd.read_csv(p, dtype=str, keep_default_na=False) for k, p in saved.items()}
    now_doc, saved_doc = render(read["tables"], read["columns"], cfg), doc.read_text(encoding="utf-8")
    if now_doc != saved_doc:
        failures.append(f"{doc.name} is not the rendering of the two saved CSV files (first difference at line {_first_difference(now_doc, saved_doc)})")
    return failures
