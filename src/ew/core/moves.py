"""Archive-move helper: reads a CSV of (from, to) pairs and performs os.rename moves within
the project volume.  Every completed move is appended to _archive/MOVES.csv so each move
can be undone by hand or with undo().  Refuses to overwrite an existing destination and
refuses to move a non-existent source.  A dry_run=True call checks all constraints without
touching the filesystem.
"""

from __future__ import annotations

import csv
import os
import time
from pathlib import Path
from typing import List, Tuple


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_ROOT = Path(__file__).resolve().parents[3]          # project root (orion/)
_MOVES_LOG = _ROOT / "_archive" / "MOVES.csv"
_MOVES_LOG_FIELDS = ["from", "to", "bytes", "time"]


def _ensure_log(log_path: Path = _MOVES_LOG) -> None:
    """Create MOVES.csv with a header row if it does not exist."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    if not log_path.exists():
        with log_path.open("w", newline="") as fh:
            csv.DictWriter(fh, fieldnames=_MOVES_LOG_FIELDS).writeheader()


def _append_log(from_path: Path, to_path: Path, size_bytes: int, ts: str, log_path: Path = _MOVES_LOG) -> None:
    """Append one row to MOVES.csv."""
    _ensure_log(log_path)
    with log_path.open("a", newline="") as fh:
        csv.DictWriter(fh, fieldnames=_MOVES_LOG_FIELDS).writerow(
            {"from": str(from_path), "to": str(to_path), "bytes": size_bytes, "time": ts}
        )


def _dir_size(path: Path) -> int:
    """Return total byte count of a file or directory tree."""
    if path.is_file() or path.is_symlink():
        return path.stat().st_size
    total = 0
    for child in path.rglob("*"):
        if child.is_file():
            try:
                total += child.stat().st_size
            except OSError:
                pass
    return total


def _validate_pairs(pairs: List[Tuple[Path, Path]]) -> List[str]:
    """Return a list of error messages for constraint violations (empty = all ok)."""
    errors: List[str] = []
    for src, dst in pairs:
        if not src.exists():
            errors.append(f"SOURCE MISSING: {src}")
        if dst.exists():
            errors.append(f"TARGET EXISTS: {dst}")
    return errors


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def move_all(plan_csv: str | Path, dry_run: bool = True, moves_log: str | Path | None = None) -> List[dict]:
    """Read *plan_csv* (columns: from, to) and move every source to its destination.

    Parameters
    ----------
    plan_csv  : path to a CSV file with columns ``from`` and ``to``.
    dry_run   : when True, validate constraints and return the plan without
                touching the filesystem or writing to MOVES.csv.
    moves_log : path to MOVES.csv (defaults to _archive/MOVES.csv).

    Returns
    -------
    A list of dicts, one per row: ``from``, ``to``, ``bytes``, ``time``,
    ``status`` (``"ok"``, ``"dry_run"``, or ``"error: <msg>"``).
    """
    plan_csv = Path(plan_csv)
    target_log = Path(moves_log) if moves_log else _MOVES_LOG
    pairs: List[Tuple[Path, Path]] = []
    with plan_csv.open(newline="") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            src = Path(row["from"])
            dst = Path(row["to"])
            pairs.append((src, dst))

    # Validate all first — refuse if any constraint is violated
    errors = _validate_pairs(pairs)
    if errors:
        raise ValueError(
            "move_all pre-flight failed:\n" + "\n".join(f"  {e}" for e in errors)
        )

    results: List[dict] = []
    for src, dst in pairs:
        size = _dir_size(src)
        ts = time.strftime("%Y-%m-%dT%H:%M:%S")
        if dry_run:
            results.append({"from": str(src), "to": str(dst),
                            "bytes": size, "time": ts, "status": "dry_run"})
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.rename(str(src), str(dst))
            _append_log(src, dst, size, ts, log_path=target_log)
            results.append({"from": str(src), "to": str(dst),
                            "bytes": size, "time": ts, "status": "ok"})
        except Exception as exc:
            results.append({"from": str(src), "to": str(dst),
                            "bytes": size, "time": ts,
                            "status": f"error: {exc}"})
    return results


def undo(moves_csv: str | Path | None = None) -> List[dict]:
    """Reverse every row in *moves_csv* (default: _archive/MOVES.csv) in reverse order.

    Each row is moved from ``to`` back to ``from``.  Refuses if the reverse
    target already exists (i.e. the original location is occupied).  This is
    an emergency restore; it does NOT update MOVES.csv.
    """
    log_path = Path(moves_csv) if moves_csv else _MOVES_LOG
    rows: List[dict] = []
    with log_path.open(newline="") as fh:
        rows = list(csv.DictReader(fh))

    results: List[dict] = []
    for row in reversed(rows):
        src = Path(row["to"])    # current location
        dst = Path(row["from"])  # original location
        if not src.exists():
            results.append({"from": str(src), "to": str(dst),
                            "status": "error: source missing"})
            continue
        if dst.exists():
            results.append({"from": str(src), "to": str(dst),
                            "status": "error: original target exists"})
            continue
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.rename(str(src), str(dst))
            results.append({"from": str(src), "to": str(dst), "status": "ok"})
        except Exception as exc:
            results.append({"from": str(src), "to": str(dst),
                            "status": f"error: {exc}"})
    return results

