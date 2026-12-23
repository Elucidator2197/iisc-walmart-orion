"""Size and time estimates of the VPN jobs from LOCAL files only (no network): the local copies of the same tables, their manifests and the logs of the earlier pulls.

Used by the dry run (ew.vpn.plan) and by the disk decisions of jobs C and D.
"""

from __future__ import annotations

import csv
import gzip
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from ew.vpn import core as K

RAW = K.ROOT / "data" / "raw" / "orion"
MANIFEST_0B = K.ROOT / "docs" / "eda" / "orion" / "0b_manifest_by_table_and_pull.csv"
FLEET_NAMES = K.ROOT / "data" / "incoming" / "fleet_names"


def local_columns(table: str, pull: str, root: Path = RAW) -> List[str]:
    """The columns the local copy of a table has: the keys of the first row of the newest week file of that pull."""
    for wk in sorted((root / table).glob("2026-W*"), reverse=True):
        f = wk / f"{pull}.jsonl.gz"
        if f.is_file():
            with gzip.open(f, "rt", encoding="utf-8") as fh:
                line = fh.readline()
            if line.strip():
                return list(json.loads(line).keys())
    raise FileNotFoundError(f"no local copy of {table} for the pull {pull}")


def local_rate(table: str, pull: str, root: Path = RAW, manifest: Path = MANIFEST_0B) -> Dict[str, float]:
    """Rows per calendar day and compressed bytes per row of one local pull of a table (rows and days from the 0b manifest, bytes from the week files)."""
    rows = days = 0
    with open(manifest, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["table"] == table and r["pull"] == pull:
                rows += int(r["rows"])
                days = max(days, (date.fromisoformat(r["last_day"]) - date.fromisoformat(r["first_day"])).days + 1)
    size = sum(p.stat().st_size for p in (root / table).glob(f"2026-W*/{pull}.jsonl.gz"))
    if not rows or not days:
        raise ValueError(f"no manifest rows for {table} / {pull}")
    return {"rows": rows, "days": days, "rows_per_day": rows / days, "bytes_per_row": size / rows, "bytes": size}


def sample_gz_bytes_per_row(parquet: Path, n: int = 100_000) -> float:
    """Compressed JSON-lines bytes per row of a local parquet file, measured on its first n rows."""
    import pyarrow.parquet as pq
    pf = pq.ParquetFile(parquet)
    batch = next(pf.iter_batches(batch_size=n))
    lines = "".join(json.dumps(r) + "\n" for r in batch.to_pylist())
    return len(gzip.compress(lines.encode("utf-8"), compresslevel=6)) / max(1, batch.num_rows)


def snapshot_stats(label: str, root: Path = FLEET_NAMES) -> Dict[str, float]:
    """Rows of the local presence, changes and snapshot tables of the 27 Jul - 21 Oct pull (3 snapshot dates, 9 training weeks, 87 days) and their gz-JSONL bytes per row."""
    import pyarrow.parquet as pq
    out: Dict[str, float] = {}
    for part in ("snapshots", "presence", "changes"):
        p = root / f"{label}_{part}.parquet"
        out[f"{part}_rows"] = pq.ParquetFile(p).metadata.num_rows
        out[f"{part}_bytes_per_row"] = sample_gz_bytes_per_row(p)
    return out


def ticket_rows_per_weekday(store_dir: Path, weeks: List[str]) -> Dict[int, float]:
    """Mean tickets opened per weekday (0 = Monday) over the given week files of the ticket store."""
    import pandas as pd
    parts = [pd.read_parquet(store_dir / f"{w}.parquet", columns=["opened_at_ts"]) for w in weeks if (store_dir / f"{w}.parquet").exists()]
    s = pd.concat(parts)["opened_at_ts"].dropna()
    per_day = s.dt.normalize().value_counts()
    wd = per_day.groupby(per_day.index.weekday).mean()
    return {int(k): float(v) for k, v in wd.items()}


def ticket_bytes_per_row(raw_week: Path, store_dir: Path, week: str) -> float:
    import pyarrow.parquet as pq
    rows = pq.ParquetFile(store_dir / f"{week}.parquet").metadata.num_rows
    size = max(p.stat().st_size for p in raw_week.glob("*.jsonl.gz"))      # the files of a week folder are copies of the same tickets (pull, refresh): one of them
    return size / max(1, rows)


def plan_tables(free_gb: float, spare_gb: float, sizes_gb: Dict[str, float], order: List[str], priority: List[str]) -> Dict[str, Any]:
    """Which tables fit: every table of `order` if the sum of their sizes + spare fits in the free disk, otherwise only those of `priority` (in that order, while they fit)."""
    room = free_gb - spare_gb
    if sum(sizes_gb[t] for t in order) <= room:
        return {"pull": list(order), "skipped": {}, "room_gb": round(room, 1), "reason": "all tables fit"}
    keep, used = [], 0.0
    for t in priority:
        if t in sizes_gb and used + sizes_gb[t] <= room:
            keep.append(t)
            used += sizes_gb[t]
    skipped = {t: f"does not fit: {sizes_gb[t]:.1f} GB + {spare_gb:.0f} GB spare > {free_gb:.1f} GB free" for t in order if t not in keep}
    return {"pull": keep, "skipped": skipped, "room_gb": round(room, 1), "reason": "short of disk: priority tables only"}


def choose_snapshots(room_gb: float, fixed_gb: float, per_snapshot_gb: float, priority: List[str]) -> Dict[str, Any]:
    """How many snapshot dates (Mondays, in priority order) fit in the room after the weekly presence and the daily changes; none = presence and changes only; D is skipped when even
    those do not fit."""
    if fixed_gb > room_gb:
        return {"run": False, "dates": [], "reason": f"presence + changes ({fixed_gb:.1f} GB) do not fit in {room_gb:.1f} GB"}
    n = int((room_gb - fixed_gb) // per_snapshot_gb) if per_snapshot_gb > 0 else len(priority)
    n = max(0, min(n, len(priority)))
    return {"run": True, "dates": sorted(priority[:n]), "reason": f"{n} of {len(priority)} snapshot dates fit"}


def parse_pull_logs(path: Path, table: str) -> Optional[Dict[str, float]]:
    """From an earlier pull log: rows and seconds of one table (line '[table] reading result' to line '[table] done: N rows')."""
    if not path.is_file():
        return None
    t0 = None
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\] \[" + re.escape(table) + r"\] (reading result|done: ([\d,]+) rows)", line)
        if not m:
            continue
        t = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        if m.group(2).startswith("reading"):
            t0 = t
        elif t0:
            rows = int(m.group(3).replace(",", ""))
            sec = (t - t0).total_seconds()
            return {"rows": rows, "seconds": sec, "rows_per_second": rows / sec if sec else 0.0}
    return None


def hours(rows: float, rate: Tuple[float, float]) -> Tuple[float, float]:
    """(low, high) hours for `rows` at (slow, fast) rows per second."""
    return rows / rate[1] / 3600, rows / rate[0] / 3600
