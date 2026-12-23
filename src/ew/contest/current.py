"""Which stored rows count as results (AG8 decision 2, b and c).

A stored row counts only when
  1. its status is ok: a failed, skipped or trimmed row stays in results/ as a record of what happened but is never a result; a later ok run of the same job
     (same job key) is stored beside it and is the one that counts; and
  2. its code hash, config hash and frame hash are the current ones: the code of its candidate and of the engine, the settings that decide what a row holds
     (ew.core.hashing.config_hash) and the frame of its scale and variant, all as they are now. A row of other hashes is stale: it stays in results/ (nothing is
     deleted) but the selector, the contest reports and every table of `make report` ignore it.

`Current` knows the three current hashes of one contest (ContestRunner.current(); `for_contest` builds one without starting a run and without writing anything).
`reasons` gives, per row, why it does not count (empty text = it counts); `annotate` adds the columns `counts` and `not_counted`; `counted` keeps the rows that count.
With no `Current` only rule 1 can be applied.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, Optional, Tuple

import pandas as pd

HASH_COLUMNS = ("code_hash", "config_hash", "frame_hash")


class Current:
    """The current code, config and frame hash of one contest."""

    def __init__(self, contest: str, code_hash_of: Callable[[str], str], config_hash: str,
                 frame_hash_of: Callable[[str, Dict[str, Any]], str]):
        self.contest = contest
        self.config_hash = str(config_hash)
        self._code_hash_of = code_hash_of
        self._frame_hash_of = frame_hash_of
        self._code: Dict[str, str] = {}
        self._frame: Dict[Tuple[str, str], Optional[str]] = {}

    def code_hash(self, candidate: str) -> str:
        if candidate not in self._code:
            self._code[candidate] = str(self._code_hash_of(candidate))
        return self._code[candidate]

    def frame_hash(self, scale: str, variant_json: str) -> Optional[str]:
        """The frame hash of (scale, variant), or None when it cannot be worked out (the rows of that frame then do not count)."""
        k = (str(scale), str(variant_json))
        if k not in self._frame:
            try:
                self._frame[k] = str(self._frame_hash_of(k[0], json.loads(k[1]) if k[1] else {}))
            except Exception:
                self._frame[k] = None
        return self._frame[k]


def reasons(rows: pd.DataFrame, current: Optional[Current] = None, status_only: bool = False) -> pd.Series:
    """Per row: "" when it counts, else the reason it does not (`status failed`, `code hash differs`, `config hash differs`, `frame hash differs`).

    status_only=True applies rule 1 only; the default also applies rule 2 when a `Current` is given.
    """
    if rows is None or len(rows) == 0:
        return pd.Series([], dtype=object)
    status = rows["status"].astype(str).str.lower().tolist()
    out = []
    if current is None or status_only:
        out = [f"status {s}" if s != "ok" else "" for s in status]
        return pd.Series(out, index=rows.index, dtype=object)
    cand, scale = rows["candidate"].astype(str).tolist(), rows["scale"].astype(str).tolist()
    variant = rows["variant_json"].astype(str).tolist()
    code, config, frame = (rows[c].astype(str).tolist() for c in HASH_COLUMNS)
    for i, s in enumerate(status):
        if s != "ok":
            out.append(f"status {s}")
        elif code[i] != current.code_hash(cand[i]):
            out.append("code hash differs")
        elif config[i] != current.config_hash:
            out.append("config hash differs")
        elif frame[i] != current.frame_hash(scale[i], variant[i]):
            out.append("frame hash differs")
        else:
            out.append("")
    return pd.Series(out, index=rows.index, dtype=object)


def annotate(rows: pd.DataFrame, current: Optional[Current] = None) -> pd.DataFrame:
    """A copy of the rows with `counts` (bool) and `not_counted` (the reason) added."""
    r = reasons(rows, current)
    out = rows.copy()
    out["counts"] = (r == "").to_numpy() if len(out) else []
    out["not_counted"] = r.to_numpy() if len(out) else []
    return out


def counted(rows: pd.DataFrame, current: Optional[Current] = None) -> pd.DataFrame:
    """The rows that count as results: status ok and, when `current` is given, the current code, config and frame hash."""
    if rows is None or len(rows) == 0:
        return rows
    return rows[(reasons(rows, current) == "").to_numpy()]


def fresh(rows: pd.DataFrame, current: Optional[Current] = None) -> pd.DataFrame:
    """The rows of the current hashes whatever their status (the table of `rows.parquet` and of the status counts)."""
    if rows is None or len(rows) == 0 or current is None:
        return rows
    r = reasons(rows, current)
    stale = r.str.endswith("hash differs")
    return rows[~stale.to_numpy()]


def for_contest(contest: str) -> Current:
    """The current hashes of a contest, built from its registered candidates and provider. Starts no run and writes nothing."""
    from ew.predictor import contests          # imported here: the engine package does not import the contest wiring at load time
    return contests.make_runner(contest, readonly=True).current()
