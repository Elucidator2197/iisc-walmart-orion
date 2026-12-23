"""Reads the aggregate results in results/ and computes the figures of the report. No BigQuery access."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve().parent
RES = HERE / "results"
CLASSES = ["mac", "windows"]


def read(name: str) -> Optional[List[Dict[str, str]]]:
    p = RES / f"{name}.csv"
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() else None


def f(x: str) -> Optional[float]:
    return None if x in ("", None) else float(x)


# ------------------------------------------------------------------ coverage (A)
def load_cov(table: str):
    rows = read(f"a_cov__{table}")
    if rows is None:
        return None
    h: Dict[str, Dict[str, Dict[int, Tuple[int, Optional[float]]]]] = defaultdict(lambda: defaultdict(dict))
    for r in rows:
        h[r["os"]][r["win"]][int(r["days"])] = (int(r["devices"]), f(r["mean_rows_per_device_day"]))
    return h


def median_from_hist(h: Dict[int, Tuple[int, Optional[float]]]) -> Optional[float]:
    ks = sorted(k for k in h if k >= 1)
    n = sum(h[k][0] for k in ks)
    if n == 0:
        return None
    lo, hi = (n + 1) // 2, n // 2 + 1                  # ranks of the middle value(s)
    acc, vals = 0, {}
    for k in ks:
        acc += h[k][0]
        for rank in (lo, hi):
            if rank not in vals and acc >= rank:
                vals[rank] = k
    return (vals[lo] + vals[hi]) / 2


def cov_stats(h, cls: str, win: str) -> Optional[Dict[str, float]]:
    """devices with >= 1 row in the window, median days, share with >= 7 days, mean rows per device-day (mean over devices of each device's own daily mean)."""
    d = h.get(cls, {}).get(win, {}) if h else {}
    ks = [k for k in d if k >= 1]
    n = sum(d[k][0] for k in ks)
    if n == 0:
        return {"devices": 0}
    rows = [(d[k][0], d[k][1]) for k in ks if d[k][1] is not None]
    return {"devices": n, "median": median_from_hist(d), "share7": sum(d[k][0] for k in ks if k >= 7) / n,
            "n7": sum(d[k][0] for k in ks if k >= 7), "rows_per_device_day": (sum(a * b for a, b in rows) / sum(a for a, _ in rows)) if rows else None}


# ------------------------------------------------------------------ fill rates (B)
def load_fill(table: str, colnames: List[str]):
    """{(class, window): {"rows": n, "devices_by_day": [...], "nn": [..], "ok": [..]}} pooled over the sample days of each window; plus per-day rows by class."""
    rows = read(f"b_fill__{table}")
    if rows is None:
        return None
    out: Dict[Tuple[str, str], Dict] = {}
    perday: Dict[Tuple[str, str], Tuple[int, int]] = {}
    for r in rows:
        win = "early" if r["x_day"] < "2026-07-01" else "late"
        key = (r["os_class"], win)
        o = out.setdefault(key, {"rows": 0, "nn": [0] * len(colnames), "ok": [0] * len(colnames), "days": 0})
        o["rows"] += int(r["n_rows"])
        o["days"] += 1
        for i in range(len(colnames)):
            o["nn"][i] += int(r[f"nn_{i}"])
            o["ok"][i] += int(r[f"ok_{i}"])
        perday[(r["os_class"], r["x_day"])] = (int(r["n_rows"]), int(r["devices_approx"]))
    return out, perday
