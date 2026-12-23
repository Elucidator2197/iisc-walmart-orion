"""A table of a report: rows of text and `Cell`s. A number can only enter a table as a Cell, so it always carries the stored rows behind it (gate G7); the table writes
two CSV files, the table itself and its sidecar (`<table>.keys.csv`: one line per numeric cell with its row index, column, value, cited keys, how, operation and metric).

`uses` says which rows the table may cite: "counted" (status ok and the current hashes: the results tables) or "stored" (any status, current hashes: the tables that count jobs) or "record" (any status and any hashes: the table that counts every stored row, stale ones included).
`scales` says which scales the cited rows may have (the report's own scale; the dev-to-full table also cites dev rows). Both go to the manifest and are checked by gate G7.
Nothing here reads results/.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

import pandas as pd

from ew.report.cell import Cell, format_number

SIDECAR_COLUMNS = ["row", "column", "value", "keys", "how", "op", "metric"]
KEY_SEPARATOR = ";"


class Table:
    """Rows of text and Cells with a title, a note and the rule for the rows it may cite."""

    def __init__(self, table_id: str, title: str, note: str = "", uses: str = "counted", scales: Optional[Sequence[str]] = None):
        if uses not in ("counted", "stored", "record"):
            raise ValueError("uses is counted, stored or record")
        self.id, self.title, self.note, self.uses = table_id, title, note, uses
        self.scales = tuple(scales) if scales else ()
        self.rows: List[Dict[str, Union[str, Cell]]] = []
        self.columns: List[str] = []

    def add(self, **cells: Union[str, Cell, None]) -> None:
        """Add one row. A value is text, a Cell or None (an empty cell); a bare number is refused: it would have no rows behind it."""
        row: Dict[str, Union[str, Cell]] = {}
        for name, v in cells.items():
            if v is None:
                v = ""
            if not isinstance(v, (str, Cell)):
                raise TypeError(f"column {name!r}: a table holds text or a Cell, not {type(v).__name__} (a number needs the rows it comes from)")
            if isinstance(v, str) and v.strip() and _reads_as_number(v):
                raise ValueError(f"column {name!r}: the text {v!r} reads as a number; write it as a Cell with its rows")
            row[name] = v
            if name not in self.columns:
                self.columns.append(name)
        self.rows.append(row)

    def empty(self) -> bool:
        return not self.rows

    def numeric_cells(self) -> int:
        return sum(isinstance(v, Cell) for r in self.rows for v in r.values())

    def cited(self) -> List[str]:
        """Every citation of the table, once, in order."""
        out: Dict[str, None] = {}
        for r in self.rows:
            for v in r.values():
                if isinstance(v, Cell):
                    out.update(dict.fromkeys(v.keys))
        return list(out)

    def frame(self, decimals: int) -> pd.DataFrame:
        """The table as text (what the CSV holds)."""
        data = [[_text(r[c], decimals) if isinstance(r.get(c), Cell) else str(r.get(c, "")) for c in self.columns] for r in self.rows]
        return pd.DataFrame(data, columns=self.columns, dtype=str)

    def sidecar(self, decimals: int) -> pd.DataFrame:
        """One line per numeric cell: where it is, what it says, and the rows behind it."""
        recs: List[Tuple[Any, ...]] = []
        for i, r in enumerate(self.rows):
            for c in self.columns:
                v = r.get(c)
                if isinstance(v, Cell):
                    recs.append((i, c, _text(v, decimals), KEY_SEPARATOR.join(v.keys), v.how, v.op, v.metric))
        return pd.DataFrame(recs, columns=SIDECAR_COLUMNS, dtype=str)


def _text(c: Cell, decimals: int) -> str:
    return format_number(c.value, decimals if c.decimals is None else c.decimals)


def _reads_as_number(text: str) -> bool:
    try:
        float(text)
        return text.strip().lower() not in ("nan", "inf", "-inf", "infinity", "-infinity")
    except ValueError:
        return False


def render_markdown(df: pd.DataFrame, max_rows: Optional[int] = None) -> List[str]:
    """The lines of a pipe table of a text frame (the rows of docs/RESULTS.md); an empty frame gives one line."""
    if df.empty and not len(df.columns):
        return ["(no rows)"]
    cols = list(df.columns)
    head = "| " + " | ".join(cols) + " |"
    sep = "|" + "---|" * len(cols)
    shown = df if max_rows is None else df.head(max_rows)
    body = ["| " + " | ".join(str(v).replace("|", "/").replace("\n", " ") for v in row) + " |" for row in shown.itertuples(index=False)]
    return [head, sep] + body
